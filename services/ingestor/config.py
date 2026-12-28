"""Configuration settings for the SentinelRAG ingestor and RAG store."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    embedding_model: str = "BAAI/bge-small-en-v1.5"
    qdrant_url: str = ""
    qdrant_path: str = "./data/qdrant_local"
    qdrant_collection: str = "sentinel_knowledge"
    rag_top_k: int = 4
    rag_min_score: float = 0.45
