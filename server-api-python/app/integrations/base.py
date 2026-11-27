"""Provider contracts. Every external service lives behind one of these so a
swap (Tavily -> scraper, Groq -> another LLM, Pinecone -> pgvector) touches a
single concrete class.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app.domain.models import Platform


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    content: str
    score: float
    platform: Platform


@dataclass(frozen=True)
class SearchResponse:
    results: list[SearchResult]
    credits_used: int


@dataclass(frozen=True)
class VectorMatch:
    id: str
    score: float
    metadata: Mapping[str, Any]


@dataclass(frozen=True)
class VectorRecord:
    id: str
    values: list[float]
    metadata: dict[str, Any]


class Embedder(ABC):
    @property
    @abstractmethod
    def dimension(self) -> int: ...

    @property
    @abstractmethod
    def is_loaded(self) -> bool: ...

    @abstractmethod
    async def preload(self) -> None:
        """Load/download the model. Safe to call more than once."""

    @abstractmethod
    async def embed_query(self, text: str) -> list[float]: ...

    @abstractmethod
    async def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...


class VectorStore(ABC):
    @abstractmethod
    async def query(
        self,
        *,
        vector: Sequence[float],
        top_k: int,
        metadata_filter: Mapping[str, Any],
    ) -> list[VectorMatch]: ...

    @abstractmethod
    async def upsert(self, records: Sequence[VectorRecord]) -> int: ...


class SearchProvider(ABC):
    @abstractmethod
    async def search(
        self,
        query: str,
        *,
        max_results: int,
        include_domains: Sequence[str],
    ) -> SearchResponse: ...


class LLMClient(ABC):
    @abstractmethod
    async def complete_json(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        """Return the raw JSON string from a chat completion."""
