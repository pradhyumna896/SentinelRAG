# SentinelRAG

Self-hosted AI security analyst that runs on Kubernetes. Answers natural-language security questions with grounded, cited responses from CVE data, MITRE ATT&CK, and live logs.

## Phase 1: Core RAG Ingestion & Retrieval
- Local or Docker-backed Qdrant vector store
- `BAAI/bge-small-en-v1.5` embeddings via `sentence-transformers`
- Sanitized ingestion of CVE & MITRE ATT&CK knowledge with confidence-thresholded retrieval and citations
