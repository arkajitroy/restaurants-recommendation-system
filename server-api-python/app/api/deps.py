"""FastAPI dependency wiring. Routes depend on services, never on SDKs."""

from __future__ import annotations

from typing import Annotated, cast

from fastapi import Depends, Request

from app.container import Container
from app.core.config import Settings
from app.services.recommendation_service import RecommendationService


def get_container(request: Request) -> Container:
    return cast(Container, request.app.state.container)


def get_settings(container: Annotated[Container, Depends(get_container)]) -> Settings:
    return container.settings


def get_recommendation_service(
    container: Annotated[Container, Depends(get_container)],
) -> RecommendationService:
    return container.recommendation_service


SettingsDep = Annotated[Settings, Depends(get_settings)]
ContainerDep = Annotated[Container, Depends(get_container)]
RecommendationServiceDep = Annotated[RecommendationService, Depends(get_recommendation_service)]
