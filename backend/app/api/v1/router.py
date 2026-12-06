"""API v1 router aggregating auth, dispatch, and warehouse capacity routes."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import auth, dispatch, warehouses

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(dispatch.router)
api_v1_router.include_router(warehouses.router)
