# Customer Support Agent

An AI agent that investigates a support ticket, proposes a resolution, and (later in the course) carries out an approved update.

**Day 4 status:** The supplied practice backend (FastAPI + SQLite) runs with fake records. Four read-only tools look up tickets, orders, deliveries, and policies through its API, and always return a clear result or a clear error.

## Project files

```
customer-support-agent/
├── backend/                 # Day 4: supplied practice backend (sandbox)
│   ├── main.py              #   support API: read endpoints + API key check
│   └── database.py          #   SQLite database with fake records
├── support_client.py        # Day 4: calls the support API with httpx
├── tools.py                 # Day 3-4: read-only tools (check input, call backend)
├── test_tools.py            # Day 4: lookup tests
├── graph.py                 # Day 1: starter LangGraph workflow
├── model_client.py          # Day 2: course API client
├── prompts.py               # Day 2: system prompt and tool
├── compare_responses.py     # Day 2: ordinary response vs tool call
├── data/sample_tickets.json # synthetic tickets used by Day 1-2 scripts
├── requirements.txt         # Python packages
├── .env.example             # example settings, no real credentials
├── .gitignore               # keeps .env and *.db out of Git
└── README.md
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```

## Run

1. Start the practice backend (keep this terminal open):

```bash
uvicorn backend.main:app --reload
```

Open http://localhost:8000/docs to see and try every endpoint.

2. In a new terminal, try the read-only tools:

```bash
python tools.py
```

3. Run the lookup tests (the backend does not need to be running):

```bash
pytest -v
```

```
11 passed
```

## Practice backend endpoints

Every request needs the `X-API-Key` header.

| Endpoint | Returns |
|---|---|
| `GET /tickets/{ticket_id}` | One ticket |
| `GET /orders/{order_id}` | One order |
| `GET /deliveries/{order_id}` | Delivery details for an order |
| `GET /policies/{policy_id}` | One policy |
