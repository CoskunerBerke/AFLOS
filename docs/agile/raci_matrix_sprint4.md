# SENG 321 — Sprint 4 (Final Submission): RACI Responsibility Matrix

**Project Title:** AFLOS — Disaster Logistics & Aid Coordination System  
**Course:** SENG 321 (BM 321) — Software Engineering Project  
**Sprint:** Sprint 4 — Final Product, E2E Testing, SonarQube & Jury Defense (Weight: 40%)  
**Submission Deadline:** December 27, 2026, 23:59  
**Target Release Tag:** `v1.0.0` *(Prior Releases: `v0.1.0-sprint1`, `v0.2.0-sprint2`, `v0.3.0-mvp`)*  
**Role / Document Owner:** Scrum Master & Agile Process Coach — **Mustafa Çebin (230201024)** (`@Noct-0`)  
**Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Tracking Issue:** [Issue #75](https://github.com/CoskunerBerke/AFLOS/issues/75)

---

## 1. Team Composition & Role Distribution (7-Member Engineering Team)

In accordance with the **BM 321 Software Engineering Semester Team Project Specification and Assessment Rubric**, every team member retains their official named course role while collaborating across Sprint 4 final delivery, static code analysis, end-to-end testing, and jury defense work packages:

| # | Team Member | Student Number | Official BM 321 Role | Sprint 4 Final Implementation & Defense Focus | GitHub Username / Handle |
|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | **Product Owner & Requirements Engineer** | Frontend Lead & PO *(Citizen Registration, Warehouse `m³` UI, Audit Log Panel, live Vehicles/Time-Slots, Frontend SonarQube & Vite chunking, Jury Demo Guide; Issue `#72`)* | [`@kaanklnc`](https://github.com/kaanklnc) |
| 2 | **Mustafa Çebin** | 230201024 | **Scrum Master & Agile Process Coach** | Cross-Role Backend Dev & Scrum Master *(`GET /api/v1/admin/audit-logs` `US-10`, `/vehicles`, `/time-slots` via Issue `#74` / PR `#77`; Sprint 4 RACI, ceremonies, retrospective, `CONTRIBUTIONS.md` & `final_submission_manifest.md` via Issue `#75`)* | [`@Noct-0`](https://github.com/Noct-0) |
| 3 | **Onur Şahin** | 230201030 | **Quality Assurance & Test Automation Engineer** | QA & Automated E2E Test Lead *(Playwright browser E2E suite `frontend/e2e/`, Sprint 4 endpoint integration tests & Final E2E Report; Issue `#71` / PR `#81`)* | [`@clickOMorphism`](https://github.com/clickOMorphism) |
| 4 | **Hüseyin Zor** | 230204042 | **Lead Software Architect & Technical Lead** | Lead Architect & DB Lead *(Alembic/PostGIS schema parity `alembic check`, C4/UML & 9 SVG alignment, Final Architecture Defense Dossier; Issue `#76` / PR `#79`)* | [`@kurdoglu25`](https://github.com/kurdoglu25) |
| 5 | **Berke Coşkuner** | 230201062 | **DevOps & CI/CD Infrastructure Engineer** | DevOps, SonarQube & Release Lead *(`sonar-project.properties`, `docker-compose.sonar.yml`, CI `sonarqube-scan` & `e2e-tests` jobs, Node 24 / `@v9` upgrade, frontend healthcheck, final `docker compose up --build` & `https://aflos.vercel.app` check, `v1.0.0` release; Issue `#69` / PR `#78`, `#82`)* | [`@CoskunerBerke`](https://github.com/CoskunerBerke) |
| 6 | **Mirza Akgöz** | 230201005 | **Lead Software Architect & Technical Lead** | SonarQube Analysis, Technical Debt & DB *(`sonarqube_technical_debt_report.md` + before/after screenshots, `locks.py` & `integrity.py` complexity refactor + 19 retry tests; Issue `#70` / PR `#80`)* | [`@akgozmirza`](https://github.com/akgozmirza) |
| 7 | **Ulaş Balcı** | 260201301 | **Implementation & Integration Engineer** | Backend Lead *(`POST /api/v1/auth/register` with T.C. validation & migration `0002`, `GET /api/v1/inventory/alerts` `US-11`, `GET /api/v1/dashboard/summary`, backend SonarQube hygiene; Issue `#73`)* | [`@ulasbalci0653`](https://github.com/ulasbalci0653) |

---

## 2. RACI Definitions & Governance Rules

* **R (Responsible):** The specialist who actively authors, implements, tests, refactors, or submits the deliverable.
* **A (Accountable):** The **single** role holding ultimate decision authority, approval sign-off, and final accountability for the row.  
  *(Governance Invariant: Exactly **ONE** `A` or `R/A` per row and at least **ONE** `R` or `R/A` per row — zero dual-accountability ambiguity).*
* **C (Consulted):** Subject-matter experts providing technical input, architecture/API review, or verification feedback.
* **I (Informed):** Team members notified of progress, merged baselines, and final release readiness.
* **R/A:** Designated owner who both directly executes the activity and holds single accountability for its completion.

---

## 3. Sprint 4 Final RACI Responsibility Matrix

> **Sprint 4 / Final Scope (Weight: 40%):** Single-command Docker Compose live product (`docker compose up --build`), Citizen Registration, Critical Stock Alerts (`US-11`), Dashboard Summary, Admin Audit Trail (`US-10`), Fleet Vehicles & Time-Slots APIs/UI, Automated Integration & Playwright E2E Test Reports, SonarQube Static Code Analysis & Technical Debt Report, C4/UML Final Code Alignment, Live Product Demo, Architectural Defense Dossier, Official `v1.0.0` Release Tag, and Microsoft Teams Final Submission.

### Category 1: Final Backend Feature Completion & Database Migrations
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S4-ACT-01** | `POST /api/v1/auth/register` (real `user_account` write, offline 11-digit T.C. Kimlik check, HMAC-SHA256 hash, PBKDF2-SHA256 password hash, `CITIZEN_REGISTERED` audit entry & Alembic migration `0002`; Issue `#73`, branch `feature/sprint4-backend-core`) | C | C | C | C | I | I | **R/A** |
| **S4-ACT-02** | `GET /api/v1/inventory/alerts` (`US-11` `<20%` critical stock deficit warnings, `low_stock_alerts` on `/warehouses`) & `GET /api/v1/dashboard/summary` (KVKK-compliant KPIs; Issue `#73`, branch `feature/sprint4-backend-core`) | C | I | C | I | I | C | **R/A** |
| **S4-ACT-03** | `GET /api/v1/admin/audit-logs` (`US-10` ADMIN-only append-only audit reader, `Cache-Control: no-store`, sensitive payload redaction; Issue `#74`, PR `#77`) | C | **R/A** | C | C | C | I | C |
| **S4-ACT-04** | `GET /api/v1/vehicles`, `/{vehicle_id}`, `GET /api/v1/time-slots`, `/{slot_id}` with live availability/quotas, `CARRIER` scoping & 23 API/RBAC tests (`test_sprint4_audit_vehicles_slots.py`; Issue `#74`, PR `#77`) | C | **R/A** | C | I | C | I | C |
| **S4-ACT-05** | Backend SonarQube cleanliness & code-smell remediation across owned backend API/service modules (Issues `#73`, `#74`) | I | R | I | I | C | C | **R/A** |

### Category 2: Final Frontend Integrations, Code Splitting & Demo Script
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S4-ACT-06** | Live Citizen Registration form (`/auth/register`) & Warehouse Staff `m³` capacity reserve/release modal + `<20%` low-stock banner (`/inventory/alerts`; Issue `#72`, branch `feature/issue72-sprint4-frontend-po`) | **R/A** | C | C | I | I | I | C |
| **S4-ACT-07** | ADMIN-only `AuditLogPanel.tsx` (`/admin/audit-logs`) & Coordinator live Vehicles/Time-Slots dropdowns (`/vehicles`, `/time-slots`; Issue `#72`, branch `feature/issue72-sprint4-frontend-po`) | **R/A** | C | C | I | I | I | I |
| **S4-ACT-08** | Frontend SonarQube code-smell cleanup, Vite vendor chunk splitting (`<250 kB` chunks), `lcov` coverage config & Vitest expansion (28 tests, 77.91% coverage; Issue `#72`) | **R/A** | I | C | I | C | C | I |
| **S4-ACT-09** | Final Jury Live Demo & Defense Guide (`docs/submissions/final_demo_and_defense_guide.md`; Issue `#72`, branch `feature/issue72-sprint4-frontend-po`) | **R/A** | C | C | C | C | I | I |

### Category 3: Database Schema Parity, C4/UML Alignment & Architecture Defense
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S4-ACT-10** | Alembic/PostGIS schema parity verification (`alembic check` zero drift: 16 tables, 3 GiST indexes, 3 triggers) & Sprint 4 migration tests (`test_alembic_migrations.py`; Issue `#76`, PR `#79`) | I | C | C | **R/A** | C | C | C |
| **S4-ACT-11** | Full alignment of C4 (`c4_model.md`), UML (`uml_diagrams.md`), SQL DDL (`uml_schema_proposal.sql`) & 9 SVG diagrams with final Sprint 4 codebase (Issue `#76`, PR `#79`) | C | I | I | **R/A** | I | C | I |
| **S4-ACT-12** | Final Architecture Defense Dossier (`docs/architecture/final_architecture_defense.md` — trade-offs, concurrency/locking, RBAC, PostGIS & scalability Q&A; Issue `#76`, PR `#79`) | C | C | I | **R/A** | C | C | I |

### Category 4: SonarQube Static Analysis, Technical Debt Remediation & DevOps Release
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S4-ACT-13** | SonarQube setup (`sonar-project.properties`, `docker-compose.sonar.yml`), CI `sonarqube-scan` & Playwright `e2e-tests` jobs, Node 24 / `@v9` Actions upgrade, `frontend` healthcheck & NGINX `:3000` wait fix (`PR #78`, `PR #82`, `d0d60f1` in `PR #79`; Issue `#69`) | C | I | C | R | **R/A** | C | I |
| **S4-ACT-14** | SonarQube Technical Debt & Code Quality Report (`docs/quality/sonarqube_technical_debt_report.md` + 5 before/after screenshots; Issue `#70`, PR `#80`) | C | I | C | C | C | **R/A** | I |
| **S4-ACT-15** | Refactor `backend/app/db/locks.py` (cognitive complexity `92 -> 56`, coverage `80.8% -> 100%`) & `integrity.py` (`11 -> 8`) + 19 retry tests (`test_lock_retry_paths.py`; Issue `#70`, PR `#80`) | I | C | C | C | I | **R/A** | I |
| **S4-ACT-16** | Final clean-environment `docker compose up --build` verification (`frontend` healthcheck added in `PR #82`) & live Vercel deployment check (`https://aflos.vercel.app`; Issue `#69`) | C | I | C | C | **R/A** | I | I |
| **S4-ACT-17** | Official `v1.0.0` Final GitHub Release tag cut on `main` after all Sprint 4 PR merges (Issue `#69`) | C | C | I | I | **R/A** | I | I |

### Category 5: Automated Integration & Playwright E2E Testing
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S4-ACT-18** | Playwright browser E2E test suite (`frontend/e2e/`: Login -> Aid Request -> GIS -> Coordinator Approval & Dispatch -> Carrier Delivery -> Invalid Login & RBAC Denial; Issue `#71`, PR `#81`) | C | C | **R/A** | I | C | I | C |
| **S4-ACT-19** | Sprint 4 endpoint integration test verification & final E2E/integration test report (`docs/testing/final_integration_and_e2e_report.md`; Issue `#71`) | C | C | **R/A** | I | C | C | C |
| **S4-ACT-20** | End-to-End Final Product Functional Acceptance & Definition of Done (DoD) sign-off | **A** | C | R | C | C | C | C |

### Category 6: Agile Governance, Final Retrospective, Submission & Jury Defense
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S4-ACT-21** | Sprint 4 RACI Matrix, Ceremonies (`Dec 20` kickoff), Impediment Log & Final Project Retrospective (`docs/agile/*sprint4*.md`; Issue `#75`) | C | **R/A** | C | C | C | C | C |
| **S4-ACT-22** | Updated `CONTRIBUTIONS.md` (Sprints 1–4 verified commits/PRs/reviews) & Final Submission Manifest (`docs/submissions/final_submission_manifest.md`; Issue `#75`) | C | **R/A** | C | C | C | C | C |
| **S4-ACT-23** | Git-Flow branch discipline, `main`/`develop` sync, intact commit history & Microsoft Teams Final Submission package | R | R | R | R | **R/A** | R | R |
| **S4-ACT-24** | Live Product Demonstration & Architectural Defense before the BM 321 Jury *(All 7 members present and defend their own contributions; PO holds `A` for live demo flow)* | **R/A** | R | R | R | R | R | R |

---

## 4. Full-Project User Story & Final Capability Traceability RACI

Traces end-to-end ownership across all core AFLOS capabilities shipped from Sprint 3 (`v0.3.0-mvp`) through Sprint 4 Final (`v1.0.0`):

| Story / Capability | Title / Scope | SP | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **US-01** | Citizen Aid Request Intake & DB-Backed Registration (`POST /auth/register`, `POST /requests`) | 5 | R | I | C | C | I | I | **R/A** |
| **US-02** | Algorithmic Triage & Priority Scoring (`TriageService`, 0–100 deterministic score) | 5 | C | I | R | C | I | I | **R/A** |
| **US-03** | GIS Operational Map View (`GET /map/layers`, Leaflet.js / OpenStreetMap) | 8 | **R/A** | I | C | C | I | C | R |
| **US-04** | Digital Dispatch Order Creation & Live Fleet/Slot Selection (`/dispatch`, `/vehicles`, `/time-slots`) | 5 | R | **R/A** | C | C | I | C | C |
| **US-05** | Real-Time Carrier Mission Status Updates & Handover Proof (`PATCH /missions/{id}/status`) | 8 | R | **R/A** | C | C | I | I | C |
| **US-10** | Warehouse `m³` Capacity Control, Concurrency Locks & Immutable Admin Audit Logs (`/warehouses/*`, `/admin/audit-logs`) | 5 | R | **R/A** | C | R | I | R | C |
| **US-11** | Critical Stock Deficit Alerts (`<20%`) & KVKK Dashboard KPIs (`/inventory/alerts`, `/dashboard/summary`) | — | R | I | C | I | I | C | **R/A** |

*(Note: `US-01`–`US-05` and `US-10` account for the 36 SP Must-Have Sprint 3 MVP baseline; `US-11`, DB-backed citizen registration, read-only audit/vehicles/time-slots endpoints, SonarQube compliance, and Playwright E2E finalize the `v1.0.0` release scope.)*

---

## 5. Role Ownership & Execution Summary

* **Product Owner & Requirements Engineer (`@kaanklnc` — Kaan Kılınç):** Accountable (`A`) for live Sprint 4 frontend integrations, SonarQube cleanup, Vite chunking, Vitest expansion (28 tests, 77.91% cov), Jury Demo Guide (`Issue #72`, branch `feature/issue72-sprint4-frontend-po`), functional acceptance sign-off, and live product demo flow.
* **Scrum Master & Agile Process Coach (`@Noct-0` — Mustafa Çebin):** Accountable (`A`) for Sprint 4 backend read-only endpoints (`GET /api/v1/admin/audit-logs`, `/vehicles`, `/time-slots` — `Issue #74`, **merged via PR `#77`**), Agile governance (`raci_matrix_sprint4.md`, `sprint4_ceremonies.md`, `sprint4_impediment_log.md`, `sprint4_retrospective.md`), updated `CONTRIBUTIONS.md`, and `final_submission_manifest.md` (`Issue #75`).
* **Quality Assurance & Test Automation Engineer (`@clickOMorphism` — Onur Şahin):** Accountable (`A`) for Playwright browser E2E automation (`frontend/e2e/`, `Issue #71`, **merged via PR `#81`**), Sprint 4 integration test verification, and final test reporting (`docs/testing/final_integration_and_e2e_report.md`).
* **Lead Software Architect & Technical Lead (`@kurdoglu25` — Hüseyin Zor):** Accountable (`A`) for Alembic/PostGIS zero-drift verification, C4/UML + 9 SVG alignment, Docker NGINX readiness fix (`d0d60f1`), and Final Architecture Defense Dossier (`Issue #76`, **merged via PR `#79`**).
* **DevOps & CI/CD Infrastructure Engineer (`@CoskunerBerke` — Berke Coşkuner):** Accountable (`A`) for SonarQube configuration & CI `sonarqube-scan` integration (`PR #78`), Playwright E2E CI job, Node 24 / `@v9` Actions upgrade & `frontend` healthcheck (`PR #82`), final `docker compose up --build` and `https://aflos.vercel.app` checks, Git-Flow/branch release hygiene, `v1.0.0` release tagging, and final Teams submission (`Issue #69`).
* **Lead Software Architect & Technical Lead (`@akgozmirza` — Mirza Akgöz):** Accountable (`A`) for the SonarQube Technical Debt & Code Quality Report (`docs/quality/sonarqube_technical_debt_report.md` + 5 screenshots) and complexity/coverage refactoring of `locks.py` (`92 -> 56`, `100%` cov) & `integrity.py` (`11 -> 8`) with 19 retry tests (`Issue #70`, **merged via PR `#80`**).
* **Implementation & Integration Engineer (`@ulasbalci0653` — Ulaş Balcı):** Accountable (`A`) for DB-backed citizen registration (`POST /api/v1/auth/register` + migration `0002`), critical stock alerts (`US-11` `GET /api/v1/inventory/alerts`), situational KPI summary (`GET /api/v1/dashboard/summary`), and backend SonarQube hygiene (`Issue #73`, branch `feature/sprint4-backend-core`).

---
*Document Maintained by: Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
