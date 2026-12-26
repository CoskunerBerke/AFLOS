"""Sprint 4 backend tests: Citizen Registration, US-11 Inventory Alerts & Dashboard Summary."""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import (
    DEFAULT_DEMO_PASSWORD,
    hash_password,
    validate_tc_kimlik_no,
    verify_password,
)
from app.db.seeds import seed_uuid
from app.main import create_app
from app.models.entities import AidNeed, AuditEntry, StockItem, UserAccount

VALID_TC_1 = "10000000146"
VALID_TC_2 = "11111111110"


@pytest.fixture()
def sprint4_app(tmp_path: Path) -> FastAPI:
    """Isolated file-backed SQLite FastAPI app seeded with MVP + Sprint 4 data."""
    db_file = tmp_path / "aflos_sprint4_test.db"
    return create_app(f"sqlite:///{db_file}", seed_on_startup=True)


@pytest.fixture()
def client(sprint4_app: FastAPI) -> Iterator[TestClient]:
    """FastAPI TestClient bound to the isolated seeded database."""
    with TestClient(sprint4_app) as test_client:
        yield test_client


# ---------------------------------------------------------------------------
# 1. Local T.C. Kimlik Checksum & Password Hashing Unit Tests
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "tc_value,expected",
    [
        (VALID_TC_1, True),
        (VALID_TC_2, True),
        (" 100 000 001 46 ", True),
        ("00000000000", False),  # leading zero prohibited
        ("01234567890", False),  # leading zero prohibited
        ("10000000145", False),  # wrong 11th checksum digit
        ("10000000156", False),  # wrong 10th checksum digit
        ("1234567890", False),   # 10 digits
        ("123456789012", False), # 12 digits
        ("1000000014A", False),  # non-numeric character
        ("", False),
    ],
)
def test_validate_tc_kimlik_no_algorithmic_rules(
    tc_value: str, expected: bool
) -> None:
    assert validate_tc_kimlik_no(tc_value) is expected


def test_password_pbkdf2_hashing_and_verification() -> None:
    hashed = hash_password("AfetYardim2026!")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("AfetYardim2026!", hashed) is True
    assert verify_password("WrongPassword", hashed) is False
    assert verify_password("AfetYardim2026!", "malformed-hash") is False
    assert verify_password("AfetYardim2026!", "unknown$100$aa$bb") is False


# ---------------------------------------------------------------------------
# 2. POST /api/v1/auth/register — Real DB Persistence & Login Flow
# ---------------------------------------------------------------------------
@pytest.mark.api
@pytest.mark.rbac
def test_register_citizen_persists_to_db_hashes_pii_and_allows_login(
    client: TestClient,
    sprint4_app: FastAPI,
) -> None:
    reg_payload = {
        "full_name": "  Zeynep   Korkmaz  ",
        "tc_kimlik_no": VALID_TC_1,
        "phone": "+90 532 111 22 33",
        "email": "Zeynep.Korkmaz@Example.COM",
        "password": "GucluCitizenPw!26",
    }
    resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert resp.status_code == 201, resp.text
    body = resp.json()

    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert body["user"]["full_name"] == "Zeynep Korkmaz"
    assert body["user"]["email"] == "zeynep.korkmaz@example.com"
    assert body["user"]["role"] == "REPORTER"

    user_id = uuid.UUID(body["user"]["id"])

    # Verify real database row & KVKK protections (no raw password or raw T.C. stored)
    with sprint4_app.state.session_factory() as session:
        db_user = session.get(UserAccount, user_id)
        assert db_user is not None
        assert db_user.role == "REPORTER"
        assert db_user.password_hash is not None
        assert "GucluCitizenPw!26" not in db_user.password_hash
        assert db_user.tc_kimlik_hash is not None
        assert VALID_TC_1 not in db_user.tc_kimlik_hash
        assert db_user.contact_phone_encrypted == b"enc:+90 532 111 22 33"

        audit = session.scalar(
            select(AuditEntry).where(
                AuditEntry.entity_id == user_id,
                AuditEntry.action == "CITIZEN_REGISTERED",
            )
        )
        assert audit is not None
        serialized_audit = json.dumps(audit.payload)
        assert VALID_TC_1 not in serialized_audit
        assert "GucluCitizenPw!26" not in serialized_audit

    # Issued Bearer JWT works immediately against /api/v1/auth/me
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == str(user_id)
    assert me_resp.json()["role"] == "REPORTER"

    # Registered citizen can log back in with their own password via /api/v1/auth/token
    login_ok = client.post(
        "/api/v1/auth/token",
        json={
            "email": "zeynep.korkmaz@example.com",
            "password": "GucluCitizenPw!26",
        },
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["user"]["id"] == str(user_id)

    # Demo password or wrong password must NOT authenticate a registered account
    login_bad = client.post(
        "/api/v1/auth/token",
        json={
            "email": "zeynep.korkmaz@example.com",
            "password": DEFAULT_DEMO_PASSWORD,
        },
    )
    assert login_bad.status_code == 401


@pytest.mark.api
@pytest.mark.rbac
def test_register_citizen_rejects_invalid_tc_duplicates_and_weak_inputs(
    client: TestClient,
) -> None:
    # 1. Invalid T.C. Kimlik checksum -> 400
    bad_tc = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Vatandaş",
            "tc_kimlik_no": "10000000145",
            "phone": "+905551112233",
            "email": "valid.citizen@example.com",
            "password": "ValidPassword123",
        },
    )
    assert bad_tc.status_code == 400
    assert bad_tc.json()["code"] == "ERR_INVALID_TC_KIMLIK_NO"

    # 2. Weak password (< 6 chars) -> 400
    weak_pw = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Vatandaş",
            "tc_kimlik_no": VALID_TC_1,
            "email": "valid.citizen@example.com",
            "password": "12345",
        },
    )
    assert weak_pw.status_code == 400
    assert weak_pw.json()["code"] == "ERR_WEAK_PASSWORD"

    # 3. Malformed email -> 400
    bad_email = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Vatandaş",
            "tc_kimlik_no": VALID_TC_1,
            "email": "not-an-email",
            "password": "ValidPassword123",
        },
    )
    assert bad_email.status_code == 400
    assert bad_email.json()["code"] == "ERR_INVALID_EMAIL"

    # 4. Existing seeded email -> 409
    dup_seeded_email = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Vatandaş",
            "tc_kimlik_no": VALID_TC_1,
            "email": "COORDINATOR@aflos.org",
            "password": "ValidPassword123",
        },
    )
    assert dup_seeded_email.status_code == 409
    assert dup_seeded_email.json()["code"] == "ERR_EMAIL_ALREADY_REGISTERED"

    # 5. First valid registration succeeds, second with same T.C. Kimlik -> 409
    first_ok = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Emre Aydın",
            "tc_kimlik_no": VALID_TC_2,
            "email": "emre.aydin@example.com",
            "password": "ValidPassword123",
        },
    )
    assert first_ok.status_code == 201

    dup_tc = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Başka İsim",
            "tc_kimlik_no": VALID_TC_2,
            "email": "farkli.eposta@example.com",
            "password": "ValidPassword123",
        },
    )
    assert dup_tc.status_code == 409
    assert dup_tc.json()["code"] == "ERR_TC_KIMLIK_ALREADY_REGISTERED"


# ---------------------------------------------------------------------------
# 3. GET /api/v1/inventory/alerts — US-11 (<20% Critical Stock Deficit Engine)
# ---------------------------------------------------------------------------
@pytest.mark.api
@pytest.mark.rbac
def test_inventory_alerts_rbac_and_seeded_critical_deficits(
    client: TestClient,
) -> None:
    # Unauthenticated -> 401
    assert client.get("/api/v1/inventory/alerts").status_code == 401

    # REPORTER and CARRIER -> 403 Forbidden
    assert (
        client.get(
            "/api/v1/inventory/alerts",
            headers={"X-API-Key": "aflos-key-reporter"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/inventory/alerts",
            headers={"X-API-Key": "aflos-key-carrier1"},
        ).status_code
        == 403
    )

    # COORDINATOR and WAREHOUSE_STAFF -> 200 OK
    resp = client.get(
        "/api/v1/inventory/alerts",
        headers={"X-API-Key": "aflos-key-coordinator"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()

    assert data["threshold_percent"] == 20.0
    assert data["total_evaluated_items"] == 15
    assert data["critical_alerts_count"] == 2
    assert data["affected_warehouses_count"] == 2
    assert data["total"] == 2

    ratios = [item["stock_ratio_percent"] for item in data["items"]]
    assert ratios == sorted(ratios)
    assert all(r < 20.0 for r in ratios)

    names = {item["item_name"] for item in data["items"]}
    assert "Acil Travma ve İlk Yardım Kiti" in names
    assert "İnsülin ve Soğuk Zincir Çantası" in names

    # Verify Warehouse list endpoint also exposes low_stock_alerts for UI cards
    wh_resp = client.get(
        "/api/v1/warehouses",
        headers={"X-API-Key": "aflos-key-warehouse"},
    )
    assert wh_resp.status_code == 200
    hatay_wh = next(
        w for w in wh_resp.json()["items"] if w["id"] == str(seed_uuid("wh:hatay"))
    )
    assert len(hatay_wh["low_stock_alerts"]) == 1
    assert "Acil Travma ve İlk Yardım Kiti" in hatay_wh["low_stock_alerts"][0]


@pytest.mark.api
def test_inventory_alerts_stockout_demand_deficit_and_filters(
    client: TestClient,
    sprint4_app: FastAPI,
) -> None:
    headers = {"X-API-Key": "aflos-key-warehouse"}
    gaziantep_wh = seed_uuid("wh:gaziantep")
    gaziantep_zone = seed_uuid("zone:gaziantep")

    with sprint4_app.state.session_factory() as session:
        # 1) Complete stockout item (0 available -> STOCKOUT, 0.0%)
        session.add(
            StockItem(
                warehouse_id=gaziantep_wh,
                category="WATER",
                item_name="Acil Su Tankeri Yedeği",
                unit="adet",
                on_hand_quantity=Decimal("0.00"),
                reserved_quantity=Decimal("0.00"),
            )
        )
        # 2) Demand-driven deficit (100% unreserved on-hand, but <20% of local AidNeed)
        session.add(
            AidNeed(
                zone_id=gaziantep_zone,
                category="SHELTER",
                item_name="Modüler Konteyner Ünitesi",
                unit="adet",
                required_quantity=Decimal("200.00"),
                reserved_quantity=Decimal("0.00"),
                delivered_quantity=Decimal("0.00"),
            )
        )
        session.add(
            StockItem(
                warehouse_id=gaziantep_wh,
                category="SHELTER",
                item_name="Modüler Konteyner Ünitesi",
                unit="adet",
                on_hand_quantity=Decimal("30.00"),  # 30 / 200 = 15.0% < 20%
                reserved_quantity=Decimal("0.00"),
            )
        )
        session.commit()

    resp = client.get(
        "/api/v1/inventory/alerts",
        params={"warehouse_id": str(gaziantep_wh)},
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2

    first, second = body["items"]
    assert first["item_name"] == "Acil Su Tankeri Yedeği"
    assert first["severity"] == "STOCKOUT"
    assert first["stock_ratio_percent"] == 0.0

    assert second["item_name"] == "Modüler Konteyner Ünitesi"
    assert second["availability_percent"] == 100.0
    assert second["demand_coverage_percent"] == 15.0
    assert second["stock_ratio_percent"] == 15.0
    assert second["severity"] == "WARNING"
    assert second["deficit_quantity"] == 10.0  # 20% of 200 = 40 -> 40 - 30 = 10

    # Category filter & invalid category validation
    water_only = client.get(
        "/api/v1/inventory/alerts",
        params={"warehouse_id": str(gaziantep_wh), "category": "water"},
        headers=headers,
    )
    assert water_only.status_code == 200
    assert water_only.json()["total"] == 1

    bad_cat = client.get(
        "/api/v1/inventory/alerts?category=INVALID_CAT",
        headers=headers,
    )
    assert bad_cat.status_code == 400
    assert bad_cat.json()["code"] == "ERR_INVALID_CATEGORY"


# ---------------------------------------------------------------------------
# 4. GET /api/v1/dashboard/summary — Public Situational KPI Overview
# ---------------------------------------------------------------------------
@pytest.mark.api
def test_dashboard_summary_public_kpis_zone_filter_and_kvkk_safety(
    client: TestClient,
) -> None:
    resp = client.get("/api/v1/dashboard/summary")
    assert resp.status_code == 200, resp.text
    assert "max-age=15" in resp.headers.get("Cache-Control", "")

    data = resp.json()
    assert data["active_zones_count"] == 5
    assert data["total_requests_count"] == 20
    assert data["active_requests_count"] == 18
    assert data["pending_requests_count"] == 5
    assert data["delivered_requests_count"] == 2
    assert data["critical_requests_count"] >= 1
    assert data["total_affected_people"] > 0
    assert data["total_shipments_count"] == 2
    assert data["active_shipments_count"] == 2
    assert data["in_transit_vehicles_count"] == 1
    assert data["delivered_shipments_count"] == 0
    assert data["registered_vehicles_count"] == 5
    assert data["warehouses_count"] == 5
    assert data["total_warehouse_capacity_m3"] == 2900.0
    assert data["total_warehouse_used_m3"] == 975.0
    assert data["available_warehouse_capacity_m3"] == 1925.0
    assert data["critical_stock_alerts_count"] == 2
    assert len(data["item_progress"]) == 10

    # KVKK privacy check: no PII or vehicle plates leaked in public summary
    raw_json = resp.text.lower()
    assert "@aflos.org" not in raw_json
    assert "contact_phone" not in raw_json
    assert "tc_kimlik" not in raw_json
    assert "31 afl 101" not in raw_json

    # Regional filter scoped to Hatay
    hatay_id = str(seed_uuid("zone:hatay"))
    hatay_resp = client.get(
        "/api/v1/dashboard/summary",
        params={"zone_id": hatay_id},
    )
    assert hatay_resp.status_code == 200
    hatay_data = hatay_resp.json()
    assert hatay_data["active_zones_count"] == 1
    assert hatay_data["warehouses_count"] == 1
    assert hatay_data["critical_stock_alerts_count"] == 1
    assert len(hatay_data["item_progress"]) == 2
    assert all(p["zone_id"] == hatay_id for p in hatay_data["item_progress"])
