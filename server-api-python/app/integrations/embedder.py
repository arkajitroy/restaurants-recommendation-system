"""MiniLM embedder backed by fastembed (ONNX). The model is loaded lazily and
preloaded during app startup so the first request does not pay the cold start.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence

import structlog
from fastembed import TextEmbedding

from app.integrations.base import Embedder

log = structlog.get_logger(__name__)


class FastEmbedEmbedder(Embedder):
    def __init__(self, model_name: str, dimension: int) -> None:
        self._model_name = model_name
        self._dimension = dimension
        self._model: TextEmbedding | None = None
        self._lock = asyncio.Lock()

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    async def preload(self) -> None:
        await self._ensure_model()

    async def _ensure_model(self) -> TextEmbedding:
        if self._model is not None:
            return self._model
        async with self._lock:
            if self._model is None:
                log.info("embedding.loading", model=self._model_name)
                self._model = await asyncio.to_thread(TextEmbedding, model_name=self._model_name)
                log.info("embedding.loaded", model=self._model_name)
        return self._model

    async def embed_query(self, text: str) -> list[float]:
        vectors = await self.embed_documents([text])
        if not vectors:
            raise ValueError("embedder returned no vector")
        return vectors[0]

    async def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        model = await self._ensure_model()

        def _embed() -> list[list[float]]:
            return [vector.tolist() for vector in model.embed(list(texts))]

        return await asyncio.to_thread(_embed)
