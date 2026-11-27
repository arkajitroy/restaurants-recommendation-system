"""API contract for POST /api/v1/recommend (see docs/plan.md §4)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.restaurant import RestaurantResult


class Location(BaseModel):
    label: str = Field(min_length=1, max_length=200, examples=["Salt Lake, Kolkata"])
    lat: float | None = Field(default=None, ge=-90, le=90, examples=[22.58])
    lng: float | None = Field(default=None, ge=-180, le=180, examples=[88.41])


class RecommendRequest(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=300,
        examples=["quiet cafe with good coffee and wifi"],
    )
    location: Location
    limit: int = Field(default=5, ge=1, le=10)


class RecommendMeta(BaseModel):
    cache: Literal["hit", "miss"]
    request_id: str


class RecommendResponse(BaseModel):
    summary: str
    results: list[RestaurantResult] = Field(default_factory=list)
    meta: RecommendMeta
