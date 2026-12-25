workspace "AFLOS" "Sprint 4 Final Implemented C4 Architecture (v1.0.0 Readiness — Issue #76)" {
    model {
        // 6 RBAC Actors (entities.USER_ROLES)
        reporter = person "Citizen / Reporter (REPORTER)" "Submits geolocated emergency aid requests, tracks status via AFLOS-TRK-* token, views Leaflet GIS map"
        carrier = person "Carrier / Driver (CARRIER)" "Views assigned missions and fleet vehicles, updates mission status and submits handover proofs"
        field = person "Field Staff (FIELD_STAFF)" "Submits field aid requests, inspects dispatches, confirms last-mile delivery handovers"
        warehouseStaff = person "Warehouse Staff (WAREHOUSE_STAFF)" "Monitors regional hubs, reserves/releases/transfers m3 warehouse capacity"
        coordinator = person "Crisis Coordinator (COORDINATOR)" "Triages prioritized requests, creates atomic dispatch orders, manages zones, slots, and warehouses"
        admin = person "System Administrator (ADMIN)" "Full operational oversight and read-only access to redacted append-only audit logs"

        // External Systems (Implemented Integrations)
        tiles = softwareSystem "OpenStreetMap Tile Servers" "Provides WGS-84 raster basemap tiles rendered by Leaflet 1.9" { tags "External" }
        cicd = softwareSystem "GitHub Actions & SonarQube" "5-job CI/CD quality pipeline (pytest, vitest, ruff, Alembic/PostGIS parity, SonarQube static analysis)" { tags "External" }

        // Post-MVP Roadmap External Integrations (NOT implemented in Sprint 4)
        smsgw = softwareSystem "Cellular SMS Gateway [Roadmap]" "Post-v1.0 roadmap: SMS fallback intake (SRS FR-105) — not implemented" { tags "Roadmap" }
        roads = softwareSystem "Road Hazard & Telemetry Feeds [Roadmap]" "Post-v1.0 roadmap: damaged-road routing & GPS telemetry (SRS FR-303/305/402) — not implemented" { tags "Roadmap" }

        aflos = softwareSystem "AFLOS" "Disaster Logistics & Aid Coordination Platform (FastAPI + React 19/Leaflet + PostgreSQL 16/PostGIS 3.4)" {
            edge = container "NGINX / Vercel Edge" "Serves static React SPA bundle and proxies /api/* (NGINX Alpine in Docker Compose; vercel.json rewrites in cloud)" "NGINX Alpine / Vercel Edge"
            web = container "Web SPA Frontend" "Tabbed RBAC UI (LeafletGisMap, CitizenRequestForm, CoordinatorPanel, CarrierMissionPanel, WarehouseSummary) with live/demo fallback" "React 19, TypeScript 5.7, Vite 6.2, Tailwind CSS 4, Leaflet 1.9"
            api = container "FastAPI REST API" "Modular monolith: 8 API v1 routers (22 domain endpoints) + /api/v1/health (23 /api/v1 total), 6 domain services, HS256 JWT + X-API-Key RBAC, SQLAlchemy 2.0 + Alembic" "Python 3.11, FastAPI, Pydantic v2, Uvicorn" {
                // Core Infrastructure & Security
                appCore = component "FastAPI App & Unified Error Layer" "create_app(), lifespan lazy init/seeding, CORS, standardized {code, detail} exception handlers, /healthz" "backend/app/main.py, api/errors.py"
                security = component "Security & RBAC Module" "Stdlib HS256 JWT (hmac/hashlib), X-API-Key demo auth, 6-role require_roles() & ownership guards" "backend/app/core/security.py, api/deps.py"

                // 8 API v1 Routers
                authRouter = component "Auth Router" "POST /api/v1/auth/token, GET /api/v1/auth/me" "backend/app/api/v1/endpoints/auth.py"
                requestsRouter = component "Requests & Triage Router" "POST/GET /api/v1/requests, PATCH /{id}/review, GET /track/{code}, GET /{id} + Idempotency-Key" "backend/app/api/v1/endpoints/requests.py"
                mapRouter = component "GIS Map Layers Router" "GET /api/v1/map/layers returning RFC 7946 GeoJSON FeatureCollection with KVKK privacy_blur" "backend/app/api/v1/endpoints/map_layers.py"
                dispatchRouter = component "Dispatch & Missions Router" "POST/GET /api/v1/dispatch, GET /dispatch/{id}, PATCH /missions/{id}/status" "backend/app/api/v1/endpoints/dispatch.py"
                warehousesRouter = component "Warehouses Capacity Router" "GET /warehouses, GET /{id}/capacity, POST reserve/release/transfer" "backend/app/api/v1/endpoints/warehouses.py"
                vehiclesRouter = component "Fleet Vehicles Router" "GET /api/v1/vehicles, GET /{vehicle_id} with live mission availability" "backend/app/api/v1/endpoints/vehicles.py"
                slotsRouter = component "Zone Time-Slots Router" "GET /api/v1/time-slots, GET /{slot_id} chronological arrival quota windows" "backend/app/api/v1/endpoints/time_slots.py"
                adminRouter = component "Admin Audit Router" "GET /api/v1/admin/audit-logs (ADMIN-only, paginated, PII-redacted, no-store)" "backend/app/api/v1/endpoints/admin.py"

                // 6 Domain Services
                triageSvc = component "TriageService" "Deterministic 0-100 priority / 1.0-10.0 urgency scoring + 50m/6h Haversine duplicate detection" "backend/app/services/triage.py"
                dispatchSvc = component "DispatchService" "Atomic US-04 dispatch orchestration & US-05 status settlement + HandoverProof persistence" "backend/app/services/dispatch_service.py"
                warehouseSvc = component "WarehouseCapacityService" "Warehouse m3 capacity snapshots, atomic reserve/release/transfer orchestration" "backend/app/services/warehouse_capacity_service.py"
                vehicleSvc = component "VehicleService" "Fleet availability projection from active shipments & CARRIER ownership filter" "backend/app/services/vehicle_service.py"
                slotSvc = component "TimeSlotService" "Chronological zone arrival window queries & quota calculation" "backend/app/services/time_slot_service.py"
                auditSvc = component "AuditService" "Paginated read-only audit queries & recursive sensitive-key payload redaction" "backend/app/services/audit_service.py"

                // DB Concurrency, Integrity, Models & Migrations
                dbLocks = component "DB Lock & Concurrency Layer" "WarehouseCapacityLockService, StockReservationLockService, TimeSlotLockService, AidNeedLockService (FOR UPDATE + CAS + ascending UUID sort)" "backend/app/db/locks.py"
                dbIntegrity = component "ORM Models & Integrity Guards" "16 SQLAlchemy 2.0 entities (GUID/JSONType), AuditEntry immutability & 6-state/7-state FSM listeners, UUIDv5 seeder" "backend/app/models/{base,entities}.py, db/{integrity,session,seeds}.py"
                alembicLayer = component "Alembic Migration Governance" "Revision 0001 DDL, PostGIS SRID 4326 GiST indexes, PL/pgSQL triggers, search_path & include_object parity" "backend/alembic/env.py, versions/0001_initial_aflos_schema.py"
            }
            db = container "PostgreSQL 16 + PostGIS 3.4" "16 relational tables, 21 FKs, 26 B-Tree + 3 SRID 4326 GiST spatial indexes, 3 triggers & 5 PL/pgSQL functions" "postgis/postgis:16-3.4-alpine" { tags "Database" }
            sqliteFallback = container "SQLite Hermetic Store" "Zero-config local/CI test & Render/Vercel fallback via GUID(CHAR(36))/JSONType + PRAGMA foreign_keys=ON & WAL" "SQLite 3 (Dev / CI / Fallback)" { tags "DatabaseFallback" }
            pwaQueue = container "PWA Offline IndexedDB Queue [Roadmap]" "Post-v1.0 roadmap: Service Worker + IndexedDB client offline replay (SRS FR-405) — not implemented" "Browser PWA [Roadmap]" { tags "Roadmap" }
        }

        // Level 1 Relationships
        reporter -> aflos "Submits aid requests, tracks AFLOS-TRK-* status, views map" "HTTPS"
        carrier -> aflos "Inspects assigned missions & updates delivery status" "HTTPS"
        field -> aflos "Submits field requests & verifies last-mile handovers" "HTTPS"
        warehouseStaff -> aflos "Monitors hubs & reserves/releases/transfers m3 capacity" "HTTPS"
        coordinator -> aflos "Triages requests, dispatches fleet & manages zones/warehouses" "HTTPS"
        admin -> aflos "Audits append-only operational trail & oversees platform" "HTTPS"
        aflos -> tiles "Loads WGS-84 raster basemap tiles" "HTTPS"
        cicd -> aflos "Builds, tests, scans & validates Alembic/PostGIS parity" "GitHub Actions / Docker"
        aflos -> smsgw "SMS fallback intake (post-v1.0 roadmap)" "TBD"
        aflos -> roads "Road hazard / telemetry feeds (post-v1.0 roadmap)" "TBD"

        // Level 2 Relationships
        reporter -> edge "Uses web portal" "HTTPS"
        carrier -> edge "Uses carrier mission panel" "HTTPS"
        field -> edge "Uses field & handover workflows" "HTTPS"
        warehouseStaff -> edge "Uses warehouse capacity console" "HTTPS"
        coordinator -> edge "Uses crisis coordination console" "HTTPS"
        admin -> edge "Uses admin audit & operational tools" "HTTPS"
        edge -> web "Serves compiled React SPA assets" "HTTPS"
        web -> edge "Calls REST /api/v1/* with Bearer JWT" "HTTPS/JSON"
        edge -> api "Proxies /api/*, /docs, /healthz" "HTTP/JSON"
        web -> tiles "Fetches OpenStreetMap raster tiles" "HTTPS"
        api -> db "Executes ACID SQL, FOR UPDATE locks, PostGIS GiST queries & Alembic migrations" "psycopg2 / TCP 5432"
        api -> sqliteFallback "Hermetic pytest CI & SQLite fallback when DATABASE_URL is unset" "SQLAlchemy 2.0"
        web -> pwaQueue "Client-side offline command buffering (post-v1.0 roadmap)" "IndexedDB [Roadmap]"
        pwaQueue -> api "Idempotent replay using Idempotency-Key (post-v1.0 roadmap)" "HTTPS [Roadmap]"

        // Level 3 Relationships
        edge -> appCore "Forwards /api/v1/* HTTP JSON requests" "HTTP"
        appCore -> authRouter "Mounts /api/v1/auth"
        appCore -> requestsRouter "Mounts /api/v1/requests"
        appCore -> mapRouter "Mounts /api/v1/map"
        appCore -> dispatchRouter "Mounts /api/v1/dispatch & /missions"
        appCore -> warehousesRouter "Mounts /api/v1/warehouses"
        appCore -> vehiclesRouter "Mounts /api/v1/vehicles"
        appCore -> slotsRouter "Mounts /api/v1/time-slots"
        appCore -> adminRouter "Mounts /api/v1/admin"

        authRouter -> security "Authenticates user & signs HS256 JWT"
        requestsRouter -> security "Optional coordinator check on PATCH /review"
        dispatchRouter -> security "Enforces role & CARRIER ownership"
        warehousesRouter -> security "Enforces WAREHOUSE_STAFF/COORDINATOR/ADMIN"
        vehiclesRouter -> security "Enforces fleet read roles & CARRIER scope"
        slotsRouter -> security "Enforces slot read roles"
        adminRouter -> security "Enforces ADMIN-only audit access"

        requestsRouter -> triageSvc "Calculates 0-100 triage & 50m/6h duplicates"
        mapRouter -> triageSvc "Maps priority bands & fallback triage"
        dispatchRouter -> dispatchSvc "Delegates US-04 creation & US-05 settlement"
        warehousesRouter -> warehouseSvc "Delegates m3 reserve/release/transfer"
        vehiclesRouter -> vehicleSvc "Queries fleet & active mission availability"
        slotsRouter -> slotSvc "Queries chronological arrival windows"
        adminRouter -> auditSvc "Queries paginated & redacted audit trail"

        dispatchSvc -> dbLocks "Books TimeSlot, reserves AidNeed & StockItem atomically"
        warehouseSvc -> dbLocks "Reserves, releases & transfers m3 capacity deadlock-free"
        triageSvc -> dbIntegrity "Persists TriageScore & scans AidRequest"
        requestsRouter -> dbIntegrity "Persists AidRequest, Lines, AuditEntry & IdempotencyRecord"
        mapRouter -> dbIntegrity "Reads AidRequest, Warehouse & AidZone"
        vehicleSvc -> dbIntegrity "Reads Vehicle & active Shipment occupancy"
        slotSvc -> dbIntegrity "Reads TimeSlot & AidZone"
        auditSvc -> dbIntegrity "Reads append-only AuditEntry & UserAccount"
        dbLocks -> dbIntegrity "Executes FOR UPDATE + version CAS updates & audit writes"
        alembicLayer -> dbIntegrity "Reflects Base.metadata (16 ORM models)"
        dbIntegrity -> db "SQLAlchemy 2.0 ORM & ACID transactions"
        alembicLayer -> db "alembic upgrade head / alembic check + PostGIS GiST & triggers"
    }

    views {
        systemContext aflos "SystemContext" "AFLOS Sprint 4 Final System Context" {
            include *
            autoLayout lr
        }
        container aflos "Containers" "AFLOS Sprint 4 Final Container Architecture" {
            include *
            autoLayout lr
        }
        component api "APIComponents" "AFLOS FastAPI Backend Component Architecture" {
            include *
            autoLayout tb
        }
        styles {
            element "Person" { shape person background #08427b color #ffffff }
            element "Software System" { background #1168bd color #ffffff }
            element "Container" { background #2563eb color #ffffff }
            element "Component" { background #3b82f6 color #ffffff }
            element "Database" { shape cylinder background #15803d color #ffffff }
            element "DatabaseFallback" { shape cylinder background #0f766e color #ffffff }
            element "External" { background #475569 color #ffffff }
            element "Roadmap" { background #fef3c7 color #78350f border dashed }
        }
    }
}
