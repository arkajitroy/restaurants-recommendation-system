"""Schemas for LLM input/output. Every LLM response is validated against one of
these before it can influence a user-visible result.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class ParsedQuery(BaseModel):
    semantic_text: str = Field(min_length=1, max_length=300)
    cuisines: list[str] = Field(default_factory=list, max_length=5)
    vibe: list[str] = Field(default_factory=list, max_length=5)
    budget: int | None = Field(default=None, ge=1, le=4)

    @field_validator("cuisines", "vibe")
    @classmethod
    def _clean_terms(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            term = value.strip().lower()
            if term and term not in cleaned:
                cleaned.append(term[:40])
        return cleaned


class ExtractedRestaurant(BaseModel):
    source_index: int = Field(ge=0)
    name: str = Field(min_length=1, max_length=120)
    rating: float | None = Field(default=None, ge=0, le=5)
    cuisines: list[str] = Field(default_factory=list, max_length=8)
    price_band: int | None = Field(default=None, ge=1, le=4)
    summary: str = Field(min_length=1, max_length=500)

    @field_validator("cuisines")
    @classmethod
    def _clean_cuisines(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            term = value.strip().lower()
            if term and term not in cleaned:
                cleaned.append(term[:40])
        return cleaned


class ExtractionOutput(BaseModel):
    restaurants: list[ExtractedRestaurant] = Field(default_factory=list, max_length=10)


class SynthesisItem(BaseModel):
    source_index: int = Field(ge=0)
    name: str = Field(min_length=1, max_length=120)
    reason: str = Field(min_length=1, max_length=300)


class SynthesisOutput(BaseModel):
    summary: str = Field(min_length=1, max_length=600)
    results: list[SynthesisItem] = Field(default_factory=list, max_length=10)
