"""Test doubles. No test in this suite may touch a real paid/limited API."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from app.domain.models import Platform
from app.integrations.base import (
    Embedder,
    LLMClient,
    SearchProvider,
    SearchResponse,
    SearchResult,
    VectorMatch,
    VectorRecord,
    VectorStore,
)


class FakeEmbedder(Embedder):
    """Constant unit vector: every document is maximally similar to every query.
    Similarity ranking is covered by unit tests; integration tests focus on flow.
    """

    def __init__(self, dimension: int = 384) -> None:
        self._dimension = dimension
        value = 1.0 / math.sqrt(dimension)
        self._vector = [value] * dimension
        self.loaded = True

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def is_loaded(self) -> bool:
        return self.loaded

    async def preload(self) -> None:
        self.loaded = True

    async def embed_query(self, text: str) -> list[float]:
        return list(self._vector)

    async def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [list(self._vector) for _ in texts]


class InMemoryVectorStore(VectorStore):
    def __init__(self) -> None:
        self.records: dict[str, VectorRecord] = {}
        self.query_calls = 0
        self.upsert_calls = 0

    async def upsert(self, records: Sequence[VectorRecord]) -> int:
        self.upsert_calls += 1
        for record in records:
            self.records[record.id] = record
        return len(records)

    async def query(
        self,
        *,
        vector: Sequence[float],
        top_k: int,
        metadata_filter: Mapping[str, Any],
    ) -> list[VectorMatch]:
        self.query_calls += 1
        matches: list[VectorMatch] = []
        for record in self.records.values():
            if not _matches(record.metadata, metadata_filter):
                continue
            matches.append(
                VectorMatch(
                    id=record.id,
                    score=_cosine(vector, record.values),
                    metadata=record.metadata,
                )
            )
        matches.sort(key=lambda match: match.score, reverse=True)
        return matches[:top_k]


class StaticSearchProvider(SearchProvider):
    def __init__(self, results: list[SearchResult], credits_used: int = 1) -> None:
        self._results = results
        self._credits = credits_used
        self.calls = 0

    async def search(
        self,
        query: str,
        *,
        max_results: int,
        include_domains: Sequence[str],
    ) -> SearchResponse:
        self.calls += 1
        return SearchResponse(results=self._results[:max_results], credits_used=self._credits)


class ScriptedLLMClient(LLMClient):
    def __init__(self, responses: Sequence[str | Exception]) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    async def complete_json(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        self.calls.append(
            {
                "model": model,
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        )
        if not self._responses:
            raise AssertionError("ScriptedLLMClient ran out of responses")
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def make_search_result(
    *,
    title: str,
    url: str,
    content: str,
    platform: Platform = "zomato",
    score: float = 0.9,
) -> SearchResult:
    return SearchResult(title=title, url=url, content=content, score=score, platform=platform)


def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    norm_left = math.sqrt(sum(a * a for a in left))
    norm_right = math.sqrt(sum(b * b for b in right))
    if norm_left == 0 or norm_right == 0:
        return 0.0
    return dot / (norm_left * norm_right)


def _matches(metadata: Mapping[str, Any], metadata_filter: Mapping[str, Any]) -> bool:
    for key, condition in metadata_filter.items():
        value = metadata.get(key)
        if isinstance(condition, Mapping):
            for operator, operand in condition.items():
                if operator == "$eq" and value != operand:
                    return False
                if operator == "$gte" and (value is None or value < operand):
                    return False
                if operator == "$in" and value not in operand:
                    return False
        elif value != condition:
            return False
    return True
