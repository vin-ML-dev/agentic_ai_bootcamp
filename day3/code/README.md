# Customer Support Agent

An AI agent that investigates a support ticket, proposes a resolution, and (later in the course) carries out an approved update.

**Day 3 status:** Two lookup tools, `get_ticket` and `get_order_status`, check their arguments with Pydantic and return clear results or errors. pytest tests cover valid, missing, invalid, and not-found arguments.

## Project files

```
customer-support-agent/
├── graph.py                 # Day 1: starter LangGraph workflow
├── model_client.py          # Day 2: course API client
├── prompts.py               # Day 2: system prompt and tool description
├── compare_responses.py     # Day 2: ordinary response vs tool call
├── tools.py                 # Day 3: lookup tools, input rules, tool schemas
├── test_tools.py            # Day 3: fixtures and tests
├── data/
│   ├── sample_tickets.json  # synthetic (fake) tickets
│   └── sample_orders.json   # synthetic (fake) orders
├── requirements.txt         # Python packages
├── .env.example             # example settings, no real credentials
├── .gitignore               # keeps .env and secrets out of Git
└── README.md
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```

## Run

Try the tools:

```bash
python tools.py
```

```
Valid:     {'ok': True, 'data': {'order_id': 'O-9001', 'status': 'shipped'}}
Missing:   {'ok': False, 'error': 'order_id is required'}
Invalid:   {'ok': False, 'error': 'order_id must look like O-9001'}
Not found: {'ok': False, 'error': 'Order O-1234 not found'}
```

Run the tests:

```bash
pytest -v
```

```
8 passed
```
