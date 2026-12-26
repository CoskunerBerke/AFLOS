"""AFLOS Domain ORM Models with strict relational integrity constraints.

Aligned with Sprint 2 UML/ERD (``docs/architecture/uml_schema_proposal.sql``)
and Sprint 3 MVP Action Plan (``docs/agile/sprint3_action_plan.md``).

Key Integrity Guarantees:
- Foreign keys use explicit ``ON DELETE`` policies (``RESTRICT``, ``CASCADE``,
  or ``SET NULL``) to prevent orphan records and accidental deletion of active
  logistics entities.
- ``CHECK`` constraints enforce positive quantities, non-negative balances,
  capacity ceilings (``used_capacity_m3 <= max_capacity_m3``,
  ``reserved_quantity <= on_hand_quantity``,
  ``reserved_quantity + delivered_quantity <= required_quantity``,
  ``assigned_vehicles <= max_vehicles``), geographic bounds (WGS-84), and
  strictly enumerated states/roles.
- Optimistic concurrency ``version`` counters complement ``SELECT ... FOR UPDATE``
  row locks on capacity-critical tables (``warehouse``, ``stock_item``,
  ``aid_need``, ``time_slot``).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import GUID, Base, JSONType


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


# Standardized Enum value sets (mirrors PostgreSQL CHECK constraints)
USER_ROLES = (
    "REPORTER",
    "CARRIER",
    "FIELD_STAFF",
    "WAREHOUSE_STAFF",
    "COORDINATOR",
    "ADMIN",
)
AID_ZONE_STATUSES = ("ACTIVE", "DEACTIVATED")
WAREHOUSE_TIERS = (
    "CENTRAL_HUB",
    "REGIONAL_HUB",
    "STAGING_GROUND",
    "FIELD_DEPOT",
)
REVIEW_STATUSES = ("PENDING_VERIFICATION", "VERIFIED", "REJECTED")
AID_REQUEST_STATES = (
    "PENDING",
    "VERIFIED",
    "DISPATCHED",
    "DELIVERED",
    "ARCHIVED",
    "REJECTED",
)
AID_CATEGORIES = (
    "MEDICAL",
    "SEARCH_AND_RESCUE",
    "SHELTER",
    "WATER",
    "FOOD",
    "HYGIENE",
    "POWER_HEATING",
)
VEHICLE_TYPES = ("PICKUP", "VAN", "RIGID_TRUCK", "ARTICULATED_LORRY")
SHIPMENT_STATUSES = (
    "ASSIGNED",
    "CONFIRMED",
    "IN_TRANSIT",
    "EN_ROUTE",
    "DELIVERED",
    "CANCELLED",
    "NO_SHOW",
)
RESERVATION_STATUSES = ("ACTIVE", "RELEASED", "CONSUMED")
PROOF_METHODS = ("PLATE_CODE", "SIGNED_QR")


def _in_clause(column: str, values: tuple[str, ...]) -> str:
    quoted = ", ".join(f"'{v}'" for v in values)
    return f"{column} IN ({quoted})"


class UserAccount(Base):
    """Registered system actor (Citizen Reporter, Carrier, Staff, Coordinator, Admin)."""

    __tablename__ = "user_account"
    __table_args__ = (
        CheckConstraint(_in_clause("role", USER_ROLES), name="valid_role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(
        String(160), nullable=True, unique=True
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    password_hash: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    tc_kimlik_hash: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True, unique=True
    )
    contact_phone_encrypted: Mapped[Optional[bytes]] = mapped_column(
        LargeBinary, nullable=True
    )

    vehicles: Mapped[list[Vehicle]] = relationship(
        back_populates="carrier", passive_deletes=True
    )
    reported_requests: Mapped[list[AidRequest]] = relationship(
        back_populates="reporter", passive_deletes=True
    )


class AidZone(Base):
    """Disaster-affected geographic coordination zone."""

    __tablename__ = "aid_zone"
    __table_args__ = (
        CheckConstraint(_in_clause("status", AID_ZONE_STATUSES), name="valid_status"),
        CheckConstraint("latitude BETWEEN -90 AND 90", name="valid_latitude"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="valid_longitude"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    disaster_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )

    warehouses: Mapped[list[Warehouse]] = relationship(
        back_populates="zone", passive_deletes=True
    )
    aid_needs: Mapped[list[AidNeed]] = relationship(
        back_populates="zone", passive_deletes=True
    )
    time_slots: Mapped[list[TimeSlot]] = relationship(
        back_populates="zone", passive_deletes=True
    )
    aid_requests: Mapped[list[AidRequest]] = relationship(
        back_populates="zone", passive_deletes=True
    )


class Warehouse(Base):
    """Multi-tiered logistics hub / field warehouse with volume capacity tracking."""

    __tablename__ = "warehouse"
    __table_args__ = (
        CheckConstraint(_in_clause("tier", WAREHOUSE_TIERS), name="valid_tier"),
        CheckConstraint("latitude BETWEEN -90 AND 90", name="valid_latitude"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="valid_longitude"),
        CheckConstraint("max_capacity_m3 > 0", name="positive_max_capacity"),
        CheckConstraint("used_capacity_m3 >= 0", name="non_negative_used_capacity"),
        CheckConstraint(
            "used_capacity_m3 <= max_capacity_m3", name="used_within_max_capacity"
        ),
        CheckConstraint("version >= 1", name="positive_version"),
        Index("ix_warehouse_zone_id", "zone_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    zone_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("aid_zone.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    tier: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="REGIONAL_HUB",
        server_default="REGIONAL_HUB",
    )
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    max_capacity_m3: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )
    used_capacity_m3: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default=text("0.00"),
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )

    zone: Mapped[Optional[AidZone]] = relationship(back_populates="warehouses")
    stock_items: Mapped[list[StockItem]] = relationship(
        back_populates="warehouse", passive_deletes=True
    )

    @property
    def available_capacity_m3(self) -> Decimal:
        """Remaining free volume in cubic meters."""
        return Decimal(self.max_capacity_m3) - Decimal(self.used_capacity_m3)

    @property
    def occupancy_ratio(self) -> float:
        """Current occupancy ratio between 0.0 and 1.0."""
        if not self.max_capacity_m3:
            return 0.0
        return float(Decimal(self.used_capacity_m3) / Decimal(self.max_capacity_m3))


class StockItem(Base):
    """Inventory line item stored in a warehouse with soft-lock reservation support."""

    __tablename__ = "stock_item"
    __table_args__ = (
        CheckConstraint(_in_clause("category", AID_CATEGORIES), name="valid_category"),
        CheckConstraint("on_hand_quantity >= 0", name="non_negative_on_hand"),
        CheckConstraint("reserved_quantity >= 0", name="non_negative_reserved"),
        CheckConstraint(
            "reserved_quantity <= on_hand_quantity", name="reserved_within_on_hand"
        ),
        CheckConstraint("unit_volume_m3 > 0", name="positive_unit_volume"),
        CheckConstraint("version >= 1", name="positive_version"),
        Index("ix_stock_warehouse", "warehouse_id"),
        Index("ix_stock_item_category", "category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    warehouse_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("warehouse.id", ondelete="RESTRICT"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    item_name: Mapped[str] = mapped_column(String(160), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    on_hand_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )
    reserved_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default=text("0.00"),
    )
    unit_volume_m3: Mapped[Decimal] = mapped_column(
        Numeric(10, 4),
        nullable=False,
        default=Decimal("0.0500"),
        server_default=text("0.0500"),
    )
    barcode: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    lot_number: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )

    warehouse: Mapped[Warehouse] = relationship(back_populates="stock_items")
    reservations: Mapped[list[StockReservation]] = relationship(
        back_populates="stock_item", passive_deletes=True
    )

    @property
    def available_quantity(self) -> Decimal:
        """Quantity available for new reservations."""
        return Decimal(self.on_hand_quantity) - Decimal(self.reserved_quantity)


class AidRequest(Base):
    """Citizen or field-reported emergency aid request."""

    __tablename__ = "aid_request"
    __table_args__ = (
        CheckConstraint(
            _in_clause("review_status", REVIEW_STATUSES), name="valid_review_status"
        ),
        CheckConstraint(
            _in_clause("lifecycle_state", AID_REQUEST_STATES),
            name="valid_lifecycle_state",
        ),
        CheckConstraint(_in_clause("category", AID_CATEGORIES), name="valid_category"),
        CheckConstraint("latitude BETWEEN -90 AND 90", name="valid_latitude"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="valid_longitude"),
        CheckConstraint("affected_people >= 1", name="positive_affected_people"),
        CheckConstraint(
            "urgency_score IS NULL OR (urgency_score BETWEEN 1.0 AND 10.0)",
            name="valid_urgency_score",
        ),
        Index("ix_request_review_zone", "zone_id", "review_status"),
        Index("ix_request_state", "lifecycle_state"),
        Index("ix_aid_request_reporter_id", "reporter_id"),
        Index("ix_aid_request_category_submitted", "category", "submitted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    reporter_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("user_account.id", ondelete="SET NULL"), nullable=True
    )
    zone_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("aid_zone.id", ondelete="SET NULL"), nullable=True
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    affected_people: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
    has_infants: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    has_elderly: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    has_injured: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    review_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="PENDING_VERIFICATION",
        server_default="PENDING_VERIFICATION",
    )
    lifecycle_state: Mapped[str] = mapped_column(
        String(24), nullable=False, default="PENDING", server_default="PENDING"
    )
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    contact_phone_encrypted: Mapped[Optional[bytes]] = mapped_column(
        LargeBinary, nullable=True
    )
    urgency_score: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(3, 1), nullable=True
    )
    tracking_token_hash: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True, unique=True
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    reporter: Mapped[Optional[UserAccount]] = relationship(
        back_populates="reported_requests"
    )
    zone: Mapped[Optional[AidZone]] = relationship(back_populates="aid_requests")
    lines: Mapped[list[AidRequestLine]] = relationship(
        back_populates="request",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    triage_score: Mapped[Optional[TriageScore]] = relationship(
        back_populates="request",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class AidRequestLine(Base):
    """Individual requested supply line belonging to an AidRequest."""

    __tablename__ = "aid_request_line"
    __table_args__ = (
        CheckConstraint(_in_clause("category", AID_CATEGORIES), name="valid_category"),
        CheckConstraint("quantity > 0", name="positive_quantity"),
        Index("ix_aid_request_line_request_id", "request_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    request_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("aid_request.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    item_name: Mapped[str] = mapped_column(String(160), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)

    request: Mapped[AidRequest] = relationship(back_populates="lines")


class TriageScore(Base):
    """Deterministic algorithmic triage evaluation for an AidRequest (US-02)."""

    __tablename__ = "triage_score"
    __table_args__ = (
        CheckConstraint("priority_score BETWEEN 0 AND 100", name="valid_priority_score"),
        CheckConstraint(
            "urgency_score BETWEEN 1.0 AND 10.0", name="valid_urgency_score"
        ),
        Index("ix_triage_score_priority", "priority_score"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    request_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("aid_request.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    priority_score: Mapped[int] = mapped_column(Integer, nullable=False)
    urgency_score: Mapped[Decimal] = mapped_column(Numeric(3, 1), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    request: Mapped[AidRequest] = relationship(back_populates="triage_score")


class AidNeed(Base):
    """Aggregated disaster-zone humanitarian supply need with reservation tracking."""

    __tablename__ = "aid_need"
    __table_args__ = (
        CheckConstraint(_in_clause("category", AID_CATEGORIES), name="valid_category"),
        CheckConstraint("required_quantity >= 0", name="non_negative_required"),
        CheckConstraint("reserved_quantity >= 0", name="non_negative_reserved"),
        CheckConstraint("delivered_quantity >= 0", name="non_negative_delivered"),
        CheckConstraint(
            "reserved_quantity + delivered_quantity <= required_quantity",
            name="allocated_within_required",
        ),
        CheckConstraint("version >= 1", name="positive_version"),
        Index("ix_aid_need_zone_id", "zone_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    zone_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("aid_zone.id", ondelete="RESTRICT"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    item_name: Mapped[str] = mapped_column(String(160), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    required_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )
    reserved_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default=text("0.00"),
    )
    delivered_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default=text("0.00"),
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )

    zone: Mapped[AidZone] = relationship(back_populates="aid_needs")

    @property
    def open_deficit(self) -> Decimal:
        """Unmet quantity remaining after reserved and delivered supplies."""
        return (
            Decimal(self.required_quantity)
            - Decimal(self.reserved_quantity)
            - Decimal(self.delivered_quantity)
        )


class TimeSlot(Base):
    """Zone arrival window regulating concurrent vehicle congestion."""

    __tablename__ = "time_slot"
    __table_args__ = (
        CheckConstraint("starts_at < ends_at", name="valid_time_window"),
        CheckConstraint("max_vehicles > 0", name="positive_max_vehicles"),
        CheckConstraint(
            "assigned_vehicles >= 0 AND assigned_vehicles <= max_vehicles",
            name="assigned_within_max_vehicles",
        ),
        CheckConstraint("version >= 1", name="positive_version"),
        Index("ix_slot_zone", "zone_id", "starts_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    zone_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("aid_zone.id", ondelete="RESTRICT"), nullable=False
    )
    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    ends_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    max_vehicles: Mapped[int] = mapped_column(Integer, nullable=False)
    assigned_vehicles: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )

    zone: Mapped[AidZone] = relationship(back_populates="time_slots")

    @property
    def has_capacity(self) -> bool:
        return self.assigned_vehicles < self.max_vehicles


class Vehicle(Base):
    """Registered disaster relief transport vehicle."""

    __tablename__ = "vehicle"
    __table_args__ = (
        CheckConstraint(
            _in_clause("vehicle_type", VEHICLE_TYPES), name="valid_vehicle_type"
        ),
        CheckConstraint("capacity_kg > 0", name="positive_capacity_kg"),
        CheckConstraint("capacity_m3 > 0", name="positive_capacity_m3"),
        Index("ix_vehicle_carrier_id", "carrier_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("user_account.id", ondelete="RESTRICT"), nullable=False
    )
    license_plate: Mapped[str] = mapped_column(
        String(32), nullable=False, unique=True
    )
    vehicle_type: Mapped[str] = mapped_column(String(32), nullable=False)
    capacity_kg: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    capacity_m3: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("15.00"),
        server_default=text("15.00"),
    )

    carrier: Mapped[UserAccount] = relationship(back_populates="vehicles")


class Shipment(Base):
    """Dispatch order / aid convoy shipment assigned to a carrier and vehicle."""

    __tablename__ = "shipment"
    __table_args__ = (
        CheckConstraint(_in_clause("status", SHIPMENT_STATUSES), name="valid_status"),
        Index("ix_shipment_zone", "target_zone_id", "status"),
        Index("ix_shipment_carrier_id", "carrier_id"),
        Index("ix_shipment_vehicle_id", "vehicle_id"),
        Index("ix_shipment_time_slot_id", "time_slot_id"),
        Index("ix_shipment_source_warehouse_id", "source_warehouse_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("user_account.id", ondelete="RESTRICT"), nullable=False
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("vehicle.id", ondelete="RESTRICT"), nullable=False
    )
    target_zone_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("aid_zone.id", ondelete="RESTRICT"), nullable=False
    )
    time_slot_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("time_slot.id", ondelete="RESTRICT"), nullable=False
    )
    source_warehouse_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("warehouse.id", ondelete="RESTRICT"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ASSIGNED", server_default="ASSIGNED"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    items: Mapped[list[ShipmentItem]] = relationship(
        back_populates="shipment",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ShipmentItem(Base):
    """Line item linking a Shipment to an AidNeed."""

    __tablename__ = "shipment_item"
    __table_args__ = (
        CheckConstraint("pledged_quantity > 0", name="positive_pledged_quantity"),
        CheckConstraint(
            "actual_delivered_quantity IS NULL OR actual_delivered_quantity >= 0",
            name="non_negative_actual_delivered",
        ),
        Index("ix_shipment_item_shipment_id", "shipment_id"),
        Index("ix_shipment_item_aid_need_id", "aid_need_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("shipment.id", ondelete="CASCADE"), nullable=False
    )
    aid_need_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("aid_need.id", ondelete="RESTRICT"), nullable=False
    )
    pledged_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )
    actual_delivered_quantity: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(14, 2), nullable=True
    )

    shipment: Mapped[Shipment] = relationship(back_populates="items")
    reservations: Mapped[list[StockReservation]] = relationship(
        back_populates="shipment_item", passive_deletes=True
    )


class StockReservation(Base):
    """Transactional soft-lock reserving warehouse stock for a shipment item."""

    __tablename__ = "stock_reservation"
    __table_args__ = (
        CheckConstraint(
            _in_clause("status", RESERVATION_STATUSES), name="valid_status"
        ),
        CheckConstraint("quantity > 0", name="positive_quantity"),
        Index("ix_stock_reservation_stock_item_id", "stock_item_id"),
        Index("ix_stock_reservation_shipment_item_id", "shipment_item_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    stock_item_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("stock_item.id", ondelete="RESTRICT"), nullable=False
    )
    shipment_item_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("shipment_item.id", ondelete="RESTRICT"), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    stock_item: Mapped[StockItem] = relationship(back_populates="reservations")
    shipment_item: Mapped[ShipmentItem] = relationship(back_populates="reservations")


class HandoverProof(Base):
    """Cryptographic or plate-code proof of last-mile delivery handover."""

    __tablename__ = "handover_proof"
    __table_args__ = (
        CheckConstraint(
            _in_clause("proof_method", PROOF_METHODS), name="valid_proof_method"
        ),
        Index("ix_handover_proof_shipment_id", "shipment_id"),
        Index("ix_handover_proof_verifier_user_id", "verifier_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    shipment_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("shipment.id", ondelete="RESTRICT"), nullable=False
    )
    verifier_user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("user_account.id", ondelete="RESTRICT"), nullable=False
    )
    proof_method: Mapped[str] = mapped_column(String(24), nullable=False)
    proof_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    server_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )


class AuditEntry(Base):
    """Append-only tamper-evident audit log (REQ-FR-404).

    UPDATE and DELETE operations are strictly prohibited both at the ORM
    event-listener layer and via PostgreSQL triggers (``integrity.sql``).
    """

    __tablename__ = "audit_entry"
    __table_args__ = (
        Index("ix_audit_entity", "entity_type", "entity_id", "occurred_at"),
        Index("ix_audit_entry_actor_id", "actor_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    actor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(), ForeignKey("user_account.id", ondelete="SET NULL"), nullable=True
    )
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(GUID(), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)


class IdempotencyRecord(Base):
    """Replay deduplication ledger for offline/retried client mutations."""

    __tablename__ = "idempotency_record"
    __table_args__ = (
        UniqueConstraint(
            "actor_scope",
            "http_method",
            "path",
            "idempotency_key",
            name="ux_idempotency_request",
        ),
        Index("ix_idempotency_record_expires_at", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    actor_scope: Mapped[str] = mapped_column(String(128), nullable=False)
    http_method: Mapped[str] = mapped_column(String(12), nullable=False)
    path: Mapped[str] = mapped_column(String(256), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    result: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


# Sprint 3 Action Plan semantic aliases for cross-module compatibility
InventoryItem = StockItem
DispatchOrder = Shipment
