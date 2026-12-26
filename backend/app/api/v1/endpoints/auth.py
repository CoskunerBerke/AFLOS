"""Authentication endpoints (Citizen registration, Bearer JWT issuance & current user)."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.api.errors import APIError
from app.core.security import (
    authenticate_user,
    create_access_token,
    hash_password,
    hash_tc_kimlik_no,
    validate_tc_kimlik_no,
)
from app.models.entities import AuditEntry, UserAccount, utcnow
from app.schemas.auth import (
    CitizenRegisterRequest,
    CurrentUserResponse,
    TokenRequest,
    TokenResponse,
)
from app.schemas.common import ErrorEnvelope

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 6


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a verified citizen account with local T.C. Kimlik validation",
    responses={
        400: {
            "model": ErrorEnvelope,
            "description": "Invalid T.C. Kimlik checksum, email format, or weak password.",
        },
        409: {
            "model": ErrorEnvelope,
            "description": "Email address or T.C. Kimlik No is already registered.",
        },
    },
)
def register_citizen_account(
    payload: CitizenRegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Persist a verified citizen ``UserAccount`` (role=REPORTER) and issue a JWT."""
    cleaned_name = " ".join(payload.full_name.split())
    if len(cleaned_name) < 2:
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="ERR_INVALID_FULL_NAME",
            message="Ad Soyad en az 2 karakter olmalıdır.",
        )

    if not validate_tc_kimlik_no(payload.tc_kimlik_no):
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="ERR_INVALID_TC_KIMLIK_NO",
            message=(
                "Geçersiz T.C. Kimlik Numarası formatı. "
                "11 haneli doğrulama kuralına uygun bir numara giriniz."
            ),
        )

    cleaned_email = payload.email.strip().lower()
    if not _EMAIL_PATTERN.match(cleaned_email):
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="ERR_INVALID_EMAIL",
            message="Geçerli bir e-posta adresi giriniz.",
        )

    if len(payload.password.strip()) < MIN_PASSWORD_LENGTH:
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="ERR_WEAK_PASSWORD",
            message="Parola en az 6 karakter olmalıdır.",
        )

    existing_email = db.scalar(
        select(UserAccount.id).where(func.lower(UserAccount.email) == cleaned_email)
    )
    if existing_email is not None:
        raise APIError(
            status_code=status.HTTP_409_CONFLICT,
            code="ERR_EMAIL_ALREADY_REGISTERED",
            message="Bu e-posta adresi ile kayıtlı bir hesap zaten mevcut.",
        )

    tc_digest = hash_tc_kimlik_no(payload.tc_kimlik_no)
    existing_tc = db.scalar(
        select(UserAccount.id).where(UserAccount.tc_kimlik_hash == tc_digest)
    )
    if existing_tc is not None:
        raise APIError(
            status_code=status.HTTP_409_CONFLICT,
            code="ERR_TC_KIMLIK_ALREADY_REGISTERED",
            message="Bu T.C. Kimlik Numarası ile kayıtlı bir hesap zaten mevcut.",
        )

    cleaned_phone = payload.phone.strip() if payload.phone else ""
    encrypted_phone = (
        f"enc:{cleaned_phone}".encode("utf-8") if cleaned_phone else None
    )

    now = utcnow()
    new_user = UserAccount(
        full_name=cleaned_name,
        email=cleaned_email,
        role="REPORTER",
        password_hash=hash_password(payload.password),
        tc_kimlik_hash=tc_digest,
        contact_phone_encrypted=encrypted_phone,
        created_at=now,
    )
    db.add(new_user)
    db.flush()

    db.add(
        AuditEntry(
            actor_id=new_user.id,
            entity_type="UserAccount",
            entity_id=new_user.id,
            action="CITIZEN_REGISTERED",
            occurred_at=now,
            payload={
                "email": cleaned_email,
                "role": "REPORTER",
                "tc_algorithm_verified": True,
                "has_contact_phone": encrypted_phone is not None,
            },
        )
    )

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise APIError(
            status_code=status.HTTP_409_CONFLICT,
            code="ERR_ACCOUNT_ALREADY_EXISTS",
            message="Bu e-posta veya T.C. Kimlik Numarası ile kayıtlı hesap mevcut.",
        ) from exc

    db.refresh(new_user)
    access_token, expires_in = create_access_token(new_user)
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
        user=CurrentUserResponse.model_validate(new_user),
    )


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
