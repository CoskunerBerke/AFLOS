# AFLOS — UML Structural & Behavioral Architecture (Sprint 4 Final Implemented Model)

**Issue:** [#76 — Verify Alembic/PostGIS Parity, Align C4/UML Diagrams & Author Architecture Defense](https://github.com/CoskunerBerke/AFLOS/issues/76) (superseding Sprint 2 [#31](https://github.com/CoskunerBerke/AFLOS/issues/31))  
**Architects:** Hüseyin Zor (`@kurdoglu25`), Mirza Akgöz (`@akgozmirza`)  
**Status:** **Sprint 4 Final Implemented Architecture (`v1.0.0` Readiness) — 100% parity with `backend/app/models/entities.py`, `backend/alembic/versions/0001_initial_aflos_schema.py`, and `backend/app/db/integrity.sql`.**  
**Notation:** OMG UML 2.5.1 structural (Class), behavioral (Sequence), and finite-state (State Machine) diagrams, plus a PostgreSQL 16 + PostGIS 3.4 relational ERD.

---

## 1. Authoritative Implementation Baselines & Parity Rules

Unlike the Sprint 2 draft (which modeled 15 proposed tables and deferred conflict resolution), this Sprint 4 model reflects the **actual implemented, migrated, and tested production schema** on `develop`:

- **SQLAlchemy 2.0 ORM Models:** [`backend/app/models/base.py`](../../backend/app/models/base.py) (`NAMING_CONVENTION`, `GUID`, `JSONType`) and [`backend/app/models/entities.py`](../../backend/app/models/entities.py) (**16 ORM classes**, including `TriageScore` added in Sprint 3, plus semantic aliases `InventoryItem = StockItem` and `DispatchOrder = Shipment`).
- **Alembic Migration & PostGIS DDL:** [`backend/alembic/versions/0001_initial_aflos_schema.py`](../../backend/alembic/versions/0001_initial_aflos_schema.py) and [`backend/alembic/env.py`](../../backend/alembic/env.py) (verified with `alembic current`, `alembic check` 0-drift, and `SELECT PostGIS_Version()` in CI `docker-check`).
- **Concurrency & Relational Integrity:** [`backend/app/db/locks.py`](../../backend/app/db/locks.py) (4 lock services), [`backend/app/db/integrity.py`](../../backend/app/db/integrity.py) (ORM listeners & FSM maps), and [`backend/app/db/integrity.sql`](../../backend/app/db/integrity.sql) (PostgreSQL triggers & PL/pgSQL functions).
- **REST API & Services:** [`backend/app/api/v1/router.py`](../../backend/app/api/v1/router.py) (8 endpoint modules, 22 domain endpoints; plus `GET /api/v1/health` in `main.py` = 23 `/api/v1` endpoints) and [`backend/app/services/`](../../backend/app/services/) (6 domain services).
- **Companion Architecture Docs:** [`c4_model.md`](c4_model.md), [`db_integrity_and_concurrency.md`](db_integrity_and_concurrency.md), and [`uml_schema_proposal.sql`](uml_schema_proposal.sql).

### Color & Notation Legend

- **Blue (`#1D4ED8` / `#EFF6FF`):** Core operational entities (`UserAccount`, `AidZone`, `AidRequest`, `AidRequestLine`, `AidNeed`, `TimeSlot`, `Vehicle`, `Shipment`, `ShipmentItem`).
- **Cyan (`#0284C7` / `#E0F2FE`):** Deterministic algorithmic triage entity (`TriageScore`, 1:1 with `AidRequest`).
- **Green (`#15803D` / `#F0FDF4`):** Warehouse `m³` capacity & physical stock soft-lock entities (`Warehouse`, `StockItem`, `StockReservation`) and PostgreSQL/PostGIS locks.
- **Purple (`#7C3AED` / `#F5F3FF`):** Governance, verification & replay ledger (`HandoverProof`, `AuditEntry`, `IdempotencyRecord`).
- **Dashed Amber (`#D97706` / `#FEF3C7`):** Post-v1.0 roadmap scope only (never claimed as implemented).

---

## 2. UML Class Diagram — Implemented Domain Model (16 ORM Entities)

![AFLOS Sprint 4 UML Class Diagram](diagrams/uml_class.svg)

Editable UML source: [`uml_class.puml`](diagrams/uml_class.puml) · Graphviz DOT source: [`uml_class.dot`](diagrams/uml_class.dot)

### 2.1 Implemented Entity Inventory & Semantic Aliases

| Package | ORM Class (`__tablename__`) | Aliases / Stereotypes | Key Implemented Properties & Invariants |
| :--- | :--- | :--- | :--- |
| **Access & Governance** | `UserAccount` (`user_account`) | 6 RBAC Roles | `email` `UNIQUE`, `role CHECK` (`REPORTER`, `CARRIER`, `FIELD_STAFF`, `WAREHOUSE_STAFF`, `COORDINATOR`, `ADMIN`) |
| **Access & Governance** | `HandoverProof` (`handover_proof`) | Last-Mile Proof | `proof_method` (`PLATE_CODE \| SIGNED_QR`), `proof_hash`, `server_verified` |
| **Access & Governance** | `AuditEntry` (`audit_entry`) | `<<append-only>>` | Blocked from `UPDATE`/`DELETE` via ORM listener (`ImmutableAuditError`) & PG trigger (`42501`) |
| **Access & Governance** | `IdempotencyRecord` (`idempotency_record`) | 24h Replay Ledger | Composite `UNIQUE ux_idempotency_request(actor_scope, http_method, path, idempotency_key)` |
| **Intake, Triage & Zones** | `AidZone` (`aid_zone`) | `<<PostGIS GiST>>` | `name UNIQUE`, WGS-84 `CHECK`, `status` (`ACTIVE \| DEACTIVATED`) |
| **Intake, Triage & Zones** | `AidRequest` (`aid_request`) | `<<PostGIS GiST, 6-State FSM>>` | `category`, `affected_people >= 1`, vulnerability flags, `contact_phone_encrypted` (`BYTEA`), `tracking_token_hash UNIQUE`, `review_status`, `lifecycle_state` |
| **Intake, Triage & Zones** | `AidRequestLine` (`aid_request_line`) | `CASCADE` Child | `quantity > 0`, 7 Sphere categories |
| **Intake, Triage & Zones** | `TriageScore` (`triage_score`) | `<<US-02 1:1>>` | `request_id UNIQUE CASCADE`, `priority_score` (`0..100`), `urgency_score` (`1.0..10.0`), `rationale` |
| **Intake, Triage & Zones** | `AidNeed` (`aid_need`) | Optimistic `version` | Property `open_deficit`; `CHECK reserved + delivered <= required` |
| **Warehouses & Stock** | `Warehouse` (`warehouse`) | `<<PostGIS GiST, US-10>>` | Properties `available_capacity_m3`, `occupancy_ratio`; `CHECK used_capacity_m3 <= max_capacity_m3`, `version` |
| **Warehouses & Stock** | `StockItem` (`stock_item`) | Alias: **`InventoryItem`** | Property `available_quantity`; `CHECK reserved_quantity <= on_hand_quantity`, `unit_volume_m3 > 0`, `version` |
| **Warehouses & Stock** | `StockReservation` (`stock_reservation`) | `REQ-FR-204` Soft-Lock | `quantity > 0`, `status` (`ACTIVE \| RELEASED \| CONSUMED`) |
| **Fleet, Slots & Dispatch** | `TimeSlot` (`time_slot`) | Arrival Quota Lock | Property `has_capacity`; `CHECK starts_at < ends_at`, `0 <= assigned_vehicles <= max_vehicles`, `version` |
| **Fleet, Slots & Dispatch** | `Vehicle` (`vehicle`) | US-04 Fleet | `license_plate UNIQUE`, `vehicle_type` (4 types), `capacity_kg > 0`, `capacity_m3 > 0` |
| **Fleet, Slots & Dispatch** | `Shipment` (`shipment`) | Alias: **`DispatchOrder`**, `<<7-State FSM>>` | 5 FKs (`carrier`, `vehicle`, `target_zone`, `time_slot`, optional `source_warehouse`), `status` (`ASSIGNED` default) |
| **Fleet, Slots & Dispatch** | `ShipmentItem` (`shipment_item`) | `CASCADE` Child | `pledged_quantity > 0`, `actual_delivered_quantity >= 0` |

---

## 3. Entity-Relationship Diagram — PostgreSQL 16 + PostGIS 3.4 Physical Schema

![AFLOS PostgreSQL 16 + PostGIS 3.4 ERD](diagrams/uml_erd.svg)

Editable ERD source: [`uml_erd.dot`](diagrams/uml_erd.dot) · Synchronized PostgreSQL/PostGIS DDL: [`uml_schema_proposal.sql`](uml_schema_proposal.sql)

### 3.1 Schema Parity & Integrity Summary (Revision `0001`)

| Schema Dimension | Count / Specification | Source Verification |
| :--- | :--- | :--- |
| **Tables** | **16** relational tables (`alembic_version` managed by Alembic) | `0001_initial_aflos_schema.py` & `entities.py` |
| **Foreign Keys & `ON DELETE`** | **21 FKs** total: **14 `RESTRICT`** (operational protection), **3 `CASCADE`** (`aid_request_line`, `triage_score`, `shipment_item`), **4 `SET NULL`** (`warehouse.zone_id`, `aid_request.reporter_id`, `aid_request.zone_id`, `audit_entry.actor_id`) | `0001_initial_aflos_schema.py` |
| **`UNIQUE` & `CHECK` Constraints** | **7 `UNIQUE`** constraints + **47 `CHECK`** domain/capacity/coordinate constraints under standardized `NAMING_CONVENTION` | `base.py`, `entities.py`, `uml_schema_proposal.sql` |
| **B-Tree Indexes** | **26 explicit B-Tree indexes** covering all FK columns plus query composites (`ix_request_review_zone`, `ix_aid_request_category_submitted`, `ix_triage_score_priority`, `ix_slot_zone`, `ix_shipment_zone`, `ix_audit_entity`, `ix_idempotency_record_expires_at`) | `0001_initial_aflos_schema.py` |
| **PostGIS Spatial Indexes (`NFR-PE-03`)** | **3 SRID 4326 GiST functional indexes**: `ix_aid_zone_location_gist`, `ix_warehouse_location_gist`, `ix_aid_request_location_gist` (`CREATE EXTENSION IF NOT EXISTS postgis`) | `0001_initial_aflos_schema.py`, `alembic/env.py` |
| **PostgreSQL Triggers (3)** | `trg_audit_entry_immutable`, `trg_aid_request_state_guard`, `trg_shipment_status_guard` | `integrity.sql`, `0001_initial_aflos_schema.py` |
| **PL/pgSQL Functions (5)** | `aflos_prevent_audit_mutation()`, `aflos_guard_aid_request_state()`, `aflos_guard_shipment_status()`, `aflos_reserve_warehouse_capacity(UUID, NUMERIC)`, `aflos_reserve_stock_item(UUID, NUMERIC)` | `integrity.sql`, `0001_initial_aflos_schema.py` |
| **Cross-Dialect Portability** | `GUID` -> PG `UUID` / SQLite `CHAR(36)`; `JSONType` -> PG `JSONB` / SQLite `JSON`; `alembic/env.py` executes `SET LOCAL search_path TO public` and excludes PostGIS catalog tables (`spatial_ref_sys`, `tiger`, `topology`) | `base.py`, `alembic/env.py` |

---

## 4. Behavioral Sequence 1 — Citizen Aid Request Intake, Triage & KVKK Tracking

![Sequence 1 — Citizen Aid Request Intake, Triage & KVKK Tracking](diagrams/uml_sequence_citizen_request.svg)

Editable PlantUML source: [`uml_sequence_citizen_request.puml`](diagrams/uml_sequence_citizen_request.puml)

**Implemented Flow (`backend/app/api/v1/endpoints/requests.py`, `backend/app/services/triage.py`):**
1. Citizen fills the intake form (`CitizenRequestForm.tsx`) and submits `POST /api/v1/requests` with optional `Idempotency-Key`.
2. Backend validates coordinates against Türkiye operational bounds (`lat 35.80..42.20`, `lon 25.60..44.90`; rejects outside coordinates with `400 ERR_GEO_OUT_OF_BOUNDS`).
3. If `Idempotency-Key` is supplied, backend checks `idempotency_record` (`ux_idempotency_request`, 24h TTL): matching SHA-256 payload hashes immediately replay the cached `201 AidRequestCreatedReceipt`, while mismatched payloads return `409 IDEMPOTENCY_CONFLICT`.
4. Backend resolves `zone_id` (explicit active zone or auto-matched nearest active `AidZone` within `150 km`) and runs `TriageService.find_spatial_duplicate()` (`50 m` Haversine radius, `6 h` window, same category).
5. Backend generates a collision-free `AFLOS-TRK-XXXXXXXX` token, stores only its SHA-256 hash (`tracking_token_hash`), encrypts `contact_phone` into `contact_phone_encrypted` (`BYTEA`), inserts `aid_request` (`PENDING` / `PENDING_VERIFICATION`) + `aid_request_line`(s), attaches deterministic `TriageScore` (`priority_score` `0–100`, `urgency_score` `1.0–10.0`, rationale), appends an `AuditEntry` (`AID_REQUEST_SUBMITTED`), and commits atomically with `IdempotencyRecord`.
6. Subsequent anonymous tracking via `GET /api/v1/requests/track/{tracking_code}` hashes the token with SHA-256, omits all PII/phone data, and quantizes coordinates to `0.005°` (~500m grid) for KVKK privacy.

---

## 5. Behavioral Sequence 2 — Coordinator Dispatch, Concurrency Locks & Mission Settlement

![Sequence 2 — Coordinator Dispatch, Concurrency Locks & Mission Settlement](diagrams/uml_sequence_alloc_dispatch.svg)

Editable PlantUML source: [`uml_sequence_alloc_dispatch.puml`](diagrams/uml_sequence_alloc_dispatch.puml)

**Implemented Flow (`endpoints/dispatch.py`, `endpoints/warehouses.py`, `services/dispatch_service.py`, `services/warehouse_capacity_service.py`, `db/locks.py`):**
1. **US-04 Atomic Dispatch Creation (`POST /api/v1/dispatch`):** Authorized `COORDINATOR`/`ADMIN` assigns a vehicle, carrier, active `AidZone`, `TimeSlot`, optional `source_warehouse_id`, optional `aid_request_id`, and supply items. Within one ACID transaction:
   - `TimeSlotLockService.book_vehicle_slot()` locks the slot (`FOR UPDATE` + `version` CAS) and increments `assigned_vehicles`.
   - `AidNeedLockService.reserve_need()` atomically reserves each item's need deficit (`reserved + delivered + qty <= required`).
   - When `stock_item_id` is supplied, `StockReservationLockService.reserve_stock()` soft-locks physical stock (`reserved + qty <= on_hand`), creates an `ACTIVE` `StockReservation`, and logs `STOCK_RESERVED`.
   - If `aid_request_id` is provided, `AidRequest.lifecycle_state` advances `VERIFIED -> DISPATCHED` (enforced by FSM guard).
   - An immutable `AuditEntry` (`DISPATCH_CREATED`) is appended; any `409` contention/overflow rolls back the entire transaction.
2. **US-10 Warehouse `m³` Capacity Control (`POST /api/v1/warehouses/{id}/capacity/reserve|release` & `/capacity/transfer`):** `WarehouseCapacityLockService` serializes volume updates via `SELECT ... FOR UPDATE` + `version` CAS (`used + delta <= max_capacity_m3`). Transfers pre-lock both warehouses in strictly **ascending UUID order** to mathematically eliminate cyclic deadlocks.
3. **US-05 Mission Status Settlement (`PATCH /api/v1/missions/{id}/status`):** Enforces `CARRIER` mission ownership and `SHIPMENT_TRANSITIONS` FSM rules:
   - On `DELIVERED`: consumes `ACTIVE` `StockReservation`s (`on_hand -= qty`, `reserved -= qty`), settles `AidNeed` via `AidNeedLockService.confirm_delivery()`, and persists `HandoverProof` (`PLATE_CODE` or `SIGNED_QR`, `server_verified=true`) when proof metadata is supplied.
   - On `CANCELLED` or `NO_SHOW`: releases the booked `TimeSlot` vehicle slot and releases all `ACTIVE` `StockReservation`s back into available warehouse stock.
   - Appends `AuditEntry` (`SHIPMENT_STATUS_UPDATED`) atomically.

---

## 6. Behavioral Sequence 3 — Idempotent Replay, Handover Proof & Audit Immutability

![Sequence 3 — Idempotent Replay, Handover Proof & Audit Immutability](diagrams/uml_sequence_offline_sync.svg)

Editable PlantUML source: [`uml_sequence_offline_sync.puml`](diagrams/uml_sequence_offline_sync.puml)

This behavioral view clearly separates **Sprint 4 implemented resilience mechanisms** from **Post-v1.0 offline PWA roadmap items**:

- **Implemented — Server-Side 24h Idempotency Ledger:** `POST /api/v1/requests` persists `IdempotencyRecord` keyed by `(actor_scope, http_method, path, idempotency_key)` with SHA-256 `payload_hash` verification, preventing duplicate aid records during flaky disaster connectivity retries.
- **Implemented — Server-Verified `HandoverProof` & Append-Only Audit Immutability (`REQ-FR-404`):** Mission delivery persists `HandoverProof` (`PLATE_CODE`/`SIGNED_QR`) and `AuditEntry`. Any `UPDATE` or `DELETE` on `audit_entry` is rejected both in Python (`ImmutableAuditError` -> HTTP `409 IMMUTABLE_AUDIT`) and in PostgreSQL (`trg_audit_entry_immutable` -> `ERRCODE 42501`). Administrators query the audit trail read-only via `GET /api/v1/admin/audit-logs` with recursive sensitive-key redaction (`AuditService`) and `Cache-Control: no-store`.
- **Implemented — Frontend Live/Demo Fallback:** `frontend/src/services/apiClient.ts` probes `GET /api/v1/health` (1500 ms timeout) and switches the UI smoothly to local seeded Demo Mode when the backend is unreachable.
- **Post-v1.0 Roadmap (Not Implemented in Sprint 4):** Browser PWA Service Worker + IndexedDB offline mutation queue (`SRS FR-405`). Because the backend already implements `IdempotencyRecord` replay semantics, adding a browser IndexedDB replay client in a future release requires zero schema rework.

---

## 7. Implemented Dual Finite State Machines (`AidRequest` & `Shipment`)

![AFLOS Dual Finite State Machines — AidRequest 6-State & Shipment 7-State](diagrams/uml_aid_request_state.svg)

Editable UML source: [`uml_aid_request_state.puml`](diagrams/uml_aid_request_state.puml) · Graphviz DOT source: [`uml_aid_request_state.dot`](diagrams/uml_aid_request_state.dot)

`AidRequest.lifecycle_state` and `Shipment.status` are **strictly separate** finite state machines enforced 1-to-1 by both `backend/app/db/integrity.py` (SQLAlchemy `before_update` listeners) and `backend/app/db/integrity.sql` / `0001_initial_aflos_schema.py` (PostgreSQL `BEFORE UPDATE` triggers raising `ERRCODE 23514`):

### 7.1 `AidRequest.lifecycle_state` (6 States — `AID_REQUEST_TRANSITIONS`)

| From State | Allowed Next States | Operational Trigger / Notes |
| :--- | :--- | :--- |
| **`PENDING`** | `VERIFIED`, `REJECTED` | `PATCH /api/v1/requests/{id}/review` (Coordinator verification or rejection) |
| **`VERIFIED`** | `DISPATCHED`, `REJECTED`, `ARCHIVED` | `POST /api/v1/dispatch` (`aid_request_id`), late rejection, or manual archival |
| **`DISPATCHED`** | `DELIVERED`, `VERIFIED` | Fulfillment confirmation (`DELIVERED`) or re-queue/revert back to `VERIFIED` |
| **`DELIVERED`** | `ARCHIVED` | Case closure with immutable `AuditEntry` |
| **`REJECTED`** | `ARCHIVED` | Rejected case archived |
| **`ARCHIVED`** | *(terminal)* | No outgoing transitions permitted |

### 7.2 `Shipment.status` / `DispatchOrder` (7 States — `SHIPMENT_TRANSITIONS`)

| From State | Allowed Next States | Transactional Side Effects (`DispatchService.update_mission_status`) |
| :--- | :--- | :--- |
| **`ASSIGNED`** | `CONFIRMED`, `IN_TRANSIT`, `EN_ROUTE`, `CANCELLED` | Initial state on `POST /api/v1/dispatch`; `CANCELLED` releases slot & stock |
| **`CONFIRMED`** | `IN_TRANSIT`, `EN_ROUTE`, `CANCELLED`, `NO_SHOW` | `CANCELLED` / `NO_SHOW` release `TimeSlot` vehicle quota & `StockReservation`s |
| **`IN_TRANSIT`** | `DELIVERED`, `CANCELLED` | `DELIVERED` consumes stock, confirms `AidNeed` delivery & stores `HandoverProof`; `CANCELLED` releases slot & stock |
| **`EN_ROUTE`** | `DELIVERED`, `CANCELLED` | Equivalent in-transit status alias; same settlement & cancellation guarantees |
| **`DELIVERED`** | *(terminal)* | Immutable final state |
| **`CANCELLED`** | *(terminal)* | Immutable final state |
| **`NO_SHOW`** | *(terminal)* | Immutable final state |

---

## 8. Sprint 4 Traceability & Validation Summary

| UML / ERD Deliverable | Files | Sprint 4 Verified Parity |
| :--- | :--- | :--- |
| **Domain Class Diagram** | `uml_class.svg`, `uml_class.puml`, `uml_class.dot` | 16 ORM classes (incl. `TriageScore`), exact column types & properties, `InventoryItem`/`DispatchOrder` aliases, all 21 FK associations |
| **PostgreSQL/PostGIS ERD & DDL** | `uml_erd.svg`, `uml_erd.dot`, `uml_schema_proposal.sql` | 16 tables, 21 FKs (`RESTRICT`/`CASCADE`/`SET NULL`), 7 `UNIQUE`, 47 `CHECK`, 26 B-Tree + 3 SRID 4326 GiST indexes, 3 triggers, 5 PL/pgSQL functions |
| **Sequence 1 (Intake & Triage)** | `uml_sequence_citizen_request.svg`, `.puml` | `POST /api/v1/requests`, Türkiye bounds, 24h `IdempotencyRecord`, `TriageService` 0–100 + 50m/6h duplicate check, `AFLOS-TRK-*` SHA-256 tracking |
| **Sequence 2 (Dispatch & Locks)** | `uml_sequence_alloc_dispatch.svg`, `.puml` | `POST /api/v1/dispatch`, `POST /warehouses/*/capacity/*`, `PATCH /missions/{id}/status`, all 4 DB lock services (`locks.py`) |
| **Sequence 3 (Replay & Audit)** | `uml_sequence_offline_sync.svg`, `.puml` | Implemented `IdempotencyRecord` + `HandoverProof` + `AuditEntry` immutability + `apiClient.ts` fallback clearly distinguished from Post-v1.0 PWA IndexedDB |
| **Dual State Machines** | `uml_aid_request_state.svg`, `.puml`, `.dot` | `AidRequest` 6-state FSM + `Shipment` 7-state FSM matching `integrity.py` & `integrity.sql` 1-to-1 |
| **Validation Report** | [`uml_validation_report.json`](uml_validation_report.json) | Machine-readable Sprint 4 parity inventory and XML validation summary |
