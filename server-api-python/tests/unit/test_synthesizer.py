from __future__ import annotations

import json
import time

from app.core.config import Settings
from app.domain.models import RankedRestaurant, Restaurant, ReviewChunk
from app.services.synthesizer import Synthesizer
from tests.fakes import ScriptedLLMClient

NOW = int(time.time())


def _candidate(
    name: str,
    *,
    url: str,
    rating: float = 4.2,
    text: str = "Quiet seating and good coffee.",
) -> RankedRestaurant:
    restaurant = Restaurant(
        name=name,
        platform="zomato",
        url=url,
        rating=rating,
        cuisines=["cafe"],
        city_slug="kolkata",
        area_slug="salt-lake",
        fetched_at=NOW,
        text=text,
    )
    return RankedRestaurant(
        chunk=ReviewChunk(id=name, score=0.9, restaurant=restaurant),
        blended_score=0.9,
    )


def _candidates() -> list[RankedRestaurant]:
    return [
        _candidate("Blue Tokai", url="https://www.zomato.com/kolkata/blue-tokai"),
        _candidate("Cafe Example", url="https://www.swiggy.com/kolkata/cafe-example"),
    ]


async def test_synthesize_grounds_urls_in_metadata(test_settings: Settings) -> None:
    llm = ScriptedLLMClient(
        [
            json.dumps(
                {
                    "summary": "Two calm cafes.",
                    "results": [
                        {
                            "source_index": 1,
                            "name": "Cafe Example",
                            "reason": "Work-friendly with wifi. See https://evil.example/fake",
                        }
                    ],
                }
            )
        ]
    )
    result = await Synthesizer(test_settings, llm).synthesize(
        query="quiet cafe",
        candidates=_candidates(),
        limit=5,
        area_label="Salt Lake, Kolkata",
    )
    assert result.used_fallback is False
    assert len(result.results) == 1
    assert str(result.results[0].redirect_url) == "https://www.swiggy.com/kolkata/cafe-example"
    assert result.results[0].name == "Cafe Example"


async def test_synthesize_rejects_hallucinated_name_then_falls_back(
    test_settings: Settings,
) -> None:
    hallucinated = json.dumps(
        {
            "summary": "Fake pick.",
            "results": [{"source_index": 0, "name": "Invented Bistro", "reason": "Nope"}],
        }
    )
    llm = ScriptedLLMClient([hallucinated, hallucinated])
    result = await Synthesizer(test_settings, llm).synthesize(
        query="quiet cafe",
        candidates=_candidates(),
        limit=5,
        area_label="Salt Lake, Kolkata",
    )
    assert len(llm.calls) == 2
    assert result.used_fallback is True
    assert len(result.results) == 2
    assert {str(item.redirect_url) for item in result.results} == {
        "https://www.zomato.com/kolkata/blue-tokai",
        "https://www.swiggy.com/kolkata/cafe-example",
    }


async def test_synthesize_rejects_out_of_range_index(test_settings: Settings) -> None:
    out_of_range = json.dumps(
        {
            "summary": "Bad index.",
            "results": [{"source_index": 9, "name": "Blue Tokai", "reason": "Nope"}],
        }
    )
    llm = ScriptedLLMClient([out_of_range, out_of_range])
    result = await Synthesizer(test_settings, llm).synthesize(
        query="quiet cafe",
        candidates=_candidates(),
        limit=1,
        area_label="Salt Lake, Kolkata",
    )
    assert result.used_fallback is True
    assert len(result.results) == 1


async def test_synthesize_retries_then_accepts_grounded_output(
    test_settings: Settings,
) -> None:
    invalid = "not json"
    valid = json.dumps(
        {
            "summary": "Good match.",
            "results": [
                {"source_index": 0, "name": "Blue Tokai", "reason": "Quiet and good coffee."}
            ],
        }
    )
    llm = ScriptedLLMClient([invalid, valid])
    result = await Synthesizer(test_settings, llm).synthesize(
        query="quiet cafe",
        candidates=_candidates(),
        limit=5,
        area_label="Salt Lake, Kolkata",
    )
    assert len(llm.calls) == 2
    assert result.used_fallback is False
    assert result.results[0].name == "Blue Tokai"


async def test_synthesize_empty_results_is_valid(test_settings: Settings) -> None:
    llm = ScriptedLLMClient([json.dumps({"summary": "Nothing fits.", "results": []})])
    result = await Synthesizer(test_settings, llm).synthesize(
        query="quiet cafe",
        candidates=_candidates(),
        limit=5,
        area_label="Salt Lake, Kolkata",
    )
    assert result.results == []
    assert result.used_fallback is False


async def test_synthesize_no_candidates_short_circuits(test_settings: Settings) -> None:
    llm = ScriptedLLMClient([])
    result = await Synthesizer(test_settings, llm).synthesize(
        query="quiet cafe",
        candidates=[],
        limit=5,
        area_label="Salt Lake, Kolkata",
    )
    assert result.results == []
    assert llm.calls == []
