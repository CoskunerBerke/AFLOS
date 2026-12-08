"""Alembic migration environment for AFLOS (PostgreSQL + PostGIS & SQLite).

Links Alembic directly to ``app.models.base.Base.metadata`` (all 16 UML/ERD
domain models), resolves ``DATABASE_URL`` via ``app.db.session``, excludes
PostGIS system catalog tables from autogenerate diffs, and renders custom
cross-dialect types (``GUID``, ``JSONType``) cleanly.
"""

from __future__ import annotations

from logging.config import fileConfig
from typing import Any

from alembic import context
from sqlalchemy import JSON, engine_from_config, pool, text
from sqlalchemy.engine import Connection

# Ensure all ORM entities are imported so Base.metadata is fully populated.
import app.models.entities  # noqa: F401
from app.db.session import get_database_url, normalize_database_url
from app.models.base import GUID, Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# PostGIS / extension catalog objects that must never be dropped by autogenerate.
POSTGIS_SYSTEM_TABLES: frozenset[str] = frozenset(
    {
        "spatial_ref_sys",
        "geometry_columns",
        "geography_columns",
        "raster_columns",
        "raster_overviews",
        "topology",
        "layer",
    }
)
POSTGIS_SYSTEM_SCHEMAS: frozenset[str] = frozenset(
    {
        "tiger",
        "tiger_data",
        "topology",
    }
)
# PostgreSQL/PostGIS expression GiST indexes managed explicitly in migrations.
POSTGIS_EXPRESSION_INDEXES: frozenset[str] = frozenset(
    {
        "ix_aid_zone_location_gist",
        "ix_warehouse_location_gist",
        "ix_aid_request_location_gist",
    }
)


def _resolve_database_url() -> str:
    """Resolve target SQLAlchemy URL with -x override -> ini -> DATABASE_URL."""
    x_args = context.get_x_argument(as_dictionary=True)
    if x_args.get("sqlalchemy.url"):
        return normalize_database_url(x_args["sqlalchemy.url"])

    configured_url = (config.get_main_option("sqlalchemy.url") or "").strip()
    if configured_url:
        return normalize_database_url(configured_url)

    return get_database_url()


def include_name(
    name: str | None,
    type_: str,
    parent_names: dict[str, Any],
) -> bool:
    """Exclude PostGIS extension schemas from Alembic reflection."""
    if type_ == "schema" and name in POSTGIS_SYSTEM_SCHEMAS:
        return False
    return True


def include_object(
    obj: Any,
    name: str | None,
    type_: str,
    reflected: bool,
    compare_to: Any,
) -> bool:
    """Exclude PostGIS system tables and managed GiST expression indexes."""
    if type_ == "table" and name in POSTGIS_SYSTEM_TABLES:
        return False
    if type_ == "index" and reflected and name in POSTGIS_EXPRESSION_INDEXES:
        return False
    return True


def render_item(
    type_: str,
    obj: Any,
    autogen_context: Any,
) -> str | bool:
    """Render AFLOS custom cross-dialect column types portably in migrations."""
    if type_ == "type" and isinstance(obj, GUID):
        autogen_context.imports.add("from app.models.base import GUID")
        return "GUID()"
    if type_ == "type" and isinstance(obj, JSON) and getattr(obj, "_variant_mapping", None):
        if "postgresql" in obj._variant_mapping:
            autogen_context.imports.add("from app.models.base import JSONType")
            return "JSONType"
    return False


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (emits raw SQL without a live DB)."""
    url = _resolve_database_url()
    is_sqlite = url.startswith("sqlite")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        output_buffer=config.stdout,
        include_name=include_name,
        include_object=include_object,
        render_item=render_item,
        compare_type=True,
        compare_server_default=True,
        render_as_batch=is_sqlite,
    )

    with context.begin_transaction():
        context.run_migrations()


def _configure_and_run(connection: Connection) -> None:
    """Configure Alembic context on an active DB connection and run migrations."""
    is_sqlite = connection.dialect.name == "sqlite"
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_name=include_name,
        include_object=include_object,
        render_item=render_item,
        compare_type=True,
        compare_server_default=True,
        render_as_batch=is_sqlite,
    )

    with context.begin_transaction():
        if connection.dialect.name == "postgresql":
            # Keep reflection scoped to `public` so PostGIS's bundled `tiger`
            # geocoder schema tables are not treated as unmanaged app tables.
            connection.execute(text("SET LOCAL search_path TO public"))
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode against a live SQLAlchemy engine."""
    existing_connection: Connection | None = config.attributes.get("connection")
    if existing_connection is not None:
        _configure_and_run(existing_connection)
        return

    url = _resolve_database_url()
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = url

    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    try:
        with connectable.connect() as connection:
            _configure_and_run(connection)
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
