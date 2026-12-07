"""FastAPI dependencies for database sessions, authentication, and RBAC."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Optional

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.security import (
    PermissionDeniedError,
    api_key_scheme,
    bearer_scheme,
    resolve_user_from_credentials,
)
from app.models.entities import UserAccount


def get_db(request: Request) -> Iterator[Session]:
    """Yield a per-request SQLAlchemy Session from ``app.state.session_factory``."""
    session_factory = request.app.state.session_factory
    session: Session = session_factory()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_current_user(
    db: Session = Depends(get_db),
    bearer_creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    api_key: Optional[str] = Depends(api_key_scheme),
) -> UserAccount:
    """Resolve and return the authenticated DB ``UserAccount``."""
    token = bearer_creds.credentials if bearer_creds is not None else None
    return resolve_user_from_credentials(db, token, api_key)


def require_roles(*allowed_roles: str) -> Callable[..., UserAccount]:
    """Build a FastAPI dependency enforcing that ``current_user.role`` is allowed."""
    allowed_set = frozenset(role.upper() for role in allowed_roles)

    def _role_guard(
        current_user: UserAccount = Depends(get_current_user),
    ) -> UserAccount:
        if current_user.role.upper() not in allowed_set:
            raise PermissionDeniedError(
                f"Access denied for role '{current_user.role}'. "
                f"Required roles: {sorted(allowed_set)}."
            )
        return current_user

    return _role_guard
