"""Liveness and readiness probes."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.api.deps import ContainerDep, SettingsDep

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(settings: SettingsDep) -> dict[str, str]:
    return {
        "status": "ok",
        "version": settings.app_version,
        "environment": settings.environment,
    }


@router.get("/ready")
async def ready(container: ContainerDep) -> JSONResponse:
    problems: list[str] = []
    missing = container.settings.missing_credentials()
    if missing:
        problems.append(f"missing credentials: {', '.join(missing)}")
    if not container.embedder.is_loaded:
        problems.append("embedding model not loaded")

    if problems:
        return JSONResponse(status_code=503, content={"status": "not_ready", "problems": problems})
    return JSONResponse(status_code=200, content={"status": "ready"})
