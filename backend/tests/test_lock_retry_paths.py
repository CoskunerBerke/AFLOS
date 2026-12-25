"""Retry, contention and error-path tests for the ``app.db.locks`` services (US-10)."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from sqlalchemy.sql.dml import Update

from app.db import locks
from app.db.integrity import (
    CapacityExceededError,
    ConcurrencyConflictError,
    EntityNotFoundError,
    NeedAllocationExceededError,
    SlotCapacityExceededError,
)
from app.db.locks import (
    AidNeedLockService,
    StockReservationLockService,
    TimeSlotLockService,
    WarehouseCapacityLockService,
)
from app.db.seeds import seed_uuid
from app.models.entities import (
    AidNeed,
    AuditEntry,
    StockItem,
    StockReservation,
    TimeSlot,
    Warehouse,
)

pytestmark = pytest.mark.concurrency

Mutation = Callable[[Session, int], Any]


def _first_id(session: Session, model: Any, *criteria: Any) -> uuid.UUID:
    return session.execute(select(model.id).where(*criteria).limit(1)).scalar_one()


def _reserve_capacity(session: Session, retries: int) -> Any:
    warehouse_id = _first_id(
        session, Warehouse, Warehouse.used_capacity_m3 + 1 <= Warehouse.max_capacity_m3
    )
    return WarehouseCapacityLockService.reserve_capacity(
        session, warehouse_id, 1, max_retries=retries
    )


def _release_capacity(session: Session, retries: int) -> Any:
    warehouse_id = _first_id(session, Warehouse, Warehouse.used_capacity_m3 >= 1)
    return WarehouseCapacityLockService.release_capacity(
        session, warehouse_id, 1, max_retries=retries
    )


def _reserve_stock(session: Session, retries: int) -> Any:
    return StockReservationLockService.reserve_stock(
        session, seed_uuid("stock:6"), seed_uuid("ship-item:1"), 1, max_retries=retries
    )


def _book_slot(session: Session, retries: int) -> Any:
    slot_id = _first_id(session, TimeSlot, TimeSlot.assigned_vehicles < TimeSlot.max_vehicles)
    return TimeSlotLockService.book_vehicle_slot(session, slot_id, max_retries=retries)


def _release_slot(session: Session, retries: int) -> Any:
    slot_id = _first_id(session, TimeSlot, TimeSlot.assigned_vehicles >= 1)
    return TimeSlotLockService.release_vehicle_slot(session, slot_id, max_retries=retries)


def _reserve_need(session: Session, retries: int) -> Any:
    need_id = _first_id(
        session,
        AidNeed,
        AidNeed.reserved_quantity + AidNeed.delivered_quantity + 1 <= AidNeed.required_quantity,
    )
    return AidNeedLockService.reserve_need(session, need_id, 1, max_retries=retries)


ROLLBACK_MUTATIONS = [
    _reserve_capacity,
    _release_capacity,
    _reserve_stock,
    _book_slot,
    _reserve_need,
]


class _LostRace:
    rowcount = 0


@pytest.fixture()
def fail_updates(
    seeded_session: Session, monkeypatch: pytest.MonkeyPatch
) -> Callable[[int, bool], None]:
    """Make the next ``times`` UPDATE statements lose the race or raise a lock error."""
    monkeypatch.setattr(locks, "RETRY_BASE_DELAY_SEC", 0)
    real_execute = seeded_session.execute
    if not seeded_session.execute(select(TimeSlot.id).where(TimeSlot.assigned_vehicles >= 1)).first():
        slot = seeded_session.execute(select(TimeSlot).limit(1)).scalar_one()
        slot.assigned_vehicles = 1
        seeded_session.commit()

    def install(times: int, lock_error: bool) -> None:
        remaining = [times]

        def execute(statement: Any, *args: Any, **kwargs: Any) -> Any:
            if isinstance(statement, Update) and remaining[0] > 0:
                remaining[0] -= 1
                if lock_error:
                    raise OperationalError("UPDATE", {}, Exception("database is locked"))
                return _LostRace()
            return real_execute(statement, *args, **kwargs)

        monkeypatch.setattr(seeded_session, "execute", execute)

    return install


@pytest.mark.parametrize("mutate", [*ROLLBACK_MUTATIONS, _release_slot])
def test_lost_race_is_retried_then_reported(
    seeded_session: Session, fail_updates: Callable[[int, bool], None], mutate: Mutation
) -> None:
    fail_updates(2, False)
    assert mutate(seeded_session, 3) is not None

    fail_updates(2, False)
    with pytest.raises(ConcurrencyConflictError, match="Exceeded 2 retries"):
        mutate(seeded_session, 2)


@pytest.mark.parametrize("mutate", ROLLBACK_MUTATIONS)
def test_lock_error_is_retried_then_reported(
    seeded_session: Session, fail_updates: Callable[[int, bool], None], mutate: Mutation
) -> None:
    fail_updates(2, True)
    assert mutate(seeded_session, 3) is not None

    fail_updates(2, True)
    with pytest.raises(ConcurrencyConflictError, match="(?i)lock contention"):
        mutate(seeded_session, 2)


def test_release_slot_leaves_lock_error_to_caller(
    seeded_session: Session, fail_updates: Callable[[int, bool], None]
) -> None:
    fail_updates(1, True)
    with pytest.raises(OperationalError):
        _release_slot(seeded_session, 3)


def test_capacity_audit_entries_record_delta_and_reason(seeded_session: Session) -> None:
    warehouse = _reserve_capacity(seeded_session, 1)
    WarehouseCapacityLockService.release_capacity(seeded_session, warehouse.id, "1", reason="UNDO")
    seeded_session.flush()
    entries = {
        entry.action: entry
        for entry in seeded_session.execute(
            select(AuditEntry).where(AuditEntry.entity_id == warehouse.id)
        ).scalars()
    }
    assert entries["CAPACITY_RESERVED"].payload["reason"] == "CARGO_INTAKE"
    assert entries["CAPACITY_RELEASED"].payload["delta_m3"] == "1"
    assert entries["CAPACITY_RELEASED"].payload["reason"] == "UNDO"


def test_reservation_audit_actions(seeded_session: Session) -> None:
    consumed = _reserve_stock(seeded_session, 1)
    StockReservationLockService.consume_reservation(seeded_session, consumed.id)
    released = _reserve_stock(seeded_session, 1)
    StockReservationLockService.release_reservation(seeded_session, released.id)

    def actions(reservation: StockReservation) -> set[str]:
        return set(
            seeded_session.execute(
                select(AuditEntry.action).where(AuditEntry.entity_id == reservation.id)
            ).scalars()
        )

    assert (consumed.status, released.status) == ("CONSUMED", "RELEASED")
    assert actions(consumed) == {"STOCK_RESERVED", "STOCK_CONSUMED"}
    assert actions(released) == {"STOCK_RESERVED", "STOCK_RELEASED"}


@pytest.mark.parametrize(
    "settle",
    [
        StockReservationLockService.consume_reservation,
        StockReservationLockService.release_reservation,
    ],
)
def test_settling_fails_when_stock_row_no_longer_covers_reservation(
    seeded_session: Session, settle: Callable[..., Any]
) -> None:
    reservation = _reserve_stock(seeded_session, 1)
    item = seeded_session.get(StockItem, reservation.stock_item_id)
    assert item is not None
    item.reserved_quantity = Decimal("0")
    seeded_session.flush()
    with pytest.raises(ConcurrencyConflictError, match="Failed to"):
        settle(seeded_session, reservation.id)


def test_missing_rows_and_invalid_arguments(seeded_session: Session) -> None:
    missing = uuid.uuid4()
    known = _first_id(seeded_session, Warehouse)
    for call in (
        lambda: WarehouseCapacityLockService.release_capacity(seeded_session, missing, 1),
        lambda: WarehouseCapacityLockService.transfer_capacity(seeded_session, missing, known, 1),
        lambda: WarehouseCapacityLockService.transfer_capacity(seeded_session, known, missing, 1),
        lambda: StockReservationLockService.reserve_stock(seeded_session, missing, missing, 1),
        lambda: StockReservationLockService.consume_reservation(seeded_session, missing),
        lambda: StockReservationLockService.release_reservation(seeded_session, missing),
        lambda: TimeSlotLockService.book_vehicle_slot(seeded_session, missing),
        lambda: TimeSlotLockService.release_vehicle_slot(seeded_session, missing),
        lambda: AidNeedLockService.reserve_need(seeded_session, missing, 1),
        lambda: AidNeedLockService.confirm_delivery(seeded_session, missing, 1, 1),
    ):
        with pytest.raises(EntityNotFoundError):
            call()

    for call in (
        lambda: WarehouseCapacityLockService.transfer_capacity(seeded_session, known, known, 1),
        lambda: TimeSlotLockService.book_vehicle_slot(seeded_session, missing, 0),
        lambda: TimeSlotLockService.release_vehicle_slot(seeded_session, missing, 0),
    ):
        with pytest.raises(ValueError):
            call()

    assert StockReservationLockService.reserve_stock_batch(seeded_session, missing, []) == []


def test_limits_are_enforced(seeded_session: Session) -> None:
    warehouse_id = _first_id(seeded_session, Warehouse)
    with pytest.raises(CapacityExceededError):
        WarehouseCapacityLockService.release_capacity(seeded_session, warehouse_id, 10**9)

    slot_id = _first_id(seeded_session, TimeSlot)
    with pytest.raises(SlotCapacityExceededError):
        TimeSlotLockService.release_vehicle_slot(seeded_session, slot_id, 10**6)

    need = _reserve_need(seeded_session, 1)
    with pytest.raises(NeedAllocationExceededError):
        AidNeedLockService.confirm_delivery(seeded_session, need.id, 10**9, 1)
    with pytest.raises(NeedAllocationExceededError):
        AidNeedLockService.confirm_delivery(seeded_session, need.id, 1, 10**9)


def test_confirm_delivery_reports_lost_race(
    seeded_session: Session, fail_updates: Callable[[int, bool], None]
) -> None:
    need = _reserve_need(seeded_session, 1)
    fail_updates(1, False)
    with pytest.raises(ConcurrencyConflictError, match="Concurrent update"):
        AidNeedLockService.confirm_delivery(seeded_session, need.id, 1, 1)
