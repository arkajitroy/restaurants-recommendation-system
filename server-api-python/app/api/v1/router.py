from fastapi import APIRouter

from app.api.v1 import health, recommend

router = APIRouter()
router.include_router(health.router)
router.include_router(recommend.router)
