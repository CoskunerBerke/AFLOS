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
from collections.abc import Sequence
from decimal import Decimal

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


def _to_positive_decimal(value: Decimal | int | float | str, field_name: str) -> Decimal:
    dec = Decimal(str(value))
    if dec <= Decimal("0"):
        raise ValueError(f"{field_name} must be strictly positive, got {dec}")
    return dec


def _sleep_backoff(attempt: int) -> None:
    time.sleep(RETRY_BASE_DELAY_SEC * (attempt + 1))


class WarehouseCapacityLockService:
    """Concurrency-safe volume (m3) capacity manager for warehouses (US-10)."""

    @staticmethod
    def reserve_capacity(
        session: Session,
        warehouse_id: uuid.UUID,
        volume_m3: Decimal | int | float | str,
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

        for attempt in range(max_retries):
            try:
                stmt = (
                    select(Warehouse)
                    .where(Warehouse.id == warehouse_id)
                    .with_for_update()
                )
                warehouse = session.execute(stmt).scalar_one_or_none()
                if warehouse is None:
                    raise EntityNotFoundError(f"Warehouse {warehouse_id} not found.")

                projected = Decimal(warehouse.used_capacity_m3) + delta
                if projected > Decimal(warehouse.max_capacity_m3):
                    raise CapacityExceededError(
                        f"Warehouse '{warehouse.name}' capacity exceeded: "
                        f"used={warehouse.used_capacity_m3} m3 + requested={delta} m3 "
                        f"> max={warehouse.max_capacity_m3} m3 "
                        f"(available={warehouse.available_capacity_m3} m3)."
                    )

                upd = (
                    update(Warehouse)
                    .where(
                        Warehouse.id == warehouse_id,
                        Warehouse.version == warehouse.version,
                        Warehouse.used_capacity_m3 + delta <= Warehouse.max_capacity_m3,
                    )
                    .values(
                        used_capacity_m3=Warehouse.used_capacity_m3 + delta,
                        version=Warehouse.version + 1,
                    )
                )
                result = session.execute(upd)
                if result.rowcount == 1:
                    session.expire(warehouse)
                    session.refresh(warehouse)
                    if record_audit:
                        session.add(
                            AuditEntry(
                                actor_id=actor_id,
                                entity_type="Warehouse",
                                entity_id=warehouse.id,
                                action="CAPACITY_RESERVED",
                                payload={
                                    "delta_m3": str(delta),
                                    "used_capacity_m3": str(warehouse.used_capacity_m3),
                                    "max_capacity_m3": str(warehouse.max_capacity_m3),
                                    "reason": reason,
                                },
                            )
                        )
                    return warehouse

                # Concurrent modification happened between SELECT and UPDATE.
                session.expire(warehouse)
                _sleep_backoff(attempt)
            except OperationalError:
                session.rollback()
                if attempt == max_retries - 1:
                    raise ConcurrencyConflictError(
                        f"Database lock contention while reserving capacity on warehouse {warehouse_id}."
                    )
                _sleep_backoff(attempt)

        raise ConcurrencyConflictError(
            f"Exceeded {max_retries} retries reserving capacity on warehouse {warehouse_id}."
        )

    @staticmethod
    def release_capacity(
        session: Session,
        warehouse_id: uuid.UUID,
        volume_m3: Decimal | int | float | str,
        *,
        actor_id: uuid.UUID | None = None,
        reason: str = "CARGO_DISPATCH",
        record_audit: bool = True,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> Warehouse:
        """Atomically release ``volume_m3`` from a warehouse without dropping below 0."""
        delta = _to_positive_decimal(volume_m3, "volume_m3")

        for attempt in range(max_retries):
            try:
                stmt = (
                    select(Warehouse)
                    .where(Warehouse.id == warehouse_id)
                    .with_for_update()
                )
                warehouse = session.execute(stmt).scalar_one_or_none()
                if warehouse is None:
                    raise EntityNotFoundError(f"Warehouse {warehouse_id} not found.")

                if Decimal(warehouse.used_capacity_m3) < delta:
                    raise CapacityExceededError(
                        f"Cannot release {delta} m3 from warehouse '{warehouse.name}': "
                        f"only {warehouse.used_capacity_m3} m3 is currently used."
                    )

                upd = (
                    update(Warehouse)
                    .where(
                        Warehouse.id == warehouse_id,
                        Warehouse.version == warehouse.version,
                        Warehouse.used_capacity_m3 - delta >= Decimal("0"),
                    )
                    .values(
                        used_capacity_m3=Warehouse.used_capacity_m3 - delta,
                        version=Warehouse.version + 1,
                    )
                )
                result = session.execute(upd)
                if result.rowcount == 1:
                    session.expire(warehouse)
                    session.refresh(warehouse)
                    if record_audit:
                        session.add(
                            AuditEntry(
                                actor_id=actor_id,
                                entity_type="Warehouse",
                                entity_id=warehouse.id,
                                action="CAPACITY_RELEASED",
                                payload={
                                    "delta_m3": str(delta),
                                    "used_capacity_m3": str(warehouse.used_capacity_m3),
                                    "max_capacity_m3": str(warehouse.max_capacity_m3),
                                    "reason": reason,
                                },
                            )
                        )
                    return warehouse

                session.expire(warehouse)
                _sleep_backoff(attempt)
            except OperationalError:
                session.rollback()
                if attempt == max_retries - 1:
                    raise ConcurrencyConflictError(
                        f"Database lock contention while releasing capacity on warehouse {warehouse_id}."
                    )
                _sleep_backoff(attempt)

        raise ConcurrencyConflictError(
            f"Exceeded {max_retries} retries releasing capacity on warehouse {warehouse_id}."
        )

    @staticmethod
    def transfer_capacity(
        session: Session,
        source_warehouse_id: uuid.UUID,
        target_warehouse_id: uuid.UUID,
        volume_m3: Decimal | int | float | str,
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


class StockReservationLockService:
    """Transactional soft-lock reservation manager preventing double-allocation (REQ-FR-204)."""

    @staticmethod
    def reserve_stock(
        session: Session,
        stock_item_id: uuid.UUID,
        shipment_item_id: uuid.UUID,
        quantity: Decimal | int | float | str,
        *,
        actor_id: uuid.UUID | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> StockReservation:
        """Atomically soft-lock ``quantity`` of a ``StockItem`` for a ``ShipmentItem``."""
        qty = _to_positive_decimal(quantity, "quantity")

        for attempt in range(max_retries):
            try:
                item = session.execute(
                    select(StockItem)
                    .where(StockItem.id == stock_item_id)
                    .with_for_update()
                ).scalar_one_or_none()
                if item is None:
                    raise EntityNotFoundError(f"StockItem {stock_item_id} not found.")

                if Decimal(item.reserved_quantity) + qty > Decimal(item.on_hand_quantity):
                    raise InsufficientStockError(
                        f"Insufficient stock for '{item.item_name}': "
                        f"requested={qty}, available={item.available_quantity} "
                        f"(on_hand={item.on_hand_quantity}, reserved={item.reserved_quantity})."
                    )

                upd = (
                    update(StockItem)
                    .where(
                        StockItem.id == stock_item_id,
                        StockItem.version == item.version,
                        StockItem.reserved_quantity + qty <= StockItem.on_hand_quantity,
                    )
                    .values(
                        reserved_quantity=StockItem.reserved_quantity + qty,
                        version=StockItem.version + 1,
                    )
                )
                result = session.execute(upd)
                if result.rowcount == 1:
                    session.expire(item)
                    reservation = StockReservation(
                        stock_item_id=stock_item_id,
                        shipment_item_id=shipment_item_id,
                        quantity=qty,
                        status="ACTIVE",
                    )
                    session.add(reservation)
                    session.flush()
                    session.add(
                        AuditEntry(
                            actor_id=actor_id,
                            entity_type="StockReservation",
                            entity_id=reservation.id,
                            action="STOCK_RESERVED",
                            payload={
                                "stock_item_id": str(stock_item_id),
                                "shipment_item_id": str(shipment_item_id),
                                "quantity": str(qty),
                            },
                        )
                    )
                    return reservation

                session.expire(item)
                _sleep_backoff(attempt)
            except OperationalError:
                session.rollback()
                if attempt == max_retries - 1:
                    raise ConcurrencyConflictError(
                        f"Lock contention while reserving StockItem {stock_item_id}."
                    )
                _sleep_backoff(attempt)

        raise ConcurrencyConflictError(
            f"Exceeded {max_retries} retries reserving StockItem {stock_item_id}."
        )

    @staticmethod
    def reserve_stock_batch(
        session: Session,
        shipment_item_id: uuid.UUID,
        allocations: Sequence[tuple[uuid.UUID, Decimal | int | float | str]],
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
            merged[item_id] = merged.get(item_id, Decimal("0")) + qty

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
        reservation = session.execute(
            select(StockReservation)
            .where(StockReservation.id == reservation_id)
            .with_for_update()
        ).scalar_one_or_none()
        if reservation is None:
            raise EntityNotFoundError(f"StockReservation {reservation_id} not found.")
        if reservation.status != "ACTIVE":
            raise ConcurrencyConflictError(
                f"StockReservation {reservation_id} is already {reservation.status}."
            )

        qty = Decimal(reservation.quantity)
        upd = (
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
        result = session.execute(upd)
        if result.rowcount != 1:
            raise ConcurrencyConflictError(
                f"Failed to consume StockItem {reservation.stock_item_id} for reservation {reservation_id}."
            )

        reservation.status = "CONSUMED"
        session.add(
            AuditEntry(
                actor_id=actor_id,
                entity_type="StockReservation",
                entity_id=reservation.id,
                action="STOCK_CONSUMED",
                payload={"quantity": str(qty)},
            )
        )
        session.flush()
        return reservation

    @staticmethod
    def release_reservation(
        session: Session,
        reservation_id: uuid.UUID,
        *,
        actor_id: uuid.UUID | None = None,
    ) -> StockReservation:
        """Release an ACTIVE reservation back into available warehouse stock."""
        reservation = session.execute(
            select(StockReservation)
            .where(StockReservation.id == reservation_id)
            .with_for_update()
        ).scalar_one_or_none()
        if reservation is None:
            raise EntityNotFoundError(f"StockReservation {reservation_id} not found.")
        if reservation.status != "ACTIVE":
            raise ConcurrencyConflictError(
                f"StockReservation {reservation_id} is already {reservation.status}."
            )

        qty = Decimal(reservation.quantity)
        upd = (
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
        result = session.execute(upd)
        if result.rowcount != 1:
            raise ConcurrencyConflictError(
                f"Failed to release StockItem {reservation.stock_item_id} for reservation {reservation_id}."
            )

        reservation.status = "RELEASED"
        session.add(
            AuditEntry(
                actor_id=actor_id,
                entity_type="StockReservation",
                entity_id=reservation.id,
                action="STOCK_RELEASED",
                payload={"quantity": str(qty)},
            )
        )
        session.flush()
        return reservation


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
        if count <= 0:
            raise ValueError(f"count must be positive, got {count}")

        for attempt in range(max_retries):
            try:
                slot = session.execute(
                    select(TimeSlot)
                    .where(TimeSlot.id == time_slot_id)
                    .with_for_update()
                ).scalar_one_or_none()
                if slot is None:
                    raise EntityNotFoundError(f"TimeSlot {time_slot_id} not found.")

                if slot.assigned_vehicles + count > slot.max_vehicles:
                    raise SlotCapacityExceededError(
                        f"TimeSlot {time_slot_id} is full: "
                        f"assigned={slot.assigned_vehicles} + requested={count} "
                        f"> max={slot.max_vehicles}."
                    )

                upd = (
                    update(TimeSlot)
                    .where(
                        TimeSlot.id == time_slot_id,
                        TimeSlot.version == slot.version,
                        TimeSlot.assigned_vehicles + count <= TimeSlot.max_vehicles,
                    )
                    .values(
                        assigned_vehicles=TimeSlot.assigned_vehicles + count,
                        version=TimeSlot.version + 1,
                    )
                )
                if session.execute(upd).rowcount == 1:
                    session.expire(slot)
                    session.refresh(slot)
                    return slot

                session.expire(slot)
                _sleep_backoff(attempt)
            except OperationalError:
                session.rollback()
                if attempt == max_retries - 1:
                    raise ConcurrencyConflictError(
                        f"Lock contention booking TimeSlot {time_slot_id}."
                    )
                _sleep_backoff(attempt)

        raise ConcurrencyConflictError(
            f"Exceeded {max_retries} retries booking TimeSlot {time_slot_id}."
        )

    @staticmethod
    def release_vehicle_slot(
        session: Session,
        time_slot_id: uuid.UUID,
        count: int = 1,
        *,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> TimeSlot:
        """Atomically release ``count`` vehicle slots from ``TimeSlot``."""
        if count <= 0:
            raise ValueError(f"count must be positive, got {count}")

        for attempt in range(max_retries):
            slot = session.execute(
                select(TimeSlot)
                .where(TimeSlot.id == time_slot_id)
                .with_for_update()
            ).scalar_one_or_none()
            if slot is None:
                raise EntityNotFoundError(f"TimeSlot {time_slot_id} not found.")

            if slot.assigned_vehicles < count:
                raise SlotCapacityExceededError(
                    f"Cannot release {count} vehicles from TimeSlot {time_slot_id}: "
                    f"only {slot.assigned_vehicles} assigned."
                )

            upd = (
                update(TimeSlot)
                .where(
                    TimeSlot.id == time_slot_id,
                    TimeSlot.version == slot.version,
                    TimeSlot.assigned_vehicles - count >= 0,
                )
                .values(
                    assigned_vehicles=TimeSlot.assigned_vehicles - count,
                    version=TimeSlot.version + 1,
                )
            )
            if session.execute(upd).rowcount == 1:
                session.expire(slot)
                session.refresh(slot)
                return slot

            session.expire(slot)
            _sleep_backoff(attempt)

        raise ConcurrencyConflictError(
            f"Exceeded {max_retries} retries releasing TimeSlot {time_slot_id}."
        )


class AidNeedLockService:
    """Concurrency-safe allocation manager for disaster-zone ``AidNeed`` records."""

    @staticmethod
    def reserve_need(
        session: Session,
        aid_need_id: uuid.UUID,
        quantity: Decimal | int | float | str,
        *,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> AidNeed:
        """Atomically reserve ``quantity`` against an ``AidNeed`` deficit."""
        qty = _to_positive_decimal(quantity, "quantity")

        for attempt in range(max_retries):
            try:
                need = session.execute(
                    select(AidNeed)
                    .where(AidNeed.id == aid_need_id)
                    .with_for_update()
                ).scalar_one_or_none()
                if need is None:
                    raise EntityNotFoundError(f"AidNeed {aid_need_id} not found.")

                projected = (
                    Decimal(need.reserved_quantity)
                    + Decimal(need.delivered_quantity)
                    + qty
                )
                if projected > Decimal(need.required_quantity):
                    raise NeedAllocationExceededError(
                        f"AidNeed '{need.item_name}' over-allocated: "
                        f"reserved={need.reserved_quantity} + delivered={need.delivered_quantity} "
                        f"+ requested={qty} > required={need.required_quantity}."
                    )

                upd = (
                    update(AidNeed)
                    .where(
                        AidNeed.id == aid_need_id,
                        AidNeed.version == need.version,
                        AidNeed.reserved_quantity + AidNeed.delivered_quantity + qty
                        <= AidNeed.required_quantity,
                    )
                    .values(
                        reserved_quantity=AidNeed.reserved_quantity + qty,
                        version=AidNeed.version + 1,
                    )
                )
                if session.execute(upd).rowcount == 1:
                    session.expire(need)
                    session.refresh(need)
                    return need

                session.expire(need)
                _sleep_backoff(attempt)
            except OperationalError:
                session.rollback()
                if attempt == max_retries - 1:
                    raise ConcurrencyConflictError(
                        f"Lock contention reserving AidNeed {aid_need_id}."
                    )
                _sleep_backoff(attempt)

        raise ConcurrencyConflictError(
            f"Exceeded {max_retries} retries reserving AidNeed {aid_need_id}."
        )

    @staticmethod
    def confirm_delivery(
        session: Session,
        aid_need_id: uuid.UUID,
        reserved_consumed: Decimal | int | float | str,
        actual_delivered: Decimal | int | float | str,
    ) -> AidNeed:
        """Atomically convert reserved need quantity into delivered quantity."""
        res_qty = _to_positive_decimal(reserved_consumed, "reserved_consumed")
        deliv_qty = _to_positive_decimal(actual_delivered, "actual_delivered")

        need = session.execute(
            select(AidNeed).where(AidNeed.id == aid_need_id).with_for_update()
        ).scalar_one_or_none()
        if need is None:
            raise EntityNotFoundError(f"AidNeed {aid_need_id} not found.")

        if Decimal(need.reserved_quantity) < res_qty:
            raise NeedAllocationExceededError(
                f"Cannot consume {res_qty} reserved from AidNeed {aid_need_id}: "
                f"only {need.reserved_quantity} reserved."
            )
        new_total = (
            Decimal(need.reserved_quantity)
            - res_qty
            + Decimal(need.delivered_quantity)
            + deliv_qty
        )
        if new_total > Decimal(need.required_quantity):
            raise NeedAllocationExceededError(
                f"Actual delivery {deliv_qty} exceeds required quantity {need.required_quantity}."
            )

        upd = (
            update(AidNeed)
            .where(
                AidNeed.id == aid_need_id,
                AidNeed.version == need.version,
                AidNeed.reserved_quantity >= res_qty,
                (AidNeed.reserved_quantity - res_qty)
                + (AidNeed.delivered_quantity + deliv_qty)
                <= AidNeed.required_quantity,
            )
            .values(
                reserved_quantity=AidNeed.reserved_quantity - res_qty,
                delivered_quantity=AidNeed.delivered_quantity + deliv_qty,
                version=AidNeed.version + 1,
            )
        )
        if session.execute(upd).rowcount != 1:
            raise ConcurrencyConflictError(
                f"Concurrent update prevented delivery confirmation for AidNeed {aid_need_id}."
            )
        session.expire(need)
        session.refresh(need)
        return need
