"""
Day 4 - Lookup tests for the read-only tools

No need to start the backend: the fixture connects our tools
straight to the backend app using FastAPI's TestClient.

Run from the project folder:
    pytest -v
"""

import httpx
import pytest
from fastapi.testclient import TestClient

import support_client
from backend.database import get_record
from backend.main import app
from tools import get_ticket, get_order_status, get_delivery, get_policy


# ---------------------------------------------------------------------------
# Fixture: connect the tools to the practice backend for every test
# ---------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def backend(monkeypatch):
    test_client = TestClient(app, headers={"X-API-Key": support_client.SUPPORT_API_KEY})
    monkeypatch.setattr(support_client, "client", test_client)


# ---------------------------------------------------------------------------
# Valid lookups
# ---------------------------------------------------------------------------
def test_get_ticket():
    result = get_ticket({"ticket_id": "T-1002"})
    assert result["ok"] is True
    assert result["data"]["order_id"] == "O-9002"


def test_get_order_status():
    result = get_order_status({"order_id": "O-9002"})
    assert result["ok"] is True
    assert result["data"]["status"] == "delayed"


def test_get_delivery():
    result = get_delivery({"order_id": "O-9002"})
    assert result["ok"] is True
    assert result["data"]["days_late"] == 3


def test_get_policy():
    result = get_policy({"policy_id": "delivery-delay"})
    assert result["ok"] is True
    assert "escalate" in result["data"]["rule"]


# ---------------------------------------------------------------------------
# Tool results match the stored records in the database
# ---------------------------------------------------------------------------
def test_result_matches_stored_record():
    result = get_order_status({"order_id": "O-9001"})
    stored = get_record("orders", "order_id", "O-9001")
    assert result["data"] == stored


# ---------------------------------------------------------------------------
# Failed lookups
# ---------------------------------------------------------------------------
def test_order_not_found():
    result = get_order_status({"order_id": "O-1234"})
    assert result["ok"] is False
    assert result["error"] == "Order O-1234 not found"


def test_invalid_argument():
    result = get_order_status({"order_id": "hello"})
    assert result["ok"] is False
    assert result["error"] == "order_id must look like O-9001"


def test_missing_argument():
    result = get_delivery({})
    assert result["ok"] is False
    assert result["error"] == "order_id is required"


def test_wrong_api_key(monkeypatch):
    monkeypatch.setattr(support_client, "client", TestClient(app, headers={"X-API-Key": "wrong-key"}))
    result = get_ticket({"ticket_id": "T-1001"})
    assert result["ok"] is False
    assert result["error"] == "Invalid API key"


def test_backend_not_reachable(monkeypatch):
    # Nothing is running on port 1, so the request fails
    monkeypatch.setattr(support_client, "client", httpx.Client(base_url="http://127.0.0.1:1", timeout=1))
    result = get_ticket({"ticket_id": "T-1001"})
    assert result["ok"] is False
    assert result["error"] == "Support system is not reachable"


def test_endpoint_not_allowed():
    result = support_client.call_support_api("/refunds/R-1")
    assert result["ok"] is False
    assert result["error"] == "Endpoint /refunds/R-1 is not allowed"
