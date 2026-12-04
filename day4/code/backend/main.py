"""
Practice backend - Support API (FastAPI)

A safe sandbox support system with fake records.
Read-only endpoints (Day 4):
    GET /tickets/{ticket_id}
    GET /orders/{order_id}
    GET /deliveries/{order_id}
    GET /policies/{policy_id}

Every request must send the API key in the "X-API-Key" header.

Run (from the project folder):
    uvicorn backend.main:app --reload
Then open http://localhost:8000/docs
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException

from backend.database import init_database, get_record

load_dotenv()
API_KEY = os.getenv("SUPPORT_API_KEY")

init_database()  # create support.db with fake records if it does not exist

app = FastAPI(title="Practice Support Backend")


def check_api_key(x_api_key: str | None):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/tickets/{ticket_id}")
def read_ticket(ticket_id: str, x_api_key: str | None = Header(default=None)):
    check_api_key(x_api_key)
    record = get_record("tickets", "ticket_id", ticket_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return record


@app.get("/orders/{order_id}")
def read_order(order_id: str, x_api_key: str | None = Header(default=None)):
    check_api_key(x_api_key)
    record = get_record("orders", "order_id", order_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    return record


@app.get("/deliveries/{order_id}")
def read_delivery(order_id: str, x_api_key: str | None = Header(default=None)):
    check_api_key(x_api_key)
    record = get_record("deliveries", "order_id", order_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Delivery for order {order_id} not found")
    return record


@app.get("/policies/{policy_id}")
def read_policy(policy_id: str, x_api_key: str | None = Header(default=None)):
    check_api_key(x_api_key)
    record = get_record("policies", "policy_id", policy_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Policy {policy_id} not found")
    return record
