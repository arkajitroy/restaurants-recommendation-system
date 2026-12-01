"""Groq chat client with JSON mode and 429 retry-after backoff."""

from __future__ import annotations

import asyncio
from typing import Any

import structlog
from groq import APIError, AsyncGroq, RateLimitError

from app.core.errors import RateLimitedError, UpstreamServiceError
from app.integrations.base import LLMClient

log = structlog.get_logger(__name__)


def _retry_after_seconds(exc: RateLimitError) -> float | None:
    response = getattr(exc, "response", None)
    if response is None:
        return None
    raw = response.headers.get("retry-after")
    if raw is None:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        return None


class GroqLLMClient(LLMClient):
    def __init__(
        self,
        api_key: str,
        *,
        timeout_seconds: float,
        max_retries: int,
    ) -> None:
        self._client = AsyncGroq(api_key=api_key, timeout=timeout_seconds, max_retries=0)
        self._max_retries = max_retries

    async def complete_json(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        if "gpt-oss" in model:
            kwargs["reasoning_effort"] = "low"
            if max_tokens is not None:
                kwargs["max_tokens"] = max(max_tokens, 4096)

        for attempt in range(self._max_retries + 1):
            try:
                completion = await self._client.chat.completions.create(**kwargs)
            except RateLimitError as exc:
                retry_after = _retry_after_seconds(exc)
                if attempt >= self._max_retries:
                    raise RateLimitedError("groq", retry_after=retry_after) from exc
                delay = retry_after if retry_after is not None else min(2.0**attempt, 8.0)
                log.warning("groq.rate_limited", attempt=attempt + 1, delay_seconds=delay)
                await asyncio.sleep(delay)
                continue
            except APIError as exc:
                raise UpstreamServiceError("groq", str(exc)) from exc

            content = completion.choices[0].message.content
            if not isinstance(content, str) or not content:
                raise UpstreamServiceError("groq", "empty completion")
            return content

        raise RateLimitedError("groq")  # pragma: no cover - loop always returns or raises

    async def aclose(self) -> None:
        await self._client.close()
