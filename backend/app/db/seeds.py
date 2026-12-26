"""Deterministic, idempotent MVP seed loader for AFLOS (Sprint 3).

Populates the database with realistic Turkish disaster-logistics demonstration
data matching the Sprint 3 Action Plan specification:
  - 5 Warehouses (with realistic m3 capacity and 15 inventory StockItems)
  - 20 AidRequests (with AidRequestLines and computed TriageScores)
  - 5 Vehicles (linked to registered Carrier accounts)
  - 10 AidNeeds (2 core humanitarian needs across 5 AidZones)
  - Supporting UserAccounts, AidZones, TimeSlots, sample DispatchOrders,
    and an initial AuditEntry.

Safe to execute multiple times: all entities use deterministic UUIDv5 keys
and existence checks so repeated runs are strictly idempotent.

CLI usage::

    cd backend
    python -m app.db.seeds
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import create_db_engine, create_session_factory, init_db
from app.models.entities import (
    AidNeed,
    AidRequest,
    AidRequestLine,
    AidZone,
    AuditEntry,
    Shipment,
    ShipmentItem,
    StockItem,
    StockReservation,
    TimeSlot,
    TriageScore,
    UserAccount,
    Vehicle,
    Warehouse,
)

# Fixed namespace so every seed entity receives a stable, deterministic UUIDv5.
AFLOS_SEED_NAMESPACE = uuid.UUID("7f3b9a10-4c6e-5d2a-8b1f-0c9e8d7a6b5c")
SEED_BASE_TIME = datetime(2026, 12, 1, 8, 0, 0, tzinfo=timezone.utc)


def seed_uuid(key: str) -> uuid.UUID:
    """Return a deterministic UUIDv5 for a logical seed key."""
    return uuid.uuid5(AFLOS_SEED_NAMESPACE, key)


@dataclass(frozen=True)
class SeedSummary:
    """Counts of domain entities present after seeding."""

    users: int
    aid_zones: int
    warehouses: int
    stock_items: int
    vehicles: int
    aid_needs: int
    aid_requests: int
    aid_request_lines: int
    triage_scores: int
    time_slots: int
    shipments: int


def _compute_seed_triage(
    category: str,
    affected_people: int,
    has_infants: bool,
    has_elderly: bool,
    has_injured: bool,
) -> tuple[int, Decimal, str]:
    """Compute deterministic triage priority (0-100) and urgency (1.0-10.0)."""
    base_weights = {
        "SEARCH_AND_RESCUE": 55,
        "MEDICAL": 50,
        "SHELTER": 35,
        "WATER": 32,
        "FOOD": 28,
        "POWER_HEATING": 30,
        "HYGIENE": 22,
    }
    score = base_weights.get(category, 25)
    reasons = [f"category={category} (+{score})"]

    people_bonus = min(affected_people * 2, 20)
    score += people_bonus
    reasons.append(f"affected_people={affected_people} (+{people_bonus})")

    if has_injured:
        score += 15
        reasons.append("injured (+15)")
    if has_infants:
        score += 10
        reasons.append("infants (+10)")
    if has_elderly:
        score += 8
        reasons.append("elderly (+8)")

    priority = max(1, min(100, score))
    urgency = Decimal(str(round(max(1.0, min(10.0, priority / 10.0)), 1)))
    return priority, urgency, "; ".join(reasons)


def _upsert_by_id(session: Session, model: type, record_id: uuid.UUID, **kwargs) -> bool:
    """Insert a record only if its deterministic primary key does not exist."""
    existing = session.get(model, record_id)
    if existing is not None:
        return False
    session.add(model(id=record_id, **kwargs))
    return True


def seed_database(session: Session) -> SeedSummary:
    """Idempotently populate the AFLOS database with Sprint 3 MVP demo data."""
    # ------------------------------------------------------------------
    # 1. Users (Admin, Coordinator, Warehouse Staff, Field Staff, 5 Carriers, 4 Reporters)
    # ------------------------------------------------------------------
    users_spec = [
        ("user:admin-1", "Berke Coşkuner", "admin@aflos.org", "ADMIN"),
        ("user:coord-1", "Kaan Kılınç", "coordinator@aflos.org", "COORDINATOR"),
        ("user:wh-staff-1", "Mirza Akgöz", "warehouse.hatay@aflos.org", "WAREHOUSE_STAFF"),
        ("user:wh-staff-2", "Hüseyin Zor", "warehouse.adana@aflos.org", "WAREHOUSE_STAFF"),
        ("user:field-1", "Ulaş Balcı", "field.hatay@aflos.org", "FIELD_STAFF"),
        ("user:field-2", "Onur Şahin", "field.maras@aflos.org", "FIELD_STAFF"),
        ("user:carrier-1", "Ahmet Yılmaz", "carrier1@aflos.org", "CARRIER"),
        ("user:carrier-2", "Mehmet Demir", "carrier2@aflos.org", "CARRIER"),
        ("user:carrier-3", "Fatma Kaya", "carrier3@aflos.org", "CARRIER"),
        ("user:carrier-4", "Mustafa Çebin", "carrier4@aflos.org", "CARRIER"),
        ("user:carrier-5", "Zeynep Arslan", "carrier5@aflos.org", "CARRIER"),
        ("user:reporter-1", "Ayşe Şimşek", "reporter1@aflos.org", "REPORTER"),
        ("user:reporter-2", "Ali Karahan", "reporter2@aflos.org", "REPORTER"),
        ("user:reporter-3", "Elif Öztürk", "reporter3@aflos.org", "REPORTER"),
        ("user:reporter-4", "Hasan Çelik", "reporter4@aflos.org", "REPORTER"),
    ]
    for key, full_name, email, role in users_spec:
        _upsert_by_id(
            session,
            UserAccount,
            seed_uuid(key),
            full_name=full_name,
            email=email,
            role=role,
            created_at=SEED_BASE_TIME,
        )
    session.flush()

    # ------------------------------------------------------------------
    # 2. Aid Zones (5 active Turkish disaster coordination zones)
    # ------------------------------------------------------------------
    zones_spec = [
        ("zone:hatay", "Hatay - Antakya Merkez", Decimal("36.202300"), Decimal("36.161300"), "EARTHQUAKE"),
        ("zone:maras", "Kahramanmaraş - Onikişubat", Decimal("37.575300"), Decimal("36.922800"), "EARTHQUAKE"),
        ("zone:gaziantep", "Gaziantep - Nurdağı", Decimal("37.181700"), Decimal("36.737200"), "EARTHQUAKE"),
        ("zone:malatya", "Malatya - Yeşilyurt", Decimal("38.332400"), Decimal("38.281400"), "EARTHQUAKE"),
        ("zone:adana", "Adana - Çukurova Lojistik", Decimal("37.001700"), Decimal("35.321300"), "EARTHQUAKE"),
    ]
    for key, name, lat, lon, dtype in zones_spec:
        _upsert_by_id(
            session,
            AidZone,
            seed_uuid(key),
            name=name,
            latitude=lat,
            longitude=lon,
            disaster_type=dtype,
            status="ACTIVE",
        )
    session.flush()

    # ------------------------------------------------------------------
    # 3. Warehouses (5 logistics hubs with m3 capacity tracking)
    # ------------------------------------------------------------------
    warehouses_spec = [
        (
            "wh:hatay",
            "zone:hatay",
            "Hatay Antakya Saha Deposu",
            "FIELD_DEPOT",
            Decimal("36.215400"),
            Decimal("36.178200"),
            Decimal("500.00"),
            Decimal("185.00"),
        ),
        (
            "wh:maras",
            "zone:maras",
            "Kahramanmaraş Onikişubat Bölge Deposu",
            "REGIONAL_HUB",
            Decimal("37.584100"),
            Decimal("36.910500"),
            Decimal("450.00"),
            Decimal("210.00"),
        ),
        (
            "wh:gaziantep",
            "zone:gaziantep",
            "Gaziantep Nurdağı Lojistik Aktarma Merkezi",
            "STAGING_GROUND",
            Decimal("37.176500"),
            Decimal("36.742900"),
            Decimal("600.00"),
            Decimal("140.00"),
        ),
        (
            "wh:malatya",
            "zone:malatya",
            "Malatya Yeşilyurt Dağıtım Deposu",
            "FIELD_DEPOT",
            Decimal("38.329100"),
            Decimal("38.274400"),
            Decimal("350.00"),
            Decimal("120.00"),
        ),
        (
            "wh:adana",
            "zone:adana",
            "Adana İncirlik Ana Dağıtım Üssü",
            "CENTRAL_HUB",
            Decimal("37.002100"),
            Decimal("35.425800"),
            Decimal("1000.00"),
            Decimal("320.00"),
        ),
    ]
    for key, zone_key, name, tier, lat, lon, max_cap, used_cap in warehouses_spec:
        _upsert_by_id(
            session,
            Warehouse,
            seed_uuid(key),
            zone_id=seed_uuid(zone_key),
            name=name,
            tier=tier,
            latitude=lat,
            longitude=lon,
            max_capacity_m3=max_cap,
            used_capacity_m3=used_cap,
            version=1,
        )
    session.flush()

    # ------------------------------------------------------------------
    # 4. Stock Items / InventoryItems (15 items across the 5 warehouses)
    # ------------------------------------------------------------------
    stock_spec = [
        ("stock:1", "wh:hatay", "WATER", "İçme Suyu (12x1.5L Paket)", "paket", Decimal("800.00"), Decimal("100.00"), Decimal("0.0250"), "869000100001", "LOT-HTY-01"),
        ("stock:2", "wh:hatay", "MEDICAL", "Acil Travma ve İlk Yardım Kiti", "kutu", Decimal("180.00"), Decimal("158.00"), Decimal("0.0400"), "869000100002", "LOT-HTY-02"),
        ("stock:3", "wh:hatay", "SHELTER", "Kışlık Afet Çadırı (16m2)", "adet", Decimal("95.00"), Decimal("10.00"), Decimal("0.3500"), "869000100003", "LOT-HTY-03"),
        ("stock:4", "wh:maras", "SHELTER", "Termal Battaniye (Çift Katlı)", "adet", Decimal("600.00"), Decimal("50.00"), Decimal("0.0150"), "869000200001", "LOT-KMR-01"),
        ("stock:5", "wh:maras", "FOOD", "Hazır Gıda Kumanya Paketi", "koli", Decimal("450.00"), Decimal("30.00"), Decimal("0.0450"), "869000200002", "LOT-KMR-02"),
        ("stock:6", "wh:maras", "POWER_HEATING", "Katalitik Çadır Isıtıcısı", "adet", Decimal("110.00"), Decimal("0.00"), Decimal("0.1200"), "869000200003", "LOT-KMR-03"),
        ("stock:7", "wh:gaziantep", "WATER", "Damacana İçme Suyu (19L)", "adet", Decimal("500.00"), Decimal("0.00"), Decimal("0.0300"), "869000300001", "LOT-GZT-01"),
        ("stock:8", "wh:gaziantep", "HYGIENE", "Bebek Bezi ve Hijyen Seti", "paket", Decimal("420.00"), Decimal("0.00"), Decimal("0.0350"), "869000300002", "LOT-GZT-02"),
        ("stock:9", "wh:gaziantep", "SEARCH_AND_RESCUE", "Hidrolik Kesme & Kurtarma Seti", "set", Decimal("24.00"), Decimal("0.00"), Decimal("0.4500"), "869000300003", "LOT-GZT-03"),
        ("stock:10", "wh:malatya", "FOOD", "Bebek Maması (0-12 Ay)", "kutu", Decimal("300.00"), Decimal("0.00"), Decimal("0.0100"), "869000400001", "LOT-MLT-01"),
        ("stock:11", "wh:malatya", "SHELTER", "Uyku Tulumu (-15C)", "adet", Decimal("340.00"), Decimal("0.00"), Decimal("0.0250"), "869000400002", "LOT-MLT-02"),
        ("stock:12", "wh:malatya", "MEDICAL", "İnsülin ve Soğuk Zincir Çantası", "set", Decimal("80.00"), Decimal("68.00"), Decimal("0.0200"), "869000400003", "LOT-MLT-03"),
        ("stock:13", "wh:adana", "WATER", "İçme Suyu Paleti (600L)", "palet", Decimal("120.00"), Decimal("10.00"), Decimal("1.1000"), "869000500001", "LOT-ADN-01"),
        ("stock:14", "wh:adana", "POWER_HEATING", "Taşınabilir Dizel Jeneratör (5kVA)", "adet", Decimal("40.00"), Decimal("0.00"), Decimal("0.6000"), "869000500002", "LOT-ADN-02"),
        ("stock:15", "wh:adana", "FOOD", "Yüksek Enerjili Acil Bisküvi Kolisi", "koli", Decimal("700.00"), Decimal("0.00"), Decimal("0.0350"), "869000500003", "LOT-ADN-03"),
    ]
    for (
        key,
        wh_key,
        category,
        item_name,
        unit,
        on_hand,
        reserved,
        unit_vol,
        barcode,
        lot,
    ) in stock_spec:
        _upsert_by_id(
            session,
            StockItem,
            seed_uuid(key),
            warehouse_id=seed_uuid(wh_key),
            category=category,
            item_name=item_name,
            unit=unit,
            on_hand_quantity=on_hand,
            reserved_quantity=reserved,
            unit_volume_m3=unit_vol,
            barcode=barcode,
            lot_number=lot,
            version=1,
        )

    # ------------------------------------------------------------------
    # 5. Vehicles (5 registered disaster-relief transport vehicles)
    # ------------------------------------------------------------------
    vehicles_spec = [
        ("veh:1", "user:carrier-1", "31 AFL 101", "PICKUP", Decimal("1200.00"), Decimal("6.50")),
        ("veh:2", "user:carrier-2", "46 AFL 202", "VAN", Decimal("2500.00"), Decimal("14.00")),
        ("veh:3", "user:carrier-3", "27 AFL 303", "RIGID_TRUCK", Decimal("8500.00"), Decimal("38.00")),
        ("veh:4", "user:carrier-4", "44 AFL 404", "RIGID_TRUCK", Decimal("10000.00"), Decimal("44.00")),
        ("veh:5", "user:carrier-5", "01 AFL 505", "ARTICULATED_LORRY", Decimal("22000.00"), Decimal("85.00")),
    ]
    for key, carrier_key, plate, vtype, cap_kg, cap_m3 in vehicles_spec:
        _upsert_by_id(
            session,
            Vehicle,
            seed_uuid(key),
            carrier_id=seed_uuid(carrier_key),
            license_plate=plate,
            vehicle_type=vtype,
            capacity_kg=cap_kg,
            capacity_m3=cap_m3,
        )

    # ------------------------------------------------------------------
    # 6. Aid Needs (10 aggregated disaster-zone humanitarian needs)
    # ------------------------------------------------------------------
    needs_spec = [
        ("need:1", "zone:hatay", "WATER", "İçme Suyu (12x1.5L Paket)", "paket", Decimal("1500.00"), Decimal("100.00"), Decimal("250.00")),
        ("need:2", "zone:hatay", "MEDICAL", "Acil Travma ve İlk Yardım Kiti", "kutu", Decimal("300.00"), Decimal("20.00"), Decimal("45.00")),
        ("need:3", "zone:maras", "SHELTER", "Kışlık Afet Çadırı (16m2)", "adet", Decimal("200.00"), Decimal("10.00"), Decimal("40.00")),
        ("need:4", "zone:maras", "FOOD", "Hazır Gıda Kumanya Paketi", "koli", Decimal("1000.00"), Decimal("30.00"), Decimal("180.00")),
        ("need:5", "zone:gaziantep", "WATER", "Damacana İçme Suyu (19L)", "adet", Decimal("900.00"), Decimal("0.00"), Decimal("120.00")),
        ("need:6", "zone:gaziantep", "HYGIENE", "Bebek Bezi ve Hijyen Seti", "paket", Decimal("600.00"), Decimal("0.00"), Decimal("85.00")),
        ("need:7", "zone:malatya", "FOOD", "Bebek Maması (0-12 Ay)", "kutu", Decimal("400.00"), Decimal("0.00"), Decimal("60.00")),
        ("need:8", "zone:malatya", "SHELTER", "Uyku Tulumu (-15C)", "adet", Decimal("500.00"), Decimal("0.00"), Decimal("90.00")),
        ("need:9", "zone:adana", "POWER_HEATING", "Taşınabilir Dizel Jeneratör (5kVA)", "adet", Decimal("50.00"), Decimal("0.00"), Decimal("8.00")),
        ("need:10", "zone:adana", "SEARCH_AND_RESCUE", "Hidrolik Kesme & Kurtarma Seti", "set", Decimal("30.00"), Decimal("0.00"), Decimal("5.00")),
    ]
    for key, zone_key, category, item_name, unit, req_q, res_q, deliv_q in needs_spec:
        _upsert_by_id(
            session,
            AidNeed,
            seed_uuid(key),
            zone_id=seed_uuid(zone_key),
            category=category,
            item_name=item_name,
            unit=unit,
            required_quantity=req_q,
            reserved_quantity=res_q,
            delivered_quantity=deliv_q,
            version=1,
        )

    # ------------------------------------------------------------------
    # 7. Aid Requests (20 citizen/field requests + lines + triage scores)
    # ------------------------------------------------------------------
    requests_spec = [
        # (idx, zone, reporter, category, people, infants, elderly, injured, rev_status, state, lat, lon, item_name, qty, unit, desc)
        (1, "zone:hatay", "user:reporter-1", "SEARCH_AND_RESCUE", 6, True, True, True, "VERIFIED", "DISPATCHED", "36.204100", "36.159200", "Enkaz Kurtarma Ekibi", "1", "ekip", "Odabaşı Mah. yıkılan bina altında 6 kişi"),
        (2, "zone:hatay", "user:reporter-2", "MEDICAL", 4, False, True, True, "VERIFIED", "VERIFIED", "36.198500", "36.164800", "Acil Travma Kiti", "3", "kutu", "Cebrail Mah. yaralı ve kronik hasta acil müdahale"),
        (3, "zone:hatay", "user:reporter-3", "WATER", 12, True, False, False, "VERIFIED", "VERIFIED", "36.211200", "36.152000", "İçme Suyu (12x1.5L Paket)", "20", "paket", "Ürgenpaşa çadır alanı 3 aile için içme suyu"),
        (4, "zone:hatay", "user:reporter-4", "SHELTER", 8, True, True, False, "PENDING_VERIFICATION", "PENDING", "36.207400", "36.171100", "Kışlık Afet Çadırı (16m2)", "2", "adet", "Akevler açık alanda bekleyen 2 aile"),
        (5, "zone:maras", "user:reporter-1", "SEARCH_AND_RESCUE", 5, False, False, True, "VERIFIED", "DISPATCHED", "37.579000", "36.918400", "Hidrolik Kurtarma Seti", "1", "set", "Hayrullah Mah. enkaz ses tespiti"),
        (6, "zone:maras", "user:reporter-2", "SHELTER", 10, True, True, False, "VERIFIED", "VERIFIED", "37.571200", "36.929500", "Termal Battaniye", "15", "adet", "Şazibey toplanma alanı soğuk hava uyarısı"),
        (7, "zone:maras", "user:reporter-3", "FOOD", 9, True, False, False, "VERIFIED", "DELIVERED", "37.582400", "36.931000", "Hazır Gıda Kumanya Paketi", "10", "koli", "Onikişubat geçici barınma noktası kumanya"),
        (8, "zone:maras", "user:reporter-4", "POWER_HEATING", 7, True, True, False, "PENDING_VERIFICATION", "PENDING", "37.568800", "36.914200", "Katalitik Çadır Isıtıcısı", "2", "adet", "Gece sıfırın altında çadır ısıtıcı ihtiyacı"),
        (9, "zone:gaziantep", "user:reporter-1", "MEDICAL", 3, False, True, True, "VERIFIED", "VERIFIED", "37.184000", "36.733100", "İnsülin ve Soğuk Zincir Çantası", "2", "set", "Nurdağı merkez diyabet hastası acil insülin"),
        (10, "zone:gaziantep", "user:reporter-2", "WATER", 15, False, False, False, "VERIFIED", "VERIFIED", "37.179200", "36.741000", "Damacana İçme Suyu (19L)", "12", "adet", "Atatürk Mah. mahalle su noktası tükendi"),
        (11, "zone:gaziantep", "user:reporter-3", "HYGIENE", 6, True, False, False, "PENDING_VERIFICATION", "PENDING", "37.188500", "36.729000", "Bebek Bezi ve Hijyen Seti", "8", "paket", "İkiz bebekli aile için hijyen ve bez"),
        (12, "zone:gaziantep", "user:reporter-4", "FOOD", 11, False, True, False, "VERIFIED", "VERIFIED", "37.173100", "36.746200", "Hazır Gıda Kumanya Paketi", "12", "koli", "Fatih Mah. yaşlı sakinler için sıcak/hazır gıda"),
        (13, "zone:malatya", "user:reporter-1", "FOOD", 4, True, False, False, "VERIFIED", "VERIFIED", "38.335200", "38.279100", "Bebek Maması (0-12 Ay)", "6", "kutu", "Yeşilyurt 6 aylık bebek için acil mama"),
        (14, "zone:malatya", "user:reporter-2", "SHELTER", 7, False, True, False, "VERIFIED", "VERIFIED", "38.328400", "38.286500", "Uyku Tulumu (-15C)", "7", "adet", "Bostanbaşı soğuk hava uyku tulumu talebi"),
        (15, "zone:malatya", "user:reporter-3", "MEDICAL", 2, False, False, True, "VERIFIED", "DISPATCHED", "38.339800", "38.272000", "Acil Travma Kiti", "2", "kutu", "Kırık şüphesi olan afetzede ilk yardım"),
        (16, "zone:malatya", "user:reporter-4", "POWER_HEATING", 14, True, True, False, "PENDING_VERIFICATION", "PENDING", "38.324100", "38.291200", "Taşınabilir Dizel Jeneratör (5kVA)", "1", "adet", "Konteyner kümesi elektrik kesintisi"),
        (17, "zone:adana", "user:reporter-1", "WATER", 5, False, False, False, "VERIFIED", "DELIVERED", "37.005400", "35.318900", "İçme Suyu (12x1.5L Paket)", "6", "paket", "Çukurova toplanma alanı içme suyu"),
        (18, "zone:adana", "user:reporter-2", "HYGIENE", 8, True, False, False, "PENDING_VERIFICATION", "PENDING", "36.998200", "35.327400", "Bebek Bezi ve Hijyen Seti", "5", "paket", "Geçici spor salonu barınma alanı hijyen"),
        (19, "zone:hatay", "user:reporter-3", "MEDICAL", 5, True, False, True, "VERIFIED", "VERIFIED", "36.200900", "36.156700", "Acil Travma ve İlk Yardım Kiti", "4", "kutu", "Defne sınırı yaralı aile acil sağlık kiti"),
        (20, "zone:maras", "user:reporter-4", "WATER", 20, True, True, False, "VERIFIED", "VERIFIED", "37.574000", "36.925500", "İçme Suyu (12x1.5L Paket)", "30", "paket", "Dulkadiroğlu çadır kent toplu su talebi"),
    ]

    for (
        idx,
        zone_key,
        reporter_key,
        category,
        people,
        infants,
        elderly,
        injured,
        rev_status,
        state,
        lat,
        lon,
        item_name,
        qty,
        unit,
        desc,
    ) in requests_spec:
        req_id = seed_uuid(f"req:{idx}")
        priority, urgency, rationale = _compute_seed_triage(
            category, people, infants, elderly, injured
        )
        token_hash = hashlib.sha256(f"AFLOS-TRK-{idx:04d}".encode()).hexdigest()

        inserted = _upsert_by_id(
            session,
            AidRequest,
            req_id,
            reporter_id=seed_uuid(reporter_key),
            zone_id=seed_uuid(zone_key),
            category=category,
            description=desc,
            affected_people=people,
            has_infants=infants,
            has_elderly=elderly,
            has_injured=injured,
            review_status=rev_status,
            lifecycle_state=state,
            latitude=Decimal(lat),
            longitude=Decimal(lon),
            contact_phone_encrypted=f"enc:+90555000{idx:04d}".encode(),
            urgency_score=urgency,
            tracking_token_hash=token_hash,
            submitted_at=SEED_BASE_TIME + timedelta(minutes=idx * 15),
        )
        if inserted:
            session.add(
                AidRequestLine(
                    id=seed_uuid(f"req-line:{idx}"),
                    request_id=req_id,
                    category=category,
                    item_name=item_name,
                    quantity=Decimal(qty),
                    unit=unit,
                )
            )
            session.add(
                TriageScore(
                    id=seed_uuid(f"triage:{idx}"),
                    request_id=req_id,
                    priority_score=priority,
                    urgency_score=urgency,
                    rationale=rationale,
                    computed_at=SEED_BASE_TIME + timedelta(minutes=idx * 15, seconds=1),
                )
            )

    # ------------------------------------------------------------------
    # 8. Time Slots (5 zone arrival windows)
    # ------------------------------------------------------------------
    slots_spec = [
        ("slot:hatay-am", "zone:hatay", 0, 4, 8, 1),
        ("slot:maras-am", "zone:maras", 0, 4, 6, 1),
        ("slot:gaziantep-pm", "zone:gaziantep", 4, 8, 10, 0),
        ("slot:malatya-pm", "zone:malatya", 4, 8, 6, 0),
        ("slot:adana-pm", "zone:adana", 4, 8, 12, 0),
    ]
    for key, zone_key, start_h, end_h, max_veh, assigned_veh in slots_spec:
        _upsert_by_id(
            session,
            TimeSlot,
            seed_uuid(key),
            zone_id=seed_uuid(zone_key),
            starts_at=SEED_BASE_TIME + timedelta(hours=start_h),
            ends_at=SEED_BASE_TIME + timedelta(hours=end_h),
            max_vehicles=max_veh,
            assigned_vehicles=assigned_veh,
            version=1,
        )
    session.flush()

    # ------------------------------------------------------------------
    # 9. Sample Dispatch Orders (Shipments) + ShipmentItems + StockReservations
    # ------------------------------------------------------------------
    if _upsert_by_id(
        session,
        Shipment,
        seed_uuid("ship:1"),
        carrier_id=seed_uuid("user:carrier-1"),
        vehicle_id=seed_uuid("veh:1"),
        target_zone_id=seed_uuid("zone:hatay"),
        time_slot_id=seed_uuid("slot:hatay-am"),
        source_warehouse_id=seed_uuid("wh:hatay"),
        status="IN_TRANSIT",
        created_at=SEED_BASE_TIME + timedelta(hours=1),
        updated_at=SEED_BASE_TIME + timedelta(hours=1, minutes=30),
    ):
        session.add(
            ShipmentItem(
                id=seed_uuid("ship-item:1"),
                shipment_id=seed_uuid("ship:1"),
                aid_need_id=seed_uuid("need:1"),
                pledged_quantity=Decimal("100.00"),
                actual_delivered_quantity=None,
            )
        )
        session.add(
            StockReservation(
                id=seed_uuid("res:1"),
                stock_item_id=seed_uuid("stock:1"),
                shipment_item_id=seed_uuid("ship-item:1"),
                quantity=Decimal("100.00"),
                status="ACTIVE",
                created_at=SEED_BASE_TIME + timedelta(hours=1),
            )
        )

    if _upsert_by_id(
        session,
        Shipment,
        seed_uuid("ship:2"),
        carrier_id=seed_uuid("user:carrier-2"),
        vehicle_id=seed_uuid("veh:2"),
        target_zone_id=seed_uuid("zone:maras"),
        time_slot_id=seed_uuid("slot:maras-am"),
        source_warehouse_id=seed_uuid("wh:maras"),
        status="ASSIGNED",
        created_at=SEED_BASE_TIME + timedelta(hours=2),
        updated_at=SEED_BASE_TIME + timedelta(hours=2),
    ):
        session.add(
            ShipmentItem(
                id=seed_uuid("ship-item:2"),
                shipment_id=seed_uuid("ship:2"),
                aid_need_id=seed_uuid("need:4"),
                pledged_quantity=Decimal("30.00"),
                actual_delivered_quantity=None,
            )
        )
        session.add(
            StockReservation(
                id=seed_uuid("res:2"),
                stock_item_id=seed_uuid("stock:5"),
                shipment_item_id=seed_uuid("ship-item:2"),
                quantity=Decimal("30.00"),
                status="ACTIVE",
                created_at=SEED_BASE_TIME + timedelta(hours=2),
            )
        )

    # ------------------------------------------------------------------
    # 10. Initial Bootstrap Audit Entry (idempotent by deterministic UUID)
    # ------------------------------------------------------------------
    _upsert_by_id(
        session,
        AuditEntry,
        seed_uuid("audit:seed-bootstrap"),
        actor_id=seed_uuid("user:admin-1"),
        entity_type="System",
        entity_id=AFLOS_SEED_NAMESPACE,
        action="MVP_SEED_LOADED",
        occurred_at=SEED_BASE_TIME,
        payload={
            "warehouses": 5,
            "aid_requests": 20,
            "vehicles": 5,
            "aid_needs": 10,
            "sprint": "Sprint 3 MVP",
        },
    )

    session.commit()

    return SeedSummary(
        users=session.scalar(select(func.count()).select_from(UserAccount)) or 0,
        aid_zones=session.scalar(select(func.count()).select_from(AidZone)) or 0,
        warehouses=session.scalar(select(func.count()).select_from(Warehouse)) or 0,
        stock_items=session.scalar(select(func.count()).select_from(StockItem)) or 0,
        vehicles=session.scalar(select(func.count()).select_from(Vehicle)) or 0,
        aid_needs=session.scalar(select(func.count()).select_from(AidNeed)) or 0,
        aid_requests=session.scalar(select(func.count()).select_from(AidRequest)) or 0,
        aid_request_lines=session.scalar(select(func.count()).select_from(AidRequestLine)) or 0,
        triage_scores=session.scalar(select(func.count()).select_from(TriageScore)) or 0,
        time_slots=session.scalar(select(func.count()).select_from(TimeSlot)) or 0,
        shipments=session.scalar(select(func.count()).select_from(Shipment)) or 0,
    )


def main() -> None:
    """CLI entrypoint to initialize schema and seed the configured database."""
    engine = create_db_engine()
    init_db(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        summary = seed_database(session)
    print(f"AFLOS MVP seed complete: {summary}")


if __name__ == "__main__":
    main()
