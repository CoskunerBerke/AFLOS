"""Database-level concurrency & capacity locking services for AFLOS.

Implements defense-in-depth concurrency protection for high-contention disaster
logistics mutations:
  1. **Pessimistic Row-Level Locking** via ``SELECT ... FOR UPDATE`` on
     PostgreSQL to serialize concurrent writes on the same resource row.
  2. **Atomic Conditional UPDATE + Optimistic Version Guard**
     (``WHERE id = :id AND version = :v AND <invariant>``) so that even under
     SQLite or read-committed contention, lost updates and capacity overflows
     are mathematically impossible.
  3. **Deterministic Lock Ordering** (ascending UUID sort) for multi-row
     operations (warehouse-to-warehouse transfers, batch stock reservations)
     to eliminate cyclic deadlocks.
  4. **Append-Only Audit Logging** on capacity & stock mutations (REQ-FR-404).
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable, Sequence
from decimal import Decimal
from typing import Any, TypeVar

from sqlalchemy import select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db.integrity import (
    CapacityExceededError,
    ConcurrencyConflictError,
    EntityNotFoundError,
    InsufficientStockError,
    NeedAllocationExceededError,
    SlotCapacityExceededError,
)
from app.models.entities import (
    AidNeed,
    AuditEntry,
    StockItem,
    StockReservation,
    TimeSlot,
    Warehouse,
)

DEFAULT_MAX_RETRIES = 8
RETRY_BASE_DELAY_SEC = 0.005
ZERO = Decimal("0")

QuantityLike = Decimal | int | float | str
RowT = TypeVar("RowT", Warehouse, StockItem, StockReservation, TimeSlot, AidNeed)
ResultT = TypeVar("ResultT")


def _to_positive_decimal(value: QuantityLike, field_name: str) -> Decimal:
    dec = Decimal(str(value))
    if dec <= ZERO:
        raise ValueError(f"{field_name} must be strictly positive, got {dec}")
    return dec


def _require_positive_count(count: int) -> None:
    if count <= 0:
        raise ValueError(f"count must be positive, got {count}")


def _sleep_backoff(attempt: int) -> None:
    time.sleep(RETRY_BASE_DELAY_SEC * (attempt + 1))


def _lock_row(session: Session, model: type[RowT], row_id: uuid.UUID) -> RowT:
    """Load one row with ``SELECT ... FOR UPDATE`` or raise ``EntityNotFoundError``."""
    row = session.execute(
        select(model).where(model.id == row_id).with_for_update()
    ).scalar_one_or_none()
    if row is None:
        raise EntityNotFoundError(f"{model.__name__} {row_id} not found.")
    return row


def _versioned_update(
    session: Session,
    row: Warehouse | StockItem | TimeSlot | AidNeed,
    *invariants: Any,
    **values: Any,
) -> bool:
    """Apply ``values`` only if ``row.version`` is unchanged and ``invariants`` hold.

    Returns ``False`` when a concurrent writer got in between the SELECT and
    this UPDATE. ``row`` is expired either way, so its next read is fresh.
    """
    model = type(row)
    result = session.execute(
        update(model)
        .where(model.id == row.id, model.version == row.version, *invariants)
        .values(version=model.version + 1, **values)
    )
    session.expire(row)
    return result.rowcount == 1


def _retry_on_conflict(
    session: Session,
    attempt_once: Callable[[], ResultT | None],
    *,
    action: str,
    max_retries: int,
    handle_lock_errors: bool = True,
) -> ResultT:
    """Run ``attempt_once`` until it returns a result, backing off between tries.

    ``attempt_once`` returns ``None`` when its versioned UPDATE lost a race.
    Domain errors propagate immediately. With ``handle_lock_errors``, a driver
    ``OperationalError`` rolls the session back and counts as a lost race.
    """
    for attempt in range(max_retries):
        try:
            result = attempt_once()
        except OperationalError as exc:
            if not handle_lock_errors:
                raise
            session.rollback()
            if attempt == max_retries - 1:
                raise ConcurrencyConflictError(
                    f"Database lock contention while {action}."
                ) from exc
        else:
            if result is not None:
                return result
        _sleep_backoff(attempt)

    raise ConcurrencyConflictError(f"Exceeded {max_retries} retries {action}.")


class WarehouseCapacityLockService:
    """Concurrency-safe volume (m3) capacity manager for warehouses (US-10)."""

    @staticmethod
    def reserve_capacity(
        session: Session,
        warehouse_id: uuid.UUID,
        volume_m3: QuantityLike,
        *,
        actor_id: uuid.UUID | None = None,
        reason: str = "CARGO_INTAKE",
        record_audit: bool = True,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> Warehouse:
        """Atomically reserve ``volume_m3`` inside a warehouse.

        Raises:
            ValueError: If ``volume_m3 <= 0``.
            EntityNotFoundError: If the warehouse does not exist.
            CapacityExceededError: If ``used_capacity_m3 + volume_m3 > max_capacity_m3``.
            ConcurrencyConflictError: If concurrent writers exhaust retry budget.
        """
        delta = _to_positive_decimal(volume_m3, "volume_m3")

        def attempt_once() -> Warehouse | None:
            warehouse = _lock_row(session, Warehouse, warehouse_id)
            if Decimal(warehouse.used_capacity_m3) + delta > Decimal(warehouse.max_capacity_m3):
                raise CapacityExceededError(
                    f"Warehouse '{warehouse.name}' capacity exceeded: "
                    f"used={warehouse.used_capacity_m3} m3 + requested={delta} m3 "
                    f"> max={warehouse.max_capacity_m3} m3 "
                    f"(available={warehouse.available_capacity_m3} m3)."
                )
            if not _versioned_update(
                session,
                warehouse,
                Warehouse.used_capacity_m3 + delta <= Warehouse.max_capacity_m3,
                used_capacity_m3=Warehouse.used_capacity_m3 + delta,
            ):
                return None
            session.refresh(warehouse)
            if record_audit:
                _audit_capacity(session, warehouse, "CAPACITY_RESERVED", delta, reason, actor_id)
            return warehouse

        return _retry_on_conflict(
            session,
            attempt_once,
            action=f"reserving capacity on warehouse {warehouse_id}",
            max_retries=max_retries,
        )

    @staticmethod
    def release_capacity(
        session: Session,
        warehouse_id: uuid.UUID,
        volume_m3: QuantityLike,
        *,
        actor_id: uuid.UUID | None = None,
        reason: str = "CARGO_DISPATCH",
        record_audit: bool = True,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> Warehouse:
        """Atomically release ``volume_m3`` from a warehouse without dropping below 0."""
        delta = _to_positive_decimal(volume_m3, "volume_m3")

        def attempt_once() -> Warehouse | None:
            warehouse = _lock_row(session, Warehouse, warehouse_id)
            if Decimal(warehouse.used_capacity_m3) < delta:
                raise CapacityExceededError(
                    f"Cannot release {delta} m3 from warehouse '{warehouse.name}': "
                    f"only {warehouse.used_capacity_m3} m3 is currently used."
                )
            if not _versioned_update(
                session,
                warehouse,
                Warehouse.used_capacity_m3 - delta >= ZERO,
                used_capacity_m3=Warehouse.used_capacity_m3 - delta,
            ):
                return None
            session.refresh(warehouse)
            if record_audit:
                _audit_capacity(session, warehouse, "CAPACITY_RELEASED", delta, reason, actor_id)
            return warehouse

        return _retry_on_conflict(
            session,
            attempt_once,
            action=f"releasing capacity on warehouse {warehouse_id}",
            max_retries=max_retries,
        )

    @staticmethod
    def transfer_capacity(
        session: Session,
        source_warehouse_id: uuid.UUID,
        target_warehouse_id: uuid.UUID,
        volume_m3: QuantityLike,
        *,
        actor_id: uuid.UUID | None = None,
    ) -> tuple[Warehouse, Warehouse]:
        """Deadlock-free capacity transfer between two warehouses.

        Acquires row locks in strictly ascending UUID order so concurrent
        reverse transfers (A->B and B->A) never form a cyclic lock wait.
        """
        if source_warehouse_id == target_warehouse_id:
            raise ValueError("Source and target warehouse IDs must be distinct.")
        delta = _to_positive_decimal(volume_m3, "volume_m3")

        ordered_ids = sorted([source_warehouse_id, target_warehouse_id], key=str)
        locked_rows = (
            session.execute(
                select(Warehouse)
                .where(Warehouse.id.in_(ordered_ids))
                .order_by(Warehouse.id.asc())
                .with_for_update()
            )
            .scalars()
            .all()
        )
        by_id = {w.id: w for w in locked_rows}
        if source_warehouse_id not in by_id:
            raise EntityNotFoundError(f"Source warehouse {source_warehouse_id} not found.")
        if target_warehouse_id not in by_id:
            raise EntityNotFoundError(f"Target warehouse {target_warehouse_id} not found.")

        source = WarehouseCapacityLockService.release_capacity(
            session,
            source_warehouse_id,
            delta,
            actor_id=actor_id,
            reason=f"TRANSFER_OUT_TO_{target_warehouse_id}",
        )
        target = WarehouseCapacityLockService.reserve_capacity(
            session,
            target_warehouse_id,
            delta,
            actor_id=actor_id,
            reason=f"TRANSFER_IN_FROM_{source_warehouse_id}",
        )
        return source, target

def _audit_capacity(
    session: Session,
    warehouse: Warehouse,
    action: str,
    delta: Decimal,
    reason: str,
    actor_id: uuid.UUID | None,
) -> None:
    session.add(
        AuditEntry(
            actor_id=actor_id,
            entity_type="Warehouse",
            entity_id=warehouse.id,
            action=action,
            payload={
                "delta_m3": str(delta),
                "used_capacity_m3": str(warehouse.used_capacity_m3),
                "max_capacity_m3": str(warehouse.max_capacity_m3),
                "reason": reason,
            },
        )
    )


class StockReservationLockService:
    """Transactional soft-lock reservation manager preventing double-allocation (REQ-FR-204)."""

    @staticmethod
    def reserve_stock(
        session: Session,
        stock_item_id: uuid.UUID,
        shipment_item_id: uuid.UUID,
        quantity: QuantityLike,
        *,
        actor_id: uuid.UUID | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> StockReservation:
        """Atomically soft-lock ``quantity`` of a ``StockItem`` for a ``ShipmentItem``."""
        qty = _to_positive_decimal(quantity, "quantity")

        def attempt_once() -> StockReservation | None:
            item = _lock_row(session, StockItem, stock_item_id)
            if Decimal(item.reserved_quantity) + qty > Decimal(item.on_hand_quantity):
                raise InsufficientStockError(
                    f"Insufficient stock for '{item.item_name}': "
                    f"requested={qty}, available={item.available_quantity} "
                    f"(on_hand={item.on_hand_quantity}, reserved={item.reserved_quantity})."
                )
            if not _versioned_update(
                session,
                item,
                StockItem.reserved_quantity + qty <= StockItem.on_hand_quantity,
                reserved_quantity=StockItem.reserved_quantity + qty,
            ):
                return None
            reservation = StockReservation(
                stock_item_id=stock_item_id,
                shipment_item_id=shipment_item_id,
                quantity=qty,
                status="ACTIVE",
            )
            session.add(reservation)
            session.flush()
            _audit_reservation(
                session,
                reservation,
                "STOCK_RESERVED",
                {
                    "stock_item_id": str(stock_item_id),
                    "shipment_item_id": str(shipment_item_id),
                    "quantity": str(qty),
                },
                actor_id,
            )
            return reservation

        return _retry_on_conflict(
            session,
            attempt_once,
            action=f"reserving StockItem {stock_item_id}",
            max_retries=max_retries,
        )

    @staticmethod
    def reserve_stock_batch(
        session: Session,
        shipment_item_id: uuid.UUID,
        allocations: Sequence[tuple[uuid.UUID, QuantityLike]],
        *,
        actor_id: uuid.UUID | None = None,
    ) -> list[StockReservation]:
        """Deadlock-free batch stock reservation sorted deterministically by StockItem UUID."""
        if not allocations:
            return []

        # Aggregate duplicate IDs and sort ascending by UUID string to avoid deadlocks.
        merged: dict[uuid.UUID, Decimal] = {}
        for item_id, raw_qty in allocations:
            qty = _to_positive_decimal(raw_qty, "quantity")
            merged[item_id] = merged.get(item_id, ZERO) + qty

        ordered_ids = sorted(merged.keys(), key=str)
        # Pre-lock all target rows in deterministic order on PostgreSQL.
        session.execute(
            select(StockItem)
            .where(StockItem.id.in_(ordered_ids))
            .order_by(StockItem.id.asc())
            .with_for_update()
        ).scalars().all()

        reservations: list[StockReservation] = []
        for item_id in ordered_ids:
            reservations.append(
                StockReservationLockService.reserve_stock(
                    session,
                    stock_item_id=item_id,
                    shipment_item_id=shipment_item_id,
                    quantity=merged[item_id],
                    actor_id=actor_id,
                )
            )
        return reservations

    @staticmethod
    def consume_reservation(
        session: Session,
        reservation_id: uuid.UUID,
        *,
        actor_id: uuid.UUID | None = None,
    ) -> StockReservation:
        """Finalize an ACTIVE reservation upon physical dispatch/loading."""
        reservation = _lock_active_reservation(session, reservation_id)
        qty = Decimal(reservation.quantity)
        updated = session.execute(
            update(StockItem)
            .where(
                StockItem.id == reservation.stock_item_id,
                StockItem.on_hand_quantity >= qty,
                StockItem.reserved_quantity >= qty,
            )
            .values(
                on_hand_quantity=StockItem.on_hand_quantity - qty,
                reserved_quantity=StockItem.reserved_quantity - qty,
                version=StockItem.version + 1,
            )
        )
        if updated.rowcount != 1:
            raise ConcurrencyConflictError(
                f"Failed to consume StockItem {reservation.stock_item_id} for reservation {reservation_id}."
            )
        return _close_reservation(session, reservation, "CONSUMED", actor_id)

    @staticmethod
    def release_reservation(
        session: Session,
        reservation_id: uuid.UUID,
        *,
        actor_id: uuid.UUID | None = None,
    ) -> StockReservation:
        """Release an ACTIVE reservation back into available warehouse stock."""
        reservation = _lock_active_reservation(session, reservation_id)
        qty = Decimal(reservation.quantity)
        updated = session.execute(
            update(StockItem)
            .where(
                StockItem.id == reservation.stock_item_id,
                StockItem.reserved_quantity >= qty,
            )
            .values(
                reserved_quantity=StockItem.reserved_quantity - qty,
                version=StockItem.version + 1,
            )
        )
        if updated.rowcount != 1:
            raise ConcurrencyConflictError(
                f"Failed to release StockItem {reservation.stock_item_id} for reservation {reservation_id}."
            )
        return _close_reservation(session, reservation, "RELEASED", actor_id)


def _lock_active_reservation(session: Session, reservation_id: uuid.UUID) -> StockReservation:
    reservation = _lock_row(session, StockReservation, reservation_id)
    if reservation.status != "ACTIVE":
        raise ConcurrencyConflictError(
            f"StockReservation {reservation_id} is already {reservation.status}."
        )
    return reservation


def _close_reservation(
    session: Session,
    reservation: StockReservation,
    status: str,
    actor_id: uuid.UUID | None,
) -> StockReservation:
    """Move a reservation to its terminal ``status`` and write the audit record."""
    quantity = str(Decimal(reservation.quantity))
    reservation.status = status
    _audit_reservation(session, reservation, f"STOCK_{status}", {"quantity": quantity}, actor_id)
    session.flush()
    return reservation


def _audit_reservation(
    session: Session,
    reservation: StockReservation,
    action: str,
    payload: dict[str, str],
    actor_id: uuid.UUID | None,
) -> None:
    session.add(
        AuditEntry(
            actor_id=actor_id,
            entity_type="StockReservation",
            entity_id=reservation.id,
            action=action,
            payload=payload,
        )
    )


class TimeSlotLockService:
    """Concurrency-safe vehicle slot booking for disaster zone arrival windows."""

    @staticmethod
    def book_vehicle_slot(
        session: Session,
        time_slot_id: uuid.UUID,
        count: int = 1,
        *,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> TimeSlot:
        """Atomically book ``count`` vehicle slots inside ``TimeSlot``."""
        _require_positive_count(count)

        def attempt_once() -> TimeSlot | None:
            slot = _lock_row(session, TimeSlot, time_slot_id)
            if slot.assigned_vehicles + count > slot.max_vehicles:
                raise SlotCapacityExceededError(
                    f"TimeSlot {time_slot_id} is full: "
                    f"assigned={slot.assigned_vehicles} + requested={count} "
                    f"> max={slot.max_vehicles}."
                )
            if not _versioned_update(
                session,
                slot,
                TimeSlot.assigned_vehicles + count <= TimeSlot.max_vehicles,
                assigned_vehicles=TimeSlot.assigned_vehicles + count,
            ):
                return None
            session.refresh(slot)
            return slot

        return _retry_on_conflict(
            session,
            attempt_once,
            action=f"booking TimeSlot {time_slot_id}",
            max_retries=max_retries,
        )

    @staticmethod
    def release_vehicle_slot(
        session: Session,
        time_slot_id: uuid.UUID,
        count: int = 1,
        *,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> TimeSlot:
        """Atomically release ``count`` vehicle slots from ``TimeSlot``.

        Unlike booking, a driver ``OperationalError`` is left to the caller, so
        this never rolls back work the caller already did in the transaction.
        """
        _require_positive_count(count)

        def attempt_once() -> TimeSlot | None:
            slot = _lock_row(session, TimeSlot, time_slot_id)
            if slot.assigned_vehicles < count:
                raise SlotCapacityExceededError(
                    f"Cannot release {count} vehicles from TimeSlot {time_slot_id}: "
                    f"only {slot.assigned_vehicles} assigned."
                )
            if not _versioned_update(
                session,
                slot,
                TimeSlot.assigned_vehicles - count >= 0,
                assigned_vehicles=TimeSlot.assigned_vehicles - count,
            ):
                return None
            session.refresh(slot)
            return slot

        return _retry_on_conflict(
            session,
            attempt_once,
            action=f"releasing TimeSlot {time_slot_id}",
            max_retries=max_retries,
            handle_lock_errors=False,
        )


class AidNeedLockService:
    """Concurrency-safe allocation manager for disaster-zone ``AidNeed`` records."""

    @staticmethod
    def reserve_need(
        session: Session,
        aid_need_id: uuid.UUID,
        quantity: QuantityLike,
        *,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> AidNeed:
        """Atomically reserve ``quantity`` against an ``AidNeed`` deficit."""
        qty = _to_positive_decimal(quantity, "quantity")

        def attempt_once() -> AidNeed | None:
            need = _lock_row(session, AidNeed, aid_need_id)
            committed = Decimal(need.reserved_quantity) + Decimal(need.delivered_quantity)
            if committed + qty > Decimal(need.required_quantity):
                raise NeedAllocationExceededError(
                    f"AidNeed '{need.item_name}' over-allocated: "
                    f"reserved={need.reserved_quantity} + delivered={need.delivered_quantity} "
                    f"+ requested={qty} > required={need.required_quantity}."
                )
            if not _versioned_update(
                session,
                need,
                AidNeed.reserved_quantity + AidNeed.delivered_quantity + qty
                <= AidNeed.required_quantity,
                reserved_quantity=AidNeed.reserved_quantity + qty,
            ):
                return None
            session.refresh(need)
            return need

        return _retry_on_conflict(
            session,
            attempt_once,
            action=f"reserving AidNeed {aid_need_id}",
            max_retries=max_retries,
        )

    @staticmethod
    def confirm_delivery(
        session: Session,
        aid_need_id: uuid.UUID,
        reserved_consumed: QuantityLike,
        actual_delivered: QuantityLike,
    ) -> AidNeed:
        """Atomically convert reserved need quantity into delivered quantity."""
        res_qty = _to_positive_decimal(reserved_consumed, "reserved_consumed")
        deliv_qty = _to_positive_decimal(actual_delivered, "actual_delivered")

        need = _lock_row(session, AidNeed, aid_need_id)
        if Decimal(need.reserved_quantity) < res_qty:
            raise NeedAllocationExceededError(
                f"Cannot consume {res_qty} reserved from AidNeed {aid_need_id}: "
                f"only {need.reserved_quantity} reserved."
            )
        remaining_reserved = Decimal(need.reserved_quantity) - res_qty
        total_delivered = Decimal(need.delivered_quantity) + deliv_qty
        if remaining_reserved + total_delivered > Decimal(need.required_quantity):
            raise NeedAllocationExceededError(
                f"Actual delivery {deliv_qty} exceeds required quantity {need.required_quantity}."
            )

        if not _versioned_update(
            session,
            need,
            AidNeed.reserved_quantity >= res_qty,
            (AidNeed.reserved_quantity - res_qty) + (AidNeed.delivered_quantity + deliv_qty)
            <= AidNeed.required_quantity,
            reserved_quantity=AidNeed.reserved_quantity - res_qty,
            delivered_quantity=AidNeed.delivered_quantity + deliv_qty,
        ):
            raise ConcurrencyConflictError(
                f"Concurrent update prevented delivery confirmation for AidNeed {aid_need_id}."
            )
        session.refresh(need)
        return need
