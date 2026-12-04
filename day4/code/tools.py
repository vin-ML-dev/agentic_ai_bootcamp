"""
Day 4 - Read-only tools connected to the practice backend

Four lookup tools (they only READ records, never change them):
    get_ticket(arguments)        -> GET /tickets/{ticket_id}
    get_order_status(arguments)  -> GET /orders/{order_id}
    get_delivery(arguments)      -> GET /deliveries/{order_id}
    get_policy(arguments)        -> GET /policies/{policy_id}

Each tool:
    1. checks its arguments with Pydantic (Day 3)
    2. calls the support API (Day 4)
and returns {"ok": True, "data": {...}} or {"ok": False, "error": "..."}
"""

from pydantic import BaseModel, Field, ValidationError

from support_client import call_support_api


# ---------------------------------------------------------------------------
# 1. Input rules (Pydantic)
# ---------------------------------------------------------------------------
class TicketInput(BaseModel):
    ticket_id: str = Field(pattern=r"^T-\d{4}$", description="Ticket ID, e.g. T-1001")


class OrderInput(BaseModel):
    order_id: str = Field(pattern=r"^O-\d{4}$", description="Order ID, e.g. O-9001")


class PolicyInput(BaseModel):
    policy_id: str = Field(pattern=r"^[a-z-]+$", description="Policy ID, e.g. delivery-delay")


# ---------------------------------------------------------------------------
# 2. Tools
# ---------------------------------------------------------------------------
def get_ticket(arguments: dict) -> dict:
    try:
        args = TicketInput(**arguments)
    except ValidationError as e:
        if e.errors()[0]["type"] == "missing":
            return {"ok": False, "error": "ticket_id is required"}
        return {"ok": False, "error": "ticket_id must look like T-1001"}

    return call_support_api(f"/tickets/{args.ticket_id}")


def get_order_status(arguments: dict) -> dict:
    try:
        args = OrderInput(**arguments)
    except ValidationError as e:
        if e.errors()[0]["type"] == "missing":
            return {"ok": False, "error": "order_id is required"}
        return {"ok": False, "error": "order_id must look like O-9001"}

    return call_support_api(f"/orders/{args.order_id}")


def get_delivery(arguments: dict) -> dict:
    try:
        args = OrderInput(**arguments)
    except ValidationError as e:
        if e.errors()[0]["type"] == "missing":
            return {"ok": False, "error": "order_id is required"}
        return {"ok": False, "error": "order_id must look like O-9001"}

    return call_support_api(f"/deliveries/{args.order_id}")


def get_policy(arguments: dict) -> dict:
    try:
        args = PolicyInput(**arguments)
    except ValidationError as e:
        if e.errors()[0]["type"] == "missing":
            return {"ok": False, "error": "policy_id is required"}
        return {"ok": False, "error": "policy_id must look like delivery-delay"}

    return call_support_api(f"/policies/{args.policy_id}")


# ---------------------------------------------------------------------------
# 3. What the model sees: name + description + parameter schema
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
            "parameters": OrderInput.model_json_schema(),
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_delivery",
            "description": "Look up delivery details for an order, including how many days late it is.",
            "parameters": OrderInput.model_json_schema(),
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_policy",
            "description": "Look up a support policy (a shop rule) by its policy ID.",
            "parameters": PolicyInput.model_json_schema(),
        },
    },
]


# ---------------------------------------------------------------------------
# Try the tools (start the backend first): python tools.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Ticket:    ", get_ticket({"ticket_id": "T-1002"}))
    print("Order:     ", get_order_status({"order_id": "O-9002"}))
    print("Delivery:  ", get_delivery({"order_id": "O-9002"}))
    print("Policy:    ", get_policy({"policy_id": "delivery-delay"}))
    print()
    print("Not found: ", get_order_status({"order_id": "O-1234"}))
    print("Invalid:   ", get_order_status({"order_id": "hello"}))
    print("Not allowed:", call_support_api("/refunds/R-1"))
