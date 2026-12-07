# AFLOS — Sprint 3 Database Integrity, Concurrency Locks & Seed Data Architecture

**Role:** Database & Integrity  
**Owner:** Mirza Akgöz (`@akgozmirza`)  
**Sprint:** Sprint 3 — MVP, CI/CD & Automated Unit Testing (`v0.3.0-mvp`)  
**Traceability:** `US-10`, `REQ-FR-204`, `REQ-FR-301`, `REQ-FR-404`, `docs/architecture/uml_schema_proposal.sql`

---

## 1. Overview & Delivered Components

This deliverable establishes the database-level integrity, concurrency locking, and idempotent MVP seeding infrastructure under `backend/`:

| Module | Path | Responsibility |
| :--- | :--- | :--- |
| **ORM Base & Cross-Dialect Types** | `backend/app/models/base.py` | Standardized constraint naming convention, cross-dialect `GUID` (PostgreSQL `UUID` / SQLite `CHAR(36)`), and `JSONType` (`JSONB` / `JSON`). |
| **Domain Models & Constraints** | `backend/app/models/entities.py` | Full UML-aligned ORM models with `CHECK`, `UNIQUE`, `INDEX`, explicit `ON DELETE` policies, and optimistic `version` counters. |
| **DB Session & Integrity Hooks** | `backend/app/db/session.py`, `backend/app/db/integrity.py` | Engine/session factory, SQLite `PRAGMA foreign_keys=ON` & WAL setup, append-only `AuditEntry` guard, and `AidRequest`/`Shipment` state-machine listeners. |
| **Concurrency & Capacity Locks** | `backend/app/db/locks.py` | `SELECT ... FOR UPDATE` + atomic conditional `UPDATE` services for Warehouse capacity, Stock reservations, TimeSlot booking, and AidNeed allocation. |
| **MVP Seed Loader** | `backend/app/db/seeds.py` | Deterministic, idempotent UUIDv5 demo dataset loader runnable via Python API or CLI (`python -m app.db.seeds`). |
| **PostgreSQL Triggers & Functions** | `backend/app/db/integrity.sql` | Engine-level PostgreSQL triggers for `audit_entry` immutability, state-machine guards, and PL/pgSQL `SELECT ... FOR UPDATE` helpers. |
| **Automated Test Suite** | `backend/tests/test_seeds.py`, `test_concurrency_locks.py`, `test_db_integrity.py` | 18 automated unit, multi-threaded concurrency, and relational-integrity tests (>90% coverage). |

---

## 2. MVP Seed Dataset (`backend/app/db/seeds.py`)

All seeded entities use deterministic `UUIDv5` identifiers derived from `AFLOS_SEED_NAMESPACE`, making repeated executions strictly **idempotent**.

| Entity | Seeded Count | Summary |
| :--- | :---: | :--- |
| **Warehouses** (`warehouse`) | **5** | Hatay Antakya (`500 m3`), Kahramanmaraş Onikişubat (`450 m3`), Gaziantep Nurdağı (`600 m3`), Malatya Yeşilyurt (`350 m3`), Adana İncirlik (`1000 m3`). |
| **Aid Requests** (`aid_request`) | **20** | Distributed across 5 active disaster zones, covering all Sphere categories (`SEARCH_AND_RESCUE`, `MEDICAL`, `SHELTER`, `WATER`, `FOOD`, `HYGIENE`, `POWER_HEATING`) with `AidRequestLine` and `TriageScore` records. |
| **Vehicles** (`vehicle`) | **5** | `PICKUP`, `VAN`, `RIGID_TRUCK` (x2), and `ARTICULATED_LORRY` with unique Turkish plates (`31 AFL 101` – `01 AFL 505`) and kg/$m^3$ payload limits. |
| **Aid Needs** (`aid_need`) | **10** | 2 core humanitarian supply needs per disaster zone with valid `required`, `reserved`, and `delivered` quantities. |
| **Stock Items** (`stock_item`) | **15** | 3 categorized inventory lines per warehouse with barcodes, lot numbers, and unit volumes ($m^3$). |
| **Supporting Records** | **27** | 15 `UserAccount`s (all 6 RBAC roles), 5 `AidZone`s, 5 `TimeSlot`s, 2 active `Shipment`s with `StockReservation`s, and 1 bootstrap `AuditEntry`. |

### Running the Seed Loader

```bash
cd backend
python -m app.db.seeds
```

---

## 3. Concurrency & Capacity Locking Strategy (`backend/app/db/locks.py`)

To prevent race conditions, double-allocations, and warehouse capacity overflows under concurrent coordinator and carrier traffic, all critical mutations use **defense-in-depth locking**:

1. **Pessimistic Row Locking (`SELECT ... FOR UPDATE`):** On PostgreSQL, target rows (`warehouse`, `stock_item`, `time_slot`, `aid_need`) are locked exclusively for the duration of the transaction.
2. **Atomic Conditional Update + Optimistic `version` Check:**
   ```sql
   UPDATE warehouse
      SET used_capacity_m3 = used_capacity_m3 + :delta,
          version = version + 1
    WHERE id = :warehouse_id
      AND version = :expected_version
      AND used_capacity_m3 + :delta <= max_capacity_m3;
   ```
   Ensures zero lost updates and enforces the capacity ceiling atomically even on dialects where `FOR UPDATE` is a no-op (e.g., SQLite in CI tests).
3. **Deadlock Prevention (Deterministic Lock Ordering):** Multi-row operations (`WarehouseCapacityLockService.transfer_capacity` and `StockReservationLockService.reserve_stock_batch`) always sort target UUIDs in ascending order before acquiring `FOR UPDATE` locks, preventing cyclic wait deadlocks.

---

## 4. Relational Integrity Matrix

### 4.1 Foreign Key Deletion Policies
- **`ON DELETE RESTRICT`**: Protects active operational records (`stock_item.warehouse_id`, `vehicle.carrier_id`, `shipment.*`, `stock_reservation.*`, `aid_need.zone_id`, `time_slot.zone_id`, `handover_proof.*`).
- **`ON DELETE CASCADE`**: Cleans up tightly-owned child rows (`aid_request_line.request_id`, `triage_score.request_id`, `shipment_item.shipment_id`).
- **`ON DELETE SET NULL`**: Preserves historical records when optional references are removed (`audit_entry.actor_id`, `aid_request.reporter_id`, `warehouse.zone_id`).

### 4.2 Domain `CHECK` & `UNIQUE` Constraints
- **Warehouse Capacity (`US-10`)**: `max_capacity_m3 > 0`, `0 <= used_capacity_m3 <= max_capacity_m3`.
- **Inventory Soft-Lock (`REQ-FR-204`)**: `on_hand_quantity >= 0`, `0 <= reserved_quantity <= on_hand_quantity`.
- **Aid Need Allocation**: `reserved_quantity + delivered_quantity <= required_quantity`.
- **Time Slot Congestion Control**: `starts_at < ends_at`, `0 <= assigned_vehicles <= max_vehicles`.
- **Geographic Bounds**: `latitude BETWEEN -90 AND 90`, `longitude BETWEEN -180 AND 180`.
- **Uniqueness**: `vehicle.license_plate`, `user_account.email`, `aid_request.tracking_token_hash`, and composite `idempotency_record(actor_scope, http_method, path, idempotency_key)`.

### 4.3 Immutable Audit Trail & State-Machine Guards
- **`AuditEntry` (`REQ-FR-404`)**: Blocked from `UPDATE` and `DELETE` via SQLAlchemy ORM listeners (`ImmutableAuditError`) and PostgreSQL `trg_audit_entry_immutable`.
- **State Transitions**: Illegal jumps (e.g., `AidRequest` `PENDING -> DELIVERED` or `Shipment` `ASSIGNED -> DELIVERED`) are rejected via ORM listeners (`InvalidStateTransitionError`) and PostgreSQL triggers (`trg_aid_request_state_guard`, `trg_shipment_status_guard`).

---

## 5. Verification

```bash
cd backend
pytest --cov=app --cov-report=term-missing --cov-fail-under=50
```
