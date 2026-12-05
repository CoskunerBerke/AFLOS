"""Unit tests for TriageService deterministic scoring and spatial clustering (US-02)."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.db.seeds import _compute_seed_triage
from app.models.entities import AID_CATEGORIES, AidRequest, utcnow
from app.services.triage import TriageService, haversine_meters


def test_triage_matches_seed_baseline_across_all_categories() -> None:
    """TriageService default calculation must match seeds.py _compute_seed_triage 1-to-1."""
    combos = [
        (1, False, False, False),
        (6, True, True, True),
        (12, True, False, False),
        (15, False, True, True),
    ]
    for category in AID_CATEGORIES:
        for people, infants, elderly, injured in combos:
            expected_p, expected_u, expected_r = _compute_seed_triage(
                category, people, infants, elderly, injured
            )
            result = TriageService.calculate(
                category=category,
                affected_people=people,
                has_infants=infants,
                has_elderly=elderly,
                has_injured=injured,
            )
            assert result.priority_score == expected_p
            assert result.urgency_score == expected_u
            assert result.rationale == expected_r


def test_triage_vulnerable_demographics_and_ceiling_clamp() -> None:
    """Search-and-rescue with injured, infants, elderly, and large group clamps at 100 / 10.0."""
    res = TriageService.calculate(
        category="SEARCH_AND_RESCUE",
        affected_people=25,
        has_infants=True,
        has_elderly=True,
        has_injured=True,
    )
    assert res.priority_score == 100
    assert res.urgency_score == Decimal("10.0")
    assert res.priority_band == "CRITICAL"
    assert res.severity_color == "red"
    assert "injured (+15)" in res.rationale
    assert "infants (+10)" in res.rationale
    assert "elderly (+8)" in res.rationale


def test_triage_single_water_request_is_medium_or_low_priority() -> None:
    """Single-person water request without vulnerability flags yields moderate score."""
    res = TriageService.calculate(category="WATER", affected_people=1)
    assert res.priority_score == 34  # 32 base + 2 person
    assert res.urgency_score == Decimal("3.4")
    assert res.priority_band == "LOW"
    assert res.severity_color == "green"


def test_triage_sub_zero_weather_with_infant_exceeds_8_5_urgency() -> None:
    """US-02 Gherkin AC: infant_present + sub_zero_weather yields urgency >= 8.5 / 10.0."""
    res = TriageService.calculate(
        category="SHELTER",
        affected_people=3,
        has_infants=True,
        severe_weather=True,
    )
    assert res.urgency_score >= Decimal("8.5")
    assert res.priority_band == "CRITICAL"


def test_triage_rejects_invalid_category_or_zero_people() -> None:
    """Invalid category or non-positive headcount raises ValueError."""
    with pytest.raises(ValueError, match="Unsupported aid category"):
        TriageService.calculate(category="LUXURY_GOODS", affected_people=2)

    with pytest.raises(ValueError, match="affected_people"):
        TriageService.calculate(category="WATER", affected_people=0)


def test_evaluate_and_attach_persists_triage_score(db_session: Session) -> None:
    """evaluate_and_attach creates a TriageScore ORM entity and syncs urgency_score."""
    req = AidRequest(
        category="MEDICAL",
        description="Acil yaralı müdahalesi",
        affected_people=4,
        has_infants=True,
        has_elderly=False,
        has_injured=True,
        latitude=Decimal("36.202300"),
        longitude=Decimal("36.161300"),
    )
    db_session.add(req)
    db_session.flush()

    score_row, calc = TriageService.evaluate_and_attach(db_session, req)
    db_session.commit()

    # 50 (MEDICAL) + 8 (4 people) + 15 (injured) + 10 (infants) = 83
    assert calc.priority_score == 83
    assert score_row.priority_score == 83
    assert score_row.urgency_score == Decimal("8.3")
    assert req.urgency_score == Decimal("8.3")


def test_spatial_duplicate_detection_within_50m_and_6h(db_session: Session) -> None:
    """US-02 Gherkin AC: second request within 50m and 6h for same category is flagged."""
    now = utcnow()
    primary = AidRequest(
        category="WATER",
        affected_people=5,
        latitude=Decimal("36.202300"),
        longitude=Decimal("36.161300"),
        submitted_at=now - timedelta(hours=1),
    )
    db_session.add(primary)
    db_session.commit()

    # ~22 meters away (~0.0002 deg latitude)
    nearby_lat = Decimal("36.202500")
    nearby_lon = Decimal("36.161300")
    assert haversine_meters(36.202300, 36.161300, nearby_lat, nearby_lon) < 50.0

    dup = TriageService.find_spatial_duplicate(
        db_session,
        category="WATER",
        latitude=nearby_lat,
        longitude=nearby_lon,
        reference_time=now,
    )
    assert dup is not None
    assert dup.primary_request_id == primary.id
    assert dup.distance_meters < 50.0
    assert 0.5 <= dup.confidence_score <= 1.0

    # Different category at exact same spot -> NOT a duplicate
    assert (
        TriageService.find_spatial_duplicate(
            db_session,
            category="MEDICAL",
            latitude=nearby_lat,
            longitude=nearby_lon,
            reference_time=now,
        )
        is None
    )

    # Outside 6-hour window -> NOT a duplicate
    assert (
        TriageService.find_spatial_duplicate(
            db_session,
            category="WATER",
            latitude=nearby_lat,
            longitude=nearby_lon,
            reference_time=now + timedelta(hours=7),
        )
        is None
    )
