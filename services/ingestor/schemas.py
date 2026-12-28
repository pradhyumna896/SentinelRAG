"""Pydantic v2 schemas for RAG documents, retrieved chunks, and cited results."""

from typing import Literal

from pydantic import BaseModel, Field

SourceType = Literal["cve", "mitre", "log"]


class KnowledgeDocument(BaseModel):
    """Normalized document ready for embedding and vector storage."""

    doc_id: str = Field(..., description="Unique identifier, e.g., CVE-2021-23017")
    source_type: SourceType
    title: str
    content: str
    metadata: dict[str, str | float] = Field(default_factory=dict)


class RetrievedChunk(BaseModel):
    """A single retrieved document chunk with similarity score and citation."""

    doc_id: str
    source_type: SourceType
    title: str
    content: str
    score: float
    citation: str


class RetrievalResult(BaseModel):
    """Result of a RAG retrieval query, enforcing confidence gating and citations."""

    query: str
    grounded: bool
    chunks: list[RetrievedChunk] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    refusal_reason: str | None = None
