"""Database engine, session factory, and transactional helpers for AFLOS."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.integrity import register_integrity_listeners
from app.models.base import Base

DEFAULT_DATABASE_URL = "sqlite:///./aflos_dev.db"
VERCEL_DEFAULT_DATABASE_URL = "sqlite:////tmp/aflos_dev.db"


def normalize_database_url(url: str) -> str:
    """Normalize PostgreSQL URLs to use the psycopg2 driver."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


def get_database_url() -> str:
    """Resolve database connection string from environment or fallback."""
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return normalize_database_url(env_url)
    default_url = (
        VERCEL_DEFAULT_DATABASE_URL if os.getenv("VERCEL") else DEFAULT_DATABASE_URL
    )
    return normalize_database_url(default_url)


def create_db_engine(
    database_url: str | None = None,
    *,
    echo: bool = False,
    **kwargs: Any,
) -> Engine:
    """Create a SQLAlchemy Engine with AFLOS integrity hooks registered."""
    url = normalize_database_url(database_url) if database_url else get_database_url()
    connect_args: dict[str, Any] = dict(kwargs.pop("connect_args", {}))
    if url.startswith("sqlite"):
        connect_args.setdefault("check_same_thread", False)
    else:
        kwargs.setdefault("pool_pre_ping", True)
    engine = create_engine(
        url,
        echo=echo,
        future=True,
        connect_args=connect_args,
        **kwargs,
    )
    register_integrity_listeners(engine)
    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Build a configured SQLAlchemy Session factory bound to ``engine``."""
    return sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )


def init_db(engine: Engine) -> None:
    """Create all ORM tables and constraints on the target database."""
    Base.metadata.create_all(bind=engine)


@contextmanager
def transactional_session(
    session_factory: sessionmaker[Session],
) -> Iterator[Session]:
    """Provide a transactional scope with automatic commit or rollback."""
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
