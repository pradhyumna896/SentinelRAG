# SentinelRAG Architecture

## Overview
SentinelRAG is a self-hosted AI security analyst that answers natural-language security questions using Retrieval-Augmented Generation (RAG) over CVE records, MITRE ATT&CK techniques, and SSH/nginx logs.

## Request & Data Flow
1. **Ingestion (`services/ingestor/`):** Parses CVEs, MITRE ATT&CK JSON, and SSH/nginx logs. All external text is treated as untrusted input, stripped of control characters and prompt-injection patterns (`sanitizer.py`), embedded with `BAAI/bge-small-en-v1.5`, and upserted to Qdrant with deterministic IDs.
2. **Orchestration (`services/agent/graph.py`):** LangGraph `StateGraph` classifies the query (`logs`, `vuln`, or `all`), filters Qdrant retrieval by `source_type`, and refuses without calling the LLM if retrieval confidence is below `RAG_MIN_SCORE`.
3. **Serving & Guardrails (`services/api/`):** FastAPI exposes `/healthz`, `/metrics` (Prometheus), and `/v1/query`. Retrieved context is wrapped in `<untrusted_context>` delimiters before calling local Ollama (`OLLAMA_MODEL`).
4. **UI (`services/ui/`):** Streamlit chat interface displaying route, citations, retrieved evidence, and low-confidence refusals.
5. **Deployment & GitOps (`deploy/`):** Multi-stage non-root (`UID 10001`) Dockerfiles, Docker Compose, Helm chart for `kind`/Kubernetes, Prometheus + Grafana observability, GitHub Actions CI, and ArgoCD GitOps.
