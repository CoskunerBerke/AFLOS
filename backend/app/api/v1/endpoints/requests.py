"""Aid Request Intake, Triage Listing, Review & Tracking API routes (US-01, US-02).

Endpoints:
- ``POST /api/v1/requests``: Submit citizen/field aid request, validate geo bounds,
  auto-match nearest active AidZone, compute deterministic TriageScore, issue a
  unique tracking code (``AFLOS-TRK-XXXXXXXX``), record AuditEntry, and support
  ``Idempotency-Key`` replay deduplication.
- ``GET /api/v1/requests``: List requests ordered by ``priority_score DESC`` with
  filtering by category, lifecycle state, review status, and zone.
- ``PATCH /api/v1/requests/{request_id}/review``: Coordinator triage verification
  or rejection (``PENDING -> VERIFIED | REJECTED``) enforcing ORM state guards.
- ``GET /api/v1/requests/track/{tracking_code}``: KVKK-compliant citizen status
  tracking via SHA-256 token lookup (compatible with seeded ``AFLOS-TRK-0001..0020``).
- ``GET /api/v1/requests/{request_id}``: Retrieve single request detail with triage
  breakdown and itemized supply lines.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import string
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional

from fastapi import APIRouter, Depends, Header, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_db, get_optional_coordinator
from app.api.errors import APIError
from app.db.integrity import InvalidStateTransitionError
from app.models.entities import (
    AID_CATEGORIES,
    AID_REQUEST_STATES,
    REVIEW_STATUSES,
    AidRequest,
    AidRequestLine,
    AidZone,
    AuditEntry,
    IdempotencyRecord,
    TriageScore,
    UserAccount,
    utcnow,
)
from app.schemas.common import ErrorEnvelope
from app.schemas.requests import (
    AidRequestCreatedReceipt,
    AidRequestCreateInput,
    AidRequestDetailOut,
    AidRequestLineOut,
    AidRequestListOut,
    AidRequestReviewInput,
    AidRequestTrackingOut,
    DuplicateClusterHintOut,
    TriageSummaryOut,
)
from app.services.triage import TriageService, haversine_meters, priority_to_band

router = APIRouter(prefix="/requests", tags=["Aid Requests & Triage (US-01, US-02)"])

# Türkiye operational bounding box (US-01 Gherkin AC: ERR_GEO_OUT_OF_BOUNDS)
TR_LAT_MIN, TR_LAT_MAX = 35.80, 42.20
TR_LON_MIN, TR_LON_MAX = 25.60, 44.90
AUTO_ZONE_MAX_DISTANCE_METERS = 150_000.0  # 150 km radius for automatic zone matching

DEFAULT_CATEGORY_ITEMS: dict[str, tuple[str, str]] = {
    "MEDICAL": ("Acil Travma ve İlk Yardım Kiti", "kutu"),
    "SEARCH_AND_RESCUE": ("Arama Kurtarma Ekip Desteği", "ekip"),
    "SHELTER": ("Kışlık Afet Çadırı", "adet"),
    "WATER": ("İçme Suyu Paketi", "paket"),
    "FOOD": ("Hazır Gıda Kumanya Paketi", "koli"),
    "HYGIENE": ("Temel Hijyen Seti", "paket"),
    "POWER_HEATING": ("Taşınabilir Isıtıcı / Güç Desteği", "adet"),
}

_TRACKING_ALPHABET = string.ascii_uppercase + string.digits
_CACHE_NO_STORE = "no-store"


def _ensure_utc(dt: datetime) -> datetime:
    """Ensure SQLite naive timestamps carry explicit UTC tzinfo for RFC 3339 output."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _strict_turkey_bounds_enabled() -> bool:
    return os.getenv("AFLOS_STRICT_TR_BOUNDS", "true").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def _validate_geo_bounds(latitude: float, longitude: float) -> None:
    if not _strict_turkey_bounds_enabled():
        return
    out_of_lat = not (TR_LAT_MIN <= latitude <= TR_LAT_MAX)
    out_of_lon = not (TR_LON_MIN <= longitude <= TR_LON_MAX)
    if out_of_lat or out_of_lon:
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="ERR_GEO_OUT_OF_BOUNDS",
            message=(
                "Coordinates fall outside Türkiye operational boundaries "
                f"(lat {TR_LAT_MIN}..{TR_LAT_MAX}, lon {TR_LON_MIN}..{TR_LON_MAX})."
            ),
            details={"latitude": latitude, "longitude": longitude},
        )


def _hash_tracking_code(tracking_code: str) -> str:
    normalized = tracking_code.strip().upper()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _generate_unique_tracking_code(session: Session) -> tuple[str, str]:
    """Generate a collision-free ``AFLOS-TRK-XXXXXXXX`` code and its SHA-256 digest."""
    for _ in range(10):
        suffix = "".join(secrets.choice(_TRACKING_ALPHABET) for _ in range(8))
        code = f"AFLOS-TRK-{suffix}"
        digest = _hash_tracking_code(code)
        exists = session.scalar(
            select(AidRequest.id).where(AidRequest.tracking_token_hash == digest)
        )
        if exists is None:
            return code, digest
    raise RuntimeError("Unable to generate unique tracking code after 10 attempts.")


def _quantize_kvkk_coord(coord: float | Decimal) -> float:
    """Quantize coordinate to 0.005 degree step (~500m) for KVKK public privacy."""
    val = float(coord)
    return round(round(val / 0.005) * 0.005, 4)


def _get_active_zone_or_404(session: Session, zone_id: uuid.UUID) -> AidZone:
    zone = session.get(AidZone, zone_id)
    if zone is None or zone.status != "ACTIVE":
        raise APIError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ERR_ZONE_NOT_FOUND",
            message="Specified aid zone does not exist or is inactive.",
            details={"zone_id": str(zone_id)},
        )
    return zone


def _resolve_zone_id(
    session: Session,
    explicit_zone_id: Optional[uuid.UUID],
    latitude: float,
    longitude: float,
) -> Optional[uuid.UUID]:
    if explicit_zone_id is not None:
        return _get_active_zone_or_404(session, explicit_zone_id).id

    active_zones = session.scalars(
        select(AidZone).where(AidZone.status == "ACTIVE")
    ).all()
    best_zone_id: Optional[uuid.UUID] = None
    best_dist = AUTO_ZONE_MAX_DISTANCE_METERS
    for zone in active_zones:
        dist = haversine_meters(latitude, longitude, zone.latitude, zone.longitude)
        if dist <= best_dist:
            best_dist = dist
            best_zone_id = zone.id
    return best_zone_id


def _serialize_triage(triage_row: Optional[TriageScore]) -> Optional[TriageSummaryOut]:
    if triage_row is None:
        return None
    band, color = priority_to_band(triage_row.priority_score)
    return TriageSummaryOut(
        priority_score=triage_row.priority_score,
        urgency_score=float(triage_row.urgency_score),
        priority_band=band,  # type: ignore[arg-type]
        severity_color=color,
        rationale=triage_row.rationale,
        computed_at=_ensure_utc(triage_row.computed_at),
    )


def _serialize_lines(req: AidRequest) -> list[AidRequestLineOut]:
    return [
        AidRequestLineOut(
            id=line.id,
            category=line.category,
            item_name=line.item_name,
            quantity=float(line.quantity),
            unit=line.unit,
        )
        for line in req.lines
    ]


def _serialize_detail(req: AidRequest) -> AidRequestDetailOut:
    return AidRequestDetailOut(
        id=req.id,
        zone_id=req.zone_id,
        zone_name=req.zone.name if req.zone is not None else None,
        category=req.category,
        description=req.description,
        affected_people=req.affected_people,
        has_infants=req.has_infants,
        has_elderly=req.has_elderly,
        has_injured=req.has_injured,
        review_status=req.review_status,  # type: ignore[arg-type]
        lifecycle_state=req.lifecycle_state,  # type: ignore[arg-type]
        latitude=float(req.latitude),
        longitude=float(req.longitude),
        has_contact_phone=req.contact_phone_encrypted is not None,
        triage=_serialize_triage(req.triage_score),
        items=_serialize_lines(req),
        submitted_at=_ensure_utc(req.submitted_at),
    )


def _lookup_idempotency_replay(
    db: Session,
    idempotency_key: str,
    payload_hash: str,
    now: datetime,
) -> Optional[AidRequestCreatedReceipt]:
    existing_idem = db.scalar(
        select(IdempotencyRecord).where(
            IdempotencyRecord.actor_scope == "PUBLIC",
            IdempotencyRecord.http_method == "POST",
            IdempotencyRecord.path == "/api/v1/requests",
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
    )
    if existing_idem is None:
        return None

    exp = _ensure_utc(existing_idem.expires_at)
    if exp > now:
        if existing_idem.payload_hash != payload_hash:
            raise APIError(
                status_code=status.HTTP_409_CONFLICT,
                code="IDEMPOTENCY_CONFLICT",
                message=(
                    "Idempotency-Key was already used with a different request payload."
                ),
            )
        return AidRequestCreatedReceipt.model_validate(existing_idem.result)

    db.delete(existing_idem)
    db.flush()
    return None


def _attach_request_lines(
    db: Session,
    aid_request: AidRequest,
    payload: AidRequestCreateInput,
) -> None:
    if payload.items:
        for item in payload.items:
            db.add(
                AidRequestLine(
                    request_id=aid_request.id,
                    category=item.category or payload.category,
                    item_name=item.item_name,
                    quantity=item.quantity,
                    unit=item.unit,
                )
            )
        return

    default_name, default_unit = DEFAULT_CATEGORY_ITEMS[payload.category]
    default_qty = (
        Decimal("1")
        if payload.category == "SEARCH_AND_RESCUE"
        else Decimal(str(payload.affected_people))
    )
    db.add(
        AidRequestLine(
            request_id=aid_request.id,
            category=payload.category,
            item_name=default_name,
            quantity=default_qty,
            unit=default_unit,
        )
    )


def _commit_request_with_idempotency(
    db: Session,
    *,
    idempotency_key: Optional[str],
    payload_hash: str,
    receipt: AidRequestCreatedReceipt,
    now: datetime,
) -> AidRequestCreatedReceipt:
    if idempotency_key is not None:
        db.add(
            IdempotencyRecord(
                actor_scope="PUBLIC",
                http_method="POST",
                path="/api/v1/requests",
                idempotency_key=idempotency_key,
                payload_hash=payload_hash,
                result=receipt.model_dump(mode="json"),
                expires_at=now + timedelta(hours=24),
            )
        )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if idempotency_key is not None:
            replayed = _lookup_idempotency_replay(
                db, idempotency_key, payload_hash, now
            )
            if replayed is not None:
                return replayed
        raise

    return receipt


def _validate_enum_query_param(
    raw_value: Optional[str],
    allowed_values: tuple[str, ...],
    *,
    error_code: str,
    field_name: str,
) -> Optional[str]:
    if raw_value is None:
        return None
    normalized = raw_value.strip().upper()
    if normalized not in allowed_values:
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code=error_code,
            message=f"Unsupported {field_name} '{raw_value}'.",
        )
    return normalized


def _build_request_list_filters(
    *,
    category: Optional[str],
    lifecycle_state: Optional[str],
    review_status: Optional[str],
    zone_id: Optional[uuid.UUID],
    min_priority: Optional[int],
) -> list[Any]:
    filters: list[Any] = []
    cat_upper = _validate_enum_query_param(
        category,
        AID_CATEGORIES,
        error_code="ERR_INVALID_CATEGORY",
        field_name="category",
    )
    if cat_upper is not None:
        filters.append(AidRequest.category == cat_upper)

    state_upper = _validate_enum_query_param(
        lifecycle_state,
        AID_REQUEST_STATES,
        error_code="ERR_INVALID_STATE",
        field_name="lifecycle_state",
    )
    if state_upper is not None:
        filters.append(AidRequest.lifecycle_state == state_upper)

    rev_upper = _validate_enum_query_param(
        review_status,
        REVIEW_STATUSES,
        error_code="ERR_INVALID_REVIEW_STATUS",
        field_name="review_status",
    )
    if rev_upper is not None:
        filters.append(AidRequest.review_status == rev_upper)

    if zone_id is not None:
        filters.append(AidRequest.zone_id == zone_id)
    if min_priority is not None:
        filters.append(TriageScore.priority_score >= min_priority)
    return filters


def _load_request_or_404(db: Session, request_id: uuid.UUID) -> AidRequest:
    req = db.scalar(
        select(AidRequest)
        .options(
            selectinload(AidRequest.triage_score),
            selectinload(AidRequest.lines),
            selectinload(AidRequest.zone),
        )
        .where(AidRequest.id == request_id)
    )
    if req is None:
        raise APIError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ERR_REQUEST_NOT_FOUND",
            message=f"Aid request '{request_id}' was not found.",
        )
    return req


@router.post(
    "",
    response_model=AidRequestCreatedReceipt,
    status_code=status.HTTP_201_CREATED,
    summary="Submit an emergency aid request with automatic triage (US-01, US-02)",
    responses={
        400: {
            "model": ErrorEnvelope,
            "description": "Coordinate out of Türkiye bounds (ERR_GEO_OUT_OF_BOUNDS).",
        },
        404: {
            "model": ErrorEnvelope,
            "description": "Referenced AidZone not found or inactive.",
        },
        409: {
            "model": ErrorEnvelope,
            "description": "Idempotency-Key reused with different request payload.",
        },
    },
)
def submit_aid_request(
    payload: AidRequestCreateInput,
    idempotency_key: Optional[str] = Header(
        default=None,
        alias="Idempotency-Key",
        min_length=1,
        max_length=128,
        description="Optional client deduplication key (24h replay window).",
    ),
    db: Session = Depends(get_db),
) -> AidRequestCreatedReceipt:
    """Persist a citizen/field aid request, compute triage, and issue tracking code."""
    _validate_geo_bounds(payload.latitude, payload.longitude)

    now = utcnow()
    canonical_json = json.dumps(
        payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":")
    )
    payload_hash = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    if idempotency_key is not None:
        replayed = _lookup_idempotency_replay(db, idempotency_key, payload_hash, now)
        if replayed is not None:
            return replayed

    resolved_zone_id = _resolve_zone_id(
        db, payload.zone_id, payload.latitude, payload.longitude
    )

    duplicate_match = TriageService.find_spatial_duplicate(
        db,
        category=payload.category,
        latitude=payload.latitude,
        longitude=payload.longitude,
        reference_time=now,
    )

    tracking_code, token_hash = _generate_unique_tracking_code(db)
    encrypted_phone = (
        f"enc:{payload.contact_phone}".encode("utf-8")
        if payload.contact_phone is not None
        else None
    )

    aid_request = AidRequest(
        zone_id=resolved_zone_id,
        category=payload.category,
        description=payload.resolved_description(),
        affected_people=payload.affected_people,
        has_infants=payload.has_infants,
        has_elderly=payload.has_elderly,
        has_injured=payload.has_injured,
        review_status="PENDING_VERIFICATION",
        lifecycle_state="PENDING",
        latitude=Decimal(f"{payload.latitude:.6f}"),
        longitude=Decimal(f"{payload.longitude:.6f}"),
        contact_phone_encrypted=encrypted_phone,
        tracking_token_hash=token_hash,
        submitted_at=now,
    )
    db.add(aid_request)
    db.flush()

    _attach_request_lines(db, aid_request, payload)

    triage_record, triage_calc = TriageService.evaluate_and_attach(
        db,
        aid_request,
        severe_weather=payload.severe_weather,
        computed_at=now,
    )

    db.add(
        AuditEntry(
            actor_id=None,
            entity_type="AidRequest",
            entity_id=aid_request.id,
            action="AID_REQUEST_SUBMITTED",
            occurred_at=now,
            payload={
                "category": aid_request.category,
                "affected_people": aid_request.affected_people,
                "priority_score": triage_calc.priority_score,
                "urgency_score": str(triage_calc.urgency_score),
                "zone_id": str(resolved_zone_id) if resolved_zone_id else None,
                "duplicate_of": (
                    str(duplicate_match.primary_request_id)
                    if duplicate_match is not None
                    else None
                ),
            },
        )
    )

    duplicate_hint = (
        DuplicateClusterHintOut(
            primary_request_id=duplicate_match.primary_request_id,
            distance_meters=duplicate_match.distance_meters,
            confidence_score=duplicate_match.confidence_score,
        )
        if duplicate_match is not None
        else None
    )

    receipt = AidRequestCreatedReceipt(
        id=aid_request.id,
        tracking_code=tracking_code,
        zone_id=resolved_zone_id,
        category=aid_request.category,
        affected_people=aid_request.affected_people,
        review_status="PENDING_VERIFICATION",
        lifecycle_state="PENDING",
        triage=TriageSummaryOut(
            priority_score=triage_calc.priority_score,
            urgency_score=float(triage_calc.urgency_score),
            priority_band=triage_calc.priority_band,  # type: ignore[arg-type]
            severity_color=triage_calc.severity_color,
            rationale=triage_calc.rationale,
            computed_at=_ensure_utc(triage_record.computed_at),
        ),
        duplicate_cluster=duplicate_hint,
        submitted_at=_ensure_utc(aid_request.submitted_at),
    )

    return _commit_request_with_idempotency(
        db,
        idempotency_key=idempotency_key,
        payload_hash=payload_hash,
        receipt=receipt,
        now=now,
    )


@router.get(
    "",
    response_model=AidRequestListOut,
    summary="List aid requests ordered by algorithmic triage priority (US-02)",
)
def list_aid_requests(
    response: Response,
    page: int = Query(default=1, ge=1, description="1-based page index."),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page."),
    category: Optional[str] = Query(
        default=None,
        description=f"Filter by category ({', '.join(AID_CATEGORIES)}).",
    ),
    lifecycle_state: Optional[str] = Query(
        default=None,
        description=f"Filter by lifecycle state ({', '.join(AID_REQUEST_STATES)}).",
    ),
    review_status: Optional[str] = Query(
        default=None,
        description=f"Filter by review status ({', '.join(REVIEW_STATUSES)}).",
    ),
    zone_id: Optional[uuid.UUID] = Query(
        default=None, description="Filter by AidZone UUID."
    ),
    min_priority: Optional[int] = Query(
        default=None,
        ge=0,
        le=100,
        description="Minimum triage priority score (0-100).",
    ),
    db: Session = Depends(get_db),
) -> AidRequestListOut:
    """Return paginated aid requests sorted highest triage priority first."""
    response.headers["Cache-Control"] = _CACHE_NO_STORE

    filters = _build_request_list_filters(
        category=category,
        lifecycle_state=lifecycle_state,
        review_status=review_status,
        zone_id=zone_id,
        min_priority=min_priority,
    )

    base_stmt = select(AidRequest).outerjoin(
        TriageScore, TriageScore.request_id == AidRequest.id
    )
    count_stmt = (
        select(func.count(AidRequest.id))
        .select_from(AidRequest)
        .outerjoin(TriageScore, TriageScore.request_id == AidRequest.id)
    )

    if filters:
        base_stmt = base_stmt.where(*filters)
        count_stmt = count_stmt.where(*filters)

    total = db.scalar(count_stmt) or 0
    offset = (page - 1) * page_size

    rows = db.scalars(
        base_stmt.options(
            selectinload(AidRequest.triage_score),
            selectinload(AidRequest.lines),
            selectinload(AidRequest.zone),
        )
        .order_by(
            func.coalesce(TriageScore.priority_score, 0).desc(),
            AidRequest.submitted_at.desc(),
        )
        .offset(offset)
        .limit(page_size)
    ).all()

    return AidRequestListOut(
        items=[_serialize_detail(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.patch(
    "/{request_id}/review",
    response_model=AidRequestDetailOut,
    summary="Verify or reject a pending aid request in coordinator triage (US-02)",
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "AidRequest or target AidZone not found.",
        },
        409: {
            "model": ErrorEnvelope,
            "description": "Illegal AidRequest lifecycle state transition.",
        },
    },
)
def review_aid_request(
    request_id: uuid.UUID,
    payload: AidRequestReviewInput,
    response: Response,
    db: Session = Depends(get_db),
    actor: Optional[UserAccount] = Depends(get_optional_coordinator),
) -> AidRequestDetailOut:
    """Approve (VERIFIED) or reject (REJECTED) an AidRequest prior to dispatch."""
    response.headers["Cache-Control"] = _CACHE_NO_STORE
    req = _load_request_or_404(db, request_id)

    if payload.zone_id is not None:
        zone = _get_active_zone_or_404(db, payload.zone_id)
        req.zone_id = zone.id
        req.zone = zone

    previous_state = req.lifecycle_state
    req.review_status = payload.decision
    req.lifecycle_state = payload.decision

    db.add(
        AuditEntry(
            actor_id=actor.id if actor is not None else None,
            entity_type="AidRequest",
            entity_id=req.id,
            action=f"AID_REQUEST_{payload.decision}",
            occurred_at=utcnow(),
            payload={
                "previous_state": previous_state,
                "new_state": payload.decision,
                "reason": payload.reason,
                "zone_id": str(req.zone_id) if req.zone_id else None,
            },
        )
    )

    try:
        db.commit()
    except InvalidStateTransitionError as exc:
        db.rollback()
        raise APIError(
            status_code=status.HTTP_409_CONFLICT,
            code="ERR_INVALID_STATE_TRANSITION",
            message=str(exc),
            details={
                "current_state": previous_state,
                "requested_state": payload.decision,
            },
        ) from exc

    db.refresh(req)
    return _serialize_detail(req)


@router.get(
    "/track/{tracking_code}",
    response_model=AidRequestTrackingOut,
    summary="Track an aid request anonymously using its tracking token (US-01)",
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Tracking code does not match any recorded AidRequest.",
        }
    },
)
def track_aid_request(
    tracking_code: str,
    db: Session = Depends(get_db),
) -> AidRequestTrackingOut:
    """Look up request status by tracking token without exposing PII or exact coords."""
    normalized_code = tracking_code.strip().upper()
    digest = _hash_tracking_code(normalized_code)

    req = db.scalar(
        select(AidRequest)
        .options(
            selectinload(AidRequest.triage_score),
            selectinload(AidRequest.lines),
            selectinload(AidRequest.zone),
        )
        .where(AidRequest.tracking_token_hash == digest)
    )
    if req is None:
        raise APIError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="ERR_TRACKING_CODE_NOT_FOUND",
            message="No aid request found for the provided tracking code.",
        )

    band: Optional[str] = None
    if req.triage_score is not None:
        band, _ = priority_to_band(req.triage_score.priority_score)

    return AidRequestTrackingOut(
        id=req.id,
        tracking_code=normalized_code,
        zone_name=req.zone.name if req.zone is not None else None,
        category=req.category,
        affected_people=req.affected_people,
        review_status=req.review_status,  # type: ignore[arg-type]
        lifecycle_state=req.lifecycle_state,  # type: ignore[arg-type]
        approximate_latitude=_quantize_kvkk_coord(req.latitude),
        approximate_longitude=_quantize_kvkk_coord(req.longitude),
        priority_band=band,  # type: ignore[arg-type]
        items=_serialize_lines(req),
        submitted_at=_ensure_utc(req.submitted_at),
    )


@router.get(
    "/{request_id}",
    response_model=AidRequestDetailOut,
    summary="Retrieve single aid request detail with triage score",
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "AidRequest UUID not found.",
        }
    },
)
def get_aid_request(
    request_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> AidRequestDetailOut:
    """Return full detail for a specific ``AidRequest`` by UUID."""
    return _serialize_detail(_load_request_or_404(db, request_id))
