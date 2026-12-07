"""Authentication endpoints (Bearer JWT token issuance & current user)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import authenticate_user, create_access_token
from app.models.entities import UserAccount
from app.schemas.auth import CurrentUserResponse, TokenRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])


@router.post("/token", response_model=TokenResponse)
def login_for_access_token(
    payload: TokenRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate a UserAccount and issue a signed Bearer JWT."""
    user = authenticate_user(db, payload.email, payload.password)
    access_token, expires_in = create_access_token(user)
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
        user=CurrentUserResponse.model_validate(user),
    )


@router.get("/me", response_model=CurrentUserResponse)
def read_current_user(
    current_user: UserAccount = Depends(get_current_user),
) -> CurrentUserResponse:
    """Return the profile and RBAC role of the currently authenticated user."""
    return CurrentUserResponse.model_validate(current_user)
