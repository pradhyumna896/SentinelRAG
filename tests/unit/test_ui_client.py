"""Unit tests for the SentinelRAG Streamlit UI HTTP client."""

import httpx
import pytest

from services.ui.client import get_api_base_url, query_api


def test_get_api_base_url_uses_env_var(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_BASE_URL", "http://api:8000/")
    assert get_api_base_url() == "http://api:8000"


def test_query_api_returns_parsed_payload() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/query"
        return httpx.Response(
            200,
            json={
                "question": "Is nginx 1.18 vulnerable?",
                "grounded": True,
                "answer": "Yes [CVE: CVE-2021-23017].",
                "citations": ["[CVE: CVE-2021-23017]"],
                "route": "vuln",
            },
        )

    transport = httpx.MockTransport(handler)
    result = query_api("Is nginx 1.18 vulnerable?", api_base_url="http://test", transport=transport)
    assert result["grounded"] is True
    assert result["route"] == "vuln"
    assert "[CVE: CVE-2021-23017]" in result["citations"]


def test_query_api_raises_on_503() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"detail": "Ollama unreachable"})

    transport = httpx.MockTransport(handler)
    with pytest.raises(httpx.HTTPStatusError):
        query_api("Is nginx 1.18 vulnerable?", api_base_url="http://test", transport=transport)
