"""Integration tests for LangGraph routing and Qdrant source filtering."""

from pathlib import Path

import pytest
from qdrant_client import QdrantClient

from services.agent.graph import build_agent_graph, classify_question
from services.ingestor.config import Settings
from services.ingestor.loaders import load_cve_documents
from services.ingestor.log_parser import parse_ssh_log_file
from services.ingestor.rag_store import RagStore
from tests.integration.test_query_endpoint import _FakeOllamaClient
from tests.unit.test_rag_core import _FakeEmbedder


def _build_mixed_store(min_score: float = 0.2) -> RagStore:
    store = RagStore(
        settings=Settings(qdrant_collection="test_agent", rag_min_score=min_score),
        client=QdrantClient(":memory:"),
        embedder=_FakeEmbedder(),  # type: ignore[arg-type]
    )
    docs = load_cve_documents(Path("data/cve/sample_cves.json"))
    docs.extend(parse_ssh_log_file(Path("data/sample_logs/ssh_auth.log")))
    store.upsert_documents(docs)
    return store


def test_classify_question_routes_logs_vs_vuln() -> None:
    assert classify_question("Any suspicious SSH logins?")[0] == "logs"
    assert classify_question("Is nginx 1.18 vulnerable to any CVE?")[0] == "vuln"
    assert classify_question("What happened?")[0] == "all"


@pytest.mark.anyio
async def test_agent_graph_routes_logs_and_cites_log_source() -> None:
    store = _build_mixed_store(min_score=0.2)
    fake_llm = _FakeOllamaClient()
    agent = build_agent_graph(store, fake_llm)  # type: ignore[arg-type]

    result = await agent.ainvoke({"question": "Any suspicious SSH logins?"})
    assert result["route"] == "logs"
    assert result["grounded"] is True
    assert any(c.startswith("[LOG: SSH-") for c in result["citations"])
    assert fake_llm.called is True


@pytest.mark.anyio
async def test_agent_graph_refuses_without_calling_llm() -> None:
    store = _build_mixed_store(min_score=0.9)
    fake_llm = _FakeOllamaClient()
    agent = build_agent_graph(store, fake_llm)  # type: ignore[arg-type]

    result = await agent.ainvoke({"question": "What is the weather in Tokyo?"})
    assert result["grounded"] is False
    assert result["citations"] == []
    assert fake_llm.called is False
