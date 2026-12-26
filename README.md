# AFLOS - Disaster Logistics & Aid Coordination System
**Afet Lojistik ve Koordinasyon Sistemi**  
**Course:** SENG 321 (BM 321) - Software Engineering Project (Team 2)  
**Current Release:** [`v1.0.0`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v1.0.0) (*Final Project Delivery - Full-Stack Docker, Playwright E2E, SonarQube Analysis & Jury Defense*)  
**Live Deployment:** [https://aflos.vercel.app](https://aflos.vercel.app) ([`/docs`](https://aflos.vercel.app/docs), [`/healthz`](https://aflos.vercel.app/healthz))  
**SonarCloud Dashboard:** [CoskunerBerke_AFLOS (`main`)](https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main)  
**Previous Releases:** [`v0.3.0-mvp`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.3.0-mvp) | [`v0.2.0-sprint2`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.2.0-sprint2) | [`v0.1.0-sprint1`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.1.0-sprint1)

---

## 1. Project Overview
**AFLOS** is a map-centric, API-first disaster logistics and aid coordination platform designed to eliminate post-disaster supply mismatches, road gridlock at relief drop-off zones, and shipment traceability gaps. By combining categorized regional need deficits with quota-enforced vehicle arrival **Time Slots** and two-factor on-site handover verification (plus a radio/satellite Coordinator Fallback workflow during telecommunication blackouts), AFLOS enables civilian carriers, field volunteers, and institutional disaster coordinators to coordinate relief deliveries reliably.

---

## 2. Final Delivery / Sprint 4 Deliverable Index (`v1.0.0`)

| Final Deliverable | Primary Artifact Path(s) | Responsible Role / Owner | Tracked Issues & Pull Requests |
|---|---|---|---|
| **1. Single-Command Docker Stack, CI/CD & Release (`v1.0.0`)** | [`docker-compose.yml`](docker-compose.yml), [`docker-compose.sonar.yml`](docker-compose.sonar.yml), [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`sonar-project.properties`](sonar-project.properties), [`vercel.json`](vercel.json) | DevOps (`@CoskunerBerke`) | [Issue #69](https://github.com/CoskunerBerke/AFLOS/issues/69), [PR #78](https://github.com/CoskunerBerke/AFLOS/pull/78), [PR #82](https://github.com/CoskunerBerke/AFLOS/pull/82) |
| **2. Sprint 4 Backend APIs (Audit, Fleet, Registration, Alerts, Dashboard)** | [`backend/app/api/v1/endpoints/admin.py`](backend/app/api/v1/endpoints/admin.py), [`vehicles.py`](backend/app/api/v1/endpoints/vehicles.py), [`time_slots.py`](backend/app/api/v1/endpoints/time_slots.py), [`auth.py`](backend/app/api/v1/endpoints/auth.py), [`inventory.py`](backend/app/api/v1/endpoints/inventory.py), [`dashboard.py`](backend/app/api/v1/endpoints/dashboard.py) | Backend (`@Noct-0`, `@ulasbalci0653`) | [Issue #74](https://github.com/CoskunerBerke/AFLOS/issues/74) / [PR #77](https://github.com/CoskunerBerke/AFLOS/pull/77), [Issue #73](https://github.com/CoskunerBerke/AFLOS/issues/73) / [PR #85](https://github.com/CoskunerBerke/AFLOS/pull/85) |
| **3. Final Frontend Integrations & Jury Demo Guide** | [`frontend/src/components/AuditLogPanel.tsx`](frontend/src/components/AuditLogPanel.tsx), [`WarehouseSummary.tsx`](frontend/src/components/WarehouseSummary.tsx), [`docs/submissions/final_demo_and_defense_guide.md`](docs/submissions/final_demo_and_defense_guide.md) | Frontend / PO (`@kaanklnc`) | [Issue #72](https://github.com/CoskunerBerke/AFLOS/issues/72), [PR #84](https://github.com/CoskunerBerke/AFLOS/pull/84) |
| **4. Playwright Browser E2E & Integration Test Report** | [`frontend/e2e/test_aflos_browser_flow.py`](frontend/e2e/test_aflos_browser_flow.py), [`docs/testing/final_integration_and_e2e_report.md`](docs/testing/final_integration_and_e2e_report.md) | QA (`@clickOMorphism`) | [Issue #71](https://github.com/CoskunerBerke/AFLOS/issues/71), [PR #81](https://github.com/CoskunerBerke/AFLOS/pull/81), [PR #86](https://github.com/CoskunerBerke/AFLOS/pull/86) |
| **5. SonarQube Technical Debt Report & Lock Refactor** | [`docs/quality/sonarqube_technical_debt_report.md`](docs/quality/sonarqube_technical_debt_report.md), [`backend/app/db/locks.py`](backend/app/db/locks.py), [`backend/app/db/integrity.py`](backend/app/db/integrity.py) | Lead Architect (`@akgozmirza`) | [Issue #70](https://github.com/CoskunerBerke/AFLOS/issues/70), [PR #80](https://github.com/CoskunerBerke/AFLOS/pull/80) |
| **6. Alembic/PostGIS Parity, Aligned C4/UML & Architecture Defense** | [`docs/architecture/final_architecture_defense.md`](docs/architecture/final_architecture_defense.md), [`docs/architecture/c4_model.md`](docs/architecture/c4_model.md), [`docs/architecture/uml_diagrams.md`](docs/architecture/uml_diagrams.md), [`backend/tests/test_alembic_migrations.py`](backend/tests/test_alembic_migrations.py) | Lead Architect (`@kurdoglu25`) | [Issue #76](https://github.com/CoskunerBerke/AFLOS/issues/76), [PR #79](https://github.com/CoskunerBerke/AFLOS/pull/79) |
| **7. Sprint 4 Agile Governance, Retrospective & Final Manifest** | [`docs/agile/raci_matrix_sprint4.md`](docs/agile/raci_matrix_sprint4.md), [`docs/agile/sprint4_retrospective.md`](docs/agile/sprint4_retrospective.md), [`docs/submissions/final_submission_manifest.md`](docs/submissions/final_submission_manifest.md), [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md) | Scrum Master (`@Noct-0`) | [Issue #75](https://github.com/CoskunerBerke/AFLOS/issues/75), [PR #83](https://github.com/CoskunerBerke/AFLOS/pull/83) |

---

## 3. Sprint 3 Deliverable Index (`v0.3.0-mvp`)

| Sprint 3 Deliverable | Primary Artifact Path(s) | Responsible Role / Owner | Tracked Issues & Pull Requests |
|---|---|---|---|
| **1. Backend Core API (US-01, US-02, US-03)** | [`backend/app/api/v1/endpoints/requests.py`](backend/app/api/v1/endpoints/requests.py), [`map_layers.py`](backend/app/api/v1/endpoints/map_layers.py), [`services/triage.py`](backend/app/services/triage.py) | Implementation (`@ulasbalci0653`) | [Issue #49](https://github.com/CoskunerBerke/AFLOS/issues/49), [PR #57](https://github.com/CoskunerBerke/AFLOS/pull/57) |
| **2. Dispatch, Mission Status, Capacity & RBAC (US-04, US-05, US-10)** | [`backend/app/api/v1/endpoints/dispatch.py`](backend/app/api/v1/endpoints/dispatch.py), [`warehouses.py`](backend/app/api/v1/endpoints/warehouses.py), [`core/security.py`](backend/app/core/security.py) | Backend / SM (`@Noct-0`) | [Issue #47](https://github.com/CoskunerBerke/AFLOS/issues/47), [PR #56](https://github.com/CoskunerBerke/AFLOS/pull/56) |
| **3. MVP Web Frontend & Leaflet GIS Map** | [`frontend/`](frontend/) (React + TypeScript + Vite, 6 RBAC portals, 15 unit tests, `frontend/Dockerfile`) | Frontend / PO (`@kaanklnc`) | [Issue #48](https://github.com/CoskunerBerke/AFLOS/issues/48), [PR #63](https://github.com/CoskunerBerke/AFLOS/pull/63) |
| **4. Database Schema, PostGIS, Alembic, Seeds & Locks** | [`backend/alembic/`](backend/alembic/), [`backend/app/db/seeds.py`](backend/app/db/seeds.py), [`backend/app/db/locks.py`](backend/app/db/locks.py) | Lead Architects (`@kurdoglu25`, `@akgozmirza`) | [Issue #50](https://github.com/CoskunerBerke/AFLOS/issues/50), [Issue #55](https://github.com/CoskunerBerke/AFLOS/issues/55), [PR #46](https://github.com/CoskunerBerke/AFLOS/pull/46), [PR #64](https://github.com/CoskunerBerke/AFLOS/pull/64) |
| **5. Automated Tests (>= 50% Coverage) & QA Report** | [`backend/tests/`](backend/tests/) (63 passed, 91.56% cov), [`docs/testing/sprint3_test_and_coverage_report.md`](docs/testing/sprint3_test_and_coverage_report.md) | QA (`@clickOMorphism`) | [Issue #51](https://github.com/CoskunerBerke/AFLOS/issues/51), [PR #62](https://github.com/CoskunerBerke/AFLOS/pull/62) |
| **6. Docker Compose, GitHub Actions CI & Live Deployment** | [`docker-compose.yml`](docker-compose.yml), [`backend/Dockerfile`](backend/Dockerfile), [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`backend/vercel.json`](backend/vercel.json) | DevOps (`@CoskunerBerke`) | [Issue #52](https://github.com/CoskunerBerke/AFLOS/issues/52), [PR #58](https://github.com/CoskunerBerke/AFLOS/pull/58), [PR #60](https://github.com/CoskunerBerke/AFLOS/pull/60), [PR #65](https://github.com/CoskunerBerke/AFLOS/pull/65) |
| **7. Sprint 3 Agile Governance & Submission Manifest** | [`docs/agile/raci_matrix_sprint3.md`](docs/agile/raci_matrix_sprint3.md), [`docs/agile/sprint3_ceremonies.md`](docs/agile/sprint3_ceremonies.md), [`docs/submissions/sprint3_submission_manifest.md`](docs/submissions/sprint3_submission_manifest.md) | SM (`@Noct-0`), PO (`@kaanklnc`), DevOps (`@CoskunerBerke`) | [Issue #53](https://github.com/CoskunerBerke/AFLOS/issues/53), [Issue #54](https://github.com/CoskunerBerke/AFLOS/issues/54), [PR #66](https://github.com/CoskunerBerke/AFLOS/pull/66) |

---

## 4. Sprint 2 Deliverable Index (`v0.2.0-sprint2`)

All required SENG 321 (BM 321) Sprint 2 deliverables, architectural diagrams, UI/UX prototypes, and governance records are organized below:

| Sprint 2 Deliverable | Primary Artifact Path(s) | Responsible Role / Owner | Tracked Issues & Pull Requests |
|---|---|---|---|
| **1. Detailed SRS & Refined Product Backlog** | • [`docs/requirements/07-software-requirements-specification.md`](docs/requirements/07-software-requirements-specification.md)<br>• [`docs/requirements/06-refined-product-backlog.md`](docs/requirements/06-refined-product-backlog.md) | Product Owner (`@kaanklnc`) | [Issue #25](https://github.com/CoskunerBerke/AFLOS/issues/25), [Issue #28](https://github.com/CoskunerBerke/AFLOS/issues/28), [PR #29](https://github.com/CoskunerBerke/AFLOS/pull/29) |
| **2. Non-Functional Requirements (NFR) & Quality Measures** | • [`docs/requirements/08-non-functional-requirements.md`](docs/requirements/08-non-functional-requirements.md)<br>• [`docs/quality/nfr_quality_measures.md`](docs/quality/nfr_quality_measures.md) | QA (`@clickOMorphism`) & PO (`@kaanklnc`) | [Issue #26](https://github.com/CoskunerBerke/AFLOS/issues/26), [Issue #33](https://github.com/CoskunerBerke/AFLOS/issues/33), [PR #29](https://github.com/CoskunerBerke/AFLOS/pull/29), [PR #38](https://github.com/CoskunerBerke/AFLOS/pull/38), [PR #43](https://github.com/CoskunerBerke/AFLOS/pull/43) |
| **3. Figma UI/UX Prototypes & User-Flow Diagrams** | • [`docs/ui_ux/figma_prototype.md`](docs/ui_ux/figma_prototype.md)<br>• [`docs/requirements/09-user-flows-and-ui-spec.md`](docs/requirements/09-user-flows-and-ui-spec.md)<br>• [`docs/ui_ux/screenshots/`](docs/ui_ux/screenshots/) | Implementation (`@ulasbalci0653`) & PO (`@kaanklnc`) | [Issue #27](https://github.com/CoskunerBerke/AFLOS/issues/27), [Issue #32](https://github.com/CoskunerBerke/AFLOS/issues/32), [PR #29](https://github.com/CoskunerBerke/AFLOS/pull/29), [PR #42](https://github.com/CoskunerBerke/AFLOS/pull/42) |
| **4A. Software Architecture: C4 Model & ADRs** | • [`docs/architecture/c4_model.md`](docs/architecture/c4_model.md)<br>• [`docs/architecture/diagrams/aflos_c4_workspace.dsl`](docs/architecture/diagrams/aflos_c4_workspace.dsl)<br>• [`docs/architecture/diagrams/c4_level1_context.svg`](docs/architecture/diagrams/c4_level1_context.svg)<br>• [`docs/architecture/diagrams/c4_level2_containers.svg`](docs/architecture/diagrams/c4_level2_containers.svg)<br>• [`docs/architecture/diagrams/c4_level3_components.svg`](docs/architecture/diagrams/c4_level3_components.svg) | Lead Architects (`@kurdoglu25`, `@akgozmirza`) | [Issue #30](https://github.com/CoskunerBerke/AFLOS/issues/30), [PR #40](https://github.com/CoskunerBerke/AFLOS/pull/40) |
| **4B. Software Architecture: UML Diagrams, ERD & SQL Schema** | • [`docs/architecture/uml_diagrams.md`](docs/architecture/uml_diagrams.md)<br>• [`docs/architecture/uml_schema_proposal.sql`](docs/architecture/uml_schema_proposal.sql)<br>• [`docs/architecture/diagrams/uml_class.svg`](docs/architecture/diagrams/uml_class.svg)<br>• [`docs/architecture/diagrams/uml_erd.svg`](docs/architecture/diagrams/uml_erd.svg)<br>• [`docs/architecture/diagrams/uml_aid_request_state.svg`](docs/architecture/diagrams/uml_aid_request_state.svg)<br>• [`docs/architecture/diagrams/uml_sequence_citizen_request.svg`](docs/architecture/diagrams/uml_sequence_citizen_request.svg)<br>• [`docs/architecture/diagrams/uml_sequence_alloc_dispatch.svg`](docs/architecture/diagrams/uml_sequence_alloc_dispatch.svg)<br>• [`docs/architecture/diagrams/uml_sequence_offline_sync.svg`](docs/architecture/diagrams/uml_sequence_offline_sync.svg) | Lead Architects (`@akgozmirza`, `@kurdoglu25`) | [Issue #31](https://github.com/CoskunerBerke/AFLOS/issues/31), [PR #41](https://github.com/CoskunerBerke/AFLOS/pull/41) |
| **5. Sprint 2 Agile Governance, RACI & Ceremonies** | • [`docs/agile/raci_matrix_sprint2.md`](docs/agile/raci_matrix_sprint2.md)<br>• [`docs/agile/sprint2_ceremonies.md`](docs/agile/sprint2_ceremonies.md)<br>• [`docs/agile/impediment_log.md`](docs/agile/impediment_log.md) | Scrum Master (`@Noct-0`) | [Issue #34](https://github.com/CoskunerBerke/AFLOS/issues/34), [Issue #35](https://github.com/CoskunerBerke/AFLOS/issues/35), [PR #39](https://github.com/CoskunerBerke/AFLOS/pull/39), [PR #44](https://github.com/CoskunerBerke/AFLOS/pull/44) |
| **6. Sprint 2 Submission Manifest, CI & Release Governance** | • [`docs/submissions/sprint2_submission_manifest.md`](docs/submissions/sprint2_submission_manifest.md)<br>• [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md)<br>• [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | DevOps (`@CoskunerBerke`) | [Issue #36](https://github.com/CoskunerBerke/AFLOS/issues/36), [Issue #37](https://github.com/CoskunerBerke/AFLOS/issues/37), [PR #45](https://github.com/CoskunerBerke/AFLOS/pull/45) |

---

## 5. Sprint 1 Deliverable Index (`v0.1.0-sprint1`)

| Deliverable | Title | Primary File Path(s) | Responsible Role / Owner | Tracked Issue & PR |
|---|---|---|---|---|
| **Deliverable 01** | Project Proposal & Problem Statement | [`docs/requirements/01-project-proposal.md`](docs/requirements/01-project-proposal.md) | Product Owner (`@kaanklnc`) | [Issue #1](https://github.com/CoskunerBerke/AFLOS/issues/1), [PR #17](https://github.com/CoskunerBerke/AFLOS/pull/17) |
| **Deliverable 02** | System Vision, Boundary & Context Diagram | [`docs/requirements/02-system-vision-and-boundary.md`](docs/requirements/02-system-vision-and-boundary.md) | Product Owner (`@kaanklnc`) | [Issue #2](https://github.com/CoskunerBerke/AFLOS/issues/2), [PR #17](https://github.com/CoskunerBerke/AFLOS/pull/17) |
| **Deliverable 03** | OpenAPI 3.1.0 Contract Draft & Architecture Guide | [`api/openapi.yaml`](api/openapi.yaml)<br>[`docs/architecture/03-openapi-draft-guide.md`](docs/architecture/03-openapi-draft-guide.md)<br>[`tools/validate_openapi.py`](tools/validate_openapi.py) | Lead Architects (`@akgozmirza`, `@kurdoglu25`) | [Issue #21](https://github.com/CoskunerBerke/AFLOS/issues/21), [PR #20](https://github.com/CoskunerBerke/AFLOS/pull/20) |
| **Deliverable 04** | Team Roles, RACI Matrix & Meeting Minutes | [`docs/scrum/04-raci-matrix.md`](docs/scrum/04-raci-matrix.md)<br>[`docs/scrum/04-meeting-minutes.md`](docs/scrum/04-meeting-minutes.md) | Scrum Master (`@Noct-0`) | [Issue #14](https://github.com/CoskunerBerke/AFLOS/issues/14), [PR #16](https://github.com/CoskunerBerke/AFLOS/pull/16) |
| **Deliverable 05** | Repository Workflow, Git-Flow & CI Pipeline | [`docs/git_flow_rules.md`](docs/git_flow_rules.md)<br>[`.github/workflows/ci.yml`](.github/workflows/ci.yml) | DevOps (`@CoskunerBerke`) & SM (`@Noct-0`) | [Issue #7](https://github.com/CoskunerBerke/AFLOS/issues/7), [Issue #22](https://github.com/CoskunerBerke/AFLOS/issues/22), [PR #10](https://github.com/CoskunerBerke/AFLOS/pull/10), [PR #23](https://github.com/CoskunerBerke/AFLOS/pull/23) |
| **Deliverable 06** | Initial Product Backlog & Prioritized User Stories | [`docs/requirements/06-initial-product-backlog.md`](docs/requirements/06-initial-product-backlog.md) | Product Owner (`@kaanklnc`) | [Issue #6](https://github.com/CoskunerBerke/AFLOS/issues/6), [PR #17](https://github.com/CoskunerBerke/AFLOS/pull/17) |
| **Contributions** | Individual Member Contributions & GitHub Evidence | [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md) | All 7 Team Members | Verified across Issues, PRs & Commits |

---

## 6. Team Members & Role Distribution

| Name | Student Number | Role Title | GitHub Profile | Dedicated Branch |
|---|---|---|---|---|
| **Kaan Kılınç** | 230204047 | Product Owner and Requirements Engineer | [`@kaanklnc`](https://github.com/kaanklnc) | `role/product-owner` |
| **Mustafa Çebin** | 230201024 | Scrum Master and Agile Process Coach | [`@Noct-0`](https://github.com/Noct-0) | `role/scrum-master` |
| **Mirza Akgöz** | 230201005 | Lead Software Architect and Technical Lead | [`@akgozmirza`](https://github.com/akgozmirza) | `role/architect-mirza` |
| **Hüseyin Zor** | 230204042 | Lead Software Architect and Technical Lead | [`@kurdoglu25`](https://github.com/kurdoglu25) | `role/architect-huseyin` |
| **Berke Coşkuner** | 230201062 | DevOps and CI/CD Infrastructure Engineer | [`@CoskunerBerke`](https://github.com/CoskunerBerke) | `role/devops` |
| **Onur Şahin** | 230201030 | Quality Assurance and Test Automation Engineer | [`@clickOMorphism`](https://github.com/clickOMorphism) | `role/qa` |
| **Ulaş Balcı** | 260201301 | Implementation and Integration Engineer | [`@ulasbalci0653`](https://github.com/ulasbalci0653) | `role/implementation` |

---

## 7. Repository Structure

```text
AFLOS/
├── .github/
│   └── workflows/
│       └── ci.yml                                        # 6-job CI (OpenAPI, Backend, Frontend, Playwright E2E, SonarQube, Docker PostGIS)
├── api/
│   ├── index.py                                          # Vercel serverless FastAPI entrypoint
│   └── openapi.yaml                                      # OpenAPI 3.1.0 Contract
├── backend/
│   ├── alembic/                                          # PostgreSQL/PostGIS Alembic migrations (0001, 0002)
│   ├── app/                                              # FastAPI API, services, ORM models, locks, seeds, RBAC
│   ├── tests/                                            # Pytest unit, integration, E2E and migration tests (126 passed, 95.50% cov)
│   └── Dockerfile                                        # Backend container image
├── frontend/
│   ├── e2e/                                              # Playwright browser E2E workflow tests
│   ├── src/                                              # React + TypeScript + Vite web app, Leaflet GIS map, 30 unit tests
│   ├── Dockerfile                                        # Multi-stage Vite + Nginx container image
│   └── nginx.conf                                        # SPA routing and /api/ reverse proxy
├── docs/
│   ├── agile/                                            # Sprint 2–4 RACI matrices, ceremony notes, impediment logs, retrospective
│   ├── architecture/                                     # C4, UML, ERD, SQL schema, DB concurrency guide, defense dossier
│   ├── quality/                                          # ISO 25010 NFR quality measures & SonarQube technical debt report
│   ├── requirements/                                     # Proposal, Vision, Backlog, SRS, NFR, User Flows
│   ├── scrum/                                            # Sprint 1 RACI & meeting minutes
│   ├── submissions/                                      # Sprint 2, Sprint 3 & Final submission manifests, jury demo guide
│   ├── testing/                                          # Sprint 3 & Sprint 4 final integration/E2E QA reports
│   └── ui_ux/                                            # Figma prototype dossier & SVG screens
├── tools/
│   └── validate_openapi.py                               # OpenAPI 3.1.0 validator
├── docker-compose.yml                                    # PostGIS + FastAPI (:8000) + Nginx Frontend (:3000)
├── docker-compose.sonar.yml                              # Local SonarQube Community (:9000)
├── sonar-project.properties                              # SonarQube analysis config for backend/app and frontend/src
├── vercel.json                                           # Single-domain Vercel deployment config (frontend + FastAPI)
├── render.yaml                                           # Render Web Service blueprint
├── CONTRIBUTIONS.md                                      # Full-semester (Sprints 1–4) individual contributions and GitHub links
└── README.md                                             # Project overview and run instructions
```

---

## 8. Validating the OpenAPI 3.1.0 Specification Locally

```bash
pip install -r tools/requirements-openapi.txt
python tools/validate_openapi.py
```

---

## 9. Running the Application (`v1.0.0`)

### Using Docker Compose (PostGIS + FastAPI + React/Nginx)

```bash
docker compose up --build
```

Once started:
- Web Frontend: `http://localhost:3000`
- Backend Swagger UI: `http://localhost:8000/docs`
- Backend Health check: `http://localhost:8000/healthz`

Environment variable defaults are documented in [`.env.example`](.env.example).

### Running Locally without Docker

Backend (SQLite):
```bash
pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

Frontend (Vite dev server):
```bash
cd frontend
npm ci
npm run dev
```

### Running Tests and Coverage

```bash
# Backend unit, integration, E2E and Alembic migration tests (>=50% gate)
cd backend
pytest --cov=app --cov-fail-under=50

# Frontend typecheck, unit tests and production build
cd ../frontend
npm run lint
npm run test
npm run build

# Playwright browser E2E suite (requires backend + frontend/e2e requirements & chromium)
pip install -r e2e/requirements.txt
python -m playwright install chromium
npm run test:e2e
```

### SonarQube Static Analysis

Static analysis settings for `backend/app` (Python) and `frontend/src` (TypeScript/React) are configured in [`sonar-project.properties`](sonar-project.properties).

- **CI (SonarCloud):** The `sonarqube-scan` job in [`.github/workflows/ci.yml`](.github/workflows/ci.yml) downloads `backend/coverage.xml` and `frontend/coverage/lcov.info` from the test jobs and runs `SonarSource/sonarqube-scan-action@v9` when the `SONAR_TOKEN` repository secret is set (skipped when unset).
- **Dashboard & Results:** [SonarCloud Dashboard (`main`)](https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main) and [Technical Debt & Code Quality Report](docs/quality/sonarqube_technical_debt_report.md).
- **Local SonarQube (Docker):** Start a local SonarQube Community instance on port `9000`:

```bash
docker compose -f docker-compose.sonar.yml up -d
```

Once `http://localhost:9000` is ready, generate a project token and run `sonar-scanner` against the local server:

```bash
sonar-scanner -Dsonar.host.url=http://localhost:9000 -Dsonar.organization= -Dsonar.token=<YOUR_LOCAL_TOKEN>
```

### Live Deployment (Vercel)

- Deployed Web App & API: [https://aflos.vercel.app](https://aflos.vercel.app) ([`/docs`](https://aflos.vercel.app/docs), [`/healthz`](https://aflos.vercel.app/healthz))

The root [`vercel.json`](vercel.json) and [`api/index.py`](api/index.py) serve the Vite frontend (`frontend/dist`) at `/` and route `/api/*`, `/docs`, `/openapi.json`, and `/healthz` to FastAPI on the same domain (using `/tmp/aflos_dev.db` with demo seeding when `DATABASE_URL` is unset). [`render.yaml`](render.yaml) is also included for Render deployments.

---

## 10. License
Licensed under the **Apache License, Version 2.0** (see rationale in [`docs/requirements/01-project-proposal.md`](docs/requirements/01-project-proposal.md)).
