"""Shared pytest fixtures for AFLOS database integrity, seed, and concurrency tests."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.seeds import seed_database
from app.db.session import create_db_engine, create_session_factory, init_db


@pytest.fixture()
def db_engine() -> Iterator[Engine]:
    """Fresh in-memory SQLite engine with FK enforcement and all tables created."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(db_engine: Engine) -> Iterator[Session]:
    """Fresh SQLAlchemy session bound to an empty in-memory database."""
    factory = create_session_factory(db_engine)
    with factory() as session:
        yield session


@pytest.fixture()
def seeded_session(db_engine: Engine) -> Iterator[Session]:
    """Fresh SQLAlchemy session pre-populated with Sprint 3 MVP seed data."""
    factory = create_session_factory(db_engine)
    with factory() as session:
        seed_database(session)
        yield session


@pytest.fixture()
def file_session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """File-backed WAL SQLite session factory for multi-threaded concurrency tests."""
    db_file = tmp_path / "aflos_concurrency.db"
    engine = create_db_engine(f"sqlite:///{db_file}")
    init_db(engine)
    factory = create_session_factory(engine)
    yield factory
    engine.dispose()
