"""Score blending and dedupe. Pure functions over retrieved chunks."""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.models import NormalizedLocation, RankedRestaurant, Restaurant, ReviewChunk
from app.integrations.base import VectorMatch
from app.utils.geo import distance_km
from app.utils.text_cleaning import normalize_name

# Similarity dominates; rating and distance are tie-breakers.
_WEIGHT_SIMILARITY = 0.65
_WEIGHT_RATING = 0.20
_WEIGHT_PROXIMITY = 0.15
_NEUTRAL_RATING = 0.7  # 3.5 / 5
_NEUTRAL_PROXIMITY = 0.5


class Ranker:
    def rank(
        self,
        matches: Sequence[VectorMatch],
        location: NormalizedLocation,
    ) -> list[RankedRestaurant]:
        best_by_name: dict[str, RankedRestaurant] = {}
        for match in matches:
            restaurant = Restaurant.from_metadata(dict(match.metadata))
            if restaurant is None:
                continue
            distance = distance_km(location, lat=restaurant.lat, lng=restaurant.lng)
            blended = self._blend(match.score, restaurant.rating, distance)
            candidate = RankedRestaurant(
                chunk=ReviewChunk(id=match.id, score=match.score, restaurant=restaurant),
                blended_score=blended,
                distance_km=distance,
            )
            key = normalize_name(restaurant.name)
            existing = best_by_name.get(key)
            if existing is None or candidate.blended_score > existing.blended_score:
                best_by_name[key] = candidate

        return sorted(best_by_name.values(), key=lambda item: item.blended_score, reverse=True)

    @staticmethod
    def _blend(similarity: float, rating: float | None, distance: float | None) -> float:
        similarity_score = min(max(similarity, 0.0), 1.0)
        rating_score = (rating / 5.0) if rating is not None else _NEUTRAL_RATING
        proximity_score = (
            1.0 / (1.0 + distance / 2.0) if distance is not None else _NEUTRAL_PROXIMITY
        )
        return round(
            _WEIGHT_SIMILARITY * similarity_score
            + _WEIGHT_RATING * rating_score
            + _WEIGHT_PROXIMITY * proximity_score,
            4,
        )
