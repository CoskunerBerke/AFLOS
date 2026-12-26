# AFLOS — Final Architecture Defense Document (Jury Q&A Edition)

| Metadata | Details |
| :--- | :--- |
| **Project** | **AFLOS** — Disaster Logistics & Aid Coordination System |
| **Course & Team** | BM321 / SENG 321 Software Engineering Project — Team 2 |
| **Milestone** | Sprint 4 — Final Product, E2E Testing, SonarQube & Jury Defense |
| **Issue Reference** | [#76 — Verify Alembic/PostGIS Parity, Align C4/UML Diagrams & Author Architecture Defense](https://github.com/CoskunerBerke/AFLOS/issues/76) |
| **Author** | Hüseyin Zor (`@kurdoglu25`) — Software Architect |
| **Implementation Baseline** | `develop` (`41558da`, `APP_VERSION = "0.3.0-mvp"`, post-PR `#77` & PR `#78`) |
| **Companion Artifacts** | [`c4_model.md`](c4_model.md) · [`uml_diagrams.md`](uml_diagrams.md) · [`uml_schema_proposal.sql`](uml_schema_proposal.sql) · [`db_integrity_and_concurrency.md`](db_integrity_and_concurrency.md) · [`08-non-functional-requirements.md`](../requirements/08-non-functional-requirements.md) · [`nfr_quality_measures.md`](../quality/nfr_quality_measures.md) |

---

## Executive Summary

**AFLOS** coordinates post-disaster humanitarian intake, deterministic triage prioritization, multi-tier warehouse capacity management, congestion-controlled dispatch scheduling, and verifiable last-mile delivery across disaster zones in Türkiye. Under sudden-onset disaster conditions, architectural defects—such as warehouse over-allocation under concurrent dispatchers, corrupted audit trails, PII leaks of survivor GPS coordinates, or schema drift between development and PostGIS production—directly degrade emergency response reliability.

This document serves as the formal **Sprint 4 Architecture Defense** for jury evaluation. Every architectural claim, schema invariant, endpoint permission, SQL construct, and quality metric below is verified directly against the implemented codebase on `develop`, with transparent boundaries drawn between delivered Sprint 4 capabilities, in-flight Sprint 4 branches (Issues `#70`, `#71`, `#72`, `#73`), and post-v1.0 scale-out roadmap items.

---

## 1. System Architecture Overview & Final Stack Evolution

### 1.1 Production System Topology

AFLOS is engineered as a **containerized three-tier Modular Monolith** optimized for atomic relational consistency, spatial query efficiency, and zero-friction deployment across Docker Compose, Render, and Vercel.

```mermaid
flowchart LR
    subgraph Clients["Client Actors (6 RBAC Roles)"]
        U1["Citizen / Reporter"]
        U2["Coordinator / Admin"]
        U3["Carrier / Field / Warehouse Staff"]
    end

    subgraph Edge["Presentation & Edge Tier"]
        SPA["React 19 + TS + Vite + Tailwind + Leaflet SPA"]
        NGINX["NGINX Reverse Proxy (frontend/nginx.conf)"]
        OSM["OpenStreetMap Tile Provider (External)"]
    end

    subgraph App["Application Tier (FastAPI Modular Monolith — Python 3.11)"]
        API["8 API v1 Routers (22 Domain Endpoints + Health)"]
        SEC["Auth & RBAC Core (HS256 JWT + X-API-Key + Ownership)"]
        SVC["6 Domain Services (Triage, Dispatch, Warehouse, Vehicle, Slot, Audit)"]
        LOCK["DB Concurrency & Integrity Layer (locks.py + integrity.py + ORM)"]
        ALEM["Alembic Migration Engine (env.py + rev 0001)"]
    end

    subgraph Data["Data & Geospatial Tier"]
        PG["PostgreSQL 16 + PostGIS 3.4 (16 Tables, 3 GiST Indexes, 3 Triggers)"]
        SQLITE["SQLite Hermetic Fallback (CI Tests + Serverless Fallback)"]
    end

    Clients --> NGINX
    NGINX --> SPA
    SPA -. "Map Tiles" .-> OSM
    NGINX -- "/api/* Proxy" --> API
    API --> SEC
    API --> SVC
    SVC --> LOCK
    LOCK --> PG
    LOCK -. "Test / Fallback" .-> SQLITE
    ALEM -- "alembic upgrade head" --> PG
```

### 1.2 Implemented Technology Stack Inventory

| Layer | Delivered Implementation | Key Codebase Evidence |
| :--- | :--- | :--- |
| **Web Frontend** | React `19.0.0`, TypeScript `5.7.3`, Vite `6.2.0`, Tailwind CSS `4.0.9`, Leaflet `1.9.4`, `lucide-react` `0.469.0` | `frontend/package.json`, `frontend/src/App.tsx`, `frontend/src/services/apiClient.ts`, `frontend/src/utils/{rbac,triage}.ts`, 10 UI components under `frontend/src/components/` |
| **Edge Proxy & SPA Host** | Multi-stage Docker (`node:22-alpine` -> `nginx:alpine`), proxying `/api/*` to `http://backend:8000/api/` with SPA fallback | `frontend/Dockerfile`, `frontend/nginx.conf`, `vercel.json` (single-domain SPA + `/api/*` rewrite to `api/index.py`) |
| **Backend Runtime** | Python `3.11-slim`, FastAPI (`>=0.115.0,<1.0.0`), Uvicorn (`uvicorn[standard]`), Pydantic v2 (`>=2.7.0`), non-root `appuser` | `backend/Dockerfile`, `backend/requirements.txt`, `backend/app/main.py`, `render.yaml` |
| **API Surface** | **8 API v1 routers** exposing **22 domain REST endpoints** plus `/`, `/health`, `/healthz`, `/api/v1/health`, and live OpenAPI 3.1 at `/docs` | `backend/app/api/v1/router.py`, `backend/app/api/v1/endpoints/{auth,requests,map_layers,dispatch,warehouses,vehicles,time_slots,admin}.py` |
| **Domain Services** | **6 service modules** encapsulating deterministic triage, dispatch settlement, warehouse capacity, fleet availability, arrival slots, and redacted audit queries | `backend/app/services/{triage,dispatch_service,warehouse_capacity_service,vehicle_service,time_slot_service,audit_service}.py` |
| **ORM, Locking & Migrations** | SQLAlchemy `2.0` (`>=2.0.25`), Alembic (`>=1.13.0`), `psycopg2-binary`, 4 lock services, ORM event guards, deterministic `UUIDv5` seeder | `backend/app/models/{base,entities}.py`, `backend/app/db/{session,integrity,integrity.sql,locks,seeds}.py`, `backend/alembic/{env.py,versions/0001_initial_aflos_schema.py}` |
| **Relational + Spatial DB** | PostgreSQL `16` + PostGIS `3.4` (`postgis/postgis:16-3.4-alpine`): **16 tables**, **124 columns**, **47 `CHECK`**, **7 `UNIQUE`**, **21 FKs**, **26 B-Tree + 3 GiST indexes**, **3 triggers**, **5 PL/pgSQL functions** (3 trigger guards + 2 `FOR UPDATE` locking helpers) | `docker-compose.yml`, `backend/alembic/versions/0001_initial_aflos_schema.py`, `backend/app/db/integrity.sql` |
| **CI/CD & Quality Gates** | GitHub Actions **5-job pipeline**, Ruff linter, Pytest + Coverage (`pytest-cov`), TypeScript `tsc --noEmit`, Vitest + `@vitest/coverage-v8`, SonarQube (`CoskunerBerke_AFLOS`) | `.github/workflows/ci.yml`, `sonar-project.properties`, `docker-compose.sonar.yml`, `tools/validate_openapi.py` |

### 1.3 Stack Evolution: Sprint 2 Proposal to Sprint 4 Production Reality

During Sprint 2, early requirements and QA benchmark drafts (`docs/quality/nfr_quality_measures.md`, Sprint 2 C4/UML drafts) proposed an ASP.NET Core (`.NET`) API, a TBD frontend, a 15-table schema omitting `triage_score`, and Redis spatial caching. Starting in Sprint 3 (`v0.3.0-mvp`) and hardened through Sprint 4, the team deliberately converged on a unified **Python 3.11 / FastAPI + React 19 / TypeScript + PostgreSQL 16 / PostGIS 3.4** architecture:

| Dimension | Sprint 2 Proposal | Final Sprint 4 Production Architecture | Engineering Justification |
| :--- | :--- | :--- | :--- |
| **Backend Language & Framework** | ASP.NET Core Web API (`.NET`) + xUnit | Python 3.11 + **FastAPI** + SQLAlchemy 2.0 + Alembic + Pytest | Unified backend, migration, OpenAPI tooling, and testing under one language across a 6-engineer team; native Pydantic v2 validation and auto-generated OpenAPI 3.1 `/docs`. |
| **Frontend Client** | `[TBD: Frontend/Mobile Framework]` | **React 19 + TypeScript 5.7 + Vite 6.2 + Tailwind CSS 4 + Leaflet 1.9** | Zero-license OpenStreetMap/Leaflet GIS rendering (`GET /api/v1/map/layers`), rapid tabbed RBAC UI, strict TypeScript checking, and fast Vitest coverage. |
| **Schema Scope** | 15 UML tables (no persisted triage rationale table) | **16 ORM/Alembic tables** (adding `triage_score` with 1-to-1 `CASCADE` FK to `aid_request`) | Persists deterministic `priority_score` (`0..100`), `urgency_score` (`1.0..10.0`), and human-readable `rationale` for auditable coordinator sorting (`ix_triage_score_priority`). |
| **Geospatial Layer** | PostGIS + proposed Redis spatial index | **PostGIS 3.4 `SRID 4326` GiST expression indexes** (Redis deferred to post-v1.0 scale-out) | Eliminates a stateful cache tier and cache-invalidation risk during MVP while delivering genuine PostGIS GiST index parity (`NFR-PE-03`). |
| **API & Audit Scope** | Sprint 1 OpenAPI `v0.1.0` draft (23 planned paths) | **8 FastAPI routers (22 domain endpoints)** including Sprint 4 Admin Audit Logs, Vehicles, and Time Slots (PR `#77`) | Closes the gap between OpenAPI design and runnable code while keeping `api/openapi.yaml` validated in CI. |
| **Deployment & Quality** | Local Docker target only | **Docker Compose + Render + Vercel + 5-job GitHub Actions CI + SonarQube** (PR `#78`) | Reproducible multi-environment delivery with automated lint, coverage, static analysis, and live PostGIS/Alembic smoke tests. |

---

## 2. Architectural Trade-Offs & Decision Matrix (ADRs)

### Summary Decision Matrix

| ADR | Decision | Primary Alternative Rejected | Key Benefit | Accepted Trade-Off & Mitigation |
| :--- | :--- | :--- | :--- | :--- |
| **ADR-01** | Modular Monolith (FastAPI router/service/db layers) | Microservices (Intake, Dispatch, Warehouse services) | Single-DB ACID transactions across 8 tables in `create_dispatch` | Coarse vertical scaling until split -> Mitigated via strict layer boundaries & stateless JWTs |
| **ADR-02** | PostgreSQL 16 + PostGIS 3.4 | MongoDB / Document NoSQL DB | Hard `CHECK` / FK / `FOR UPDATE` conservation invariants + spatial GiST | Requires upfront schema migrations -> Mitigated via Alembic `0001` & zero-drift `alembic check` |
| **ADR-03** | Cross-dialect `GUID` & `JSONType` (PG + SQLite) | PostgreSQL-only test & runtime stack | Sub-7s hermetic Pytest suite + Render/Vercel fallback | SQLite lacks `FOR UPDATE`/PL/pgSQL -> Mitigated via CAS `version` + ORM listeners + CI live PG check |
| **ADR-04** | Functional `SRID 4326` GiST expression indexes | GeoAlchemy2 `Geometry` column | Zero C-extension/SQLite breakage & zero `alembic check` drift | Spatial queries cast `lat`/`lon` to `ST_MakePoint` -> Mitigated via indexed expression parity |
| **ADR-05** | Defense-in-Depth dual enforcement (ORM + PL/pgSQL) | App-only validation OR DB-only triggers | Protects against both ORM bugs and raw SQL tampering | Transition tables maintained in two files -> Mitigated by unit & live-PG parity tests |
| **ADR-06** | Zero-dependency stdlib HS256 JWT (`hmac`/`hashlib`) | `python-jose` / `PyJWT` + `cryptography` | Portable across Python 3.11–3.14; zero native build friction | Symmetric secret only; no JWKS/refresh rotation yet -> Clear upgrade path for v1.1 |
| **ADR-07** | Deterministic `UUIDv5` seeding + retry-guarded Alembic boot | Random `uuid4` seeds + manual DB migration | Strict idempotency & crash-resilient container startup | Single-worker startup assumption -> Must move to pre-deploy init job before multi-worker scale |

---

### ADR-01: Modular Monolith (FastAPI Router / Service / DB Layering) vs. Microservices

* **Context:** Creating a disaster dispatch order (`POST /api/v1/dispatch`) must atomically verify vehicle/carrier/zone/slot eligibility, increment `time_slot.assigned_vehicles`, insert `shipment` and `shipment_item`, increment `aid_need.reserved_quantity`, soft-lock `stock_item.reserved_quantity` via `stock_reservation`, transition `aid_request.lifecycle_state` from `VERIFIED` to `DISPATCHED`, and append an `audit_entry`.
* **Decision:** Implement a **Modular Monolith** inside `backend/app/` with strict unidirectional layering: HTTP transport & RBAC (`api/v1/endpoints/`, `api/deps.py`) -> domain orchestration (`services/`) -> concurrency/integrity primitives (`db/locks.py`, `db/integrity.py`) -> ORM entities (`models/entities.py`).
* **Pros:** All 8 tables participate in a **single PostgreSQL ACID transaction** (`DispatchService.create_dispatch`); any downstream failure (`InsufficientStockError`, `NeedAllocationExceededError`, `InvalidStateTransitionError`) triggers an automatic `session.rollback()` with zero distributed Saga compensation bugs, network serialization hops, or partial-commit orphans. Operational overhead fits a 6-person team cleanly.
* **Cons & Mitigations:** All domain modules share one Python runtime and deployment lifecycle. Clean package isolation (`triage.py`, `dispatch_service.py`, `warehouse_capacity_service.py`, `audit_service.py`) preserves low-coupling seams if high-volume Citizen Intake or GIS Map Layers later warrant extraction behind an API gateway.
* **Rejected Alternative:** Microservices with separate databases per bounded context—rejected because distributed two-phase commit (2PC) or eventual-consistency Sagas introduce unacceptable complexity and temporary double-allocation windows during sudden-onset disaster spikes.

### ADR-02: PostgreSQL 16 + PostGIS 3.4 vs. NoSQL / Document Database

* **Context:** AFLOS manages both structured quantitative ledgers (warehouse m³ volume, stock reservations, vehicle quotas) and semi-structured data (audit payloads, idempotency cached receipts) alongside WGS-84 geographic coordinates.
* **Decision:** Standardize on **PostgreSQL 16 + PostGIS 3.4** (`postgis/postgis:16-3.4-alpine`), leveraging relational constraints for core invariants, native `JSONB` for flexible audit/idempotency documents, and PostGIS GiST indexes for geospatial queries.
* **Pros:** Engine-level enforcement of **47 `CHECK` constraints** (e.g., `used_capacity_m3 <= max_capacity_m3`, `reserved_quantity <= on_hand_quantity`, `reserved_quantity + delivered_quantity <= required_quantity`) and **21 foreign keys** with explicit `ON DELETE` rules guarantees mathematical supply conservation regardless of client or API defects. `SELECT ... FOR UPDATE` provides battle-tested row serialization.
* **Cons & Mitigations:** Relational schema changes require disciplined migrations; mitigated via versioned Alembic migrations and automated `alembic check` drift gates in CI.
* **Rejected Alternative:** Document/NoSQL database (e.g., MongoDB)—rejected because cross-entity conservation invariants across `warehouse`, `stock_item`, `aid_need`, `time_slot`, and `shipment` would degrade into fragile application-level logic without relational FK/CHECK enforcement.

### ADR-03: Cross-Dialect Schema Portability (`GUID` / `JSONType`) vs. PostgreSQL-Only Tests

* **Context:** Developers work across macOS/Linux/Windows (often without a live Docker daemon running locally), GitHub Actions `backend-tests` benefits from fast feedback, and cloud preview platforms (Render free tier, Vercel serverless) may run without a provisioned PostgreSQL instance.
* **Decision:** Define platform-independent SQLAlchemy `TypeDecorator` / variant types in `backend/app/models/base.py`:
  * `GUID` -> native PostgreSQL `UUID(as_uuid=True)` in production, `CHAR(36)` on SQLite.
  * `JSONType = JSON().with_variant(PG_JSONB, "postgresql")` -> PostgreSQL `JSONB` in production, `JSON` on SQLite.
  * `register_integrity_listeners()` (`app/db/integrity.py`) enables `PRAGMA foreign_keys=ON`, `PRAGMA busy_timeout=5000`, and `PRAGMA journal_mode=WAL` on every file-backed SQLite connection.
  * `session.py` normalizes `postgres://` and `postgresql://` to `postgresql+psycopg2://` and selects `sqlite:////tmp/aflos_dev.db` automatically when `VERCEL` is set without `DATABASE_URL`.
* **Pros:** Full backend suite (90 passed, 1 opt-in live-PG skipped—including 10-thread concurrency stress tests) runs hermetically in `< 8 seconds` with zero external infrastructure; zero-config cloud preview deployments work out of the box.
* **Cons & Mitigations:** SQLite does not support `SELECT ... FOR UPDATE` row locks, PostGIS functions, or PL/pgSQL triggers, and strips `tzinfo` from stored datetimes. Mitigated via four concrete safeguards: (1) atomic conditional `UPDATE ... WHERE version = :v AND <invariant>` in `locks.py`, (2) ORM `before_update`/`before_delete` listeners mirroring PL/pgSQL triggers, (3) explicit UTC normalization helpers (`_ensure_utc`, `normalize_query_dt`), and (4) offline PostgreSQL DDL verification in `test_alembic_migrations.py` plus live `postgis/postgis:16-3.4-alpine` verification in CI's `docker-check` job.
* **Rejected Alternative:** PostgreSQL-only ORM types (`PG_UUID`/`PG_JSONB` directly on columns)—rejected because it breaks hermetic local testing and lightweight serverless/free-tier previews without providing any production PostgreSQL advantage over `TypeDecorator` / `with_variant`.

### ADR-04: Functional `SRID 4326` GiST Expression Indexes vs. GeoAlchemy2 `Geometry` Column

* **Context:** `NFR-PE-03` mandates PostGIS geospatial query latency `<= 100 ms` on up to 100,000 points, while our schema must remain portable across SQLite and pass `alembic check` cleanly with minimal runtime dependencies.
* **Decision:** Store WGS-84 coordinates as validated `Numeric(9, 6)` columns (`latitude` in `[-90, 90]`, `longitude` in `[-180, 180]`) on `aid_zone`, `warehouse`, and `aid_request`, and create **functional PostGIS GiST expression indexes** in `0001_initial_aflos_schema.py` whenever PostGIS is available:
  ```sql
  CREATE INDEX ix_aid_request_location_gist
  ON aid_request
  USING GIST (
      ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)
  );
  ```
* **Pros:** Zero dependency on `geoalchemy2`/`shapely`/GEOS native libraries (`backend/requirements.txt` stays lean at 9 packages); zero SQLite incompatibility; zero `alembic check` autogenerate drift (`POSTGIS_EXPRESSION_INDEXES` filtered in `alembic/env.py`); direct decimal precision for RFC 7946 GeoJSON responses and KVKK `0.005°` blurring.
* **Cons & Mitigations:** Spatial SQL queries must match the indexed `ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)` expression (or use a future generated `geography(Point, 4326)` column if polygon/route geometries are added). For current point-radius disaster lookups, functional GiST indexing provides full PostgreSQL spatial index support without schema lock-in.
* **Rejected Alternative:** Dedicated `GeoAlchemy2` `Geometry('POINT', srid=4326)` column—rejected because it breaks SQLite test portability, introduces WKB hex decoding boilerplate across all serializers, and historically causes noisy Alembic autogenerate diffs.

### ADR-05: Defense-in-Depth Dual Enforcement (ORM Listeners + PostgreSQL Triggers & `CHECK`s)

* **Context:** `REQ-FR-404` / `NFR-SE-04` require tamper-proof audit logs, and UML state machines forbid illegal lifecycle jumps (e.g., `AidRequest` `PENDING -> DELIVERED` or `Shipment` `ASSIGNED -> DELIVERED`).
* **Decision:** Enforce domain invariants at **both** layers simultaneously:
  1. **Application / ORM Layer (`backend/app/db/integrity.py`):** SQLAlchemy `@event.listens_for` hooks (`_prevent_audit_update`, `_prevent_audit_delete`, `_guard_aid_request_state`, `_guard_shipment_state`) raise typed domain exceptions (`ImmutableAuditError`, `InvalidStateTransitionError`) across both SQLite and PostgreSQL.
  2. **Database Engine Layer (`backend/app/db/integrity.sql` & `0001_initial_aflos_schema.py`):** 47 `CHECK` constraints plus 3 PostgreSQL `BEFORE UPDATE/DELETE` triggers (`trg_audit_entry_immutable`, `trg_aid_request_state_guard`, `trg_shipment_status_guard`) enforce identical rules directly inside PostgreSQL.
* **Pros:** Even raw `psql` commands, compromised SQL queries, or bulk SQLAlchemy `update()` statements bypassing ORM instance events are rejected by PostgreSQL with `ERRCODE 42501` (audit immutability) or `ERRCODE 23514` (check/transition violation).
* **Cons & Mitigations:** State transition graphs exist in two places (`integrity.py` and `0001_initial_aflos_schema.py`/`integrity.sql`). Mitigated by automated unit tests (`test_db_integrity.py`) and live PostgreSQL trigger tests (`test_alembic_migrations.py::test_live_postgresql_postgis_upgrade_check_seed_and_triggers`).
* **Rejected Alternative:** ORM-only enforcement (bypassed by raw SQL/bulk updates) or trigger-only enforcement (untested under fast SQLite CI runs).

### ADR-06: Zero-Dependency Stdlib HS256 JWT (`hmac`/`hashlib`) vs. Third-Party Crypto Libraries

* **Context:** Team members develop across Python 3.11–3.13/3.14 on macOS ARM64 and Linux x86_64; third-party JWT libraries such as `python-jose` have known maintenance/CVE issues and `cryptography` wheel mismatches on cutting-edge Python releases.
* **Decision:** Implement RFC 7519 HS256 JWT signing and verification in `backend/app/core/security.py` (~70 lines) using Python standard library `hmac`, `hashlib`, `base64`, and `json`.
* **Pros:** Zero external crypto dependencies; constant-time signature & password verification via `hmac.compare_digest()`; explicit `header.get("alg") != "HS256"` pinning blocking `alg: none` and asymmetric/symmetric key-confusion attacks; deterministic verification across every Python 3.11+ runtime.
* **Cons & Mitigations:** Symmetric HS256 cannot be verified publicly without sharing `AFLOS_SECRET_KEY`, and refresh-token revocation/blacklisting is not yet implemented (`DEFAULT_TOKEN_TTL_SECONDS = 86400`). Cleanly isolated inside `create_access_token` / `decode_access_token` so migrating to RS256/EdDSA + 15-min access / 24h refresh rotation (`NFR-SE-02`) requires changing only one module.
* **Rejected Alternative:** `python-jose` (unmaintained) or heavy OAuth2/Keycloak external IdP (excessive operational footprint for Sprint 3–4 MVP).

### ADR-07: Deterministic `UUIDv5` Idempotent Seeding + Retry-Guarded Alembic Container Boot

* **Context:** Container orchestration (`docker compose up`) frequently launches the backend container seconds before PostgreSQL finishes accepting connections, and re-running seed scripts across restarts or tests must never duplicate demo records or break hardcoded smoke-test references.
* **Decision:**
  * `backend/app/db/seeds.py` derives every demo UUID via `uuid.uuid5(AFLOS_SEED_NAMESPACE, key)` (`7f3b9a10-4c6e-5d2a-8b1f-0c9e8d7a6b5c`) and inserts via `_upsert_by_id()`, populating an exact **127-row** deterministic baseline across 14 tables (15 users, 5 zones, 5 warehouses, 15 stock items, 5 vehicles, 10 aid needs, 20 aid requests + 20 request lines + 20 triage scores, 5 time slots, 2 shipments + 2 shipment items + 2 stock reservations, 1 bootstrap audit entry).
  * `backend/Dockerfile` boots with a bounded retry loop (`5` attempts, `2 s` backoff) executing `alembic upgrade head` before `exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1`, complemented by `_init_and_seed()` (`10` retries, `1 s` backoff, thread-locked in `app/main.py`).
* **Pros:** Re-running `python -m app.db.seeds` or restarting containers is 100% idempotent; predictable seed UUIDs enable reliable integration tests and frontend demo parity (`frontend/src/data/mockSeedData.ts`).
* **Cons & Mitigations:** Boot-time migration + startup seeding requires `--workers 1` to avoid concurrent DDL/seed races across worker processes; for multi-replica production, `AFLOS_SEED_ON_STARTUP=false` is already supported via environment variable and migrations move into a one-shot CI/CD release job.
* **Rejected Alternative:** Random `uuid4()` seeding (breaks idempotency and repeatable QA fixtures) or unguarded single-shot `alembic upgrade head` (causes container crash-loops during PostgreSQL warm-up).

---

## 3. Scalability & Performance Engineering

### 3.1 Stateless Request Processing & Horizontal Scaling Readiness

* **Zero Server-Side Session State:** Authentication relies entirely on self-contained HS256 Bearer JWTs carrying `sub`, `email`, `role`, `full_name`, `iat`, and `exp`. Any stateless FastAPI replica behind an L7 load balancer (NGINX / cloud ingress) can serve any request without sticky sessions.
* **Connection Health:** On PostgreSQL engines, `create_db_engine()` (`backend/app/db/session.py`) enables `pool_pre_ping=True`, automatically evicting stale TCP connections after database failovers or idle proxy timeouts without surfacing transient 500 errors to disaster operators.

### 3.2 Relational & Spatial Indexing Strategy

The AFLOS schema defines **26 ORM B-Tree indexes**, **7 `UNIQUE` constraints/indexes**, and **3 PostgreSQL PostGIS GiST expression indexes**—ensuring every foreign key and every hot API query path avoids sequential table scans:

| Index Name | Table & Columns / Expression | Accelerated Operational Query Path |
| :--- | :--- | :--- |
| `ix_triage_score_priority` | `triage_score (priority_score)` | `GET /api/v1/requests` ordered by `priority_score DESC, submitted_at DESC` (US-02) |
| `ix_aid_request_category_submitted` | `aid_request (category, submitted_at)` | `TriageService.find_spatial_duplicate` 6-hour rolling duplicate detection (`REQ-FR-104`) |
| `ix_request_review_zone` | `aid_request (zone_id, review_status)` | Coordinator triage queue filtered by zone & review status |
| `ix_request_state` | `aid_request (lifecycle_state)` | Active request filtering (`PENDING`, `VERIFIED`, `DISPATCHED`) in `GET /api/v1/map/layers` |
| `ix_shipment_zone` | `shipment (target_zone_id, status)` | Zone dispatch monitoring & status filtering |
| `ix_shipment_carrier_id`, `ix_shipment_vehicle_id`, `ix_shipment_time_slot_id`, `ix_shipment_source_warehouse_id` | `shipment` FK B-Tree indexes | Carrier mission scoping (`GET /api/v1/dispatch`) & live fleet availability (`VehicleService._active_missions_by_vehicle`) |
| `ix_slot_zone` | `time_slot (zone_id, starts_at)` | Chronological arrival-window lookup (`GET /api/v1/time-slots`) |
| `ix_stock_warehouse`, `ix_stock_item_category` | `stock_item (warehouse_id)`, `(category)` | Warehouse inventory drilldown & category filtering on map layers |
| `ix_audit_entity`, `ix_audit_entry_actor_id` | `audit_entry (entity_type, entity_id, occurred_at)`, `(actor_id)` | Paginated admin audit trail (`GET /api/v1/admin/audit-logs`) |
| `ux_idempotency_request`, `ix_idempotency_record_expires_at` | `idempotency_record (actor_scope, http_method, path, idempotency_key)`, `(expires_at)` | O(log N) replay lookup on `POST /api/v1/requests` and scheduled TTL purge |
| `ix_aid_zone_location_gist`, `ix_warehouse_location_gist`, `ix_aid_request_location_gist` | `USING GIST (ST_SetSRID(ST_MakePoint(lon, lat), 4326))` | PostGIS `ST_DWithin` / KNN geospatial radius queries (`NFR-PE-03 <= 100 ms`) |

*(All remaining FK columns—`warehouse.zone_id`, `aid_request.reporter_id`, `aid_request_line.request_id`, `aid_need.zone_id`, `vehicle.carrier_id`, `shipment_item.{shipment_id,aid_need_id}`, `stock_reservation.{stock_item_id,shipment_item_id}`, `handover_proof.{shipment_id,verifier_user_id}`—carry dedicated B-Tree indexes.)*

### 3.3 Pagination, Eager Loading & N+1 Query Elimination

* **Zero N+1 Hydration:** Every list endpoint uses SQLAlchemy `selectinload` or batched `IN (...)` lookups:
  * `requests.py`: `selectinload(AidRequest.triage_score)`, `selectinload(AidRequest.lines)`, `selectinload(AidRequest.zone)`.
  * `map_layers.py`: `selectinload(AidRequest.triage_score/zone)`, `selectinload(Warehouse.stock_items)`, `selectinload(AidZone.aid_needs)`.
  * `dispatch_service.py`: Nested `selectinload(Shipment.items).selectinload(ShipmentItem.reservations)` plus 3 batched `WHERE id IN (...)` queries for `Vehicle`, `UserAccount`, and `AidZone` in `list_dispatches`.
  * `vehicle_service.py`: `selectinload(Vehicle.carrier)` + single batched `_active_missions_by_vehicle()` query across all returned vehicle IDs.
  * `audit_service.py`: Single batched `UserAccount` lookup for all `actor_ids` in the current page.
* **Bounded Pagination:** High-cardinality collections (`GET /api/v1/requests`, `GET /api/v1/admin/audit-logs`) enforce `page >= 1` and `1 <= page_size <= 100` with deterministic secondary tie-breakers (`submitted_at DESC`, `id DESC/ASC`).

### 3.4 Idempotent Replay Deduplication (`IdempotencyRecord`)

Disaster-zone mobile links routinely drop between HTTP request receipt and response delivery, triggering retry storms. `POST /api/v1/requests` handles client retries via the optional `Idempotency-Key` header:
1. Computes a canonical `SHA-256` digest of the normalized JSON payload (`sort_keys=True, separators=(",", ":")`).
2. Checks `idempotency_record` by unique composite key `(actor_scope="PUBLIC", http_method="POST", path="/api/v1/requests", idempotency_key)`.
3. Within the **24-hour TTL** (`expires_at > now`): identical `payload_hash` replays the stored `AidRequestCreatedReceipt` without creating duplicate requests; mismatched `payload_hash` returns HTTP `409 IDEMPOTENCY_CONFLICT`.
4. Even if two identical retries arrive concurrently, the unique constraint `ux_idempotency_request` triggers `IntegrityError`, caught cleanly by rolling back and returning the winning transaction's cached receipt (`backend/app/api/v1/endpoints/requests.py`, `submit_aid_request` at line 434).

### 3.5 Known Bottlenecks & Production Scale-Out Roadmap (`NFR-PE-01/02/03`, `NFR-SC-01/02`)

We candidly identify four bottlenecks between the current MVP container topology and the `NFR-SC-01` (`10,000` concurrent users) / `NFR-PE-02` (`1,500 TPS`) national-disaster target:

| Current MVP Bottleneck | Why It Exists Today | Production Scale-Out Mitigation |
| :--- | :--- | :--- |
| **Single Uvicorn worker (`--workers 1`) & startup init/seed** | Ensures deterministic startup seeding and low RAM on Render free tier / CI `docker-check` | Extract `alembic upgrade head` into a pre-deploy job, set `AFLOS_SEED_ON_STARTUP=false`, run multi-worker Uvicorn behind Kubernetes HPA (`NFR-SC-02`, scale-up `<= 45 s` at 70% CPU), and deploy **PgBouncer** (transaction pooling) in front of PostgreSQL. |
| **Python Haversine in `TriageService.find_spatial_duplicate`** | Maintains 100% SQLite/PostgreSQL dialect parity using a `±0.002°` (~222 m) bounding-box pre-filter before Python `haversine_meters()` | Add a PostgreSQL dialect fast-path pushing the 50 m filter directly into PostGIS `ST_DWithin(...::geography, ..., 50)` backed by `ix_aid_request_location_gist` (`NFR-PE-03 <= 100 ms` at 100k+ points). |
| **Unbounded map/dispatch list queries & global audit sort index** | Operational dataset is compact in MVP; avoids premature Redis operational overhead | Add viewport `bbox` filtering + pagination to `/map/layers` & `/dispatch`, cache anonymous `GET /api/v1/map/layers?privacy_blur=true` in Redis (5–15 s TTL, never caching `Cache-Control: no-store` views), and optionally add a dedicated `audit_entry (occurred_at DESC, id DESC)` index for unfiltered global audit pagination. |
| **On-demand `idempotency_record` expiration** | Expired keys are evicted lazily upon collision in `_lookup_idempotency_replay` | Schedule a lightweight cron/pg_cron sweep `DELETE FROM idempotency_record WHERE expires_at < NOW()` utilizing `ix_idempotency_record_expires_at`. |

---

## 4. Concurrency Control, Capacity Locking & Referential Integrity

### 4.1 Three-Layer Concurrency Shield (`backend/app/db/locks.py`)

High-contention disaster logistics operations (multiple coordinators dispatching from the same warehouse, booking the same zone arrival window, or allocating the same stock SKU) are protected by a **three-layer concurrency shield** implemented across four dedicated lock services (`WarehouseCapacityLockService`, `StockReservationLockService`, `TimeSlotLockService`, `AidNeedLockService`):

```mermaid
sequenceDiagram
    participant T1 as Coordinator Tx A
    participant T2 as Coordinator Tx B
    participant Lock as WarehouseCapacityLockService
    participant DB as PostgreSQL (warehouse row v=1, used=85/100 m3)

    T1->>Lock: reserve_capacity(wh_id, 15 m3)
    T2->>Lock: reserve_capacity(wh_id, 15 m3)
    Lock->>DB: SELECT ... FROM warehouse WHERE id=:id FOR UPDATE (Tx A acquires row lock)
    Lock->>DB: SELECT ... FROM warehouse WHERE id=:id FOR UPDATE (Tx B blocks on row lock)
    Lock->>DB: UPDATE warehouse SET used=used+15, version=version+1 WHERE id=:id AND version=1 AND used+15<=max
    DB-->>Lock: rowcount=1 (used=100, version=2)
    Lock-->>T1: AuditEntry + COMMIT (releases row lock)
    DB-->>Lock: Tx B unblocks, reads committed row (used=100, version=2)
    Lock->>Lock: projected 115 > max 100 -> raise CapacityExceededError
    Lock-->>T2: HTTP 409 CAPACITY_EXCEEDED (zero overflow!)
```

1. **Layer 1 — Pessimistic Row-Level Lock (`SELECT ... FOR UPDATE`):** Every mutation loads the target row with `.with_for_update()` (also mirrored as standalone PL/pgSQL functions `aflos_reserve_warehouse_capacity` and `aflos_reserve_stock_item` in `integrity.sql` and revision `0001`). On PostgreSQL, competing transactions serialize strictly at row granularity without blocking unrelated warehouses or stock items.
2. **Layer 2 — Atomic Conditional `UPDATE` + Optimistic `version` CAS:** Rather than blindly flushing ORM attributes, every lock service executes an atomic SQL `UPDATE` guarding both the optimistic `version` counter and the domain conservation invariant in one statement:
   ```sql
   UPDATE warehouse
      SET used_capacity_m3 = used_capacity_m3 + :delta,
          version = version + 1
    WHERE id = :warehouse_id
      AND version = :expected_version
      AND used_capacity_m3 + :delta <= max_capacity_m3;
   ```
   Only `result.rowcount == 1` is accepted. Even on SQLite (where `FOR UPDATE` is a no-op), lost updates and capacity overflows are mathematically impossible.
3. **Layer 3 — Bounded Backoff Retry Loop:** If `rowcount == 0` (concurrent version bump) or SQLAlchemy raises `OperationalError` (lock contention), the service expires the stale object (or rolls back on `OperationalError`), backs off linearly (`RETRY_BASE_DELAY_SEC * (attempt + 1)` starting at `5 ms`), and retries up to `DEFAULT_MAX_RETRIES = 8` (tunable per caller, e.g., `25` under multi-threaded stress tests). Exhausting retries raises `ConcurrencyConflictError` (HTTP `409 CONCURRENCY_CONFLICT`).

### 4.2 Deadlock Prevention via Deterministic Lock Ordering

Multi-row mutations can deadlock under Coffman's circular-wait condition if Transaction A locks resource `X` then `Y` while Transaction B locks `Y` then `X`. AFLOS eliminates cyclic deadlocks structurally in both multi-row lock routines:

* **`WarehouseCapacityLockService.transfer_capacity(src, dst, vol)`:** Sorts `[source_warehouse_id, target_warehouse_id]` in ascending UUID string order (`sorted(..., key=str)`), acquires `SELECT ... FROM warehouse WHERE id IN (:ordered_ids) ORDER BY id ASC FOR UPDATE` up front, and only then executes `release_capacity` and `reserve_capacity`. Concurrent reverse transfers (`A -> B` and `B -> A`) always lock `min(A, B)` first.
* **`StockReservationLockService.reserve_stock_batch(shipment_item_id, allocations)`:** Deduplicates and aggregates duplicate `stock_item_id` entries, sorts keys ascending by UUID, pre-locks all `StockItem` rows in ascending `id` order with `.with_for_update()`, and executes individual reservations atomically within the enclosing transaction.

### 4.3 Multi-Aggregate Dispatch Atomicity (`DispatchService`)

* **`POST /api/v1/dispatch` (`DispatchService.create_dispatch`):** Validates vehicle, carrier role (`CARRIER`/`FIELD_STAFF`), active zone, matching zone `TimeSlot`, optional `Warehouse`, and optional `AidRequest` transition (`-> DISPATCHED`), then atomically executes `TimeSlotLockService.book_vehicle_slot`, inserts `Shipment`, loops `AidNeedLockService.reserve_need` + `ShipmentItem` + `StockReservationLockService.reserve_stock`, updates `AidRequest.lifecycle_state = "DISPATCHED"`, appends `DISPATCH_CREATED` `AuditEntry`, and commits. Any exception triggers `session.rollback()`, preventing leaked vehicle slots or phantom stock holds.
* **`PATCH /api/v1/missions/{mission_id}/status` (`DispatchService.update_mission_status`):**
  * Transitioning to **`DELIVERED`** atomically consumes all `ACTIVE` `StockReservation`s (`on_hand -= qty`, `reserved -= qty`, `status = "CONSUMED"`), calls `AidNeedLockService.confirm_delivery` (`reserved -= pledged`, `delivered += actual`), records optional `HandoverProof` (`PLATE_CODE` or `SIGNED_QR`, `server_verified = True`), and logs `SHIPMENT_STATUS_UPDATED`.
  * Transitioning to **`CANCELLED`** or **`NO_SHOW`** atomically releases `1` vehicle slot via `TimeSlotLockService.release_vehicle_slot` and returns all `ACTIVE` `StockReservation`s to available stock via `StockReservationLockService.release_reservation` (`status = "RELEASED"`).

### 4.4 Referential Integrity & Constraint Matrix

Across all **16 tables**, `backend/app/models/entities.py` and `0001_initial_aflos_schema.py` enforce **21 foreign keys**, **47 `CHECK` constraints**, and **7 `UNIQUE` constraints**:

| `ON DELETE` Policy | Count | Protected Foreign Key Relationships | Architectural Rationale |
| :--- | :---: | :--- | :--- |
| **`RESTRICT`** | **14** | `stock_item.warehouse_id`, `aid_need.zone_id`, `time_slot.zone_id`, `vehicle.carrier_id`, `shipment.{carrier_id, vehicle_id, target_zone_id, time_slot_id, source_warehouse_id}`, `shipment_item.aid_need_id`, `stock_reservation.{stock_item_id, shipment_item_id}`, `handover_proof.{shipment_id, verifier_user_id}` | Blocks accidental deletion of active hubs, vehicles, zones, needs, or shipments with live operational dependencies. |
| **`CASCADE`** | **3** | `aid_request_line.request_id`, `triage_score.request_id`, `shipment_item.shipment_id` | Automatically cleans up tightly-owned composition children when a parent document is removed. |
| **`SET NULL`** | **4** | `warehouse.zone_id`, `aid_request.reporter_id`, `aid_request.zone_id`, `audit_entry.actor_id` | Preserves immutable audit records, historical requests, and physical warehouses even if an actor account or zone reference is detached. |

Key domain `CHECK` invariants (47 total):
* **Conservation & Non-Negativity:** `max_capacity_m3 > 0`, `0 <= used_capacity_m3 <= max_capacity_m3`, `on_hand_quantity >= 0`, `0 <= reserved_quantity <= on_hand_quantity`, `unit_volume_m3 > 0`, `reserved_quantity + delivered_quantity <= required_quantity`, `starts_at < ends_at`, `0 <= assigned_vehicles <= max_vehicles`, `capacity_kg > 0`, `capacity_m3 > 0`, `pledged_quantity > 0`, `quantity > 0`, `version >= 1`.
* **Geospatial & Triage Bounds:** `latitude BETWEEN -90 AND 90`, `longitude BETWEEN -180 AND 180`, `affected_people >= 1`, `priority_score BETWEEN 0 AND 100`, `urgency_score BETWEEN 1.0 AND 10.0`.
* **Enumerations:** Strict `IN (...)` checks on `user_account.role` (6 roles), `aid_zone.status` (2), `warehouse.tier` (4), `aid_request.review_status` (3), `aid_request.lifecycle_state` (6), `category` (7 Sphere categories), `vehicle_type` (4), `shipment.status` (7), `stock_reservation.status` (3), `proof_method` (2).

### 4.5 Dual-Enforced Finite-State Machines (`integrity.py` & `integrity.sql`)

| Entity | Allowed State Transitions (ORM Listener + PostgreSQL Trigger) | Terminal States |
| :--- | :--- | :--- |
| **`AidRequest`** (6 states) | `PENDING` -> `{VERIFIED, REJECTED}` · `VERIFIED` -> `{DISPATCHED, REJECTED, ARCHIVED}` · `DISPATCHED` -> `{DELIVERED, VERIFIED}` · `DELIVERED` -> `{ARCHIVED}` · `REJECTED` -> `{ARCHIVED}` | `ARCHIVED` (`∅`) |
| **`Shipment`** (7 states) | `ASSIGNED` -> `{CONFIRMED, IN_TRANSIT, EN_ROUTE, CANCELLED}` · `CONFIRMED` -> `{IN_TRANSIT, EN_ROUTE, CANCELLED, NO_SHOW}` · `IN_TRANSIT` -> `{DELIVERED, CANCELLED}` · `EN_ROUTE` -> `{DELIVERED, CANCELLED}` | `DELIVERED`, `CANCELLED`, `NO_SHOW` (`∅`) |

*Note on API error semantics:* `DispatchService.update_mission_status` additionally rejects same-state no-op transitions (e.g., `ASSIGNED -> ASSIGNED`) with HTTP `400 INVALID_STATE_TRANSITION`, while `PATCH /api/v1/requests/{request_id}/review` maps `InvalidStateTransitionError` to HTTP `409 ERR_INVALID_STATE_TRANSITION`.

### 4.6 Quantitative Verification Evidence (`test_concurrency_locks.py` & `test_db_integrity.py`)

| Test Module & Scenario | Concurrency / Integrity Stimulus | Verified Outcome |
| :--- | :--- | :--- |
| `test_warehouse_capacity_rejects_overflow_120m3_into_100m3` | Reserve `120 m³` into empty `100 m³` warehouse | Rejected (`CapacityExceededError`); `used=0.00`, `version=1` |
| `test_concurrent_warehouse_capacity_reservations_prevent_race_condition` | **20 threads** (`max_workers=10`) each reserving `15 m³` from `100 m³` | **Exactly 6 succeed (`90.00 m³`), 14 rejected**, `version=7`, zero overflow |
| `test_deadlock_free_bidirectional_warehouse_capacity_transfers` | **12 concurrent transfers** (`max_workers=6`) alternating `A->B` and `B->A` (`10 m³`) | **0 deadlocks**; exact volume conservation (`used_A + used_B == 400.00 m³`) |
| `test_concurrent_stock_reservations_prevent_double_allocation` | **15 threads** (`max_workers=8`) reserving `10` units from `50` on-hand | **Exactly 5 succeed (`50.00` reserved, `0.00` available), 10 rejected** |
| `test_concurrent_time_slot_booking_respects_max_vehicles` | **12 threads** (`max_workers=8`) booking `1` vehicle into `5`-vehicle slot | **Exactly 5 succeed (`assigned=5`), 7 rejected**; release restores capacity |
| `test_concurrent_aid_need_allocation_and_delivery_confirmation` | **10 threads** (`max_workers=8`) allocating `25` units against `100`-unit need | **Exactly 4 succeed, 6 rejected**; `confirm_delivery` sets `reserved=75, delivered=25, open_deficit=0` |
| `test_db_integrity.py` (7 tests) | Orphan FK, `RESTRICT` delete, `CASCADE` delete, 6 `CHECK` violations, duplicate plate & idempotency key, `AuditEntry` `UPDATE`/`DELETE`, illegal `PENDING->DELIVERED` & `ASSIGNED->DELIVERED` jumps | **100% blocked** with expected `IntegrityError`, `ImmutableAuditError`, or `InvalidStateTransitionError` |

---

## 5. Security, RBAC & KVKK Privacy-by-Design

### 5.1 Authentication Pipeline (`app/core/security.py` & `app/api/deps.py`)

* **Credential Resolution:** `get_current_user()` accepts either `Authorization: Bearer <HS256 JWT>` (issued by `POST /api/v1/auth/token`) or `X-API-Key` (mapped via `DEMO_API_KEYS` to 8 seeded accounts for Swagger/CI smoke testing). Bearer tokens take precedence when both headers are supplied.
* **Cryptographic & Verification Controls:**
  * Constant-time HMAC-SHA256 verification (`hmac.compare_digest`) for both JWT signatures and password checks.
  * Strict algorithm allowlist (`header.get("alg") == "HS256"`), required `sub` (UUID) and numeric `exp` checks, and live DB lookup (`session.get(UserAccount, user_id)`) so deleted accounts fail immediately with HTTP `401 UNAUTHENTICATED`.
  * Production secret configuration via `AFLOS_SECRET_KEY` (auto-generated on Render via `generateValue: true` in `render.yaml`) and `AFLOS_TOKEN_TTL_SECONDS`.
* **Production Hardening Note:** `DEMO_API_KEYS` and `DEFAULT_DEMO_PASSWORD` are strictly development/evaluation fixtures; production deployments must disable `DEMO_API_KEYS`, require per-user salted PBKDF2 password hashes (implemented in Sprint 4 Issue `#73`), and reduce access token TTL to 15 minutes with rotatable 24-hour refresh tokens (`NFR-SE-02`).

### 5.2 Complete 6-Role RBAC Permission Matrix (All 22 Domain Endpoints)

Enforcement is centralized via `require_roles(*allowed_roles)` in `backend/app/api/deps.py` (HTTP `401` if unauthenticated, HTTP `403 FORBIDDEN` if role unauthorized) and mirrored on the client UI via `ROLE_ALLOWED_TABS` in `frontend/src/utils/rbac.ts`:

| Endpoint | Public | `REPORTER` | `CARRIER` | `FIELD_STAFF` | `WAREHOUSE_STAFF` | `COORDINATOR` | `ADMIN` | Scoping / Headers |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `GET /healthz`, `/health`, `/api/v1/health` | Allow | Allow | Allow | Allow | Allow | Allow | Allow | Liveness probe |
| `POST /api/v1/auth/token` | Allow | Allow | Allow | Allow | Allow | Allow | Allow | Issues HS256 JWT |
| `GET /api/v1/auth/me` | 401 | Allow | Allow | Allow | Allow | Allow | Allow | Returns active actor profile |
| `POST /api/v1/requests` | Allow | Allow | Allow | Allow | Allow | Allow | Allow | Citizen intake (`Idempotency-Key`, TR bounds) |
| `GET /api/v1/requests` | Allow | Allow | Allow | Allow | Allow | Allow | Allow | `Cache-Control: no-store`; paginated triage order |
| `GET /api/v1/requests/{request_id}` | Allow | Allow | Allow | Allow | Allow | Allow | Allow | Single request detail (no raw phone) |
| `GET /api/v1/requests/track/{code}` | Allow | Allow | Allow | Allow | Allow | Allow | Allow | SHA-256 lookup; `0.005°` (~500m) coords; zero PII |
| `PATCH /api/v1/requests/{id}/review` | Opt\* | 403 | 403 | 403 | 403 | Allow | Allow | `get_optional_coordinator`\*; `Cache-Control: no-store` |
| `GET /api/v1/map/layers` | Allow | Allow | Allow | Allow | Allow | Allow | Allow | GeoJSON; optional `privacy_blur=true` (~500m) |
| `POST /api/v1/dispatch` | 401 | 403 | 403 | 403 | 403 | Allow | Allow | Atomic slot + need + stock reservation |
| `GET /api/v1/dispatch` | 401 | 403 | **Own** | Allow | Allow | Allow | Allow | `CARRIER` auto-scoped to `carrier_id == current_user.id` |
| `GET /api/v1/dispatch/{mission_id}` | 401 | 403 | **Own** | Allow | Allow | Allow | Allow | Cross-carrier access returns `403 FORBIDDEN` |
| `PATCH /api/v1/missions/{id}/status` | 401 | 403 | **Own** | Allow | 403 | Allow | Allow | `CARRIER` ownership check + FSM + settlement |
| `GET /api/v1/warehouses` | 401 | Allow | Allow | Allow | Allow | Allow | Allow | Read-only m³ capacity summary |
| `GET /api/v1/warehouses/{id}/capacity` | 401 | Allow | Allow | Allow | Allow | Allow | Allow | Single warehouse capacity snapshot |
| `POST /api/v1/warehouses/{id}/capacity/reserve` | 401 | 403 | 403 | 403 | Allow | Allow | Allow | Pessimistic + CAS capacity lock (`409` on overflow) |
| `POST /api/v1/warehouses/{id}/capacity/release` | 401 | 403 | 403 | 403 | Allow | Allow | Allow | Pessimistic + CAS release (`409` on underflow) |
| `POST /api/v1/warehouses/capacity/transfer` | 401 | 403 | 403 | 403 | Allow | Allow | Allow | Ascending-UUID deadlock-free transfer |
| `GET /api/v1/vehicles` | 401 | 403 | **Own** | Allow | Allow | Allow | Allow | `CARRIER` scoped to own vehicles; `Cache-Control: no-store` |
| `GET /api/v1/vehicles/{vehicle_id}` | 401 | 403 | **Own** | Allow | Allow | Allow | Allow | Cross-carrier access returns `403`; `no-store` |
| `GET /api/v1/time-slots` | 401 | 403 | Allow | Allow | Allow | Allow | Allow | Zone arrival quotas; `Cache-Control: no-store` |
| `GET /api/v1/time-slots/{slot_id}` | 401 | 403 | Allow | Allow | Allow | Allow | Allow | Single slot detail; `Cache-Control: no-store` |
| `GET /api/v1/admin/audit-logs` | 401 | 403 | 403 | 403 | 403 | 403 | **Allow** | `ADMIN`-only; recursive PII redaction; `no-store` |

*\*Transparency Note on `PATCH /api/v1/requests/{id}/review`:* `get_optional_coordinator` (`backend/app/api/deps.py`, line 81) strictly enforces `COORDINATOR`/`ADMIN` whenever an `Authorization` or `X-API-Key` header is present (rejecting invalid credentials with `401` and non-coordinator roles with `403`), while permitting headerless calls solely for legacy Sprint 3 intake test compatibility. Before production go-live, this dependency should be tightened to `require_roles("COORDINATOR", "ADMIN")` and `GET /api/v1/requests/{id}` restricted to authenticated coordinators (keeping public status exclusively on `/track/{code}`).

### 5.3 KVKK (Turkish Law No. 6698) Privacy-by-Design Safeguards

1. **Binary Phone Field Isolation (`contact_phone_encrypted`):** Survivor telephone numbers are stored in `LargeBinary` (`BYTEA` on PostgreSQL) and **never returned** by any API DTO (`AidRequestDetailOut` exposes only `has_contact_phone: bool`; `AidRequestTrackingOut` omits it completely). *Honest security disclosure:* the Sprint 3–4 MVP encodes phone bytes with an `"enc:"` UTF-8 prefix (`backend/app/api/v1/endpoints/requests.py`, line 310) as a zero-dependency structural boundary; production cutover requires replacing that single encode/decode point with authenticated **AES-256-GCM** backed by a KMS-managed key (`NFR-SE-01`).
2. **One-Way Tracking Token Hashing (`AFLOS-TRK-*`):** Tracking codes are generated using cryptographically secure `secrets.choice` (`8` uppercase alphanumeric characters = $36^8 \approx 2.82 \times 10^{12}$ space) and persisted **exclusively as SHA-256 hex digests** (`aid_request.tracking_token_hash`, `UNIQUE`). Compromising the database cannot reveal raw citizen tracking codes.
3. **~500 m Spatial Quantization (`0.005°` Privacy Blur):** Both `_quantize_kvkk_coord()` (`requests.py`, line 136, mandatory on `/requests/track/{code}`) and `_blur_coord()` (`map_layers.py`, line 80, toggled via `privacy_blur=true` on `/map/layers`) snap coordinates to a `0.005°` grid (~555 m N–S, ~445 m E–W at 37°N Türkiye), preventing public map consumers from pinpointing individual residences or vulnerable survivors (`NFR-SE-03`).
4. **Proxy Cache Protection (`Cache-Control: no-store`):** Operational and administrative views (`requests`, `vehicles`, `time-slots`, `admin/audit-logs`) emit `Cache-Control: no-store` so shared cellular NAT gateways or browser caches never retain sensitive crisis records.
5. **Non-Mutating Recursive Audit Redaction:** `AuditService.sanitize_audit_payload()` (`backend/app/services/audit_service.py`, line 50) recursively scrubs any nested key containing `password`, `secret`, `token`, `api_key`, `apikey`, `phone`, `tc_kimlik`, `verification_code`, `authorization`, `credential`, or `private_key` to `"[REDACTED]"` on read, ensuring administrative forensics never leak survivor PII or credentials.

### 5.4 Append-Only Tamper-Evident Audit Trail (`REQ-FR-404`)

* **ORM Guard (`app/db/integrity.py`):** `before_update` and `before_delete` SQLAlchemy listeners unconditionally raise `ImmutableAuditError` (HTTP `409 IMMUTABLE_AUDIT`).
* **PostgreSQL Trigger (`0001_initial_aflos_schema.py` & `app/db/integrity.sql`):** `trg_audit_entry_immutable` fires `BEFORE UPDATE OR DELETE ON audit_entry FOR EACH ROW` and raises PostgreSQL `ERRCODE 42501` (`insufficient_privilege`), blocking raw SQL tampering at the database kernel.
* **Admin Read-Only API (`GET /api/v1/admin/audit-logs`):** Exposes paginated, redacted audit history exclusively to `ADMIN`, filterable by `action`, `entity_type`, `entity_id`, `actor_id`, `from`, and `to` (rejecting inverted time windows with `400 ERR_INVALID_TIME_RANGE`).

---

## 6. PostGIS Geospatial & Alembic Migration Governance

### 6.1 PostGIS `SRID 4326` Spatial Architecture

* **Three Functional GiST Indexes:** On PostgreSQL with PostGIS installed, revision `0001` executes `CREATE EXTENSION IF NOT EXISTS postgis` and creates:
  * `ix_aid_zone_location_gist` on `aid_zone`
  * `ix_warehouse_location_gist` on `warehouse`
  * `ix_aid_request_location_gist` on `aid_request`
  all using `ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)`—strictly respecting GIS `(X=longitude, Y=latitude)` axis order matching RFC 7946 GeoJSON `[lon, lat]` coordinates emitted by `GET /api/v1/map/layers`.
* **Operational Geospatial Rules:**
  * **Türkiye Bounding Box (`requests.py`):** Rejects coordinates outside `lat 35.80..42.20`, `lon 25.60..44.90` with HTTP `400 ERR_GEO_OUT_OF_BOUNDS` (toggleable via `AFLOS_STRICT_TR_BOUNDS`).
  * **Automatic Zone Assignment (`_resolve_zone_id`):** Matches incoming requests without an explicit `zone_id` to the nearest `ACTIVE` `AidZone` within `150 km` (`AUTO_ZONE_MAX_DISTANCE_METERS = 150_000.0`).
  * **Spatial Duplicate Clustering (`TriageService.find_spatial_duplicate`):** Detects same-category active requests within `50 m` and `6 hours`, attaching `DuplicateClusterHintOut(primary_request_id, distance_meters, confidence_score)` to prevent duplicate convoys.

### 6.2 Solving Real-World PostGIS + Alembic Autogenerate Pitfalls (`backend/alembic/env.py`)

Integrating Alembic's `alembic check` with `postgis/postgis:16-3.4-alpine` routinely fails in naïve setups because PostGIS installs dozens of catalog and geocoder tables. `backend/alembic/env.py` solves all four failure modes systematically:

1. **PostgreSQL Search-Path Scoping (`SET LOCAL search_path TO public`):** PostGIS Docker images bundle `tiger`, `tiger_data`, and `topology` schemas; `_configure_and_run()` executes `SET LOCAL search_path TO public` inside the migration transaction and `include_name()` rejects `POSTGIS_SYSTEM_SCHEMAS`, ensuring reflection inspects only AFLOS's `public` schema.
2. **PostGIS Catalog & Expression Index Exclusion (`include_object()`):** Filters out `POSTGIS_SYSTEM_TABLES` (`spatial_ref_sys`, `geometry_columns`, `geography_columns`, `raster_columns`, `raster_overviews`, `topology`, `layer`) and reflected `POSTGIS_EXPRESSION_INDEXES` (`ix_aid_zone_location_gist`, `ix_warehouse_location_gist`, `ix_aid_request_location_gist`) so `alembic check` neither proposes dropping PostGIS catalogs nor flags raw SQL GiST indexes as drift.
3. **Portable Custom Type Rendering (`render_item()`):** Autogenerate emits `GUID()` and `JSONType` with automatic `from app.models.base import GUID/JSONType` imports rather than dialect-specific `postgresql.UUID()` or `CHAR(36)`.
4. **Deterministic Constraint Naming & SQLite Batch Mode:** `NAMING_CONVENTION` in `app/models/base.py` standardizes every `pk_`, `fk_`, `uq_`, `ck_`, `ix_` name across ORM and migrations; `render_as_batch=is_sqlite` ensures `ALTER TABLE` operations succeed seamlessly on SQLite.

### 6.3 Zero-Drift CI & Test Verification Gates

| Verification Layer | Command / Test | What It Proves |
| :--- | :--- | :--- |
| **Unit SQLite Parity & Roundtrip** | `test_alembic_migrations.py` (`upgrade head`, `command.check(cfg)`, `downgrade base`, `upgrade head`) | All 16 tables, columns, indexes, and constraints match `Base.metadata` with **0 drift** and clean reversibility. |
| **Offline PostgreSQL/PostGIS DDL** | `test_alembic_offline_postgresql_postgis_sql_ddl` (`alembic upgrade head --sql`) | Emits `CREATE EXTENSION IF NOT EXISTS postgis`, native `UUID`/`JSONB`/`BYTEA`/`TIMESTAMPTZ`, all 3 `USING GIST` indexes, all 3 triggers, and clean `downgrade head:base` drops. |
| **CI Live PostGIS Container Gate** | `.github/workflows/ci.yml` (`docker-check`: `alembic current`, `alembic check`, `SELECT PostGIS_Version();`, `\dt`) | Proves live zero-drift parity on `postgis/postgis:16-3.4-alpine` on every push and PR. |
| **Opt-In Live PostGIS Functional Test** | `AFLOS_TEST_POSTGRES_URL=... pytest -m migration` | Executes live `ST_DWithin(...::geography, ..., 50000)` query around Hatay and verifies PostgreSQL triggers block raw SQL audit `UPDATE` and illegal `PENDING -> DELIVERED` updates. |

### 6.4 Forward-Compatibility Governance & Sprint 4 Revision `0002` Review Notes

On `develop` (`41558da`), Alembic head is **`0001`**. Meanwhile, unmerged Sprint 4 remote branch `origin/feature/sprint4-backend-core` (`e02247a`, Issue `#73` — citizen registration, inventory alerts, and dashboard summary) introduces **`0002_sprint4_citizen_registration_fields.py`** (`down_revision = "0001"`). A read-only architectural audit of `0002` yields clear forward-compatibility guidance:

* **What `0002` Does Well:** Uses `op.batch_alter_table("user_account")` for SQLite/PostgreSQL portability, adds 3 nullable columns (`password_hash`, `tc_kimlik_hash`, `contact_phone_encrypted`) so existing 15 seeded rows upgrade with zero data loss, and names `uq_user_account_tc_kimlik_hash` via `op.f(...)` matching `NAMING_CONVENTION["uq"]` (with SQL `NULLS DISTINCT` permitting multiple `NULL`s on seeded staff rows).
* **Required Pre-Merge Architectural Fixes & Operational Caveats for Issue `#73`:**
  1. **Rebase Required:** `feature/sprint4-backend-core` diverged before PR `#77` (`admin.py`, `vehicles.py`, `time_slots.py`) and PR `#78` (SonarQube/CI); merging without rebasing onto latest `develop` would revert Sprint 4 audit/fleet/CI work.
  2. **SQLite `PRAGMA foreign_keys=ON` Caveat on Populated Databases:** Because `batch_alter_table("user_account")` drops and recreates `user_account` on SQLite, running `0002` against an already-populated SQLite DB over a connection with `PRAGMA foreign_keys=ON` (e.g., `create_db_engine()` injected via `config.attributes["connection"]`) triggers `sqlite3.IntegrityError: FOREIGN KEY constraint failed [DROP TABLE user_account]`. Default CLI `alembic` passes because raw SQLite connections default to `foreign_keys=OFF`, and PostgreSQL uses native `ALTER TABLE ... ADD/DROP COLUMN` with zero impact. Similarly, offline SQLite `--sql` (`alembic upgrade 0001:0002 --sql`) is unsupported without `copy_from`, whereas offline PostgreSQL `--sql` emits clean DDL.
  3. **Separate PII Pepper Key:** `hash_tc_kimlik_no()` currently keys `HMAC-SHA256` with `AFLOS_SECRET_KEY`. Rotating the JWT secret would invalidate existing `tc_kimlik_hash` uniqueness lookups—introduce a dedicated `AFLOS_PII_HMAC_KEY` environment variable.
  4. **Upgrade Phone Encryption & Case-Insensitive Email Parity:** Replace the `"enc:"` prefix placeholder with AES-256-GCM consistently across `UserAccount.contact_phone_encrypted` and `AidRequest.contact_phone_encrypted`, and optionally back `func.lower(UserAccount.email)` lookups with a PostgreSQL functional unique index.
  5. **Verify Roundtrip & Constraints:** After rebase, require `alembic upgrade head && alembic check && alembic downgrade 0001 && alembic upgrade head` on both SQLite and live PostgreSQL.
* **Mandatory Checklist for Future Revisions (`0003+`):**
  1. Always link `down_revision` linearly (single head, zero migration branch splits).
  2. Use `GUID()` and `JSONType` (never raw `PG_UUID`/`PG_JSONB`), and wrap `ALTER TABLE` in `op.batch_alter_table(...)`.
  3. Register any new PostGIS expression index in `POSTGIS_EXPRESSION_INDEXES` inside `backend/alembic/env.py`.
  4. Always provide a working `downgrade()` and assert `alembic check` passes with zero drift.
  5. Keep `docs/architecture/uml_schema_proposal.sql` synchronized with production PostgreSQL DDL.

---

## 7. Quality Gates, CI/CD & Honest Scope Boundaries

### 7.1 Five-Job Automated CI/CD Pipeline (`.github/workflows/ci.yml`)

Every push to `main`, `develop`, `role/**`, or `feature/**` and every PR into `main`/`develop` executes five automated quality gates:

| CI Job | Tooling & Commands | Verified Gate / Evidence |
| :--- | :--- | :--- |
| **1. `validate-deliverables-and-contracts`** | 24 `REQUIRED_FILES` manifest check + `python tools/validate_openapi.py` | Verifies all Sprint 1–2 SRS/NFR/C4/UML/governance docs and validates `api/openapi.yaml` (OpenAPI 3.1.0, 23 paths, 27 operations, 50 schemas, US-01..US-10 coverage). |
| **2. `backend-tests`** | Python 3.11 · `ruff check` (`E,F,W` on `app`/`alembic`, `E9,F63,F7,F82` on `tests`) · `pytest --cov=app --cov-fail-under=50` | **90 passed, 1 skipped** (opt-in live PG test; 86 baseline on `develop` + 4 Issue `#76` Alembic/PostGIS parity tests) across 10 test suites; **92.84% (~93%) total statement coverage** (exceeding both the 50% CI floor and 80% `NFR-MP-02` target). Uploads `coverage.xml` & `test-results.xml`. |
| **3. `frontend-tests`** | Node 22 · `npm ci` · `tsc --noEmit` · `vitest run --coverage` (`lcov`) · `npm run build` | Zero TypeScript errors, **15 Vitest unit/flow tests** (`apiClient.test.ts` 5, `rbac.test.ts` 4, `triage.test.ts` 6), production Vite bundle verified. |
| **4. `sonarqube-scan`** | `SonarSource/sonarqube-scan-action@v5` + `sonar-project.properties` (and local `docker-compose.sonar.yml` on `:9000`) | Consumes both `backend/coverage.xml` and rewritten `frontend/coverage/lcov.info` for continuous code smell, vulnerability, duplication, and coverage gating (`CoskunerBerke_AFLOS`). |
| **5. `docker-check`** | `docker compose up -d --build` (`postgis:16-3.4-alpine` + `backend` + `frontend`) | Smoke-tests 10 live HTTP routes across `:8000` & `:3000` NGINX proxy (including RBAC-authenticated `/warehouses`, `/vehicles`, `/time-slots`, `/admin/audit-logs`), then verifies `alembic current`, `alembic check`, `SELECT PostGIS_Version();`, and `\dt`. |

### 7.2 Honest Scope Boundaries: Delivered vs. In-Flight vs. Post-v1.0 Roadmap

Architectural credibility in a jury defense depends on never confusing roadmap proposals with deployed code:

| Capability Area | Delivered & Verified on `develop` | In-Flight Sprint 4 (Open Issues) | Post-v1.0 Production Roadmap |
| :--- | :--- | :--- | :--- |
| **Core Data, Locking & PostGIS** | 16 tables, 47 `CHECK`, 21 FKs, 26 B-Tree + 3 GiST indexes, 3 PG triggers, 4 lock services, Alembic `0001` zero-drift parity | `#70` SonarQube debt & lock cleanup; `#73` migration `0002` (`user_account` registration columns) | PostGIS `ST_DWithin` pushdown in `find_spatial_duplicate`, PgBouncer pooling, table partitioning on `audit_entry` |
| **REST API & Domain Workflows** | 22 domain endpoints across 8 routers (Intake, Triage 0–100, 50m/6h Duplicate Hint, GeoJSON Map, Dispatch, Mission Lifecycle, Warehouse Capacity, Fleet Vehicles, Time Slots, Admin Audit Logs) | `#73` `POST /api/v1/auth/register`, low-stock alert endpoints, executive dashboard KPIs | Full OpenAPI `api/openapi.yaml` sync with live FastAPI `/openapi.json` runtime contract |
| **Security & KVKK** | HS256 JWT + RBAC matrix, `CARRIER` ownership scoping, SHA-256 `AFLOS-TRK-*` codes, `0.005°` (~500m) coordinate blur, `Cache-Control: no-store`, append-only audit triggers & payload redaction | `#73` salted PBKDF2-HMAC-SHA256 (`260k` iter) passwords & HMAC T.C. Kimlik validation | KMS-backed AES-256-GCM field encryption (`NFR-SE-01`), 15-min access + 24h rotating refresh tokens (`NFR-SE-02`), strict auth on `/requests/{id}/review`, disabling `DEMO_API_KEYS` |
| **Offline & Field Resilience** | Backend `Idempotency-Key` 24h replay ledger (`POST /api/v1/requests`); frontend `AflosApiClient` automatic live-to-demo fallback | `#71` Playwright browser E2E tests; `#72` FE Sprint 4 UI wiring | Service Worker + IndexedDB persistent offline mutation queue (`NFR-RA-03`), 2G GSM SMS gateway ingress (`NFR-RA-04`), live damaged-road routing |
| **Scale, Load & Accessibility** | Docker Compose, Render, Vercel, 5-job CI + SonarQube, 93% backend coverage | `#69` Release hardening & SonarQube quality gate evidence | Distributed k6 load certification (`10,000` VUs / `1,500 TPS`), Redis public geo-cache, Kubernetes HPA (`NFR-SC-02`), full EN/AR RTL i18n (`NFR-US-03`) & WCAG Lighthouse CI audit (`NFR-US-02`) |

---

## 8. Jury Q&A Defense Playbook

### Q1. You installed PostGIS and built three GiST indexes, yet `TriageService.find_spatial_duplicate` computes Haversine distance in Python. Why not run `ST_DWithin` everywhere?
**Answer:** Deliberate cross-dialect testability (`ADR-03`, `ADR-04`). `TriageService.find_spatial_duplicate()` (`backend/app/services/triage.py`, line 204) executes a SQL bounding-box pre-filter (`±0.002°`, ~222 m) combined with `ix_aid_request_category_submitted (category, submitted_at)` before applying exact WGS-84 `haversine_meters()`. This keeps our 90-test CI suite fast and 100% deterministic on SQLite while PostgreSQL production already carries `ix_aid_request_location_gist` (`0001_initial_aflos_schema.py`, line 1116), verified live with `ST_DWithin(...::geography, ..., 50000)` in `test_alembic_migrations.py::test_live_postgresql_postgis_upgrade_check_seed_and_triggers` (line 595). Adding a PostgreSQL-only `ST_DWithin` pushdown branch for 100k+ point scale is a 10-line dialect optimization with zero schema change.

### Q2. What prevents a database deadlock if two coordinators simultaneously transfer warehouse capacity `A -> B` and `B -> A`, or reserve overlapping stock items in opposite orders?
**Answer:** Deterministic ascending-UUID lock ordering breaks Coffman's circular-wait condition (`backend/app/db/locks.py`, `transfer_capacity` at line 231 and `reserve_stock_batch` at line 368). Both routines sort target UUIDs ascending (`sorted(..., key=str)`) and execute `SELECT ... WHERE id IN (...) ORDER BY id ASC FOR UPDATE` before performing any writes. Concurrent reverse transfers always lock `min(A, B)` first. This is empirically verified by `test_deadlock_free_bidirectional_warehouse_capacity_transfers` (`test_concurrency_locks.py`, line 145), running 12 concurrent bidirectional transfers across 6 threads with zero deadlocks and exact volume conservation (`400.00 m³`).

### Q3. Your fast CI unit and concurrency tests run on SQLite, which ignores `SELECT ... FOR UPDATE` and does not execute PL/pgSQL triggers. How do you prove PostgreSQL production parity?
**Answer:** Four complementary layers close the dialect gap: (1) Every lock routine in `backend/app/db/locks.py` pairs `.with_for_update()` with an atomic CAS conditional `UPDATE ... WHERE id = :id AND version = :v AND <invariant>`, so race protection is mathematically verified even on SQLite; (2) `backend/app/db/integrity.py` mirrors PostgreSQL triggers at the ORM event layer; (3) `test_alembic_migrations.py` verifies both full 16-table constraint/index parity, `0001` vs `integrity.sql` trigger/function body parity, and offline PostgreSQL DDL output (`UUID`, `JSONB`, `USING GIST`, all 3 triggers, and 5 PL/pgSQL functions); and (4) GitHub Actions `docker-check` (`.github/workflows/ci.yml`, line 232) boots a real `postgis/postgis:16-3.4-alpine` container on every commit and runs `alembic current`, `alembic check`, `SELECT PostGIS_Version();`, and `\dt`, complemented by opt-in `test_live_postgresql_postgis_upgrade_check_seed_and_triggers`.

### Q4. PostGIS ships `spatial_ref_sys`, `tiger`, and `topology` catalog tables plus custom GiST expression indexes. Why doesn't `alembic check` constantly report false schema drift?
**Answer:** `backend/alembic/env.py` solves all three PostGIS autogenerate hazards explicitly: `_configure_and_run()` executes `SET LOCAL search_path TO public` inside PostgreSQL transactions, `include_name()` excludes `POSTGIS_SYSTEM_SCHEMAS` (`tiger`, `tiger_data`, `topology`), and `include_object()` excludes `POSTGIS_SYSTEM_TABLES` (`spatial_ref_sys`, `geometry_columns`, etc.) as well as reflected `POSTGIS_EXPRESSION_INDEXES` (`ix_aid_zone_location_gist`, `ix_warehouse_location_gist`, `ix_aid_request_location_gist`). As a result, `alembic check` passes with zero drift on both SQLite and live PostGIS 3.4.

### Q5. Why did you hand-roll HS256 JWT in `security.py` instead of using a standard library, and why is token expiry 24 hours instead of the 15 minutes specified in `NFR-SE-02`?
**Answer:** Using Python's audited stdlib `hmac`, `hashlib`, and `base64` (`backend/app/core/security.py`, `create_access_token` at line 91 & `decode_access_token` at line 124) eliminated `python-jose` maintenance risks and native C/Rust compilation failures across Python 3.11–3.14 while enforcing constant-time signature verification (`hmac.compare_digest`), strict `alg == "HS256"` pinning, and mandatory `exp`/`sub` checks. The `86400 s` default TTL (`AFLOS_TOKEN_TTL_SECONDS`) was a pragmatic Sprint 3–4 choice because refresh-token rotation is not yet implemented; we document `NFR-SE-02` (15-min access + 24h rotating refresh token) honestly as a v1.1 hardening item isolated cleanly inside `security.py`.

### Q6. How does AFLOS enforce Turkish KVKK (Law No. 6698), and is `contact_phone_encrypted` genuinely AES-256 encrypted today?
**Answer:** AFLOS implements KVKK data minimization across four implemented controls: (1) public tracking (`GET /api/v1/requests/track/{code}`) resolves via one-way `SHA-256` token hashes (`tracking_token_hash`) and returns zero PII; (2) public tracking and map modes (`privacy_blur=true`) quantize coordinates to `0.005°` (~500 m) grid steps (`requests.py`, line 136; `map_layers.py`, line 80); (3) survivor phones are isolated in `BYTEA` (`contact_phone_encrypted`) and omitted from all DTOs (`has_contact_phone` boolean only); and (4) `AuditService.sanitize_audit_payload()` recursively redacts `phone`, `tc_kimlik`, `password`, and `token` keys. **Being fully candid:** the MVP currently writes `f"enc:{phone}".encode("utf-8")` as a structural binary placeholder rather than KMS-backed AES-256-GCM; swapping that single codec before production cutover closes `NFR-SE-01` with zero schema or API contract change.

### Q7. How do you guarantee `REQ-FR-404` audit immutability if an attacker compromises the application code or runs raw SQL directly against PostgreSQL?
**Answer:** Defense-in-depth (`ADR-05`). At the application layer, `@event.listens_for(AuditEntry, "before_update" / "before_delete")` in `backend/app/db/integrity.py` (line 98) raises `ImmutableAuditError`. Even if an attacker bypasses the ORM and executes raw SQL `UPDATE` or `DELETE` on `audit_entry`, PostgreSQL's `trg_audit_entry_immutable` trigger (`0001_initial_aflos_schema.py`, line 55; `app/db/integrity.sql`, line 19) aborts the statement inside the database kernel with `ERRCODE 42501`. For production hardening against superuser DBAs, PostgreSQL role separation (`REVOKE TRUNCATE, TRIGGER` from the app role) plus streaming WAL/audit shipping to WORM object storage completes the chain.

### Q8. Your `Dockerfile` runs Uvicorn with `--workers 1` and `main.py` seeds on startup. How could AFLOS handle a real earthquake surge of 10,000 users and 1,500 TPS (`NFR-PE-02`, `NFR-SC-01`)?
**Answer:** `--workers 1` in `backend/Dockerfile` (line 23) and `render.yaml` (line 8) is intentional for single-container demos so boot-time `alembic upgrade head` and `_init_and_seed()` never race across processes. The application layer itself is **completely stateless** (HS256 JWTs, zero in-memory session state, `pool_pre_ping=True`). Scaling to `NFR-SC-01`/`NFR-PE-02` requires zero architectural rewrite—only deployment topology changes already supported by our env flags: move `alembic upgrade head` to a release init-job, set `AFLOS_SEED_ON_STARTUP=false`, run multi-worker Uvicorn replicas behind Kubernetes HPA (`NFR-SC-02`), place **PgBouncer** in front of PostgreSQL, and add a short-TTL Redis cache for public `privacy_blur=true` map layers.

### Q9. Why did you pivot from Sprint 2's ASP.NET Core (`.NET`) / microservice-style proposal to a Python FastAPI Modular Monolith?
**Answer:** Two engineering drivers: (1) **Transactional correctness:** `DispatchService.create_dispatch` spans 8 relational tables (`TimeSlot`, `Shipment`, `ShipmentItem`, `AidNeed`, `StockReservation`, `StockItem`, `AidRequest`, `AuditEntry`); a Modular Monolith guarantees strict single-transaction ACID atomicity without brittle distributed Sagas. (2) **Team velocity & unified toolchain:** Moving to Python 3.11 + FastAPI + SQLAlchemy 2.0 + Alembic + Pytest eliminated cross-language context switching, delivered automatic Pydantic v2 validation and OpenAPI 3.1 docs at `/docs`, and enabled **92.84% (~93%) backend test coverage** across 90 passing automated tests within two sprints.

### Q10. In `POST /api/v1/dispatch`, if the time slot is booked and item 1's stock is reserved, but item 2 fails with `InsufficientStockError`, are you left with leaked slots or partial reservations?
**Answer:** No—zero leaks are possible. Inside `DispatchService.create_dispatch()` (`backend/app/services/dispatch_service.py`, line 110), `TimeSlotLockService.book_vehicle_slot`, `AidNeedLockService.reserve_need`, `StockReservationLockService.reserve_stock`, and `AidRequest` state transition all execute within the same uncommitted SQLAlchemy `Session` transaction (`session.flush()` only; single `session.commit()` at line 238). Any exception triggers `except Exception: session.rollback(); raise`, atomically rolling back the slot booking, shipment header, and all prior stock/need reservations. This atomicity is explicitly verified in `test_e2e_rejects_dispatch_for_unverified_and_rejected_requests` and `test_stock_reservation_consume_release_and_batch_rollback`.

### Q11. Cellular networks drop constantly during disasters. How does AFLOS handle client retries and temporary backend outages today?
**Answer:** Two implemented resilience mechanisms plus one clearly scoped roadmap item: (1) On the backend, `POST /api/v1/requests` supports the `Idempotency-Key` header backed by `idempotency_record` (`ux_idempotency_request`, 24-hour TTL), replaying identical receipts on network retries—even resolving simultaneous race retries via `IntegrityError` recovery (`requests.py`, line 434)—and rejecting mismatched payloads with HTTP `409 IDEMPOTENCY_CONFLICT`; (2) On the frontend, `AflosApiClient` (`frontend/src/services/apiClient.ts`) monitors `/api/v1/health` with short abort timeouts (`1.5–2.5 s`) and gracefully degrades to resilient demo mode when unreachable. Full persistent **Service Worker + IndexedDB offline background sync (`NFR-RA-03`)** and **2G SMS fallback (`NFR-RA-04`)** remain honest post-v1.0 roadmap items rather than falsely claimed features.

### Q12. I noticed `PATCH /api/v1/requests/{id}/review` uses `get_optional_coordinator` and unmerged branch `feature/sprint4-backend-core` adds migration `0002`. Are those security or schema-drift risks?
**Answer:** Catching both proactively is exactly why we audited every route and remote branch for Issue `#76`:
1. **`get_optional_coordinator` (`backend/app/api/deps.py`, line 81):** Today it strictly blocks unauthorized roles (`403`) and bad tokens (`401`) whenever credentials are supplied, while permitting headerless calls for backward-compatible Sprint 3 test fixtures. Before production deployment, it must be switched to strict `require_roles("COORDINATOR", "ADMIN")`—a one-line dependency swap.
2. **Unmerged Sprint 4 Migration `0002` (`origin/feature/sprint4-backend-core`, Issue `#73`):** Our read-only audit confirmed `0002` cleanly uses `op.batch_alter_table("user_account")`, nullable columns, and `op.f("uq_user_account_tc_kimlik_hash")` matching `NAMING_CONVENTION` (0 drift via `alembic check` on both SQLite CLI and PostgreSQL). Before merging, `#73` must rebase onto latest `develop` (to preserve PR `#77` and PR `#78`), split `AFLOS_PII_HMAC_KEY` from `AFLOS_SECRET_KEY`, and account for SQLite's `batch_alter_table` restriction when `PRAGMA foreign_keys=ON` is active on populated databases.
