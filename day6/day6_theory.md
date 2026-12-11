# Day 6: Build a Simple Agent with Tools

**What we learn today**
1. Choosing between a tool call and a final response
2. The ReAct pattern: alternating model decisions and tool execution
3. Returning tool results to the model
4. Matching each tool call with its result
5. Bounding the loop and ending completed tasks
6. Built-in shortcuts: the same agent with LangChain and LangGraph

---

## Words You Will Hear Today

| Word | Simple meaning |
|---|---|
| **Agent** | A program where the **model decides** what to do next, step by step. |
| **Tool call** | The model asking our code to run a tool, e.g. `get_order_status(order_id="O-9001")`. |
| **Final response** | The model's answer to the customer. No more tools needed. |
| **ReAct** | **Re**ason + **Act**: the model thinks, uses a tool, reads the result, and repeats. |
| **Loop** | Code that repeats the same steps again and again. |
| **Step** | One turn of the loop: the model decides, and maybe a tool runs. |
| **Tool result** | What a tool returned, e.g. `{"ok": True, "data": {...}}`. |
| **Tool message** | A message with role `tool` that carries a tool result **back to the model**. |
| **Tool call ID** | A unique label the model gives each tool call, e.g. `call_abc123`. |
| **Step limit** | The **maximum** number of steps. The loop must stop when it's reached. |
| **Execution record** | A saved log of every step: what the model asked, which tool ran, what came back. |
| **Built-in** | A ready-made piece from a library, so we don't write it ourselves. |
| **Decorator** | A line starting with `@` above a function that adds extra powers, e.g. `@tool`. |
| **ToolNode** | A LangGraph node that runs the model's tool calls for us. |
| **Conditional edge** | An arrow that **chooses** the next node (first look today, more on Day 7). |

---

## Where Day 6 Fits in Our Project

| Day 5 | Day 6 |
|---|---|
| **We** decided the order of the steps | The **model** decides which tool to use |
| Always: ticket → order → reply | Different tickets → different tools |
| Fixed path | A **loop** that ends when the model is done |

```
   Day 5 (fixed path)                       Day 6 (agent loop)

   read_ticket                              ┌──────────────────────┐
       ▼                                    │   Model decides      │◄──────────┐
   get_order                                └───┬──────────────┬───┘           │
       ▼                                 tool call│              │ final answer  │
   write_response                               ▼              ▼              │
                                         ┌────────────┐     ┌───────┐         │
                                         │  Run tool  │     │  END  │         │
                                         └─────┬──────┘     └───────┘         │
                                               └──── result back to model ────┘
```

---

## 1. Choosing Between a Tool Call and a Final Response

Each time we ask the model, it gives **one of two kinds** of reply:

| Model reply | What it means | What our code does |
|---|---|---|
| **Tool call** | "I need more facts. Please run this tool." | Run the tool, send the result back, ask again |
| **Final response** | "I have enough facts. Here is my answer." | Stop the loop and return the answer |

### How our code tells them apart

```python
reply = response.choices[0].message

if reply.tool_calls:          # the model wants a tool
    ...run the tool...
else:                         # no tool call -> final answer
    final_answer = reply.content
```

> Remember Day 2: when the model asks for a tool, `reply.content` is usually **None**. When it gives a final answer, `reply.tool_calls` is **None**.

### Letting the model choose

On Day 2 we **forced** a tool call with `tool_choice="required"`.
Today we let the model **choose** with `tool_choice="auto"` (the default):

| Setting | Meaning |
|---|---|
| `"required"` | The model **must** call a tool |
| `"auto"` | The model decides: call a tool **or** answer |

---

## 2. The ReAct Pattern

**ReAct = Reason + Act.** The model takes turns:

1. **Reason:** "What do I need to know?"
2. **Act:** call a tool
3. **Observe:** read the tool result
4. Repeat until it can answer

```
            ┌──────────────────────────────┐
            │  Customer ticket             │
            └──────────────┬───────────────┘
                           ▼
            ┌──────────────────────────────┐
     ┌────► │  1. REASON                   │
     │      │  Model: "What do I need?"    │
     │      └──────────────┬───────────────┘
     │                     ▼
     │          ┌─────────────────────┐
     │          │ Need a tool?        │── NO ──► Final answer ──► END
     │          └──────────┬──────────┘
     │                     │ YES
     │                     ▼
     │      ┌──────────────────────────────┐
     │      │  2. ACT                      │
     │      │  Our code runs the tool      │
     │      └──────────────┬───────────────┘
     │                     ▼
     │      ┌──────────────────────────────┐
     │      │  3. OBSERVE                  │
     └───── │  Send the result to model    │
            └──────────────────────────────┘
```

### Example: ticket T-1002 *"My delivery is late"*

| Step | Model decides | Tool result |
|---|---|---|
| 1 | Call `get_ticket(ticket_id="T-1002")` | order_id = O-9002 |
| 2 | Call `get_delivery(order_id="O-9002")` | 3 days late |
| 3 | Call `get_policy(policy_id="delivery-delay")` | "More than 2 days late → escalate" |
| 4 | **Final answer:** "Sorry, your order is 3 days late. We are escalating your ticket." | – |

> We never told the model **which** tools to use or in **what order**. It chose them from the ticket.

---

## 3. Returning Tool Results to the Model

The model **doesn't remember** anything by itself. After running a tool, we **add two messages** to the conversation and ask again:

| # | Message | Role | What it holds |
|---|---|---|---|
| 1 | The model's tool request | `assistant` | Which tool, which arguments |
| 2 | The tool result | `tool` | What the tool returned (as text) |

```python
messages.append(reply)                         # 1. the model's tool request

messages.append({                              # 2. the tool result
    "role": "tool",
    "tool_call_id": call.id,                   # which call this result belongs to
    "content": json.dumps(result),             # the result as JSON text
})
```

### The conversation grows step by step

```
   ┌───────────────────────────────────────────────────────────────┐
   │ system    : You are a support assistant. Use the tools...     │
   │ user      : Ticket T-1002: My delivery is late                │  ◄── start
   ├───────────────────────────────────────────────────────────────┤
   │ assistant : [tool call] get_ticket(ticket_id="T-1002")        │  ◄── step 1
   │ tool      : {"ok": true, "data": {"order_id": "O-9002", ...}} │
   ├───────────────────────────────────────────────────────────────┤
   │ assistant : [tool call] get_delivery(order_id="O-9002")       │  ◄── step 2
   │ tool      : {"ok": true, "data": {"days_late": 3, ...}}       │
   ├───────────────────────────────────────────────────────────────┤
   │ assistant : Sorry, your order is 3 days late...               │  ◄── final answer
   └───────────────────────────────────────────────────────────────┘
```

> Every time we call the model, we send the **whole conversation**, so it can see all earlier tool results.

---

## 4. Matching Each Tool Call with Its Result

- The model can ask for **more than one tool** in a single reply.
- Each tool call has a **unique ID**, e.g. `call_abc123`.
- Each tool result must carry the **same ID** in `tool_call_id`.

```
   Model reply (2 tool calls)                 Our tool messages
   ┌──────────────────────────────────┐       ┌──────────────────────────────────┐
   │ id: call_A  get_order_status(..) │ ────► │ tool_call_id: call_A  {result A} │
   │ id: call_B  get_delivery(..)     │ ────► │ tool_call_id: call_B  {result B} │
   └──────────────────────────────────┘       └──────────────────────────────────┘
```

**Rules**
- ✅ **One result for every tool call.** Missing one → the model API returns an error.
- ✅ **Same ID** on the call and its result, so the model knows which result is which.

### Running the right tool

We keep a **dictionary** from tool name → Python function:

```python
TOOL_FUNCTIONS = {
    "get_ticket": get_ticket,
    "get_order_status": get_order_status,
    "get_delivery": get_delivery,
    "get_policy": get_policy,
}

def run_tool(name, arguments):
    if name not in TOOL_FUNCTIONS:                       # the model asked for a tool we don't have
        return {"ok": False, "error": f"Unknown tool: {name}"}
    return TOOL_FUNCTIONS[name](arguments)
```

> Only tools in this dictionary can run. The model **can't** run anything else.

---

## 5. Bounding the Loop and Ending Completed Tasks

### Why limit the loop?

A model can get **stuck**: calling the same tool again and again, or never deciding to answer.
Without a limit, the loop could run **forever**, wasting time and money.

### Two ways the loop ends

| How it ends | When | Result |
|---|---|---|
| ✅ **Task completed** | The model gives a **final response** | Return the answer |
| ⛔ **Step limit reached** | `MAX_STEPS` steps used, still no answer | Stop and return a safe message |

```
                 ┌──────────────────┐
                 │  step = 1        │
                 └────────┬─────────┘
                          ▼
                 ┌──────────────────┐
          ┌────► │  Ask the model   │
          │      └────────┬─────────┘
          │               ▼
          │      ┌──────────────────┐
          │      │  Final answer?   │── YES ──► ✅ Return the answer
          │      └────────┬─────────┘
          │               │ NO (tool call)
          │               ▼
          │      ┌──────────────────┐
          │      │  Run the tools   │
          │      └────────┬─────────┘
          │               ▼
          │      ┌──────────────────┐
          │      │ step < MAX_STEPS?│── NO ──► ⛔ "Sorry, I couldn't finish. A human will help."
          │      └────────┬─────────┘
          │               │ YES
          └─── step + 1 ──┘
```

### The full agent loop

```python
MAX_STEPS = 5

def run_agent(ticket_message):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": ticket_message},
    ]

    for step in range(MAX_STEPS):
        reply = ask_model_with_tools(messages, TOOLS)       # 1. model decides

        if not reply.tool_calls:                            # 2. final answer -> done
            return reply.content

        messages.append(reply)                              # 3. remember the tool request
        for call in reply.tool_calls:                       # 4. run every tool call
            result = run_tool(call.function.name, json.loads(call.function.arguments))
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result)})

    return "Sorry, I couldn't finish this request. A human will help you."  # 5. limit reached
```

> 🔑 **Golden rule:** Every agent loop needs a **limit**. It must always **stop**.

### Execution records

We save a short **record** of every step, so we can check later what the agent did:

```json
[
  {"step": 1, "tool": "get_ticket", "arguments": {"ticket_id": "T-1002"}, "ok": true},
  {"step": 2, "tool": "get_delivery", "arguments": {"order_id": "O-9002"}, "ok": true},
  {"step": 3, "final_answer": "Sorry, your order is 3 days late..."}
]
```

---

## 6. Built-in Shortcuts: LangChain and LangGraph

We wrote the agent loop **by hand** so we understand every step.
LangChain and LangGraph have **ready-made pieces** that do the same jobs for us. We use them from now on.

| Job | By hand (sections 1–5) | Built-in |
|---|---|---|
| Describe a tool | A dict in the `TOOLS` list | `@tool` decorator |
| Talk to the model | Our `ask_model_with_tools()` | `ChatOpenAI` |
| Give the tools to the model | `tools=TOOLS` in every call | `llm.bind_tools(tools)` |
| Keep the conversation | Our own `messages` list | `MessagesState` |
| Run tools + match `tool_call_id` | `handle_tool_calls()` | `ToolNode` |
| Tool call or final answer? | `if reply.tool_calls:` | `tools_condition` |
| Stop the loop | `MAX_STEPS` | `recursion_limit` |
| The whole agent | ~40 lines | `create_agent(...)` |

### `@tool`: a function becomes a tool

```python
from langchain_core.tools import tool

@tool(args_schema=OrderInput)          # Day 3 input rules: checked automatically
def get_order_status(order_id: str) -> dict:
    """Look up the current status of an order by its order ID."""   # becomes the description
    return call_support_api(f"/orders/{order_id}")
```

### `ChatOpenAI` and `bind_tools`: the model

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)   # LangChain's model client
llm_with_tools = llm.bind_tools(tools)                  # the model now knows our tools
```

> We keep using this `llm` object in the next days.

### `ToolNode` and `tools_condition`: the loop as a graph

```python
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition

builder = StateGraph(MessagesState)                     # a state with a "messages" list
builder.add_node("agent", agent)                        # the model decides
builder.add_node("tools", ToolNode(tools))              # runs the tools, matches the IDs
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition) # tool call -> "tools", answer -> END
builder.add_edge("tools", "agent")                      # back to the model
graph = builder.compile()

graph.invoke(start_state, {"recursion_limit": 10})      # the step limit
```

```
   START ──► agent ──── tools_condition ────► END   (final answer)
               ▲              │
               │              ▼ (tool call)
               └────────── tools  (ToolNode)
```

### A first look at a conditional edge

`add_conditional_edges` is new: it's an arrow that **chooses** where to go next.
`tools_condition` looks at the model's reply and picks **tools** or **END**.

> On **Day 7** we write our **own** routing function for a conditional edge.

---

## Our Agent Is Still Safe

- All four tools are **read-only**: the agent can **look up** records, but **can't change** them.
- Only tools in `TOOL_FUNCTIONS` can run.
- Every tool still **checks its inputs** (Day 3) and uses only **allowed endpoints** (Day 4).
- The **step limit** stops the agent if it gets stuck.

---

## Hands-on

Build a **limited model-to-tool loop** that picks the right **read-only tool** and **answers from its result**.

1. Start the practice backend (from Day 4)
2. Give the model the four read-only tools: `get_ticket`, `get_order_status`, `get_delivery`, `get_policy`
3. Build the loop:
   - Ask the model (with `tool_choice="auto"`)
   - **Tool call** → run the tool → send the result back with the matching `tool_call_id`
   - **Final answer** → stop
   - Stop after `MAX_STEPS`
4. Run it for **T-1001** (order status) and **T-1002** (late delivery). Did it pick **different tools**?
5. Check the final answer matches the **tool results**
6. Save the **execution records** for each run
7. Write tests for the tool runner and the step limit

---

## Git: Commit and Push

Commit the agent loop, tool-result handling, tests, and sample execution records.

```bash
git add .
git status                        # make sure .env and *.db are NOT in the list
git commit -m "Day 6: agent loop, tool results, tests and sample records"
git push origin main
```

---

## Quick Recap

- The model replies with a **tool call** or a **final response**; our code checks `reply.tool_calls`
- **ReAct**: reason → act (tool) → observe (result) → repeat
- Tool results go back to the model as **`tool` messages**
- Each result carries the **same `tool_call_id`** as its tool call, one result for every call
- Only tools in our **dictionary** can run, and all of them are **read-only**
- The loop ends with a **final answer** or the **step limit**, and it **always stops**
- **Execution records** show exactly what the agent did
- Built-ins do the same jobs: `@tool`, `ChatOpenAI` + `bind_tools`, `ToolNode`, `tools_condition`, `recursion_limit`
- `add_conditional_edges` makes an arrow that **chooses** the next node (more on Day 7)
