# AFLOS — C4 Architectural Model & ADRs (Sprint 4 Final Implemented Architecture)

**Issue:** [#76 — Verify Alembic/PostGIS Parity, Align C4/UML Diagrams & Author Architecture Defense](https://github.com/CoskunerBerke/AFLOS/issues/76) (superseding Sprint 2 [#30](https://github.com/CoskunerBerke/AFLOS/issues/30))  
**Architects:** Hüseyin Zor (`@kurdoglu25`), Mirza Akgöz (`@akgozmirza`)  
**Status:** **Sprint 4 Final Implemented Architecture (`v1.0.0` Readiness) — 100% synchronized with `develop`.**  
**Codebase Baselines:**
- Backend FastAPI Modular Monolith: `backend/app/` (`APP_VERSION = "0.3.0-mvp"`, 8 API v1 routers / 22 domain endpoints + `/api/v1/health` = 23 `/api/v1` endpoints, 6 domain services, 4 concurrency lock services, 16 SQLAlchemy 2.0 ORM entities)
- Database & Migrations: `backend/alembic/versions/0001_initial_aflos_schema.py`, `backend/app/db/integrity.py`, `backend/app/db/integrity.sql`, `backend/app/db/locks.py`, `backend/app/db/seeds.py`
- Web SPA Frontend: `frontend/` (React 19 + TypeScript 5.7 + Vite 6.2 + Tailwind CSS 4 + Leaflet 1.9, 10 UI components, Vitest coverage)
- Deployment & Quality Gates: `docker-compose.yml`, `docker-compose.sonar.yml`, `render.yaml`, `vercel.json`, `sonar-project.properties`, `.github/workflows/ci.yml`

---

## 1. Architectural Scope & Implemented vs Roadmap Boundaries

AFLOS (**Afet Lojistiği ve Yardım Koordinasyon Sistemi**) is a disaster logistics and emergency aid coordination platform. Following the Sprint 2 design drafts, the platform was implemented in Sprints 3–4 as a cohesive **modular monolith** backed by **PostgreSQL 16 + PostGIS 3.4** and a role-scoped **React 19 + Leaflet** single-page application.

To guarantee complete technical honesty for jury defense, all diagrams and tables distinguish two categories:

- **Implemented in Sprint 4 (solid blue / purple / green / teal):** Verified, running code, database schema, constraints, triggers, APIs, UI modules, Docker/cloud deployments, and CI checks on `develop`.
- **Post-v1.0 Roadmap (dashed amber):** Deferred SRS capabilities (`FR-105` Cellular SMS Gateway, `FR-303/305/402` Road-Hazard Routing & GPS Telemetry, `FR-405` Browser PWA Service Worker + IndexedDB queue, and optional Redis caching) that are intentionally **not** deployed in `v1.0.0`.

> **Sprint 4 Parallel Branch Note:** Core Sprint 4 additions already merged on `develop` include Admin audit logs (`GET /api/v1/admin/audit-logs`), fleet vehicles (`GET /api/v1/vehicles`), zone arrival time slots (`GET /api/v1/time-slots`), SonarQube static analysis, and Docker Alembic/PostGIS parity checks (PRs #77 and #78). Separate open Sprint 4 tracks (such as citizen self-registration/dashboard extensions under Issue #73 and Playwright E2E under Issue #71) remain tracked on feature branches and are not claimed as merged here.

---

## 2. C4 Level 1 — System Context

![C4 Level 1 — Sprint 4 Final System Context](diagrams/c4_level1_context.svg)

Editable sources: [Graphviz DOT](diagrams/c4_level1_context.dot) · [Mermaid](diagrams/c4_level1_context.mmd) · [Structurizr DSL](diagrams/aflos_c4_workspace.dsl)

### 2.1 Implemented RBAC Actors (`backend/app/models/entities.py::USER_ROLES`)

| Actor Role | Primary Operational Workflows | Key Implemented Endpoints & UI Tabs |
| :--- | :--- | :--- |
| **`REPORTER`** (Citizen / Reporter) | Submits geolocated emergency aid requests with vulnerability flags; anonymously tracks request status via `AFLOS-TRK-*` token; views GIS map | `POST /api/v1/requests`, `GET /api/v1/requests/track/{code}`, `GET /api/v1/map/layers`; UI: `CitizenRequestForm`, `LeafletGisMap` |
| **`CARRIER`** (Carrier / Driver) | Inspects own assigned missions and own fleet vehicles; transitions mission status and submits delivery handover proofs | `GET /api/v1/dispatch`, `GET /api/v1/vehicles`, `PATCH /api/v1/missions/{id}/status`; UI: `CarrierMissionPanel`, `LeafletGisMap` |
| **`FIELD_STAFF`** (Field Staff) | Submits field aid requests, inspects regional dispatches/slots, confirms last-mile handovers | `POST /api/v1/requests`, `GET /api/v1/dispatch`, `PATCH /api/v1/missions/{id}/status`; UI: `LeafletGisMap`, `CarrierMissionPanel`, `CitizenRequestForm` |
| **`WAREHOUSE_STAFF`** (Warehouse Staff) | Monitors hub capacity occupancy (`m³`) and executes atomic reserve, release, and transfer mutations | `GET /api/v1/warehouses`, `POST /api/v1/warehouses/{id}/capacity/reserve\|release`, `POST /api/v1/warehouses/capacity/transfer`; UI: `WarehouseSummary`, `LeafletGisMap` |
| **`COORDINATOR`** (Crisis Coordinator) | Reviews priority-sorted triage queue (`VERIFIED`/`REJECTED`), creates atomic dispatch orders, manages fleet, slots, and warehouses | `GET /api/v1/requests`, `PATCH /api/v1/requests/{id}/review`, `POST /api/v1/dispatch`, `GET /api/v1/vehicles`, `GET /api/v1/time-slots`, `POST /api/v1/warehouses/*`; UI: `CoordinatorPanel` |
| **`ADMIN`** (System Administrator) | Full operational access plus exclusive read-only access to the redacted append-only audit trail | All endpoints + `GET /api/v1/admin/audit-logs` (`ADMIN`-only, `Cache-Control: no-store`) |

### 2.2 External Systems, CI/CD & Post-v1.0 Roadmap Integrations

- **OpenStreetMap Tile Servers (Implemented — HTTPS):** Supplies WGS-84 raster basemap tiles rendered by Leaflet 1.9 (`frontend/src/components/LeafletGisMap.tsx`).
- **GitHub Actions & SonarQube (Implemented — CI/CD):** 5-job workflow (`.github/workflows/ci.yml`) executing deliverable/OpenAPI checks, backend `ruff` + `pytest` (`--cov-fail-under=50`), frontend `tsc --noEmit` + Vitest coverage + Vite build, SonarQube static analysis (`sonar-project.properties`, `docker-compose.sonar.yml`), and Docker Compose smoke + Alembic/PostGIS parity checks.
- **Docker Compose / Render / Vercel (Implemented — Runtime Hosting):** Local full-stack orchestration (`docker-compose.yml`), Render Python web service (`render.yaml`), and Vercel unified SPA + Python serverless rewrite (`vercel.json`, `api/index.py`).
- **Cellular SMS Gateway & Road Hazard/Telemetry Feeds (Post-v1.0 Roadmap — Not Implemented):** Modeled with dashed amber borders to clearly separate future SRS extensions (`FR-105`, `FR-303`, `FR-305`, `FR-402`) from delivered software.

---

## 3. C4 Level 2 — Container Architecture

![C4 Level 2 — Sprint 4 Final Containers](diagrams/c4_level2_containers.svg)

Editable sources: [Graphviz DOT](diagrams/c4_level2_containers.dot) · [Mermaid](diagrams/c4_level2_containers.mmd) · [Structurizr DSL](diagrams/aflos_c4_workspace.dsl)

| Container | Technology & Source Evidence | Responsibility & Status |
| :--- | :--- | :--- |
| **NGINX / Vercel Edge** | `nginx:alpine` (`frontend/Dockerfile`, `frontend/nginx.conf`) & Vercel Edge (`vercel.json`) | **Implemented.** Serves static Vite production bundle (`frontend/dist`) and proxies `/api/*` to FastAPI (`http://backend:8000/api/` in Docker Compose; `/api/index.py` on Vercel) plus SPA fallback to `/index.html`. |
| **Web SPA Frontend** | React 19, TypeScript 5.7, Vite 6.2, Tailwind CSS 4, Leaflet 1.9, Lucide React (`frontend/package.json`) | **Implemented.** Tabbed RBAC interface (`Navbar`, `LoginModal`, `HomeOverview`, `AboutPage`, `ContactPage`, `LeafletGisMap`, `CitizenRequestForm`, `CoordinatorPanel`, `CarrierMissionPanel`, `WarehouseSummary`). `AflosApiClient` (`frontend/src/services/apiClient.ts`) checks `/api/v1/health` and falls back cleanly to local Demo Mode when unreachable. |
| **FastAPI REST API** | Python 3.11-slim, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn (`backend/Dockerfile`, `backend/app/main.py`) | **Implemented.** Modular monolith running retry-guarded `alembic upgrade head` (5x) before starting Uvicorn (`--workers 1`), exposing 22 router domain endpoints + `/api/v1/health` (23 `/api/v1/*` endpoints total), HS256 JWT + `X-API-Key` RBAC, deterministic triage, GeoJSON layers, atomic dispatch/warehouse locks, and `/healthz`. |
| **PostgreSQL 16 + PostGIS 3.4** | `postgis/postgis:16-3.4-alpine` (`docker-compose.yml`, `alembic/versions/0001_initial_aflos_schema.py`) | **Implemented (Production Primary).** Stores all 16 relational tables, 21 FKs with explicit `ON DELETE` policies, 26 B-Tree + 3 SRID 4326 GiST spatial indexes, 3 integrity triggers (`audit_entry`, `aid_request`, `shipment`), and 5 PL/pgSQL functions. |
| **SQLite 3 Hermetic Store** | SQLite 3 (`backend/app/db/session.py`, `backend/app/db/integrity.py`) | **Implemented (CI & Cloud Fallback).** Used by `pytest` CI and zero-config local/Render/Vercel fallback via cross-dialect `GUID` (`CHAR(36)`) & `JSONType` (`JSON`), enforcing `PRAGMA foreign_keys=ON`, `busy_timeout=5000`, WAL mode, and identical SQLAlchemy ORM integrity listeners. |
| **PWA Service Worker + IndexedDB** | Browser PWA (`SRS FR-405`) | **Post-v1.0 Roadmap (Not Implemented).** Server-side `IdempotencyRecord` (24h replay ledger) and frontend live/demo fallback are implemented, whereas full offline browser command queueing and reconnection sync remain post-v1.0 scope. |

> **No Redis in `v1.0.0`:** Unlike the speculative Sprint 2 proposal, AFLOS `v1.0.0` does **not** deploy Redis. Spatial lookups leverage PostgreSQL 16 + PostGIS 3.4 GiST indexes alongside Haversine service filters, eliminating an operational moving part while keeping the architecture lean and ACID-consistent.

---

## 4. C4 Level 3 — FastAPI Backend Components

![C4 Level 3 — Sprint 4 Final Backend Components](diagrams/c4_level3_components.svg)

Editable sources: [Graphviz DOT](diagrams/c4_level3_components.dot) · [Mermaid](diagrams/c4_level3_components.mmd) · [Structurizr DSL](diagrams/aflos_c4_workspace.dsl)

### 4.1 Core Application Factory & Security Layer

| Component | Module Path | Implemented Responsibilities |
| :--- | :--- | :--- |
| **FastAPI App & Error Layer** | `backend/app/main.py`, `backend/app/api/errors.py` | `create_app()` factory, thread-safe lazy DB init & UUIDv5 seeding (`AFLOS_SEED_ON_STARTUP`), CORS middleware, unified `{"code", "detail"}` exception mapping (400/401/403/404/409/422), `/health`, `/healthz`, `/api/v1/health`, `/docs`, `/redoc`. |
| **Security & RBAC Module** | `backend/app/core/security.py`, `backend/app/api/deps.py` | Zero-dependency stdlib HS256 JWT (`hmac`/`hashlib`/`base64`), `X-API-Key` demo account resolution, timing-safe signature & password comparison (`hmac.compare_digest`), `require_roles(*roles)` dependency, `get_optional_coordinator()`, and `CARRIER` resource ownership checks. |

### 4.2 Implemented API v1 Routers (`backend/app/api/v1/router.py` — 8 Modules, 22 Domain Endpoints)

> Combined with `GET /api/v1/health` registered directly on `app` in `backend/app/main.py`, the backend exposes **23 `/api/v1/*` endpoints** in total.

| Router Module | Endpoints | Allowed Roles & Behavior |
| :--- | :--- | :--- |
| **`auth.py`** | `POST /api/v1/auth/token`, `GET /api/v1/auth/me` | Authenticates `UserAccount` and issues 24h HS256 Bearer JWT; returns active profile/role. |
| **`requests.py`** | `POST /api/v1/requests`, `GET /api/v1/requests`, `PATCH /api/v1/requests/{id}/review`, `GET /api/v1/requests/track/{code}`, `GET /api/v1/requests/{id}` | Türkiye bounds check (`ERR_GEO_OUT_OF_BOUNDS`), 24h `Idempotency-Key` replay, auto-zone (<=150km), `TriageService` 0–100 + 50m/6h duplicate hint, `AFLOS-TRK-*` SHA-256 token, KVKK `0.005°` (~500m) quantized tracking, priority-sorted pagination. |
| **`map_layers.py`** | `GET /api/v1/map/layers` | Returns RFC 7946 GeoJSON `FeatureCollection` (`requests`, `warehouses`, `zones` layers), triage color markers, warehouse occupancy KPIs, and optional `privacy_blur=true` (~500m coordinate quantization). |
| **`dispatch.py`** | `POST /api/v1/dispatch`, `GET /api/v1/dispatch`, `GET /api/v1/dispatch/{id}`, `PATCH /api/v1/missions/{id}/status` | `COORDINATOR`/`ADMIN` create dispatches; `CARRIER` scoped strictly to own missions; `PATCH /status` settles stock/need deliveries, records `HandoverProof`, or releases slots/stock on cancellation/no-show. |
| **`warehouses.py`** | `GET /api/v1/warehouses`, `GET /api/v1/warehouses/{id}/capacity`, `POST /api/v1/warehouses/{id}/capacity/reserve`, `POST /api/v1/warehouses/{id}/capacity/release`, `POST /api/v1/warehouses/capacity/transfer` | All authenticated roles read capacity; `WAREHOUSE_STAFF`/`COORDINATOR`/`ADMIN` execute atomic `m³` reserve, release, and deadlock-free transfer mutations (HTTP `409 CAPACITY_EXCEEDED` on overflow). |
| **`vehicles.py`** | `GET /api/v1/vehicles`, `GET /api/v1/vehicles/{vehicle_id}` | Fleet read roles (`COORDINATOR`, `ADMIN`, `CARRIER`, `FIELD_STAFF`, `WAREHOUSE_STAFF`); computes live `is_available` from active shipments; `CARRIER` scoped to own vehicles; `Cache-Control: no-store`. |
| **`time_slots.py`** | `GET /api/v1/time-slots`, `GET /api/v1/time-slots/{slot_id}` | Chronological arrival window queries filtered by zone, active status, availability, and `[from, to]` bounds; `Cache-Control: no-store`. |
| **`admin.py`** | `GET /api/v1/admin/audit-logs` | Strictly `ADMIN`-only paginated audit log query with action/entity/actor/time filters, recursive sensitive-key redaction, and `Cache-Control: no-store`. |

### 4.3 Domain Services, Concurrency Locks, Integrity & Migrations

| Layer | Modules | Core Implemented Capabilities |
| :--- | :--- | :--- |
| **Domain Services (6)** | `triage.py`, `dispatch_service.py`, `warehouse_capacity_service.py`, `vehicle_service.py`, `time_slot_service.py`, `audit_service.py` | Encapsulates deterministic triage scoring (`0–100` / `1.0–10.0`), atomic US-04/US-05 dispatch lifecycle, warehouse `m³` capacity service, fleet availability projection, time-slot formatting, and audit payload redaction. |
| **DB Lock Layer (4)** | `backend/app/db/locks.py` (`WarehouseCapacityLockService`, `StockReservationLockService`, `TimeSlotLockService`, `AidNeedLockService`) | Defense-in-depth concurrency: `SELECT ... FOR UPDATE` + conditional `UPDATE` optimistic `version` CAS + bounded retry backoff + ascending-UUID deterministic lock ordering (`transfer_capacity`, `reserve_stock_batch`) to prevent cyclic deadlocks. |
| **ORM & Integrity Layer** | `backend/app/models/{base,entities}.py`, `backend/app/db/{integrity,session,seeds}.py` | 16 SQLAlchemy 2.0 entities with `GUID`/`JSONType`, standardized `NAMING_CONVENTION`, SQLite `PRAGMA foreign_keys=ON` + WAL, ORM `before_update`/`before_delete` immutability & FSM listeners, and idempotent `UUIDv5` MVP seed loader. |
| **Alembic Governance** | `backend/alembic/env.py`, `backend/alembic/versions/0001_initial_aflos_schema.py`, `backend/app/db/integrity.sql` | Manages full PostgreSQL/PostGIS DDL, 3 SRID 4326 GiST expression indexes, 3 triggers & 5 PL/pgSQL functions; `env.py` pins `SET LOCAL search_path TO public` and filters PostGIS system tables (`spatial_ref_sys`, `tiger`, `topology`) so `alembic check` passes with zero drift. |

---

## 5. Finalized Architectural Decision Records (ADRs)

### ADR-001 — Modular Monolith (FastAPI Layered Architecture) Over Microservices
- **Status:** Accepted & Implemented.
- **Decision:** Build the backend as a single deployable FastAPI modular monolith (`backend/app/`) with strict separation across API routers, Pydantic schemas, domain services, DB lock services, and SQLAlchemy ORM entities.
- **Evidence:** `backend/app/main.py`, `backend/app/api/v1/router.py`, `backend/app/services/*`, `backend/app/db/locks.py`.
- **Consequence:** Enables single-database ACID transactions across `time_slot`, `aid_need`, `stock_item`, `shipment`, `aid_request`, and `audit_entry` without distributed sagas, while maintaining clean module boundaries for future extraction if traffic grows.

### ADR-002 — PostgreSQL 16 + PostGIS 3.4 with Functional SRID 4326 GiST Expression Indexes
- **Status:** Accepted & Implemented.
- **Decision:** Store WGS-84 coordinates as validated `NUMERIC(9,6)` columns (`latitude`, `longitude`) and index them in PostgreSQL/PostGIS using functional `GIST(ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326))` indexes (`ix_aid_zone_location_gist`, `ix_warehouse_location_gist`, `ix_aid_request_location_gist`) instead of `GeoAlchemy2` geometry columns.
- **Evidence:** `backend/alembic/versions/0001_initial_aflos_schema.py`, `backend/alembic/env.py`, `docker-compose.yml` (`postgis/postgis:16-3.4-alpine`).
- **Consequence:** Satisfies PostGIS spatial indexing (`NFR-PE-03`) without breaking cross-dialect SQLite tests or causing `alembic check` autogenerate noise.

### ADR-003 — Cross-Dialect Schema Portability (`GUID` & `JSONType`) for Hermetic CI and Cloud Fallback
- **Status:** Accepted & Implemented.
- **Decision:** Define custom SQLAlchemy types `GUID` (PostgreSQL `UUID` / SQLite `CHAR(36)`) and `JSONType` (PostgreSQL `JSONB` / SQLite `JSON`) under a uniform `NAMING_CONVENTION`, paired with `PRAGMA foreign_keys=ON` and WAL mode on SQLite.
- **Evidence:** `backend/app/models/base.py`, `backend/app/db/session.py`, `backend/app/db/integrity.py`, `render.yaml`, `vercel.json`.
- **Consequence:** Unit/integration tests run hermetically in CI in seconds with identical constraint and FSM enforcement, while production containers run native PostgreSQL 16 + PostGIS 3.4.

### ADR-004 — Three-Layer Concurrency & Deadlock Prevention Shield
- **Status:** Accepted & Implemented.
- **Decision:** Protect high-contention resources (`warehouse`, `stock_item`, `aid_need`, `time_slot`) via (1) `SELECT ... FOR UPDATE` row locking, (2) atomic conditional `UPDATE` with optimistic `version` CAS (`WHERE id = :id AND version = :v AND <invariant>`), and (3) deterministic ascending-UUID lock ordering for multi-row transfers/batches.
- **Evidence:** `backend/app/db/locks.py`, `backend/app/db/integrity.sql`, `backend/tests/test_concurrency_locks.py`.
- **Consequence:** Mathematically prevents warehouse capacity overflows, double-booked slots, double-allocated stock, and cyclic deadlocks under concurrent writes on both PostgreSQL and SQLite.

### ADR-005 — Defense-in-Depth Dual Enforcement for Audit Immutability & Finite State Machines
- **Status:** Accepted & Implemented.
- **Decision:** Enforce append-only `audit_entry` immutability (`REQ-FR-404`) and strict transitions for both `AidRequest` (6 states) and `Shipment` (7 states) simultaneously in SQLAlchemy ORM `before_update`/`before_delete` listeners and PostgreSQL `BEFORE UPDATE/DELETE` triggers (`trg_audit_entry_immutable`, `trg_aid_request_state_guard`, `trg_shipment_status_guard`).
- **Evidence:** `backend/app/db/integrity.py`, `backend/app/db/integrity.sql`, `backend/alembic/versions/0001_initial_aflos_schema.py`, `backend/tests/test_db_integrity.py`.
- **Consequence:** Prevents bypasses via direct SQL tools on PostgreSQL as well as ORM bugs across both dialects.

### ADR-006 — Zero-Dependency Stdlib HS256 JWT + RBAC & KVKK Privacy-by-Design
- **Status:** Accepted & Implemented.
- **Decision:** Implement HS256 JWT signing/verification using Python standard library `hmac`/`hashlib`/`base64` with timing-safe `hmac.compare_digest`, paired with 6-role RBAC (`require_roles`), `CARRIER` resource scoping, SHA-256 hashed `AFLOS-TRK-*` tracking tokens, encrypted survivor phone storage (`BYTEA`), `0.005°` (~500m) coordinate quantization (`privacy_blur` / tracking endpoint), recursive audit log redaction, and `Cache-Control: no-store` on authenticated views.
- **Evidence:** `backend/app/core/security.py`, `backend/app/api/deps.py`, `backend/app/api/v1/endpoints/{requests,map_layers,admin}.py`, `backend/app/services/audit_service.py`.
- **Consequence:** Zero native crypto wheel issues across Python 3.11–3.14 while delivering strong KVKK privacy protection and auditable access control.

### ADR-007 — React 19 + Vite + Leaflet SPA behind NGINX / Vercel with Live/Demo Resilience
- **Status:** Accepted & Implemented.
- **Decision:** Build a single-page application using React 19, TypeScript 5.7, Vite 6.2, Tailwind CSS 4, and Leaflet 1.9, served behind NGINX Alpine (`frontend/nginx.conf`) in Docker Compose or Vercel rewrites (`vercel.json`), with client-side RBAC parity (`src/utils/rbac.ts`) and automatic Demo Mode fallback (`src/services/apiClient.ts`) when the API is unreachable.
- **Evidence:** `frontend/package.json`, `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/src/App.tsx`, `frontend/src/services/apiClient.ts`, `vercel.json`.
- **Consequence:** Delivers same-origin `/api/*` routing (eliminating production CORS complexity) and guarantees a resilient demo/UI experience during transient backend downtime.

### ADR-008 — Explicit Post-v1.0 Deferral of PWA IndexedDB Sync, SMS Gateway, Road Routing & Redis
- **Status:** Accepted (Deferred to Post-v1.0 Roadmap).
- **Decision:** Keep server-side 24h `IdempotencyRecord` replay, `HandoverProof` (`PLATE_CODE`/`SIGNED_QR`), and PostGIS GiST indexing in `v1.0.0`, while explicitly deferring browser Service Worker/IndexedDB offline queueing (`FR-405`), SMS gateway ingestion (`FR-105`), damaged-road telemetry routing (`FR-303/305/402`), and Redis caching to post-v1.0 releases.
- **Evidence:** `docs/architecture/c4_model.md`, `docs/architecture/uml_diagrams.md`, `docs/architecture/final_architecture_defense.md`.
- **Consequence:** Maintains 100% alignment between architectural documentation and deployed code, with zero over-claiming and a clean, idempotency-ready integration seam for future sprints.

---

## 6. Requirements Traceability Matrix (Sprint 4 Final Status)

| SRS / Backlog IDs | Capability | C4 Placement | Sprint 4 Implementation Status & Evidence |
| :--- | :--- | :--- | :--- |
| **FR-101, FR-102, US-01** | Rapid emergency aid intake, Türkiye geo-validation, tracking token | Web (`CitizenRequestForm`) + `requests.py` + PostgreSQL | **Implemented.** `POST /api/v1/requests` + `GET /api/v1/requests/track/{code}` (`AFLOS-TRK-*` SHA-256, ~500m KVKK blur) |
| **FR-103, FR-104, US-02** | Deterministic priority scoring (`0–100`) & 50m/6h duplicate detection | `TriageService` + `triage_score` table | **Implemented.** `backend/app/services/triage.py`, `GET /api/v1/requests` sorted by `priority_score DESC`, `PATCH /{id}/review` |
| **FR-105** | Cellular SMS fallback ingestion | Post-v1.0 External Gateway | **Post-v1.0 Roadmap** (not implemented in Sprint 4) |
| **FR-201–204, US-10** | Multi-tier warehouses, `m³` capacity control, physical stock soft-lock | `warehouses.py` + `WarehouseCapacityService` + `db/locks.py` | **Implemented.** `warehouse`, `stock_item`, `stock_reservation` + `FOR UPDATE`/CAS locks + deadlock-free `/capacity/transfer` |
| **FR-301, FR-302, US-04, US-05** | Fleet vehicles, zone time-slots, atomic dispatch & mission lifecycle | `dispatch.py`, `vehicles.py`, `time_slots.py` + `DispatchService` | **Implemented.** `POST /api/v1/dispatch`, `GET /api/v1/vehicles`, `GET /api/v1/time-slots`, `PATCH /api/v1/missions/{id}/status` |
| **FR-304** | Delivery handover proof (`PLATE_CODE`, `SIGNED_QR`) | `DispatchService` + `handover_proof` table | **Implemented (Online Server-Verified).** Persisted via `PATCH /api/v1/missions/{id}/status`; offline QR replay deferred with `FR-405` |
| **FR-303, FR-305, FR-402** | Damaged-road routing, GPS telemetry, bottleneck detection | Post-v1.0 External Feeds | **Post-v1.0 Roadmap** (not implemented in Sprint 4) |
| **FR-401, US-03, NFR-PE-03** | Interactive GIS map layers & PostGIS spatial indexing | `LeafletGisMap` + `map_layers.py` + PostGIS GiST | **Implemented.** `GET /api/v1/map/layers` GeoJSON `FeatureCollection` + 3 SRID 4326 GiST indexes |
| **FR-403, FR-404, US-10** | 6-role RBAC & immutable append-only audit trail | `core/security.py` + `admin.py` + `AuditService` + triggers | **Implemented.** `GET /api/v1/admin/audit-logs` (ADMIN-only, redacted) + ORM & PG trigger `trg_audit_entry_immutable` (`42501`) |
| **FR-405** | Idempotent mutation replay vs browser IndexedDB offline queue | `requests.py` + `idempotency_record` / Post-v1.0 PWA | **Partially Implemented.** 24h server `IdempotencyRecord` + frontend Demo fallback implemented; browser Service Worker/IndexedDB sync is Post-v1.0 Roadmap |

---

## 7. Issue #76 C4 Alignment Verification Checklist

- [x] C4 Levels 1, 2, and 3 updated 100% to Sprint 4 implemented architecture (`v1.0.0` readiness)
- [x] All 6 RBAC roles, 8 API v1 routers (22 domain endpoints + `/api/v1/health` = 23 `/api/v1` endpoints), 6 domain services, 4 lock services, 16 ORM tables, and PostGIS 3.4 GiST/trigger stack accurately modeled
- [x] All stale Sprint 2 draft disclaimers, speculative Redis references, and unimplemented scope conflicts removed
- [x] Post-v1.0 roadmap integrations (`SMS`, `Road Feeds`, `PWA IndexedDB`) transparently distinguished as dashed amber boundaries
- [x] All editable sources (`.dsl`, `.dot`, `.mmd`) and all 3 C4 `.svg` renderings regenerated and XML-validated

## Appendix A — Native C4 Structurizr DSL

The canonical Structurizr DSL workspace synchronized with Sprint 4 is maintained at [diagrams/aflos_c4_workspace.dsl](diagrams/aflos_c4_workspace.dsl). Companion Graphviz `.dot`, Mermaid `.mmd`, and GitHub-ready `.svg` renderings live alongside it in [`docs/architecture/diagrams/`](diagrams/).
