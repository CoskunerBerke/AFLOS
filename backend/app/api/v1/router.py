"""API v1 router aggregating all AFLOS backend endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    auth,
    dashboard,
    dispatch,
    inventory,
    map_layers,
    requests,
    time_slots,
    vehicles,
    warehouses,
)

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(dispatch.router)
api_v1_router.include_router(warehouses.router)
api_v1_router.include_router(inventory.router)
api_v1_router.include_router(dashboard.router)
api_v1_router.include_router(requests.router)
api_v1_router.include_router(map_layers.router)
api_v1_router.include_router(admin.router)
api_v1_router.include_router(vehicles.router)
api_v1_router.include_router(time_slots.router)
