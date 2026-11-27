"""Pinecone vector store (legacy dense vector index, metadata filters).

The Pinecone SDK is synchronous; calls are dispatched to a worker thread so the
event loop stays responsive. The index handle is resolved lazily so the app can
boot before the index exists.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from typing import Any

import structlog
from pinecone import Pinecone

from app.core.errors import UpstreamServiceError
from app.integrations.base import VectorMatch, VectorRecord, VectorStore

log = structlog.get_logger(__name__)


class PineconeVectorStore(VectorStore):
    def __init__(
        self,
        api_key: str,
        *,
        index_name: str,
        namespace: str,
        timeout_seconds: float = 15.0,
    ) -> None:
        self._pc = Pinecone(api_key=api_key, timeout=timeout_seconds)
        self._index_name = index_name
        self._namespace = namespace
        self._index: Any | None = None

    def _get_index(self) -> Any:
        if self._index is None:
            self._index = self._pc.index(name=self._index_name)
        return self._index

    async def query(
        self,
        *,
        vector: Sequence[float],
        top_k: int,
        metadata_filter: Mapping[str, Any],
    ) -> list[VectorMatch]:
        def _query() -> Any:
            return self._get_index().query(
                vector=list(vector),
                top_k=top_k,
                filter=dict(metadata_filter),
                include_metadata=True,
                namespace=self._namespace,
            )

        try:
            response = await asyncio.to_thread(_query)
        except Exception as exc:
            raise UpstreamServiceError("pinecone", str(exc)) from exc

        matches: list[VectorMatch] = []
        for match in getattr(response, "matches", []):
            metadata = getattr(match, "metadata", None) or {}
            matches.append(
                VectorMatch(
                    id=str(match.id),
                    score=float(match.score),
                    metadata=dict(metadata),
                )
            )
        log.info("pinecone.query", top_k=top_k, matches=len(matches))
        return matches

    async def upsert(self, records: Sequence[VectorRecord]) -> int:
        if not records:
            return 0
        vectors = [
            {"id": record.id, "values": record.values, "metadata": record.metadata}
            for record in records
        ]

        def _upsert() -> Any:
            return self._get_index().upsert(vectors=vectors, namespace=self._namespace)

        try:
            response = await asyncio.to_thread(_upsert)
        except Exception as exc:
            raise UpstreamServiceError("pinecone", str(exc)) from exc

        upserted = int(getattr(response, "upserted_count", len(vectors)) or 0)
        log.info("pinecone.upsert", records=len(vectors), upserted=upserted)
        return upserted

    async def aclose(self) -> None:
        close = getattr(self._pc, "close", None)
        if callable(close):
            await asyncio.to_thread(close)
