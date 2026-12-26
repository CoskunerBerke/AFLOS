"""Critical Inventory Deficit Warning API endpoints (US-11 / REQ-FR-205)."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.api.errors import APIError
from app.models.entities import AID_CATEGORIES, UserAccount
from app.schemas.common import ErrorEnvelope
from app.schemas.inventory import InventoryAlertsResponse
from app.services.inventory_alert_service import (
    DEFAULT_CRITICAL_THRESHOLD_PERCENT,
    InventoryAlertService,
)

router = APIRouter(
    prefix="/inventory",
    tags=["Inventory Deficit Alerts (US-11)"],
)

ALERT_AUTHORIZED_ROLES = (
    "COORDINATOR",
    "ADMIN",
    "WAREHOUSE_STAFF",
    "FIELD_STAFF",
)


@router.get(
    "/alerts",
    response_model=InventoryAlertsResponse,
    summary="List critical warehouse stock deficit alerts below 20% threshold (US-11)",
    responses={
        400: {
            "model": ErrorEnvelope,
            "description": "Unsupported humanitarian aid category filter.",
        },
        401: {
            "model": ErrorEnvelope,
            "description": "Missing or invalid authentication credentials.",
        },
        403: {
            "model": ErrorEnvelope,
            "description": "Caller role is not permitted to inspect warehouse stock alerts.",
        },
    },
)
def get_inventory_alerts(
    response: Response,
    threshold_percent: float = Query(
        default=DEFAULT_CRITICAL_THRESHOLD_PERCENT,
        gt=0.0,
        le=100.0,
        description="Alert threshold percentage (defaults to 20% per US-11).",
    ),
    warehouse_id: Optional[uuid.UUID] = Query(
        default=None,
        description="Optional Warehouse UUID filter.",
    ),
    zone_id: Optional[uuid.UUID] = Query(
        default=None,
        description="Optional AidZone UUID filter.",
    ),
    category: Optional[str] = Query(
        default=None,
        description=f"Optional category filter ({', '.join(AID_CATEGORIES)}).",
    ),
    db: Session = Depends(get_db),
    _: UserAccount = Depends(require_roles(*ALERT_AUTHORIZED_ROLES)),
) -> InventoryAlertsResponse:
    """Return sorted inventory deficit warnings for stock items below ``threshold_percent``."""
    response.headers["Cache-Control"] = "no-store"

    normalized_category: Optional[str] = None
    if category is not None:
        normalized_category = category.strip().upper()
        if normalized_category not in AID_CATEGORIES:
            raise APIError(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="ERR_INVALID_CATEGORY",
                message=f"Unsupported category '{category}'.",
            )

    return InventoryAlertService.list_alerts(
        db,
        threshold_percent=threshold_percent,
        warehouse_id=warehouse_id,
        zone_id=zone_id,
        category=normalized_category,
    )
