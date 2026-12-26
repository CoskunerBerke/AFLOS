"""Read-only append-only audit trail query & redaction service (US-10)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from app.models.entities import AuditEntry, UserAccount
from app.schemas.audit import AuditEntryResponse, AuditLogListResponse

_REDACTED = "[REDACTED]"
_SENSITIVE_KEY_TOKENS = (
    "password",
    "secret",
    "token",
    "api_key",
    "apikey",
    "phone",
    "tc_kimlik",
    "verification_code",
    "authorization",
    "credential",
    "private_key",
)


@dataclass(frozen=True)
class AuditLogFilter:
    """Optional filter parameters for querying AuditEntry records."""

    action: Optional[str] = None
    entity_type: Optional[str] = None
    entity_id: Optional[uuid.UUID] = None
    actor_id: Optional[uuid.UUID] = None
    from_ts: Optional[datetime] = None
    to_ts: Optional[datetime] = None


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(tok in lowered for tok in _SENSITIVE_KEY_TOKENS)


def sanitize_audit_payload(value: Any) -> Any:
    """Recursively redact sensitive keys without mutating the ORM payload."""
    if isinstance(value, dict):
        return {
            str(k): (
                _REDACTED
                if _is_sensitive_key(str(k))
                else sanitize_audit_payload(v)
            )
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [sanitize_audit_payload(item) for item in value]
    return value


def normalize_query_dt(session: Session, dt: datetime) -> datetime:
    """Normalize datetimes to UTC, stripping tzinfo for SQLite comparisons."""
    utc_dt = (
        dt.replace(tzinfo=timezone.utc)
        if dt.tzinfo is None
        else dt.astimezone(timezone.utc)
    )
    bind = session.get_bind()
    if bind is not None and bind.dialect.name == "sqlite":
        return utc_dt.replace(tzinfo=None)
    return utc_dt


def _apply_audit_filters(
    stmt: Select[tuple[AuditEntry]],
    session: Session,
    filters: AuditLogFilter,
) -> Select[tuple[AuditEntry]]:
    if filters.action is not None and filters.action.strip():
        stmt = stmt.where(
            func.upper(AuditEntry.action) == filters.action.strip().upper()
        )
    if filters.entity_type is not None and filters.entity_type.strip():
        stmt = stmt.where(
            func.lower(AuditEntry.entity_type)
            == filters.entity_type.strip().lower()
        )
    if filters.entity_id is not None:
        stmt = stmt.where(AuditEntry.entity_id == filters.entity_id)
    if filters.actor_id is not None:
        stmt = stmt.where(AuditEntry.actor_id == filters.actor_id)
    if filters.from_ts is not None:
        norm_from = normalize_query_dt(session, filters.from_ts)
        stmt = stmt.where(AuditEntry.occurred_at >= norm_from)
    if filters.to_ts is not None:
        norm_to = normalize_query_dt(session, filters.to_ts)
        stmt = stmt.where(AuditEntry.occurred_at <= norm_to)
    return stmt


class AuditService:
    """Service providing read-only paginated queries over AuditEntry."""

    @staticmethod
    def list_audit_logs(
        session: Session,
        *,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[AuditLogFilter] = None,
        sort_order: Literal["desc", "asc"] = "desc",
    ) -> AuditLogListResponse:
        """Return paginated, redacted audit trail entries ordered deterministically."""
        active_filters = filters or AuditLogFilter()
        base_stmt = _apply_audit_filters(select(AuditEntry), session, active_filters)

        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int(session.scalar(count_stmt) or 0)

        ordering = (
            (AuditEntry.occurred_at.asc(), AuditEntry.id.asc())
            if sort_order == "asc"
            else (AuditEntry.occurred_at.desc(), AuditEntry.id.desc())
        )
        offset = (page - 1) * page_size
        entries = (
            session.execute(
                base_stmt.order_by(*ordering).offset(offset).limit(page_size)
            )
            .scalars()
            .all()
        )

        actor_ids = {entry.actor_id for entry in entries if entry.actor_id is not None}
        actors_by_id: dict[uuid.UUID, UserAccount] = {}
        if actor_ids:
            actors_by_id = {
                user.id: user
                for user in session.execute(
                    select(UserAccount).where(UserAccount.id.in_(actor_ids))
                ).scalars()
            }

        items = [
            AuditService._to_response(entry, actors_by_id) for entry in entries
        ]
        return AuditLogListResponse(
            items=items,
            page=page,
            page_size=page_size,
            total=total,
            has_more=(page * page_size) < total,
        )

    @staticmethod
    def _to_response(
        entry: AuditEntry,
        actors_by_id: dict[uuid.UUID, UserAccount],
    ) -> AuditEntryResponse:
        if entry.actor_id is None:
            actor_name = None
            actor_role = "SYSTEM"
        else:
            actor = actors_by_id.get(entry.actor_id)
            actor_name = actor.full_name if actor is not None else None
            actor_role = actor.role if actor is not None else None

        sanitized = sanitize_audit_payload(entry.payload)
        safe_payload = (
            sanitized if isinstance(sanitized, dict) else {"value": sanitized}
        )

        return AuditEntryResponse(
            id=entry.id,
            actor_id=entry.actor_id,
            actor_name=actor_name,
            actor_role=actor_role,
            entity_type=entry.entity_type,
            entity_id=entry.entity_id,
            action=entry.action,
            occurred_at=entry.occurred_at,
            payload=safe_payload,
        )
