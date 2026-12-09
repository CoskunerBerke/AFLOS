"""Initial AFLOS PostgreSQL/PostGIS schema and integrity triggers.

Revision ID: 0001
Revises:
Create Date: 2026-12-08 22:10:00.000000+00:00

Creates all 16 Sprint 2 UML/ERD & Sprint 3 MVP domain tables with full
PostgreSQL/PostGIS parity:
  - Native UUID (GUID) and JSONB (JSONType) columns on PostgreSQL, portable
    CHAR(36)/JSON fallback on SQLite.
  - Explicit ON DELETE referential integrity policies (RESTRICT/CASCADE/SET NULL).
  - Domain CHECK, UNIQUE, server_default, and FK/query B-Tree indexes.
  - PostGIS extension + WGS-84 (SRID 4326) GiST spatial indexes on aid_zone,
    warehouse, and aid_request (NFR-PE-03).
  - PostgreSQL engine-level integrity triggers and PL/pgSQL row-locking
    functions matching backend/app/db/integrity.sql.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.models.base import GUID, JSONType

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _has_postgis_available() -> bool:
    """Return True when running offline PG SQL or when PostGIS is installed."""
    ctx = op.get_context()
    if ctx.dialect.name != "postgresql":
        return False
    if ctx.as_sql:
        return True
    bind = op.get_bind()
    available = bind.execute(
        sa.text(
            "SELECT 1 FROM pg_available_extensions WHERE name = 'postgis' LIMIT 1"
        )
    ).scalar()
    return bool(available)


def _apply_postgresql_integrity_objects() -> None:
    """Install append-only audit, state-machine triggers, and FOR UPDATE helpers."""
    op.execute(
        """
        CREATE OR REPLACE FUNCTION aflos_prevent_audit_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION
                'audit_entry is append-only; % operation is prohibited (REQ-FR-404)',
                TG_OP
                USING ERRCODE = '42501';
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute("DROP TRIGGER IF EXISTS trg_audit_entry_immutable ON audit_entry")
    op.execute(
        """
        CREATE TRIGGER trg_audit_entry_immutable
            BEFORE UPDATE OR DELETE ON audit_entry
            FOR EACH ROW
            EXECUTE FUNCTION aflos_prevent_audit_mutation()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION aflos_guard_aid_request_state()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.lifecycle_state = OLD.lifecycle_state THEN
                RETURN NEW;
            END IF;

            IF (OLD.lifecycle_state = 'PENDING'    AND NEW.lifecycle_state IN ('VERIFIED', 'REJECTED'))
            OR (OLD.lifecycle_state = 'VERIFIED'   AND NEW.lifecycle_state IN ('DISPATCHED', 'REJECTED', 'ARCHIVED'))
            OR (OLD.lifecycle_state = 'DISPATCHED' AND NEW.lifecycle_state IN ('DELIVERED', 'VERIFIED'))
            OR (OLD.lifecycle_state = 'DELIVERED'  AND NEW.lifecycle_state IN ('ARCHIVED'))
            OR (OLD.lifecycle_state = 'REJECTED'   AND NEW.lifecycle_state IN ('ARCHIVED'))
            THEN
                RETURN NEW;
            END IF;

            RAISE EXCEPTION 'Illegal aid_request lifecycle transition: % -> %',
                OLD.lifecycle_state, NEW.lifecycle_state
                USING ERRCODE = '23514';
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute("DROP TRIGGER IF EXISTS trg_aid_request_state_guard ON aid_request")
    op.execute(
        """
        CREATE TRIGGER trg_aid_request_state_guard
            BEFORE UPDATE OF lifecycle_state ON aid_request
            FOR EACH ROW
            EXECUTE FUNCTION aflos_guard_aid_request_state()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION aflos_guard_shipment_status()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.status = OLD.status THEN
                RETURN NEW;
            END IF;

            IF (OLD.status = 'ASSIGNED'   AND NEW.status IN ('CONFIRMED', 'IN_TRANSIT', 'EN_ROUTE', 'CANCELLED'))
            OR (OLD.status = 'CONFIRMED'  AND NEW.status IN ('IN_TRANSIT', 'EN_ROUTE', 'CANCELLED', 'NO_SHOW'))
            OR (OLD.status = 'IN_TRANSIT' AND NEW.status IN ('DELIVERED', 'CANCELLED'))
            OR (OLD.status = 'EN_ROUTE'   AND NEW.status IN ('DELIVERED', 'CANCELLED'))
            THEN
                RETURN NEW;
            END IF;

            RAISE EXCEPTION 'Illegal shipment status transition: % -> %',
                OLD.status, NEW.status
                USING ERRCODE = '23514';
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute("DROP TRIGGER IF EXISTS trg_shipment_status_guard ON shipment")
    op.execute(
        """
        CREATE TRIGGER trg_shipment_status_guard
            BEFORE UPDATE OF status ON shipment
            FOR EACH ROW
            EXECUTE FUNCTION aflos_guard_shipment_status()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION aflos_reserve_warehouse_capacity(
            p_warehouse_id UUID,
            p_delta_m3 NUMERIC(14, 2)
        )
        RETURNS TABLE (
            warehouse_id UUID,
            used_capacity_m3 NUMERIC(14, 2),
            max_capacity_m3 NUMERIC(14, 2),
            version INTEGER
        ) AS $$
        DECLARE
            v_used NUMERIC(14, 2);
            v_max  NUMERIC(14, 2);
        BEGIN
            IF p_delta_m3 <= 0 THEN
                RAISE EXCEPTION 'delta_m3 must be positive, got %', p_delta_m3
                    USING ERRCODE = '22023';
            END IF;

            SELECT w.used_capacity_m3, w.max_capacity_m3
              INTO v_used, v_max
              FROM warehouse w
             WHERE w.id = p_warehouse_id
               FOR UPDATE;

            IF NOT FOUND THEN
                RAISE EXCEPTION 'Warehouse % not found', p_warehouse_id
                    USING ERRCODE = 'P0002';
            END IF;

            IF v_used + p_delta_m3 > v_max THEN
                RAISE EXCEPTION 'Warehouse capacity exceeded: % + % > % m3',
                    v_used, p_delta_m3, v_max
                    USING ERRCODE = '23514';
            END IF;

            RETURN QUERY
            UPDATE warehouse w
               SET used_capacity_m3 = w.used_capacity_m3 + p_delta_m3,
                   version = w.version + 1
             WHERE w.id = p_warehouse_id
            RETURNING w.id, w.used_capacity_m3, w.max_capacity_m3, w.version;
        END;
        $$ LANGUAGE plpgsql
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION aflos_reserve_stock_item(
            p_stock_item_id UUID,
            p_quantity NUMERIC(14, 2)
        )
        RETURNS TABLE (
            stock_item_id UUID,
            on_hand_quantity NUMERIC(14, 2),
            reserved_quantity NUMERIC(14, 2),
            version INTEGER
        ) AS $$
        DECLARE
            v_on_hand  NUMERIC(14, 2);
            v_reserved NUMERIC(14, 2);
        BEGIN
            IF p_quantity <= 0 THEN
                RAISE EXCEPTION 'quantity must be positive, got %', p_quantity
                    USING ERRCODE = '22023';
            END IF;

            SELECT s.on_hand_quantity, s.reserved_quantity
              INTO v_on_hand, v_reserved
              FROM stock_item s
             WHERE s.id = p_stock_item_id
               FOR UPDATE;

            IF NOT FOUND THEN
                RAISE EXCEPTION 'StockItem % not found', p_stock_item_id
                    USING ERRCODE = 'P0002';
            END IF;

            IF v_reserved + p_quantity > v_on_hand THEN
                RAISE EXCEPTION 'Insufficient stock: reserved % + requested % > on_hand %',
                    v_reserved, p_quantity, v_on_hand
                    USING ERRCODE = '23514';
            END IF;

            RETURN QUERY
            UPDATE stock_item s
               SET reserved_quantity = s.reserved_quantity + p_quantity,
                   version = s.version + 1
             WHERE s.id = p_stock_item_id
            RETURNING s.id, s.on_hand_quantity, s.reserved_quantity, s.version;
        END;
        $$ LANGUAGE plpgsql
        """
    )


def _drop_postgresql_integrity_objects() -> None:
    """Remove AFLOS PostgreSQL triggers and PL/pgSQL helper functions."""
    op.execute("DROP TRIGGER IF EXISTS trg_shipment_status_guard ON shipment")
    op.execute("DROP TRIGGER IF EXISTS trg_aid_request_state_guard ON aid_request")
    op.execute("DROP TRIGGER IF EXISTS trg_audit_entry_immutable ON audit_entry")
    op.execute(
        "DROP FUNCTION IF EXISTS aflos_reserve_stock_item(UUID, NUMERIC(14, 2))"
    )
    op.execute(
        "DROP FUNCTION IF EXISTS aflos_reserve_warehouse_capacity(UUID, NUMERIC(14, 2))"
    )
    op.execute("DROP FUNCTION IF EXISTS aflos_guard_shipment_status()")
    op.execute("DROP FUNCTION IF EXISTS aflos_guard_aid_request_state()")
    op.execute("DROP FUNCTION IF EXISTS aflos_prevent_audit_mutation()")


def upgrade() -> None:
    ctx = op.get_context()
    is_postgresql = ctx.dialect.name == "postgresql"
    use_postgis = _has_postgis_available()

    if use_postgis:
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    # 1. user_account
    op.create_table(
        "user_account",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=160), nullable=True),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('REPORTER', 'CARRIER', 'FIELD_STAFF', "
            "'WAREHOUSE_STAFF', 'COORDINATOR', 'ADMIN')",
            name=op.f("ck_user_account_valid_role"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_account")),
        sa.UniqueConstraint("email", name=op.f("uq_user_account_email")),
    )

    # 2. aid_zone
    op.create_table(
        "aid_zone",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column("disaster_type", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            sa.String(length=24),
            server_default="ACTIVE",
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'DEACTIVATED')",
            name=op.f("ck_aid_zone_valid_status"),
        ),
        sa.CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name=op.f("ck_aid_zone_valid_latitude"),
        ),
        sa.CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name=op.f("ck_aid_zone_valid_longitude"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_aid_zone")),
        sa.UniqueConstraint("name", name=op.f("uq_aid_zone_name")),
    )

    # 3. warehouse
    op.create_table(
        "warehouse",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("zone_id", GUID(), nullable=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column(
            "tier",
            sa.String(length=32),
            server_default="REGIONAL_HUB",
            nullable=False,
        ),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column(
            "max_capacity_m3", sa.Numeric(precision=14, scale=2), nullable=False
        ),
        sa.Column(
            "used_capacity_m3",
            sa.Numeric(precision=14, scale=2),
            server_default=sa.text("0.00"),
            nullable=False,
        ),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tier IN ('CENTRAL_HUB', 'REGIONAL_HUB', 'STAGING_GROUND', 'FIELD_DEPOT')",
            name=op.f("ck_warehouse_valid_tier"),
        ),
        sa.CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name=op.f("ck_warehouse_valid_latitude"),
        ),
        sa.CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name=op.f("ck_warehouse_valid_longitude"),
        ),
        sa.CheckConstraint(
            "max_capacity_m3 > 0",
            name=op.f("ck_warehouse_positive_max_capacity"),
        ),
        sa.CheckConstraint(
            "used_capacity_m3 >= 0",
            name=op.f("ck_warehouse_non_negative_used_capacity"),
        ),
        sa.CheckConstraint(
            "used_capacity_m3 <= max_capacity_m3",
            name=op.f("ck_warehouse_used_within_max_capacity"),
        ),
        sa.CheckConstraint(
            "version >= 1",
            name=op.f("ck_warehouse_positive_version"),
        ),
        sa.ForeignKeyConstraint(
            ["zone_id"],
            ["aid_zone.id"],
            name=op.f("fk_warehouse_zone_id_aid_zone"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_warehouse")),
        sa.UniqueConstraint("name", name=op.f("uq_warehouse_name")),
    )
    op.create_index("ix_warehouse_zone_id", "warehouse", ["zone_id"], unique=False)

    # 4. stock_item
    op.create_table(
        "stock_item",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("warehouse_id", GUID(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("item_name", sa.String(length=160), nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column(
            "on_hand_quantity", sa.Numeric(precision=14, scale=2), nullable=False
        ),
        sa.Column(
            "reserved_quantity",
            sa.Numeric(precision=14, scale=2),
            server_default=sa.text("0.00"),
            nullable=False,
        ),
        sa.Column(
            "unit_volume_m3",
            sa.Numeric(precision=10, scale=4),
            server_default=sa.text("0.0500"),
            nullable=False,
        ),
        sa.Column("barcode", sa.String(length=64), nullable=True),
        sa.Column("lot_number", sa.String(length=64), nullable=True),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('MEDICAL', 'SEARCH_AND_RESCUE', 'SHELTER', "
            "'WATER', 'FOOD', 'HYGIENE', 'POWER_HEATING')",
            name=op.f("ck_stock_item_valid_category"),
        ),
        sa.CheckConstraint(
            "on_hand_quantity >= 0",
            name=op.f("ck_stock_item_non_negative_on_hand"),
        ),
        sa.CheckConstraint(
            "reserved_quantity >= 0",
            name=op.f("ck_stock_item_non_negative_reserved"),
        ),
        sa.CheckConstraint(
            "reserved_quantity <= on_hand_quantity",
            name=op.f("ck_stock_item_reserved_within_on_hand"),
        ),
        sa.CheckConstraint(
            "unit_volume_m3 > 0",
            name=op.f("ck_stock_item_positive_unit_volume"),
        ),
        sa.CheckConstraint(
            "version >= 1",
            name=op.f("ck_stock_item_positive_version"),
        ),
        sa.ForeignKeyConstraint(
            ["warehouse_id"],
            ["warehouse.id"],
            name=op.f("fk_stock_item_warehouse_id_warehouse"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_item")),
    )
    op.create_index("ix_stock_warehouse", "stock_item", ["warehouse_id"], unique=False)
    op.create_index(
        "ix_stock_item_category", "stock_item", ["category"], unique=False
    )

    # 5. aid_request
    op.create_table(
        "aid_request",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("reporter_id", GUID(), nullable=True),
        sa.Column("zone_id", GUID(), nullable=True),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "affected_people",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column(
            "has_infants",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "has_elderly",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "has_injured",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "review_status",
            sa.String(length=32),
            server_default="PENDING_VERIFICATION",
            nullable=False,
        ),
        sa.Column(
            "lifecycle_state",
            sa.String(length=24),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column("contact_phone_encrypted", sa.LargeBinary(), nullable=True),
        sa.Column("urgency_score", sa.Numeric(precision=3, scale=1), nullable=True),
        sa.Column("tracking_token_hash", sa.String(length=128), nullable=True),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "review_status IN ('PENDING_VERIFICATION', 'VERIFIED', 'REJECTED')",
            name=op.f("ck_aid_request_valid_review_status"),
        ),
        sa.CheckConstraint(
            "lifecycle_state IN ('PENDING', 'VERIFIED', 'DISPATCHED', "
            "'DELIVERED', 'ARCHIVED', 'REJECTED')",
            name=op.f("ck_aid_request_valid_lifecycle_state"),
        ),
        sa.CheckConstraint(
            "category IN ('MEDICAL', 'SEARCH_AND_RESCUE', 'SHELTER', "
            "'WATER', 'FOOD', 'HYGIENE', 'POWER_HEATING')",
            name=op.f("ck_aid_request_valid_category"),
        ),
        sa.CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name=op.f("ck_aid_request_valid_latitude"),
        ),
        sa.CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name=op.f("ck_aid_request_valid_longitude"),
        ),
        sa.CheckConstraint(
            "affected_people >= 1",
            name=op.f("ck_aid_request_positive_affected_people"),
        ),
        sa.CheckConstraint(
            "urgency_score IS NULL OR (urgency_score BETWEEN 1.0 AND 10.0)",
            name=op.f("ck_aid_request_valid_urgency_score"),
        ),
        sa.ForeignKeyConstraint(
            ["reporter_id"],
            ["user_account.id"],
            name=op.f("fk_aid_request_reporter_id_user_account"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["zone_id"],
            ["aid_zone.id"],
            name=op.f("fk_aid_request_zone_id_aid_zone"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_aid_request")),
        sa.UniqueConstraint(
            "tracking_token_hash",
            name=op.f("uq_aid_request_tracking_token_hash"),
        ),
    )
    op.create_index(
        "ix_request_review_zone",
        "aid_request",
        ["zone_id", "review_status"],
        unique=False,
    )
    op.create_index(
        "ix_request_state", "aid_request", ["lifecycle_state"], unique=False
    )
    op.create_index(
        "ix_aid_request_reporter_id", "aid_request", ["reporter_id"], unique=False
    )
    op.create_index(
        "ix_aid_request_category_submitted",
        "aid_request",
        ["category", "submitted_at"],
        unique=False,
    )

    # 6. aid_request_line
    op.create_table(
        "aid_request_line",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("request_id", GUID(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("item_name", sa.String(length=160), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "category IN ('MEDICAL', 'SEARCH_AND_RESCUE', 'SHELTER', "
            "'WATER', 'FOOD', 'HYGIENE', 'POWER_HEATING')",
            name=op.f("ck_aid_request_line_valid_category"),
        ),
        sa.CheckConstraint(
            "quantity > 0",
            name=op.f("ck_aid_request_line_positive_quantity"),
        ),
        sa.ForeignKeyConstraint(
            ["request_id"],
            ["aid_request.id"],
            name=op.f("fk_aid_request_line_request_id_aid_request"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_aid_request_line")),
    )
    op.create_index(
        "ix_aid_request_line_request_id",
        "aid_request_line",
        ["request_id"],
        unique=False,
    )

    # 7. triage_score
    op.create_table(
        "triage_score",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("request_id", GUID(), nullable=False),
        sa.Column("priority_score", sa.Integer(), nullable=False),
        sa.Column("urgency_score", sa.Numeric(precision=3, scale=1), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "priority_score BETWEEN 0 AND 100",
            name=op.f("ck_triage_score_valid_priority_score"),
        ),
        sa.CheckConstraint(
            "urgency_score BETWEEN 1.0 AND 10.0",
            name=op.f("ck_triage_score_valid_urgency_score"),
        ),
        sa.ForeignKeyConstraint(
            ["request_id"],
            ["aid_request.id"],
            name=op.f("fk_triage_score_request_id_aid_request"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_triage_score")),
        sa.UniqueConstraint("request_id", name=op.f("uq_triage_score_request_id")),
    )
    op.create_index(
        "ix_triage_score_priority", "triage_score", ["priority_score"], unique=False
    )

    # 8. aid_need
    op.create_table(
        "aid_need",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("zone_id", GUID(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("item_name", sa.String(length=160), nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column(
            "required_quantity", sa.Numeric(precision=14, scale=2), nullable=False
        ),
        sa.Column(
            "reserved_quantity",
            sa.Numeric(precision=14, scale=2),
            server_default=sa.text("0.00"),
            nullable=False,
        ),
        sa.Column(
            "delivered_quantity",
            sa.Numeric(precision=14, scale=2),
            server_default=sa.text("0.00"),
            nullable=False,
        ),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('MEDICAL', 'SEARCH_AND_RESCUE', 'SHELTER', "
            "'WATER', 'FOOD', 'HYGIENE', 'POWER_HEATING')",
            name=op.f("ck_aid_need_valid_category"),
        ),
        sa.CheckConstraint(
            "required_quantity >= 0",
            name=op.f("ck_aid_need_non_negative_required"),
        ),
        sa.CheckConstraint(
            "reserved_quantity >= 0",
            name=op.f("ck_aid_need_non_negative_reserved"),
        ),
        sa.CheckConstraint(
            "delivered_quantity >= 0",
            name=op.f("ck_aid_need_non_negative_delivered"),
        ),
        sa.CheckConstraint(
            "reserved_quantity + delivered_quantity <= required_quantity",
            name=op.f("ck_aid_need_allocated_within_required"),
        ),
        sa.CheckConstraint(
            "version >= 1",
            name=op.f("ck_aid_need_positive_version"),
        ),
        sa.ForeignKeyConstraint(
            ["zone_id"],
            ["aid_zone.id"],
            name=op.f("fk_aid_need_zone_id_aid_zone"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_aid_need")),
    )
    op.create_index("ix_aid_need_zone_id", "aid_need", ["zone_id"], unique=False)

    # 9. time_slot
    op.create_table(
        "time_slot",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("zone_id", GUID(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("max_vehicles", sa.Integer(), nullable=False),
        sa.Column(
            "assigned_vehicles",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "starts_at < ends_at",
            name=op.f("ck_time_slot_valid_time_window"),
        ),
        sa.CheckConstraint(
            "max_vehicles > 0",
            name=op.f("ck_time_slot_positive_max_vehicles"),
        ),
        sa.CheckConstraint(
            "assigned_vehicles >= 0 AND assigned_vehicles <= max_vehicles",
            name=op.f("ck_time_slot_assigned_within_max_vehicles"),
        ),
        sa.CheckConstraint(
            "version >= 1",
            name=op.f("ck_time_slot_positive_version"),
        ),
        sa.ForeignKeyConstraint(
            ["zone_id"],
            ["aid_zone.id"],
            name=op.f("fk_time_slot_zone_id_aid_zone"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_time_slot")),
    )
    op.create_index(
        "ix_slot_zone", "time_slot", ["zone_id", "starts_at"], unique=False
    )

    # 10. vehicle
    op.create_table(
        "vehicle",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("carrier_id", GUID(), nullable=False),
        sa.Column("license_plate", sa.String(length=32), nullable=False),
        sa.Column("vehicle_type", sa.String(length=32), nullable=False),
        sa.Column("capacity_kg", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column(
            "capacity_m3",
            sa.Numeric(precision=10, scale=2),
            server_default=sa.text("15.00"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "vehicle_type IN ('PICKUP', 'VAN', 'RIGID_TRUCK', 'ARTICULATED_LORRY')",
            name=op.f("ck_vehicle_valid_vehicle_type"),
        ),
        sa.CheckConstraint(
            "capacity_kg > 0",
            name=op.f("ck_vehicle_positive_capacity_kg"),
        ),
        sa.CheckConstraint(
            "capacity_m3 > 0",
            name=op.f("ck_vehicle_positive_capacity_m3"),
        ),
        sa.ForeignKeyConstraint(
            ["carrier_id"],
            ["user_account.id"],
            name=op.f("fk_vehicle_carrier_id_user_account"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehicle")),
        sa.UniqueConstraint("license_plate", name=op.f("uq_vehicle_license_plate")),
    )
    op.create_index("ix_vehicle_carrier_id", "vehicle", ["carrier_id"], unique=False)

    # 11. shipment
    op.create_table(
        "shipment",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("carrier_id", GUID(), nullable=False),
        sa.Column("vehicle_id", GUID(), nullable=False),
        sa.Column("target_zone_id", GUID(), nullable=False),
        sa.Column("time_slot_id", GUID(), nullable=False),
        sa.Column("source_warehouse_id", GUID(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=24),
            server_default="ASSIGNED",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('ASSIGNED', 'CONFIRMED', 'IN_TRANSIT', "
            "'EN_ROUTE', 'DELIVERED', 'CANCELLED', 'NO_SHOW')",
            name=op.f("ck_shipment_valid_status"),
        ),
        sa.ForeignKeyConstraint(
            ["carrier_id"],
            ["user_account.id"],
            name=op.f("fk_shipment_carrier_id_user_account"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_warehouse_id"],
            ["warehouse.id"],
            name=op.f("fk_shipment_source_warehouse_id_warehouse"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_zone_id"],
            ["aid_zone.id"],
            name=op.f("fk_shipment_target_zone_id_aid_zone"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["time_slot_id"],
            ["time_slot.id"],
            name=op.f("fk_shipment_time_slot_id_time_slot"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["vehicle.id"],
            name=op.f("fk_shipment_vehicle_id_vehicle"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shipment")),
    )
    op.create_index(
        "ix_shipment_zone", "shipment", ["target_zone_id", "status"], unique=False
    )
    op.create_index(
        "ix_shipment_carrier_id", "shipment", ["carrier_id"], unique=False
    )
    op.create_index(
        "ix_shipment_vehicle_id", "shipment", ["vehicle_id"], unique=False
    )
    op.create_index(
        "ix_shipment_time_slot_id", "shipment", ["time_slot_id"], unique=False
    )
    op.create_index(
        "ix_shipment_source_warehouse_id",
        "shipment",
        ["source_warehouse_id"],
        unique=False,
    )

    # 12. shipment_item
    op.create_table(
        "shipment_item",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("shipment_id", GUID(), nullable=False),
        sa.Column("aid_need_id", GUID(), nullable=False),
        sa.Column(
            "pledged_quantity", sa.Numeric(precision=14, scale=2), nullable=False
        ),
        sa.Column(
            "actual_delivered_quantity",
            sa.Numeric(precision=14, scale=2),
            nullable=True,
        ),
        sa.CheckConstraint(
            "pledged_quantity > 0",
            name=op.f("ck_shipment_item_positive_pledged_quantity"),
        ),
        sa.CheckConstraint(
            "actual_delivered_quantity IS NULL OR actual_delivered_quantity >= 0",
            name=op.f("ck_shipment_item_non_negative_actual_delivered"),
        ),
        sa.ForeignKeyConstraint(
            ["aid_need_id"],
            ["aid_need.id"],
            name=op.f("fk_shipment_item_aid_need_id_aid_need"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipment.id"],
            name=op.f("fk_shipment_item_shipment_id_shipment"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shipment_item")),
    )
    op.create_index(
        "ix_shipment_item_shipment_id",
        "shipment_item",
        ["shipment_id"],
        unique=False,
    )
    op.create_index(
        "ix_shipment_item_aid_need_id",
        "shipment_item",
        ["aid_need_id"],
        unique=False,
    )

    # 13. stock_reservation
    op.create_table(
        "stock_reservation",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("stock_item_id", GUID(), nullable=False),
        sa.Column("shipment_item_id", GUID(), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="ACTIVE",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'RELEASED', 'CONSUMED')",
            name=op.f("ck_stock_reservation_valid_status"),
        ),
        sa.CheckConstraint(
            "quantity > 0",
            name=op.f("ck_stock_reservation_positive_quantity"),
        ),
        sa.ForeignKeyConstraint(
            ["shipment_item_id"],
            ["shipment_item.id"],
            name=op.f("fk_stock_reservation_shipment_item_id_shipment_item"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["stock_item_id"],
            ["stock_item.id"],
            name=op.f("fk_stock_reservation_stock_item_id_stock_item"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_reservation")),
    )
    op.create_index(
        "ix_stock_reservation_stock_item_id",
        "stock_reservation",
        ["stock_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_stock_reservation_shipment_item_id",
        "stock_reservation",
        ["shipment_item_id"],
        unique=False,
    )

    # 14. handover_proof
    op.create_table(
        "handover_proof",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("shipment_id", GUID(), nullable=False),
        sa.Column("verifier_user_id", GUID(), nullable=False),
        sa.Column("proof_method", sa.String(length=24), nullable=False),
        sa.Column("proof_hash", sa.String(length=256), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "server_verified",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "proof_method IN ('PLATE_CODE', 'SIGNED_QR')",
            name=op.f("ck_handover_proof_valid_proof_method"),
        ),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipment.id"],
            name=op.f("fk_handover_proof_shipment_id_shipment"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["verifier_user_id"],
            ["user_account.id"],
            name=op.f("fk_handover_proof_verifier_user_id_user_account"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_handover_proof")),
    )
    op.create_index(
        "ix_handover_proof_shipment_id",
        "handover_proof",
        ["shipment_id"],
        unique=False,
    )
    op.create_index(
        "ix_handover_proof_verifier_user_id",
        "handover_proof",
        ["verifier_user_id"],
        unique=False,
    )

    # 15. audit_entry
    op.create_table(
        "audit_entry",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("actor_id", GUID(), nullable=True),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", GUID(), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("payload", JSONType, nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["user_account.id"],
            name=op.f("fk_audit_entry_actor_id_user_account"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_entry")),
    )
    op.create_index(
        "ix_audit_entity",
        "audit_entry",
        ["entity_type", "entity_id", "occurred_at"],
        unique=False,
    )
    op.create_index(
        "ix_audit_entry_actor_id", "audit_entry", ["actor_id"], unique=False
    )

    # 16. idempotency_record
    op.create_table(
        "idempotency_record",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("actor_scope", sa.String(length=128), nullable=False),
        sa.Column("http_method", sa.String(length=12), nullable=False),
        sa.Column("path", sa.String(length=256), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("payload_hash", sa.String(length=128), nullable=False),
        sa.Column("result", JSONType, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_idempotency_record")),
        sa.UniqueConstraint(
            "actor_scope",
            "http_method",
            "path",
            "idempotency_key",
            name="ux_idempotency_request",
        ),
    )
    op.create_index(
        "ix_idempotency_record_expires_at",
        "idempotency_record",
        ["expires_at"],
        unique=False,
    )

    # PostGIS WGS-84 (SRID 4326) GiST spatial indexes (NFR-PE-03)
    if use_postgis:
        op.execute(
            """
            CREATE INDEX ix_aid_zone_location_gist
            ON aid_zone
            USING GIST (
                ST_SetSRID(
                    ST_MakePoint(longitude::double precision, latitude::double precision),
                    4326
                )
            )
            """
        )
        op.execute(
            """
            CREATE INDEX ix_warehouse_location_gist
            ON warehouse
            USING GIST (
                ST_SetSRID(
                    ST_MakePoint(longitude::double precision, latitude::double precision),
                    4326
                )
            )
            """
        )
        op.execute(
            """
            CREATE INDEX ix_aid_request_location_gist
            ON aid_request
            USING GIST (
                ST_SetSRID(
                    ST_MakePoint(longitude::double precision, latitude::double precision),
                    4326
                )
            )
            """
        )

    # PostgreSQL engine-level integrity triggers and row-locking helpers
    if is_postgresql:
        _apply_postgresql_integrity_objects()


def downgrade() -> None:
    ctx = op.get_context()
    is_postgresql = ctx.dialect.name == "postgresql"

    if is_postgresql:
        _drop_postgresql_integrity_objects()
        op.execute("DROP INDEX IF EXISTS ix_aid_request_location_gist")
        op.execute("DROP INDEX IF EXISTS ix_warehouse_location_gist")
        op.execute("DROP INDEX IF EXISTS ix_aid_zone_location_gist")

    op.drop_index(
        "ix_idempotency_record_expires_at", table_name="idempotency_record"
    )
    op.drop_table("idempotency_record")

    op.drop_index("ix_audit_entry_actor_id", table_name="audit_entry")
    op.drop_index("ix_audit_entity", table_name="audit_entry")
    op.drop_table("audit_entry")

    op.drop_index("ix_handover_proof_verifier_user_id", table_name="handover_proof")
    op.drop_index("ix_handover_proof_shipment_id", table_name="handover_proof")
    op.drop_table("handover_proof")

    op.drop_index(
        "ix_stock_reservation_shipment_item_id", table_name="stock_reservation"
    )
    op.drop_index(
        "ix_stock_reservation_stock_item_id", table_name="stock_reservation"
    )
    op.drop_table("stock_reservation")

    op.drop_index("ix_shipment_item_aid_need_id", table_name="shipment_item")
    op.drop_index("ix_shipment_item_shipment_id", table_name="shipment_item")
    op.drop_table("shipment_item")

    op.drop_index("ix_shipment_source_warehouse_id", table_name="shipment")
    op.drop_index("ix_shipment_time_slot_id", table_name="shipment")
    op.drop_index("ix_shipment_vehicle_id", table_name="shipment")
    op.drop_index("ix_shipment_carrier_id", table_name="shipment")
    op.drop_index("ix_shipment_zone", table_name="shipment")
    op.drop_table("shipment")

    op.drop_index("ix_vehicle_carrier_id", table_name="vehicle")
    op.drop_table("vehicle")

    op.drop_index("ix_slot_zone", table_name="time_slot")
    op.drop_table("time_slot")

    op.drop_index("ix_aid_need_zone_id", table_name="aid_need")
    op.drop_table("aid_need")

    op.drop_index("ix_triage_score_priority", table_name="triage_score")
    op.drop_table("triage_score")

    op.drop_index("ix_aid_request_line_request_id", table_name="aid_request_line")
    op.drop_table("aid_request_line")

    op.drop_index("ix_aid_request_category_submitted", table_name="aid_request")
    op.drop_index("ix_aid_request_reporter_id", table_name="aid_request")
    op.drop_index("ix_request_state", table_name="aid_request")
    op.drop_index("ix_request_review_zone", table_name="aid_request")
    op.drop_table("aid_request")

    op.drop_index("ix_stock_item_category", table_name="stock_item")
    op.drop_index("ix_stock_warehouse", table_name="stock_item")
    op.drop_table("stock_item")

    op.drop_index("ix_warehouse_zone_id", table_name="warehouse")
    op.drop_table("warehouse")

    op.drop_table("aid_zone")
    op.drop_table("user_account")
