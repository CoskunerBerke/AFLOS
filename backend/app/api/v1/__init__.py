"""Version 1 API router aggregation for AFLOS."""

from fastapi import APIRouter

from app.api.v1.map_layers import router as map_layers_router
from app.api.v1.requests import router as requests_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(requests_router)
api_v1_router.include_router(map_layers_router)

__all__ = ["api_v1_router"]
