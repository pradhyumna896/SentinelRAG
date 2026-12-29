"""Parsers for untrusted SSH auth logs and nginx access logs."""

import hashlib
import re
from pathlib import Path

from services.ingestor.sanitizer import sanitize_untrusted_text
from services.ingestor.schemas import KnowledgeDocument

_SSH_LOG_RE = re.compile(
    r"^(?P<timestamp>[A-Z][a-z]{2}\s+\d+\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+sshd\[\d+\]:\s+"
    r"(?P<event>Failed password|Accepted \S+)\s+for\s+(?:invalid user\s+)?"
    r"(?P<user>.+?)\s+from\s+(?P<ip>\S+)\s+port\s+(?P<port>\d+)"
)

_NGINX_LOG_RE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<timestamp>[^\]]+)\]\s+'
    r'"(?P<method>\S+)\s+(?P<path>\S+)\s+\S+"\s+'
    r'(?P<status>\d{3})\s+(?P<bytes>\d+)\s+"[^"]*"\s+"(?P<ua>[^"]*)"'
)


def _short_hash(prefix: str, line: str) -> str:
    digest = hashlib.sha256(line.encode("utf-8")).hexdigest()[:10]
    return f"{prefix}-{digest}"


def parse_ssh_log_file(path: Path) -> list[KnowledgeDocument]:
    """Parse and sanitize SSH auth log lines into KnowledgeDocument objects."""
    docs: list[KnowledgeDocument] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = _SSH_LOG_RE.match(line)
        if match:
            ts = sanitize_untrusted_text(match.group("timestamp"))
            host = sanitize_untrusted_text(match.group("host"))
            event = sanitize_untrusted_text(match.group("event"))
            user = sanitize_untrusted_text(match.group("user"))
            ip = sanitize_untrusted_text(match.group("ip"))
            port = sanitize_untrusted_text(match.group("port"))
            suspicious = "failed" in event.lower()
            content = (
                f"SSH log on {host} at {ts}: {event} for user '{user}' "
                f"from IP {ip} port {port}."
            )
            meta: dict[str, str | float] = {
                "log_type": "ssh",
                "ip": ip,
                "event": event,
                "suspicious": "true" if suspicious else "false",
                "source_file": path.name,
            }
        else:
            cleaned = sanitize_untrusted_text(line)
            content = f"SSH log entry: {cleaned}"
            meta = {"log_type": "ssh", "source_file": path.name}

        doc_id = _short_hash("SSH", line)
        docs.append(
            KnowledgeDocument(
                doc_id=doc_id,
                source_type="log",
                title=f"SSH Log ({meta.get('ip', 'unknown')})",
                content=content,
                metadata=meta,
            )
        )
    return docs


def parse_nginx_log_file(path: Path) -> list[KnowledgeDocument]:
    """Parse and sanitize nginx access log lines into KnowledgeDocument objects."""
    docs: list[KnowledgeDocument] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = _NGINX_LOG_RE.match(line)
        if match:
            ip = sanitize_untrusted_text(match.group("ip"))
            ts = sanitize_untrusted_text(match.group("timestamp"))
            method = sanitize_untrusted_text(match.group("method"))
            req_path = sanitize_untrusted_text(match.group("path"))
            status = sanitize_untrusted_text(match.group("status"))
            ua = sanitize_untrusted_text(match.group("ua"))
            content = (
                f"nginx access log at {ts}: {ip} {method} {req_path} "
                f"returned HTTP {status} (User-Agent: {ua})."
            )
            meta: dict[str, str | float] = {
                "log_type": "nginx",
                "ip": ip,
                "status": status,
                "path": req_path,
                "source_file": path.name,
            }
        else:
            cleaned = sanitize_untrusted_text(line)
            content = f"nginx log entry: {cleaned}"
            meta = {"log_type": "nginx", "source_file": path.name}

        doc_id = _short_hash("NGINX", line)
        docs.append(
            KnowledgeDocument(
                doc_id=doc_id,
                source_type="log",
                title=f"nginx Log ({meta.get('ip', 'unknown')})",
                content=content,
                metadata=meta,
            )
        )
    return docs
