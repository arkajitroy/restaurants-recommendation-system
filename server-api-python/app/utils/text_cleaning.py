"""HTML stripping, whitespace normalisation and PII-conscious snippet cleaning."""

from __future__ import annotations

import html
import re

_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")
_REVIEWER_PATTERNS = (
    re.compile(r"\breviewed by\s+[A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*){0,2}", re.IGNORECASE),
    re.compile(r"\bwritten by\s+[A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*){0,2}", re.IGNORECASE),
    re.compile(r"^\s*by\s+[A-Z][\w.'-]*(?:\s+[A-Z][\w.'-]*){0,2}\s*[·|,-]?\s*", re.IGNORECASE),
)
_PUNCT_RE = re.compile(r"[^\w\s]")


def strip_html(text: str) -> str:
    return html.unescape(_TAG_RE.sub(" ", text))


def normalize_whitespace(text: str) -> str:
    return _WHITESPACE_RE.sub(" ", text).strip()


def strip_reviewer_attribution(text: str) -> str:
    """Best-effort removal of reviewer names. We never store PII intentionally;
    this reduces the chance of a name leaking into vector metadata.
    """
    cleaned = text
    for pattern in _REVIEWER_PATTERNS:
        cleaned = pattern.sub(" ", cleaned)
    return cleaned


def clean_snippet(text: str, *, max_chars: int = 500) -> str:
    cleaned = normalize_whitespace(strip_reviewer_attribution(strip_html(text)))
    if len(cleaned) <= max_chars:
        return cleaned
    cut = cleaned[:max_chars]
    last_space = cut.rfind(" ")
    if last_space > max_chars // 2:
        cut = cut[:last_space]
    return cut.rstrip(" ,;:-")


def normalize_name(name: str) -> str:
    """Comparison key for dedupe and grounding checks."""
    return normalize_whitespace(_PUNCT_RE.sub(" ", name.casefold()))


def names_match(candidate: str, expected: str) -> bool:
    left, right = normalize_name(candidate), normalize_name(expected)
    if not left or not right:
        return False
    if left == right:
        return True
    # Allow the LLM to append a branch/area qualifier, but not invent a new name.
    return left.startswith(right + " ") or right.startswith(left + " ")
