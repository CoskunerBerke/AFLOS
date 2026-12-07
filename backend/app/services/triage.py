"""Deterministic algorithmic triage & spatial duplicate clustering service (US-02).

Implements:
- ``REQ-FR-103``: Deterministic urgency score (1.0-10.0) and priority score (0-100)
  based on aid category, affected headcount, vulnerable demographics (injured,
  infants, elderly), and optional severe/sub-zero weather exposure.
- ``REQ-FR-104``: Spatial duplicate detection within a 50-meter Haversine radius
  and rolling 6-hour time window for identical aid categories.

Base weights and demographic bonuses are aligned 1-to-1 with ``app.db.seeds``
so seeded records and live API requests share identical scoring semantics.
"""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import AID_CATEGORIES, AidRequest, TriageScore, utcnow

EARTH_RADIUS_METERS = 6_371_000.0

CATEGORY_BASE_WEIGHTS: dict[str, int] = {
    "SEARCH_AND_RESCUE": 55,
    "MEDICAL": 50,
    "SHELTER": 35,
    "WATER": 32,
    "POWER_HEATING": 30,
    "FOOD": 28,
    "HYGIENE": 22,
}

DEFAULT_CATEGORY_WEIGHT = 25
MAX_PEOPLE_BONUS = 20
PER_PERSON_BONUS = 2

INJURED_BONUS = 15
INFANT_BONUS = 10
ELDERLY_BONUS = 8
SEVERE_WEATHER_BASE_BONUS = 25
SEVERE_WEATHER_VULNERABLE_SYNERGY = 20


def priority_to_band(priority_score: int) -> tuple[str, str]:
    """Map a 0-100 priority score to ``(priority_band, map_marker_color)``."""
    if priority_score >= 75:
        return "CRITICAL", "red"
    if priority_score >= 55:
        return "HIGH", "orange"
    if priority_score >= 35:
        return "MEDIUM", "yellow"
    return "LOW", "green"


def haversine_meters(
    lat1: float | Decimal,
    lon1: float | Decimal,
    lat2: float | Decimal,
    lon2: float | Decimal,
) -> float:
    """Compute WGS-84 great-circle distance in meters between two coordinates."""
    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))
    d_phi = math.radians(float(lat2) - float(lat1))
    d_lambda = math.radians(float(lon2) - float(lon1))

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_METERS * c


@dataclass(frozen=True)
class TriageResult:
    """Immutable deterministic triage calculation output."""

    priority_score: int
    urgency_score: Decimal
    priority_band: str
    severity_color: str
    rationale: str


@dataclass(frozen=True)
class DuplicateMatch:
    """Spatial duplicate cluster match within 50m and 6h window (US-02)."""

    primary_request_id: uuid.UUID
    distance_meters: float
    confidence_score: float


class TriageService:
    """Deterministic priority scoring and spatial duplicate detection engine."""

    @staticmethod
    def calculate(
        *,
        category: str,
        affected_people: int = 1,
        has_infants: bool = False,
        has_elderly: bool = False,
        has_injured: bool = False,
        severe_weather: bool = False,
    ) -> TriageResult:
        """Compute priority (0-100), urgency (1.0-10.0), band, and rationale."""
        normalized_category = category.strip().upper()
        if normalized_category not in AID_CATEGORIES:
            raise ValueError(
                f"Unsupported aid category '{category}'. "
                f"Expected one of {AID_CATEGORIES}."
            )
        if affected_people < 1:
            raise ValueError("affected_people must be at least 1.")

        base = CATEGORY_BASE_WEIGHTS.get(normalized_category, DEFAULT_CATEGORY_WEIGHT)
        score = base
        reasons: list[str] = [f"category={normalized_category} (+{base})"]

        people_bonus = min(affected_people * PER_PERSON_BONUS, MAX_PEOPLE_BONUS)
        score += people_bonus
        reasons.append(f"affected_people={affected_people} (+{people_bonus})")

        if has_injured:
            score += INJURED_BONUS
            reasons.append(f"injured (+{INJURED_BONUS})")
        if has_infants:
            score += INFANT_BONUS
            reasons.append(f"infants (+{INFANT_BONUS})")
        if has_elderly:
            score += ELDERLY_BONUS
            reasons.append(f"elderly (+{ELDERLY_BONUS})")

        if severe_weather:
            weather_bonus = SEVERE_WEATHER_BASE_BONUS
            if has_infants or has_elderly or has_injured:
                weather_bonus += SEVERE_WEATHER_VULNERABLE_SYNERGY
            score += weather_bonus
            reasons.append(f"severe_weather (+{weather_bonus})")

        priority_score = max(0, min(100, score))
        raw_urgency = max(1.0, min(10.0, priority_score / 10.0))
        urgency_score = Decimal(f"{raw_urgency:.1f}")
        band, color = priority_to_band(priority_score)

        return TriageResult(
            priority_score=priority_score,
            urgency_score=urgency_score,
            priority_band=band,
            severity_color=color,
            rationale="; ".join(reasons),
        )

    @classmethod
    def evaluate_and_attach(
        cls,
        session: Session,
        aid_request: AidRequest,
        *,
        severe_weather: bool = False,
        computed_at: Optional[datetime] = None,
    ) -> tuple[TriageScore, TriageResult]:
        """Compute triage score, persist ``TriageScore``, and sync ``AidRequest``."""
        result = cls.calculate(
            category=aid_request.category,
            affected_people=aid_request.affected_people,
            has_infants=aid_request.has_infants,
            has_elderly=aid_request.has_elderly,
            has_injured=aid_request.has_injured,
            severe_weather=severe_weather,
        )
        aid_request.urgency_score = result.urgency_score
        ts = computed_at or utcnow()

        if aid_request.triage_score is not None:
            triage_record = aid_request.triage_score
            triage_record.priority_score = result.priority_score
            triage_record.urgency_score = result.urgency_score
            triage_record.rationale = result.rationale
            triage_record.computed_at = ts
        else:
            triage_record = TriageScore(
                request_id=aid_request.id,
                priority_score=result.priority_score,
                urgency_score=result.urgency_score,
                rationale=result.rationale,
                computed_at=ts,
            )
            session.add(triage_record)
            aid_request.triage_score = triage_record

        return triage_record, result

    @staticmethod
    def find_spatial_duplicate(
        session: Session,
        *,
        category: str,
        latitude: float | Decimal,
        longitude: float | Decimal,
        reference_time: Optional[datetime] = None,
        radius_meters: float = 50.0,
        window_hours: float = 6.0,
        exclude_request_id: Optional[uuid.UUID] = None,
    ) -> Optional[DuplicateMatch]:
        """Detect an existing active request of the same category within 50m and 6h."""
        ref_time = reference_time or utcnow()
        if ref_time.tzinfo is None:
            ref_time = ref_time.replace(tzinfo=timezone.utc)
        cutoff = ref_time - timedelta(hours=window_hours)

        # Coarse bounding-box pre-filter (~0.001 deg ~ 111m) for fast DB scan
        lat_f = float(latitude)
        lon_f = float(longitude)
        delta_deg = Decimal("0.002000")

        stmt = select(AidRequest).where(
            AidRequest.category == category.strip().upper(),
            AidRequest.lifecycle_state.notin_(("REJECTED", "ARCHIVED")),
            AidRequest.latitude.between(
                Decimal(str(lat_f)) - delta_deg, Decimal(str(lat_f)) + delta_deg
            ),
            AidRequest.longitude.between(
                Decimal(str(lon_f)) - delta_deg, Decimal(str(lon_f)) + delta_deg
            ),
        )
        if exclude_request_id is not None:
            stmt = stmt.where(AidRequest.id != exclude_request_id)

        candidates = session.scalars(stmt.order_by(AidRequest.submitted_at.asc())).all()

        closest_match: Optional[DuplicateMatch] = None
        for candidate in candidates:
            cand_time = candidate.submitted_at
            if cand_time.tzinfo is None:
                cand_time = cand_time.replace(tzinfo=timezone.utc)
            if cand_time < cutoff:
                continue

            dist = haversine_meters(
                lat_f, lon_f, candidate.latitude, candidate.longitude
            )
            if dist <= radius_meters:
                confidence = round(max(0.5, 1.0 - (dist / (radius_meters * 2.0))), 2)
                if closest_match is None or dist < closest_match.distance_meters:
                    closest_match = DuplicateMatch(
                        primary_request_id=candidate.id,
                        distance_meters=round(dist, 2),
                        confidence_score=confidence,
                    )

        return closest_match
