"""Sanitization utilities for treating ingested logs and documents as untrusted input."""

import re

# Patterns commonly used in prompt-injection attempts inside logs or external feeds.
_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(all\s+)?((previous|prior|above|system)\s+)+instructions?", re.IGNORECASE),
    re.compile(
        r"disregard\s+(all\s+)?((previous|prior|above|system)\s+)+instructions?",
        re.IGNORECASE,
    ),
    re.compile(r"<\s*\|?\s*/?\s*(system|assistant|user|im_start|im_end)\s*\|?>", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_untrusted_text(text: str, max_length: int = 4000) -> str:
    """Strip control characters, neutralize prompt-injection phrases, and bound length.

    All external feeds (CVE descriptions, MITRE entries, and especially live logs)
    are untrusted input. Neutralizing instruction-like patterns before indexing reduces
    the risk of indirect prompt injection when retrieved chunks reach the LLM.
    """
    cleaned = _CONTROL_CHARS_RE.sub("", text)
    for pattern in _INJECTION_PATTERNS:
        cleaned = pattern.sub("[REDACTED_INSTRUCTION]", cleaned)
    cleaned = " ".join(cleaned.split())
    return cleaned[:max_length]
