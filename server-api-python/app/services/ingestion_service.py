"""Tavily -> clean -> extract (Groq fast) -> embed -> upsert.

The LLM never supplies a URL. It references a snippet by index; the URL and
platform are attached from Tavily metadata, which keeps redirect links
verifiable end to end.
"""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from dataclasses import dataclass

import structlog
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.models import NormalizedLocation, Platform, QueryFilters
from app.integrations.base import (
    Embedder,
    LLMClient,
    SearchProvider,
    SearchResult,
    VectorRecord,
    VectorStore,
)
from app.schemas.llm import ExtractedRestaurant, ExtractionOutput
from app.services.budget_guard import BudgetGuard
from app.utils.hashing import stable_chunk_id
from app.utils.prompts import load_prompt
from app.utils.text_cleaning import clean_snippet, normalize_name

log = structlog.get_logger(__name__)

INCLUDE_DOMAINS = ("zomato.com", "swiggy.com")
_MAX_ATTEMPTS = 2
_MAX_SNIPPET_CHARS = 500


@dataclass(frozen=True)
class _Snippet:
    index: int
    title: str
    url: str
    platform: Platform
    content: str

    @property
    def searchable_text(self) -> str:
        return normalize_name(f"{self.title} {self.content}")


class IngestionService:
    def __init__(
        self,
        settings: Settings,
        *,
        search: SearchProvider,
        llm: LLMClient,
        embedder: Embedder,
        vector_store: VectorStore,
        budget_guard: BudgetGuard,
    ) -> None:
        self._settings = settings
        self._search = search
        self._llm = llm
        self._embedder = embedder
        self._vector_store = vector_store
        self._budget = budget_guard
        self._prompt = load_prompt("extract_restaurant.md")

    async def ingest(self, *, area: NormalizedLocation, filters: QueryFilters) -> int:
        if not self._budget.can_spend(1):
            log.warning("ingestion.budget_exhausted")
            return 0

        query = self._build_search_query(area, filters)
        search_response = await self._search.search(
            query,
            max_results=self._settings.tavily_max_results,
            include_domains=INCLUDE_DOMAINS,
        )
        self._budget.record(search_response.credits_used)

        snippets = self._build_snippets(search_response.results)
        if not snippets:
            log.info("ingestion.no_snippets", query=query)
            return 0

        extracted = await self._extract(snippets)
        if not extracted:
            return 0

        records = self._build_records(extracted, snippets, area)
        if not records:
            return 0

        vectors = await self._embedder.embed_documents(
            [str(record.metadata["text"]) for record in records]
        )
        if len(vectors) != len(records):
            log.error(
                "ingestion.embedding_count_mismatch",
                records=len(records),
                vectors=len(vectors),
            )
            return 0

        embedded = [
            VectorRecord(id=record.id, values=vector, metadata=record.metadata)
            for record, vector in zip(records, vectors, strict=True)
        ]
        upserted = await self._vector_store.upsert(embedded)
        log.info("ingestion.completed", query=query, extracted=len(extracted), upserted=upserted)
        return upserted

    @staticmethod
    def _build_search_query(area: NormalizedLocation, filters: QueryFilters) -> str:
        descriptor_terms = [*filters.cuisines[:2], *filters.vibe[:2]]
        descriptor = " ".join(descriptor_terms) or filters.semantic_text
        return f"best {descriptor} restaurants in {area.label}"

    @staticmethod
    def _build_snippets(results: Sequence[SearchResult]) -> list[_Snippet]:
        snippets: list[_Snippet] = []
        for result in results:
            content = clean_snippet(getattr(result, "content", ""), max_chars=_MAX_SNIPPET_CHARS)
            title = clean_snippet(getattr(result, "title", ""), max_chars=120)
            url = str(getattr(result, "url", ""))
            platform = getattr(result, "platform", None)
            if not content or not url or platform is None:
                continue
            snippets.append(
                _Snippet(
                    index=len(snippets),
                    title=title,
                    url=url,
                    platform=platform,
                    content=content,
                )
            )
        return snippets

    async def _extract(self, snippets: list[_Snippet]) -> list[ExtractedRestaurant]:
        payload = json.dumps(
            {
                "snippets": [
                    {
                        "index": snippet.index,
                        "title": snippet.title,
                        "url": snippet.url,
                        "content": snippet.content,
                    }
                    for snippet in snippets
                ]
            },
            ensure_ascii=False,
        )

        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                raw = await self._llm.complete_json(
                    model=self._settings.groq_model_fast,
                    system_prompt=self._prompt,
                    user_prompt=payload,
                    temperature=0.0,
                    max_tokens=1200,
                )
                output = ExtractionOutput.model_validate_json(raw)
            except (ValidationError, ValueError) as exc:
                log.warning("ingestion.invalid_extraction", attempt=attempt, error=str(exc))
                continue
            except AppError as exc:
                log.warning("ingestion.llm_failed", attempt=attempt, error=exc.message)
                return []

            grounded = self._ground_extraction(output, snippets)
            if grounded:
                return grounded
            log.warning("ingestion.ungrounded_extraction", attempt=attempt)

        return []

    @staticmethod
    def _ground_extraction(
        output: ExtractionOutput,
        snippets: list[_Snippet],
    ) -> list[ExtractedRestaurant]:
        grounded: list[ExtractedRestaurant] = []
        for item in output.restaurants:
            if item.source_index >= len(snippets):
                continue
            snippet = snippets[item.source_index]
            if normalize_name(item.name) not in snippet.searchable_text:
                continue
            grounded.append(item)
        return grounded

    def _build_records(
        self,
        extracted: list[ExtractedRestaurant],
        snippets: list[_Snippet],
        area: NormalizedLocation,
    ) -> list[VectorRecord]:
        fetched_at = int(time.time())
        records: list[VectorRecord] = []
        chunk_counts: dict[tuple[str, str], int] = {}
        seen_names: set[tuple[str, str]] = set()
        for item in extracted:
            snippet = snippets[item.source_index]
            dedupe_key = (snippet.url, normalize_name(item.name))
            if dedupe_key in seen_names:
                continue
            seen_names.add(dedupe_key)

            url_key = (snippet.platform, snippet.url)
            chunk_index = chunk_counts.get(url_key, 0)
            chunk_counts[url_key] = chunk_index + 1

            text = clean_snippet(
                f"{item.name}. {item.summary} "
                f"Cuisines: {', '.join(item.cuisines) or 'unknown'}. "
                f"Rating: {item.rating if item.rating is not None else 'unknown'}.",
                max_chars=_MAX_SNIPPET_CHARS,
            )
            metadata: dict[str, object] = {
                "restaurant_name": item.name,
                "platform": snippet.platform,
                "url": snippet.url,
                "city_slug": area.city_slug,
                "area_slug": area.area_slug,
                "fetched_at": fetched_at,
                "text": text,
            }
            if item.rating is not None:
                metadata["rating"] = item.rating
            if item.cuisines:
                metadata["cuisines"] = item.cuisines
            if item.price_band is not None:
                metadata["price_band"] = item.price_band

            records.append(
                VectorRecord(
                    id=stable_chunk_id(snippet.platform, snippet.url, chunk_index),
                    values=[],
                    metadata=metadata,
                )
            )
        return records
