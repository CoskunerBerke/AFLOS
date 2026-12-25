"""Relational integrity rules, state-machine guards, and audit immutability.

Enforces domain invariants at the ORM and connection layers so that both
PostgreSQL production deployments and SQLite test suites uphold identical
data-integrity guarantees:
  1. SQLite ``PRAGMA foreign_keys=ON`` and ``busy_timeout`` on every connection.
  2. Append-only ``AuditEntry`` immutability (REQ-FR-404).
  3. Strict lifecycle state-machine transitions for ``AidRequest`` and
     ``Shipment`` / ``DispatchOrder`` (e.g. blocks ``PENDING -> DELIVERED``).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import event, inspect
from sqlalchemy.engine import Engine

from app.models.entities import AidRequest, AuditEntry, Shipment


class DatabaseIntegrityError(Exception):
    """Base exception for AFLOS database integrity and locking violations."""


class EntityNotFoundError(DatabaseIntegrityError):
    """Raised when a locked or referenced domain record cannot be found."""


class CapacityExceededError(DatabaseIntegrityError):
    """Raised when a warehouse volume (m3) mutation exceeds max_capacity_m3."""


class InsufficientStockError(DatabaseIntegrityError):
    """Raised when a stock reservation exceeds available on-hand quantity."""


class SlotCapacityExceededError(DatabaseIntegrityError):
    """Raised when a time slot cannot accept additional vehicles."""


class NeedAllocationExceededError(DatabaseIntegrityError):
    """Raised when reserving/delivering exceeds AidNeed.required_quantity."""


class ConcurrencyConflictError(DatabaseIntegrityError):
    """Raised when an optimistic/pessimistic lock detects a concurrent write."""


class InvalidStateTransitionError(DatabaseIntegrityError):
    """Raised when an entity attempts an illegal lifecycle state transition."""


class ImmutableAuditError(DatabaseIntegrityError):
    """Raised on any attempt to UPDATE or DELETE an append-only AuditEntry."""


# Valid finite-state machine transitions aligned with UML State Diagram & SRS.
AID_REQUEST_TRANSITIONS: dict[str, frozenset[str]] = {
    "PENDING": frozenset({"VERIFIED", "REJECTED"}),
    "VERIFIED": frozenset({"DISPATCHED", "REJECTED", "ARCHIVED"}),
    "DISPATCHED": frozenset({"DELIVERED", "VERIFIED"}),
    "DELIVERED": frozenset({"ARCHIVED"}),
    "REJECTED": frozenset({"ARCHIVED"}),
    "ARCHIVED": frozenset(),
}

SHIPMENT_TRANSITIONS: dict[str, frozenset[str]] = {
    "ASSIGNED": frozenset({"CONFIRMED", "IN_TRANSIT", "EN_ROUTE", "CANCELLED"}),
    "CONFIRMED": frozenset({"IN_TRANSIT", "EN_ROUTE", "CANCELLED", "NO_SHOW"}),
    "IN_TRANSIT": frozenset({"DELIVERED", "CANCELLED"}),
    "EN_ROUTE": frozenset({"DELIVERED", "CANCELLED"}),
    "DELIVERED": frozenset(),
    "CANCELLED": frozenset(),
    "NO_SHOW": frozenset(),
}


def validate_state_transition(
    entity_name: str,
    current_state: str,
    next_state: str,
    transitions: dict[str, frozenset[str]],
) -> None:
    """Validate that moving from ``current_state`` to ``next_state`` is allowed."""
    if current_state == next_state:
        return
    allowed = transitions.get(current_state, frozenset())
    if next_state not in allowed:
        raise InvalidStateTransitionError(
            f"Illegal {entity_name} state transition: "
            f"{current_state!r} -> {next_state!r} "
            f"(allowed: {sorted(allowed)})"
        )


def _guard_lifecycle_change(
    target: AidRequest | Shipment,
    attribute: str,
    transitions: dict[str, frozenset[str]],
) -> None:
    """Validate a pending change of ``target.attribute`` against ``transitions``."""
    history = inspect(target).attrs[attribute].history
    if history.has_changes() and history.deleted:
        validate_state_transition(
            type(target).__name__,
            history.deleted[0],
            getattr(target, attribute),
            transitions,
        )


@event.listens_for(AuditEntry, "before_update")
def _prevent_audit_update(_mapper: Any, _connection: Any, target: AuditEntry) -> None:
    raise ImmutableAuditError(
        f"AuditEntry {target.id} is append-only and cannot be updated (REQ-FR-404)."
    )


@event.listens_for(AuditEntry, "before_delete")
def _prevent_audit_delete(_mapper: Any, _connection: Any, target: AuditEntry) -> None:
    raise ImmutableAuditError(
        f"AuditEntry {target.id} is append-only and cannot be deleted (REQ-FR-404)."
    )


@event.listens_for(AidRequest, "before_update")
def _guard_aid_request_state(_mapper: Any, _connection: Any, target: AidRequest) -> None:
    _guard_lifecycle_change(target, "lifecycle_state", AID_REQUEST_TRANSITIONS)


@event.listens_for(Shipment, "before_update")
def _guard_shipment_state(_mapper: Any, _connection: Any, target: Shipment) -> None:
    _guard_lifecycle_change(target, "status", SHIPMENT_TRANSITIONS)


def register_integrity_listeners(engine: Engine) -> None:
    """Attach dialect-specific relational integrity hooks to an Engine.

    For SQLite engines, enables ``PRAGMA foreign_keys=ON`` and sets
    ``PRAGMA busy_timeout=5000`` on every new DBAPI connection so that
    foreign key constraints and concurrent write contention behave safely.
    File-backed SQLite databases also get WAL mode, which improves
    multi-threaded concurrency in integration tests.
    """
    if engine.dialect.name != "sqlite":
        return

    pragmas = ["PRAGMA foreign_keys=ON", "PRAGMA busy_timeout=5000"]
    if engine.url.database not in (None, "", ":memory:"):
        pragmas.append("PRAGMA journal_mode=WAL")

    @event.listens_for(engine, "connect")
    def _configure_sqlite_connection(dbapi_connection: Any, _: Any) -> None:
        cursor = dbapi_connection.cursor()
        try:
            for pragma in pragmas:
                cursor.execute(pragma)
        finally:
            cursor.close()
