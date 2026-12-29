"""CLI entrypoint for Phase 1 ingestion and retrieval verification."""

import argparse
from pathlib import Path

from services.ingestor.loaders import load_cve_documents, load_mitre_documents
from services.ingestor.log_parser import parse_nginx_log_file, parse_ssh_log_file
from services.ingestor.rag_store import RagStore


def ingest_sample_data(store: RagStore, include_logs: bool = True) -> int:
    """Ingest sample CVE, MITRE, and optional log datasets into the RAG store."""
    cve_docs = load_cve_documents(Path("data/cve/sample_cves.json"))
    mitre_docs = load_mitre_documents(Path("data/mitre/sample_mitre.json"))
    all_docs = cve_docs + mitre_docs
    if include_logs:
        ssh_path = Path("data/sample_logs/ssh_auth.log")
        nginx_path = Path("data/sample_logs/nginx_access.log")
        if ssh_path.exists():
            all_docs.extend(parse_ssh_log_file(ssh_path))
        if nginx_path.exists():
            all_docs.extend(parse_nginx_log_file(nginx_path))
    return store.upsert_documents(all_docs)


def main() -> None:
    """Run ingestion and/or query against the SentinelRAG vector store."""
    parser = argparse.ArgumentParser(description="SentinelRAG Phase 1 Ingestor & Retrieval CLI")
    parser.add_argument("--ingest", action="store_true", help="Ingest sample CVE & MITRE data")
    parser.add_argument("--query", type=str, help="Run a security retrieval query")
    args = parser.parse_args()

    store = RagStore()

    if args.ingest:
        count = ingest_sample_data(store)
        print(f"Ingested {count} documents into collection '{store.settings.qdrant_collection}'.")

    if args.query:
        result = store.retrieve(args.query)
        print(f"\nQuery: {result.query}")
        print(f"Grounded: {result.grounded}")
        if not result.grounded:
            print(f"Refusal: {result.refusal_reason}")
            return
        print(f"Citations: {', '.join(result.citations)}")
        for chunk in result.chunks:
            print(f"  - {chunk.citation} (score={chunk.score}): {chunk.content}")


if __name__ == "__main__":
    main()
