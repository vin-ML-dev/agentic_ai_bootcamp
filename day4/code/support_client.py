"""
Day 4 - Support API client

call_support_api(path) sends a GET request to the practice backend and
always returns the same simple shape:
    success: {"ok": True,  "data": {...}}
    failure: {"ok": False, "error": "clear message"}
"""

import os

import httpx
from dotenv import load_dotenv

load_dotenv()

# Configuration (from .env)
SUPPORT_API_URL = os.getenv("SUPPORT_API_URL")
SUPPORT_API_KEY = os.getenv("SUPPORT_API_KEY")
ALLOWED_ENDPOINTS = os.getenv("ALLOWED_ENDPOINTS").split(",")  # e.g. ["/tickets", "/orders", ...]

# One client for all requests: base URL + API key header + 5 second timeout
client = httpx.Client(
    base_url=SUPPORT_API_URL,
    headers={"X-API-Key": SUPPORT_API_KEY},
    timeout=5,
)


def call_support_api(path: str) -> dict:
    # 1. Only call endpoints from the allowed list
    if not any(path.startswith(endpoint + "/") for endpoint in ALLOWED_ENDPOINTS):
        return {"ok": False, "error": f"Endpoint {path} is not allowed"}

    # 2. Send the request
    try:
        response = client.get(path)
    except httpx.HTTPError:  # backend not running, too slow, network problem
        return {"ok": False, "error": "Support system is not reachable"}

    # 3. Normalize the answer
    if response.status_code == 200:
        return {"ok": True, "data": response.json()}
    if response.status_code in (401, 404):
        return {"ok": False, "error": response.json()["detail"]}  # e.g. "Order O-1234 not found"
    return {"ok": False, "error": f"Support system error (status {response.status_code})"}
