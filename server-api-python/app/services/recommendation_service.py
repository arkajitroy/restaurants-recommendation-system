"""Orchestrates the cache-first RAG flow described in docs/plan.md §5."""

from __future__ import annotations

import asyncio
from typing import Literal

import structlog

from app.core.config import Settings
from app.domain.models import NormalizedLocation
from app.integrations.base import Embedder, VectorMatch, VectorStore
from app.schemas.recommend import RecommendMeta, RecommendRequest, RecommendResponse
from app.services.budget_guard import BudgetGuard
from app.services.ingestion_service import IngestionService
from app.services.query_parser import QueryParser
from app.services.ranker import Ranker
from app.services.synthesizer import Synthesizer
from app.utils.geo import normalize_location

log = structlog.get_logger(__name__)


class RecommendationService:
    def __init__(
        self,
        settings: Settings,
        *,
        query_parser: QueryParser,
        embedder: Embedder,
        vector_store: VectorStore,
        ingestion_service: IngestionService,
        ranker: Ranker,
        synthesizer: Synthesizer,
        budget_guard: BudgetGuard,
    ) -> None:
        self._settings = settings
        self._query_parser = query_parser
        self._embedder = embedder
        self._vector_store = vector_store
        self._ingestion = ingestion_service
        self._ranker = ranker
        self._synthesizer = synthesizer
        self._budget = budget_guard

    async def recommend(
        self,
        request: RecommendRequest,
        *,
        request_id: str,
    ) -> RecommendResponse:
        filters = await self._query_parser.parse(request.query)
        area = normalize_location(
            request.location.label,
            lat=request.location.lat,
            lng=request.location.lng,
        )
        query_vector = await self._embedder.embed_query(filters.search_phrase or request.query)

        matches = await self._query_store(query_vector, area)
        good = [match for match in matches if match.score >= self._settings.min_similarity]
        cache_state: Literal["hit", "miss"] = "hit"

        if len(good) < self._settings.min_good_hits:
            cache_state = "miss"
            if self._budget.can_spend(1):
                log.info("recommend.cache_miss", city=area.city_slug, area=area.area_slug)
                ingested = await self._ingestion.ingest(area=area, filters=filters)
                if ingested:
                    for delay in (0.0, 0.8, 1.2):
                        if delay > 0:
                            await asyncio.sleep(delay)
                        matches = await self._query_store(query_vector, area)
                        good = [
                            match
                            for match in matches
                            if match.score >= self._settings.min_similarity
                        ]
                        if good:
                            break
            else:
                log.warning("recommend.budget_exhausted", city=area.city_slug)

        ranked = self._ranker.rank(good, area)
        if not ranked:
            return RecommendResponse(
                summary=(
                    f"No cached recommendations are available for '{request.query}' "
                    f"near {area.label} right now."
                ),
                results=[],
                meta=RecommendMeta(cache=cache_state, request_id=request_id),
            )

        synthesis = await self._synthesizer.synthesize(
            query=request.query,
            candidates=ranked[: self._settings.context_limit],
            limit=request.limit,
            area_label=area.label,
        )
        log.info(
            "recommend.completed",
            cache=cache_state,
            candidates=len(ranked),
            results=len(synthesis.results),
            fallback=synthesis.used_fallback,
        )
        return RecommendResponse(
            summary=synthesis.summary,
            results=synthesis.results,
            meta=RecommendMeta(cache=cache_state, request_id=request_id),
        )

    async def _query_store(
        self,
        query_vector: list[float],
        area: NormalizedLocation,
    ) -> list[VectorMatch]:
        metadata_filter: dict[str, object] = {
            "city_slug": {"$eq": area.city_slug},
            "fetched_at": {"$gte": self._settings.freshness_cutoff()},
        }
        if area.area_slug != area.city_slug:
            metadata_filter["area_slug"] = {"$eq": area.area_slug}
        return await self._vector_store.query(
            vector=query_vector,
            top_k=self._settings.retrieval_top_k,
            metadata_filter=metadata_filter,
        )
