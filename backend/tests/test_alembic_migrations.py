"""Automated tests for Alembic migrations & PostgreSQL/PostGIS schema parity (#50)."""

from __future__ import annotations

import io
import os
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.db.seeds import seed_database, seed_uuid
from app.db.session import create_db_engine, create_session_factory
from app.models.base import Base
from app.models.entities import Warehouse

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI_PATH = BACKEND_DIR / "alembic.ini"

EXPECTED_DOMAIN_TABLES: frozenset[str] = frozenset(
    {
        "user_account",
        "aid_zone",
        "warehouse",
        "stock_item",
        "aid_request",
        "aid_request_line",
        "triage_score",
        "aid_need",
        "time_slot",
        "vehicle",
        "shipment",
        "shipment_item",
        "stock_reservation",
        "handover_proof",
        "audit_entry",
        "idempotency_record",
    }
)


def _make_alembic_config(
    database_url: str,
    *,
    output_buffer: io.StringIO | None = None,
) -> Config:
    """Build an Alembic Config pointing at backend/alembic.ini for a target URL."""
    cfg = Config(str(ALEMBIC_INI_PATH), stdout=output_buffer or io.StringIO())
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


@pytest.mark.migration
def test_alembic_upgrade_head_creates_all_uml_tables_with_zero_drift(
    tmp_path: Path,
) -> None:
    """Running `alembic upgrade head` creates all 16 UML/ERD tables with 0 drift."""
    db_file = tmp_path / "alembic_parity.db"
    db_url = f"sqlite:///{db_file}"
    cfg = _make_alembic_config(db_url)

    command.upgrade(cfg, "head")

    engine = create_db_engine(db_url)
    try:
        inspector = inspect(engine)
        actual_tables = set(inspector.get_table_names())
        assert EXPECTED_DOMAIN_TABLES.issubset(actual_tables)
        assert "alembic_version" in actual_tables
        assert set(Base.metadata.tables.keys()) == EXPECTED_DOMAIN_TABLES

        # Verify column-level and index-level parity against Base.metadata
        for table_name, model_table in Base.metadata.tables.items():
            actual_cols = {col["name"] for col in inspector.get_columns(table_name)}
            expected_cols = {col.name for col in model_table.columns}
            assert actual_cols == expected_cols, (
                f"Column mismatch on table '{table_name}': "
                f"missing={expected_cols - actual_cols}, extra={actual_cols - expected_cols}"
            )

            actual_indexes = {idx["name"] for idx in inspector.get_indexes(table_name)}
            expected_indexes = {idx.name for idx in model_table.indexes}
            assert expected_indexes.issubset(actual_indexes), (
                f"Missing indexes on '{table_name}': "
                f"{expected_indexes - actual_indexes}"
            )

        # Alembic's built-in drift check must detect zero unmigrated ORM changes
        command.check(cfg)
    finally:
        engine.dispose()


@pytest.mark.migration
def test_alembic_downgrade_base_and_reupgrade_roundtrip(tmp_path: Path) -> None:
    """Migration must cleanly downgrade to base and re-upgrade to head."""
    db_file = tmp_path / "alembic_roundtrip.db"
    db_url = f"sqlite:///{db_file}"
    cfg = _make_alembic_config(db_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")

    engine = create_db_engine(db_url)
    try:
        remaining = set(inspect(engine).get_table_names()) - {"alembic_version"}
        assert remaining == set()
    finally:
        engine.dispose()

    # Re-apply from empty schema
    command.upgrade(cfg, "head")
    engine = create_db_engine(db_url)
    try:
        recreated = set(inspect(engine).get_table_names())
        assert EXPECTED_DOMAIN_TABLES.issubset(recreated)
    finally:
        engine.dispose()


@pytest.mark.migration
def test_seed_database_and_warehouse_tier_check_on_migrated_db(tmp_path: Path) -> None:
    """Seed loader and CHECK constraints work cleanly on an Alembic-migrated DB."""
    db_file = tmp_path / "alembic_seeded.db"
    db_url = f"sqlite:///{db_file}"
    cfg = _make_alembic_config(db_url)

    command.upgrade(cfg, "head")

    engine = create_db_engine(db_url)
    try:
        factory = create_session_factory(engine)
        with factory() as session:
            summary = seed_database(session)
            assert summary.warehouses == 5
            assert summary.aid_requests == 20
            assert summary.vehicles == 5
            assert summary.aid_needs == 10
            assert summary.stock_items == 15
            assert summary.triage_scores == 20

            # Audited Warehouse.tier CHECK constraint rejects invalid tiers
            bad_warehouse = Warehouse(
                name="Invalid Tier Hub",
                tier="UNKNOWN_TIER",
                latitude=Decimal("36.200000"),
                longitude=Decimal("36.160000"),
                max_capacity_m3=Decimal("100.00"),
                used_capacity_m3=Decimal("0.00"),
            )
            session.add(bad_warehouse)
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
    finally:
        engine.dispose()


@pytest.mark.migration
def test_alembic_offline_postgresql_postgis_sql_ddl() -> None:
    """Offline PostgreSQL DDL emits UUID, JSONB, PostGIS GiST indexes, and triggers."""
    pg_url = "postgresql+psycopg2://aflos:aflos@localhost:5432/aflos"

    up_buf = io.StringIO()
    up_cfg = _make_alembic_config(pg_url, output_buffer=up_buf)
    command.upgrade(up_cfg, "head", sql=True)
    upgrade_sql = up_buf.getvalue()

    assert "CREATE EXTENSION IF NOT EXISTS postgis;" in upgrade_sql
    assert "UUID NOT NULL" in upgrade_sql
    assert "JSONB NOT NULL" in upgrade_sql
    assert "TIMESTAMP WITH TIME ZONE" in upgrade_sql
    assert "BYTEA" in upgrade_sql
    assert "ON DELETE RESTRICT" in upgrade_sql
    assert "ON DELETE CASCADE" in upgrade_sql
    assert "ON DELETE SET NULL" in upgrade_sql
    assert "ck_warehouse_valid_tier" in upgrade_sql

    for table_name in EXPECTED_DOMAIN_TABLES:
        assert f"CREATE TABLE {table_name}" in upgrade_sql

    # PostGIS WGS-84 (SRID 4326) GiST spatial indexes
    assert "ix_aid_zone_location_gist" in upgrade_sql
    assert "ix_warehouse_location_gist" in upgrade_sql
    assert "ix_aid_request_location_gist" in upgrade_sql
    assert "USING GIST" in upgrade_sql
    assert "ST_SetSRID" in upgrade_sql
    assert "ST_MakePoint" in upgrade_sql

    # PostgreSQL integrity triggers and PL/pgSQL row-locking functions
    assert "trg_audit_entry_immutable" in upgrade_sql
    assert "trg_aid_request_state_guard" in upgrade_sql
    assert "trg_shipment_status_guard" in upgrade_sql
    assert "aflos_reserve_warehouse_capacity" in upgrade_sql
    assert "aflos_reserve_stock_item" in upgrade_sql

    # Offline downgrade DDL emits clean DROP statements
    down_buf = io.StringIO()
    down_cfg = _make_alembic_config(pg_url, output_buffer=down_buf)
    command.downgrade(down_cfg, "head:base", sql=True)
    downgrade_sql = down_buf.getvalue()

    assert "DROP TRIGGER IF EXISTS trg_audit_entry_immutable" in downgrade_sql
    assert "DROP INDEX IF EXISTS ix_aid_request_location_gist" in downgrade_sql
    for table_name in EXPECTED_DOMAIN_TABLES:
        assert f"DROP TABLE {table_name}" in downgrade_sql


@pytest.mark.migration
@pytest.mark.skipif(
    not os.getenv("AFLOS_TEST_POSTGRES_URL"),
    reason="Set AFLOS_TEST_POSTGRES_URL to execute live PostgreSQL/PostGIS tests.",
)
def test_live_postgresql_postgis_upgrade_check_seed_and_triggers() -> None:
    """Verify full Alembic upgrade, PostGIS GiST query, and PG triggers live."""
    pg_url = os.environ["AFLOS_TEST_POSTGRES_URL"]
    cfg = _make_alembic_config(pg_url)

    # Start from a clean base, upgrade to head, and assert zero schema drift
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.check(cfg)

    engine = create_db_engine(pg_url)
    try:
        with engine.connect() as conn:
            postgis_ver = conn.execute(text("SELECT PostGIS_Version()")).scalar_one()
            assert postgis_ver

        factory = create_session_factory(engine)
        with factory() as session:
            summary = seed_database(session)
            assert summary.warehouses == 5
            assert summary.aid_requests == 20

            # PostGIS spatial radius query (50km around Hatay Antakya)
            nearby_count = session.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM aid_request
                    WHERE ST_DWithin(
                        ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)::geography,
                        ST_SetSRID(ST_MakePoint(36.1613, 36.2023), 4326)::geography,
                        50000
                    )
                    """
                )
            ).scalar_one()
            assert nearby_count >= 1

            # Database-level trigger blocks raw SQL UPDATE on audit_entry
            with pytest.raises(ProgrammingError):
                session.execute(
                    text("UPDATE audit_entry SET action = 'TAMPERED' WHERE id = :id"),
                    {"id": seed_uuid("audit:seed-bootstrap")},
                )
            session.rollback()

            # Database-level trigger blocks illegal PENDING -> DELIVERED jump
            with pytest.raises(IntegrityError):
                session.execute(
                    text(
                        "UPDATE aid_request SET lifecycle_state = 'DELIVERED' WHERE id = :id"
                    ),
                    {"id": seed_uuid("req:4")},
                )
            session.rollback()

        # Verify clean downgrade + re-upgrade roundtrip on live PostgreSQL
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")
        command.check(cfg)
    finally:
        engine.dispose()
