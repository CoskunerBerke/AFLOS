"""Automated tests for Alembic migrations & PostgreSQL/PostGIS schema parity (#50, #76)."""

from __future__ import annotations

import io
import os
import re
from contextlib import nullcontext
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from alembic.runtime.environment import EnvironmentContext
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.db.seeds import seed_database, seed_uuid
from app.db.session import create_db_engine, create_session_factory
from app.main import create_app
from app.models.base import GUID, Base, JSONType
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


def _normalize_sql_expr(expr: str) -> str:
    return re.sub(r"\s+", " ", expr.strip())


@pytest.mark.migration
def test_alembic_full_constraint_and_schema_parity_across_all_16_tables(
    tmp_path: Path,
) -> None:
    """Verify exact PK/FK/UNIQUE/CHECK/column/index parity across all 16 tables."""
    alembic_db = tmp_path / "alembic_full_parity.db"
    orm_db = tmp_path / "orm_full_parity.db"

    cfg = _make_alembic_config(f"sqlite:///{alembic_db}")
    command.upgrade(cfg, "head")

    eng_alembic = create_db_engine(f"sqlite:///{alembic_db}")
    eng_orm = create_db_engine(f"sqlite:///{orm_db}")
    try:
        Base.metadata.create_all(eng_orm)

        insp_a = inspect(eng_alembic)
        insp_o = inspect(eng_orm)

        alembic_tables = set(insp_a.get_table_names()) - {"alembic_version"}
        orm_tables = set(insp_o.get_table_names())
        assert alembic_tables == EXPECTED_DOMAIN_TABLES
        assert orm_tables == EXPECTED_DOMAIN_TABLES

        total_indexes = 0
        for table_name in sorted(EXPECTED_DOMAIN_TABLES):
            # Columns (name, SQL type, nullability, server_default)
            cols_a = [
                (c["name"], str(c["type"]), c["nullable"], str(c["default"]))
                for c in insp_a.get_columns(table_name)
            ]
            cols_o = [
                (c["name"], str(c["type"]), c["nullable"], str(c["default"]))
                for c in insp_o.get_columns(table_name)
            ]
            assert cols_a == cols_o, f"Column metadata mismatch on '{table_name}'"

            # Primary key name & columns
            assert insp_a.get_pk_constraint(table_name) == insp_o.get_pk_constraint(
                table_name
            ), f"PK mismatch on '{table_name}'"

            # Foreign keys (name, columns, referent, ON DELETE policy)
            fks_a = sorted(
                (
                    fk.get("name"),
                    tuple(fk["constrained_columns"]),
                    fk["referred_table"],
                    tuple(fk["referred_columns"]),
                    fk.get("options", {}).get("ondelete"),
                )
                for fk in insp_a.get_foreign_keys(table_name)
            )
            fks_o = sorted(
                (
                    fk.get("name"),
                    tuple(fk["constrained_columns"]),
                    fk["referred_table"],
                    tuple(fk["referred_columns"]),
                    fk.get("options", {}).get("ondelete"),
                )
                for fk in insp_o.get_foreign_keys(table_name)
            )
            assert fks_a == fks_o, f"FK mismatch on '{table_name}'"

            # Unique constraints (name, columns)
            uqs_a = sorted(
                (uq.get("name"), tuple(uq["column_names"]))
                for uq in insp_a.get_unique_constraints(table_name)
            )
            uqs_o = sorted(
                (uq.get("name"), tuple(uq["column_names"]))
                for uq in insp_o.get_unique_constraints(table_name)
            )
            assert uqs_a == uqs_o, f"UNIQUE mismatch on '{table_name}'"

            # Check constraints (name, normalized SQL expression)
            cks_a = sorted(
                (ck.get("name"), _normalize_sql_expr(ck["sqltext"]))
                for ck in insp_a.get_check_constraints(table_name)
            )
            cks_o = sorted(
                (ck.get("name"), _normalize_sql_expr(ck["sqltext"]))
                for ck in insp_o.get_check_constraints(table_name)
            )
            assert cks_a == cks_o, f"CHECK mismatch on '{table_name}'"

            # B-Tree indexes (name, columns, uniqueness)
            idxs_a = sorted(
                (idx["name"], tuple(idx["column_names"]), idx["unique"])
                for idx in insp_a.get_indexes(table_name)
            )
            idxs_o = sorted(
                (idx["name"], tuple(idx["column_names"]), idx["unique"])
                for idx in insp_o.get_indexes(table_name)
            )
            assert idxs_a == idxs_o, f"Index mismatch on '{table_name}'"
            total_indexes += len(idxs_a)

        assert total_indexes == 26
        assert total_indexes == sum(
            len(t.indexes) for t in Base.metadata.tables.values()
        )
    finally:
        eng_alembic.dispose()
        eng_orm.dispose()


@pytest.mark.migration
def test_alembic_0001_matches_integrity_sql_triggers_and_functions() -> None:
    """PostgreSQL triggers and PL/pgSQL functions in 0001 match integrity.sql 1:1."""
    integrity_sql = (BACKEND_DIR / "app" / "db" / "integrity.sql").read_text(
        encoding="utf-8"
    )
    mig_0001 = (
        BACKEND_DIR / "alembic" / "versions" / "0001_initial_aflos_schema.py"
    ).read_text(encoding="utf-8")

    func_pattern = re.compile(
        r"CREATE OR REPLACE FUNCTION (\w+)\((.*?)\)(.*?\$\$ LANGUAGE plpgsql)",
        flags=re.S,
    )
    trg_pattern = re.compile(r"CREATE TRIGGER (\w+)")

    sql_funcs = {
        m.group(1): _normalize_sql_expr(m.group(2) + m.group(3))
        for m in func_pattern.finditer(integrity_sql)
    }
    mig_funcs = {
        m.group(1): _normalize_sql_expr(m.group(2) + m.group(3))
        for m in func_pattern.finditer(mig_0001)
    }
    assert set(sql_funcs.keys()) == {
        "aflos_prevent_audit_mutation",
        "aflos_guard_aid_request_state",
        "aflos_guard_shipment_status",
        "aflos_reserve_warehouse_capacity",
        "aflos_reserve_stock_item",
    }
    assert mig_funcs == sql_funcs

    sql_triggers = sorted(trg_pattern.findall(integrity_sql))
    mig_triggers = sorted(trg_pattern.findall(mig_0001))
    assert sql_triggers == [
        "trg_aid_request_state_guard",
        "trg_audit_entry_immutable",
        "trg_shipment_status_guard",
    ]
    assert mig_triggers == sql_triggers


@pytest.mark.migration
@pytest.mark.api
def test_sprint4_endpoints_work_on_alembic_migrated_and_seeded_db(
    tmp_path: Path,
) -> None:
    """Sprint 4 endpoints (audit-logs, vehicles, time-slots) run cleanly on Alembic DB."""
    db_file = tmp_path / "alembic_sprint4_api.db"
    db_url = f"sqlite:///{db_file}"

    # Create schema exclusively via Alembic (never Base.metadata.create_all)
    cfg = _make_alembic_config(db_url)
    command.upgrade(cfg, "head")
    command.check(cfg)

    engine = create_db_engine(db_url)
    try:
        factory = create_session_factory(engine)
        with factory() as session:
            seed_database(session)

        app = create_app(session_factory=factory)
        with TestClient(app) as client:
            # 1. GET /api/v1/admin/audit-logs (ADMIN only, no-store)
            denied = client.get(
                "/api/v1/admin/audit-logs",
                headers={"X-API-Key": "aflos-key-coordinator"},
            )
            assert denied.status_code == 403

            audit_resp = client.get(
                "/api/v1/admin/audit-logs",
                headers={"X-API-Key": "aflos-key-admin"},
            )
            assert audit_resp.status_code == 200
            assert audit_resp.headers.get("cache-control") == "no-store"
            audit_body = audit_resp.json()
            assert audit_body["total"] >= 1
            assert any(
                item["action"] == "MVP_SEED_LOADED" for item in audit_body["items"]
            )

            # 2. GET /api/v1/vehicles & /api/v1/vehicles/{id}
            vehicles_resp = client.get(
                "/api/v1/vehicles",
                headers={"X-API-Key": "aflos-key-coordinator"},
            )
            assert vehicles_resp.status_code == 200
            vehicles_body = vehicles_resp.json()
            assert vehicles_body["total"] == 5
            first_vehicle_id = vehicles_body["items"][0]["id"]

            vehicle_detail = client.get(
                f"/api/v1/vehicles/{first_vehicle_id}",
                headers={"X-API-Key": "aflos-key-coordinator"},
            )
            assert vehicle_detail.status_code == 200
            assert vehicle_detail.json()["id"] == first_vehicle_id

            # 3. GET /api/v1/time-slots & /api/v1/time-slots/{id}
            slots_resp = client.get(
                "/api/v1/time-slots",
                headers={"X-API-Key": "aflos-key-coordinator"},
            )
            assert slots_resp.status_code == 200
            slots_body = slots_resp.json()
            assert slots_body["total"] >= 1
            first_slot_id = slots_body["items"][0]["id"]

            slot_detail = client.get(
                f"/api/v1/time-slots/{first_slot_id}",
                headers={"X-API-Key": "aflos-key-coordinator"},
            )
            assert slot_detail.status_code == 200
            assert slot_detail.json()["id"] == first_slot_id
            assert slot_detail.json()["zone_name"]

            # 4. Write mutation persists audit trail visible on /api/v1/admin/audit-logs
            wh_id = str(seed_uuid("wh:hatay"))
            reserve_resp = client.post(
                f"/api/v1/warehouses/{wh_id}/capacity/reserve",
                json={"volume_m3": "5.00", "reason": "ALEMBIC_PARITY_VERIFY"},
                headers={"X-API-Key": "aflos-key-warehouse"},
            )
            assert reserve_resp.status_code == 200

            audit_after = client.get(
                "/api/v1/admin/audit-logs",
                params={"action": "CAPACITY_RESERVED"},
                headers={"X-API-Key": "aflos-key-admin"},
            )
            assert audit_after.status_code == 200
            assert audit_after.json()["total"] >= 1
            assert any(
                item["payload"].get("reason") == "ALEMBIC_PARITY_VERIFY"
                for item in audit_after.json()["items"]
            )
    finally:
        engine.dispose()


@pytest.mark.migration
def test_alembic_env_postgis_filtering_render_item_and_search_path() -> None:
    """Verify env.py PostGIS search_path lock, schema/object filters, and render_item."""
    pg_url = "postgresql+psycopg2://aflos:aflos@localhost:5432/aflos"
    cfg = _make_alembic_config(pg_url)
    script = ScriptDirectory.from_config(cfg)

    def _run_env_with_dialect(dialect_name: str) -> tuple[dict[str, object], list[str]]:
        executed_sql: list[str] = []
        fake_conn = MagicMock()
        fake_conn.dialect = SimpleNamespace(name=dialect_name)
        fake_conn.execute.side_effect = lambda stmt, *args, **kwargs: executed_sql.append(
            str(stmt)
        )
        cfg.attributes["connection"] = fake_conn

        captured_kwargs: dict[str, object] = {}

        def _capture_configure(**kwargs: object) -> None:
            captured_kwargs.update(kwargs)

        with EnvironmentContext(cfg, script, fn=lambda rev, ctx: []):
            with (
                patch("alembic.context.configure", side_effect=_capture_configure),
                patch("alembic.context.begin_transaction", return_value=nullcontext()),
                patch("alembic.context.run_migrations"),
            ):
                script.run_env()
        return captured_kwargs, executed_sql

    # PostgreSQL online run: locks search_path to public and disables batch mode
    pg_kwargs, pg_sql = _run_env_with_dialect("postgresql")
    assert "SET LOCAL search_path TO public" in pg_sql
    assert pg_kwargs["render_as_batch"] is False
    assert pg_kwargs["compare_type"] is True
    assert pg_kwargs["compare_server_default"] is True

    include_name = pg_kwargs["include_name"]
    include_object = pg_kwargs["include_object"]
    render_item = pg_kwargs["render_item"]
    assert callable(include_name)
    assert callable(include_object)
    assert callable(render_item)

    # PostGIS schemas excluded; public schema retained
    for pg_schema in ("tiger", "tiger_data", "topology"):
        assert include_name(pg_schema, "schema", {}) is False
    assert include_name("public", "schema", {}) is True

    # PostGIS catalog tables excluded; domain tables retained
    for pg_table in (
        "spatial_ref_sys",
        "geometry_columns",
        "geography_columns",
        "raster_columns",
        "raster_overviews",
        "topology",
        "layer",
    ):
        assert include_object(None, pg_table, "table", True, None) is False
    assert include_object(None, "user_account", "table", True, None) is True

    # Reflected PostGIS expression GiST indexes excluded; standard B-Tree indexes kept
    for gist_idx in (
        "ix_aid_zone_location_gist",
        "ix_warehouse_location_gist",
        "ix_aid_request_location_gist",
    ):
        assert include_object(None, gist_idx, "index", True, None) is False
    assert include_object(None, "ix_warehouse_zone_id", "index", True, None) is True

    # Custom cross-dialect type rendering for autogenerate
    autogen_ctx = SimpleNamespace(imports=set())
    assert render_item("type", GUID(), autogen_ctx) == "GUID()"
    assert "from app.models.base import GUID" in autogen_ctx.imports
    assert render_item("type", JSONType, autogen_ctx) == "JSONType"
    assert "from app.models.base import JSONType" in autogen_ctx.imports
    assert render_item("type", sa.String(32), autogen_ctx) is False

    # SQLite online run: enables batch mode and does not emit PG SET LOCAL search_path
    sqlite_kwargs, sqlite_sql = _run_env_with_dialect("sqlite")
    assert sqlite_kwargs["render_as_batch"] is True
    assert sqlite_sql == []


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
