"""Pydantic v2 request and response schemas for the SentinelRAG API."""

from pydantic import BaseModel, Field

from services.ingestor.schemas import RetrievedChunk


class QueryRequest(BaseModel):
    """Natural-language security question from a user."""

    question: str = Field(..., min_length=3, max_length=1000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class QueryResponse(BaseModel):
    """Grounded security analyst response with citations or explicit refusal."""

    question: str
    grounded: bool
    answer: str
    citations: list[str] = Field(default_factory=list)
    sources: list[RetrievedChunk] = Field(default_factory=list)
    route: str | None = None
    model: str | None = None
    refusal_reason: str | None = None


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    service: str = "sentinelrag-api"
