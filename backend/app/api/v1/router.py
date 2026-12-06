"""API v1 router aggregating Sprint 3 backend endpoints seamlessly."""

from __future__ import annotations

import importlib

from fastapi import APIRouter

from app.api.v1.endpoints import map_layers, requests

api_v1_router = APIRouter(prefix="/api/v1")

# Auto-register sibling Sprint 3 routers (auth, dispatch, warehouses) when merged.
for _sibling_module in ("auth", "dispatch", "warehouses"):
    try:
        _mod = importlib.import_module(f"app.api.v1.endpoints.{_sibling_module}")
        api_v1_router.include_router(_mod.router)
    except ModuleNotFoundError:
        pass

api_v1_router.include_router(requests.router)
api_v1_router.include_router(map_layers.router)
