"""
Day 3 - Tests for the lookup tools

Run from the project folder:
    pytest
"""

import pytest

from tools import get_ticket, get_order_status


# ---------------------------------------------------------------------------
# Fixtures: ready-made fake (synthetic) arguments for the tests
# ---------------------------------------------------------------------------
@pytest.fixture
def valid_ticket_args():
    return {"ticket_id": "T-1001"}


@pytest.fixture
def valid_order_args():
    return {"order_id": "O-9001"}


@pytest.fixture
def missing_args():
    return {}


# ---------------------------------------------------------------------------
# get_ticket tests
# ---------------------------------------------------------------------------
def test_ticket_valid(valid_ticket_args):
    result = get_ticket(valid_ticket_args)
    assert result["ok"] is True
    assert result["data"]["ticket_id"] == "T-1001"


def test_ticket_missing(missing_args):
    result = get_ticket(missing_args)
    assert result["ok"] is False
    assert result["error"] == "ticket_id is required"


def test_ticket_invalid():
    result = get_ticket({"ticket_id": "hello"})
    assert result["ok"] is False
    assert result["error"] == "ticket_id must look like T-1001"


def test_ticket_not_found():
    result = get_ticket({"ticket_id": "T-9999"})
    assert result["ok"] is False
    assert result["error"] == "Ticket T-9999 not found"


# ---------------------------------------------------------------------------
# get_order_status tests
# ---------------------------------------------------------------------------
def test_order_valid(valid_order_args):
    result = get_order_status(valid_order_args)
    assert result["ok"] is True
    assert result["data"]["status"] == "shipped"


def test_order_missing(missing_args):
    result = get_order_status(missing_args)
    assert result["ok"] is False
    assert result["error"] == "order_id is required"


def test_order_invalid():
    result = get_order_status({"order_id": "hello"})
    assert result["ok"] is False
    assert result["error"] == "order_id must look like O-9001"


def test_order_not_found():
    result = get_order_status({"order_id": "O-1234"})
    assert result["ok"] is False
    assert result["error"] == "Order O-1234 not found"
