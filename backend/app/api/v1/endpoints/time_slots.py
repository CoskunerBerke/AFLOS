"""Aid-zone arrival time-slot query endpoints (US-04)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.api.errors import APIError
from app.models.entities import UserAccount
from app.schemas.time_slot import TimeSlotListResponse, TimeSlotResponse
from app.services.audit_service import normalize_query_dt
from app.services.time_slot_service import TimeSlotService

router = APIRouter(prefix="/time-slots", tags=["Zone Time Slots (US-04)"])

SLOT_READ_ROLES = (
    "COORDINATOR",
    "ADMIN",
    "CARRIER",
    "FIELD_STAFF",
    "WAREHOUSE_STAFF",
)


@router.get(
    "",
    response_model=TimeSlotListResponse,
    summary="List aid-zone arrival time slots with quota availability (US-04)",
)
def list_time_slots(
    response: Response,
    zone_id: Optional[uuid.UUID] = Query(default=None),
    available_only: bool = Query(default=False),
    active_zones_only: bool = Query(default=True),
    from_ts: Optional[datetime] = Query(default=None, alias="from"),
    to_ts: Optional[datetime] = Query(default=None, alias="to"),
    db: Session = Depends(get_db),
    _: UserAccount = Depends(require_roles(*SLOT_READ_ROLES)),
) -> TimeSlotListResponse:
    """List zone arrival time windows ordered chronologically."""
    response.headers["Cache-Control"] = "no-store"

    if (
        from_ts is not None
        and to_ts is not None
        and normalize_query_dt(db, from_ts) > normalize_query_dt(db, to_ts)
    ):
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="ERR_INVALID_TIME_RANGE",
            message="Query parameter 'from' must be less than or equal to 'to'.",
        )

    return TimeSlotService.list_time_slots(
        db,
        zone_id=zone_id,
        available_only=available_only,
        active_zones_only=active_zones_only,
        from_ts=from_ts,
        to_ts=to_ts,
    )


@router.get(
    "/{slot_id}",
    response_model=TimeSlotResponse,
    summary="Get a single zone arrival time slot by UUID (US-04)",
)
def get_time_slot(
    slot_id: uuid.UUID,
    response: Response,
    db: Session = Depends(get_db),
    _: UserAccount = Depends(require_roles(*SLOT_READ_ROLES)),
) -> TimeSlotResponse:
    """Fetch a single arrival time slot by UUID."""
    response.headers["Cache-Control"] = "no-store"
    return TimeSlotService.get_time_slot(db, slot_id)
