"""
Day 3 - Agent tools with input validation

Two lookup tools (they only READ records, never change them):
    get_ticket(arguments)        -> find a ticket
    get_order_status(arguments)  -> find an order's status

Every tool returns the same simple shape:
    success: {"ok": True,  "data": {...}}
    error:   {"ok": False, "error": "clear message"}
"""

import json
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError


# ---------------------------------------------------------------------------
# 1. Input rules (Pydantic)
# ---------------------------------------------------------------------------
class TicketInput(BaseModel):
    ticket_id: str = Field(pattern=r"^T-\d{4}$", description="Ticket ID, e.g. T-1001")


class OrderStatusInput(BaseModel):
    order_id: str = Field(pattern=r"^O-\d{4}$", description="Order ID, e.g. O-9001")


# ---------------------------------------------------------------------------
# 2. Tools (normal Python functions)
# ---------------------------------------------------------------------------
def get_ticket(arguments: dict) -> dict:
    # Step 1: check the arguments
    try:
        args = TicketInput(**arguments)
    except ValidationError as e:
        if e.errors()[0]["type"] == "missing":
            return {"ok": False, "error": "ticket_id is required"}
        return {"ok": False, "error": "ticket_id must look like T-1001"}

    # Step 2: find the ticket
    tickets = json.loads(Path("data/sample_tickets.json").read_text())
    for ticket in tickets:
        if ticket["ticket_id"] == args.ticket_id:
            return {"ok": True, "data": ticket}

    # Step 3: not found
    return {"ok": False, "error": f"Ticket {args.ticket_id} not found"}


def get_order_status(arguments: dict) -> dict:
    # Step 1: check the arguments
    try:
        args = OrderStatusInput(**arguments)
    except ValidationError as e:
        if e.errors()[0]["type"] == "missing":
            return {"ok": False, "error": "order_id is required"}
        return {"ok": False, "error": "order_id must look like O-9001"}

    # Step 2: find the order
    orders = json.loads(Path("data/sample_orders.json").read_text())
    for order in orders:
        if order["order_id"] == args.order_id:
            return {"ok": True, "data": {"order_id": order["order_id"], "status": order["status"]}}

    # Step 3: not found
    return {"ok": False, "error": f"Order {args.order_id} not found"}


# ---------------------------------------------------------------------------
# 3. What the model sees: name + description + parameter schema
#    Pydantic writes the parameter schema for us with model_json_schema()
# ---------------------------------------------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_ticket",
            "description": "Look up a support ticket by its ticket ID.",
            "parameters": TicketInput.model_json_schema(),
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Look up the current status of an order by its order ID.",
            "parameters": OrderStatusInput.model_json_schema(),
        },
    },
]


# ---------------------------------------------------------------------------
# Try the tools: python tools.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Valid:    ", get_order_status({"order_id": "O-9001"}))
    print("Missing:  ", get_order_status({}))
    print("Invalid:  ", get_order_status({"order_id": "hello"}))
    print("Not found:", get_order_status({"order_id": "O-1234"}))
    print()
    print("Schema the model sees:", TOOLS[1]["function"]["parameters"])
