from __future__ import annotations

import json

from app.core.config import Settings
from app.domain.models import QueryFilters
from app.services.budget_guard import BudgetGuard
from app.services.ingestion_service import IngestionService
from app.utils.geo import normalize_location
from tests.fakes import (
    FakeEmbedder,
    InMemoryVectorStore,
    ScriptedLLMClient,
    StaticSearchProvider,
    make_search_result,
)

URL = "https://www.zomato.com/kolkata/cafe-example"


def _filters() -> QueryFilters:
    return QueryFilters(
        raw_query="quiet cafe with wifi",
        semantic_text="quiet cafe with wifi",
        cuisines=("cafe",),
        vibe=("quiet",),
    )


async def test_ingestion_grounds_names_and_urls(
    test_settings: Settings,
    fake_embedder: FakeEmbedder,
    memory_store: InMemoryVectorStore,
    budget_guard: BudgetGuard,
) -> None:
    search = StaticSearchProvider(
        [
            make_search_result(
                title="Cafes in Salt Lake - Zomato",
                url=URL,
                content="Cafe Example is a quiet work-friendly cafe with strong coffee.",
            )
        ]
    )
    extraction = {
        "restaurants": [
            {
                "source_index": 0,
                "name": "Cafe Example",
                "rating": 4.3,
                "cuisines": ["cafe"],
                "price_band": 2,
                "summary": "Quiet, work-friendly cafe with strong coffee.",
            },
            {
                "source_index": 0,
                "name": "Invented Bistro",
                "rating": 4.9,
                "cuisines": ["fine dining"],
                "price_band": 4,
                "summary": "Not actually in the snippet.",
            },
            {
                "source_index": 7,
                "name": "Out Of Range",
                "rating": 4.0,
                "cuisines": [],
                "price_band": None,
                "summary": "Bad index.",
            },
        ]
    }
    llm = ScriptedLLMClient([json.dumps(extraction)])

    service = IngestionService(
        test_settings,
        search=search,
        llm=llm,
        embedder=fake_embedder,
        vector_store=memory_store,
        budget_guard=budget_guard,
    )
    upserted = await service.ingest(
        area=normalize_location("Salt Lake, Kolkata"),
        filters=_filters(),
    )

    assert upserted == 1
    assert search.calls == 1
    assert budget_guard.spent == 1
    record = next(iter(memory_store.records.values()))
    assert record.metadata["restaurant_name"] == "Cafe Example"
    assert record.metadata["url"] == URL
    assert record.metadata["city_slug"] == "kolkata"
    assert record.metadata["area_slug"] == "salt-lake"
    assert record.metadata["rating"] == 4.3
    assert len(record.values) == fake_embedder.dimension


async def test_ingestion_returns_zero_on_repeated_invalid_extraction(
    test_settings: Settings,
    fake_embedder: FakeEmbedder,
    memory_store: InMemoryVectorStore,
    budget_guard: BudgetGuard,
) -> None:
    search = StaticSearchProvider(
        [make_search_result(title="Cafes", url=URL, content="Cafe Example is nice.")]
    )
    llm = ScriptedLLMClient(["not json", "still not json"])
    service = IngestionService(
        test_settings,
        search=search,
        llm=llm,
        embedder=fake_embedder,
        vector_store=memory_store,
        budget_guard=budget_guard,
    )

    upserted = await service.ingest(
        area=normalize_location("Salt Lake, Kolkata"),
        filters=_filters(),
    )

    assert upserted == 0
    assert memory_store.records == {}
    assert len(llm.calls) == 2


async def test_ingestion_skips_search_when_budget_exhausted(
    test_settings: Settings,
    fake_embedder: FakeEmbedder,
    memory_store: InMemoryVectorStore,
) -> None:
    search = StaticSearchProvider([])
    llm = ScriptedLLMClient([])
    service = IngestionService(
        test_settings,
        search=search,
        llm=llm,
        embedder=fake_embedder,
        vector_store=memory_store,
        budget_guard=BudgetGuard(monthly_cap=0),
    )

    upserted = await service.ingest(
        area=normalize_location("Salt Lake, Kolkata"),
        filters=_filters(),
    )

    assert upserted == 0
    assert search.calls == 0


async def test_ingestion_assigns_distinct_chunk_ids_per_url(
    test_settings: Settings,
    fake_embedder: FakeEmbedder,
    memory_store: InMemoryVectorStore,
    budget_guard: BudgetGuard,
) -> None:
    search = StaticSearchProvider(
        [
            make_search_result(
                title="Cafes in Salt Lake - Zomato",
                url=URL,
                content="Cafe Example and Blue Tokai are both great cafes in Salt Lake.",
            )
        ]
    )
    extraction = {
        "restaurants": [
            {
                "source_index": 0,
                "name": "Cafe Example",
                "rating": 4.3,
                "cuisines": ["cafe"],
                "price_band": 2,
                "summary": "Great cafe.",
            },
            {
                "source_index": 0,
                "name": "Blue Tokai",
                "rating": 4.5,
                "cuisines": ["coffee"],
                "price_band": 3,
                "summary": "Specialty coffee.",
            },
            {
                "source_index": 0,
                "name": "Cafe Example",
                "rating": 4.3,
                "cuisines": ["cafe"],
                "price_band": 2,
                "summary": "Duplicate extraction of Cafe Example.",
            },
        ]
    }
    llm = ScriptedLLMClient([json.dumps(extraction)])
    service = IngestionService(
        test_settings,
        search=search,
        llm=llm,
        embedder=fake_embedder,
        vector_store=memory_store,
        budget_guard=budget_guard,
    )

    upserted = await service.ingest(
        area=normalize_location("Salt Lake, Kolkata"),
        filters=_filters(),
    )

    assert upserted == 2
    assert len(memory_store.records) == 2
    names = {record.metadata["restaurant_name"] for record in memory_store.records.values()}
    assert names == {"Cafe Example", "Blue Tokai"}
