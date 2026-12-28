.PHONY: setup test lint demo-phase1 qdrant-up qdrant-down

PYTHON ?= python

setup:
	$(PYTHON) -m pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest -v

lint:
	$(PYTHON) -m ruff check services tests

demo-phase1:
	$(PYTHON) -m services.ingestor.cli --ingest --query "Is nginx 1.18 vulnerable?"

qdrant-up:
	docker compose -f deploy/compose/docker-compose.yml up -d qdrant

qdrant-down:
	docker compose -f deploy/compose/docker-compose.yml down
