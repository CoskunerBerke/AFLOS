"""Integration tests for Aid Request Intake, Triage, Review & Tracking (US-01/02)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.seeds import seed_database, seed_uuid
from app.db.session import create_db_engine, create_session_factory, init_db
from app.main import create_app
from app.models.entities import AuditEntry


@pytest.fixture()
def api_session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Thread-safe file-backed SQLite session factory seeded with MVP demo data."""
    db_path = tmp_path / "aflos_requests_api.db"
    engine = create_db_engine(f"sqlite:///{db_path}")
    init_db(engine)
    factory = create_session_factory(engine)
    with factory() as session:
        seed_database(session)
    yield factory
    engine.dispose()


@pytest.fixture()
def client(api_session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    """FastAPI TestClient bound to the seeded test database."""
    app = create_app(session_factory=api_session_factory)
    with TestClient(app) as test_client:
        yield test_client


def test_submit_aid_request_creates_record_triage_audit_and_tracking(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    """Valid request returns 201, issues token, scores triage, and logs audit."""
    payload = {
        "category": "MEDICAL",
        "latitude": 36.2035,
        "longitude": 36.1620,
        "affected_people": 5,
        "has_infants": True,
        "has_elderly": False,
        "has_injured": True,
        "address": "Odabaşı Mah. Atatürk Bulvarı",
        "description": "Acil tıbbi destek talebi",
        "contact_phone": "+90 555 123 45 67",
        "items": [
            {
                "item_name": "Acil Travma Kiti",
                "quantity": 3,
                "unit": "kutu",
            }
        ],
    }
    resp = client.post("/api/v1/requests", json=payload)
    assert resp.status_code == 201, resp.text
    body = resp.json()

    assert body["tracking_code"].startswith("AFLOS-TRK-")
    assert len(body["tracking_code"]) == len("AFLOS-TRK-12345678")
    assert body["category"] == "MEDICAL"
    assert body["lifecycle_state"] == "PENDING"
    assert body["review_status"] == "PENDING_VERIFICATION"
    assert body["zone_id"] == str(seed_uuid("zone:hatay"))

    # Triage: 50 (MEDICAL) + 10 (5*2 people) + 15 (injured) + 10 (infants) = 85
    assert body["triage"]["priority_score"] == 85
    assert body["triage"]["urgency_score"] == 8.5
    assert body["triage"]["priority_band"] == "CRITICAL"
    assert body["triage"]["severity_color"] == "red"

    with api_session_factory() as session:
        audit = session.scalar(
            select(AuditEntry).where(AuditEntry.action == "AID_REQUEST_SUBMITTED")
        )
        assert audit is not None
        assert audit.payload["priority_score"] == 85

    trk_resp = client.get(f"/api/v1/requests/track/{body['tracking_code'].lower()}")
    assert trk_resp.status_code == 200
    trk_data = trk_resp.json()
    assert trk_data["id"] == body["id"]
    assert trk_data["priority_band"] == "CRITICAL"
    assert "contact_phone" not in trk_data
    assert len(trk_data["items"]) == 1

    detail_resp = client.get(f"/api/v1/requests/{body['id']}")
    assert detail_resp.status_code == 200
    detail_data = detail_resp.json()
    assert detail_data["has_contact_phone"] is True
    assert detail_data["zone_name"] == "Hatay - Antakya Merkez"
    assert "Odabaşı Mah." in detail_data["description"]


def test_submit_accepts_nested_location_and_review_transitions(
    client: TestClient,
) -> None:
    """Nested location={lat,lng} works; review enforces state transitions."""
    created = client.post(
        "/api/v1/requests",
        json={
            "category": "WATER",
            "location": {"lat": 36.205, "lng": 36.165},
            "affected_people": 3,
            "address": "Ürgenpaşa Mah.",
        },
    )
    assert created.status_code == 201
    req_id = created.json()["id"]

    # Coordinator approves PENDING -> VERIFIED
    verified = client.patch(
        f"/api/v1/requests/{req_id}/review",
        json={"decision": "VERIFIED", "reason": "Muhtar teyidi alındı."},
    )
    assert verified.status_code == 200
    assert verified.json()["lifecycle_state"] == "VERIFIED"
    assert verified.json()["review_status"] == "VERIFIED"

    # Seeded request #7 is DELIVERED -> DELIVERED -> REJECTED is illegal (409)
    delivered_id = str(seed_uuid("req:7"))
    illegal = client.patch(
        f"/api/v1/requests/{delivered_id}/review",
        json={"decision": "REJECTED", "reason": "Geçersiz geçiş testi"},
    )
    assert illegal.status_code == 409
    assert illegal.json()["error"]["code"] == "ERR_INVALID_STATE_TRANSITION"


def test_submit_aid_request_rejects_out_of_turkey_coordinates(
    client: TestClient,
) -> None:
    """Coordinates outside Türkiye return 400 ERR_GEO_OUT_OF_BOUNDS."""
    resp = client.post(
        "/api/v1/requests",
        json={
            "category": "WATER",
            "latitude": 48.8566,
            "longitude": 2.3522,
            "affected_people": 4,
        },
    )
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "ERR_GEO_OUT_OF_BOUNDS"


def test_submit_aid_request_idempotency_replay_and_conflict(
    client: TestClient,
) -> None:
    """Same Idempotency-Key replays 201; different payload yields 409."""
    headers = {"Idempotency-Key": "idem-req-001"}
    payload = {
        "category": "WATER",
        "latitude": 37.5750,
        "longitude": 36.9230,
        "affected_people": 4,
    }
    first = client.post("/api/v1/requests", json=payload, headers=headers)
    assert first.status_code == 201

    replay = client.post("/api/v1/requests", json=payload, headers=headers)
    assert replay.status_code == 201
    assert replay.json()["id"] == first.json()["id"]
    assert replay.json()["tracking_code"] == first.json()["tracking_code"]

    conflict = client.post(
        "/api/v1/requests",
        json={**payload, "affected_people": 9},
        headers=headers,
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


def test_spatial_duplicate_cluster_hint_returned_within_50m(
    client: TestClient,
) -> None:
    """Second request within 50m & 6h includes duplicate_cluster metadata."""
    first = client.post(
        "/api/v1/requests",
        json={
            "category": "SHELTER",
            "latitude": 38.332400,
            "longitude": 38.281400,
            "affected_people": 4,
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/requests",
        json={
            "category": "SHELTER",
            "latitude": 38.332550,
            "longitude": 38.281400,
            "affected_people": 4,
        },
    )
    assert second.status_code == 201
    dup = second.json()["duplicate_cluster"]
    assert dup is not None
    assert dup["is_duplicate_cluster"] is True
    assert dup["primary_request_id"] == first.json()["id"]
    assert dup["distance_meters"] < 50.0


def test_list_requests_sorted_by_priority_and_filtered(client: TestClient) -> None:
    """GET /api/v1/requests returns triage-ordered results and supports filters."""
    resp = client.get("/api/v1/requests?page=1&page_size=10")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 20
    scores = [item["triage"]["priority_score"] for item in data["items"]]
    assert scores == sorted(scores, reverse=True)

    filtered = client.get("/api/v1/requests?category=MEDICAL&min_priority=70")
    assert filtered.status_code == 200
    for item in filtered.json()["items"]:
        assert item["category"] == "MEDICAL"
        assert item["triage"]["priority_score"] >= 70


def test_seeded_tracking_code_lookup_and_404_errors(client: TestClient) -> None:
    """Seeded AFLOS-TRK-0001 resolves cleanly; unknown tokens/IDs return 404."""
    seeded_trk = client.get("/api/v1/requests/track/AFLOS-TRK-0001")
    assert seeded_trk.status_code == 200
    assert seeded_trk.json()["category"] == "SEARCH_AND_RESCUE"

    missing_trk = client.get("/api/v1/requests/track/AFLOS-TRK-DOESNOTEXIST")
    assert missing_trk.status_code == 404
    assert missing_trk.json()["error"]["code"] == "ERR_TRACKING_CODE_NOT_FOUND"

    missing_id = client.get("/api/v1/requests/00000000-0000-0000-0000-000000000000")
    assert missing_id.status_code == 404
    assert missing_id.json()["error"]["code"] == "ERR_REQUEST_NOT_FOUND"


def test_submit_aid_request_validation_errors_return_structured_422(
    client: TestClient,
) -> None:
    """Invalid Pydantic inputs return 422 ERR_VALIDATION_FAILED envelope."""
    bad = client.post(
        "/api/v1/requests",
        json={
            "category": "WATER",
            "latitude": 36.20,
            "longitude": 36.16,
            "affected_people": 0,
            "contact_phone": "123",
        },
    )
    assert bad.status_code == 422
    err = bad.json()["error"]
    assert err["code"] == "ERR_VALIDATION_FAILED"
    assert len(err["details"]["issues"]) >= 1
