from __future__ import annotations

import time

from app.domain.models import NormalizedLocation
from app.integrations.base import VectorMatch
from app.services.ranker import Ranker
from app.utils.geo import normalize_location

NOW = int(time.time())


def _match(
    name: str,
    score: float,
    *,
    rating: float | None = 4.0,
    url: str = "https://www.zomato.com/kolkata/example",
    platform: str = "zomato",
    lat: float | None = None,
    lng: float | None = None,
) -> VectorMatch:
    metadata: dict[str, object] = {
        "restaurant_name": name,
        "platform": platform,
        "url": url,
        "rating": rating,
        "cuisines": ["cafe"],
        "city_slug": "kolkata",
        "area_slug": "salt-lake",
        "fetched_at": NOW,
        "text": f"{name} is a cafe.",
    }
    if lat is not None:
        metadata["lat"] = lat
    if lng is not None:
        metadata["lng"] = lng
    return VectorMatch(id=f"{name}-{score}", score=score, metadata=metadata)


def _location() -> NormalizedLocation:
    return normalize_location("Salt Lake, Kolkata")


def test_ranker_dedupes_by_normalized_name_keeping_best() -> None:
    ranked = Ranker().rank(
        [
            _match("Cafe Example", 0.4),
            _match("Cafe  Example!", 0.9),
        ],
        _location(),
    )
    assert len(ranked) == 1
    assert ranked[0].chunk.score == 0.9


def test_ranker_orders_by_blended_score() -> None:
    ranked = Ranker().rank(
        [
            _match("Low Similarity", 0.3, rating=5.0),
            _match("High Similarity", 0.95, rating=3.0),
        ],
        _location(),
    )
    assert ranked[0].restaurant.name == "High Similarity"


def test_ranker_skips_invalid_metadata() -> None:
    invalid = VectorMatch(id="bad", score=0.99, metadata={"restaurant_name": "No URL"})
    ranked = Ranker().rank([invalid, _match("Valid Place", 0.5)], _location())
    assert [item.restaurant.name for item in ranked] == ["Valid Place"]


def test_ranker_prefers_nearer_restaurant_when_other_signals_equal() -> None:
    location = normalize_location("Salt Lake, Kolkata", lat=22.58, lng=88.41)
    ranked = Ranker().rank(
        [
            _match("Far Place", 0.8, rating=4.0, lat=22.70, lng=88.60),
            _match("Near Place", 0.8, rating=4.0, lat=22.581, lng=88.411),
        ],
        location,
    )
    assert ranked[0].restaurant.name == "Near Place"
    assert ranked[0].distance_km is not None
