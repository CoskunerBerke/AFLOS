"""Read-only admin audit trail endpoints (US-10 / REQ-FR-404)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.api.errors import APIError
from app.models.entities import UserAccount
from app.schemas.audit import AuditLogListResponse
from app.services.audit_service import (
    AuditLogFilter,
    AuditService,
    normalize_query_dt,
)

router = APIRouter(prefix="/admin", tags=["Admin & Audit Trail (US-10)"])


@router.get(
    "/audit-logs",
    response_model=AuditLogListResponse,
    summary="List append-only application audit logs (US-10)",
)
def list_audit_logs(
    response: Response,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    action: Optional[str] = Query(default=None),
    entity_type: Optional[str] = Query(default=None),
    entity_id: Optional[uuid.UUID] = Query(default=None),
    actor_id: Optional[uuid.UUID] = Query(default=None),
    from_ts: Optional[datetime] = Query(default=None, alias="from"),
    to_ts: Optional[datetime] = Query(default=None, alias="to"),
    sort_order: Literal["desc", "asc"] = Query(default="desc"),
    db: Session = Depends(get_db),
    _: UserAccount = Depends(require_roles("ADMIN")),
) -> AuditLogListResponse:
    """Return paginated, redacted append-only audit trail records."""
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

    filters = AuditLogFilter(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_id=actor_id,
        from_ts=from_ts,
        to_ts=to_ts,
    )
    return AuditService.list_audit_logs(
        db,
        page=page,
        page_size=page_size,
        filters=filters,
        sort_order=sort_order,
    )
