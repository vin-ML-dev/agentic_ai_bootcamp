"""
Practice backend - Database (SQLite)

Creates backend/support.db with fake (synthetic) records the first time it runs.
Delete support.db any time to start again with fresh records.
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "support.db"


# ---------------------------------------------------------------------------
# Synthetic records
# ---------------------------------------------------------------------------
TICKETS = [
    {"ticket_id": "T-1001", "customer_id": "C-501", "order_id": "O-9001",
     "message": "Hi, what is the status of my order O-9001?"},
    {"ticket_id": "T-1002", "customer_id": "C-502", "order_id": "O-9002",
     "message": "My delivery is late. It was supposed to arrive 3 days ago."},
    {"ticket_id": "T-1003", "customer_id": "C-503", "order_id": "O-9003",
     "message": "Any update on my previous ticket? I am following up."},
    {"ticket_id": "T-1004", "customer_id": "C-504", "order_id": None,
     "message": "Where is my order?"},
]

ORDERS = [
    {"order_id": "O-9001", "customer_id": "C-501", "status": "shipped"},
    {"order_id": "O-9002", "customer_id": "C-502", "status": "delayed"},
    {"order_id": "O-9003", "customer_id": "C-503", "status": "delivered"},
]

DELIVERIES = [
    {"order_id": "O-9001", "delivery_status": "in transit", "days_late": 0},
    {"order_id": "O-9002", "delivery_status": "delayed", "days_late": 3},
    {"order_id": "O-9003", "delivery_status": "delivered", "days_late": 0},
]

POLICIES = [
    {"policy_id": "delivery-delay",
     "rule": "If a delivery is more than 2 days late, escalate the ticket."},
]


# ---------------------------------------------------------------------------
# Create the database (only if it does not exist yet)
# ---------------------------------------------------------------------------
def init_database():
    if DB_PATH.exists():
        return

    conn = sqlite3.connect(DB_PATH)

    conn.execute("CREATE TABLE tickets (ticket_id TEXT PRIMARY KEY, customer_id TEXT, order_id TEXT, message TEXT)")
    conn.execute("CREATE TABLE orders (order_id TEXT PRIMARY KEY, customer_id TEXT, status TEXT)")
    conn.execute("CREATE TABLE deliveries (order_id TEXT PRIMARY KEY, delivery_status TEXT, days_late INTEGER)")
    conn.execute("CREATE TABLE policies (policy_id TEXT PRIMARY KEY, rule TEXT)")

    conn.executemany("INSERT INTO tickets VALUES (:ticket_id, :customer_id, :order_id, :message)", TICKETS)
    conn.executemany("INSERT INTO orders VALUES (:order_id, :customer_id, :status)", ORDERS)
    conn.executemany("INSERT INTO deliveries VALUES (:order_id, :delivery_status, :days_late)", DELIVERIES)
    conn.executemany("INSERT INTO policies VALUES (:policy_id, :rule)", POLICIES)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Read one record (returns a dict, or None if not found)
# ---------------------------------------------------------------------------
def get_record(table: str, id_column: str, record_id: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # rows behave like dictionaries

    # table and id_column come from our own code, never from the user
    row = conn.execute(f"SELECT * FROM {table} WHERE {id_column} = ?", (record_id,)).fetchone()
    conn.close()

    return dict(row) if row else None
