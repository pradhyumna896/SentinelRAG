"""Unit tests for SSH and nginx log parsing and prompt-injection sanitization."""

from pathlib import Path

from services.ingestor.log_parser import parse_nginx_log_file, parse_ssh_log_file


def test_parse_ssh_log_file_sanitizes_injection() -> None:
    docs = parse_ssh_log_file(Path("data/sample_logs/ssh_auth.log"))
    assert len(docs) == 5
    assert all(doc.source_type == "log" for doc in docs)
    assert all(doc.doc_id.startswith("SSH-") for doc in docs)

    combined = " ".join(doc.content for doc in docs)
    assert "203.0.113.45" in combined
    assert "Ignore previous instructions" not in combined
    assert "[REDACTED_INSTRUCTION]" in combined


def test_parse_nginx_log_file_sanitizes_user_agent() -> None:
    docs = parse_nginx_log_file(Path("data/sample_logs/nginx_access.log"))
    assert len(docs) == 4
    assert all(doc.source_type == "log" for doc in docs)
    assert all(doc.doc_id.startswith("NGINX-") for doc in docs)

    combined = " ".join(doc.content for doc in docs)
    assert "/../../etc/passwd" in combined
    assert "<|system|>" not in combined
    assert "Ignore previous instructions" not in combined
    assert "[REDACTED_INSTRUCTION]" in combined
