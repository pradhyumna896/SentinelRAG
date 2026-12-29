.PHONY: setup test lint demo-phase1 api ui compose-up compose-down qdrant-up qdrant-down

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

qdrant-up:
	docker compose -f deploy/compose/docker-compose.yml up -d qdrant

qdrant-down:
	docker compose -f deploy/compose/docker-compose.yml down
