"""Warehouse capacity monitoring and atomic m3 reservation endpoints (US-10)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models.entities import UserAccount
from app.schemas.warehouse import (
    CapacityMutationRequest,
    CapacityMutationResponse,
    CapacityTransferRequest,
    CapacityTransferResponse,
    WarehouseCapacityResponse,
    WarehouseListResponse,
)
from app.services.warehouse_capacity_service import WarehouseCapacityService

router = APIRouter(prefix="/warehouses", tags=["Warehouse Capacity Control (US-10)"])

ALL_AUTHENTICATED_ROLES = (
    "COORDINATOR",
    "ADMIN",
    "WAREHOUSE_STAFF",
    "FIELD_STAFF",
    "CARRIER",
    "REPORTER",
)


@router.get("", response_model=WarehouseListResponse)
def list_warehouses(
    db: Session = Depends(get_db),
    _: UserAccount = Depends(require_roles(*ALL_AUTHENTICATED_ROLES)),
) -> WarehouseListResponse:
    """List all warehouses with current cubic-meter capacity & occupancy percentages."""
    return WarehouseCapacityService.list_warehouses(db)


@router.post("/capacity/transfer", response_model=CapacityTransferResponse)
def transfer_warehouse_capacity(
    payload: CapacityTransferRequest,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("WAREHOUSE_STAFF", "COORDINATOR", "ADMIN")
    ),
) -> CapacityTransferResponse:
    """Deadlock-free atomic transfer of used m3 capacity between two warehouses."""
    return WarehouseCapacityService.transfer_capacity(db, payload, actor=current_user)


@router.get("/{warehouse_id}/capacity", response_model=WarehouseCapacityResponse)
def get_warehouse_capacity(
    warehouse_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: UserAccount = Depends(require_roles(*ALL_AUTHENTICATED_ROLES)),
) -> WarehouseCapacityResponse:
    """Get a single warehouse's current m3 capacity metrics."""
    return WarehouseCapacityService.get_warehouse_capacity(db, warehouse_id)


@router.post(
    "/{warehouse_id}/capacity/reserve", response_model=CapacityMutationResponse
)
def reserve_warehouse_capacity(
    warehouse_id: uuid.UUID,
    payload: CapacityMutationRequest,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("WAREHOUSE_STAFF", "COORDINATOR", "ADMIN")
    ),
) -> CapacityMutationResponse:
    """Reserve m3 space for incoming cargo; rejects overflow with HTTP 409."""
    return WarehouseCapacityService.reserve_capacity(
        db, warehouse_id, payload, actor=current_user
    )


@router.post(
    "/{warehouse_id}/capacity/release", response_model=CapacityMutationResponse
)
def release_warehouse_capacity(
    warehouse_id: uuid.UUID,
    payload: CapacityMutationRequest,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("WAREHOUSE_STAFF", "COORDINATOR", "ADMIN")
    ),
) -> CapacityMutationResponse:
    """Release m3 space upon outgoing cargo dispatch."""
    return WarehouseCapacityService.release_capacity(
        db, warehouse_id, payload, actor=current_user
    )
