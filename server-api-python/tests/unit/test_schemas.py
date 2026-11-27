from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.llm import ExtractionOutput, ParsedQuery
from app.schemas.recommend import RecommendRequest


def test_recommend_request_defaults_limit() -> None:
    request = RecommendRequest(
        query="quiet cafe",
        location={"label": "Salt Lake, Kolkata"},
    )
    assert request.limit == 5


def test_recommend_request_rejects_empty_query() -> None:
    with pytest.raises(ValidationError):
        RecommendRequest(query="", location={"label": "Kolkata"})


def test_recommend_request_rejects_limit_out_of_range() -> None:
    with pytest.raises(ValidationError):
        RecommendRequest(query="cafe", location={"label": "Kolkata"}, limit=99)


def test_recommend_request_rejects_invalid_coordinates() -> None:
    with pytest.raises(ValidationError):
        RecommendRequest(
            query="cafe",
            location={"label": "Kolkata", "lat": 120, "lng": 88.4},
        )


def test_parsed_query_rejects_invalid_budget() -> None:
    with pytest.raises(ValidationError):
        ParsedQuery(semantic_text="cafe", budget=5)


def test_extraction_rejects_invalid_rating() -> None:
    with pytest.raises(ValidationError):
        ExtractionOutput.model_validate(
            {
                "restaurants": [
                    {
                        "source_index": 0,
                        "name": "Cafe",
                        "rating": 6.0,
                        "summary": "Too good to be true.",
                    }
                ]
            }
        )
