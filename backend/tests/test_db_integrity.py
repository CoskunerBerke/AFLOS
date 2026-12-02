"""Relational integrity, constraint, immutability, and state-machine tests."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.integrity import ImmutableAuditError, InvalidStateTransitionError
from app.db.seeds import seed_uuid
from app.models.entities import (
    AidNeed,
    AidRequest,
    AidRequestLine,
    AidZone,
    AuditEntry,
    IdempotencyRecord,
    Shipment,
    StockItem,
    TimeSlot,
    TriageScore,
    UserAccount,
    Vehicle,
    Warehouse,
)


@pytest.mark.integrity
def test_foreign_key_violation_is_rejected(db_session: Session) -> None:
    """Inserting a StockItem referencing a non-existent Warehouse must fail with IntegrityError."""
    orphan_stock = StockItem(
        warehouse_id=uuid.uuid4(),
        category="WATER",
        item_name="Orphan Water",
        unit="paket",
        on_hand_quantity=Decimal("10.00"),
        reserved_quantity=Decimal("0.00"),
    )
    db_session.add(orphan_stock)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


@pytest.mark.integrity
def test_on_delete_restrict_blocks_deleting_referenced_warehouse_and_vehicle(
    seeded_session: Session,
) -> None:
    """Warehouses with stock and vehicles with shipments cannot be deleted (ON DELETE RESTRICT)."""
    wh_id = seed_uuid("wh:hatay")
    with pytest.raises(IntegrityError):
        seeded_session.execute(delete(Warehouse).where(Warehouse.id == wh_id))
        seeded_session.commit()
    seeded_session.rollback()

    veh_id = seed_uuid("veh:1")
    with pytest.raises(IntegrityError):
        seeded_session.execute(delete(Vehicle).where(Vehicle.id == veh_id))
        seeded_session.commit()
    seeded_session.rollback()


@pytest.mark.integrity
def test_on_delete_cascade_removes_aid_request_children(seeded_session: Session) -> None:
    """Deleting an AidRequest cascades cleanly to its AidRequestLines and TriageScore."""
    req_id = seed_uuid("req:18")
    req = seeded_session.get(AidRequest, req_id)
    assert req is not None

    seeded_session.delete(req)
    seeded_session.commit()

    assert seeded_session.get(AidRequest, req_id) is None
    assert (
        seeded_session.scalars(
            select(AidRequestLine).where(AidRequestLine.request_id == req_id)
        ).all()
        == []
    )
    assert (
        seeded_session.scalars(
            select(TriageScore).where(TriageScore.request_id == req_id)
        ).all()
        == []
    )


@pytest.mark.integrity
def test_check_constraints_enforce_capacity_stock_and_geo_bounds(
    seeded_session: Session,
) -> None:
    """Database CHECK constraints reject negative balances, capacity overflow, and bad coords."""
    # 1. Warehouse used_capacity_m3 > max_capacity_m3
    bad_wh = Warehouse(
        name="Overflow Hub",
        latitude=Decimal("36.500000"),
        longitude=Decimal("36.500000"),
        max_capacity_m3=Decimal("100.00"),
        used_capacity_m3=Decimal("150.00"),
    )
    seeded_session.add(bad_wh)
    with pytest.raises(IntegrityError):
        seeded_session.commit()
    seeded_session.rollback()

    # 2. StockItem reserved_quantity > on_hand_quantity
    bad_stock = StockItem(
        warehouse_id=seed_uuid("wh:hatay"),
        category="WATER",
        item_name="Bad Stock",
        unit="paket",
        on_hand_quantity=Decimal("10.00"),
        reserved_quantity=Decimal("20.00"),
    )
    seeded_session.add(bad_stock)
    with pytest.raises(IntegrityError):
        seeded_session.commit()
    seeded_session.rollback()

    # 3. AidNeed reserved + delivered > required
    bad_need = AidNeed(
        zone_id=seed_uuid("zone:hatay"),
        category="FOOD",
        item_name="Bad Need",
        unit="koli",
        required_quantity=Decimal("50.00"),
        reserved_quantity=Decimal("30.00"),
        delivered_quantity=Decimal("25.00"),
    )
    seeded_session.add(bad_need)
    with pytest.raises(IntegrityError):
        seeded_session.commit()
    seeded_session.rollback()

    # 4. TimeSlot starts_at >= ends_at
    now = datetime.now(timezone.utc)
    bad_slot = TimeSlot(
        zone_id=seed_uuid("zone:hatay"),
        starts_at=now,
        ends_at=now - timedelta(hours=1),
        max_vehicles=5,
        assigned_vehicles=0,
    )
    seeded_session.add(bad_slot)
    with pytest.raises(IntegrityError):
        seeded_session.commit()
    seeded_session.rollback()

    # 5. Geographic latitude > 90
    bad_zone = AidZone(
        name="Invalid Geo Zone",
        latitude=Decimal("95.000000"),
        longitude=Decimal("36.000000"),
        disaster_type="EARTHQUAKE",
        status="ACTIVE",
    )
    seeded_session.add(bad_zone)
    with pytest.raises(IntegrityError):
        seeded_session.commit()
    seeded_session.rollback()

    # 6. Invalid UserAccount role enum
    bad_user = UserAccount(full_name="Invalid Role", role="SUPERHERO")
    seeded_session.add(bad_user)
    with pytest.raises(IntegrityError):
        seeded_session.commit()
    seeded_session.rollback()


@pytest.mark.integrity
def test_unique_constraints_prevent_duplicate_plates_and_idempotency_keys(
    seeded_session: Session,
) -> None:
    """Duplicate vehicle license plates and duplicate idempotency keys must be rejected."""
    dup_vehicle = Vehicle(
        carrier_id=seed_uuid("user:carrier-1"),
        license_plate="31 AFL 101",  # already seeded
        vehicle_type="PICKUP",
        capacity_kg=Decimal("1000.00"),
        capacity_m3=Decimal("5.00"),
    )
    seeded_session.add(dup_vehicle)
    with pytest.raises(IntegrityError):
        seeded_session.commit()
    seeded_session.rollback()

    expires = datetime.now(timezone.utc) + timedelta(hours=24)
    rec1 = IdempotencyRecord(
        actor_scope="carrier:1",
        http_method="POST",
        path="/api/v1/dispatch",
        idempotency_key="idem-001",
        payload_hash="sha256:aaa",
        result={"status": 201},
        expires_at=expires,
    )
    rec2 = IdempotencyRecord(
        actor_scope="carrier:1",
        http_method="POST",
        path="/api/v1/dispatch",
        idempotency_key="idem-001",
        payload_hash="sha256:bbb",
        result={"status": 201},
        expires_at=expires,
    )
    seeded_session.add(rec1)
    seeded_session.commit()
    seeded_session.add(rec2)
    with pytest.raises(IntegrityError):
        seeded_session.commit()
    seeded_session.rollback()


@pytest.mark.integrity
def test_audit_entry_is_append_only_immutable(seeded_session: Session) -> None:
    """REQ-FR-404: AuditEntry records cannot be updated or deleted once inserted."""
    entry = seeded_session.get(AuditEntry, seed_uuid("audit:seed-bootstrap"))
    assert entry is not None

    entry.action = "TAMPERED_ACTION"
    with pytest.raises(ImmutableAuditError):
        seeded_session.commit()
    seeded_session.rollback()

    entry = seeded_session.get(AuditEntry, seed_uuid("audit:seed-bootstrap"))
    assert entry is not None
    seeded_session.delete(entry)
    with pytest.raises(ImmutableAuditError):
        seeded_session.commit()
    seeded_session.rollback()


@pytest.mark.integrity
def test_aid_request_and_shipment_state_machine_guards(seeded_session: Session) -> None:
    """Illegal transitions (e.g. PENDING -> DELIVERED, ASSIGNED -> DELIVERED) are blocked."""
    req = seeded_session.get(AidRequest, seed_uuid("req:4"))  # PENDING
    assert req is not None and req.lifecycle_state == "PENDING"

    # Illegal jump: PENDING -> DELIVERED
    req.lifecycle_state = "DELIVERED"
    with pytest.raises(InvalidStateTransitionError):
        seeded_session.commit()
    seeded_session.rollback()

    # Valid lifecycle chain: PENDING -> VERIFIED -> DISPATCHED -> DELIVERED -> ARCHIVED
    req = seeded_session.get(AidRequest, seed_uuid("req:4"))
    assert req is not None
    for next_state in ("VERIFIED", "DISPATCHED", "DELIVERED", "ARCHIVED"):
        req.lifecycle_state = next_state
        seeded_session.commit()
    assert req.lifecycle_state == "ARCHIVED"

    # Shipment illegal jump: ASSIGNED -> DELIVERED
    ship = seeded_session.get(Shipment, seed_uuid("ship:2"))  # ASSIGNED
    assert ship is not None and ship.status == "ASSIGNED"
    ship.status = "DELIVERED"
    with pytest.raises(InvalidStateTransitionError):
        seeded_session.commit()
    seeded_session.rollback()

    # Valid shipment chain: ASSIGNED -> IN_TRANSIT -> DELIVERED
    ship = seeded_session.get(Shipment, seed_uuid("ship:2"))
    assert ship is not None
    ship.status = "IN_TRANSIT"
    seeded_session.commit()
    ship.status = "DELIVERED"
    seeded_session.commit()

    # Terminal state cannot transition further
    ship.status = "CANCELLED"
    with pytest.raises(InvalidStateTransitionError):
        seeded_session.commit()
    seeded_session.rollback()
