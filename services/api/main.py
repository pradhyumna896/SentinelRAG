"""FastAPI application for SentinelRAG security Q&A."""

import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from services.agent.graph import build_agent_graph
from services.api.config import ApiSettings
from services.api.llm_client import OllamaClient, OllamaError
from services.api.metrics import QUERY_LATENCY_SECONDS, REFUSALS_TOTAL, REQUESTS_TOTAL
from services.api.schemas import HealthResponse, QueryRequest, QueryResponse
from services.ingestor.rag_store import RagStore


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize shared RAG store and Ollama client on startup."""
    if not hasattr(app.state, "rag_store"):
        app.state.rag_store = RagStore()
    if not hasattr(app.state, "ollama_client"):
        app.state.ollama_client = OllamaClient(ApiSettings())
    yield


app = FastAPI(
    title="SentinelRAG API",
    version="0.2.0",
    description="Self-hosted AI security analyst with cited RAG and prompt-injection guardrails.",
    lifespan=lifespan,
)


def get_rag_store(request: Request) -> RagStore:
    """Dependency returning the initialized RagStore."""
    return request.app.state.rag_store


def get_ollama_client(request: Request) -> OllamaClient:
    """Dependency returning the initialized OllamaClient."""
    return request.app.state.ollama_client


@app.get("/healthz", response_model=HealthResponse, tags=["health"])
async def healthz() -> HealthResponse:
    """Liveness probe endpoint."""
    return HealthResponse(status="ok")


@app.get("/metrics", tags=["observability"])
async def metrics() -> Response:
    """Prometheus metrics scrape endpoint."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/v1/query", response_model=QueryResponse, tags=["rag"])
async def query_security_analyst(
    body: QueryRequest,
    rag_store: Annotated[RagStore, Depends(get_rag_store)],
    ollama_client: Annotated[OllamaClient, Depends(get_ollama_client)],
) -> QueryResponse:
    """Answer a security question using the LangGraph agent and confidence-gated RAG."""
    start = time.perf_counter()
    agent = build_agent_graph(rag_store=rag_store, ollama_client=ollama_client)
    try:
        result = await agent.ainvoke({"question": body.question, "top_k": body.top_k})
    except OllamaError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    elapsed = time.perf_counter() - start
    route = str(result.get("route") or "unknown")
    grounded = bool(result.get("grounded", False))

    REQUESTS_TOTAL.labels(route=route, grounded=str(grounded).lower()).inc()
    QUERY_LATENCY_SECONDS.labels(route=route).observe(elapsed)
    if not grounded:
        REFUSALS_TOTAL.labels(route=route).inc()

    return QueryResponse(
        question=body.question,
        grounded=grounded,
        answer=str(result.get("answer", "")),
        citations=list(result.get("citations", [])),
        sources=list(result.get("sources", [])),
        route=route,
        model=result.get("model"),
        refusal_reason=result.get("refusal_reason"),
    )
