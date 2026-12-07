"""Tests for Sprint 3 MVP seed data loader (backend/app/db/seeds.py)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.seeds import seed_database
from app.models.entities import (
    AidNeed,
    AidRequest,
    AidRequestLine,
    AidZone,
    AuditEntry,
    Shipment,
    StockItem,
    TimeSlot,
    TriageScore,
    UserAccount,
    Vehicle,
    Warehouse,
)


@pytest.mark.seed
def test_seed_database_populates_required_mvp_counts(db_session: Session) -> None:
    """Verify exact Sprint 3 seed deliverables: 5 warehouses, 20 requests, 5 vehicles, 10 needs."""
    summary = seed_database(db_session)

    assert summary.warehouses == 5
    assert summary.aid_requests == 20
    assert summary.vehicles == 5
    assert summary.aid_needs == 10
    assert summary.aid_zones == 5
    assert summary.stock_items == 15
    assert summary.aid_request_lines == 20
    assert summary.triage_scores == 20
    assert summary.time_slots == 5
    assert summary.shipments == 2
    assert summary.users >= 10


@pytest.mark.seed
def test_seed_database_is_strictly_idempotent(db_session: Session) -> None:
    """Running seed_database multiple times must not duplicate records or fail."""
    first = seed_database(db_session)
    second = seed_database(db_session)

    assert first == second
    assert db_session.scalar(select(func.count()).select_from(Warehouse)) == 5
    assert db_session.scalar(select(func.count()).select_from(AidRequest)) == 20
    assert db_session.scalar(select(func.count()).select_from(Vehicle)) == 5
    assert db_session.scalar(select(func.count()).select_from(AidNeed)) == 10
    assert db_session.scalar(select(func.count()).select_from(AuditEntry)) == 1


@pytest.mark.seed
def test_seeded_entities_satisfy_domain_invariants(seeded_session: Session) -> None:
    """All seeded rows must respect capacity, stock, geographic, and triage invariants."""
    warehouses = seeded_session.scalars(select(Warehouse)).all()
    assert len(warehouses) == 5
    for wh in warehouses:
        assert Decimal("0") <= wh.used_capacity_m3 <= wh.max_capacity_m3
        assert Decimal("35") <= wh.latitude <= Decimal("43")  # Turkey latitude bounds
        assert Decimal("25") <= wh.longitude <= Decimal("45")  # Turkey longitude bounds
        assert wh.available_capacity_m3 >= Decimal("0")
        assert 0.0 <= wh.occupancy_ratio <= 1.0

    stock_items = seeded_session.scalars(select(StockItem)).all()
    assert len(stock_items) == 15
    for item in stock_items:
        assert Decimal("0") <= item.reserved_quantity <= item.on_hand_quantity
        assert item.available_quantity == item.on_hand_quantity - item.reserved_quantity

    needs = seeded_session.scalars(select(AidNeed)).all()
    assert len(needs) == 10
    for need in needs:
        assert need.reserved_quantity + need.delivered_quantity <= need.required_quantity
        assert need.open_deficit >= Decimal("0")

    requests = seeded_session.scalars(select(AidRequest)).all()
    assert len(requests) == 20
    for req in requests:
        assert req.triage_score is not None
        assert 0 <= req.triage_score.priority_score <= 100
        assert Decimal("1.0") <= req.triage_score.urgency_score <= Decimal("10.0")
        assert len(req.lines) >= 1

    vehicles = seeded_session.scalars(select(Vehicle)).all()
    assert len(vehicles) == 5
    plates = {v.license_plate for v in vehicles}
    assert len(plates) == 5
    for veh in vehicles:
        assert veh.capacity_kg > Decimal("0")
        assert veh.capacity_m3 > Decimal("0")
        assert veh.carrier.role == "CARRIER"
