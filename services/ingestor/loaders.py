"""Loaders for CVE and MITRE ATT&CK JSON knowledge sources."""

import json
from pathlib import Path

from services.ingestor.sanitizer import sanitize_untrusted_text
from services.ingestor.schemas import KnowledgeDocument


def load_cve_documents(path: Path) -> list[KnowledgeDocument]:
    """Load and sanitize CVE records from a JSON file into KnowledgeDocument objects."""
    raw_items = json.loads(path.read_text(encoding="utf-8"))
    docs: list[KnowledgeDocument] = []
    for item in raw_items:
        cve_id = str(item["id"])
        product = sanitize_untrusted_text(str(item.get("product", "unknown")))
        affected = sanitize_untrusted_text(str(item.get("affected_versions", "unknown")))
        severity = sanitize_untrusted_text(str(item.get("severity", "UNKNOWN")))
        cvss = float(item.get("cvss", 0.0))
        summary = sanitize_untrusted_text(str(item.get("summary", "")))
        remediation = sanitize_untrusted_text(str(item.get("remediation", "")))

        content = (
            f"{cve_id} affects {product} ({affected}). "
            f"Severity: {severity} (CVSS {cvss}). "
            f"Summary: {summary} Remediation: {remediation}"
        )
        docs.append(
            KnowledgeDocument(
                doc_id=cve_id,
                source_type="cve",
                title=f"{cve_id} ({product})",
                content=content,
                metadata={
                    "product": product,
                    "severity": severity,
                    "cvss": cvss,
                    "source_file": path.name,
                },
            )
        )
    return docs


def load_mitre_documents(path: Path) -> list[KnowledgeDocument]:
    """Load and sanitize MITRE ATT&CK techniques from a JSON file."""
    raw_items = json.loads(path.read_text(encoding="utf-8"))
    docs: list[KnowledgeDocument] = []
    for item in raw_items:
        tech_id = str(item["id"])
        name = sanitize_untrusted_text(str(item.get("name", "")))
        tactic = sanitize_untrusted_text(str(item.get("tactic", "")))
        description = sanitize_untrusted_text(str(item.get("description", "")))
        mitigation = sanitize_untrusted_text(str(item.get("mitigation", "")))

        content = (
            f"MITRE ATT&CK {tech_id} - {name} (Tactic: {tactic}). "
            f"Description: {description} Mitigation: {mitigation}"
        )
        docs.append(
            KnowledgeDocument(
                doc_id=tech_id,
                source_type="mitre",
                title=f"{tech_id}: {name}",
                content=content,
                metadata={
                    "tactic": tactic,
                    "source_file": path.name,
                },
            )
        )
    return docs
