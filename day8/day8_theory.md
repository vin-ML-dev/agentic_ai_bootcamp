# Day 8: Manage Graph State

**What we learn today**
1. Typed state for messages, ticket details, evidence, and proposed actions
2. Updating fields without losing earlier results
3. Reducers for combining state updates
4. Keeping tool facts separate from generated text

---

## Words You Will Hear Today

| Word | Simple meaning |
|---|---|
| **State** | The information shared by all nodes in a graph (Day 5). |
| **Typed state** | A state where every field has a **name** and a **type**, e.g. `ticket: dict`. |
| **Field** | One named part of the state, e.g. `messages` or `evidence`. |
| **Case** | Everything about **one** customer request: the ticket, the facts, the reply, the proposed actions. |
| **Case state** | A state that holds a whole case in **clearly separated** fields. |
| **Evidence** | **Facts** that came from a **tool**, e.g. "order O-9002 is delayed". |
| **Source** | **Where** a fact came from, e.g. the `get_order_status` tool. |
| **Generated text** | Text the **model wrote**, e.g. a draft reply. It can contain mistakes. |
| **Proposed action** | A change the agent **suggests**, e.g. "escalate ticket T-1002" (Day 2, Day 7). |
| **Update** | What a node **returns**: the fields it wants to change. |
| **Overwrite** | Replace the old value with the new one. The old value is **lost**. |
| **Reducer** | A small function that decides **how** an update is **combined** with the old value. |
| **Append** | Add to the **end** of a list. |
| **Duplicate** | The same thing stored **twice**. |
| **Message ID** | A unique label on every message, so LangGraph can tell messages apart. |
| **`Annotated`** | A Python way to attach **extra information** to a type, e.g. which reducer to use. |
| **Output parser** | A built-in that turns the model's reply into a simple Python value, e.g. `StrOutputParser` → plain text. |

---

## Where Day 8 Fits in Our Project

Our agent now does a lot: it routes requests (Day 7), calls tools (Day 6), writes replies (Day 5), and proposes actions (Day 2).
All of that information lives in the **state**, and the state is getting **big and messy**.

| Day 5–7 state | Day 8 case state |
|---|---|
| A few loose fields: `ticket`, `order_result`, `reply`... | Clear **sections**: messages, ticket, evidence, proposals, draft reply |
| Tool results mixed with model text | **Facts** and **model text** kept apart |
| A node can accidentally **erase** earlier results | **Reducers** protect earlier results |
| Running a node twice can **duplicate** things | Repeated updates are **safe** |

### Think of a case file 📁

A real support team keeps a **case file** for every customer problem, with **sections**:

```
   📁 Case file: T-1002
   ├── 💬 Messages            the conversation with the customer
   ├── 🎫 Ticket details      who, which order, what they wrote
   ├── 🔍 Evidence            facts from the system (order, delivery, policy) + where each came from
   ├── 📝 Proposed actions    changes we suggest, waiting for approval
   └── ✍️ Draft reply         what we plan to tell the customer
```

Rules of a good case file:
- You **add** pages. You don't tear out old ones.
- **Facts** from the system go in the **evidence** section, never mixed with **your own notes**.
- If you write the same note twice, it's still **one** note.

Today our state becomes that case file.

### What we already know (and use today)

| From | We use |
|---|---|
| Day 3 | Pydantic models with fixed fields |
| Day 4 | The read-only tools and their `{"ok": ..., "data"/"error": ...}` results |
| Day 5 | A `TypedDict` state; a node returns **only** the fields it changes |
| Day 6 | `MessagesState`: new messages were **added**, not replaced. Today we learn **why** |
| Day 7 | Proposed updates that are **never executed** (`WRITES_ENABLED = False`) |

---

## 1. Typed State for Messages, Ticket Details, Evidence, and Proposed Actions

### A typed state is a list of named, typed fields

You've done this since Day 5 with `TypedDict`:

```python
from typing import TypedDict

class SimpleState(TypedDict):
    ticket_id: str      # name: type
    reply: str
```

### Our case state

Today we give each kind of information its **own field**:

```python
from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

class CaseState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]   # 💬 the conversation
    ticket: dict                                          # 🎫 ticket details
    evidence: Annotated[dict, merge_evidence]             # 🔍 tool facts (with their source)
    proposed_actions: Annotated[list, add_unique_actions] # 📝 suggested changes
    draft_reply: str                                      # ✍️ text the model wrote
```

| Field | Holds | Written by |
|---|---|---|
| `messages` | The conversation (customer + agent messages) | Nodes that talk to the customer |
| `ticket` | Ticket details: ID, customer, order, message | The node that reads the ticket |
| `evidence` | **Facts from tools**, each with its **source** | Tool nodes **only** |
| `proposed_actions` | Suggested changes, waiting for approval | The node that proposes actions |
| `draft_reply` | The reply **the model wrote** | The model node **only** |

> Don't worry about `Annotated[..., something]` yet. Section 3 explains it.

### Fixed shapes with Pydantic

Every proposed action should look the **same**, so we describe it with a Pydantic model (like Day 3 and Day 7):

```python
from pydantic import BaseModel

class ProposedAction(BaseModel):
    action_id: str                         # unique, e.g. "escalate:T-1002"
    ticket_id: str
    action: str                            # "escalate" or "add_note"
    reason: str
    status: str = "waiting for approval"
    executed: bool = False                 # still never executed (Day 7 rule)
```

---

## 2. Updating Fields Without Losing Earlier Results

### What a node returns is an "update"

Remember from Day 5: a node returns **only** the fields it changes.

```python
def gather_evidence(state: CaseState) -> dict:
    ...
    return {"evidence": {...}}      # only "evidence" is updated; other fields stay the same
```

### By default, an update **overwrites** the field

If a field has **no reducer**, the new value **replaces** the old one:

```
   Before:   evidence = {"order": shipped}
   Update:   evidence = {"delivery": 0 days late}
   After:    evidence = {"delivery": 0 days late}        ❌ the order fact is GONE
```

For some fields, overwriting is **fine**:

| Field | Overwrite OK? | Why |
|---|---|---|
| `ticket` | ✅ Yes | There is only one ticket per case |
| `draft_reply` | ✅ Yes | We only want the **latest** draft |
| `evidence` | ❌ No | Every fact matters. We must **keep** them all |
| `messages` | ❌ No | The conversation must **grow**, not be replaced |
| `proposed_actions` | ❌ No | Each proposal must be **kept** |

> For the ❌ fields we need a different rule: **combine** the old and new values. That rule is a **reducer**.

---

## 3. Reducers for Combining State Updates

### What is a reducer?

A **reducer** is a small function with **two inputs**:

```python
def my_reducer(old_value, new_value):
    return combined_value
```

LangGraph calls it **every time** a node updates that field:

```
   old value ──┐
               ├──► reducer(old, new) ──► new value in the state
   update   ───┘
```

### How to attach a reducer: `Annotated`

```python
from typing import Annotated
import operator

class State(TypedDict):
    notes: Annotated[list, operator.add]
    #      type ─┘          └─ reducer: "combine old and new with +"
```

`Annotated[type, reducer]` means: *"this field is a `list`, and combine updates using `operator.add`."*

### Built-in reducer 1: `operator.add` (append)

`operator.add` does `old + new`. For lists, that **appends**:

```
   old:    ["fact A"]
   update: ["fact B"]
   result: ["fact A", "fact B"]     ✅ nothing lost
```

⚠️ **But** if the same node runs **twice**, it appends **twice**:

```
   old:    ["fact A"]
   update: ["fact A"]               (the node ran again)
   result: ["fact A", "fact A"]     ❌ duplicate!
```

### Built-in reducer 2: `add_messages` (for messages)

`add_messages` is made for conversations. It looks at each message's **ID**:

| New message ID | What happens |
|---|---|
| **New** ID | The message is **added** to the end |
| **Same** ID as an existing message | The old message is **replaced** (not duplicated) |

```
   old:    [Human "Where is my order?" (id=m1), AI "Draft v1" (id=r1)]
   update: [AI "Draft v2" (id=r1)]
   result: [Human "Where is my order?" (id=m1), AI "Draft v2" (id=r1)]     ✅ replaced, no duplicate
```

> This is what `MessagesState` used on Day 6. Its `messages` field is `Annotated[list, add_messages]`.

### Custom reducers: our own rules

When no built-in fits, we write our own. Today we need two:

**1. `merge_evidence`: keep every fact, never overwrite one**

Evidence is a dictionary: **key** = what the fact is about, **value** = the fact.

```python
def merge_evidence(old: dict, new: dict) -> dict:
    combined = dict(old)                 # start with all the old facts
    for key, fact in new.items():
        if key not in combined:          # only ADD new facts
            combined[key] = fact         # an existing fact is never changed
    return combined
```

```
   old:    {"order:O-9002": delayed}
   update: {"order:O-9002": delayed, "delivery:O-9002": 3 days late}
   result: {"order:O-9002": delayed, "delivery:O-9002": 3 days late}    ✅ no loss, no duplicate
```

**2. `add_unique_actions`: no duplicate proposals**

```python
def add_unique_actions(old: list, new: list) -> list:
    combined = list(old)
    known_ids = {action["action_id"] for action in old}
    for action in new:
        if action["action_id"] not in known_ids:   # skip a proposal we already have
            combined.append(action)
            known_ids.add(action["action_id"])
    return combined
```

### All reducers in one table

| Reducer | Kind | Combines by | Running a node twice |
|---|---|---|---|
| *(none)* | default | **Overwrite** | Keeps only the latest value |
| `operator.add` | built-in | **Append** | ❌ Duplicates |
| `add_messages` | built-in | Append, or **replace by ID** | ✅ No duplicates (same ID) |
| `merge_evidence` | custom | Add **new keys only** | ✅ No duplicates, nothing overwritten |
| `add_unique_actions` | custom | Add **new action IDs only** | ✅ No duplicates |

### Why "running a node twice" matters

Later in the course, nodes **will** run more than once:
- A loop goes back to the same node (Day 6)
- A run is **paused and resumed** (Days 12–13), and a node may **start again from the beginning**
- A failed step is **retried** (Day 15)

> 🔑 **Golden rule:** Running a node **again** must not **duplicate** messages or **erase** evidence.

---

## 4. Keeping Tool Facts Separate from Generated Text

### Two kinds of information

| | Tool facts (evidence) | Generated text |
|---|---|---|
| **Comes from** | A **tool** reading a real record | The **model** writing words |
| **Example** | `{"status": "delayed", "days_late": 3}` | "Sorry, your order is running a bit late!" |
| **Can it be wrong?** | Only if the record is wrong | ✅ Yes: the model can **guess** or **mix things up** |
| **Stored in** | `evidence` | `draft_reply` / `messages` |
| **Used for decisions?** | ✅ Yes | ❌ No |

### Why keep them apart?

Imagine the model writes *"Your order was delivered"*, but the tool said *"delayed"*.
If both were mixed together, how would we know which one is **true**?

- **Decisions** (escalate or not?) must use **evidence only**
- The model **reads** evidence, but **never writes** into it
- We can **check** the model's text against the evidence

### Every fact remembers its source

```python
evidence = {
    "order:O-9002": {
        "source": "get_order_status",             # which tool
        "arguments": {"order_id": "O-9002"},      # what we asked
        "data": {"status": "delayed"},            # what it answered
    },
}
```

> If someone asks *"How do you know the order is delayed?"*, the evidence shows **exactly** where it came from.

### The model writes text with a chain

Like the Day 7 classify step, we build a **chain**. One new built-in: `StrOutputParser` gives us **just the text** of the reply.

```python
from langchain_core.output_parsers import StrOutputParser

reply_chain = reply_prompt | llm | StrOutputParser()   # fill in the prompt -> ask the model -> plain text
text = reply_chain.invoke({"message": "...", "facts": facts})
```

### The flow

```
   ┌─────────────┐   facts    ┌──────────────┐   reads facts   ┌─────────────┐
   │ Tool nodes  │ ─────────► │   evidence   │ ──────────────► │ Model node  │
   └─────────────┘  (only     └──────┬───────┘                 └──────┬──────┘
                    writers)         │                                │ writes text
                                     │ decisions use                  ▼
                                     │ evidence ONLY           ┌─────────────┐
                                     ▼                         │ draft_reply │
                            ┌──────────────────┐               └─────────────┘
                            │ proposed_actions │
                            └──────────────────┘
```

---

## Our Day 8 Graph

```
   START ──► load_ticket ──► gather_evidence ──► draft_reply ──► propose_action ──► END
               🎫 + 💬          🔍                   ✍️ + 💬           📝
```

| Node | Updates | Reducer used |
|---|---|---|
| `load_ticket` | `ticket`, `messages`, `evidence` | overwrite, `add_messages`, `merge_evidence` |
| `gather_evidence` | `evidence` | `merge_evidence` |
| `draft_reply` | `draft_reply`, `messages` | overwrite, `add_messages` |
| `propose_action` | `proposed_actions` | `add_unique_actions` |

### How the case state fills up

```
                    after load_ticket   after gather_evidence   after draft_reply   after propose_action
   💬 messages       1 (customer)        1                       2 (+ agent reply)   2
   🎫 ticket         ✅                  ✅                      ✅                  ✅
   🔍 evidence       1 (ticket)          4 (+order, delivery,    4                   4
                                           policy)
   ✍️ draft_reply    –                   –                       ✅                  ✅
   📝 proposals      0                   0                       0                   1 (escalate)
```

---

## Testing State Updates

We test that running nodes **again** is safe:

```python
def test_running_gather_twice_keeps_evidence():
    # a graph that runs gather_evidence TWICE in a row
    result = repeat_graph.invoke({...})
    assert len(result["evidence"]) == 4              # not 7: no duplicates

def test_same_reply_id_is_not_duplicated():
    assert len(result["messages"]) == 2              # customer + ONE agent reply

def test_existing_fact_is_never_overwritten():
    merged = merge_evidence({"order:O-9002": fact_a}, {"order:O-9002": fact_b})
    assert merged["order:O-9002"] == fact_a
```

| What we test | Why |
|---|---|
| Each reducer on its own | Small, fast, no model needed |
| Running a node twice → same result | Safe for loops, resumes, and retries |
| Evidence is never overwritten | Facts can't be lost or changed |
| Model text never appears in `evidence` | Facts and text stay separate |

---

## Hands-on

Add a **structured case state** and **test** repeated node updates.

1. Start the practice backend (from Day 4)
2. Try the reducers on their own: **overwrite**, `operator.add`, and `add_messages`
3. Write the two custom reducers: `merge_evidence` and `add_unique_actions`
4. Define `ProposedAction` (Pydantic) and the `CaseState`
5. Write the nodes: `load_ticket`, `gather_evidence`, `draft_reply`, `propose_action`
6. Build and run the graph for **T-1002**; look at each section of the case state
7. Run nodes **twice** and check there are **no duplicate messages** and **no overwritten evidence**
8. Check the draft reply against the **evidence**
9. Write **state-update tests**

---

## Git: Commit and Push

Commit the state definitions, reducers, and state-update tests.

```bash
git add .
git status                        # make sure .env and *.db are NOT in the list
git commit -m "Day 8: case state, reducers and state-update tests"
git push origin main
```

---

## Quick Recap

- A **typed state** gives every kind of information its **own field**: messages, ticket, evidence, proposed actions, draft reply
- By default, an update **overwrites** a field; that's fine for `ticket` and `draft_reply`, **not** for evidence or messages
- A **reducer** decides how an update is **combined** with the old value; attach it with `Annotated[type, reducer]`
- `operator.add` **appends** (but duplicates on repeats); `add_messages` **replaces by ID** (no duplicates)
- **Custom reducers** keep **every** fact and **skip** duplicate proposals
- **Tool facts** (evidence) and **generated text** (draft reply) stay **separate**; decisions use **evidence only**
- Running a node **again** must be **safe**
