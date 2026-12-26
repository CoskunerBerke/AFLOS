# BM321 / SENG 321 — Final Jury Live Demo & Architectural Defense Guide

**Project:** AFLOS — Afet Lojistiği ve Yardım Koordinasyon Sistemi (Disaster Logistics & Aid Coordination System)  
**Team:** Team 2 (7 Members)  
**Course:** BM321 / SENG 321 — Software Engineering  
**Deliverable:** Sprint 4 / Final Project Delivery (Weight: 40% of overall grade)  
**Owner:** Kaan Kılınç (`230204047`, `@kaanklnc`) — Product Owner & Frontend Lead  
**GitHub Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Live Deployment:** [https://aflos.vercel.app](https://aflos.vercel.app) (Web Portal) · [https://aflos.vercel.app/docs](https://aflos.vercel.app/docs) (OpenAPI Swagger)

---

## 1. Pre-Demo Preparation Checklist

Perform these checks **15 minutes before** the jury presentation:

1. **Primary Environment (Single-Command Local Docker Stack):**
   ```bash
   docker compose down -v
   docker compose up --build -d
   docker compose ps
   ```
   - Verify **Frontend Portal**: `http://localhost:3000` (top-right badge must show **`Canlı Sunucu Bağlı`**).
   - Verify **Backend Swagger / Health**: `http://localhost:8000/api/v1/health` and `http://localhost:8000/docs`.
   - Verify **PostgreSQL 16 + PostGIS**: `docker compose exec db psql -U aflos -d aflos -c "SELECT PostGIS_Version();"`
2. **Backup Live Environment:** Keep [https://aflos.vercel.app](https://aflos.vercel.app) open in a second browser tab in case of local Docker issues.
3. **Engineering Evidence Tabs Ready:**
   - GitHub Repository & Final Release Tag (`v1.0.0`)
   - GitHub Actions latest green CI/CD pipeline run (lint, unit/integration tests, Playwright E2E, Docker PostGIS smoke test, SonarQube scan)
   - SonarQube Dashboard / Report (`sonar-project.properties` & `docs/quality/`)
   - C4 & UML Architecture Diagrams (`docs/architecture/`)

---

## 2. Seeded Demo Accounts (Exact Credentials)

All seeded accounts share the demo password: **`aflos-demo-2026`** (deterministic UUIDv5 seed from `backend/app/db/seeds.py`).

| Role | Turkish Portal Label | Full Name | Email | Permitted Screens (Strict RBAC) |
|---|---|---|---|---|
| `REPORTER` | Vatandaş | Ayşe Şimşek | `reporter1@aflos.org` | Canlı Harita (KVKK Kilitli), İhtiyaç Bildir |
| `COORDINATOR` | Kriz Koordinatörü | Kaan Kılınç | `coordinator@aflos.org` | Canlı Harita, Koordinatör Masası, Sevkiyat Takibi, Depo Durumu |
| `CARRIER` | Taşıyıcı · Sürücü | Ahmet Yılmaz | `carrier1@aflos.org` | Görevlerim (yalnızca kendi araç/görevleri), Canlı Harita |
| `WAREHOUSE_STAFF` | Depo Sorumlusu | Mirza Akgöz | `warehouse.hatay@aflos.org` | Depo Durumu (`m³` hacim rezervasyon/tahliye), Canlı Harita |
| `FIELD_STAFF` | Saha Görevlisi | Ulaş Balcı | `field.hatay@aflos.org` | Canlı Harita, Sevkiyat Takibi, İhtiyaç Bildir |
| `ADMIN` | Sistem Yöneticisi | Berke Coşkuner | `admin@aflos.org` | Tüm operasyon ekranları + **Denetim Kayıtları** (`ADMIN` özel) |

---

## 3. Live Product Demonstration Flow (10–12 Minutes)

Follow this exact sequence to showcase every user story (`US-01` – `US-11`), RBAC boundary, concurrency guard, and quality gate smoothly without backtracking.

### Scene 1 — Institutional Public Website & Zero-Trust Entry (1 min)
- **URL:** `http://localhost:3000` (unauthenticated state).
- **Show:** Clean corporate website (`Ana Sayfa`, `Hakkımızda`, `İletişim`) and the top-right **`Giriş Yap`** button.
- **Key Point for Jury:** Unauthenticated visitors **cannot** see internal operational maps, aid-request queues, or citizen coordinates. AFLOS is designed for post-disaster logistics coordination, requiring verified accounts to prevent fake reports and protect KVKK privacy.

### Scene 2 — Citizen Registration, Aid Request Intake & 50m Duplicate Clustering (2 min)
- **Action 1 (Citizen Registration):** Click **`Giriş Yap` → `Vatandaş Kaydı`**.
  - First test an invalid T.C. Kimlik No (e.g., `10000000147`) to show immediate algorithmic checksum rejection.
  - Explain clearly: **Zero external MERNİS / Ministry of Interior API calls** — validation runs purely via the offline 11-digit mathematical checksum algorithm (matching our SRS Non-Included Scope).
  - Register a valid citizen (e.g., T.C. `10000000146`) or log in as `reporter1@aflos.org`.
- **Action 2 (Aid Request & Triage):** Open **`İhtiyaç Bildir`**, select **`Acil Tıbbi ve Sağlık`**, set affected people (`6`), toggle **`Yaralı veya Hasta Var`** and **`Bebek Var`**, pick a preset Hatay coordinate (or click **`Haritadan Konum Seçip Bildir`** on the GIS map), and submit.
- **Show:** Generated official tracking code (`AFLOS-TRK-...`), automatic **`Kritik Öncelik`** triage classification, and instant status lookup via the right-hand **`Talep Durumu Sorgula`** panel (showing blurred approximate coordinates only).
- **Bonus:** Submit a second request within 50 meters of an existing same-category request to show automatic spatial duplicate clustering warning.

### Scene 3 — Live PostGIS / Leaflet GIS Map & KVKK Privacy Blur (1.5 min)
- **Action:** Switch to **`Canlı Harita`**.
- **Show:**
  - Real-time GeoJSON layers (`Yardım Talepleri`, `Lojistik Depolar`, `Koordinasyon Bölgeleri`) served from `GET /api/v1/map/layers`.
  - Notice that for `REPORTER` role, **`KVKK Konum Gizliliği`** is enforced and locked ON (exact household coordinates and phone numbers are never exposed).
  - Toggle **`Yalnızca Kritik Talepler`** and category filters to show live re-querying.

### Scene 4 — Crisis Coordinator Verification & Live Dispatch Order (2 min)
- **Action:** Log out and sign in as **Kriz Koordinatörü** (`coordinator@aflos.org`).
- **Show:**
  1. Requests sorted automatically by deterministic triage priority score (Critical red → High orange → Medium amber → Low green).
  2. Click **`Onayla`** on the newly submitted `PENDING` request → transitions to **`Doğrulandı`** (`VERIFIED`).
  3. Click **`Sevk Emri Aç`** on a verified request → centered modal opens immediately.
  4. Point out live Sprint 4 backend dropdowns:
     - **Atanacak Araç ve Sürücü** populated live from `GET /api/v1/vehicles` (showing plate, carrier, capacity `m³`, and availability).
     - **Çıkış Yapılacak Kaynak Depo** showing live occupancy `%`.
     - **Hedef Bölge Varış Zaman Dilimi** populated live from `GET /api/v1/time-slots` (reserving arrival window quota to prevent destination convoy congestion).
  5. Confirm dispatch → request transitions to **`Sevk Edildi`** (`DISPATCHED`) and appears in **`Son Sevk Emirleri`**.

### Scene 5 — Carrier Role Isolation & Plate-Verified Delivery (1.5 min)
- **Action:** Log out and sign in as **Taşıyıcı · Sürücü** (`carrier1@aflos.org` — Ahmet Yılmaz).
- **Show:**
  - Navbar hides `Koordinatör Masası`, `Depo Durumu`, and `Denetim Kayıtları`.
  - **`Görevlerim`** lists **only** Ahmet Yılmaz's assigned missions (strict backend & frontend RBAC ownership filter — never another driver's missions).
  - Click **`Yola Çıktım`** (`ASSIGNED → EN_ROUTE`), then enter/confirm **`Plaka ve Teslimat Doğrulama Kodu`** and click **`Teslim Edildi`** (`DELIVERED`).
  - Emphasize: Delivery proof uses Plate Verification Code (`PLATE_CODE`) strictly aligned with SRS scope (no out-of-scope QR hardware dependency).

### Scene 6 — Warehouse Capacity Mutations, Overflow Protection & `<20%` Stock Alerts (1.5 min)
- **Action:** Log out and sign in as **Depo Sorumlusu** (`warehouse.hatay@aflos.org` — Mirza Akgöz).
- **Show:**
  1. Top **`Kritik Stok Eşiği Altındaki Kalemler`** warning banner powered by `GET /api/v1/inventory/alerts` (`<20%` available stock threshold).
  2. Click **`Hacim Ekle`** on a warehouse → enter `15 m³` → bar & percentage update immediately (`POST /api/v1/warehouses/{id}/capacity/reserve`).
  3. Demonstrate **Overflow Guard:** Click **`Hacim Ekle`** and enter `9999 m³` → backend enforces row-level lock (`SELECT FOR UPDATE`) and rejects with **`HTTP 409 Conflict`** capacity overflow message; warehouse state remains strictly consistent.
  4. Click **`Hacim Boşalt`** (`10 m³`) → capacity cleanly released (`POST /api/v1/warehouses/{id}/capacity/release`).

### Scene 7 — System Administrator Audit Trail (1 min)
- **Action:** Log out and sign in as **Sistem Yöneticisi** (`admin@aflos.org` — Berke Coşkuner).
- **Show:**
  - **`Denetim Kayıtları`** tab appears **exclusively** for `ADMIN` (`GET /api/v1/admin/audit-logs`).
  - Every action just performed live in the demo (Citizen registration, Request review, Dispatch creation, Mission delivery, Warehouse capacity reserve/release) appears chronologically with actor name, role, action badge, entity type, and structured summary tags.
  - Demonstrate filtering by **`İşlem Türü`**, **`Kayıt Türü`**, and sort toggle (**`En Yeni Önce`** / **`En Eski Önce`**).

### Scene 8 — DevOps, Automated E2E Tests & SonarQube Quality Gate (1.5 min)
- **Show in browser / terminal:**
  1. `docker-compose.yml` single-command orchestration (`db` PostGIS 16 + `backend` FastAPI + `frontend` Nginx/React).
  2. GitHub Actions CI/CD workflow (`.github/workflows/ci.yml`) — green runs with backend unit/integration coverage, frontend Vitest coverage (`frontend/coverage/lcov.info`), Playwright E2E, and Docker PostGIS smoke tests.
  3. SonarQube static code analysis results & technical debt report (`sonar-project.properties`, `docs/quality/`).

---

## 4. Team Presentation & Individual Contribution Split (7 Members)

Every team member speaks for **~1.5 minutes** and demonstrates the exact artifacts they authored in GitHub:

| # | Team Member | Role | Speaking Focus & Live Evidence to Present |
|---|---|---|---|
| 1 | **Kaan Kılınç** | Product Owner & Frontend Lead | Project vision, SRS scope alignment & non-included boundaries, live React + TypeScript + Leaflet GIS frontend demo (Scenes 1–7), Vite code-splitting & Vitest UI coverage (`frontend/`). |
| 2 | **Mustafa Çebin** | Scrum Master & Backend Developer | Agile sprint cadence (Sprints 1–4), RACI & risk management, Dispatch/Mission/Warehouse endpoints (`US-04`, `US-05`, `US-10`), Sprint 4 Audit Log, Vehicles & Time-Slots APIs, final submission manifest. |
| 3 | **Ulaş Balcı** | Implementation & Backend Lead | FastAPI layered architecture (`routers → services → ORM`), Citizen Registration (`POST /auth/register`), Request Intake & 50m duplicate clustering (`US-01`), deterministic Triage Engine (`US-02`), GeoJSON Map API (`US-03`), `<20%` Critical Inventory Deficit Alerts (`US-11`). |
| 4 | **Hüseyin Zor** | Lead Software Architect & DB Lead | C4 Context/Container/Component & UML diagrams, PostgreSQL 16 + PostGIS spatial schema (`GiST` indexes), Alembic migration chain & `alembic check` zero-drift verification. |
| 5 | **Mirza Akgöz** | Lead Software Architect & DB Integrity | Database integrity constraints (`CHECK`, `UNIQUE`, foreign keys), deterministic UUIDv5 seed data (`seeds.py`), pessimistic row-level locking (`SELECT FOR UPDATE` in `locks.py`) & deadlock-free lock ordering. |
| 6 | **Onur Şahin** | QA & Test Automation Engineer | Test pyramid strategy: Backend unit & integration tests, Playwright browser E2E suite, coverage thresholds (`>= 50%` enforced gate), and Final Test & Coverage Report. |
| 7 | **Berke Coşkuner** | DevOps & CI/CD Engineer | Multi-stage `Dockerfile`s & single-command `docker-compose.yml`, GitHub Actions CI/CD pipeline, SonarQube static analysis setup (`sonar-project.properties`, `docker-compose.sonar.yml`), live Vercel deployment (`https://aflos.vercel.app`) & `v1.0.0` release. |

---

## 5. Anticipated Jury Questions & Architectural Defense Answers

### Q1. How do you prevent fake or malicious disaster reports without integrating with external government systems (MERNİS / e-Devlet)?
- **Defense:** Per our SRS Non-Included Scope, external government intranet APIs (MERNİS, AFAD private gateways, SMS gateways) are intentionally excluded so the system operates autonomously during disaster infrastructure outages. Instead, AFLOS combines **three layered controls**:
  1. Mandatory authenticated accounts (`REPORTER` registration validates the 11-digit T.C. Kimlik No using the offline mathematical modulo-10 checksum algorithm and stores only a cryptographic SHA-256 hash — never plaintext T.C. IDs).
  2. Spatial **50-meter duplicate clustering** for same-category requests so repeated reports from one building do not flood dispatch queues.
  3. **Human-in-the-loop Coordinator Verification** (`PENDING_VERIFICATION → VERIFIED / REJECTED`): no request can ever trigger a vehicle dispatch before a Crisis Coordinator explicitly approves it.

### Q2. How do you protect citizen personal data (KVKK compliance) on a live disaster map?
- **Defense:**
  - Contact phone numbers are encrypted at rest (`contact_phone_encrypted`) and never serialized in public/list responses (only a boolean `has_contact_phone` flag is exposed).
  - Public tracking (`GET /api/v1/requests/track/{code}`) and citizen map views apply **coordinate quantization / privacy blur** (`privacy_blur=true`, rounding coordinates to ~500 m precision) so exact household addresses cannot be pinpointed by unauthorized users.
  - Strict **Role-Based Access Control (RBAC)** is enforced independently on **both** the FastAPI backend (`require_roles(...)` JWT dependency) and the React frontend (`rbac.ts`), preventing horizontal or vertical privilege escalation.

### Q3. What happens if two warehouse staff members or two coordinators concurrently reserve the last remaining `m³` space or the last time-slot quota?
- **Defense:** Race conditions and overbooking are prevented at the database transaction layer via **pessimistic row-level locking (`SELECT ... FOR UPDATE`)** combined with **optimistic version columns (`version`)** and deterministic lock acquisition ordering (`backend/app/db/locks.py`) to eliminate deadlocks. If an incoming reservation exceeds `max_capacity_m3` or `max_vehicles`, the transaction rolls back cleanly and returns **`HTTP 409 Conflict`** (`CAPACITY_EXCEEDED` / `SLOT_FULL`).

### Q4. Why did you choose a deterministic rule-based Triage Engine instead of a black-box AI/ML model?
- **Defense:** In life-critical disaster logistics, prioritization must be **100% explainable, auditable, fast (<10 ms), and deterministic** even without GPU/cloud connectivity. Every priority score (`1–100`) is transparently computed from aid category base weight (`SEARCH_AND_RESCUE`, `MEDICAL`, `SHELTER`, etc.), affected headcount (capped to prevent manipulation), and vulnerable group flags (injured, infants, elderly, severe weather), with a full rationale recorded in the database.

### Q5. Why does AFLOS support both PostgreSQL/PostGIS and SQLite?
- **Defense:** Production and Docker deployments run **PostgreSQL 16 + PostGIS** with native spatial `GiST` indexes and Alembic migrations (`alembic upgrade head` + `alembic check` verified in CI). Supporting SQLite as a lightweight fallback enables sub-second CI unit tests, instant zero-dependency local developer startup, and serverless demo hosting on Vercel (`https://aflos.vercel.app`) without duplicating business logic.

### Q6. How do you ensure code quality and low technical debt across both Backend and Frontend?
- **Defense:**
  - **Automated CI Gate (`.github/workflows/ci.yml`):** Every pull request runs `ruff` linting, OpenAPI schema validation, `pytest` with coverage enforcement, `tsc --noEmit` strict TypeScript checking, Vitest unit/component tests with `lcov` coverage output, Vite production bundle verification (with vendor chunk splitting keeping all JS chunks `< 250 kB`), Playwright E2E tests, and a live Docker Compose PostGIS smoke test.
  - **SonarQube Static Analysis (`sonar-project.properties`):** Scans both `backend/app` and `frontend/src` using backend `coverage.xml` and frontend `coverage/lcov.info` to track bugs, vulnerabilities, code smells, cognitive complexity, and duplication.

### Q7. How is the application packaged for single-command deployment?
- **Defense:** `docker-compose.yml` orchestrates three isolated containers on an internal bridge network:
  1. `db` (`postgis/postgis:16-3.4`) with persistent volume and `pg_isready` healthcheck.
  2. `backend` (Python 3.12 FastAPI + Uvicorn) waiting on `db` health, running `alembic upgrade head`, seeding deterministic demo data, and exposing `/api/v1/*`.
  3. `frontend` (multi-stage Node 20 build → Nginx Alpine) serving static split bundles on `:3000` and reverse-proxying `/api/*` directly to `backend:8000` to avoid CORS issues.

---

## 6. Emergency Contingency Plan During Live Demo

| Risk Scenario | Immediate Fallback Action |
|---|---|
| Local Docker daemon slow or port `3000`/`8000` busy | Switch immediately to the live single-domain Vercel deployment at [https://aflos.vercel.app](https://aflos.vercel.app) (identical UI & live FastAPI backend). |
| Conference room Wi-Fi drops completely | Local `docker compose up` works 100% offline (except OpenStreetMap tile imagery; markers, zones, warehouses, and full CRUD remain interactive). |
| Backend temporarily restarts mid-demo | Frontend `apiClient.ts` detects unreachable backend automatically and switches seamlessly to **`Yerel Önizleme`** mode without white screens or crashes. |
