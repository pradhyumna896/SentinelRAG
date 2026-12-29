"""Integration tests for Prometheus /metrics endpoint."""

from fastapi.testclient import TestClient

from services.api.main import app, get_ollama_client, get_rag_store
from tests.integration.test_query_endpoint import _build_test_store, _FakeOllamaClient


def test_metrics_endpoint_exposes_sentinelrag_counters() -> None:
    store = _build_test_store(min_score=0.8)
    fake_llm = _FakeOllamaClient()
    app.dependency_overrides[get_rag_store] = lambda: store
    app.dependency_overrides[get_ollama_client] = lambda: fake_llm

    try:
        client = TestClient(app)
        # Trigger a low-confidence refusal to increment request + refusal counters
        resp_query = client.post("/v1/query", json={"question": "What is the weather in Tokyo?"})
        assert resp_query.status_code == 200

        resp_metrics = client.get("/metrics")
        assert resp_metrics.status_code == 200
        body = resp_metrics.text
        assert "sentinelrag_requests_total" in body
        assert "sentinelrag_refusals_total" in body
        assert "sentinelrag_query_latency_seconds" in body
    finally:
        app.dependency_overrides.clear()
