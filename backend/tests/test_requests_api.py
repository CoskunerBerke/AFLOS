"""Integration tests for Aid Request Intake, Triage, Review & Tracking (US-01/02)."""

from __future__ import annotations

import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.seeds import seed_uuid
from app.main import create_app
from app.models.entities import AuditEntry


@pytest.fixture()
def api_app(tmp_path: Path) -> FastAPI:
    """Thread-safe file-backed SQLite app seeded with MVP demo data."""
    db_path = tmp_path / "aflos_requests_api.db"
    return create_app(f"sqlite:///{db_path}", seed_on_startup=True)


@pytest.fixture()
def client(api_app: FastAPI) -> Iterator[TestClient]:
    """FastAPI TestClient bound to the seeded test database."""
    with TestClient(api_app) as test_client:
        yield test_client


@pytest.mark.api
def test_submit_aid_request_creates_record_triage_audit_and_tracking(
    client: TestClient,
    api_app: FastAPI,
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

    with api_app.state.session_factory() as session:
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


@pytest.mark.api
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
    assert illegal.json()["code"] == "ERR_INVALID_STATE_TRANSITION"


@pytest.mark.api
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
    assert resp.json()["code"] == "ERR_GEO_OUT_OF_BOUNDS"


@pytest.mark.api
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
    assert conflict.json()["code"] == "IDEMPOTENCY_CONFLICT"


@pytest.mark.api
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


@pytest.mark.api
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


@pytest.mark.api
def test_seeded_tracking_code_lookup_and_404_errors(client: TestClient) -> None:
    """Seeded AFLOS-TRK-0001 resolves cleanly; unknown tokens/IDs return 404."""
    seeded_trk = client.get("/api/v1/requests/track/AFLOS-TRK-0001")
    assert seeded_trk.status_code == 200
    assert seeded_trk.json()["category"] == "SEARCH_AND_RESCUE"

    missing_trk = client.get("/api/v1/requests/track/AFLOS-TRK-DOESNOTEXIST")
    assert missing_trk.status_code == 404
    assert missing_trk.json()["code"] == "ERR_TRACKING_CODE_NOT_FOUND"

    missing_id = client.get("/api/v1/requests/00000000-0000-0000-0000-000000000000")
    assert missing_id.status_code == 404
    assert missing_id.json()["code"] == "ERR_REQUEST_NOT_FOUND"


@pytest.mark.api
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
    err = bad.json()
    assert err["code"] == "ERR_VALIDATION_FAILED"
    assert len(err["details"]["issues"]) >= 1


def _has_rbac_and_dispatch() -> bool:
    try:
        importlib.import_module("app.core.security")
        importlib.import_module("app.api.v1.endpoints.dispatch")
        return True
    except ModuleNotFoundError:
        return False


if _has_rbac_and_dispatch():

    @pytest.mark.api
    @pytest.mark.rbac
    def test_end_to_end_intake_rbac_review_dispatch_and_map_sync(
        client: TestClient,
        api_app: FastAPI,
    ) -> None:
        """Full pipeline: POST request -> RBAC review -> POST dispatch -> map/track."""
        created = client.post(
            "/api/v1/requests",
            json={
                "category": "SHELTER",
                "latitude": 36.2040,
                "longitude": 36.1630,
                "affected_people": 6,
                "has_infants": True,
                "description": "Çadır talebi",
            },
        )
        assert created.status_code == 201
        req_id = created.json()["id"]
        trk_code = created.json()["tracking_code"]

        # Carrier role is rejected on coordinator review with 403 FORBIDDEN
        forbidden = client.patch(
            f"/api/v1/requests/{req_id}/review",
            json={"decision": "VERIFIED"},
            headers={"X-API-Key": "aflos-key-carrier2"},
        )
        assert forbidden.status_code == 403
        assert forbidden.json()["code"] == "FORBIDDEN"

        # Invalid API key is rejected with 401 UNAUTHENTICATED
        unauth = client.patch(
            f"/api/v1/requests/{req_id}/review",
            json={"decision": "VERIFIED"},
            headers={"X-API-Key": "invalid-key"},
        )
        assert unauth.status_code == 401
        assert unauth.json()["code"] == "UNAUTHENTICATED"

        # Coordinator verifies request and records actor_id in AuditEntry
        verified = client.patch(
            f"/api/v1/requests/{req_id}/review",
            json={"decision": "VERIFIED", "reason": "Field confirmed"},
            headers={"X-API-Key": "aflos-key-coordinator"},
        )
        assert verified.status_code == 200
        assert verified.json()["lifecycle_state"] == "VERIFIED"

        with api_app.state.session_factory() as session:
            audit = session.scalar(
                select(AuditEntry).where(
                    AuditEntry.action == "AID_REQUEST_VERIFIED",
                )
            )
            assert audit is not None
            assert audit.actor_id == seed_uuid("user:coord-1")

        # Coordinator dispatches vehicle to the newly verified AidRequest
        dispatched = client.post(
            "/api/v1/dispatch",
            json={
                "vehicle_id": str(seed_uuid("veh:4")),
                "target_zone_id": str(seed_uuid("zone:hatay")),
                "time_slot_id": str(seed_uuid("slot:hatay-am")),
                "source_warehouse_id": str(seed_uuid("wh:hatay")),
                "aid_request_id": req_id,
            },
            headers={"X-API-Key": "aflos-key-coordinator"},
        )
        assert dispatched.status_code == 201

        # Citizen tracking reflects DISPATCHED state immediately
        tracked = client.get(f"/api/v1/requests/track/{trk_code}")
        assert tracked.status_code == 200
        assert tracked.json()["lifecycle_state"] == "DISPATCHED"

        # Combined OpenAPI schema generates cleanly with all routes + security schemes
        openapi = client.get("/openapi.json")
        assert openapi.status_code == 200
        paths = openapi.json()["paths"]
        assert "/api/v1/requests" in paths
        assert "/api/v1/map/layers" in paths
        assert "/api/v1/dispatch" in paths
        assert "/api/v1/warehouses" in paths
        assert "/api/v1/auth/token" in paths
