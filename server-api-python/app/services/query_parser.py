"""Natural-language query -> QueryFilters using the fast Groq model."""

from __future__ import annotations

import json

import structlog
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.models import QueryFilters
from app.integrations.base import LLMClient
from app.schemas.llm import ParsedQuery
from app.utils.prompts import load_prompt

log = structlog.get_logger(__name__)

_MAX_ATTEMPTS = 2


class QueryParser:
    def __init__(self, settings: Settings, llm: LLMClient) -> None:
        self._settings = settings
        self._llm = llm
        self._prompt = load_prompt("parse_query.md")

    async def parse(self, query: str) -> QueryFilters:
        user_prompt = json.dumps({"query": query}, ensure_ascii=False)
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                raw = await self._llm.complete_json(
                    model=self._settings.groq_model_fast,
                    system_prompt=self._prompt,
                    user_prompt=user_prompt,
                    temperature=0.0,
                    max_tokens=400,
                )
                parsed = ParsedQuery.model_validate_json(raw)
            except (ValidationError, ValueError) as exc:
                log.warning("query_parser.invalid_output", attempt=attempt, error=str(exc))
                continue
            except AppError as exc:
                log.warning("query_parser.llm_failed", attempt=attempt, error=exc.message)
                break
            return QueryFilters(
                raw_query=query,
                semantic_text=parsed.semantic_text,
                cuisines=tuple(parsed.cuisines),
                vibe=tuple(parsed.vibe),
                budget=parsed.budget,
            )

        log.warning("query_parser.fallback_to_raw_query", query=query)
        return QueryFilters(raw_query=query, semantic_text=query)
