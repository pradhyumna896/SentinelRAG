"""Integration tests for FastAPI /healthz and /v1/query endpoints."""

from pathlib import Path

from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from services.api.config import ApiSettings
from services.api.llm_client import OllamaError
from services.api.main import app, get_ollama_client, get_rag_store
from services.ingestor.config import Settings
from services.ingestor.loaders import load_cve_documents
from services.ingestor.rag_store import RagStore
from tests.unit.test_rag_core import _FakeEmbedder


class _FakeOllamaClient:
    """Mock OllamaClient returning deterministic cited responses."""

    def __init__(self, fail: bool = False) -> None:
        self.settings = ApiSettings(ollama_model="test-model")
        self.fail = fail
        self.called = False

    async def chat(self, messages: list[dict[str, str]]) -> str:
        self.called = True
        if self.fail:
            raise OllamaError("Ollama unreachable")
        return "Yes, nginx 1.18 is affected by [CVE: CVE-2021-23017]. Upgrade to 1.20.1+."


def _build_test_store(min_score: float = 0.3) -> RagStore:
    store = RagStore(
        settings=Settings(qdrant_collection="test_api", rag_min_score=min_score),
        client=QdrantClient(":memory:"),
        embedder=_FakeEmbedder(),  # type: ignore[arg-type]
    )
    store.upsert_documents(load_cve_documents(Path("data/cve/sample_cves.json")))
    return store


def test_healthz() -> None:
    client = TestClient(app)
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "service": "sentinelrag-api"}


def test_query_grounded_returns_citations() -> None:
    store = _build_test_store(min_score=0.3)
    fake_llm = _FakeOllamaClient()
    app.dependency_overrides[get_rag_store] = lambda: store
    app.dependency_overrides[get_ollama_client] = lambda: fake_llm

    try:
        client = TestClient(app)
        resp = client.post("/v1/query", json={"question": "Is nginx resolver vulnerable?"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["grounded"] is True
        assert "[CVE: CVE-2021-23017]" in data["citations"]
        assert data["model"] == "test-model"
        assert fake_llm.called is True
    finally:
        app.dependency_overrides.clear()


def test_query_low_confidence_refuses_without_calling_llm() -> None:
    store = _build_test_store(min_score=0.8)
    fake_llm = _FakeOllamaClient()
    app.dependency_overrides[get_rag_store] = lambda: store
    app.dependency_overrides[get_ollama_client] = lambda: fake_llm

    try:
        client = TestClient(app)
        resp = client.post("/v1/query", json={"question": "What is the weather in Tokyo?"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["grounded"] is False
        assert data["citations"] == []
        assert data["refusal_reason"] is not None
        assert fake_llm.called is False
    finally:
        app.dependency_overrides.clear()


def test_query_returns_503_when_ollama_unavailable() -> None:
    store = _build_test_store(min_score=0.3)
    fake_llm = _FakeOllamaClient(fail=True)
    app.dependency_overrides[get_rag_store] = lambda: store
    app.dependency_overrides[get_ollama_client] = lambda: fake_llm

    try:
        client = TestClient(app)
        resp = client.post("/v1/query", json={"question": "Is nginx resolver vulnerable?"})
        assert resp.status_code == 503
        assert "Ollama unreachable" in resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()
