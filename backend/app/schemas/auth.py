"""Authentication and current-user schemas."""

from __future__ import annotations

import uuid
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TokenRequest(BaseModel):
    """Login request payload using seeded email and password."""

    email: str = Field(
        ..., min_length=3, max_length=160, examples=["coordinator@aflos.org"]
    )
    password: str = Field(
        ..., min_length=1, max_length=128, examples=["aflos-demo-2026"]
    )

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Email cannot be empty.")
        return cleaned

    @field_validator("password")
    @classmethod
    def _validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Password cannot be empty.")
        return value


class CurrentUserResponse(BaseModel):
    """Public profile of the authenticated UserAccount."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: Optional[str] = None
    role: str


class TokenResponse(BaseModel):
    """Bearer JWT response returned by POST /api/v1/auth/token."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: CurrentUserResponse
