"""FastAPI application for SentinelRAG security Q&A."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status

from services.api.config import ApiSettings
from services.api.llm_client import OllamaClient, OllamaError
from services.api.prompting import build_rag_messages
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


@app.post("/v1/query", response_model=QueryResponse, tags=["rag"])
async def query_security_analyst(
    body: QueryRequest,
    rag_store: Annotated[RagStore, Depends(get_rag_store)],
    ollama_client: Annotated[OllamaClient, Depends(get_ollama_client)],
) -> QueryResponse:
    """Answer a security question using confidence-gated RAG and local Ollama."""
    retrieval = rag_store.retrieve(body.question, top_k=body.top_k)

    if not retrieval.grounded:
        return QueryResponse(
            question=body.question,
            grounded=False,
            answer=retrieval.refusal_reason or "Insufficient grounded evidence to answer.",
            citations=[],
            sources=[],
            model=None,
            refusal_reason=retrieval.refusal_reason,
        )

    messages = build_rag_messages(body.question, retrieval.chunks)
    try:
        answer = await ollama_client.chat(messages)
    except OllamaError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return QueryResponse(
        question=body.question,
        grounded=True,
        answer=answer,
        citations=retrieval.citations,
        sources=retrieval.chunks,
        model=ollama_client.settings.ollama_model,
    )
