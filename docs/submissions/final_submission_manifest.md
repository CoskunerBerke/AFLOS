# BM 321 / SENG 321 - Sprint 4 / Final Project Submission Manifest

**Project:** AFLOS - Disaster Logistics & Aid Coordination System  
**Team:** Team 2 (7 Members)  
**Course:** BM 321 / SENG 321 - Software Engineering  
**Deliverable:** Sprint 4 - Final Semester Project Submission (Weight: **40%** of overall grade)  
**Submission Date:** December 26, 2026 (Deadline: **December 27, 2026, 23:59**)  
**GitHub Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Final Release Tag:** [`v1.0.0`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v1.0.0) *(Prior Releases: [`v0.1.0-sprint1`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.1.0-sprint1), [`v0.2.0-sprint2`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.2.0-sprint2), [`v0.3.0-mvp`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.3.0-mvp))*  
**Deployed System (Live Web Portal & Swagger API):** [https://aflos.vercel.app](https://aflos.vercel.app) ([`/docs`](https://aflos.vercel.app/docs), [`/healthz`](https://aflos.vercel.app/healthz))  
**Live SonarCloud Dashboard:** [https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main](https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main)

---

## 1. Team Members, Official Roles & Sprint 4 / Final Responsibilities

| # | Name | Student ID | Official BM 321 Role (Sprint 4 Focus) | GitHub | Key Sprint 4 Deliverables | Issues / PRs / Branches |
|---|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | Product Owner & Requirements Engineer *(Frontend Lead & PO)* | [`@kaanklnc`](https://github.com/kaanklnc) | Live Citizen Registration, Warehouse `m³` reserve/release UI & `<20%` alerts, ADMIN `AuditLogPanel.tsx`, live vehicles/time-slots dropdowns, Frontend SonarQube cleanup, Vite chunking (`<250 kB`), 28 Vitest tests, Jury Demo Guide | [Issue #72](https://github.com/CoskunerBerke/AFLOS/issues/72) / [PR #84](https://github.com/CoskunerBerke/AFLOS/pull/84) *(merged)* |
| 2 | **Mustafa Çebin** | 230201024 | Scrum Master & Agile Process Coach *(Cross-Role Backend Dev & SM)* | [`@Noct-0`](https://github.com/Noct-0) | `GET /api/v1/admin/audit-logs` (`US-10`), `GET /api/v1/vehicles` (+ `/{vehicle_id}`), `GET /api/v1/time-slots` (+ `/{slot_id}`), 23 API/RBAC tests; Sprint 4 RACI, ceremonies (`Dec 20`), impediment log, final retrospective, updated `CONTRIBUTIONS.md` & this manifest | [Issue #74](https://github.com/CoskunerBerke/AFLOS/issues/74) / [PR #77](https://github.com/CoskunerBerke/AFLOS/pull/77), [Issue #75](https://github.com/CoskunerBerke/AFLOS/issues/75) / [PR #83](https://github.com/CoskunerBerke/AFLOS/pull/83) *(merged)* |
| 3 | **Ulaş Balcı** | 260201301 | Implementation & Integration Engineer *(Backend Lead)* | [`@ulasbalci0653`](https://github.com/ulasbalci0653) | `POST /api/v1/auth/register` (T.C. check, HMAC-SHA256, PBKDF2-SHA256, migration `0002`), `GET /api/v1/inventory/alerts` (`US-11` `<20%`), `GET /api/v1/dashboard/summary`, backend SonarQube cleanup | [Issue #73](https://github.com/CoskunerBerke/AFLOS/issues/73) / [PR #85](https://github.com/CoskunerBerke/AFLOS/pull/85) *(merged)* |
| 4 | **Hüseyin Zor** | 230204042 | Lead Software Architect & Technical Lead *(DB Lead)* | [`@kurdoglu25`](https://github.com/kurdoglu25) | Zero-drift Alembic/PostGIS parity (`alembic check`), Sprint 4 migration tests, aligned C4/UML docs, SQL DDL & 9 SVGs, `final_architecture_defense.md`, CI NGINX `:3000` wait fix (`d0d60f1`) | [Issue #76](https://github.com/CoskunerBerke/AFLOS/issues/76) / [PR #79](https://github.com/CoskunerBerke/AFLOS/pull/79) *(merged)*; Review: [PR #80](https://github.com/CoskunerBerke/AFLOS/pull/80) (Approved) |
| 5 | **Mirza Akgöz** | 230201005 | Lead Software Architect & Technical Lead *(SonarQube & DB)* | [`@akgozmirza`](https://github.com/akgozmirza) | `sonarqube_technical_debt_report.md` + 5 before/after screenshots, `locks.py` (`92 -> 56`, `100%` cov) & `integrity.py` (`11 -> 8`) refactor, 19 lock-retry tests | [Issue #70](https://github.com/CoskunerBerke/AFLOS/issues/70) / [PR #80](https://github.com/CoskunerBerke/AFLOS/pull/80) *(merged)*; Review: [PR #79](https://github.com/CoskunerBerke/AFLOS/pull/79) (Approved) |
| 6 | **Onur Şahin** | 230201030 | Quality Assurance & Test Automation Engineer *(E2E Lead)* | [`@clickOMorphism`](https://github.com/clickOMorphism) | Playwright browser E2E suite (`frontend/e2e/test_aflos_browser_flow.py`: Login -> Aid Request -> GIS -> Dispatch -> Delivery -> RBAC Denial; `2/2` passed) & final QA report (`docs/testing/final_integration_and_e2e_report.md`) | [Issue #71](https://github.com/CoskunerBerke/AFLOS/issues/71) / [PR #81](https://github.com/CoskunerBerke/AFLOS/pull/81), [PR #86](https://github.com/CoskunerBerke/AFLOS/pull/86) *(merged)* |
| 7 | **Berke Coşkuner** | 230201062 | DevOps & CI/CD Infrastructure Engineer *(SonarQube & Release Lead)* | [`@CoskunerBerke`](https://github.com/CoskunerBerke) | `sonar-project.properties`, `docker-compose.sonar.yml`, CI `sonarqube-scan` (`@v9`) + `e2e-tests` Playwright job + Node 24 actions, `frontend` healthcheck, branch protection (`main` & `develop`), `aflos.vercel.app` verification, `v1.0.0` release | [Issue #69](https://github.com/CoskunerBerke/AFLOS/issues/69) / [PR #78](https://github.com/CoskunerBerke/AFLOS/pull/78), [PR #82](https://github.com/CoskunerBerke/AFLOS/pull/82) *(merged)*; Reviews: [PR #77](https://github.com/CoskunerBerke/AFLOS/pull/77), [PR #83](https://github.com/CoskunerBerke/AFLOS/pull/83)–[PR #86](https://github.com/CoskunerBerke/AFLOS/pull/86) (Approved) |

---

## 2. Required BM 321 Final Deliverables & Verifiable Links

### 2.1 Working Software Product & Single-Command Docker Stack
- **Single-Command Docker Compose Stack:** [`docker-compose.yml`](../../docker-compose.yml) (PostgreSQL 16 + PostGIS 3.4, FastAPI backend on `:8000`, React + Nginx frontend on `:3000` with container healthcheck added in `PR #82`).
- **Live Deployed System:** [https://aflos.vercel.app](https://aflos.vercel.app) (Web Portal & `/api/*`), [`/docs`](https://aflos.vercel.app/docs) (Interactive OpenAPI Swagger), [`/healthz`](https://aflos.vercel.app/healthz).
- **Backend Source (`backend/app/`):** FastAPI Modular Monolith - **25 domain endpoints** + health on `main` (covering `US-01`-`US-05`, `US-10` warehouse capacity & `admin/audit-logs`, `US-11` `inventory/alerts`, `auth/register` with T.C. validation, `dashboard/summary`, `vehicles`, `time-slots`, JWT/API-Key RBAC, GeoJSON map layers).
- **Database Migrations & Concurrency Layer:** [`backend/alembic/`](../../backend/alembic/) (revisions `0001` & `0002`), [`backend/app/db/locks.py`](../../backend/app/db/locks.py), [`backend/app/db/integrity.py`](../../backend/app/db/integrity.py), [`backend/app/db/seeds.py`](../../backend/app/db/seeds.py).
- **Frontend Source (`frontend/src/`):** React 19 + TypeScript + Vite + Leaflet GIS SPA with 6 RBAC portals, live Sprint 4 API bindings, `WarehouseSummary.tsx` capacity/alert controls, and ADMIN `AuditLogPanel.tsx`.

### 2.2 Automated CI/CD Pipeline (GitHub Actions)
- **Workflow File:** [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) - **6 automated jobs** executed on pushes and pull requests (upgraded to Node 24 actions & `SonarSource/sonarqube-scan-action@v9` in `PR #82`):
  1. `Sprint 1 & Sprint 2 Deliverable, Architecture & OpenAPI Validation` (`tools/validate_openapi.py`)
  2. `Backend Lint, Unit Tests & Coverage` (`ruff`, `pytest --cov=app --cov-fail-under=50`, uploads `backend-test-and-coverage-reports`)
  3. `Frontend Typecheck, Unit Tests & Build` (`tsc --noEmit`, `vitest run --coverage`, uploads `frontend-coverage-report`, `vite build`)
  4. `Playwright E2E Workflow Tests` (`e2e-tests` running `frontend/e2e` with Chromium, uploads `playwright-e2e-test-report`)
  5. `SonarQube Static Analysis` (`SonarSource/sonarqube-scan-action@v9` consuming backend XML & frontend LCOV coverage when `SONAR_TOKEN` is configured)
  6. `Docker Compose Build & Smoke Test` (`docker compose config -q`, `docker compose -f docker-compose.sonar.yml config -q`, `docker compose up -d --build`, `docker compose ps`, bounded `:8000` & `:3000` HTTP readiness checks, `alembic current`, `alembic check`, `SELECT PostGIS_Version()`)
- **Passing CI Evidence:**
  - `main` post-`PR #82`: [Actions Run #162](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851790010) - **6/6 jobs passed**
  - `main` combined Sprint 4 merge (`PR #83`–`PR #86`, commit `8a8071a`): [Actions Run #173](https://github.com/CoskunerBerke/AFLOS/actions/runs/51937457668) - **6/6 jobs passed** (126 backend tests, 28 frontend tests, 2 Playwright E2E tests, Docker Compose + Alembic `0002` + PostGIS)

### 2.3 Automated Unit, Integration & End-to-End (E2E) Test Reports
- **Backend Automated Tests (`backend/tests/`):**
  - Combined `main` suite: **126 passed, 1 skipped** (live PostgreSQL-only test executes in Docker CI), **95.50% statement coverage** (exceeding the `>= 50%` BM 321 gate; includes `test_sprint4_audit_vehicles_slots.py`, `test_sprint4_auth_inventory_dashboard.py`, `test_lock_retry_paths.py`, and `test_alembic_migrations.py`).
- **Frontend Automated Tests (`frontend/src/__tests__/`):**
  - Combined `main` suite: **30 passed across 4 test files** (`triage.test.ts`, `rbac.test.ts`, `apiClient.test.ts`, `components.test.tsx`).
- **Playwright Browser E2E Suite (`frontend/e2e/`):**
  - [`frontend/e2e/test_aflos_browser_flow.py`](../../frontend/e2e/test_aflos_browser_flow.py) (merged via [PR #81](https://github.com/CoskunerBerke/AFLOS/pull/81), automated in CI via [PR #82](https://github.com/CoskunerBerke/AFLOS/pull/82)): **2 E2E tests passed, 0 failed** in CI (Login -> Aid Request -> GIS Map -> Coordinator Approval & Dispatch -> Carrier Delivery -> Invalid Login & RBAC Denial).
- **Test Reports:**
  - Sprint 4 Integration & E2E Report: [`docs/testing/final_integration_and_e2e_report.md`](../testing/final_integration_and_e2e_report.md) (merged via [PR #86](https://github.com/CoskunerBerke/AFLOS/pull/86))
  - Sprint 3 Baseline Report: [`docs/testing/sprint3_test_and_coverage_report.md`](../testing/sprint3_test_and_coverage_report.md)

### 2.4 SonarQube Static Code Analysis & Technical Debt Report
- **Configuration & Local Stack:** [`sonar-project.properties`](../../sonar-project.properties), [`docker-compose.sonar.yml`](../../docker-compose.sonar.yml)
- **Live SonarCloud Dashboard:** [CoskunerBerke_AFLOS (`main`)](https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main)
- **Technical Debt Report & Screenshots:** [`docs/quality/sonarqube_technical_debt_report.md`](../quality/sonarqube_technical_debt_report.md) & `docs/quality/screenshots/` (5 before/after screenshots)
- **Verified Baseline, Refactor & Post-Merge Metrics (`main`):**

| Metric | Baseline (`41558da`) | Post-Refactor (`PR #80`) | Combined Sprint 4 (`main`) |
|---|---:|---:|---:|
| Overall Coverage | 52.0% | 52.4% | **82.0%+** (`backend/app` 95.5%, `frontend/src` 76%+) |
| Bugs (Reliability) | 1 (C) | 1 (C) | 1 (C) |
| Vulnerabilities (Security) | 3 (C) | 3 (C) | **1** (`backend/app`: 0) |
| Security Hotspots | 0 | 0 | **0** |
| Code Smells (Maintainability) | 25 (A) | 25 (A) | 25 (**A**) |
| Duplicated Lines | **0.0%** | **0.0%** | **0.0%** |
| Technical Debt (`sqale_index`) | 125 min | 125 min | 140 min (rating **A**) |
| `backend/app/db/locks.py` Complexity / Coverage | 92 / 80.8% | **56 (-39%) / 100%** | **56 / 100%** |
| `backend/app/db/integrity.py` Complexity | 11 | **8** | **8** |

*(Notes: Detailed before/after refactor evidence and screenshots are documented in [`docs/quality/sonarqube_technical_debt_report.md`](../quality/sonarqube_technical_debt_report.md).)*

### 2.5 Architecture Diagrams, Technical Docs & Jury Defense Materials
- **Final Architecture Defense Dossier (Jury Q&A):** [`docs/architecture/final_architecture_defense.md`](../architecture/final_architecture_defense.md)
- **C4 Model & UML Diagrams (Aligned with Sprint 4 Code):** [`docs/architecture/c4_model.md`](../architecture/c4_model.md), [`docs/architecture/uml_diagrams.md`](../architecture/uml_diagrams.md), [`docs/architecture/uml_schema_proposal.sql`](../architecture/uml_schema_proposal.sql), [`docs/architecture/diagrams/`](../architecture/diagrams/) (9 updated SVGs + sources)
- **DB Concurrency & Integrity Specification:** [`docs/architecture/db_integrity_and_concurrency.md`](../architecture/db_integrity_and_concurrency.md)
- **OpenAPI 3.1.0 Contract:** [`api/openapi.yaml`](../../api/openapi.yaml)
- **Requirements, NFR & UI/UX Specs (Sprints 1-2):** [`docs/requirements/`](../requirements/), [`docs/quality/nfr_quality_measures.md`](../quality/nfr_quality_measures.md), [`docs/ui_ux/figma_prototype.md`](../ui_ux/figma_prototype.md)
- **Jury Live Demo & Defense Guide:** [`docs/submissions/final_demo_and_defense_guide.md`](final_demo_and_defense_guide.md) (merged via [PR #84](https://github.com/CoskunerBerke/AFLOS/pull/84))

### 2.6 Agile Governance, Issues & Contribution Traceability
- **Sprint 4 RACI Matrix:** [`docs/agile/raci_matrix_sprint4.md`](../agile/raci_matrix_sprint4.md)
- **Sprint 4 Ceremonies (`Dec 20` Kickoff & Stand-up):** [`docs/agile/sprint4_ceremonies.md`](../agile/sprint4_ceremonies.md)
- **Sprint 4 Impediment Log:** [`docs/agile/sprint4_impediment_log.md`](../agile/sprint4_impediment_log.md)
- **Final Project Retrospective (Sprints 1-4):** [`docs/agile/sprint4_retrospective.md`](../agile/sprint4_retrospective.md)
- **Full-Semester Individual Contributions (Sprints 1-4):** [`CONTRIBUTIONS.md`](../../CONTRIBUTIONS.md)
- **Milestone #4 Issues (`#69`-`#76`):** [AFLOS Milestone #4](https://github.com/CoskunerBerke/AFLOS/milestone/4)

---

## 3. Execution Instructions (Docker, Tests, E2E & Local SonarQube)

```bash
# 1. Launch complete AFLOS stack with a single command (PostgreSQL 16/PostGIS + FastAPI + React/Nginx)
docker compose up --build
# Frontend Web Portal: http://localhost:3000
# Backend Swagger UI:  http://localhost:8000/docs
# Health Check:        http://localhost:8000/healthz

# 2. Verify Alembic migration parity & PostGIS extension inside running stack
docker compose exec backend alembic current
docker compose exec backend alembic check
docker compose exec db psql -U aflos -d aflos -c "SELECT PostGIS_Version();"

# 3. Run backend automated test suite with >= 50% coverage gate
cd backend && pytest --cov=app --cov-fail-under=50

# 4. Run frontend typecheck, unit tests with coverage, and production build
cd frontend && npm ci && npm run lint && npx vitest run --coverage && npm run build

# 5. Run Playwright browser E2E tests (see frontend/e2e/requirements.txt)
pip install -r frontend/e2e/requirements.txt && playwright install chromium
pytest frontend/e2e/

# 6. Optional: Run local SonarQube Community Server (port 9000)
docker compose -f docker-compose.sonar.yml up -d
```

---

## 4. Final Release Sign-Off Checklist (December 26, 2026)

- [x] Core Sprint 4 backend endpoints (`PR #77`), SonarQube CI (`PR #78`), zero-drift C4/UML & architecture defense (`PR #79`), technical debt report & DB lock refactor (`PR #80`), Playwright E2E suite (`PR #81`), and 6-job Node 24 CI upgrade with `e2e-tests` & `frontend` healthcheck (`PR #82`) merged.
- [x] Merged `feature/sprint4-backend-core` (`#73` - `@ulasbalci0653`) via [PR #85](https://github.com/CoskunerBerke/AFLOS/pull/85) (`d9f6110`) with Alembic `0002` migration and PostGIS parity verified in CI.
- [x] Merged `feature/issue72-sprint4-frontend-po` (`#72` - `@kaanklnc`) via [PR #84](https://github.com/CoskunerBerke/AFLOS/pull/84) (`f3f5772`) with live UI integrations, 28+ Vitest tests, and jury demo guide.
- [x] Merged [`docs/testing/final_integration_and_e2e_report.md`](../testing/final_integration_and_e2e_report.md) (`#71` - `@clickOMorphism`) via [PR #86](https://github.com/CoskunerBerke/AFLOS/pull/86) (`99ad01f`).
- [x] Merged Sprint 4 RACI, ceremonies, retrospective, `CONTRIBUTIONS.md`, and this manifest (`#75` - `@Noct-0`) via [PR #83](https://github.com/CoskunerBerke/AFLOS/pull/83) (`376e141`).
- [x] Enabled branch protection on `main` and `develop`, synced `develop` -> `main`, verified 6/6 CI jobs, Docker Compose + PostGIS, live `https://aflos.vercel.app` (10/10 endpoints `HTTP 200`), and prepared official **`v1.0.0`** GitHub Release (`#69` - `@CoskunerBerke`).

---
*Compiled by: Mustafa Çebin (230201024) - Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
