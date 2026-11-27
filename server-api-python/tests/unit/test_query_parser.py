from __future__ import annotations

import json

from app.core.config import Settings
from app.core.errors import RateLimitedError
from app.services.query_parser import QueryParser
from tests.fakes import ScriptedLLMClient

VALID = json.dumps(
    {
        "semantic_text": "quiet cafe with good coffee",
        "cuisines": ["cafe", "coffee"],
        "vibe": ["quiet", "work-friendly"],
        "budget": 2,
    }
)


async def test_parse_query_returns_filters(test_settings: Settings) -> None:
    llm = ScriptedLLMClient([VALID])
    filters = await QueryParser(test_settings, llm).parse("quiet cafe with good coffee")
    assert filters.semantic_text == "quiet cafe with good coffee"
    assert filters.cuisines == ("cafe", "coffee")
    assert filters.vibe == ("quiet", "work-friendly")
    assert filters.budget == 2
    assert llm.calls[0]["model"] == test_settings.groq_model_fast


async def test_parse_query_retries_once_then_succeeds(test_settings: Settings) -> None:
    llm = ScriptedLLMClient(["not json", VALID])
    filters = await QueryParser(test_settings, llm).parse("quiet cafe")
    assert len(llm.calls) == 2
    assert filters.semantic_text == "quiet cafe with good coffee"


async def test_parse_query_falls_back_to_raw_query(test_settings: Settings) -> None:
    llm = ScriptedLLMClient(["not json", '{"semantic_text": ""}'])
    filters = await QueryParser(test_settings, llm).parse("quiet cafe")
    assert len(llm.calls) == 2
    assert filters.semantic_text == "quiet cafe"
    assert filters.cuisines == ()


async def test_parse_query_falls_back_on_upstream_error(test_settings: Settings) -> None:
    llm = ScriptedLLMClient([RateLimitedError("groq")])
    filters = await QueryParser(test_settings, llm).parse("quiet cafe")
    assert filters.semantic_text == "quiet cafe"
    assert len(llm.calls) == 1
