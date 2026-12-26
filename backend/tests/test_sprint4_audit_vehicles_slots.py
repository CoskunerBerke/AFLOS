"""Integration tests for admin audit logs, fleet vehicles & time slots."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.seeds import SEED_BASE_TIME, seed_uuid
from app.main import create_app
from app.models.entities import AidZone, AuditEntry, TimeSlot


@pytest.fixture()
def api_app(tmp_path: Path):
    """Create an isolated FastAPI app backed by a seeded SQLite database."""
    db_file = tmp_path / "audit_vehicles_slots_test.db"
    return create_app(f"sqlite:///{db_file}", seed_on_startup=True)


@pytest.fixture()
def client(api_app):
    """TestClient bound to the isolated seeded FastAPI application."""
    with TestClient(api_app) as test_client:
        yield test_client


def _auth(api_key: str) -> dict[str, str]:
    return {"X-API-Key": api_key}


# ---------------------------------------------------------------------------
# GET /api/v1/admin/audit-logs (US-10)
# ---------------------------------------------------------------------------
@pytest.mark.rbac
@pytest.mark.api
def test_audit_logs_require_authentication(client: TestClient) -> None:
    resp = client.get("/api/v1/admin/audit-logs")
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHENTICATED"


@pytest.mark.rbac
@pytest.mark.api
@pytest.mark.parametrize(
    "api_key",
    [
        "aflos-key-coordinator",
        "aflos-key-carrier1",
        "aflos-key-warehouse",
        "aflos-key-field",
        "aflos-key-reporter",
    ],
)
def test_audit_logs_forbid_non_admin_roles(
    client: TestClient, api_key: str
) -> None:
    resp = client.get("/api/v1/admin/audit-logs", headers=_auth(api_key))
    assert resp.status_code == 403
    assert resp.json()["code"] == "FORBIDDEN"


@pytest.mark.api
def test_admin_reads_seeded_and_mutation_audit_logs(client: TestClient) -> None:
    # Trigger a warehouse capacity reservation audit record.
    wh_id = str(seed_uuid("wh:hatay"))
    reserve = client.post(
        f"/api/v1/warehouses/{wh_id}/capacity/reserve",
        json={"volume_m3": "10.00", "reason": "CAPACITY_AUDIT_INTAKE"},
        headers=_auth("aflos-key-warehouse"),
    )
    assert reserve.status_code == 200

    # Trigger a dispatch creation audit record.
    dispatch = client.post(
        "/api/v1/dispatch",
        json={
            "vehicle_id": str(seed_uuid("veh:3")),
            "target_zone_id": str(seed_uuid("zone:gaziantep")),
            "time_slot_id": str(seed_uuid("slot:gaziantep-pm")),
            "source_warehouse_id": str(seed_uuid("wh:gaziantep")),
            "items": [],
        },
        headers=_auth("aflos-key-coordinator"),
    )
    assert dispatch.status_code == 201
    mission_id = dispatch.json()["id"]

    resp = client.get(
        "/api/v1/admin/audit-logs",
        headers=_auth("aflos-key-admin"),
    )
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "no-store"

    body = resp.json()
    assert body["page"] == 1
    assert body["page_size"] == 20
    assert body["total"] >= 3
    assert body["has_more"] is False

    actions = [item["action"] for item in body["items"]]
    assert "DISPATCH_CREATED" in actions
    dispatch_entry = next(
        i for i in body["items"] if i["action"] == "DISPATCH_CREATED"
    )
    assert dispatch_entry["entity_id"] == mission_id
    assert dispatch_entry["actor_role"] == "COORDINATOR"
    assert dispatch_entry["actor_name"] == "Kaan Kılınç"


@pytest.mark.api
def test_audit_logs_filters_pagination_and_sorting(
    client: TestClient, api_app
) -> None:
    base = datetime(2026, 12, 10, 10, 0, 0, tzinfo=timezone.utc)
    custom_entity = uuid.uuid4()
    with api_app.state.session_factory() as db:
        for idx in range(4):
            db.add(
                AuditEntry(
                    actor_id=(
                        None if idx == 0 else seed_uuid("user:admin-1")
                    ),
                    entity_type="SystemCheck",
                    entity_id=custom_entity,
                    action="CUSTOM_EVENT",
                    occurred_at=base + timedelta(minutes=idx * 5),
                    payload={"seq": idx},
                )
            )
        db.commit()

    # Action + entity_type + entity_id filters with ascending sort & pagination.
    page1 = client.get(
        "/api/v1/admin/audit-logs",
        params={
            "action": "custom_event",
            "entity_type": "systemcheck",
            "entity_id": str(custom_entity),
            "sort_order": "asc",
            "page": 1,
            "page_size": 2,
        },
        headers=_auth("aflos-key-admin"),
    )
    assert page1.status_code == 200
    d1 = page1.json()
    assert d1["total"] == 4
    assert d1["has_more"] is True
    assert [i["payload"]["seq"] for i in d1["items"]] == [0, 1]
    assert d1["items"][0]["actor_role"] == "SYSTEM"
    assert d1["items"][0]["actor_name"] is None
    assert d1["items"][1]["actor_role"] == "ADMIN"

    page2 = client.get(
        "/api/v1/admin/audit-logs",
        params={
            "action": "CUSTOM_EVENT",
            "entity_id": str(custom_entity),
            "sort_order": "asc",
            "page": 2,
            "page_size": 2,
        },
        headers=_auth("aflos-key-admin"),
    )
    assert page2.status_code == 200
    d2 = page2.json()
    assert d2["has_more"] is False
    assert [i["payload"]["seq"] for i in d2["items"]] == [2, 3]

    # Actor filter + descending sort + inclusive from/to range.
    window = client.get(
        "/api/v1/admin/audit-logs",
        params={
            "actor_id": str(seed_uuid("user:admin-1")),
            "entity_id": str(custom_entity),
            "from": (base + timedelta(minutes=5)).isoformat(),
            "to": (base + timedelta(minutes=10)).isoformat(),
            "sort_order": "desc",
        },
        headers=_auth("aflos-key-admin"),
    )
    assert window.status_code == 200
    assert [i["payload"]["seq"] for i in window.json()["items"]] == [2, 1]


@pytest.mark.api
def test_audit_logs_rejects_invalid_time_range(client: TestClient) -> None:
    resp = client.get(
        "/api/v1/admin/audit-logs",
        params={
            "from": "2026-12-12T12:00:00Z",
            "to": "2026-12-11T12:00:00Z",
        },
        headers=_auth("aflos-key-admin"),
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "ERR_INVALID_TIME_RANGE"


@pytest.mark.api
def test_audit_logs_redacts_sensitive_payload_fields(
    client: TestClient, api_app
) -> None:
    entity_id = uuid.uuid4()
    with api_app.state.session_factory() as db:
        db.add(
            AuditEntry(
                actor_id=seed_uuid("user:admin-1"),
                entity_type="SecurityCheck",
                entity_id=entity_id,
                action="SENSITIVE_EVENT",
                occurred_at=SEED_BASE_TIME + timedelta(hours=3),
                payload={
                    "note": "visible-info",
                    "password": "secret-value",
                    "tc_kimlik_hash": "hash-secret",
                    "access_token": "jwt-secret",
                    "nested": {
                        "contact_phone": "+905551112233",
                        "api_key": "aflos-secret",
                        "safe": 42,
                    },
                    "history": [{"verification_code": "AFL-123456"}],
                },
            )
        )
        db.commit()

    resp = client.get(
        "/api/v1/admin/audit-logs",
        params={"entity_id": str(entity_id)},
        headers=_auth("aflos-key-admin"),
    )
    assert resp.status_code == 200
    payload = resp.json()["items"][0]["payload"]
    assert payload["note"] == "visible-info"
    assert payload["password"] == "[REDACTED]"
    assert payload["tc_kimlik_hash"] == "[REDACTED]"
    assert payload["access_token"] == "[REDACTED]"
    assert payload["nested"]["contact_phone"] == "[REDACTED]"
    assert payload["nested"]["api_key"] == "[REDACTED]"
    assert payload["nested"]["safe"] == 42
    assert payload["history"][0]["verification_code"] == "[REDACTED]"


@pytest.mark.api
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_audit_logs_endpoint_is_read_only(
    client: TestClient, method: str
) -> None:
    kwargs = {"headers": _auth("aflos-key-admin")}
    if method != "DELETE":
        kwargs["json"] = {}
    resp = client.request(method, "/api/v1/admin/audit-logs", **kwargs)
    assert resp.status_code == 405


# ---------------------------------------------------------------------------
# GET /api/v1/vehicles & GET /api/v1/vehicles/{vehicle_id} (US-04)
# ---------------------------------------------------------------------------
@pytest.mark.rbac
@pytest.mark.api
def test_vehicles_require_auth_and_forbid_reporter(client: TestClient) -> None:
    assert client.get("/api/v1/vehicles").status_code == 401
    resp = client.get("/api/v1/vehicles", headers=_auth("aflos-key-reporter"))
    assert resp.status_code == 403
    assert resp.json()["code"] == "FORBIDDEN"


@pytest.mark.api
def test_coordinator_lists_seeded_vehicles_with_live_availability(
    client: TestClient,
) -> None:
    resp = client.get("/api/v1/vehicles", headers=_auth("aflos-key-coordinator"))
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "no-store"

    body = resp.json()
    assert body["total"] == 5
    by_plate = {v["plate"]: v for v in body["items"]}
    assert by_plate["31 AFL 101"]["license_plate"] == "31 AFL 101"
    assert by_plate["31 AFL 101"]["is_available"] is False
    assert by_plate["31 AFL 101"]["active_mission_id"] is not None
    assert by_plate["46 AFL 202"]["is_available"] is False
    assert by_plate["27 AFL 303"]["is_available"] is True
    assert by_plate["27 AFL 303"]["active_mission_id"] is None
    assert by_plate["44 AFL 404"]["carrier_name"] == "Mustafa Çebin"
    assert by_plate["01 AFL 505"]["is_available"] is True


@pytest.mark.api
def test_vehicles_filters_and_invalid_type(client: TestClient) -> None:
    avail = client.get(
        "/api/v1/vehicles",
        params={"available_only": True},
        headers=_auth("aflos-key-admin"),
    )
    assert avail.status_code == 200
    assert avail.json()["total"] == 3
    assert all(v["is_available"] for v in avail.json()["items"])

    rigid = client.get(
        "/api/v1/vehicles",
        params={"vehicle_type": "rigid_truck", "min_capacity_m3": 40},
        headers=_auth("aflos-key-admin"),
    )
    assert rigid.status_code == 200
    assert rigid.json()["total"] == 1
    assert rigid.json()["items"][0]["plate"] == "44 AFL 404"

    empty = client.get(
        "/api/v1/vehicles",
        params={"min_capacity_m3": 999},
        headers=_auth("aflos-key-admin"),
    )
    assert empty.status_code == 200
    assert empty.json()["total"] == 0

    bad = client.get(
        "/api/v1/vehicles",
        params={"vehicle_type": "HELICOPTER"},
        headers=_auth("aflos-key-admin"),
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == "ERR_INVALID_VEHICLE_TYPE"


@pytest.mark.rbac
@pytest.mark.api
def test_carrier_vehicle_scoping_and_not_found(client: TestClient) -> None:
    own_list = client.get("/api/v1/vehicles", headers=_auth("aflos-key-carrier4"))
    assert own_list.status_code == 200
    assert own_list.json()["total"] == 1
    own_id = own_list.json()["items"][0]["id"]
    assert own_id == str(seed_uuid("veh:4"))

    own_detail = client.get(
        f"/api/v1/vehicles/{own_id}",
        headers=_auth("aflos-key-carrier4"),
    )
    assert own_detail.status_code == 200
    assert own_detail.json()["plate"] == "44 AFL 404"

    other_id = str(seed_uuid("veh:1"))
    forbidden = client.get(
        f"/api/v1/vehicles/{other_id}",
        headers=_auth("aflos-key-carrier4"),
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == "FORBIDDEN"

    missing = client.get(
        f"/api/v1/vehicles/{uuid.uuid4()}",
        headers=_auth("aflos-key-coordinator"),
    )
    assert missing.status_code == 404
    assert missing.json()["code"] == "NOT_FOUND"


@pytest.mark.api
def test_dispatch_flips_vehicle_availability_live(client: TestClient) -> None:
    veh3_id = str(seed_uuid("veh:3"))
    before = client.get(
        f"/api/v1/vehicles/{veh3_id}",
        headers=_auth("aflos-key-coordinator"),
    )
    assert before.status_code == 200
    assert before.json()["is_available"] is True

    created = client.post(
        "/api/v1/dispatch",
        json={
            "vehicle_id": veh3_id,
            "target_zone_id": str(seed_uuid("zone:adana")),
            "time_slot_id": str(seed_uuid("slot:adana-pm")),
            "source_warehouse_id": str(seed_uuid("wh:adana")),
            "items": [],
        },
        headers=_auth("aflos-key-coordinator"),
    )
    assert created.status_code == 201
    mission_id = created.json()["id"]

    after = client.get(
        f"/api/v1/vehicles/{veh3_id}",
        headers=_auth("aflos-key-coordinator"),
    )
    assert after.status_code == 200
    assert after.json()["is_available"] is False
    assert after.json()["active_mission_id"] == mission_id


# ---------------------------------------------------------------------------
# GET /api/v1/time-slots & GET /api/v1/time-slots/{slot_id} (US-04)
# ---------------------------------------------------------------------------
@pytest.mark.rbac
@pytest.mark.api
def test_time_slots_require_auth_and_forbid_reporter(client: TestClient) -> None:
    assert client.get("/api/v1/time-slots").status_code == 401
    resp = client.get(
        "/api/v1/time-slots",
        headers=_auth("aflos-key-reporter"),
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "FORBIDDEN"


@pytest.mark.api
def test_lists_seeded_time_slots_with_frontend_fields(
    client: TestClient,
) -> None:
    resp = client.get("/api/v1/time-slots", headers=_auth("aflos-key-carrier1"))
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "no-store"

    body = resp.json()
    assert body["total"] == 5
    hatay_slot = next(
        s for s in body["items"] if s["id"] == str(seed_uuid("slot:hatay-am"))
    )
    assert hatay_slot["zone_id"] == str(seed_uuid("zone:hatay"))
    assert hatay_slot["zone_name"] == "Hatay - Antakya Merkez"
    assert hatay_slot["max_vehicles"] == 8
    assert hatay_slot["assigned_vehicles"] == 1
    assert hatay_slot["available_slots"] == 7
    assert hatay_slot["has_capacity"] is True
    assert "7/8 araç kotası boş" in hatay_slot["label"]


@pytest.mark.api
def test_time_slots_filters_and_invalid_range(
    client: TestClient, api_app
) -> None:
    # Filter by zone_id.
    gzt_zone = str(seed_uuid("zone:gaziantep"))
    by_zone = client.get(
        "/api/v1/time-slots",
        params={"zone_id": gzt_zone},
        headers=_auth("aflos-key-coordinator"),
    )
    assert by_zone.status_code == 200
    assert by_zone.json()["total"] == 1
    assert by_zone.json()["items"][0]["id"] == str(seed_uuid("slot:gaziantep-pm"))

    # Filter by time window (afternoon slots start at +4h; morning end at +4h).
    afternoon = client.get(
        "/api/v1/time-slots",
        params={"from": (SEED_BASE_TIME + timedelta(hours=5)).isoformat()},
        headers=_auth("aflos-key-coordinator"),
    )
    assert afternoon.status_code == 200
    assert afternoon.json()["total"] == 3

    morning = client.get(
        "/api/v1/time-slots",
        params={"to": (SEED_BASE_TIME + timedelta(hours=2)).isoformat()},
        headers=_auth("aflos-key-coordinator"),
    )
    assert morning.status_code == 200
    assert morning.json()["total"] == 2

    # Deactivate a zone and verify active_zones_only filtering.
    with api_app.state.session_factory() as db:
        zone = db.get(AidZone, seed_uuid("zone:malatya"))
        assert zone is not None
        zone.status = "DEACTIVATED"
        db.commit()

    active_only = client.get(
        "/api/v1/time-slots",
        params={"active_zones_only": True},
        headers=_auth("aflos-key-coordinator"),
    )
    assert active_only.status_code == 200
    assert active_only.json()["total"] == 4

    all_zones = client.get(
        "/api/v1/time-slots",
        params={"active_zones_only": False},
        headers=_auth("aflos-key-coordinator"),
    )
    assert all_zones.status_code == 200
    assert all_zones.json()["total"] == 5

    bad = client.get(
        "/api/v1/time-slots",
        params={
            "from": "2026-12-05T18:00:00Z",
            "to": "2026-12-05T08:00:00Z",
        },
        headers=_auth("aflos-key-coordinator"),
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == "ERR_INVALID_TIME_RANGE"


@pytest.mark.api
def test_time_slot_detail_not_found_and_live_quota_update(
    client: TestClient, api_app
) -> None:
    missing = client.get(
        f"/api/v1/time-slots/{uuid.uuid4()}",
        headers=_auth("aflos-key-coordinator"),
    )
    assert missing.status_code == 404
    assert missing.json()["code"] == "NOT_FOUND"

    slot_id = seed_uuid("slot:malatya-pm")
    with api_app.state.session_factory() as db:
        slot = db.get(TimeSlot, slot_id)
        assert slot is not None
        slot.assigned_vehicles = slot.max_vehicles - 1
        db.commit()

    before = client.get(
        f"/api/v1/time-slots/{slot_id}",
        headers=_auth("aflos-key-coordinator"),
    )
    assert before.status_code == 200
    assert before.json()["available_slots"] == 1

    dispatch = client.post(
        "/api/v1/dispatch",
        json={
            "vehicle_id": str(seed_uuid("veh:4")),
            "target_zone_id": str(seed_uuid("zone:malatya")),
            "time_slot_id": str(slot_id),
            "source_warehouse_id": str(seed_uuid("wh:malatya")),
            "items": [],
        },
        headers=_auth("aflos-key-coordinator"),
    )
    assert dispatch.status_code == 201

    after = client.get(
        f"/api/v1/time-slots/{slot_id}",
        headers=_auth("aflos-key-coordinator"),
    )
    assert after.status_code == 200
    assert after.json()["available_slots"] == 0
    assert after.json()["has_capacity"] is False

    avail = client.get(
        "/api/v1/time-slots",
        params={"available_only": True},
        headers=_auth("aflos-key-coordinator"),
    )
    assert avail.status_code == 200
    assert str(slot_id) not in [s["id"] for s in avail.json()["items"]]
