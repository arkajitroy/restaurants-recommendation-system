"""Domain/application exceptions and their HTTP mapping."""

from __future__ import annotations

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

log = structlog.get_logger(__name__)


class AppError(Exception):
    """Base class for errors we deliberately surface to clients."""

    status_code = 500
    code = "internal_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ConfigurationError(AppError):
    status_code = 500
    code = "configuration_error"


class UpstreamServiceError(AppError):
    status_code = 502
    code = "upstream_error"

    def __init__(self, provider: str, message: str) -> None:
        super().__init__(f"{provider}: {message}")
        self.provider = provider


class RateLimitedError(AppError):
    status_code = 503
    code = "rate_limited"

    def __init__(self, provider: str, retry_after: float | None = None) -> None:
        super().__init__(f"{provider} rate limit reached; retry later")
        self.provider = provider
        self.retry_after = retry_after


class BudgetExhaustedError(AppError):
    status_code = 503
    code = "budget_exhausted"


class LLMOutputError(AppError):
    status_code = 502
    code = "invalid_llm_output"


def _error_body(code: str, message: str) -> dict[str, object]:
    return {"error": {"code": code, "message": message}}


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    headers: dict[str, str] = {}
    if isinstance(exc, RateLimitedError) and exc.retry_after is not None:
        headers["Retry-After"] = str(int(max(1, exc.retry_after)))
    if exc.status_code >= 500:
        log.error("request.failed", code=exc.code, detail=exc.message, status=exc.status_code)
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(exc.code, exc.message),
        headers=headers,
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    log.exception("request.unhandled", path=request.url.path, error=repr(exc))
    return JSONResponse(
        status_code=500,
        content=_error_body("internal_error", "An unexpected error occurred."),
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_error_handler)
