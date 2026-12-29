.PHONY: setup test lint demo-phase1 api ui compose-up compose-down kind-up kind-down helm-lint helm-install qdrant-up qdrant-down

PYTHON ?= python

setup:
	$(PYTHON) -m pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest -v

lint:
	$(PYTHON) -m ruff check services tests

demo-phase1:
	$(PYTHON) -m services.ingestor.cli --ingest --query "Is nginx 1.18 vulnerable?"

api:
	$(PYTHON) -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000

ui:
	$(PYTHON) -m streamlit run services/ui/app.py --server.port 8501

compose-up:
	docker compose -f deploy/compose/docker-compose.yml up -d --build

compose-down:
	docker compose -f deploy/compose/docker-compose.yml down

kind-up:
	kind create cluster --config deploy/helm/kind-config.yaml

kind-down:
	kind delete cluster --name sentinelrag

helm-lint:
	helm lint deploy/helm/sentinelrag

helm-install:
	helm upgrade --install sentinelrag deploy/helm/sentinelrag --namespace sentinelrag --create-namespace

qdrant-up:
	docker compose -f deploy/compose/docker-compose.yml up -d qdrant

qdrant-down:
	docker compose -f deploy/compose/docker-compose.yml down
