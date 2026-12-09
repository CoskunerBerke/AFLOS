"""End-to-end Sprint 3 workflow, negative, and boundary QA tests."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.db.seeds import seed_uuid
from app.main import create_app
from app.models.entities import (
    AuditEntry,
    HandoverProof,
    TimeSlot,
    UserAccount,
    Warehouse,
)


@pytest.fixture()
def api_app(tmp_path: Path) -> FastAPI:
    """Isolated file-backed SQLite FastAPI app seeded with Sprint 3 MVP data."""
    db_path = tmp_path / "aflos_e2e_sprint3.db"
    return create_app(f"sqlite:///{db_path}", seed_on_startup=True)


@pytest.fixture()
def client(api_app: FastAPI) -> Iterator[TestClient]:
    """FastAPI TestClient bound to the seeded test database."""
    with TestClient(api_app) as test_client:
        yield test_client


def _coord_headers() -> dict[str, str]:
    return {"X-API-Key": "aflos-key-coordinator"}


def _carrier_bearer_headers(api_app: FastAPI, carrier_id: str) -> dict[str, str]:
    with api_app.state.session_factory() as session:
        carrier = session.get(UserAccount, uuid.UUID(carrier_id))
        assert carrier is not None
        token, _ = create_access_token(carrier)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.api
@pytest.mark.rbac
def test_e2e_full_aid_request_to_delivery_and_tracking_flow(
    client: TestClient,
    api_app: FastAPI,
) -> None:
    """E2E: Intake -> Triage -> Coordinator Review -> Dispatch -> Delivery -> Tracking."""
    # 1. Citizen submits critical medical aid request (auto-triaged)
    create_resp = client.post(
        "/api/v1/requests",
        json={
            "category": "MEDICAL",
            "latitude": 36.2038,
            "longitude": 36.1625,
            "affected_people": 15,
            "has_infants": True,
            "has_elderly": True,
            "has_injured": True,
            "address": "Atatürk Cad. No:12 Antakya/Hatay",
            "description": "Enkaz çevresi acil tıbbi malzeme ve insülin ihtiyacı",
            "contact_phone": "+90 555 987 65 43",
            "items": [
                {
                    "item_name": "Acil Müdahale Çantası",
                    "quantity": 4,
                    "unit": "adet",
                }
            ],
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    req_id = created["id"]
    tracking_code = created["tracking_code"]

    assert tracking_code.startswith("AFLOS-TRK-")
    assert created["lifecycle_state"] == "PENDING"
    assert created["review_status"] == "PENDING_VERIFICATION"
    assert created["triage"]["priority_score"] == 100
    assert created["triage"]["urgency_score"] == 10.0
    assert created["triage"]["priority_band"] == "CRITICAL"
    assert created["triage"]["severity_color"] == "red"

    # 2. Public tracking query immediately after intake (PII must remain hidden)
    track_pending = client.get(f"/api/v1/requests/track/{tracking_code}")
    assert track_pending.status_code == 200
    assert track_pending.json()["lifecycle_state"] == "PENDING"
    assert "contact_phone" not in track_pending.json()

    # 3. Coordinator verifies the aid request
    review_resp = client.patch(
        f"/api/v1/requests/{req_id}/review",
        json={"decision": "VERIFIED", "reason": "Saha ekibi tarafından teyit edildi."},
        headers=_coord_headers(),
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["lifecycle_state"] == "VERIFIED"
    assert review_resp.json()["review_status"] == "VERIFIED"

    # 4. Coordinator creates a dispatch order linked to the verified request
    dispatch_resp = client.post(
        "/api/v1/dispatch",
        json={
            "vehicle_id": str(seed_uuid("veh:4")),
            "target_zone_id": str(seed_uuid("zone:hatay")),
            "time_slot_id": str(seed_uuid("slot:hatay-am")),
            "source_warehouse_id": str(seed_uuid("wh:hatay")),
            "aid_request_id": req_id,
        },
        headers=_coord_headers(),
    )
    assert dispatch_resp.status_code == 201, dispatch_resp.text
    dispatch_data = dispatch_resp.json()
    shipment_id = dispatch_data["id"]
    carrier_id = dispatch_data["carrier_id"]
    assert dispatch_data["status"] == "ASSIGNED"

    # Tracking code now reflects DISPATCHED
    track_dispatched = client.get(f"/api/v1/requests/track/{tracking_code}")
    assert track_dispatched.status_code == 200
    assert track_dispatched.json()["lifecycle_state"] == "DISPATCHED"

    # 5. Assigned carrier executes delivery lifecycle (ASSIGNED -> IN_TRANSIT -> DELIVERED)
    carrier_headers = _carrier_bearer_headers(api_app, carrier_id)

    transit_resp = client.patch(
        f"/api/v1/missions/{shipment_id}/status",
        json={"status": "IN_TRANSIT", "note": "Hatay ana depodan çıkış yapıldı"},
        headers=carrier_headers,
    )
    assert transit_resp.status_code == 200
    assert transit_resp.json()["status"] == "IN_TRANSIT"

    deliver_resp = client.patch(
        f"/api/v1/missions/{shipment_id}/status",
        json={
            "status": "DELIVERED",
            "proof_method": "SIGNED_QR",
            "proof_hash": "sha256:e2e-sprint3-delivery-proof-001",
            "note": "Bölge sorumlusuna teslim edildi",
        },
        headers=carrier_headers,
    )
    assert deliver_resp.status_code == 200
    assert deliver_resp.json()["status"] == "DELIVERED"

    # 6. Citizen queries tracking code after driver delivery
    track_after_delivery = client.get(f"/api/v1/requests/track/{tracking_code}")
    assert track_after_delivery.status_code == 200
    assert track_after_delivery.json()["id"] == req_id
    assert track_after_delivery.json()["lifecycle_state"] == "DISPATCHED"

    with api_app.state.session_factory() as session:
        proof = session.scalar(
            select(HandoverProof).where(
                HandoverProof.shipment_id == uuid.UUID(shipment_id)
            )
        )
        assert proof is not None
        assert proof.server_verified is True

        actions = set(session.scalars(select(AuditEntry.action)).all())
        assert {
            "AID_REQUEST_SUBMITTED",
            "AID_REQUEST_VERIFIED",
            "DISPATCH_CREATED",
            "SHIPMENT_STATUS_UPDATED",
        }.issubset(actions)


@pytest.mark.api
def test_e2e_rejects_dispatch_for_unverified_and_rejected_requests(
    client: TestClient,
    api_app: FastAPI,
) -> None:
    """Negative: Pending or rejected requests cannot be dispatched; rejected is terminal."""
    pending_resp = client.post(
        "/api/v1/requests",
        json={
            "category": "WATER",
            "latitude": 36.2050,
            "longitude": 36.1640,
            "affected_people": 4,
            "address": "Harbiye Mah.",
        },
    )
    assert pending_resp.status_code == 201
    req_id = pending_resp.json()["id"]
    slot_id = seed_uuid("slot:hatay-am")

    with api_app.state.session_factory() as session:
        slot_before = session.get(TimeSlot, slot_id)
        assert slot_before is not None
        initial_assigned = slot_before.assigned_vehicles

    unverified_dispatch = client.post(
        "/api/v1/dispatch",
        json={
            "vehicle_id": str(seed_uuid("veh:4")),
            "target_zone_id": str(seed_uuid("zone:hatay")),
            "time_slot_id": str(slot_id),
            "aid_request_id": req_id,
        },
        headers=_coord_headers(),
    )
    assert unverified_dispatch.status_code in {400, 409}

    with api_app.state.session_factory() as session:
        slot_after = session.get(TimeSlot, slot_id)
        assert slot_after is not None
        assert slot_after.assigned_vehicles == initial_assigned

    reject_resp = client.patch(
        f"/api/v1/requests/{req_id}/review",
        json={"decision": "REJECTED", "reason": "Mükerrer / geçersiz kayıt"},
        headers=_coord_headers(),
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["lifecycle_state"] == "REJECTED"

    reverify_resp = client.patch(
        f"/api/v1/requests/{req_id}/review",
        json={"decision": "VERIFIED", "reason": "Sonradan onay denemesi"},
        headers=_coord_headers(),
    )
    assert reverify_resp.status_code == 409
    assert reverify_resp.json()["code"] == "ERR_INVALID_STATE_TRANSITION"


@pytest.mark.api
@pytest.mark.rbac
def test_e2e_rbac_ownership_and_illegal_mission_transitions(
    client: TestClient,
) -> None:
    """Negative: Enforces RBAC roles, carrier ownership, and valid mission transitions."""
    ship2_id = seed_uuid("ship:2")

    assert (
        client.patch(
            f"/api/v1/missions/{ship2_id}/status",
            json={"status": "IN_TRANSIT"},
        ).status_code
        == 401
    )

    wrong_carrier = client.patch(
        f"/api/v1/missions/{ship2_id}/status",
        json={"status": "IN_TRANSIT"},
        headers={"X-API-Key": "aflos-key-carrier1"},
    )
    assert wrong_carrier.status_code == 403

    illegal_jump = client.patch(
        f"/api/v1/missions/{ship2_id}/status",
        json={"status": "DELIVERED"},
        headers={"X-API-Key": "aflos-key-carrier2"},
    )
    assert illegal_jump.status_code == 400
    assert illegal_jump.json()["code"] == "INVALID_STATE_TRANSITION"

    missing_track = client.get("/api/v1/requests/track/AFLOS-TRK-99999999")
    assert missing_track.status_code == 404
    assert missing_track.json()["code"] == "ERR_TRACKING_CODE_NOT_FOUND"


@pytest.mark.api
def test_e2e_boundary_conditions_geo_triage_and_warehouse_capacity(
    client: TestClient,
    api_app: FastAPI,
) -> None:
    """Boundary: Min triage input, geo bounds, and exact warehouse capacity limits."""
    min_req = client.post(
        "/api/v1/requests",
        json={
            "category": "WATER",
            "latitude": 36.2010,
            "longitude": 36.1610,
            "affected_people": 1,
        },
    )
    assert min_req.status_code == 201
    score = min_req.json()["triage"]["priority_score"]
    assert 0 < score < 50

    zero_people = client.post(
        "/api/v1/requests",
        json={
            "category": "WATER",
            "latitude": 36.2010,
            "longitude": 36.1610,
            "affected_people": 0,
        },
    )
    assert zero_people.status_code == 422

    out_of_bounds = client.post(
        "/api/v1/requests",
        json={
            "category": "WATER",
            "latitude": 51.5074,
            "longitude": -0.1278,
            "affected_people": 2,
        },
    )
    assert out_of_bounds.status_code == 400
    assert out_of_bounds.json()["code"] == "ERR_GEO_OUT_OF_BOUNDS"

    wh_hatay_id = seed_uuid("wh:hatay")
    wh_headers = {"X-API-Key": "aflos-key-warehouse"}

    exact_fill = client.post(
        f"/api/v1/warehouses/{wh_hatay_id}/capacity/reserve",
        json={"volume_m3": 315, "reason": "BOUNDARY_EXACT_CAPACITY"},
        headers=wh_headers,
    )
    assert exact_fill.status_code == 200
    assert exact_fill.json()["warehouse"]["occupancy_percent"] == 100.0

    overflow = client.post(
        f"/api/v1/warehouses/{wh_hatay_id}/capacity/reserve",
        json={"volume_m3": 1, "reason": "BOUNDARY_OVERFLOW"},
        headers=wh_headers,
    )
    assert overflow.status_code == 409
    assert overflow.json()["code"] == "CAPACITY_EXCEEDED"

    with api_app.state.session_factory() as session:
        wh = session.get(Warehouse, wh_hatay_id)
        assert wh is not None
        assert Decimal(wh.used_capacity_m3) == Decimal("500.00")