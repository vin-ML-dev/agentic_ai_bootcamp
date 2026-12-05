# Day 5: Build a Graph with LangGraph

**What we learn today**
1. StateGraph, nodes, edges, START, and END
2. Defining information shared between nodes
3. Adding model and tool-execution nodes
4. Compiling, running, and visualizing a graph

---

## Words You Will Hear Today

| Word | Simple meaning |
|---|---|
| **Graph** | A flowchart of steps. Boxes are steps, arrows show the order. |
| **LangGraph** | A Python library for building agents as graphs. |
| **StateGraph** | The LangGraph object we use to **build** a graph. |
| **State** | The information **shared** by all steps, like a notebook passed from step to step. |
| **State schema** | The list of fields in the state and their types, e.g. `ticket_id: str`. |
| **Node** | One step in the graph. It is a normal Python function. |
| **Edge** | An arrow from one node to the next. |
| **START / END** | Where the graph begins and where it stops. |
| **Tool-execution node** | A node that **runs a tool** (e.g. `get_order_status`) and saves the result in the state. |
| **Model node** | A node that **calls the AI model** and saves its answer in the state. |
| **Compile** | Turn our plan into a graph that can run. |
| **Invoke** | Run the graph with a starting state. |
| **Visualize** | Draw the graph as a picture (a diagram). |
| **Mermaid** | A simple text format for drawing diagrams. LangGraph can draw graphs with it. |
| **Grounded response** | A reply based **only on real facts** from a tool, not on the model's guess. |

---

## Where Day 5 Fits in Our Project

We already built the pieces. Today we **connect them** into one workflow.

| Day | What we built | Used today as |
|---|---|---|
| Day 1 | A tiny graph with keyword rules | The idea of state, nodes, and edges |
| Day 2 | A model client (`ask_model`) | The **model node** |
| Day 3–4 | Tools that read the support system (`get_ticket`, `get_order_status`) | The **tool-execution nodes** |

```
   Day 2: model client ──┐
                         ├──►  Day 5: one graph that uses them all
   Day 4: tools ─────────┘
```

---

## 1. StateGraph, Nodes, Edges, START, and END

A LangGraph graph is built from **4 pieces**:

| Piece | Meaning | Code |
|---|---|---|
| **StateGraph** | The builder | `builder = StateGraph(TicketState)` |
| **Node** | One step (a function) | `builder.add_node("read_ticket", read_ticket)` |
| **Edge** | An arrow to the next step | `builder.add_edge("read_ticket", "get_order")` |
| **START / END** | Begin and stop points | `builder.add_edge(START, "read_ticket")` |

### Our Day 5 graph

```
   ┌─────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────────┐     ┌───────┐
   │  START  │ ──► │ read_ticket  │ ──► │  get_order   │ ──► │  write_response  │ ──► │  END  │
   └─────────┘     └──────────────┘     └──────────────┘     └──────────────────┘     └───────┘
                    tool node            tool node            model node
                    gets the ticket      gets the order       AI writes the reply
                                         status               from the facts
```

| Node | Type | What it does |
|---|---|---|
| `read_ticket` | Tool-execution | Runs `get_ticket` → saves the ticket |
| `get_order` | Tool-execution | Runs `get_order_status` → saves the order status |
| `write_response` | Model | Calls the AI model → writes a reply based on the order status |

> Each node does **one small job**. The edges decide the **order**.

---

## 2. Defining Information Shared Between Nodes (the State)

### What is the state?

- The **state** is a **notebook** that travels through the graph.
- Every node can **read** it and **add** to it.
- We describe its fields in a **state schema** (a `TypedDict`).

```python
from typing import TypedDict

class TicketState(TypedDict):
    ticket_id: str        # given at the start, e.g. "T-1001"
    ticket: dict          # filled by read_ticket
    order_result: dict    # filled by get_order (the tool result)
    response: str         # filled by write_response (the AI reply)
```

### How a node uses the state

A node **gets** the state and **returns only the fields it changes**. LangGraph merges them in.

```python
def get_order(state: TicketState) -> dict:
    order_id = state["ticket"]["order_id"]                       # read from the state
    result = get_order_status({"order_id": order_id})            # run the tool
    return {"order_result": result}                              # add to the state
```

### How the state fills up

```
   START                 after read_ticket        after get_order            after write_response
   ┌─────────────────┐   ┌─────────────────┐      ┌─────────────────────┐    ┌──────────────────────┐
   │ ticket_id ✅    │   │ ticket_id ✅    │      │ ticket_id ✅        │    │ ticket_id ✅         │
   │ ticket       –  │──►│ ticket    ✅    │─────►│ ticket    ✅        │───►│ ticket    ✅         │
   │ order_result –  │   │ order_result –  │      │ order_result ✅     │    │ order_result ✅      │
   │ response     –  │   │ response     –  │      │ response     –      │    │ response  ✅         │
   └─────────────────┘   └─────────────────┘      └─────────────────────┘    └──────────────────────┘
```

> Nodes don't call each other. They **share information through the state**.

---

## 3. Adding Model and Tool-Execution Nodes

### Tool-execution node

- A node that **runs one of our tools** and saves the **tool result** in the state.
- It uses the tools from Day 4, so it gets **real records** from the support system.

```
   state ──► read the order_id ──► get_order_status(...) ──► save the result ──► state
```

### Model node

- A node that **calls the AI model** with the Day 2 client.
- We give the model the **ticket** and the **tool result**, and tell it to use **only those facts**.

```python
def write_response(state: TicketState) -> dict:
    messages = [
        {"role": "system", "content": "Reply to the customer using ONLY the order information given."},
        {"role": "user", "content": f"Ticket: {state['ticket']['message']}\n"
                                    f"Order information: {state['order_result']}"},
    ]
    reply = ask_model(messages).choices[0].message.content
    return {"response": reply}
```

### Grounded response: why it matters

| ❌ Not grounded | ✅ Grounded |
|---|---|
| The model **guesses** | The model uses the **tool result** |
| "Your order is probably on its way." | "Your order O-9001 has been shipped." |
| Could be wrong | Matches the real record |

```
   ┌──────────────────┐        ┌──────────────────────┐        ┌──────────────────────┐
   │  Tool result     │        │  Model node          │        │  Grounded reply      │
   │  status: shipped │ ─────► │  "use ONLY these     │ ─────► │  "Your order O-9001  │
   │                  │        │   facts"             │        │   has been shipped." │
   └──────────────────┘        └──────────────────────┘        └──────────────────────┘
```

> **The tool finds the facts. The model only explains them.**

**What if the tool fails?** (e.g. order not found)
The tool result is `{"ok": False, "error": "Order O-1234 not found"}`. A grounded model **says it couldn't find the order**. It does **not** invent a status.

---

## 4. Compiling, Running, and Visualizing a Graph

### The 5 steps to build any graph

```
   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
   │ 1. Define    │──►│ 2. Write     │──►│ 3. Add nodes │──►│ 4. Compile   │──►│ 5. Invoke    │
   │    State     │   │    Nodes     │   │    & edges   │   │              │   │    (run)     │
   └──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘
```

### Build and compile

```python
from langgraph.graph import StateGraph, START, END

builder = StateGraph(TicketState)

builder.add_node("read_ticket", read_ticket)
builder.add_node("get_order", get_order)
builder.add_node("write_response", write_response)

builder.add_edge(START, "read_ticket")
builder.add_edge("read_ticket", "get_order")
builder.add_edge("get_order", "write_response")
builder.add_edge("write_response", END)

graph = builder.compile()      # check the plan and make it runnable
```

- `compile()` also **checks for mistakes**, like an edge to a node that doesn't exist.

### Run

```python
result = graph.invoke({"ticket_id": "T-1001"})   # starting state
print(result["response"])                         # the AI's grounded reply
```

- `invoke` runs every node in order and returns the **final state**.

### Visualize

LangGraph can **draw** the graph for us:

```python
print(graph.get_graph().draw_mermaid())          # the diagram as Mermaid text
```

You'll see Mermaid text like this (shortened). The important part is the **arrows**:

```
graph TD;
    __start__ --> read_ticket;
    read_ticket --> get_order;
    get_order --> write_response;
    write_response --> __end__;
```

- The real output also has a few **styling lines** (colours, shapes). You can ignore them.
- Paste the text into **mermaid.live** (or a GitHub Markdown file) to see the picture.
- Or save it as an image with `graph.get_graph().draw_mermaid_png()`.

> A diagram helps everyone **see** the agent's steps, and we commit it with our code.

---

## Hands-on

Build a graph that **reads a ticket**, **retrieves its order status**, and **produces a response grounded in the tool result**.

1. Start the practice backend (from Day 4):
   ```bash
   uvicorn backend.main:app --reload
   ```
2. Define the **state schema**: `ticket_id`, `ticket`, `order_result`, `response`
3. Write the **tool-execution nodes**: `read_ticket` and `get_order`
4. Write the **model node**: `write_response` (uses **only** the tool result)
5. Add the **edges**: START → read_ticket → get_order → write_response → END
6. **Compile** and **run** the graph for ticket **T-1001**
7. Check the reply matches the order record (`O-9001` → `shipped`)
8. **Draw** the graph and save the diagram
9. Try a ticket whose order **can't be found**, and check the model does **not** invent a status

---

## Git: Commit and Push

Commit the graph definition, state schema, and graph diagram.

```bash
git add .
git status                        # make sure .env and *.db are NOT in the list
git commit -m "Day 5: graph definition, state schema and diagram"
git push origin main
```

---

## Quick Recap

- A graph = **StateGraph** + **nodes** + **edges** + **START / END**
- The **state** is shared information; each node reads it and returns only what it changes
- **Tool-execution nodes** get real facts; the **model node** writes the reply
- A **grounded response** uses **only** the tool result, never a guess
- **Compile** → **invoke** → **visualize**: build it, run it, draw it
