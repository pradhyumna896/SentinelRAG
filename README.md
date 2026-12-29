# SentinelRAG

**Self-hosted AI Security Analyst on Kubernetes** — ask natural-language security questions (`"Is nginx 1.18 vulnerable?"`, `"Any suspicious SSH logins?"`) and get **grounded, cited answers** from Retrieval-Augmented Generation (RAG) over **CVE advisories**, **MITRE ATT&CK**, and **SSH/nginx logs**.

> Built to run 100% locally on a **16 GB RAM, CPU-only laptop** using local embeddings (`BAAI/bge-small-en-v1.5`), **Qdrant**, **LangGraph**, and **Ollama**—no cloud API keys required.

---

## Key Features

- **Grounded & Cited Answers:** Every response cites exact evidence tags (`[CVE: CVE-2021-23017]`, `[MITRE: T1190]`, `[LOG: SSH-...]`) with similarity scores.
- **Confidence-Gated Refusal:** If retrieval scores fall below `RAG_MIN_SCORE` (default `0.45`), SentinelRAG refuses to answer *before* calling the LLM—preventing hallucinations and saving compute.
- **Untrusted-Input Security:** All ingested feeds and logs are sanitized (`services/ingestor/sanitizer.py`) to strip control characters and neutralize prompt-injection payloads (e.g., malicious SSH usernames or HTTP `User-Agent` headers), then isolated inside `<untrusted_context>` delimiters.
- **LangGraph Smart Routing:** Routes questions deterministically across `logs`, `vuln`, or `all` collections in Qdrant without wasting an extra LLM call.
- **Production-Ready DevSecOps:** Multi-stage non-root (`UID 10001`) Dockerfiles, Docker Compose, `kind` + Helm chart with Kubernetes `ConfigMap`/`Secret`, Prometheus `/metrics` + Grafana dashboard, GitHub Actions CI, and ArgoCD GitOps.

---

## How It Works

```text
  User Question (Streamlit UI / API)
                 │
                 ▼
      ┌─────────────────────┐
      │  LangGraph Router   │  ("logs" -> logs+MITRE | "vuln" -> CVE+MITRE | "all")
      └──────────┬──────────┘
                 │
                 ▼
      ┌─────────────────────┐
      │  Qdrant Vector DB   │  (BAAI/bge-small-en-v1.5 embeddings + metadata filter)
      └──────────┬──────────┘
                 │
        ┌────────┴────────┐
        │ Confidence >=   │
        │  RAG_MIN_SCORE? │
        └────────┬────────┘
          No     │     Yes
          ▼      │      ▼
   Refuse safely │  Wrap in <untrusted_context>
   (no LLM call) │  -> Local Ollama (llama3.2:3b)
                 │  -> Cited Answer + Sources
```

---

## Repository Structure

```text
SentinelRAG/
├── .github/workflows/ci.yml        # Lint, pytest, Helm lint, Docker build CI
├── data/
│   ├── cve/sample_cves.json        # Sample CVE advisories
│   ├── mitre/sample_mitre.json     # Sample MITRE ATT&CK techniques
│   └── sample_logs/                # Sample SSH auth + nginx access logs
├── deploy/
│   ├── argocd/application.yaml     # ArgoCD GitOps Application
│   ├── compose/docker-compose.yml  # Full local stack + observability profile
│   ├── helm/                       # kind config + Helm chart (ConfigMap, Secret, Jobs)
│   └── observability/              # Prometheus config + Grafana dashboard JSON
├── docs/architecture.md            # System architecture notes
├── services/
│   ├── agent/graph.py              # LangGraph StateGraph router & refusal logic
│   ├── api/                        # FastAPI app, Ollama client, /metrics, guardrails
│   ├── ingestor/                   # Log parsers, sanitizer, Qdrant RagStore, CLI
│   └── ui/                         # Streamlit chat interface
├── tests/
│   ├── unit/                       # Sanitizer, loaders, log parser, UI client
│   ├── integration/                # FastAPI /v1/query, /metrics, LangGraph routing
│   └── security/                   # Prompt-injection regression tests
├── Makefile
└── pyproject.toml
```

---

## Quick Start

### Option 1: Local Python (Fastest — No Docker Required)

```powershell
# 1. Create virtual environment and install dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 2. Pull a lightweight local LLM in Ollama
ollama pull llama3.2:3b

# 3. Ingest sample CVEs, MITRE ATT&CK, and SSH/nginx logs into local Qdrant
.\.venv\Scripts\python.exe -m services.ingestor.cli --ingest

# 4. Terminal 1: Start the FastAPI backend
.\.venv\Scripts\python.exe -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000

# 5. Terminal 2: Start the Streamlit UI (opens at http://localhost:8501)
.\.venv\Scripts\python.exe -m streamlit run services/ui/app.py --server.port 8501
```

### Option 2: Docker Compose (Full Containerized Stack)

```bash
docker compose -f deploy/compose/docker-compose.yml up -d --build
docker exec -it sentinelrag-ollama ollama pull llama3.2:3b
```

- **Streamlit UI:** `http://localhost:8501`
- **FastAPI Docs:** `http://localhost:8000/docs`
- **Prometheus Metrics:** `http://localhost:8000/metrics`
- *(Optional)* Start Prometheus + Grafana:
  `docker compose -f deploy/compose/docker-compose.yml --profile observability up -d`

### Option 3: Kubernetes (`kind` + Helm)

```bash
kind create cluster --config deploy/helm/kind-config.yaml
docker build -f services/api/Dockerfile -t sentinelrag-api:0.5.0 .
docker build -f services/ui/Dockerfile -t sentinelrag-ui:0.5.0 .
docker build -f services/ingestor/Dockerfile -t sentinelrag-ingestor:0.5.0 .
kind load docker-image sentinelrag-api:0.5.0 sentinelrag-ui:0.5.0 sentinelrag-ingestor:0.5.0 --name sentinelrag
helm upgrade --install sentinelrag deploy/helm/sentinelrag --namespace sentinelrag --create-namespace
```

---

## Using SentinelRAG in Your Own System

If you want to run SentinelRAG against **your own servers, logs, or applications**:

### 1. Clone and Configure
```bash
git clone https://github.com/pradhyumna896/SentinelRAG.git
cd SentinelRAG
cp .env.example .env
```
Edit `.env` to match your machine (for example, `OLLAMA_MODEL=llama3.2:3b` or `qwen2.5:3b`, and `QDRANT_URL=http://localhost:6333` if using Qdrant server).

### 2. Ingest Your Own Logs & Vulnerability Data
Replace or add files in:
- `data/sample_logs/ssh_auth.log` — copy your `/var/log/auth.log` (or `/var/log/secure`) entries here.
- `data/sample_logs/nginx_access.log` — copy your `/var/log/nginx/access.log` entries here.
- `data/cve/sample_cves.json` & `data/mitre/sample_mitre.json` — add your own CVE / internal security runbook JSON records using the same schema.

Then re-run ingestion (it is idempotent—existing records are updated, not duplicated):
```bash
python -m services.ingestor.cli --ingest
```

### 3. Call SentinelRAG from Your Own Scripts or Apps (REST API)
You can integrate SentinelRAG into any internal tool, Slack bot, or SOAR script via `POST /v1/query`:

```bash
curl -X POST http://127.0.0.1:8000/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Any suspicious SSH logins?", "top_k": 4}'
```

Or in Python:
```python
import httpx

resp = httpx.post(
    "http://127.0.0.1:8000/v1/query",
    json={"question": "Is nginx 1.18 vulnerable?"},
    timeout=120.0,
)
data = resp.json()
print("Grounded:", data["grounded"])
print("Answer:", data["answer"])
print("Citations:", data["citations"])
```

### 4. Deploy to Your Own Kubernetes Cluster
1. Fork this repository and update `spec.source.repoURL` in `deploy/argocd/application.yaml` to your fork.
2. Override secrets at install time without committing them:
   ```bash
   helm upgrade --install sentinelrag deploy/helm/sentinelrag \
     --namespace sentinelrag --create-namespace \
     --set secrets.apiAuthToken="your-secret-token"
   ```
3. Point your existing Prometheus server to scrape `:8000/metrics` (or use the `prometheus.io/scrape: "true"` annotations already on the API Pod).

---

## Example Queries to Try

| Question | Route | Expected Behavior |
|---|---|---|
| `"Is nginx 1.18 vulnerable?"` | `vuln` | Cites `[CVE: CVE-2021-23017]`, `[CVE: CVE-2021-3618]`, and `[MITRE: T1190]` with remediation |
| `"Any suspicious SSH logins?"` | `logs` | Highlights failed logins from `203.0.113.45` and neutralizes injected usernames |
| `"Any 404 or path traversal in nginx logs?"` | `logs` | Flags `/.env`, `/../../etc/passwd`, and `/wp-login.php` probes |
| `"What is the weather in Tokyo?"` | `all` | Refuses (`grounded: false`) without calling Ollama |

---

## Running Tests & Linting

```powershell
.\.venv\Scripts\python.exe -m ruff check services tests
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Configuration (Environment Variables)

See [.env.example](.env.example) for all supported variables:
- `OLLAMA_BASE_URL` (default `http://localhost:11434`)
- `OLLAMA_MODEL` (default `llama3.2:3b`)
- `EMBEDDING_MODEL` (default `BAAI/bge-small-en-v1.5`)
- `QDRANT_URL` (leave empty for local disk `QDRANT_PATH=./data/qdrant_local`)
- `RAG_MIN_SCORE` (default `0.45`)
