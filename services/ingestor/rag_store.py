"""Plain Python RAG pipeline using sentence-transformers and Qdrant."""

import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchAny,
    PointStruct,
    VectorParams,
)
from sentence_transformers import SentenceTransformer

from services.ingestor.config import Settings
from services.ingestor.schemas import KnowledgeDocument, RetrievalResult, RetrievedChunk, SourceType


def _deterministic_point_id(doc_id: str) -> str:
    """Generate a deterministic UUIDv5 from doc_id so upserts are idempotent."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"sentinelrag:{doc_id}"))


class RagStore:
    """Manages embedding generation, Qdrant indexing, and confidence-gated retrieval."""

    def __init__(
        self,
        settings: Settings | None = None,
        client: QdrantClient | None = None,
        embedder: SentenceTransformer | None = None,
    ) -> None:
        """Initialize the RAG store with Qdrant client and embedding model."""
        self.settings = settings or Settings()
        self.embedder = embedder or SentenceTransformer(self.settings.embedding_model)

        if client is not None:
            self.client = client
        elif self.settings.qdrant_url:
            self.client = QdrantClient(url=self.settings.qdrant_url)
        else:
            self.client = QdrantClient(path=self.settings.qdrant_path)

        self._vector_size = self.embedder.get_sentence_embedding_dimension()
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        """Create the Qdrant collection if it does not already exist."""
        existing = {c.name for c in self.client.get_collections().collections}
        if self.settings.qdrant_collection not in existing:
            self.client.create_collection(
                collection_name=self.settings.qdrant_collection,
                vectors_config=VectorParams(
                    size=self._vector_size,
                    distance=Distance.COSINE,
                ),
            )

    def upsert_documents(self, documents: list[KnowledgeDocument]) -> int:
        """Embed and upsert documents into Qdrant. Returns number of points indexed."""
        if not documents:
            return 0

        texts = [doc.content for doc in documents]
        vectors = self.embedder.encode(texts, normalize_embeddings=True).tolist()

        points = [
            PointStruct(
                id=_deterministic_point_id(doc.doc_id),
                vector=vec,
                payload={
                    "doc_id": doc.doc_id,
                    "source_type": doc.source_type,
                    "title": doc.title,
                    "content": doc.content,
                    "metadata": doc.metadata,
                },
            )
            for doc, vec in zip(documents, vectors, strict=True)
        ]

        self.client.upsert(
            collection_name=self.settings.qdrant_collection,
            points=points,
        )
        return len(points)

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        min_score: float | None = None,
        source_types: list[SourceType] | None = None,
    ) -> RetrievalResult:
        """Retrieve relevant chunks for a query, refusing if confidence is below min_score."""
        limit = top_k if top_k is not None else self.settings.rag_top_k
        threshold = min_score if min_score is not None else self.settings.rag_min_score

        query_filter = (
            Filter(
                must=[
                    FieldCondition(
                        key="source_type",
                        match=MatchAny(any=source_types),
                    )
                ]
            )
            if source_types
            else None
        )

        query_vec = self.embedder.encode(query, normalize_embeddings=True).tolist()
        response = self.client.query_points(
            collection_name=self.settings.qdrant_collection,
            query=query_vec,
            query_filter=query_filter,
            limit=limit,
        )

        chunks: list[RetrievedChunk] = []
        for hit in response.points:
            if hit.score < threshold:
                continue
            payload = hit.payload or {}
            doc_id = str(payload.get("doc_id", "unknown"))
            source_type = payload.get("source_type", "cve")
            title = str(payload.get("title", doc_id))
            content = str(payload.get("content", ""))
            citation = f"[{source_type.upper()}: {doc_id}]"
            chunks.append(
                RetrievedChunk(
                    doc_id=doc_id,
                    source_type=source_type,
                    title=title,
                    content=content,
                    score=round(float(hit.score), 4),
                    citation=citation,
                )
            )

        if not chunks:
            return RetrievalResult(
                query=query,
                grounded=False,
                chunks=[],
                citations=[],
                refusal_reason=(
                    f"Insufficient retrieval confidence (no results >= {threshold:.2f}). "
                    "Refusing to answer without grounded evidence."
                ),
            )

        citations = list(dict.fromkeys(chunk.citation for chunk in chunks))
        return RetrievalResult(
            query=query,
            grounded=True,
            chunks=chunks,
            citations=citations,
        )
