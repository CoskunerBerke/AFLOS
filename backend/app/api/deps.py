"""FastAPI dependencies for database sessions and optional/RBAC authentication."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any, Optional

from fastapi import Depends, Request
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.session import create_db_engine, create_session_factory, init_db
from app.models.entities import UserAccount

_default_engine: Optional[Engine] = None
_default_session_factory: Optional[sessionmaker[Session]] = None


def get_default_session_factory() -> sessionmaker[Session]:
    """Lazily initialize a fallback SQLAlchemy session factory if needed."""
    global _default_engine, _default_session_factory
    if _default_session_factory is None:
        _default_engine = create_db_engine()
        init_db(_default_engine)
        _default_session_factory = create_session_factory(_default_engine)
    return _default_session_factory


def get_db(request: Request) -> Iterator[Session]:
    """Yield a per-request SQLAlchemy Session from ``app.state.session_factory``."""
    session_factory: Optional[sessionmaker[Session]] = getattr(
        request.app.state, "session_factory", None
    )
    if session_factory is None:
        session_factory = get_default_session_factory()

    session: Session = session_factory()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


try:
    from fastapi.security import HTTPAuthorizationCredentials

    from app.core.security import (  # type: ignore[import-not-found]
        PermissionDeniedError,
        api_key_scheme,
        bearer_scheme,
        resolve_user_from_credentials,
    )

    def get_current_user(
        db: Session = Depends(get_db),
        bearer_creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
        api_key: Optional[str] = Depends(api_key_scheme),
    ) -> UserAccount:
        """Resolve and return the authenticated DB ``UserAccount``."""
        token = bearer_creds.credentials if bearer_creds is not None else None
        return resolve_user_from_credentials(db, token, api_key)

    def require_roles(*allowed_roles: str) -> Callable[..., UserAccount]:
        """Enforce that ``current_user.role`` belongs to ``allowed_roles``."""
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

    def get_optional_coordinator(
        request: Request,
        db: Session = Depends(get_db),
        bearer_creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
        api_key: Optional[str] = Depends(api_key_scheme),
    ) -> Optional[UserAccount]:
        """Validate Coordinator/Admin credentials when RBAC headers are supplied."""
        raw_auth = request.headers.get("Authorization")
        if bearer_creds is None and not api_key and not raw_auth:
            return None
        token = bearer_creds.credentials if bearer_creds is not None else raw_auth
        user = resolve_user_from_credentials(db, token, api_key)
        if user.role.upper() not in {"COORDINATOR", "ADMIN"}:
            raise PermissionDeniedError(
                f"Access denied for role '{user.role}'. "
                "Required roles: ['ADMIN', 'COORDINATOR']."
            )
        return user

except ModuleNotFoundError:  # Standalone mode before RBAC module is merged

    def get_current_user(  # type: ignore[misc]
        db: Session = Depends(get_db),
    ) -> Any:
        raise RuntimeError("app.core.security module is not installed.")

    def require_roles(*allowed_roles: str) -> Callable[..., Any]:
        def _noop() -> None:
            return None

        return _noop

    def get_optional_coordinator() -> Optional[UserAccount]:  # type: ignore[misc]
        """No-op optional coordinator guard before RBAC module is merged."""
        return None
