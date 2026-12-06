"""Bearer JWT (HS256) and API-Key authentication & RBAC helpers for AFLOS.

Uses Python standard library primitives (hmac, hashlib, base64, json) so it
requires zero native crypto dependencies across Python 3.11+ and 3.14+.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from typing import Any

from fastapi.security import APIKeyHeader, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import UserAccount

DEFAULT_SECRET_KEY = "aflos-sprint3-dev-secret-key"
DEFAULT_DEMO_PASSWORD = "aflos-demo-2026"
DEFAULT_TOKEN_TTL_SECONDS = 86400

# Swagger UI security schemes (both appear under the "Authorize" button).
bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Bearer JWT obtained from POST /api/v1/auth/token",
)
api_key_scheme = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description=(
        "Demo API key mapped to seeded users "
        "(e.g., aflos-key-coordinator, aflos-key-carrier2, aflos-key-warehouse)"
    ),
)

# Maps development API keys to deterministic seeded accounts in app/db/seeds.py.
DEMO_API_KEYS: dict[str, str] = {
    "aflos-key-admin": "admin@aflos.org",
    "aflos-key-coordinator": "coordinator@aflos.org",
    "aflos-key-warehouse": "warehouse.hatay@aflos.org",
    "aflos-key-field": "field.hatay@aflos.org",
    "aflos-key-carrier1": "carrier1@aflos.org",
    "aflos-key-carrier2": "carrier2@aflos.org",
    "aflos-key-carrier4": "carrier4@aflos.org",
    "aflos-key-reporter": "reporter1@aflos.org",
}


class AuthenticationError(Exception):
    """Raised when credentials are missing, malformed, or invalid (HTTP 401)."""


class PermissionDeniedError(Exception):
    """Raised when an authenticated actor lacks role/ownership permission (HTTP 403)."""


def _get_secret_key() -> str:
    return os.getenv("AFLOS_SECRET_KEY", DEFAULT_SECRET_KEY)


def _get_demo_password() -> str:
    return os.getenv("AFLOS_DEMO_PASSWORD", DEFAULT_DEMO_PASSWORD)


def _get_token_ttl() -> int:
    raw = os.getenv("AFLOS_TOKEN_TTL_SECONDS", str(DEFAULT_TOKEN_TTL_SECONDS))
    try:
        return int(raw)
    except ValueError:
        return DEFAULT_TOKEN_TTL_SECONDS


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    try:
        return base64.urlsafe_b64decode(segment + padding)
    except Exception as exc:
        raise AuthenticationError("Malformed token encoding.") from exc


def create_access_token(
    user: UserAccount,
    *,
    expires_in: int | None = None,
) -> tuple[str, int]:
    """Build a signed HS256 JWT for ``user`` and return ``(token, ttl_seconds)``."""
    ttl = expires_in if expires_in is not None else _get_token_ttl()
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "full_name": user.full_name,
        "iat": now,
        "exp": now + ttl,
    }

    header_b64 = _b64url_encode(
        json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    payload_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signing_input = f"{header_b64}.{payload_b64}"
    signature = hmac.new(
        _get_secret_key().encode("utf-8"),
        signing_input.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{signing_input}.{_b64url_encode(signature)}", ttl


def decode_access_token(token: str) -> dict[str, Any]:
    """Verify HS256 JWT signature and expiration, returning the decoded claims."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise AuthenticationError("Invalid Bearer token format.")

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")

    expected_sig = hmac.new(
        _get_secret_key().encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    provided_sig = _b64url_decode(sig_b64)

    if not hmac.compare_digest(expected_sig, provided_sig):
        raise AuthenticationError("Invalid Bearer token signature.")

    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise AuthenticationError("Malformed Bearer token JSON.") from exc

    if not isinstance(header, dict) or header.get("alg") != "HS256":
        raise AuthenticationError("Unsupported JWT algorithm.")
    if not isinstance(payload, dict) or "sub" not in payload or "exp" not in payload:
        raise AuthenticationError("Bearer token missing required claims.")

    try:
        exp = float(payload["exp"])
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("Invalid token expiration claim.") from exc

    if time.time() >= exp:
        raise AuthenticationError("Bearer token has expired.")

    return payload


def authenticate_user(session: Session, email: str, password: str) -> UserAccount:
    """Authenticate a seeded/registered UserAccount by email and password."""
    normalized_email = email.strip().lower()
    user = session.execute(
        select(UserAccount).where(func.lower(UserAccount.email) == normalized_email)
    ).scalar_one_or_none()

    expected_pw = _get_demo_password().encode("utf-8")
    provided_pw = password.encode("utf-8")
    password_ok = hmac.compare_digest(provided_pw, expected_pw)

    if user is None or not password_ok:
        raise AuthenticationError("Invalid credentials.")
    return user


def resolve_user_from_credentials(
    session: Session,
    bearer_token: str | None,
    api_key: str | None,
) -> UserAccount:
    """Resolve the active DB ``UserAccount`` from either Bearer JWT or X-API-Key."""
    if bearer_token:
        claims = decode_access_token(bearer_token)
        try:
            user_id = uuid.UUID(str(claims["sub"]))
        except ValueError as exc:
            raise AuthenticationError("Invalid subject UUID in token.") from exc
        user = session.get(UserAccount, user_id)
        if user is None:
            raise AuthenticationError("User account no longer exists.")
        return user

    if api_key:
        mapped_email = DEMO_API_KEYS.get(api_key.strip())
        if not mapped_email:
            raise AuthenticationError("Invalid API key.")
        user = session.execute(
            select(UserAccount).where(
                func.lower(UserAccount.email) == mapped_email.lower()
            )
        ).scalar_one_or_none()
        if user is None:
            raise AuthenticationError("API key account not found in database.")
        return user

    raise AuthenticationError("Authentication credentials were not provided.")
