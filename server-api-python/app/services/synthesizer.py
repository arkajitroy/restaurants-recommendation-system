"""Grounded synthesis with the Groq 70B model.

Grounding contract:
- the model returns only `source_index`, `name` and `reason`;
- the index must exist in the candidate list;
- the returned name must match the context name;
- redirect URLs, ratings and cuisines always come from stored metadata.

Validation failures get exactly one retry. If the second attempt still fails we
degrade to a deterministic summary of the top ranked candidates rather than
returning a 5xx or an ungrounded answer.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import structlog
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.models import RankedRestaurant
from app.integrations.base import LLMClient
from app.schemas.llm import SynthesisOutput
from app.schemas.restaurant import RestaurantResult
from app.utils.prompts import load_prompt
from app.utils.text_cleaning import names_match, normalize_name

log = structlog.get_logger(__name__)

_MAX_ATTEMPTS = 2
_CONTEXT_SNIPPET_CHARS = 300
_FALLBACK_REASON_CHARS = 180


class GroundingError(Exception):
    """The model referenced a restaurant that is not in the context."""


@dataclass(frozen=True)
class SynthesisResult:
    summary: str
    results: list[RestaurantResult]
    used_fallback: bool = False


class Synthesizer:
    def __init__(self, settings: Settings, llm: LLMClient) -> None:
        self._settings = settings
        self._llm = llm
        self._prompt = load_prompt("synthesize.md")

    async def synthesize(
        self,
        *,
        query: str,
        candidates: list[RankedRestaurant],
        limit: int,
        area_label: str,
    ) -> SynthesisResult:
        if not candidates:
            return SynthesisResult(
                summary=f"No strong matches were found for '{query}' near {area_label}.",
                results=[],
            )

        context = [
            {
                "source_index": index,
                "name": candidate.restaurant.name,
                "platform": candidate.restaurant.platform,
                "rating": candidate.restaurant.rating,
                "cuisines": candidate.restaurant.cuisines,
                "snippet": candidate.restaurant.text[:_CONTEXT_SNIPPET_CHARS],
            }
            for index, candidate in enumerate(candidates)
        ]
        user_prompt = json.dumps(
            {"query": query, "limit": limit, "context": context},
            ensure_ascii=False,
        )

        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                raw = await self._llm.complete_json(
                    model=self._settings.groq_model_synth,
                    system_prompt=self._prompt,
                    user_prompt=user_prompt,
                    temperature=0.2,
                    max_tokens=self._settings.groq_synth_max_tokens,
                )
                output = SynthesisOutput.model_validate_json(raw)
                results = self._ground(output, candidates, limit)
            except (ValidationError, ValueError) as exc:
                log.warning("synthesis.invalid_output", attempt=attempt, error=str(exc))
                continue
            except GroundingError as exc:
                log.warning("synthesis.ungrounded", attempt=attempt, error=str(exc))
                continue
            except AppError as exc:
                log.warning("synthesis.llm_failed", attempt=attempt, error=exc.message)
                break
            return SynthesisResult(summary=output.summary, results=results)

        log.warning("synthesis.fallback", query=query, candidates=len(candidates))
        return self._fallback(
            query=query,
            candidates=candidates,
            limit=limit,
            area_label=area_label,
        )

    @staticmethod
    def _ground(
        output: SynthesisOutput,
        candidates: list[RankedRestaurant],
        limit: int,
    ) -> list[RestaurantResult]:
        results: list[RestaurantResult] = []
        seen: set[str] = set()
        for item in output.results:
            if item.source_index >= len(candidates):
                raise GroundingError(f"source_index {item.source_index} out of range")
            candidate = candidates[item.source_index]
            restaurant = candidate.restaurant
            if not names_match(item.name, restaurant.name):
                raise GroundingError(f"name mismatch: {item.name!r} != {restaurant.name!r}")

            key = normalize_name(restaurant.name)
            if key in seen:
                continue
            seen.add(key)
            results.append(
                RestaurantResult(
                    name=restaurant.name,
                    platform=restaurant.platform,
                    rating=restaurant.rating,
                    cuisines=restaurant.cuisines,
                    reason=item.reason,
                    redirect_url=restaurant.url,
                    last_updated=restaurant.last_updated.date(),
                )
            )
            if len(results) >= limit:
                break
        return results

    @staticmethod
    def _fallback(
        *,
        query: str,
        candidates: list[RankedRestaurant],
        limit: int,
        area_label: str,
    ) -> SynthesisResult:
        results: list[RestaurantResult] = []
        for candidate in candidates[:limit]:
            restaurant = candidate.restaurant
            reason = restaurant.text[:_FALLBACK_REASON_CHARS].strip()
            if not reason:
                reason = f"Top-rated {restaurant.platform} option near {area_label}."
            results.append(
                RestaurantResult(
                    name=restaurant.name,
                    platform=restaurant.platform,
                    rating=restaurant.rating,
                    cuisines=restaurant.cuisines,
                    reason=reason,
                    redirect_url=restaurant.url,
                    last_updated=restaurant.last_updated.date(),
                )
            )
        return SynthesisResult(
            summary=f"Showing the closest cached matches for '{query}' near {area_label}.",
            results=results,
            used_fallback=True,
        )
