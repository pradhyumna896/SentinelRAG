"""HTTP client helper for the SentinelRAG Streamlit UI."""

import os
from typing import Any

import httpx


def get_api_base_url() -> str:
    """Return the SentinelRAG API base URL from environment or local default."""
    return os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def query_api(
    question: str,
    api_base_url: str | None = None,
    timeout: float = 120.0,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    """Send a security question to POST /v1/query and return the parsed JSON response."""
    base_url = (api_base_url or get_api_base_url()).rstrip("/")
    with httpx.Client(base_url=base_url, timeout=timeout, transport=transport) as client:
        response = client.post("/v1/query", json={"question": question})
        response.raise_for_status()
        return dict(response.json())
