"""Dispatch order (US-04) and carrier mission status (US-05) endpoints."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models.entities import UserAccount
from app.schemas.dispatch import (
    DispatchCreateRequest,
    DispatchListResponse,
    DispatchResponse,
    MissionStatusUpdateRequest,
    ShipmentStatusEnum,
)
from app.services.dispatch_service import DispatchService

router = APIRouter(tags=["Dispatch & Mission Lifecycle (US-04, US-05)"])


@router.post(
    "/dispatch",
    response_model=DispatchResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_dispatch_order(
    payload: DispatchCreateRequest,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles("COORDINATOR", "ADMIN")),
) -> DispatchResponse:
    """Create a dispatch order, book slot, and reserve stock/needs (US-04)."""
    return DispatchService.create_dispatch(db, payload, actor=current_user)


@router.get("/dispatch", response_model=DispatchListResponse)
def list_dispatch_orders(
    mission_status: Optional[ShipmentStatusEnum] = Query(
        default=None, alias="status"
    ),
    carrier_id: Optional[uuid.UUID] = Query(default=None),
    zone_id: Optional[uuid.UUID] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles(
            "COORDINATOR", "ADMIN", "CARRIER", "FIELD_STAFF", "WAREHOUSE_STAFF"
        )
    ),
) -> DispatchListResponse:
    """List dispatch orders; CARRIER callers only see their own assigned missions."""
    effective_carrier_id = (
        current_user.id if current_user.role == "CARRIER" else carrier_id
    )
    return DispatchService.list_dispatches(
        db,
        status_filter=mission_status.value if mission_status is not None else None,
        carrier_id=effective_carrier_id,
        zone_id=zone_id,
    )


@router.get("/dispatch/{mission_id}", response_model=DispatchResponse)
def get_dispatch_order(
    mission_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles(
            "COORDINATOR", "ADMIN", "CARRIER", "FIELD_STAFF", "WAREHOUSE_STAFF"
        )
    ),
) -> DispatchResponse:
    """Fetch a single dispatch order by UUID."""
    return DispatchService.get_dispatch(db, mission_id, requester=current_user)


@router.patch("/missions/{mission_id}/status", response_model=DispatchResponse)
def update_mission_status(
    mission_id: uuid.UUID,
    payload: MissionStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("CARRIER", "FIELD_STAFF", "COORDINATOR", "ADMIN")
    ),
) -> DispatchResponse:
    """Transition a mission status and settle delivery/cancellation (US-05)."""
    return DispatchService.update_mission_status(
        db, mission_id, payload, actor=current_user
    )
