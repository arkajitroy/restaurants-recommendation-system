"""POST /api/v1/recommend — thin transport layer, no business logic."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.api.deps import RecommendationServiceDep
from app.schemas.recommend import RecommendRequest, RecommendResponse

router = APIRouter(tags=["recommend"])


@router.post("/recommend", response_model=RecommendResponse)
async def recommend(
    payload: RecommendRequest,
    request: Request,
    service: RecommendationServiceDep,
) -> RecommendResponse:
    request_id: str = request.state.request_id
    return await service.recommend(payload, request_id=request_id)
