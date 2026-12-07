"""Concurrency and capacity-locking tests for AFLOS (US-10, REQ-FR-204)."""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.db.integrity import (
    CapacityExceededError,
    ConcurrencyConflictError,
    EntityNotFoundError,
    InsufficientStockError,
    NeedAllocationExceededError,
    SlotCapacityExceededError,
)
from app.db.locks import (
    AidNeedLockService,
    StockReservationLockService,
    TimeSlotLockService,
    WarehouseCapacityLockService,
)
from app.db.seeds import seed_database, seed_uuid
from app.db.session import transactional_session
from app.models.entities import (
    AidNeed,
    AidZone,
    Shipment,
    ShipmentItem,
    StockItem,
    TimeSlot,
    UserAccount,
    Vehicle,
    Warehouse,
)


def _create_warehouse(
    session: Session,
    *,
    name: str = "Test Depot",
    max_m3: str = "100.00",
    used_m3: str = "0.00",
) -> Warehouse:
    wh = Warehouse(
        name=name,
        tier="FIELD_DEPOT",
        latitude=Decimal("36.200000"),
        longitude=Decimal("36.160000"),
        max_capacity_m3=Decimal(max_m3),
        used_capacity_m3=Decimal(used_m3),
    )
    session.add(wh)
    session.commit()
    return wh


@pytest.mark.concurrency
def test_warehouse_capacity_rejects_overflow_120m3_into_100m3(db_session: Session) -> None:
    """Sprint 3 explicit scenario: loading 120 m3 into a 100 m3 warehouse must be rejected."""
    wh = _create_warehouse(db_session, max_m3="100.00", used_m3="0.00")

    with pytest.raises(CapacityExceededError):
        WarehouseCapacityLockService.reserve_capacity(db_session, wh.id, Decimal("120.00"))

    db_session.refresh(wh)
    assert wh.used_capacity_m3 == Decimal("0.00")
    assert wh.version == 1


@pytest.mark.concurrency
def test_warehouse_capacity_reserve_and_release_boundaries(db_session: Session) -> None:
    """Verify exact boundary allocation, rejection of +0.01 overflow, and safe release."""
    wh = _create_warehouse(db_session, max_m3="100.00", used_m3="0.00")

    WarehouseCapacityLockService.reserve_capacity(db_session, wh.id, Decimal("60.00"))
    WarehouseCapacityLockService.reserve_capacity(db_session, wh.id, Decimal("40.00"))
    db_session.commit()

    assert wh.used_capacity_m3 == Decimal("100.00")
    assert wh.available_capacity_m3 == Decimal("0.00")

    with pytest.raises(CapacityExceededError):
        WarehouseCapacityLockService.reserve_capacity(db_session, wh.id, Decimal("0.01"))

    WarehouseCapacityLockService.release_capacity(db_session, wh.id, Decimal("30.00"))
    db_session.commit()
    assert wh.used_capacity_m3 == Decimal("70.00")

    with pytest.raises(CapacityExceededError):
        WarehouseCapacityLockService.release_capacity(db_session, wh.id, Decimal("75.00"))

    with pytest.raises(ValueError):
        WarehouseCapacityLockService.reserve_capacity(db_session, wh.id, Decimal("0"))

    with pytest.raises(EntityNotFoundError):
        WarehouseCapacityLockService.reserve_capacity(db_session, uuid.uuid4(), Decimal("5.00"))


@pytest.mark.concurrency
def test_concurrent_warehouse_capacity_reservations_prevent_race_condition(
    file_session_factory: sessionmaker[Session],
) -> None:
    """20 threads concurrently reserve 15 m3 each on a 100 m3 warehouse -> max 6 succeed (90 m3)."""
    with transactional_session(file_session_factory) as setup_session:
        wh = _create_warehouse(setup_session, name="Race Depot", max_m3="100.00", used_m3="0.00")
        wh_id = wh.id

    def worker(_: int) -> bool:
        try:
            with transactional_session(file_session_factory) as session:
                WarehouseCapacityLockService.reserve_capacity(
                    session,
                    wh_id,
                    Decimal("15.00"),
                    record_audit=False,
                    max_retries=25,
                )
            return True
        except CapacityExceededError:
            return False

    with ThreadPoolExecutor(max_workers=10) as pool:
        outcomes = list(pool.map(worker, range(20)))

    successes = sum(1 for ok in outcomes if ok)
    rejections = sum(1 for ok in outcomes if not ok)

    assert successes == 6
    assert rejections == 14

    with file_session_factory() as verify_session:
        final_wh = verify_session.get(Warehouse, wh_id)
        assert final_wh is not None
        assert final_wh.used_capacity_m3 == Decimal("90.00")
        assert final_wh.used_capacity_m3 <= final_wh.max_capacity_m3
        assert final_wh.version == 7  # initial 1 + 6 atomic increments


@pytest.mark.concurrency
def test_deadlock_free_bidirectional_warehouse_capacity_transfers(
    file_session_factory: sessionmaker[Session],
) -> None:
    """Bidirectional A->B and B->A transfers never deadlock and conserve total volume."""
    with transactional_session(file_session_factory) as setup_session:
        wh_a = _create_warehouse(setup_session, name="Hub A", max_m3="500.00", used_m3="200.00")
        wh_b = _create_warehouse(setup_session, name="Hub B", max_m3="500.00", used_m3="200.00")
        id_a, id_b = wh_a.id, wh_b.id

    def transfer_worker(idx: int) -> None:
        src, dst = (id_a, id_b) if idx % 2 == 0 else (id_b, id_a)
        with transactional_session(file_session_factory) as session:
            WarehouseCapacityLockService.transfer_capacity(session, src, dst, Decimal("10.00"))

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(transfer_worker, range(12)))

    with file_session_factory() as verify_session:
        final_a = verify_session.get(Warehouse, id_a)
        final_b = verify_session.get(Warehouse, id_b)
        assert final_a is not None and final_b is not None
        assert final_a.used_capacity_m3 + final_b.used_capacity_m3 == Decimal("400.00")


@pytest.mark.concurrency
def test_concurrent_stock_reservations_prevent_double_allocation(
    file_session_factory: sessionmaker[Session],
) -> None:
    """REQ-FR-204: 15 concurrent dispatchers requesting 10 units from 50 on-hand -> exactly 5 succeed."""
    with transactional_session(file_session_factory) as setup_session:
        seed_database(setup_session)
        wh_id = seed_uuid("wh:hatay")
        ship_item_id = seed_uuid("ship-item:1")
        item = StockItem(
            warehouse_id=wh_id,
            category="MEDICAL",
            item_name="Steril Serum Seti",
            unit="kutu",
            on_hand_quantity=Decimal("50.00"),
            reserved_quantity=Decimal("0.00"),
            unit_volume_m3=Decimal("0.0200"),
        )
        setup_session.add(item)
        setup_session.flush()
        stock_id = item.id

    def worker(_: int) -> bool:
        try:
            with transactional_session(file_session_factory) as session:
                StockReservationLockService.reserve_stock(
                    session,
                    stock_item_id=stock_id,
                    shipment_item_id=ship_item_id,
                    quantity=Decimal("10.00"),
                    max_retries=25,
                )
            return True
        except InsufficientStockError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(worker, range(15)))

    assert sum(1 for ok in outcomes if ok) == 5
    assert sum(1 for ok in outcomes if not ok) == 10

    with file_session_factory() as verify_session:
        final_item = verify_session.get(StockItem, stock_id)
        assert final_item is not None
        assert final_item.reserved_quantity == Decimal("50.00")
        assert final_item.available_quantity == Decimal("0.00")


@pytest.mark.concurrency
def test_stock_reservation_consume_release_and_batch_rollback(
    seeded_session: Session,
) -> None:
    """Verify reservation consume/release lifecycle and atomic batch rollback on failure."""
    stock_id = seed_uuid("stock:6")  # 110 on-hand, 0 reserved
    stock_id_2 = seed_uuid("stock:9")  # 24 on-hand, 0 reserved
    ship_item_id = seed_uuid("ship-item:1")

    res = StockReservationLockService.reserve_stock(
        seeded_session, stock_id, ship_item_id, Decimal("20.00")
    )
    seeded_session.commit()

    item = seeded_session.get(StockItem, stock_id)
    assert item is not None
    assert item.reserved_quantity == Decimal("20.00")
    assert item.available_quantity == Decimal("90.00")

    # Consume reservation -> deducts from both on_hand and reserved
    StockReservationLockService.consume_reservation(seeded_session, res.id)
    seeded_session.commit()
    seeded_session.refresh(item)
    assert item.on_hand_quantity == Decimal("90.00")
    assert item.reserved_quantity == Decimal("0.00")

    # Double-consume must fail
    with pytest.raises(ConcurrencyConflictError):
        StockReservationLockService.consume_reservation(seeded_session, res.id)

    # Reserve and release -> restores available without reducing on_hand
    res2 = StockReservationLockService.reserve_stock(
        seeded_session, stock_id, ship_item_id, Decimal("15.00")
    )
    seeded_session.commit()
    StockReservationLockService.release_reservation(seeded_session, res2.id)
    seeded_session.commit()
    seeded_session.refresh(item)
    assert item.on_hand_quantity == Decimal("90.00")
    assert item.reserved_quantity == Decimal("0.00")

    # Batch reservation succeeds when all items have stock
    batch = StockReservationLockService.reserve_stock_batch(
        seeded_session,
        ship_item_id,
        [(stock_id_2, Decimal("4.00")), (stock_id, Decimal("10.00"))],
    )
    seeded_session.commit()
    assert len(batch) == 2

    # Batch reservation where one item fails rolls back cleanly
    with pytest.raises(InsufficientStockError):
        StockReservationLockService.reserve_stock_batch(
            seeded_session,
            ship_item_id,
            [(stock_id, Decimal("5.00")), (stock_id_2, Decimal("999.00"))],
        )
    seeded_session.rollback()
    seeded_session.refresh(item)
    assert item.reserved_quantity == Decimal("10.00")


@pytest.mark.concurrency
def test_concurrent_time_slot_booking_respects_max_vehicles(
    file_session_factory: sessionmaker[Session],
) -> None:
    """12 threads book 1 vehicle each into a 5-vehicle slot -> exactly 5 succeed."""
    with transactional_session(file_session_factory) as setup_session:
        zone = AidZone(
            name="Slot Test Zone",
            latitude=Decimal("37.000000"),
            longitude=Decimal("36.000000"),
            disaster_type="EARTHQUAKE",
            status="ACTIVE",
        )
        setup_session.add(zone)
        setup_session.flush()
        now = datetime.now(timezone.utc)
        slot = TimeSlot(
            zone_id=zone.id,
            starts_at=now,
            ends_at=now + timedelta(hours=2),
            max_vehicles=5,
            assigned_vehicles=0,
        )
        setup_session.add(slot)
        setup_session.flush()
        slot_id = slot.id

    def worker(_: int) -> bool:
        try:
            with transactional_session(file_session_factory) as session:
                TimeSlotLockService.book_vehicle_slot(session, slot_id, count=1, max_retries=25)
            return True
        except SlotCapacityExceededError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(worker, range(12)))

    assert sum(1 for ok in outcomes if ok) == 5
    assert sum(1 for ok in outcomes if not ok) == 7

    with transactional_session(file_session_factory) as verify_session:
        final_slot = verify_session.get(TimeSlot, slot_id)
        assert final_slot is not None
        assert final_slot.assigned_vehicles == 5
        assert not final_slot.has_capacity
        TimeSlotLockService.release_vehicle_slot(verify_session, slot_id, count=2)
        assert final_slot.assigned_vehicles == 3
        assert final_slot.has_capacity


@pytest.mark.concurrency
def test_concurrent_aid_need_allocation_and_delivery_confirmation(
    file_session_factory: sessionmaker[Session],
) -> None:
    """10 threads allocate 25 units each on a 100-unit AidNeed -> exactly 4 succeed."""
    with transactional_session(file_session_factory) as setup_session:
        zone = AidZone(
            name="Need Test Zone",
            latitude=Decimal("37.100000"),
            longitude=Decimal("36.100000"),
            disaster_type="EARTHQUAKE",
            status="ACTIVE",
        )
        setup_session.add(zone)
        setup_session.flush()
        need = AidNeed(
            zone_id=zone.id,
            category="WATER",
            item_name="Test Water",
            unit="paket",
            required_quantity=Decimal("100.00"),
            reserved_quantity=Decimal("0.00"),
            delivered_quantity=Decimal("0.00"),
        )
        setup_session.add(need)
        setup_session.flush()
        need_id = need.id

    def worker(_: int) -> bool:
        try:
            with transactional_session(file_session_factory) as session:
                AidNeedLockService.reserve_need(session, need_id, Decimal("25.00"), max_retries=25)
            return True
        except NeedAllocationExceededError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(worker, range(10)))

    assert sum(1 for ok in outcomes if ok) == 4
    assert sum(1 for ok in outcomes if not ok) == 6

    with transactional_session(file_session_factory) as verify_session:
        need_obj = AidNeedLockService.confirm_delivery(
            verify_session, need_id, Decimal("25.00"), Decimal("25.00")
        )
        assert need_obj.reserved_quantity == Decimal("75.00")
        assert need_obj.delivered_quantity == Decimal("25.00")
        assert need_obj.open_deficit == Decimal("0.00")
