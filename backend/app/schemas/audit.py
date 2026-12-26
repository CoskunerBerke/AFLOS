"""Pydantic v2 schemas for append-only admin audit trail (US-10)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class AuditEntryResponse(BaseModel):
    """Serialized append-only audit log record with sensitive fields redacted."""

    id: uuid.UUID
    actor_id: Optional[uuid.UUID] = None
    actor_name: Optional[str] = None
    actor_role: Optional[str] = None
    entity_type: str
    entity_id: uuid.UUID
    action: str
    occurred_at: datetime
    payload: dict[str, Any]


class AuditLogListResponse(BaseModel):
    """Paginated response wrapper for GET /api/v1/admin/audit-logs."""

    items: list[AuditEntryResponse]
    page: int
    page_size: int
    total: int
    has_more: bool
