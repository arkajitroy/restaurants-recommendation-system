"""Public response models for the recommend endpoint."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, HttpUrl

from app.domain.models import Platform


class RestaurantResult(BaseModel):
    name: str
    platform: Platform
    rating: float | None = None
    cuisines: list[str] = Field(default_factory=list)
    reason: str
    redirect_url: HttpUrl
    last_updated: date
