# Day 4: Connect Tools to the Sandbox System

**What we learn today**
1. Exploring the supplied backend code and synthetic records
2. Calling the support API from Python
3. Reading ticket, order, delivery, and policy information
4. Handling failed lookups and normalizing tool results
5. Keeping service credentials and allowed endpoints in configuration

---

## Words You Will Hear Today

| Word | Simple meaning |
|---|---|
| **Backend** | A program running in the background that stores data and answers requests. |
| **Sandbox** | A safe practice copy of a real system. Mistakes here hurt no one. |
| **Practice backend** | Our sandbox support system, with fake tickets, orders, deliveries, and policies. |
| **API** | A set of addresses our code can call to ask the backend for data. |
| **Endpoint** | One address in the API, e.g. `/orders/O-9001`. |
| **Base URL** | The start of every address, e.g. `http://localhost:8000`. |
| **localhost** | "This computer". The backend runs on your own laptop. |
| **Request** | Our code asking the backend for something. |
| **Response** | The backend's answer. |
| **GET** | A request that only **reads** data. |
| **Status code** | A number in the response saying what happened, e.g. `200` = OK, `404` = not found. |
| **JSON** | The text format the backend uses to send data. Looks like a Python dictionary. |
| **httpx** | A Python library for sending requests to an API. |
| **Header** | Extra information sent with a request, like our API key. |
| **Service credentials** | The secret key our code uses to prove it may use the backend. |
| **Database** | Where the backend stores its records. Ours is a small **SQLite** file. |
| **Normalize** | Turn every answer into the **same simple shape**. |

---

## Where Day 4 Fits in Our Project

On Day 3, our tools read data from **JSON files**.
Today, our tools read data from the **practice backend** through its **API**, the same way a real support system works.

```
   Day 3                                    Day 4
   ┌──────────────┐                         ┌──────────────┐
   │    Tool      │                         │    Tool      │
   └──────┬───────┘                         └──────┬───────┘
          ▼                                        ▼  HTTP request (httpx)
   ┌──────────────┐                         ┌──────────────────────┐
   │  JSON file   │                         │  Practice backend    │
   │  on disk     │                         │  (support API)       │
   └──────────────┘                         └──────────┬───────────┘
                                                       ▼
                                            ┌──────────────────────┐
                                            │  Database (SQLite)   │
                                            └──────────────────────┘
```

---

## 1. The Supplied Practice Backend

### What is it?

- A **ready-made support system** given to you. You don't build it, you **run it and use it**.
- It works like a real company's support system, but with **fake (synthetic) data**.
- It is a **sandbox**: you can practice safely, with **no real customers**.
- It is built with **FastAPI** (a Python web framework) and stores records in **SQLite**.

### What's inside?

| Part | What it gives us | When we use it |
|---|---|---|
| **Synthetic records** | Fake tickets, orders, deliveries, and policies | Today |
| **Read endpoints** | Addresses to **look up** records | Today |
| **Approved update endpoints** | The **only allowed** ways to change a record | Added later in the course |
| **Audit records** | A diary of **every change** made | Added later in the course |
| **Fault controls** | Switches to **practice failures** on purpose | Added later in the course |

> Today we only **read** records. We do **not** change anything.

### The backend files

```
backend/
├── main.py       # the support API: endpoints + API key check
├── database.py   # creates the SQLite database with fake records
└── support.db    # the database file (created when the backend first runs)
```

💡 Delete `backend/support.db` any time to start again with fresh records.

### The synthetic records

**Tickets**

| ticket_id | order_id | Customer says |
|---|---|---|
| T-1001 | O-9001 | What is the status of my order? |
| T-1002 | O-9002 | My delivery is late |
| T-1003 | O-9003 | Any update on my previous ticket? |
| T-1004 | – | Where is my order? |

**Orders**

| order_id | status |
|---|---|
| O-9001 | shipped |
| O-9002 | delayed |
| O-9003 | delivered |

**Deliveries** (the journey of each order)

| order_id | delivery status | days late |
|---|---|---|
| O-9001 | in transit | 0 |
| O-9002 | delayed | 3 |
| O-9003 | delivered | 0 |

**Policies** (the shop's rules)

| policy_id | Rule |
|---|---|
| `delivery-delay` | If a delivery is more than 2 days late, escalate the ticket. |

### The read endpoints

| Endpoint | What it returns | Example |
|---|---|---|
| `GET /tickets/{ticket_id}` | One ticket | `/tickets/T-1001` |
| `GET /orders/{order_id}` | One order | `/orders/O-9001` |
| `GET /deliveries/{order_id}` | Delivery details for an order | `/deliveries/O-9002` |
| `GET /policies/{policy_id}` | One policy | `/policies/delivery-delay` |

### Run the backend

```bash
uvicorn backend.main:app --reload
```

- The backend now runs at **http://localhost:8000**
- Open **http://localhost:8000/docs** in your browser to **see and try every endpoint**
- Keep this terminal **open** while you work. If you close it, the backend stops.

---

## 2. API Basics

### How a request works

```
   ┌──────────────┐   1. Request                       ┌──────────────────┐
   │              │   GET /orders/O-9001               │                  │
   │  Our Python  │   + API key (header)               │  Practice        │
   │  code        │ ─────────────────────────────────► │  backend         │
   │  (httpx)     │                                    │                  │
   │              │ ◄───────────────────────────────── │                  │
   └──────────────┘   2. Response                      └──────────────────┘
                      status: 200
                      body:   {"order_id": "O-9001", "status": "shipped"}
```

### A full address

```
   http://localhost:8000/orders/O-9001
   └──────── base URL ──┘└── endpoint ─┘
```

### Status codes we will see

| Code | Meaning | Example |
|---|---|---|
| `200` | ✅ OK – here is your data | Order found |
| `401` | ❌ Not allowed – wrong or missing API key | Forgot the key |
| `404` | ❌ Not found – no such record | `/orders/O-1234` |
| `500` | ❌ The backend had a problem | Backend error |

> Rule of thumb: **2xx = success**, **4xx = our request was wrong**, **5xx = the backend failed**.

---

## 3. Calling the Support API from Python

We use **httpx** to send requests.

```python
import httpx

response = httpx.get(
    "http://localhost:8000/orders/O-9001",
    headers={"X-API-Key": "your-key-here"},   # our service credential
    timeout=5,                                 # don't wait more than 5 seconds
)

print(response.status_code)   # 200
print(response.json())        # {'order_id': 'O-9001', 'status': 'shipped'}
```

| Line | What it does |
|---|---|
| `httpx.get(...)` | Sends a **GET** request (read only) |
| `headers=...` | Sends our **API key** so the backend lets us in |
| `timeout=5` | Stops waiting if the backend doesn't answer in 5 seconds |
| `response.status_code` | The **status code**, e.g. `200` |
| `response.json()` | The data, as a **Python dictionary** |

---

## 4. Reading Ticket, Order, Delivery, and Policy Information

We build one **read-only tool** for each kind of record:

| Tool | Endpoint it calls | Question it answers |
|---|---|---|
| `get_ticket` | `/tickets/{ticket_id}` | What did the customer ask? |
| `get_order_status` | `/orders/{order_id}` | What is the order's status? |
| `get_delivery` | `/deliveries/{order_id}` | Is the delivery late? By how many days? |
| `get_policy` | `/policies/{policy_id}` | What does the shop's rule say? |

### How the tools work together for one ticket

```
   T-1002: "My delivery is late"
              │
              ▼
   ┌────────────────────┐
   │  get_ticket        │ ──► order_id = O-9002
   └─────────┬──────────┘
             ▼
   ┌────────────────────┐
   │  get_order_status  │ ──► status = delayed
   └─────────┬──────────┘
             ▼
   ┌────────────────────┐
   │  get_delivery      │ ──► 3 days late
   └─────────┬──────────┘
             ▼
   ┌────────────────────┐
   │  get_policy        │ ──► "More than 2 days late → escalate"
   └─────────┬──────────┘
             ▼
   Facts are ready. (Later, the agent uses them to propose an escalation.)
```

> These tools only **read**. They never change a record.

---

## 5. Handling Failed Lookups and Normalizing Tool Results

### Things that can go wrong

| Problem | What happens | Example |
|---|---|---|
| Record doesn't exist | Status `404` | `/orders/O-1234` |
| Wrong or missing API key | Status `401` | Key not set in `.env` |
| Backend has an error | Status `500` | Backend bug |
| Backend not running | Python raises `httpx.ConnectError` | Forgot to start `uvicorn` |
| Backend too slow | Python raises `httpx.TimeoutException` | No answer in 5 seconds |

### Normalize: always the same shape

The backend can answer in many ways. Our tools turn **every** answer into the **same simple shape** we used on Day 3:

| Result | Shape |
|---|---|
| ✅ Success | `{"ok": True, "data": {...}}` |
| ❌ Failure | `{"ok": False, "error": "clear message"}` |

So the agent **never** has to read status codes or Python errors. It only checks `ok`.

```
                     ┌──────────────────────┐
                     │  Send the request    │
                     └──────────┬───────────┘
                                ▼
                     ┌──────────────────────┐
                     │ Backend reachable?   │── NO ──► {"ok": False, "error": "Support system is not reachable"}
                     └──────────┬───────────┘
                                │ YES
                                ▼
                     ┌──────────────────────┐
                     │  Status code?        │
                     └──┬───────┬────────┬──┘
                   200  │   404 │        │ other
                        ▼       ▼        ▼
         {"ok": True,     {"ok": False,      {"ok": False,
          "data": {...}}   "error": "Order    "error": "Support system
                            O-1234 not         error (status 500)"}
                            found"}
```

### Example: the API client and one tool

**Step 1 – one function talks to the backend** (`support_client.py`):

```python
def call_support_api(path):
    # 1. Only call endpoints from the allowed list
    if not any(path.startswith(endpoint + "/") for endpoint in ALLOWED_ENDPOINTS):
        return {"ok": False, "error": f"Endpoint {path} is not allowed"}

    # 2. Send the request
    try:
        response = client.get(path)
    except httpx.HTTPError:
        return {"ok": False, "error": "Support system is not reachable"}

    # 3. Normalize the answer
    if response.status_code == 200:
        return {"ok": True, "data": response.json()}
    if response.status_code in (401, 404):
        return {"ok": False, "error": response.json()["detail"]}
    return {"ok": False, "error": f"Support system error (status {response.status_code})"}
```

**Step 2 – each tool checks its input, then calls the backend** (`tools.py`):

```python
def get_order_status(arguments):
    try:
        args = OrderInput(**arguments)            # Day 3: check the input
    except ValidationError:
        return {"ok": False, "error": "order_id must look like O-9001"}

    return call_support_api(f"/orders/{args.order_id}")   # Day 4: ask the backend
```

---

## 6. Keeping Credentials and Allowed Endpoints in Configuration

### Service credentials

- The backend needs an **API key** for every request.
- The key is a **secret**, so it lives in `.env`, **never** in the code.

```
# .env  (never commit)
SUPPORT_API_URL=http://localhost:8000
SUPPORT_API_KEY=your-real-key
```

```
# .env.example  (safe to commit)
SUPPORT_API_URL=http://localhost:8000
SUPPORT_API_KEY=your-support-api-key-here
```

### Allowed endpoints

- We write down the **only endpoints** our tools are allowed to call.
- If code tries any other endpoint, the tool **refuses**.
- This keeps the agent **safe**: today it can only **read**.

```
ALLOWED_ENDPOINTS=/tickets,/orders,/deliveries,/policies
```

```
   Tool wants to call /orders/O-9001  ──► in the allowed list?  ── YES ──► send request ✅
   Tool wants to call /refunds/R-1    ──► in the allowed list?  ── NO  ──► refuse ❌
```

### What goes to GitHub?

| File | Upload to GitHub? | Why |
|---|---|---|
| Backend starter code | ✅ Yes | Everyone needs it |
| Tool client code | ✅ Yes | Our work |
| `.env.example` | ✅ Yes | Shows setting names, no real secrets |
| Lookup tests | ✅ Yes | Our work |
| `.env` | ❌ Never | Has the real API key |
| Database file (`*.db`) | ❌ Never | Created when the backend runs; can be rebuilt any time |

> Our `.gitignore` already blocks `.env` and `*.db`.

---

## Hands-on

**Our Day 4 files**

| File | What it does |
|---|---|
| `backend/main.py` | The supplied practice backend: read endpoints + API key check |
| `backend/database.py` | Creates the SQLite database with fake records |
| `support_client.py` | Calls the support API with httpx and normalizes every answer |
| `tools.py` | The four read-only tools: check input, then call the backend |
| `test_tools.py` | Lookup tests |

**Steps**

1. Install the new packages: `pip install -r requirements.txt`
2. Add the backend settings to your `.env` (copy them from `.env.example`):
   ```
   SUPPORT_API_URL=http://localhost:8000
   SUPPORT_API_KEY=your-support-api-key-here
   ALLOWED_ENDPOINTS=/tickets,/orders,/deliveries,/policies
   ```
3. Start the practice backend (keep this terminal open):
   ```bash
   uvicorn backend.main:app --reload
   ```
4. Open **http://localhost:8000/docs** → click `GET /orders/{order_id}` → **Try it out** → type `O-9001` in `order_id` and your API key in `x-api-key` → **Execute**
5. In a **new terminal**, run the four read-only tools:
   ```bash
   python tools.py
   ```
   ```
   Ticket:     {'ok': True, 'data': {'ticket_id': 'T-1002', ..., 'order_id': 'O-9002', ...}}
   Order:      {'ok': True, 'data': {'order_id': 'O-9002', 'customer_id': 'C-502', 'status': 'delayed'}}
   Delivery:   {'ok': True, 'data': {'order_id': 'O-9002', 'delivery_status': 'delayed', 'days_late': 3}}
   Policy:     {'ok': True, 'data': {'policy_id': 'delivery-delay', 'rule': 'If a delivery is more than 2 days late, ...'}}

   Not found:  {'ok': False, 'error': 'Order O-1234 not found'}
   Invalid:    {'ok': False, 'error': 'order_id must look like O-9001'}
   Not allowed: {'ok': False, 'error': 'Endpoint /refunds/R-1 is not allowed'}
   ```
6. **Compare** the results with the **stored records** (the tables in section 1). Do they match?
7. Stop the backend (**Ctrl + C**) and run `python tools.py` again → `Support system is not reachable`
8. Run the lookup tests (the backend does **not** need to be running):
   ```bash
   pytest -v
   ```
   All **11 tests** should pass.

---

## Git: Commit and Push

Commit the backend starter code, tool clients, safe configuration examples, and lookup tests — **without credentials or database files**.

```bash
git add backend/main.py backend/database.py support_client.py tools.py test_tools.py .env.example requirements.txt
git status                        # make sure .env and backend/support.db are NOT in the list
git commit -m "Day 4: backend starter, tool clients and lookup tests"
git push origin main
```

---

## Quick Recap

- The **practice backend** is a safe sandbox with **fake** tickets, orders, deliveries, and policies
- An **API** is a set of **endpoints**; we call them with **httpx**
- **Status codes** tell us what happened: `200` OK, `401` not allowed, `404` not found, `500` backend error
- Four **read-only tools**: `get_ticket`, `get_order_status`, `get_delivery`, `get_policy`
- Every tool returns the **same shape**: `{"ok": True, "data": ...}` or `{"ok": False, "error": ...}`
- The **API key** and **allowed endpoints** live in **configuration**, never in the code
- Never commit `.env` or database files
