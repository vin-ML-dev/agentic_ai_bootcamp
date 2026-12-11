# Day 7: Route Requests and Ask for Missing Information

**What we learn today**
1. Conditional edges and structured routing decisions
2. Separating status questions from requests to update a ticket
3. Recognizing missing ticket or order identifiers
4. Asking for clarification and handling unsupported requests

---

## Words You Will Hear Today

| Word | Simple meaning |
|---|---|
| **Request** | What the customer wants, e.g. *"Where is my order?"* |
| **Route** | A **path** through the graph. Different requests take different paths. |
| **Routing** | Choosing **which path** a request should take. |
| **Router** | The part of the graph that **makes** that choice. |
| **Intent** | **What kind** of request it is, e.g. a status question or an update request. |
| **Classify** | Put something into a **group**, e.g. "this message is a status question". |
| **Normal edge** | An arrow that **always** goes to the same next node (Days 1–5). |
| **Conditional edge** | An arrow that **chooses** the next node based on the state. |
| **Routing function** | A small Python function that looks at the state and **returns the name** of the next node. |
| **Structured output** | The model answers in a **fixed format** (fields we define), not free text. |
| **Status question** | The customer only wants **information**, e.g. *"Is my order shipped?"* Nothing changes. |
| **Update request** | The customer wants something **changed**, e.g. *"Please close my ticket."* |
| **Identifier (ID)** | A unique label for a record, e.g. ticket `T-1001`, order `O-9001`. |
| **Missing information** | The customer didn't give something we need, e.g. no order ID. |
| **Clarification** | Asking the customer a **short question** to get the missing information. |
| **Unsupported request** | Something our agent **can't or shouldn't** do, e.g. a refund or a poem. |
| **Validation rule** | A rule our **code** checks, e.g. "an order ID must look like `O-9001`". |
| **Disabled** | Switched **off**. Today, record changes are switched off. |

---

## Where Day 7 Fits in Our Project

Until now, our agent treated **every message the same way**.
But customers ask for **different things**, and each one needs a **different path**.

| Day 6 | Day 7 |
|---|---|
| Every message goes into the same agent loop | First we **decide what kind** of request it is |
| The model might try anything | Each kind of request gets its **own path** |
| Missing IDs are handled only if the model notices | Our **code checks** for missing IDs |

### Think of a hospital reception desk 🏥

When you walk into a hospital, the receptionist **doesn't treat you**. They ask a few questions and **send you to the right place**:

- Broken arm → **X-ray**
- Fever → **General doctor**
- No appointment card → *"Can I see your card, please?"*
- Want a haircut → *"Sorry, we don't do that here."*

Our **router** is that receptionist. It looks at each customer message and sends it down the **right path**.

### What we already know (and use today)

| From | We use |
|---|---|
| Day 2 | Proposed action ≠ executed action |
| Day 3 | Pydantic input rules with a `pattern`, e.g. `O-` + 4 digits |
| Day 4 | The practice backend and the read-only tools |
| Day 5 | `StateGraph`, a `TypedDict` state, nodes, and normal edges |
| Day 6 | The `llm` model (`ChatOpenAI`), and a first conditional edge: `tools_condition` |

### The kinds of requests our agent gets

Before building any paths, let's name the **kinds** of requests (we call each kind an **intent**):

| Intent | Customer wants | Example |
|---|---|---|
| `status_question` | **Information** about an order or ticket | "Where is my order O-9001?" |
| `update_request` | A ticket **changed** | "Please close ticket T-1002." |
| `unsupported` | Something our agent **can't** do | "I want a refund." |

And one more situation that can happen with **any** of them:

| Situation | Example |
|---|---|
| **Missing information** | "Where is my order?" (no order ID) |

> Each of these gets its **own path** in the graph. We look at each one closely in sections 2–4.

---

## 1. Conditional Edges and Structured Routing Decisions

### Normal edge vs conditional edge

```
   Normal edge (always the same next step)

   ┌──────────┐          ┌──────────┐
   │  node A  │ ───────► │  node B  │
   └──────────┘          └──────────┘


   Conditional edge (the next step is CHOSEN)

                          ┌──────────┐
                   ┌────► │  node B  │
   ┌──────────┐    │      └──────────┘
   │  node A  │ ───┤
   └──────────┘    │      ┌──────────┐
                   └────► │  node C  │
                          └──────────┘
```

> You saw one on Day 6: `tools_condition` chose between **tools** and **END**. Today we write **our own**.

### Step 1: the state

Like on Day 5, the state is the information shared between nodes. Today it holds the customer's message and the **routing decision**:

```python
from typing import TypedDict

class SupportState(TypedDict):
    message: str          # what the customer wrote
    intent: str           # the kind of request, e.g. "status_question"
    ticket_id: str | None # ticket ID found in the message (None = not given)
    order_id: str | None  # order ID found in the message (None = not given)
    reply: str            # the final reply to the customer
```

### Step 2: the routing function

A conditional edge needs a **routing function**: a small function that reads the state and **returns the name of the next node**.

Here is a **first, simple version** that only looks at the intent (we add ID checks in section 3):

```python
def route_request(state: SupportState) -> str:
    if state["intent"] == "status_question":
        return "status_lookup"
    if state["intent"] == "update_request":
        return "propose_update"
    return "unsupported"


builder.add_conditional_edges("classify", route_request)
#                              after this node,  call this function to pick the next node
```

| Part | Meaning |
|---|---|
| `"classify"` | The node the arrows **start from** |
| `route_request` | The function that **picks** the next node |
| return value | The **name** of the next node, e.g. `"status_lookup"` |

> A routing function **only decides**. It doesn't change the state and doesn't call tools.

### Structured routing decisions

Who decides the **intent**? The **model** is good at understanding messages, so we ask it.
But a free-text answer like *"I think this is probably a status question"* is hard for code to use.

So we ask for **structured output**: the model must fill in **fixed fields**, like a form.

```python
from typing import Literal
from pydantic import BaseModel, Field

class RouteDecision(BaseModel):
    intent: Literal["status_question", "update_request", "unsupported"]   # ONLY these 3 values
    ticket_id: str | None = Field(description="Ticket ID if the customer gave one, e.g. T-1001")
    order_id: str | None = Field(description="Order ID if the customer gave one, e.g. O-9001")
    reason: str = Field(description="One short sentence explaining the choice")
```

`llm` is the same `ChatOpenAI` model from Day 6. `with_structured_output` is **new**: it makes the model fill in our form instead of writing free text.

```python
router_llm = llm.with_structured_output(RouteDecision)   # the model must answer in this format

decision = router_llm.invoke("Where is my order O-9001?")
print(decision.intent)     # "status_question"
print(decision.order_id)   # "O-9001"
```

| Free-text answer | Structured answer |
|---|---|
| "I think it's probably about an order status." | `intent="status_question"`, `order_id="O-9001"` |
| Code must guess what it means | Code reads `decision.intent` directly |
| Could be anything | Only the **3 allowed** values |

> `Literal[...]` means **"only these exact values are allowed"**. The model can't invent a 4th route.

---

## 2. Separating Status Questions from Update Requests

These two look similar, but they are **very different**:

| | Status question | Update request |
|---|---|---|
| **Customer wants** | **Information** | Something **changed** |
| **Examples** | "Where is my order?" / "Is it shipped?" | "Please close my ticket." / "Add a note that I called." |
| **Agent does** | **Reads** records with tools | **Proposes** a change |
| **Changes a record?** | ❌ Never | ⚠️ Only after **human approval** |
| **Risk** | Low | High |

### Why separate them?

- **Reading** is safe. If the agent reads the wrong record, nothing breaks.
- **Changing** is risky. If the agent closes the wrong ticket, a real customer is affected.

So we send them down **different paths** and treat update requests **much more carefully**.

### Record changes stay disabled today

We don't have an **approval step** yet (that comes on **Day 12**).
So today the update path only **proposes** the change. It never makes it.

```python
WRITES_ENABLED = False   # record changes are switched OFF until approval exists
```

```
   Update request ──► propose_update ──► "Proposed: close ticket T-1001"
                                         status: waiting for approval
                                         executed: False  ❌ (writes are disabled)
```

> 🔑 **Golden rule (again):** The agent may **propose** a change. It never **makes** one without approval.

---

## 3. Recognizing Missing Ticket or Order Identifiers

To look anything up, we need an **ID**. Customers often forget to give one:

| Customer message | Ticket ID | Order ID | Can we look it up? |
|---|---|---|---|
| "Where is my order O-9001?" | – | ✅ `O-9001` | ✅ Yes |
| "Please close ticket T-1002." | ✅ `T-1002` | – | ✅ Yes |
| "Where is my order?" | – | ❌ missing | ❌ No |
| "My order 9001 is late." | – | ❌ wrong format | ❌ No |

### Two checks: model + code

1. The **model** pulls out any IDs it sees in the message (into `ticket_id` / `order_id`)
2. Our **code** checks them with **validation rules**, because the model can make mistakes

The rule is the **same pattern** we used in our Day 3 Pydantic input rules (`^O-\d{4}$`).
Here we check it with Python's `re` module (**re**gular **e**xpressions = text patterns):

```python
import re

ORDER_ID_RULE = r"^O-\d{4}$"    # "O-" followed by exactly 4 digits
TICKET_ID_RULE = r"^T-\d{4}$"   # "T-" followed by exactly 4 digits

def is_valid_order_id(value) -> bool:
    return value is not None and re.fullmatch(ORDER_ID_RULE, value) is not None

def is_valid_ticket_id(value) -> bool:
    return value is not None and re.fullmatch(TICKET_ID_RULE, value) is not None
```

| Value | Valid? | Why |
|---|---|---|
| `"O-9001"` | ✅ | Matches the rule |
| `None` | ❌ | Missing |
| `"9001"` | ❌ | No `O-` at the start |
| `"O-12"` | ❌ | Only 2 digits |

> 🔑 **The model reads. The code checks.** Never trust an ID just because the model gave it.

### Which ID does each path need?

| Path | Needs |
|---|---|
| Status question | A valid **order ID** (or a ticket ID we can get it from) |
| Update request | A valid **ticket ID** (we must know **which** ticket to change) |

If the needed ID is missing or invalid → go to the **missing information** path.

### The final routing function (with ID checks)

Now we upgrade the simple version from section 1:

```python
def route_request(state: SupportState) -> str:
    intent = state["intent"]

    if intent == "status_question":
        if is_valid_order_id(state["order_id"]) or is_valid_ticket_id(state["ticket_id"]):
            return "status_lookup"
        return "ask_for_info"            # no usable ID -> ask for it

    if intent == "update_request":
        if is_valid_ticket_id(state["ticket_id"]):
            return "propose_update"
        return "ask_for_info"            # we must know WHICH ticket to change

    return "unsupported"                 # anything else -> safe default
```

---

## 4. Asking for Clarification and Handling Unsupported Requests

### Clarification: ask, don't guess

When information is missing, the agent **asks a short, clear question**:

| ❌ Bad | ✅ Good |
|---|---|
| Guess an order ID | *"Could you share your order ID? It looks like O-1234."* |
| Look up a random order | Ask for **exactly** what's missing |
| "Error: missing parameter order_id" | Friendly words a customer understands |

> A good clarification question says **what** is missing and **what it looks like**.

### Unsupported requests: say no politely

Some requests are outside our agent's job:

| Request | Why unsupported |
|---|---|
| "I want a refund." | Our agent has no refund tool |
| "Change my delivery address." | Not allowed for this agent |
| "Write me a poem." | Not a support request at all |

For these, the agent:
- ✅ Says **politely** it can't help with that
- ✅ Says **what it can** help with (order status, ticket updates)
- ✅ Suggests a **human colleague** if needed
- ❌ Never **pretends** to do it

### A safe default

If the router is **unsure**, or returns something unexpected, we send the request to **unsupported** (or **missing info**).
It's always safer to **ask** or **say no** than to **guess**.

---

## Putting It All Together: Our Day 7 Graph

```
                               ┌──────────┐
                               │  START   │
                               └────┬─────┘
                                    ▼
                         ┌─────────────────────┐
                         │      classify       │  model + structured output
                         │  intent + IDs       │  → RouteDecision
                         └──────────┬──────────┘
                                    │
                         route_request()  (conditional edge)
                                    │
        ┌──────────────────┬────────┴─────────┬─────────────────────┐
        ▼                  ▼                  ▼                     ▼
┌───────────────┐ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│ status_lookup │ │  ask_for_info   │ │ propose_update  │ │   unsupported   │
│ read records  │ │ ask for the     │ │ propose only,   │ │ polite "no" +   │
│ with tools    │ │ missing ID      │ │ writes DISABLED │ │ what we can do  │
└───────┬───────┘ └────────┬────────┘ └────────┬────────┘ └────────┬────────┘
        └──────────────────┴─────────┬─────────┴───────────────────┘
                                     ▼
                                ┌─────────┐
                                │   END   │
                                └─────────┘
```

### How `route_request()` decides

```
                   ┌────────────────────────────┐
                   │  intent = ?                │
                   └──┬───────────┬──────────┬──┘
     status_question  │           │          │  unsupported (or anything else)
                      ▼           │          ▼
        ┌──────────────────────┐  │     ──► unsupported
        │ valid order or       │  │
        │ ticket ID?           │  │ update_request
        └──┬────────────────┬──┘  ▼
       YES │             NO │   ┌──────────────────────┐
           ▼                │   │ valid ticket ID?     │
     status_lookup          │   └──┬────────────────┬──┘
                            │  YES │             NO │
                            │      ▼                │
                            │  propose_update       │
                            ▼                       ▼
                       ask_for_info            ask_for_info
```

### Examples

| Customer message | Intent | Valid ID? | Route |
|---|---|---|---|
| "Where is my order O-9001?" | status_question | ✅ O-9001 | **status_lookup** |
| "Where is my order?" | status_question | ❌ none | **ask_for_info** |
| "Please close ticket T-1002." | update_request | ✅ T-1002 | **propose_update** |
| "Please close my ticket." | update_request | ❌ none | **ask_for_info** |
| "I want a refund." | unsupported | – | **unsupported** |

---

## Testing Routes

We test that **each message goes down the right path**.
The routing function is **plain Python**, so we can test it **without the AI model**:

```python
def test_status_with_order_id_goes_to_status_lookup():
    state = {"intent": "status_question", "order_id": "O-9001", "ticket_id": None}
    assert route_request(state) == "status_lookup"

def test_update_without_ticket_id_asks_for_info():
    state = {"intent": "update_request", "order_id": None, "ticket_id": None}
    assert route_request(state) == "ask_for_info"

def test_update_never_changes_a_record():
    result = propose_update(...)
    assert result["executed"] is False     # writes are disabled
```

| What we test | Why |
|---|---|
| Every route is reachable | No request gets lost |
| Missing / invalid IDs → ask_for_info | The agent never guesses |
| Unknown intent → unsupported | Safe default |
| Update path never executes | Record changes stay disabled |

---

## Hands-on

1. Start the practice backend (from Day 4)
2. Define the **state** `SupportState`
3. Define `RouteDecision` and the **classify** node with **structured output** (`intent`, `ticket_id`, `order_id`, `reason`)
4. Write the **validation rules** for ticket and order IDs
5. Write the **routing function** `route_request()`
6. Add the four route nodes:
   - **status_lookup**: read records with the read-only tools
   - **ask_for_info**: ask for the missing ID
   - **propose_update**: propose the change, with `WRITES_ENABLED = False`
   - **unsupported**: polite "no" and what we **can** help with
7. Connect them with `add_conditional_edges`, then compile and **draw** the graph
8. Try the 5 example messages and check each takes the **right route**
9. Write **route tests**, including one that proves **no record changes**

---

## Git: Commit and Push

Commit the routing code, validation rules, and route tests.

```bash
git add .
git status                        # make sure .env and *.db are NOT in the list
git commit -m "Day 7: routing, validation rules and route tests"
git push origin main
```

---

## Quick Recap

- A **conditional edge** chooses the next node; a **routing function** returns that node's name
- **Structured output** makes the model fill in fixed fields, so code can route reliably
- **Status questions** only **read**; **update requests** only **propose** (writes are **disabled**)
- The **model** finds IDs, but our **code** checks them with **validation rules**
- Missing or invalid ID → **ask** a clear question, never **guess**
- **Unsupported** requests get a polite "no" and what we **can** do
- If unsure → take the **safe** path
