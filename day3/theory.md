# Day 3: Define Tools and Validate Inputs

**What we learn today**
1. Python functions as agent tools
2. Tool names, descriptions, and parameter schemas
3. Validating arguments with Pydantic
4. Returning clear lookup results and errors
5. Writing and running simple pytest tests

---

## Words You Will Hear Today

| Word | Simple meaning |
|---|---|
| **Tool** | A Python function the agent can use, like `get_order_status()`. |
| **Lookup** | Finding and reading a record, without changing it. |
| **Tool name** | The name the model uses to ask for a tool, e.g. `get_order_status`. |
| **Tool description** | One sentence telling the model **what the tool does** and **when to use it**. |
| **Parameter** | An input a tool needs, e.g. `order_id`. |
| **Argument** | The actual value given for a parameter, e.g. `"O-9001"`. |
| **Schema** | Rules for the inputs: names, types, and which ones are required. |
| **Validation** | Checking that inputs follow the rules **before** using them. |
| **Pydantic** | A Python library that checks data for us. |
| **Valid** | Correct input, e.g. `order_id = "O-9001"`. |
| **Missing** | The input was not given at all. |
| **Invalid** | The input was given but is wrong, e.g. `order_id = "hello"`. |
| **Error** | A clear message saying what went wrong. |
| **Test** | A small piece of code that checks our code works correctly. |
| **pytest** | A Python tool that runs our tests and shows pass / fail. |
| **Fixture** | Ready-made fake data used in tests. |

---

## Where Day 3 Fits in Our Project

On Day 2, the model **asked** for a tool with some arguments.
Today we **build the tools** and make sure bad arguments are **caught safely**.

```
   ┌──────────────┐      ┌──────────────────┐      ┌──────────────────┐      ┌──────────────┐
   │    Model     │ ───► │  Tool call with  │ ───► │  VALIDATE the    │ ───► │  Run the     │
   │  asks for a  │      │  arguments       │      │  arguments       │      │  tool        │
   │  tool        │      │  order_id=O-9001 │      │  (Pydantic)      │      │  function    │
   └──────────────┘      └──────────────────┘      └──────────────────┘      └──────────────┘
                                                     Day 3 (today) ◄──────────────────┘
```

---

## 1. Python Functions as Agent Tools

- A **tool** is just a **normal Python function**.
- The agent uses tools to **get facts** it does not know.
- Today we build two **lookup** tools (they only read, never change records):

| Tool | What it does | Input |
|---|---|---|
| `get_ticket` | Finds a ticket | `ticket_id` |
| `get_order_status` | Finds the status of an order | `order_id` |

```python
def get_order_status(arguments):
    # arguments come from the model's tool call, e.g. {"order_id": "O-9001"}
    # find the order and return its status
    ...
```

```
   ┌──────────────┐   order_id = "O-9001"   ┌────────────────────┐   status = "shipped"   ┌──────────┐
   │    Agent     │ ──────────────────────► │  get_order_status  │ ─────────────────────► │  Agent   │
   └──────────────┘                         └────────────────────┘                        └──────────┘
```

> Lookup tools are **safe**: they only **read** records.

---

## 2. Tool Names, Descriptions, and Parameter Schemas

The model can't see our Python code. It only sees **three things** about each tool:

| Part | Purpose | Example |
|---|---|---|
| **Name** | What the tool is called | `get_order_status` |
| **Description** | What it does and when to use it | "Look up the current status of an order." |
| **Parameter schema** | What inputs it needs | `order_id`: text, required |

```
   ┌───────────────────────────────────────────────┐
   │  TOOL: get_order_status                       │  ◄── name
   ├───────────────────────────────────────────────┤
   │  Look up the current status of an order.      │  ◄── description
   ├───────────────────────────────────────────────┤
   │  order_id : text  (required)  e.g. O-9001     │  ◄── parameter schema
   └───────────────────────────────────────────────┘
```

**Tips for good tools**
- **Name:** short and clear, says the action → `get_order_status` ✅, `tool1` ❌
- **Description:** one simple sentence → helps the model **pick the right tool**
- **Schema:** list every input, its **type**, and whether it's **required**

> A clear name and description = the model picks the **right tool** more often.

---

## 3. Validating Arguments with Pydantic

### Why validate?

The model can make mistakes. It may send:

| Case | Example | Problem |
|---|---|---|
| ✅ **Valid** | `{"order_id": "O-9001"}` | None – all good |
| ❌ **Missing** | `{}` | `order_id` not given |
| ❌ **Invalid** | `{"order_id": "hello"}` | Wrong format |

> Never trust the arguments. **Check them first.**

### Pydantic in 3 steps

**Step 1: Describe the rules in a class**

```python
from pydantic import BaseModel, Field

class OrderStatusInput(BaseModel):
    order_id: str = Field(pattern=r"^O-\d{4}$")   # must look like O-9001
```

- `order_id: str` → must be **text**
- No default value → it is **required**
- `pattern` → must look like `O-` + 4 digits

**Step 2: Check the arguments**

```python
OrderStatusInput(order_id="O-9001")   # ✅ works
OrderStatusInput()                     # ❌ error: Field required
OrderStatusInput(order_id="hello")     # ❌ error: String should match pattern
```

**Step 3: Catch the error**

```python
from pydantic import ValidationError

try:
    OrderStatusInput(order_id="hello")
except ValidationError:
    print("Invalid order ID")
```

```
                     Arguments from the model
                               │
                               ▼
                   ┌───────────────────────┐
                   │  Pydantic checks the  │
                   │  rules                │
                   └─────┬───────────┬─────┘
                  VALID  │           │  MISSING / INVALID
                         ▼           ▼
            ┌──────────────────┐   ┌──────────────────────┐
            │ Run the tool     │   │ Stop and return a    │
            │                  │   │ clear error          │
            └──────────────────┘   └──────────────────────┘
```

---

## 4. Returning Clear Lookup Results and Errors

Every tool should answer in the **same simple shape**, so the agent always knows what happened.

**✅ Success – record found**

```python
{"ok": True, "data": {"order_id": "O-9001", "status": "shipped"}}
```

**❌ Error – something went wrong**

```python
{"ok": False, "error": "Order O-1234 not found"}
```

| Field | Meaning |
|---|---|
| `ok` | `True` = it worked, `False` = it failed |
| `data` | The record we found (only when `ok` is `True`) |
| `error` | A short, clear message (only when `ok` is `False`) |

### Good vs bad error messages

| ❌ Bad | ✅ Good |
|---|---|
| `"Error"` | `"Order O-1234 not found"` |
| `"Something went wrong"` | `"order_id must look like O-9001"` |
| A long Python crash message | `"ticket_id is required"` |

> A clear error helps the agent **fix the problem** (for example, ask the customer for the right order ID).

### The full tool flow

```
            ┌─────────────────────────┐
            │  get_order_status(...)  │
            └────────────┬────────────┘
                         ▼
            ┌─────────────────────────┐
            │  Are the arguments OK?  │── NO ──► {"ok": False, "error": "order_id must look like O-9001"}
            └────────────┬────────────┘
                         │ YES
                         ▼
            ┌─────────────────────────┐
            │  Is the order found?    │── NO ──► {"ok": False, "error": "Order O-1234 not found"}
            └────────────┬────────────┘
                         │ YES
                         ▼
          {"ok": True, "data": {"order_id": "O-9001", "status": "shipped"}}
```

---

## 5. Writing and Running Simple pytest Tests

### What is a test?

A **test** runs our code with a known input and checks we get the **expected** answer.
It's like a teacher checking answers against an **answer key**.

### Rules for pytest

- Test files start with `test_` → e.g. `test_tools.py`
- Test functions start with `test_` → e.g. `def test_valid_order():`
- Use `assert` to check the answer → if it's wrong, the test **fails**

```python
def test_valid_order():
    result = get_order_status({"order_id": "O-9001"})
    assert result["ok"] == True

def test_invalid_order():
    result = get_order_status({"order_id": "hello"})
    assert result["ok"] == False
```

### Fixtures: fake data for tests

- A **fixture** is ready-made **fake (synthetic) data** that tests can use.
- We use fake tickets and orders, **never real customer data**.

```python
import pytest

@pytest.fixture
def sample_order():
    return {"order_id": "O-9001", "status": "shipped"}

def test_order_has_status(sample_order):      # pytest gives the fixture to the test
    assert sample_order["status"] == "shipped"
```

### Run the tests

```bash
pytest
```

```
   ┌──────────┐      ┌────────────────────┐      ┌─────────────────────────┐
   │  pytest  │ ───► │ finds test_*.py    │ ───► │ runs every test_ func   │
   └──────────┘      │ files              │      └────────────┬────────────┘
                     └────────────────────┘                   ▼
                                                 ┌─────────────────────────┐
                                                 │  ✅ passed / ❌ failed  │
                                                 └─────────────────────────┘
```

Example output:

```
test_tools.py ........                  [100%]
8 passed in 0.03s
```

### What we test today

| Test case | Example input | Expected result |
|---|---|---|
| ✅ Valid | `order_id = "O-9001"` | `ok = True` with the order data |
| ❌ Missing | no `order_id` | `ok = False` with "order_id is required" |
| ❌ Invalid | `order_id = "hello"` | `ok = False` with "order_id must look like O-9001" |
| ❌ Not found | `order_id = "O-1234"` | `ok = False` with "Order O-1234 not found" |

We test **both tools** (`get_ticket` and `get_order_status`) with all four cases.

---

## Hands-on

**Our Day 3 files**

| File | What it does |
|---|---|
| `tools.py` | Pydantic input rules, the two tools, and the tool schemas the model sees |
| `data/sample_orders.json` | Fake (synthetic) orders for `get_order_status` |
| `test_tools.py` | Fixtures and tests for valid, missing, invalid, and not-found arguments |

**Steps**

1. Install the packages: `pip install -r requirements.txt`
2. Open `tools.py` and find:
   - the **input rules**: `TicketInput` and `OrderStatusInput`
   - the **tools**: `get_ticket()` and `get_order_status()`
   - the **schemas** the model sees: `TOOLS`
3. Try the tools:
   ```bash
   python tools.py
   ```
   ```
   Valid:     {'ok': True, 'data': {'order_id': 'O-9001', 'status': 'shipped'}}
   Missing:   {'ok': False, 'error': 'order_id is required'}
   Invalid:   {'ok': False, 'error': 'order_id must look like O-9001'}
   Not found: {'ok': False, 'error': 'Order O-1234 not found'}
   ```
4. Open `test_tools.py` and find the **fixtures** (`valid_ticket_args`, `valid_order_args`, `missing_args`)
5. Run the tests:
   ```bash
   pytest -v
   ```
6. Make sure all **8 tests pass**
7. Try it: change `"shipped"` to `"delivered"` in `test_order_valid`, run `pytest` again, and watch the test **fail**. Then change it back

---

## Git: Commit and Push

Commit the tool definitions, schemas, fixtures, and tests.

```bash
git add tools.py test_tools.py data/sample_orders.json requirements.txt .gitignore
git status                        # make sure .env is NOT in the list
git commit -m "Day 3: tools, schemas, fixtures and tests"
git push origin main
```

---

## Quick Recap

- A **tool** is a normal Python function the agent can use
- The model sees only the tool's **name**, **description**, and **parameter schema**
- **Pydantic** checks arguments: **valid** ✅, **missing** ❌, **invalid** ❌
- Tools return a clear result: `{"ok": True, "data": ...}` or `{"ok": False, "error": ...}`
- **pytest** runs `test_` functions; `assert` checks the answer
- **Fixtures** give tests fake data, never real customer data
