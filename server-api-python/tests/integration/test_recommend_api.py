from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx

from app.api.deps import get_recommendation_service
from app.core.config import Settings
from app.integrations.groq_client import GroqLLMClient
from app.integrations.tavily_client import TavilySearchProvider
from app.main import create_app
from app.services.budget_guard import BudgetGuard
from app.services.ingestion_service import IngestionService
from app.services.query_parser import QueryParser
from app.services.ranker import Ranker
from app.services.recommendation_service import RecommendationService
from app.services.synthesizer import Synthesizer
from tests.conftest import load_fixture
from tests.fakes import FakeEmbedder, InMemoryVectorStore

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
TAVILY_URL = "https://api.tavily.com/search"

TAVILY_URLS = {
    "https://www.zomato.com/kolkata/blue-tokai-coffee-roasters-salt-lake",
    "https://www.swiggy.com/kolkata/cafe-example-sector-v",
}

PAYLOAD = {
    "query": "quiet cafe with good coffee and wifi",
    "location": {"label": "Salt Lake, Kolkata", "lat": 22.58, "lng": 88.41},
    "limit": 5,
}

PARSE_PAYLOAD = {
    "semantic_text": "quiet cafe with coffee and wifi",
    "cuisines": ["cafe", "coffee"],
    "vibe": ["quiet", "work-friendly"],
    "budget": 2,
}


def _groq_completion(model: str, content: str) -> dict[str, Any]:
    return {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
    }


def _groq_handler(
    synthesis_payloads: list[dict[str, Any]],
    *,
    parse_invalid: bool = False,
) -> tuple[Any, dict[str, int]]:
    state = {"parse_calls": 0, "extract_calls": 0, "synthesis_calls": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        system = body["messages"][0]["content"]
        if "convert a natural-language restaurant query" in system:
            state["parse_calls"] += 1
            content = "not json" if parse_invalid else json.dumps(PARSE_PAYLOAD)
        elif "extract restaurant records" in system:
            state["extract_calls"] += 1
            content = json.dumps(load_fixture("groq_extraction.json"))
        else:
            index = state["synthesis_calls"]
            state["synthesis_calls"] += 1
            payload = synthesis_payloads[min(index, len(synthesis_payloads) - 1)]
            content = json.dumps(payload)
        return httpx.Response(200, json=_groq_completion(str(body["model"]), content))

    return handler, state


def _build_service(
    settings: Settings,
    *,
    tavily: TavilySearchProvider,
    groq: GroqLLMClient,
    store: InMemoryVectorStore,
) -> RecommendationService:
    embedder = FakeEmbedder()
    budget = BudgetGuard(monthly_cap=100)
    ingestion = IngestionService(
        settings,
        search=tavily,
        llm=groq,
        embedder=embedder,
        vector_store=store,
        budget_guard=budget,
    )
    return RecommendationService(
        settings,
        query_parser=QueryParser(settings, groq),
        embedder=embedder,
        vector_store=store,
        ingestion_service=ingestion,
        ranker=Ranker(),
        synthesizer=Synthesizer(settings, groq),
        budget_guard=budget,
    )


async def test_recommend_is_grounded_and_second_request_hits_cache(
    test_settings: Settings,
) -> None:
    tavily = TavilySearchProvider("test-key", timeout_seconds=5)
    groq = GroqLLMClient("test-key", timeout_seconds=5, max_retries=0)
    store = InMemoryVectorStore()
    service = _build_service(test_settings, tavily=tavily, groq=groq, store=store)

    app = create_app(test_settings)
    app.dependency_overrides[get_recommendation_service] = lambda: service
    handler, state = _groq_handler([load_fixture("groq_synthesis.json")])

    try:
        with respx.mock(assert_all_called=False) as router:
            tavily_route = router.post(TAVILY_URL).mock(
                return_value=httpx.Response(200, json=load_fixture("tavily_search.json"))
            )
            router.post(GROQ_URL).mock(side_effect=handler)

            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                first = await client.post("/api/v1/recommend", json=PAYLOAD)
                second = await client.post("/api/v1/recommend", json=PAYLOAD)
    finally:
        app.dependency_overrides.clear()
        await tavily.aclose()
        await groq.aclose()

    assert first.status_code == 200
    body = first.json()
    assert body["meta"]["cache"] == "miss"
    assert body["summary"]
    assert body["results"]
    assert all(result["redirect_url"] in TAVILY_URLS for result in body["results"])
    assert body["meta"]["request_id"]

    second_body = second.json()
    assert second_body["meta"]["cache"] == "hit"
    assert second_body["meta"]["request_id"] != body["meta"]["request_id"]
    # Cache-first: the repeat query must not spend another Tavily credit.
    assert tavily_route.call_count == 1
    assert state["extract_calls"] == 1


async def test_recommend_retries_hallucinated_synthesis_once(
    test_settings: Settings,
) -> None:
    tavily = TavilySearchProvider("test-key", timeout_seconds=5)
    groq = GroqLLMClient("test-key", timeout_seconds=5, max_retries=0)
    store = InMemoryVectorStore()
    service = _build_service(test_settings, tavily=tavily, groq=groq, store=store)

    app = create_app(test_settings)
    app.dependency_overrides[get_recommendation_service] = lambda: service
    handler, state = _groq_handler(
        [
            load_fixture("groq_synthesis_hallucinated.json"),
            load_fixture("groq_synthesis.json"),
        ]
    )

    try:
        with respx.mock(assert_all_called=False) as router:
            router.post(TAVILY_URL).mock(
                return_value=httpx.Response(200, json=load_fixture("tavily_search.json"))
            )
            router.post(GROQ_URL).mock(side_effect=handler)

            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post("/api/v1/recommend", json=PAYLOAD)
    finally:
        app.dependency_overrides.clear()
        await tavily.aclose()
        await groq.aclose()

    assert response.status_code == 200
    assert state["synthesis_calls"] == 2
    assert all(result["redirect_url"] in TAVILY_URLS for result in response.json()["results"])
    assert all(result["name"] != "Fake Bistro" for result in response.json()["results"])


async def test_recommend_falls_back_when_llm_keeps_hallucinating(
    test_settings: Settings,
) -> None:
    tavily = TavilySearchProvider("test-key", timeout_seconds=5)
    groq = GroqLLMClient("test-key", timeout_seconds=5, max_retries=0)
    store = InMemoryVectorStore()
    service = _build_service(test_settings, tavily=tavily, groq=groq, store=store)

    app = create_app(test_settings)
    app.dependency_overrides[get_recommendation_service] = lambda: service
    handler, state = _groq_handler([load_fixture("groq_synthesis_hallucinated.json")])

    try:
        with respx.mock(assert_all_called=False) as router:
            router.post(TAVILY_URL).mock(
                return_value=httpx.Response(200, json=load_fixture("tavily_search.json"))
            )
            router.post(GROQ_URL).mock(side_effect=handler)

            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post("/api/v1/recommend", json=PAYLOAD)
    finally:
        app.dependency_overrides.clear()
        await tavily.aclose()
        await groq.aclose()

    assert response.status_code == 200
    assert state["synthesis_calls"] == 2
    body = response.json()
    assert body["results"]
    assert all(result["redirect_url"] in TAVILY_URLS for result in body["results"])
    assert all(result["reason"] for result in body["results"])


async def test_recommend_surfaces_tavily_rate_limit_as_503(test_settings: Settings) -> None:
    tavily = TavilySearchProvider("test-key", timeout_seconds=5)
    groq = GroqLLMClient("test-key", timeout_seconds=5, max_retries=0)
    store = InMemoryVectorStore()
    service = _build_service(test_settings, tavily=tavily, groq=groq, store=store)

    app = create_app(test_settings)
    app.dependency_overrides[get_recommendation_service] = lambda: service
    handler, _ = _groq_handler([load_fixture("groq_synthesis.json")])

    try:
        with respx.mock(assert_all_called=False) as router:
            router.post(TAVILY_URL).mock(
                return_value=httpx.Response(
                    429,
                    headers={"retry-after": "2"},
                    json={"detail": {"error": "rate limited"}},
                )
            )
            router.post(GROQ_URL).mock(side_effect=handler)

            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post("/api/v1/recommend", json=PAYLOAD)
    finally:
        app.dependency_overrides.clear()
        await tavily.aclose()
        await groq.aclose()

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "rate_limited"
    assert response.headers["retry-after"] == "2"


async def test_recommend_survives_invalid_query_parse(test_settings: Settings) -> None:
    tavily = TavilySearchProvider("test-key", timeout_seconds=5)
    groq = GroqLLMClient("test-key", timeout_seconds=5, max_retries=0)
    store = InMemoryVectorStore()
    service = _build_service(test_settings, tavily=tavily, groq=groq, store=store)

    app = create_app(test_settings)
    app.dependency_overrides[get_recommendation_service] = lambda: service
    handler, state = _groq_handler(
        [load_fixture("groq_synthesis.json")],
        parse_invalid=True,
    )

    try:
        with respx.mock(assert_all_called=False) as router:
            router.post(TAVILY_URL).mock(
                return_value=httpx.Response(200, json=load_fixture("tavily_search.json"))
            )
            router.post(GROQ_URL).mock(side_effect=handler)

            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.post("/api/v1/recommend", json=PAYLOAD)
    finally:
        app.dependency_overrides.clear()
        await tavily.aclose()
        await groq.aclose()

    assert response.status_code == 200
    assert state["parse_calls"] == 2
    assert response.json()["results"]


async def test_health_and_readiness_endpoints(test_settings: Settings) -> None:
    app = create_app(test_settings)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/api/v1/health")
        ready = await client.get("/api/v1/ready")

    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["environment"] == "test"
    # No lifespan in ASGITransport, so the embedder is intentionally not loaded.
    assert ready.status_code == 503
    assert "embedding model not loaded" in ready.json()["problems"]


@pytest.mark.parametrize(
    "query",
    ["", "x" * 301],
)
async def test_recommend_validates_query_length(test_settings: Settings, query: str) -> None:
    app = create_app(test_settings)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/recommend",
            json={"query": query, "location": {"label": "Kolkata"}},
        )
    assert response.status_code == 422


async def test_recommend_isolates_areas_within_same_city(test_settings: Settings) -> None:
    tavily = TavilySearchProvider("test-key", timeout_seconds=5)
    groq = GroqLLMClient("test-key", timeout_seconds=5, max_retries=0)
    store = InMemoryVectorStore()
    service = _build_service(test_settings, tavily=tavily, groq=groq, store=store)

    app = create_app(test_settings)
    app.dependency_overrides[get_recommendation_service] = lambda: service
    handler, _ = _groq_handler([load_fixture("groq_synthesis.json")])

    try:
        with respx.mock(assert_all_called=False) as router:
            tavily_route = router.post(TAVILY_URL).mock(
                return_value=httpx.Response(200, json=load_fixture("tavily_search.json"))
            )
            router.post(GROQ_URL).mock(side_effect=handler)

            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                salt_lake = await client.post("/api/v1/recommend", json=PAYLOAD)
                park_street = await client.post(
                    "/api/v1/recommend",
                    json={
                        "query": "quiet cafe with good coffee and wifi",
                        "location": {"label": "Park Street, Kolkata"},
                        "limit": 5,
                    },
                )
    finally:
        app.dependency_overrides.clear()
        await tavily.aclose()
        await groq.aclose()

    assert salt_lake.status_code == 200
    assert park_street.status_code == 200
    assert salt_lake.json()["meta"]["cache"] == "miss"
    assert park_street.json()["meta"]["cache"] == "miss"
    assert tavily_route.call_count == 2
