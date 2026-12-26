# BM 321 / SENG 321 - Sprint 4 / Final Project Submission Manifest

**Project:** AFLOS - Disaster Logistics & Aid Coordination System  
**Team:** Team 2 (7 Members)  
**Course:** BM 321 / SENG 321 - Software Engineering  
**Deliverable:** Sprint 4 - Final Semester Project Submission (Weight: **40%** of overall grade)  
**Submission Date:** December 26, 2026 (Deadline: **December 27, 2026, 23:59**)  
**GitHub Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Target Final Release Tag:** `v1.0.0` *(Prior Releases: [`v0.1.0-sprint1`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.1.0-sprint1), [`v0.2.0-sprint2`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.2.0-sprint2), [`v0.3.0-mvp`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.3.0-mvp))*  
**Deployed System (Live Web Portal & Swagger API):** [https://aflos.vercel.app](https://aflos.vercel.app) ([`/docs`](https://aflos.vercel.app/docs), [`/healthz`](https://aflos.vercel.app/healthz))  
**Live SonarCloud Dashboard:** [https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main](https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main)

---

## 1. Team Members, Official Roles & Sprint 4 / Final Responsibilities

| # | Name | Student ID | Official BM 321 Role (Sprint 4 Focus) | GitHub | Key Sprint 4 Deliverables | Issues / PRs / Branches |
|---|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | Product Owner & Requirements Engineer *(Frontend Lead & PO)* | [`@kaanklnc`](https://github.com/kaanklnc) | Live Citizen Registration, Warehouse `m³` reserve/release UI & `<20%` alerts, ADMIN `AuditLogPanel.tsx`, live vehicles/time-slots dropdowns, Frontend SonarQube cleanup, Vite chunking (`<250 kB`), 28 Vitest tests (`77.91%` cov), Jury Demo Guide | [Issue #72](https://github.com/CoskunerBerke/AFLOS/issues/72) - ready on branch `feature/issue72-sprint4-frontend-po` (`7ebc962`, [CI Run #149](https://github.com/CoskunerBerke/AFLOS/actions/runs/51830942431)) |
| 2 | **Mustafa Çebin** | 230201024 | Scrum Master & Agile Process Coach *(Cross-Role Backend Dev & SM)* | [`@Noct-0`](https://github.com/Noct-0) | `GET /api/v1/admin/audit-logs` (`US-10`), `GET /api/v1/vehicles` (+ `/{vehicle_id}`), `GET /api/v1/time-slots` (+ `/{slot_id}`), 23 API/RBAC tests; Sprint 4 RACI, ceremonies (`Dec 20`), impediment log, final retrospective, updated `CONTRIBUTIONS.md` & this manifest | [Issue #74](https://github.com/CoskunerBerke/AFLOS/issues/74) / [PR #77](https://github.com/CoskunerBerke/AFLOS/pull/77) *(merged)*; [Issue #75](https://github.com/CoskunerBerke/AFLOS/issues/75) *(in progress - Sprint 4 governance & manifest)* |
| 3 | **Ulaş Balcı** | 260201301 | Implementation & Integration Engineer *(Backend Lead)* | [`@ulasbalci0653`](https://github.com/ulasbalci0653) | `POST /api/v1/auth/register` (T.C. check, HMAC-SHA256, PBKDF2-SHA256, migration `0002`), `GET /api/v1/inventory/alerts` (`US-11` `<20%`), `GET /api/v1/dashboard/summary`, backend SonarQube hygiene | [Issue #73](https://github.com/CoskunerBerke/AFLOS/issues/73) - ready on branch `feature/sprint4-backend-core` (`e02247a`, awaiting `develop` sync & PR merge) |
| 4 | **Hüseyin Zor** | 230204042 | Lead Software Architect & Technical Lead *(DB Lead)* | [`@kurdoglu25`](https://github.com/kurdoglu25) | Zero-drift Alembic/PostGIS parity (`alembic check`), Sprint 4 migration tests, aligned C4/UML docs, SQL DDL & 9 SVGs, `final_architecture_defense.md`, CI NGINX `:3000` wait fix (`d0d60f1`) | [Issue #76](https://github.com/CoskunerBerke/AFLOS/issues/76) / [PR #79](https://github.com/CoskunerBerke/AFLOS/pull/79) *(merged)*; Review: [PR #80](https://github.com/CoskunerBerke/AFLOS/pull/80) (Approved) |
| 5 | **Mirza Akgöz** | 230201005 | Lead Software Architect & Technical Lead *(SonarQube & DB)* | [`@akgozmirza`](https://github.com/akgozmirza) | `sonarqube_technical_debt_report.md` + 5 before/after screenshots, `locks.py` (`92 -> 56`, `100%` cov) & `integrity.py` (`11 -> 8`) refactor, 19 lock-retry tests | [Issue #70](https://github.com/CoskunerBerke/AFLOS/issues/70) / [PR #80](https://github.com/CoskunerBerke/AFLOS/pull/80) *(merged)*; Review: [PR #79](https://github.com/CoskunerBerke/AFLOS/pull/79) (Approved) |
| 6 | **Onur Şahin** | 230201030 | Quality Assurance & Test Automation Engineer *(E2E Lead)* | [`@clickOMorphism`](https://github.com/clickOMorphism) | Playwright browser E2E suite (`frontend/e2e/test_aflos_browser_flow.py`: Login -> Aid Request -> GIS -> Dispatch -> Delivery -> RBAC Denial; `2/2` passed in `6.09s` on SQLite); written E2E/integration report tracked | [Issue #71](https://github.com/CoskunerBerke/AFLOS/issues/71) / [PR #81](https://github.com/CoskunerBerke/AFLOS/pull/81) *(merged, synced to `develop` via `b226697`, running in CI via `PR #82`; written report pending)* |
| 7 | **Berke Coşkuner** | 230201062 | DevOps & CI/CD Infrastructure Engineer *(SonarQube & Release Lead)* | [`@CoskunerBerke`](https://github.com/CoskunerBerke) | `sonar-project.properties`, `docker-compose.sonar.yml`, `.dockerignore`, CI `sonarqube-scan` (`@v9`) + `e2e-tests` Playwright job + Node 24 action upgrades, `frontend` healthcheck, final `docker compose up --build` & `aflos.vercel.app` check, `v1.0.0` release tag | [Issue #69](https://github.com/CoskunerBerke/AFLOS/issues/69) / [PR #78](https://github.com/CoskunerBerke/AFLOS/pull/78), [PR #82](https://github.com/CoskunerBerke/AFLOS/pull/82) *(merged; `v1.0.0` pending final merges)*; Review: [PR #77](https://github.com/CoskunerBerke/AFLOS/pull/77) (Approved) |

---

## 2. Required BM 321 Final Deliverables & Verifiable Links

### 2.1 Working Software Product & Single-Command Docker Stack
- **Single-Command Docker Compose Stack:** [`docker-compose.yml`](../../docker-compose.yml) (PostgreSQL 16 + PostGIS 3.4, FastAPI backend on `:8000`, React + Nginx frontend on `:3000` with container healthcheck added in `PR #82`).
- **Live Deployed System:** [https://aflos.vercel.app](https://aflos.vercel.app) (Web Portal & `/api/*`), [`/docs`](https://aflos.vercel.app/docs) (Interactive OpenAPI Swagger), [`/healthz`](https://aflos.vercel.app/healthz).
- **Backend Source (`backend/app/`):** FastAPI Modular Monolith - **22 domain endpoints** + health on `develop` (covering `US-01`-`US-05`, `US-10` warehouse capacity & `admin/audit-logs`, `vehicles`, `time-slots`, JWT/API-Key RBAC, GeoJSON map layers), plus **3 endpoints** (`POST /api/v1/auth/register`, `GET /api/v1/inventory/alerts`, `GET /api/v1/dashboard/summary`) ready on `feature/sprint4-backend-core`.
- **Database Migrations & Concurrency Layer:** [`backend/alembic/`](../../backend/alembic/), [`backend/app/db/locks.py`](../../backend/app/db/locks.py), [`backend/app/db/integrity.py`](../../backend/app/db/integrity.py), [`backend/app/db/seeds.py`](../../backend/app/db/seeds.py).
- **Frontend Source (`frontend/src/`):** React 19 + TypeScript + Vite + Leaflet GIS SPA with 6 RBAC portals on `develop`; final live Sprint 4 UI bindings & `AuditLogPanel.tsx` ready on `feature/issue72-sprint4-frontend-po`.

### 2.2 Automated CI/CD Pipeline (GitHub Actions)
- **Workflow File:** [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) - **6 automated jobs** executed on pushes and pull requests (upgraded to Node 24 actions & `SonarSource/sonarqube-scan-action@v9` in `PR #82`):
  1. `Sprint 1 & Sprint 2 Deliverable, Architecture & OpenAPI Validation` (`tools/validate_openapi.py`)
  2. `Backend Lint, Unit Tests & Coverage` (`ruff`, `pytest --cov=app --cov-fail-under=50`, uploads `backend-test-and-coverage-reports`)
  3. `Frontend Typecheck, Unit Tests & Build` (`tsc --noEmit`, `vitest run --coverage`, uploads `frontend-coverage-report`, `vite build`)
  4. `Playwright E2E Workflow Tests` (`e2e-tests` running `frontend/e2e` with Chromium, uploads `playwright-e2e-test-report`)
  5. `SonarQube Static Analysis` (`SonarSource/sonarqube-scan-action@v9` consuming backend XML & frontend LCOV coverage when `SONAR_TOKEN` is configured)
  6. `Docker Compose Build & Smoke Test` (`docker compose config -q`, `docker compose -f docker-compose.sonar.yml config -q`, `docker compose up -d --build`, `docker compose ps`, bounded `:8000` & `:3000` HTTP readiness checks, `alembic current`, `alembic check`, `SELECT PostGIS_Version()`)
- **Passing CI Evidence:**
  - `develop` post-`PR #82`: [Actions Run #161](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851787819) - **6/6 jobs passed**
  - `main` sync (PRs `#79`, `#80`, `#81`, `#82`): [Actions Run #162](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851790010) - **6/6 jobs passed**
  - `feature/issue72-sprint4-frontend-po`: [Actions Run #149](https://github.com/CoskunerBerke/AFLOS/actions/runs/51830942431) - **passed**

### 2.3 Automated Unit, Integration & End-to-End (E2E) Test Reports
- **Backend Automated Tests (`backend/tests/`):**
  - On `develop` (post-`PR #80`): **105 passed, 1 skipped** (live PostgreSQL-only test executes in Docker CI), **95% statement coverage** (exceeding the `>= 50%` BM 321 gate; includes 23 tests in `test_sprint4_audit_vehicles_slots.py`, 19 tests in `test_lock_retry_paths.py`, and Alembic/PostGIS parity tests in `test_alembic_migrations.py`).
  - On `feature/sprint4-backend-core` (`#73`): **80/80 pytest (~92% cov)** standalone covering citizen registration, `US-11` alerts, and dashboard KPIs. *(Verified combined compatibility with `PR #77`: 99 passed, 93.32% cov.)*
- **Frontend Automated Tests (`frontend/src/__tests__/`):**
  - On `develop`: **15 passed** (`triage.test.ts`, `rbac.test.ts`, `apiClient.test.ts`).
  - On `feature/issue72-sprint4-frontend-po` (`#72`): **28 passed, 77.91% statement/line coverage** (adds `components.test.tsx`).
- **Playwright Browser E2E Suite (`frontend/e2e/`):**
  - [`frontend/e2e/test_aflos_browser_flow.py`](../../frontend/e2e/test_aflos_browser_flow.py) (merged via [PR #81](https://github.com/CoskunerBerke/AFLOS/pull/81), synced to `develop` via `b226697`, automated in CI via [PR #82](https://github.com/CoskunerBerke/AFLOS/pull/82)): **2 E2E tests passed, 0 failed in 6.09s** against isolated SQLite (Login -> Aid Request -> GIS Map -> Coordinator Approval & Dispatch -> Carrier Delivery -> Invalid Login & RBAC Denial).
- **Test Reports:**
  - Verified baseline report: [`docs/testing/sprint3_test_and_coverage_report.md`](../testing/sprint3_test_and_coverage_report.md)
  - Final consolidated QA report (`docs/testing/final_integration_and_e2e_report.md` & Docker/PostGIS E2E confirmation): tracked for completion prior to `v1.0.0` (`IMP-S4-03`).

### 2.4 SonarQube Static Code Analysis & Technical Debt Report
- **Configuration & Local Stack:** [`sonar-project.properties`](../../sonar-project.properties), [`docker-compose.sonar.yml`](../../docker-compose.sonar.yml)
- **Live SonarCloud Dashboard:** [CoskunerBerke_AFLOS (`main`)](https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main)
- **Technical Debt Report & Screenshots:** [`docs/quality/sonarqube_technical_debt_report.md`](../quality/sonarqube_technical_debt_report.md) & `docs/quality/screenshots/` (5 before/after screenshots)
- **Verified Baseline & Refactor Metrics (`PR #80`, Dec 25, 2026):**

| Metric | Before (`develop` @ `41558da`) | After (`PR #80`) |
|---|---:|---:|
| Quality Gate (new code) | **Passed** | **Passed** |
| Bugs (Reliability) | 1 (C) | 1 (C) |
| Vulnerabilities (Security) | 3 (C) | 3 (C) |
| Security Hotspots | 0 | 0 |
| Code Smells (Maintainability) | 25 (A) | 25 (A) |
| Duplicated Lines | **0.0%** | **0.0%** |
| Technical Debt (code smells / total) | 125 min / 200 min | 125 min / 200 min |
| Overall Cognitive / Cyclomatic Complexity | 803 / 1183 | **764 / 1178** |
| `backend/app/db/locks.py` Complexity / Coverage | 92 / 80.8% | **56 (-39%) / 100%** |
| `backend/app/db/integrity.py` Complexity | 11 | **8** |

*(Notes: 25 of the 29 open overall issues are frontend accessibility smells `S6853`/`S6848` addressed on branch `feature/issue72-sprint4-frontend-po`; 2 `S2068` items reflect the intentional jury-demo seed password. A non-Sonar multi-step rollback retry caveat in `locks.py` is documented in report section 6 for post-`v1.0.0` savepoint hardening.)*

### 2.5 Architecture Diagrams, Technical Docs & Jury Defense Materials
- **Final Architecture Defense Dossier (Jury Q&A):** [`docs/architecture/final_architecture_defense.md`](../architecture/final_architecture_defense.md)
- **C4 Model & UML Diagrams (Aligned with Sprint 4 Code):** [`docs/architecture/c4_model.md`](../architecture/c4_model.md), [`docs/architecture/uml_diagrams.md`](../architecture/uml_diagrams.md), [`docs/architecture/uml_schema_proposal.sql`](../architecture/uml_schema_proposal.sql), [`docs/architecture/diagrams/`](../architecture/diagrams/) (9 updated SVGs + sources)
- **DB Concurrency & Integrity Specification:** [`docs/architecture/db_integrity_and_concurrency.md`](../architecture/db_integrity_and_concurrency.md)
- **OpenAPI 3.1.0 Contract:** [`api/openapi.yaml`](../../api/openapi.yaml)
- **Requirements, NFR & UI/UX Specs (Sprints 1-2):** [`docs/requirements/`](../requirements/), [`docs/quality/nfr_quality_measures.md`](../quality/nfr_quality_measures.md), [`docs/ui_ux/figma_prototype.md`](../ui_ux/figma_prototype.md)
- **Jury Live Demo & Defense Guide:** `docs/submissions/final_demo_and_defense_guide.md` *(authored on branch `feature/issue72-sprint4-frontend-po`, awaiting merge)*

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

## 4. Final Pre-Release Sign-Off Checklist (Before December 27, 2026, 23:59)

- [x] Core Sprint 4 read-only backend endpoints (`PR #77`), SonarQube CI (`PR #78`), zero-drift C4/UML & architecture defense (`PR #79`), technical debt report & DB lock refactor (`PR #80`), Playwright E2E suite (`PR #81`, synced to `develop` via `b226697`), and 6-job CI upgrade with `e2e-tests` & `frontend` healthcheck (`PR #82`) merged.
- [ ] Merge `feature/sprint4-backend-core` (`#73` - `@ulasbalci0653`) into `develop` (unify 3 shared registration files & verify `0002` Alembic migration).
- [ ] Merge `feature/issue72-sprint4-frontend-po` (`#72` - `@kaanklnc`) into `develop` (live UI integrations, frontend SonarQube cleanup & demo guide).
- [ ] Commit `docs/testing/final_integration_and_e2e_report.md` and verify E2E on Docker/PostGIS (`@clickOMorphism`).
- [ ] Update final merged PR numbers & merge `#75` Agile/governance docs (`@Noct-0`).
- [ ] Sync `develop` -> `main`, verify clean `docker compose up --build` & `https://aflos.vercel.app`, publish official **`v1.0.0`** GitHub Release (`@CoskunerBerke`), and submit on Microsoft Teams.

---
*Compiled by: Mustafa Çebin (230201024) - Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
