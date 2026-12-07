"""API, RBAC, dispatch lifecycle, and warehouse capacity integration tests."""

from __future__ import annotations

import uuid
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import DEFAULT_DEMO_PASSWORD, create_access_token
from app.db.seeds import seed_uuid
from app.main import create_app
from app.models.entities import (
    AidNeed,
    AidRequest,
    AuditEntry,
    HandoverProof,
    StockReservation,
    TimeSlot,
    UserAccount,
    Warehouse,
)


@pytest.fixture()
def api_app(tmp_path: Path):
    """Create an isolated FastAPI app backed by a file-based seeded SQLite DB."""
    db_file = tmp_path / "api_test.db"
    application = create_app(f"sqlite:///{db_file}", seed_on_startup=True)
    return application


@pytest.fixture()
def client(api_app):
    """TestClient bound to the isolated seeded app."""
    with TestClient(api_app) as test_client:
        yield test_client


def _auth_headers(api_key: str) -> dict[str, str]:
    return {"X-API-Key": api_key}


def _bearer_headers(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/token",
        json={"email": email, "password": DEFAULT_DEMO_PASSWORD},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Health & Authentication / RBAC
# ---------------------------------------------------------------------------
@pytest.mark.rbac
def test_health_endpoint_is_accessible(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "version": "0.3.0-mvp"}


@pytest.mark.rbac
def test_login_with_seeded_coordinator_and_read_me(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/token",
        json={"email": "coordinator@aflos.org", "password": DEFAULT_DEMO_PASSWORD},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["role"] == "COORDINATOR"
    assert data["user"]["email"] == "coordinator@aflos.org"

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["role"] == "COORDINATOR"
    assert me.json()["full_name"] == "Kaan Kılınç"


@pytest.mark.rbac
@pytest.mark.parametrize(
    "email,password",
    [
        ("coordinator@aflos.org", "wrong-password"),
        ("nonexistent@aflos.org", DEFAULT_DEMO_PASSWORD),
    ],
)
def test_login_invalid_credentials_returns_401(
    client: TestClient, email: str, password: str
) -> None:
    resp = client.post(
        "/api/v1/auth/token", json={"email": email, "password": password}
    )
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHENTICATED"


@pytest.mark.rbac
def test_tampered_expired_and_missing_tokens_return_401(
    client: TestClient, api_app
) -> None:
    # Missing credentials
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/warehouses").status_code == 401

    # Tampered JWT
    headers = _bearer_headers(client, "coordinator@aflos.org")
    tampered = headers["Authorization"][:-4] + "XXXX"
    r_tampered = client.get("/api/v1/auth/me", headers={"Authorization": tampered})
    assert r_tampered.status_code == 401

    # Malformed token
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"}
        ).status_code
        == 401
    )

    # Expired JWT
    with api_app.state.session_factory() as session:
        user = session.get(UserAccount, seed_uuid("user:coord-1"))
        assert user is not None
        expired_token, _ = create_access_token(user, expires_in=-10)
    r_expired = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert r_expired.status_code == 401
    assert "expired" in r_expired.json()["detail"].lower()

    # Invalid API key
    r_bad_key = client.get(
        "/api/v1/auth/me", headers={"X-API-Key": "invalid-api-key"}
    )
    assert r_bad_key.status_code == 401


@pytest.mark.rbac
def test_api_key_authentication_for_multiple_roles(client: TestClient) -> None:
    for key, expected_role in [
        ("aflos-key-coordinator", "COORDINATOR"),
        ("aflos-key-carrier2", "CARRIER"),
        ("aflos-key-warehouse", "WAREHOUSE_STAFF"),
        ("aflos-key-reporter", "REPORTER"),
    ]:
        r = client.get("/api/v1/auth/me", headers=_auth_headers(key))
        assert r.status_code == 200
        assert r.json()["role"] == expected_role


@pytest.mark.rbac
def test_rbac_blocks_unauthorized_roles_across_endpoints(client: TestClient) -> None:
    dispatch_payload = {
        "vehicle_id": str(seed_uuid("veh:3")),
        "target_zone_id": str(seed_uuid("zone:gaziantep")),
        "time_slot_id": str(seed_uuid("slot:gaziantep-pm")),
    }
    ship2_id = seed_uuid("ship:2")
    wh_hatay_id = seed_uuid("wh:hatay")

    # REPORTER is blocked from dispatch, mission status, and capacity mutations
    rep = _auth_headers("aflos-key-reporter")
    assert (
        client.post(
            "/api/v1/dispatch", json=dispatch_payload, headers=rep
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/missions/{ship2_id}/status",
            json={"status": "IN_TRANSIT"},
            headers=rep,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/warehouses/{wh_hatay_id}/capacity/reserve",
            json={"volume_m3": 10},
            headers=rep,
        ).status_code
        == 403
    )

    # CARRIER cannot create dispatches or mutate warehouse capacity
    car = _auth_headers("aflos-key-carrier2")
    assert (
        client.post(
            "/api/v1/dispatch", json=dispatch_payload, headers=car
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/warehouses/{wh_hatay_id}/capacity/reserve",
            json={"volume_m3": 10},
            headers=car,
        ).status_code
        == 403
    )

    # WAREHOUSE_STAFF cannot create dispatches or update mission status
    wh = _auth_headers("aflos-key-warehouse")
    assert (
        client.post(
            "/api/v1/dispatch", json=dispatch_payload, headers=wh
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/missions/{ship2_id}/status",
            json={"status": "IN_TRANSIT"},
            headers=wh,
        ).status_code
        == 403
    )


# ---------------------------------------------------------------------------
# US-04 — Dispatch Order Creation & Listing
# ---------------------------------------------------------------------------
@pytest.mark.api
def test_coordinator_creates_dispatch_books_slot_and_logs_audit(
    client: TestClient, api_app
) -> None:
    headers = _bearer_headers(client, "coordinator@aflos.org")
    slot_id = seed_uuid("slot:gaziantep-pm")
    payload = {
        "vehicle_id": str(seed_uuid("veh:3")),
        "target_zone_id": str(seed_uuid("zone:gaziantep")),
        "time_slot_id": str(slot_id),
    }

    resp = client.post("/api/v1/dispatch", json=payload, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "ASSIGNED"
    assert data["carrier_id"] == str(seed_uuid("user:carrier-3"))
    assert data["vehicle_plate"] == "27 AFL 303"
    assert data["target_zone_name"] == "Gaziantep - Nurdağı"

    with api_app.state.session_factory() as session:
        slot = session.get(TimeSlot, slot_id)
        assert slot is not None
        assert slot.assigned_vehicles == 1

        audit = session.execute(
            select(AuditEntry).where(
                AuditEntry.entity_id == uuid.UUID(data["id"]),
                AuditEntry.action == "DISPATCH_CREATED",
            )
        ).scalar_one_or_none()
        assert audit is not None
        assert audit.actor_id == seed_uuid("user:coord-1")


@pytest.mark.api
def test_create_dispatch_with_items_and_verified_aid_request(
    client: TestClient, api_app
) -> None:
    headers = _auth_headers("aflos-key-coordinator")
    req_id = seed_uuid("req:2")  # VERIFIED AidRequest in Hatay
    need_id = seed_uuid("need:1")
    stock_id = seed_uuid("stock:1")
    payload = {
        "vehicle_id": str(seed_uuid("veh:4")),  # Mustafa Çebin (carrier-4)
        "target_zone_id": str(seed_uuid("zone:hatay")),
        "time_slot_id": str(seed_uuid("slot:hatay-am")),
        "source_warehouse_id": str(seed_uuid("wh:hatay")),
        "aid_request_id": str(req_id),
        "items": [
            {
                "aid_need_id": str(need_id),
                "pledged_quantity": "25.00",
                "stock_item_id": str(stock_id),
            }
        ],
    }

    resp = client.post("/api/v1/dispatch", json=payload, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert len(data["items"]) == 1
    assert Decimal(data["items"][0]["pledged_quantity"]) == Decimal("25.00")
    assert len(data["items"][0]["reservation_ids"]) == 1

    with api_app.state.session_factory() as session:
        req = session.get(AidRequest, req_id)
        assert req is not None
        assert req.lifecycle_state == "DISPATCHED"

        need = session.get(AidNeed, need_id)
        assert need is not None
        assert Decimal(need.reserved_quantity) == Decimal("125.00")


@pytest.mark.api
def test_create_dispatch_validation_and_error_cases(
    client: TestClient, api_app
) -> None:
    headers = _auth_headers("aflos-key-coordinator")

    # Cross-zone TimeSlot mismatch -> 400 and no slot booked
    resp_mismatch = client.post(
        "/api/v1/dispatch",
        json={
            "vehicle_id": str(seed_uuid("veh:3")),
            "target_zone_id": str(seed_uuid("zone:gaziantep")),
            "time_slot_id": str(seed_uuid("slot:malatya-pm")),
        },
        headers=headers,
    )
    assert resp_mismatch.status_code == 400
    with api_app.state.session_factory() as session:
        slot = session.get(TimeSlot, seed_uuid("slot:malatya-pm"))
        assert slot is not None and slot.assigned_vehicles == 0

    # Non-existent vehicle / zone / slot -> 404
    missing_id = str(uuid.uuid4())
    assert (
        client.post(
            "/api/v1/dispatch",
            json={
                "vehicle_id": missing_id,
                "target_zone_id": str(seed_uuid("zone:gaziantep")),
                "time_slot_id": str(seed_uuid("slot:gaziantep-pm")),
            },
            headers=headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/dispatch",
            json={
                "vehicle_id": str(seed_uuid("veh:3")),
                "target_zone_id": missing_id,
                "time_slot_id": str(seed_uuid("slot:gaziantep-pm")),
            },
            headers=headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/dispatch",
            json={
                "vehicle_id": str(seed_uuid("veh:3")),
                "target_zone_id": str(seed_uuid("zone:gaziantep")),
                "time_slot_id": missing_id,
            },
            headers=headers,
        ).status_code
        == 404
    )

    # Full TimeSlot -> 409 SLOT_CAPACITY_EXCEEDED
    with api_app.state.session_factory() as session:
        slot = session.get(TimeSlot, seed_uuid("slot:adana-pm"))
        assert slot is not None
        slot.assigned_vehicles = slot.max_vehicles
        session.commit()

    resp_full = client.post(
        "/api/v1/dispatch",
        json={
            "vehicle_id": str(seed_uuid("veh:5")),
            "target_zone_id": str(seed_uuid("zone:adana")),
            "time_slot_id": str(seed_uuid("slot:adana-pm")),
        },
        headers=headers,
    )
    assert resp_full.status_code == 409
    assert resp_full.json()["code"] == "SLOT_CAPACITY_EXCEEDED"


@pytest.mark.api
def test_list_and_get_dispatches_respects_carrier_scoping(
    client: TestClient,
) -> None:
    coord_resp = client.get(
        "/api/v1/dispatch", headers=_auth_headers("aflos-key-coordinator")
    )
    assert coord_resp.status_code == 200
    assert coord_resp.json()["total"] == 2  # ship:1 and ship:2

    # Carrier 2 only sees ship:2 (their own assignment), blocked from ship:1
    c2_headers = _auth_headers("aflos-key-carrier2")
    c2_list = client.get("/api/v1/dispatch", headers=c2_headers)
    assert c2_list.status_code == 200
    assert c2_list.json()["total"] == 1
    assert c2_list.json()["items"][0]["id"] == str(seed_uuid("ship:2"))

    assert (
        client.get(
            f"/api/v1/dispatch/{seed_uuid('ship:2')}", headers=c2_headers
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/dispatch/{seed_uuid('ship:1')}", headers=c2_headers
        ).status_code
        == 403
    )


# ---------------------------------------------------------------------------
# US-05 — Carrier Mission Status Lifecycle
# ---------------------------------------------------------------------------
@pytest.mark.api
def test_carrier_completes_delivery_and_consumes_reservations(
    client: TestClient, api_app
) -> None:
    ship2_id = seed_uuid("ship:2")  # Assigned to carrier-2, status=ASSIGNED
    c2_headers = _bearer_headers(client, "carrier2@aflos.org")

    # Lowercase transition normalized -> IN_TRANSIT
    r1 = client.patch(
        f"/api/v1/missions/{ship2_id}/status",
        json={"status": "in_transit", "note": "Departed Kahramanmaraş depot"},
        headers=c2_headers,
    )
    assert r1.status_code == 200
    assert r1.json()["status"] == "IN_TRANSIT"

    # Deliver with HandoverProof
    r2 = client.patch(
        f"/api/v1/missions/{ship2_id}/status",
        json={
            "status": "DELIVERED",
            "proof_method": "SIGNED_QR",
            "proof_hash": "sha256:qr-proof-ship2-001",
            "note": "Delivered at Onikişubat distribution tent",
        },
        headers=c2_headers,
    )
    assert r2.status_code == 200
    assert r2.json()["status"] == "DELIVERED"
    assert (
        Decimal(r2.json()["items"][0]["actual_delivered_quantity"])
        == Decimal("30.00")
    )

    with api_app.state.session_factory() as session:
        res = session.get(StockReservation, seed_uuid("res:2"))
        assert res is not None and res.status == "CONSUMED"

        need4 = session.get(AidNeed, seed_uuid("need:4"))
        assert need4 is not None
        assert Decimal(need4.reserved_quantity) == Decimal("0.00")
        assert Decimal(need4.delivered_quantity) == Decimal("210.00")

        proof = session.execute(
            select(HandoverProof).where(HandoverProof.shipment_id == ship2_id)
        ).scalar_one_or_none()
        assert proof is not None
        assert proof.server_verified is True

        audit = session.execute(
            select(AuditEntry).where(
                AuditEntry.entity_id == ship2_id,
                AuditEntry.action == "SHIPMENT_STATUS_UPDATED",
            )
        ).scalars().all()
        assert len(audit) == 2


@pytest.mark.api
def test_mission_status_ownership_and_illegal_transitions(
    client: TestClient,
) -> None:
    ship2_id = seed_uuid("ship:2")  # carrier-2
    c1_headers = _auth_headers("aflos-key-carrier1")
    c2_headers = _auth_headers("aflos-key-carrier2")

    # Wrong carrier cannot mutate ship:2
    assert (
        client.patch(
            f"/api/v1/missions/{ship2_id}/status",
            json={"status": "EN_ROUTE"},
            headers=c1_headers,
        ).status_code
        == 403
    )

    # Illegal jump ASSIGNED -> DELIVERED
    r_jump = client.patch(
        f"/api/v1/missions/{ship2_id}/status",
        json={"status": "DELIVERED"},
        headers=c2_headers,
    )
    assert r_jump.status_code == 400
    assert r_jump.json()["code"] == "INVALID_STATE_TRANSITION"

    # No-op ASSIGNED -> ASSIGNED rejected
    r_noop = client.patch(
        f"/api/v1/missions/{ship2_id}/status",
        json={"status": "ASSIGNED"},
        headers=c2_headers,
    )
    assert r_noop.status_code == 400

    # Valid EN_ROUTE (lowercase) -> DELIVERED -> illegal revert to IN_TRANSIT
    assert (
        client.patch(
            f"/api/v1/missions/{ship2_id}/status",
            json={"status": "en_route"},
            headers=c2_headers,
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/missions/{ship2_id}/status",
            json={"status": "DELIVERED"},
            headers=c2_headers,
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/missions/{ship2_id}/status",
            json={"status": "IN_TRANSIT"},
            headers=c2_headers,
        ).status_code
        == 400
    )

    # Unknown mission UUID -> 404
    assert (
        client.patch(
            f"/api/v1/missions/{uuid.uuid4()}/status",
            json={"status": "IN_TRANSIT"},
            headers=c2_headers,
        ).status_code
        == 404
    )


@pytest.mark.api
def test_mission_cancellation_releases_slot_and_stock_reservations(
    client: TestClient, api_app
) -> None:
    ship2_id = seed_uuid("ship:2")
    coord_headers = _auth_headers("aflos-key-coordinator")

    resp = client.patch(
        f"/api/v1/missions/{ship2_id}/status",
        json={"status": "CANCELLED", "note": "Route blocked by landslide"},
        headers=coord_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "CANCELLED"

    with api_app.state.session_factory() as session:
        slot = session.get(TimeSlot, seed_uuid("slot:maras-am"))
        assert slot is not None
        assert slot.assigned_vehicles == 0

        res = session.get(StockReservation, seed_uuid("res:2"))
        assert res is not None
        assert res.status == "RELEASED"


# ---------------------------------------------------------------------------
# US-10 — Warehouse Capacity Control
# ---------------------------------------------------------------------------
@pytest.mark.api
def test_list_and_get_warehouse_capacities(client: TestClient) -> None:
    headers = _auth_headers("aflos-key-reporter")
    resp = client.get("/api/v1/warehouses", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 5

    wh_hatay_id = seed_uuid("wh:hatay")
    hatay_resp = client.get(
        f"/api/v1/warehouses/{wh_hatay_id}/capacity", headers=headers
    )
    assert hatay_resp.status_code == 200
    hatay = hatay_resp.json()
    assert Decimal(hatay["max_capacity_m3"]) == Decimal("500.00")
    assert Decimal(hatay["used_capacity_m3"]) == Decimal("185.00")
    assert Decimal(hatay["available_capacity_m3"]) == Decimal("315.00")
    assert hatay["occupancy_percent"] == 37.0

    # Unknown warehouse UUID -> 404
    assert (
        client.get(
            f"/api/v1/warehouses/{uuid.uuid4()}/capacity", headers=headers
        ).status_code
        == 404
    )


@pytest.mark.api
def test_warehouse_reserve_boundary_overflow_and_release(
    client: TestClient, api_app
) -> None:
    wh_headers = _bearer_headers(client, "warehouse.hatay@aflos.org")
    wh_hatay_id = seed_uuid("wh:hatay")

    # Reserve 100 m3 -> used becomes 285 m3
    r1 = client.post(
        f"/api/v1/warehouses/{wh_hatay_id}/capacity/reserve",
        json={"volume_m3": 100, "reason": "WINTER_TENT_INTAKE"},
        headers=wh_headers,
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["status"] == "APPROVED"
    assert Decimal(b1["warehouse"]["used_capacity_m3"]) == Decimal("285.00")
    assert b1["warehouse"]["version"] == 2

    # Overflow (216 m3 > 215 m3 remaining) -> 409 CAPACITY_EXCEEDED, DB unchanged
    r_over = client.post(
        f"/api/v1/warehouses/{wh_hatay_id}/capacity/reserve",
        json={"volume_m3": 216, "reason": "OVERFLOW_TEST"},
        headers=wh_headers,
    )
    assert r_over.status_code == 409
    assert r_over.json()["code"] == "CAPACITY_EXCEEDED"

    # Boundary exact fill (215 m3) -> 100.0%
    r_exact = client.post(
        f"/api/v1/warehouses/{wh_hatay_id}/capacity/reserve",
        json={"volume_m3": 215, "reason": "EXACT_FILL"},
        headers=wh_headers,
    )
    assert r_exact.status_code == 200
    assert r_exact.json()["warehouse"]["occupancy_percent"] == 100.0

    # Release 50 m3 -> used becomes 450 m3
    r_rel = client.post(
        f"/api/v1/warehouses/{wh_hatay_id}/capacity/release",
        json={"volume_m3": 50, "reason": "CARGO_DISPATCH"},
        headers=wh_headers,
    )
    assert r_rel.status_code == 200
    assert Decimal(r_rel.json()["warehouse"]["used_capacity_m3"]) == Decimal("450.00")

    # Release more than used -> 409
    r_rel_over = client.post(
        f"/api/v1/warehouses/{wh_hatay_id}/capacity/release",
        json={"volume_m3": 500, "reason": "EXCESS_RELEASE"},
        headers=wh_headers,
    )
    assert r_rel_over.status_code == 409

    # Audit trail persisted for reserve/release
    with api_app.state.session_factory() as session:
        audits = session.execute(
            select(AuditEntry).where(AuditEntry.entity_id == wh_hatay_id)
        ).scalars().all()
        assert len(audits) == 3  # 2 successful reserves + 1 release


@pytest.mark.api
def test_warehouse_transfer_and_invalid_volume_validation(
    client: TestClient,
) -> None:
    wh_headers = _auth_headers("aflos-key-warehouse")
    adana_id = seed_uuid("wh:adana")    # used=320, max=1000
    malatya_id = seed_uuid("wh:malatya")  # used=120, max=350

    r_tx = client.post(
        "/api/v1/warehouses/capacity/transfer",
        json={
            "source_warehouse_id": str(adana_id),
            "target_warehouse_id": str(malatya_id),
            "volume_m3": 50,
        },
        headers=wh_headers,
    )
    assert r_tx.status_code == 200
    body = r_tx.json()
    assert Decimal(body["source"]["used_capacity_m3"]) == Decimal("270.00")
    assert Decimal(body["target"]["used_capacity_m3"]) == Decimal("170.00")

    # Same source and target -> 400 BAD_REQUEST
    r_same = client.post(
        "/api/v1/warehouses/capacity/transfer",
        json={
            "source_warehouse_id": str(adana_id),
            "target_warehouse_id": str(adana_id),
            "volume_m3": 10,
        },
        headers=wh_headers,
    )
    assert r_same.status_code == 400

    # Negative and zero volume -> 422
    for invalid_vol in [0, -10, -0.5]:
        r_bad = client.post(
            f"/api/v1/warehouses/{adana_id}/capacity/reserve",
            json={"volume_m3": invalid_vol, "reason": "BAD_INPUT"},
            headers=wh_headers,
        )
        assert r_bad.status_code == 422

    # Unknown warehouse on reserve -> 404
    assert (
        client.post(
            f"/api/v1/warehouses/{uuid.uuid4()}/capacity/reserve",
            json={"volume_m3": 10, "reason": "UNKNOWN"},
            headers=wh_headers,
        ).status_code
        == 404
    )
