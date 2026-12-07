"""Pydantic v2 DTOs for Citizen Aid Requests & Triage (US-01, US-02)."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AidCategoryLiteral = Literal[
    "MEDICAL",
    "SEARCH_AND_RESCUE",
    "SHELTER",
    "WATER",
    "FOOD",
    "HYGIENE",
    "POWER_HEATING",
]

ReviewStatusLiteral = Literal["PENDING_VERIFICATION", "VERIFIED", "REJECTED"]
ReviewDecisionLiteral = Literal["VERIFIED", "REJECTED"]

LifecycleStateLiteral = Literal[
    "PENDING",
    "VERIFIED",
    "DISPATCHED",
    "DELIVERED",
    "ARCHIVED",
    "REJECTED",
]

PriorityBandLiteral = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]


class AidRequestLineInput(BaseModel):
    """Individual supply item requested within an AidRequest."""

    model_config = ConfigDict(str_strip_whitespace=True)

    category: Optional[AidCategoryLiteral] = Field(
        default=None,
        description="Defaults to parent request category when omitted.",
        examples=["WATER"],
    )
    item_name: str = Field(
        ...,
        min_length=2,
        max_length=160,
        examples=["İçme Suyu (12x1.5L Paket)"],
    )
    quantity: Decimal = Field(..., gt=Decimal("0"), le=Decimal("100000"), examples=[10])
    unit: str = Field(..., min_length=1, max_length=32, examples=["paket"])


class AidRequestCreateInput(BaseModel):
    """Payload for submitting a citizen or field emergency aid request (US-01)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    category: AidCategoryLiteral = Field(
        ...,
        description="Primary Sphere humanitarian aid category.",
        examples=["MEDICAL"],
    )
    latitude: float = Field(
        ...,
        ge=-90.0,
        le=90.0,
        description="WGS-84 latitude coordinate (also accepts lat or location.lat).",
        examples=[36.2023],
    )
    longitude: float = Field(
        ...,
        ge=-180.0,
        le=180.0,
        description="WGS-84 longitude coordinate (also accepts lng or location.lng).",
        examples=[36.1613],
    )
    affected_people: int = Field(
        default=1,
        ge=1,
        le=10000,
        description="Number of disaster-affected individuals at location.",
        examples=[5],
    )
    has_infants: bool = Field(
        default=False, description="True if infants (0-2 years) are present."
    )
    has_elderly: bool = Field(
        default=False, description="True if elderly (65+) individuals are present."
    )
    has_injured: bool = Field(
        default=False,
        description="True if injured or medically critical individuals are present.",
    )
    severe_weather: bool = Field(
        default=False,
        description="True if exposed to sub-zero or severe weather conditions.",
    )
    address: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional street/neighborhood address text from web form.",
        examples=["Odabaşı Mah. Atatürk Bulvarı No:12 Antakya/Hatay"],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Situational notes or landmark details.",
        examples=["2 aile açık alanda bekliyor."],
    )
    contact_phone: Optional[str] = Field(
        default=None,
        min_length=7,
        max_length=24,
        description="Optional survivor phone (encrypted at rest, never public).",
        examples=["+905551234567"],
    )
    zone_id: Optional[uuid.UUID] = Field(
        default=None,
        description="Optional explicit AidZone UUID; auto-matched if omitted.",
    )
    items: list[AidRequestLineInput] = Field(
        default_factory=list,
        max_length=25,
        description="Optional supply lines; a default line is created if omitted.",
    )

    @model_validator(mode="before")
    @classmethod
    def _normalize_coordinate_aliases(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        loc = normalized.get("location")
        if isinstance(loc, dict):
            normalized.setdefault("latitude", loc.get("lat", loc.get("latitude")))
            normalized.setdefault("longitude", loc.get("lng", loc.get("longitude")))
        if "latitude" not in normalized and "lat" in normalized:
            normalized["latitude"] = normalized["lat"]
        if "longitude" not in normalized and "lng" in normalized:
            normalized["longitude"] = normalized["lng"]
        return normalized

    @field_validator("contact_phone")
    @classmethod
    def _validate_phone(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = "".join(ch for ch in value if ch.isdigit() or ch == "+")
        digits = [ch for ch in cleaned if ch.isdigit()]
        if len(digits) < 7 or len(digits) > 15:
            raise ValueError("contact_phone must contain between 7 and 15 digits.")
        return cleaned

    def resolved_description(self) -> Optional[str]:
        """Combine optional ``address`` and ``description`` cleanly for persistence."""
        if self.address and self.description:
            if self.address in self.description:
                return self.description
            return f"{self.address} — {self.description}"
        return self.address or self.description


class AidRequestReviewInput(BaseModel):
    """Coordinator verification/rejection payload for triage approval (US-02)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    decision: ReviewDecisionLiteral = Field(
        ...,
        description="Coordinator review decision (VERIFIED or REJECTED).",
        examples=["VERIFIED"],
    )
    reason: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Coordinator review note recorded in immutable audit trail.",
        examples=["Saha teyidi alındı, acil sevk uygun."],
    )
    zone_id: Optional[uuid.UUID] = Field(
        default=None,
        description="Optional AidZone override assigned during coordinator review.",
    )


class AidRequestLineOut(BaseModel):
    """Serialized supply line belonging to an AidRequest."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    category: str
    item_name: str
    quantity: float
    unit: str


class TriageSummaryOut(BaseModel):
    """Serialized algorithmic triage score summary (US-02)."""

    priority_score: int = Field(..., ge=0, le=100, examples=[83])
    urgency_score: float = Field(..., ge=1.0, le=10.0, examples=[8.3])
    priority_band: PriorityBandLiteral = Field(..., examples=["CRITICAL"])
    severity_color: str = Field(..., examples=["red"])
    rationale: str = Field(
        ...,
        examples=["category=MEDICAL (+50); affected_people=4 (+8); injured (+15)"],
    )
    computed_at: datetime


class DuplicateClusterHintOut(BaseModel):
    """Metadata when a request falls within 50m/6h of an existing request."""

    is_duplicate_cluster: bool = True
    primary_request_id: uuid.UUID
    distance_meters: float
    confidence_score: float


class AidRequestCreatedReceipt(BaseModel):
    """KVKK-safe creation receipt returned on POST /api/v1/requests (HTTP 201)."""

    id: uuid.UUID
    tracking_code: str = Field(..., examples=["AFLOS-TRK-8F4A29C1"])
    zone_id: Optional[uuid.UUID] = None
    category: str
    affected_people: int
    review_status: ReviewStatusLiteral
    lifecycle_state: LifecycleStateLiteral
    triage: TriageSummaryOut
    duplicate_cluster: Optional[DuplicateClusterHintOut] = None
    submitted_at: datetime


class AidRequestDetailOut(BaseModel):
    """Coordinator/detail view of an AidRequest sorted/enriched with triage data."""

    id: uuid.UUID
    zone_id: Optional[uuid.UUID] = None
    zone_name: Optional[str] = None
    category: str
    description: Optional[str] = None
    affected_people: int
    has_infants: bool
    has_elderly: bool
    has_injured: bool
    review_status: ReviewStatusLiteral
    lifecycle_state: LifecycleStateLiteral
    latitude: float
    longitude: float
    has_contact_phone: bool
    triage: Optional[TriageSummaryOut] = None
    items: list[AidRequestLineOut] = Field(default_factory=list)
    submitted_at: datetime


class AidRequestTrackingOut(BaseModel):
    """KVKK-compliant public status response for citizen tracking token lookup."""

    id: uuid.UUID
    tracking_code: str
    zone_name: Optional[str] = None
    category: str
    affected_people: int
    review_status: ReviewStatusLiteral
    lifecycle_state: LifecycleStateLiteral
    approximate_latitude: float = Field(
        ..., description="Coordinate rounded to ~500m grid for KVKK privacy."
    )
    approximate_longitude: float = Field(
        ..., description="Coordinate rounded to ~500m grid for KVKK privacy."
    )
    priority_band: Optional[PriorityBandLiteral] = None
    items: list[AidRequestLineOut] = Field(default_factory=list)
    submitted_at: datetime


class AidRequestListOut(BaseModel):
    """Paginated triage-ordered AidRequest list response."""

    items: list[AidRequestDetailOut]
    page: int
    page_size: int
    total: int
