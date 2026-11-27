"""Deterministic IDs so re-ingesting the same snippet is idempotent."""

from __future__ import annotations

import hashlib


def stable_chunk_id(platform: str, url: str, chunk_index: int) -> str:
    raw = f"{platform}|{url}|{chunk_index}".encode()
    return hashlib.sha1(raw).hexdigest()
