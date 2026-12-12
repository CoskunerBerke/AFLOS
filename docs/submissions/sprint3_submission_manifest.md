# BM321 / SENG 321 - Sprint 3 Submission Manifest

**Project:** AFLOS - Disaster Logistics & Aid Coordination System  
**Team:** Team 2  
**Course:** BM321 / SENG 321 - Software Engineering  
**Sprint:** Sprint 3 - Working MVP, CI/CD Pipeline & Automated Unit Testing (Weight: 25%)  
**Submission Date:** December 12, 2026 (Deadline: December 14, 2026)  
**GitHub Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**MVP Release Tag:** [`v0.3.0-mvp`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.3.0-mvp)  
**Deployed System (Live API & Swagger):** [https://aflos.vercel.app](https://aflos.vercel.app) ([`/docs`](https://aflos.vercel.app/docs), [`/healthz`](https://aflos.vercel.app/healthz))  

---

## 1. Team Members and Sprint 3 Responsibilities

| # | Name | Student ID | Role | GitHub | Sprint 3 Contributions & Deliverables | Issues / PRs |
|---|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | Product Owner / Frontend Lead | [`@kaanklnc`](https://github.com/kaanklnc) | React + TypeScript + Vite web frontend (`frontend/`), Leaflet GIS map, 6 RBAC portals, 15 Vitest unit tests, `frontend/Dockerfile` & Nginx proxy | [Issue #48](https://github.com/CoskunerBerke/AFLOS/issues/48), [PR #63](https://github.com/CoskunerBerke/AFLOS/pull/63), Review on [PR #62](https://github.com/CoskunerBerke/AFLOS/pull/62) |
| 2 | **Mustafa Çebin** | 230201024 | Scrum Master / Backend Developer | [`@Noct-0`](https://github.com/Noct-0) | Dispatch Orders (US-04), Mission Status (US-05), Warehouse Capacity (US-10), JWT/API-Key RBAC, Sprint 3 RACI, ceremony notes and impediment log | [Issue #47](https://github.com/CoskunerBerke/AFLOS/issues/47), [Issue #53](https://github.com/CoskunerBerke/AFLOS/issues/53), [PR #56](https://github.com/CoskunerBerke/AFLOS/pull/56), [PR #66](https://github.com/CoskunerBerke/AFLOS/pull/66) |
| 3 | **Ulaş Balcı** | 260201301 | Implementation / Backend Lead | [`@ulasbalci0653`](https://github.com/ulasbalci0653) | Request intake API (US-01), algorithmic triage engine (US-02), GeoJSON map layers API (US-03), unified FastAPI app and endpoint tests | [Issue #49](https://github.com/CoskunerBerke/AFLOS/issues/49), [PR #57](https://github.com/CoskunerBerke/AFLOS/pull/57) |
| 4 | **Hüseyin Zor** | 230204042 | Lead Software Architect / DB Lead | [`@kurdoglu25`](https://github.com/kurdoglu25) | PostgreSQL/PostGIS schema parity, SQLAlchemy ORM audit, Alembic migrations (`backend/alembic/`), PostGIS GiST indexes and migration tests | [Issue #50](https://github.com/CoskunerBerke/AFLOS/issues/50), [PR #64](https://github.com/CoskunerBerke/AFLOS/pull/64) |
| 5 | **Mirza Akgöz** | 230201005 | Lead Software Architect / DB Integrity | [`@akgozmirza`](https://github.com/akgozmirza) | Deterministic UUIDv5 demo seed data (`seeds.py`), row-level concurrency locks (`locks.py`), relational integrity constraints and tests | [Issue #55](https://github.com/CoskunerBerke/AFLOS/issues/55), [PR #46](https://github.com/CoskunerBerke/AFLOS/pull/46) |
| 6 | **Onur Şahin** | 230201030 | QA & Test Automation Engineer | [`@clickOMorphism`](https://github.com/clickOMorphism) | End-to-end Sprint 3 workflow tests (`test_e2e_sprint3_flow.py`), >= 50% coverage verification and Sprint 3 test/coverage report | [Issue #51](https://github.com/CoskunerBerke/AFLOS/issues/51), [PR #62](https://github.com/CoskunerBerke/AFLOS/pull/62) |
| 7 | **Berke Coşkuner** | 230201062 | DevOps & CI/CD Engineer | [`@CoskunerBerke`](https://github.com/CoskunerBerke) | `backend/Dockerfile`, full-stack `docker-compose.yml`, GitHub Actions CI (lint, pytest >= 50% coverage + artifacts, frontend tests, Docker PostGIS smoke test), live Vercel deployment, PR reviews/merges and `v0.3.0-mvp` release | [Issue #52](https://github.com/CoskunerBerke/AFLOS/issues/52), [Issue #54](https://github.com/CoskunerBerke/AFLOS/issues/54), [PR #58](https://github.com/CoskunerBerke/AFLOS/pull/58), [PR #60](https://github.com/CoskunerBerke/AFLOS/pull/60), [PR #65](https://github.com/CoskunerBerke/AFLOS/pull/65), Reviews on [PR #57](https://github.com/CoskunerBerke/AFLOS/pull/57), [PR #63](https://github.com/CoskunerBerke/AFLOS/pull/63), [PR #64](https://github.com/CoskunerBerke/AFLOS/pull/64), [PR #66](https://github.com/CoskunerBerke/AFLOS/pull/66) |

---

## 2. Required Sprint 3 Deliverables & Links

### 2.1 Working MVP (Backend, Database, Frontend & Local/Live Server)
- **Live Deployed API & Swagger UI:** [https://aflos.vercel.app](https://aflos.vercel.app) (redirects to `/docs`; `/healthz` returns `{"status":"ok","version":"0.3.0-mvp"}`)
- **Backend Source (FastAPI + SQLAlchemy + Alembic):** [`backend/app/`](../../backend/app/) (19 REST endpoints covering US-01, US-02, US-03, US-04, US-05, US-10, JWT/API-Key RBAC, and GeoJSON map layers)
- **Database Migrations & Concurrency Locks:** [`backend/alembic/`](../../backend/alembic/), [`backend/app/db/locks.py`](../../backend/app/db/locks.py), [`backend/app/db/seeds.py`](../../backend/app/db/seeds.py), [`docs/architecture/db_integrity_and_concurrency.md`](../architecture/db_integrity_and_concurrency.md)
- **Frontend Source (React + TypeScript + Leaflet GIS):** [`frontend/src/`](../../frontend/src/) (public portal, citizen request form, anonymous tracking, coordinator triage/dispatch panel, carrier mission panel, warehouse capacity cards)
- **Single-Command Docker Stack:** [`docker-compose.yml`](../../docker-compose.yml) (PostGIS 16 + FastAPI backend on port `8000` + Nginx/React frontend on port `3000`)

### 2.2 Automated CI Pipeline (GitHub Actions)
- **Workflow File:** [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)
- **CI Jobs Executed on Every Push & Pull Request:**
  1. `Sprint 1 & Sprint 2 Deliverable, Architecture & OpenAPI Validation` (`tools/validate_openapi.py`)
  2. `Backend Lint, Unit Tests & Coverage` (`ruff`, `pytest --cov=app --cov-fail-under=50`, uploads `test-results.xml`, `coverage.xml`, `htmlcov/` as artifact `backend-test-and-coverage-reports`)
  3. `Frontend Typecheck, Unit Tests & Build` (`tsc --noEmit`, `vitest run`, `vite build`)
  4. `Docker Compose Build & Smoke Test` (`docker compose up -d --build`, live HTTP checks on `:8000` and `:3000` + `/api/` proxy, `alembic current`, `alembic check`, `SELECT PostGIS_Version()`)
- **Passing CI Run Evidence:**
  - Full-stack PR #65 run: [Actions Run #48252766386](https://github.com/CoskunerBerke/AFLOS/actions/runs/48252766386) (4/4 jobs passed)
  - `main` branch CI run: [Actions Run #48947343750](https://github.com/CoskunerBerke/AFLOS/actions/runs/48947343750) (4/4 jobs passed)

### 2.3 Automated Unit Tests & Code Coverage (>= 50% Required)
- **Backend Test Suite (`backend/tests/`):** **63 passed, 1 skipped** (PostgreSQL-only offline DDL/live check runs inside Docker job), **91.56% total statement coverage** (`>= 50%` gate enforced in CI).
- **Frontend Test Suite (`frontend/src/__tests__/`):** **15 / 15 passed** (`triage.test.ts`, `rbac.test.ts`, `apiClient.test.ts`).
- **QA Test & Coverage Report:** [`docs/testing/sprint3_test_and_coverage_report.md`](../testing/sprint3_test_and_coverage_report.md)

### 2.4 Agile Governance & Individual Contributions
- **Sprint 3 RACI Matrix:** [`docs/agile/raci_matrix_sprint3.md`](../agile/raci_matrix_sprint3.md)
- **Sprint 3 Ceremonies Log:** [`docs/agile/sprint3_ceremonies.md`](../agile/sprint3_ceremonies.md)
- **Sprint 3 Impediment Log:** [`docs/agile/sprint3_impediment_log.md`](../agile/sprint3_impediment_log.md)
- **Individual Contributions Record:** [`CONTRIBUTIONS.md`](../../CONTRIBUTIONS.md)

---

## 3. How to Run Locally

```bash
# Option 1: Full stack with Docker (PostGIS + FastAPI + React/Nginx)
docker compose up --build
# Frontend: http://localhost:3000
# Backend Swagger: http://localhost:8000/docs

# Option 2: Backend directly without Docker (SQLite auto-seed)
pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000

# Option 3: Run automated tests
cd backend && pytest --cov=app --cov-fail-under=50
cd ../frontend && npm ci && npm run test
```
