"""Tavily search provider (REST via httpx).

Tavily is the only live-retrieval path in Phase 1; the optional scraper is a
Phase 3, feature-flagged implementation of the same SearchProvider interface.
"""

from __future__ import annotations

from collections.abc import Sequence
from urllib.parse import urlparse

import httpx
import structlog

from app.core.errors import RateLimitedError, UpstreamServiceError
from app.domain.models import Platform
from app.integrations.base import SearchProvider, SearchResponse, SearchResult

log = structlog.get_logger(__name__)

_RATE_LIMIT_STATUSES = {429, 432, 433}
_DEFAULT_CREDITS = {"basic": 1, "advanced": 2}


def platform_for_url(url: str) -> Platform | None:
    host = urlparse(url).netloc.lower()
    if host.endswith("zomato.com") or ".zomato.com" in host:
        return "zomato"
    if host.endswith("swiggy.com") or ".swiggy.com" in host:
        return "swiggy"
    return None


class TavilySearchProvider(SearchProvider):
    def __init__(
        self,
        api_key: str,
        *,
        timeout_seconds: float,
        search_depth: str = "basic",
        base_url: str = "https://api.tavily.com",
    ) -> None:
        self._search_depth = search_depth
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout_seconds,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )

    async def search(
        self,
        query: str,
        *,
        max_results: int,
        include_domains: Sequence[str],
    ) -> SearchResponse:
        payload = {
            "query": query,
            "search_depth": self._search_depth,
            "max_results": max_results,
            "include_domains": list(include_domains),
            "include_answer": False,
            "include_raw_content": False,
            "include_usage": True,
        }
        try:
            response = await self._client.post("/search", json=payload)
        except httpx.HTTPError as exc:
            raise UpstreamServiceError("tavily", str(exc)) from exc

        if response.status_code in _RATE_LIMIT_STATUSES:
            retry_after = response.headers.get("retry-after")
            raise RateLimitedError(
                "tavily",
                retry_after=float(retry_after) if retry_after else None,
            )
        if response.status_code >= 400:
            raise UpstreamServiceError("tavily", f"HTTP {response.status_code}")

        try:
            data = response.json()
        except ValueError as exc:
            raise UpstreamServiceError("tavily", "invalid JSON response") from exc

        results: list[SearchResult] = []
        seen_urls: set[str] = set()
        for item in data.get("results", []):
            url = str(item.get("url", ""))
            platform = platform_for_url(url)
            if platform is None or url in seen_urls:
                continue
            seen_urls.add(url)
            results.append(
                SearchResult(
                    title=str(item.get("title", "")),
                    url=url,
                    content=str(item.get("content", "")),
                    score=float(item.get("score", 0.0)),
                    platform=platform,
                )
            )

        credits = int(
            data.get("usage", {}).get("credits") or _DEFAULT_CREDITS.get(self._search_depth, 1)
        )
        log.info("tavily.search", query=query, results=len(results), credits=credits)
        return SearchResponse(results=results, credits_used=credits)

    async def aclose(self) -> None:
        await self._client.aclose()
