"""FastAPI dependency injection providers for SQLAlchemy database sessions."""

from __future__ import annotations

from collections.abc import Generator
from typing import Optional

from fastapi import Request
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.session import create_db_engine, create_session_factory, init_db

_default_engine: Optional[Engine] = None
_default_session_factory: Optional[sessionmaker[Session]] = None


def get_default_session_factory() -> sessionmaker[Session]:
    """Lazily initialize the process-level SQLAlchemy session factory."""
    global _default_engine, _default_session_factory
    if _default_session_factory is None:
        _default_engine = create_db_engine()
        init_db(_default_engine)
        _default_session_factory = create_session_factory(_default_engine)
    return _default_session_factory


def get_db(request: Request) -> Generator[Session, None, None]:
    """Yield a request-scoped SQLAlchemy session and ensure cleanup."""
    factory: Optional[sessionmaker[Session]] = getattr(
        request.app.state, "session_factory", None
    )
    if factory is None:
        factory = get_default_session_factory()

    session = factory()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
