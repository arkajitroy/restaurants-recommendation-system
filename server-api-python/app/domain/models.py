"""Pure domain models shared by services. No I/O, no framework imports."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

Platform = Literal["zomato", "swiggy"]


@dataclass(frozen=True)
class QueryFilters:
    """Structured interpretation of the user's natural-language query."""

    raw_query: str
    semantic_text: str
    cuisines: tuple[str, ...] = ()
    vibe: tuple[str, ...] = ()
    budget: int | None = None

    @property
    def search_phrase(self) -> str:
        parts = [self.semantic_text.strip()]
        parts.extend(self.cuisines)
        parts.extend(self.vibe)
        return " ".join(part for part in parts if part).strip()


@dataclass(frozen=True)
class NormalizedLocation:
    label: str
    city_slug: str
    area_slug: str
    lat: float | None = None
    lng: float | None = None


class Restaurant(BaseModel):
    """A restaurant as stored in vector metadata and returned to the client."""

    model_config = ConfigDict(extra="ignore")

    name: str = Field(min_length=1)
    platform: Platform
    url: str = Field(min_length=1)
    rating: float | None = Field(default=None, ge=0, le=5)
    cuisines: list[str] = Field(default_factory=list)
    price_band: int | None = Field(default=None, ge=1, le=4)
    city_slug: str = ""
    area_slug: str = ""
    lat: float | None = None
    lng: float | None = None
    fetched_at: int = 0
    text: str = ""

    @classmethod
    def from_metadata(cls, metadata: dict[str, Any]) -> Restaurant | None:
        """Tolerantly parse a Pinecone metadata dict; return None if unusable."""
        payload = {
            "name": metadata.get("restaurant_name"),
            "platform": metadata.get("platform"),
            "url": metadata.get("url"),
            "rating": metadata.get("rating"),
            "cuisines": metadata.get("cuisines") or [],
            "price_band": metadata.get("price_band"),
            "city_slug": metadata.get("city_slug") or "",
            "area_slug": metadata.get("area_slug") or "",
            "lat": metadata.get("lat"),
            "lng": metadata.get("lng"),
            "fetched_at": metadata.get("fetched_at") or 0,
            "text": metadata.get("text") or "",
        }
        try:
            return cls.model_validate(payload)
        except ValidationError:
            return None

    @property
    def last_updated(self) -> datetime:
        return datetime.fromtimestamp(self.fetched_at or 0, tz=UTC)


@dataclass(frozen=True)
class ReviewChunk:
    """A retrieved vector hit paired with its parsed restaurant."""

    id: str
    score: float
    restaurant: Restaurant


@dataclass(frozen=True)
class RankedRestaurant:
    chunk: ReviewChunk
    blended_score: float
    distance_km: float | None = None
    reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def restaurant(self) -> Restaurant:
        return self.chunk.restaurant
