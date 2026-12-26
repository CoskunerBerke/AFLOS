"""Fleet vehicle query endpoints for dispatch assignment (US-04)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.api.errors import APIError
from app.models.entities import VEHICLE_TYPES, UserAccount
from app.schemas.vehicle import VehicleListResponse, VehicleResponse
from app.services.vehicle_service import VehicleService

router = APIRouter(prefix="/vehicles", tags=["Fleet Vehicles (US-04)"])

FLEET_READ_ROLES = (
    "COORDINATOR",
    "ADMIN",
    "CARRIER",
    "FIELD_STAFF",
    "WAREHOUSE_STAFF",
)


@router.get(
    "",
    response_model=VehicleListResponse,
    summary="List registered fleet vehicles with live availability (US-04)",
)
def list_vehicles(
    response: Response,
    vehicle_type: Optional[str] = Query(default=None),
    carrier_id: Optional[uuid.UUID] = Query(default=None),
    available_only: bool = Query(default=False),
    min_capacity_m3: Optional[Decimal] = Query(default=None, gt=Decimal("0")),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles(*FLEET_READ_ROLES)),
) -> VehicleListResponse:
    """List fleet vehicles; CARRIER callers only receive their own vehicles."""
    response.headers["Cache-Control"] = "no-store"

    normalized_type: Optional[str] = None
    if vehicle_type is not None:
        normalized_type = vehicle_type.strip().upper()
        if normalized_type not in VEHICLE_TYPES:
            raise APIError(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="ERR_INVALID_VEHICLE_TYPE",
                message=(
                    f"Unsupported vehicle_type '{vehicle_type}'. "
                    f"Allowed: {', '.join(VEHICLE_TYPES)}."
                ),
            )

    effective_carrier_id = (
        current_user.id if current_user.role.upper() == "CARRIER" else carrier_id
    )
    return VehicleService.list_vehicles(
        db,
        vehicle_type=normalized_type,
        carrier_id=effective_carrier_id,
        available_only=available_only,
        min_capacity_m3=min_capacity_m3,
    )


@router.get(
    "/{vehicle_id}",
    response_model=VehicleResponse,
    summary="Get a single fleet vehicle by UUID (US-04)",
)
def get_vehicle(
    vehicle_id: uuid.UUID,
    response: Response,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(require_roles(*FLEET_READ_ROLES)),
) -> VehicleResponse:
    """Fetch a single fleet vehicle enforcing carrier ownership rules."""
    response.headers["Cache-Control"] = "no-store"
    return VehicleService.get_vehicle(db, vehicle_id, requester=current_user)
