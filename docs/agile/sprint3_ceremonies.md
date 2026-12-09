# SENG 321 — Sprint 3: Agile Ceremonies & Process Governance

**Project Title:** AFLOS — Disaster Logistics & Aid Coordination System  
**Course:** SENG 321 (BM 321) — Software Engineering Project  
**Sprint:** Sprint 3 — MVP, CI/CD & Automated Unit Testing (Weight: 25%)  
**Submission Deadline:** December 14, 2026, 23:59  
**Target Release Tag:** `v0.3.0-mvp`  
**Role / Document Owner:** Scrum Master & Agile Process Coach — **Mustafa Çebin (230201024)** (`@Noct-0`)  
**Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Tracking Issue:** [Issue #53](https://github.com/CoskunerBerke/AFLOS/issues/53)

---

## 1. Sprint 2 Retrospective Conclusions & Actionable Process Improvements

Following the Sprint 2 submission, the team reviewed architectural alignment, PR throughput, and integration readiness to adapt our engineering workflow for Sprint 3 MVP coding, CI/CD automation, and test coverage verification:

| Area of Improvement | Observed Lesson from Sprint 2 | Actionable Process Improvement for Sprint 3 | Owner | Verification Method |
|---|---|---|---|---|
| **Parallel Branch Coordination & Shared Bootstrap Sync** | Parallel deliverables across 7 members require clean integration boundaries before final merge windows. | **Sequenced Bootstrap Merges:** Establish DB ORM/locks (`PR #46`) first, then sequence overlapping backend modules (`PR #56` -> `PR #57`) with immediate `main` syncs. | `@Noct-0` & `@ulasbalci0653` | PR dependency order & conflict-free merge commits on `main`. |
| **Automated CI Quality Gate Enforcement** | Sprint 1–2 CI checked documentation structure and OpenAPI contracts only. | **Code & Coverage Pipeline:** Upgrade `.github/workflows/ci.yml` to run `ruff` lint checks, `pytest --cov=app --cov-fail-under=50`, Docker Compose smoke tests, and frontend build checks. | `@CoskunerBerke` & `@clickOMorphism` | Green GitHub Actions CI runs on every push and PR. |
| **Strict Issue-to-PR Traceability & Git History** | BM 321 Sprint 3 explicitly evaluates individual commit histories and repository integrity. | **No Force Push / Mandatory Issue Links:** All 7 members commit on dedicated `feature/*`, `role/*`, or `qa/*` branches using `Closes #IssueID` in PR descriptions without rewriting shared history. | All Team Members & `@Noct-0` | Intact commit graph and GitHub Issue-to-PR cross-links. |
| **End-to-End API & UI Contract Alignment** | Frontend portals, backend endpoints, and DB enums (`IN_TRANSIT` / `EN_ROUTE`, RBAC tokens) need synchronized schemas. | **Contract-First Verification:** Expose FastAPI OpenAPI `/docs` and enforce full E2E Pytest workflows (`US-01` -> `US-02` -> `US-03` -> `US-04` -> `US-05` -> `US-10`). | `@kaanklnc`, `@ulasbalci0653` & `@clickOMorphism` | Passing E2E integration suite (`test_e2e_sprint3_flow.py`) & Docker smoke checks. |

---

## 2. Sprint 3 Ceremony Records

### 2.1 Ceremony 1: Sprint 3 Kickoff & Task Distribution Meeting
* **Date & Time:** November 29, 2026 | 23:00 – 23:13:53 (13 minutes 53 seconds)
* **Platform:** Microsoft Teams
* **Moderator (Scrum Master):** Mustafa Çebin (`@Noct-0`)
* **Attendees:**
  * Kaan Kılınç (230204047) — Product Owner & Requirements Engineer *(Sprint 3 Focus: Frontend & UI Lead)* (`@kaanklnc`)
  * Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach *(Sprint 3 Cross-Role Focus: Backend Developer)* (`@Noct-0`)
  * Onur Şahin (230201030) — Quality Assurance & Test Automation Engineer *(Sprint 3 Focus: QA & Test Lead)* (`@clickOMorphism`)
  * Hüseyin Zor (230204042) — Lead Software Architect & Technical Lead *(Sprint 3 Focus: Database Lead)* (`@kurdoglu25`)
  * Berke Coşkuner (230201062) — DevOps & CI/CD Infrastructure Engineer *(Sprint 3 Focus: CI/CD, Docker, Deployment & Release)* (`@CoskunerBerke`)
  * Mirza Akgöz (230201005) — Lead Software Architect & Technical Lead *(Sprint 3 Focus: Database & Integrity)* (`@akgozmirza`)
  * Ulaş Balcı (260201301) — Implementation & Integration Engineer *(Sprint 3 Focus: Backend Lead)* (`@ulasbalci0653`)  
  *(All 7 members present)*

#### Agenda & Key Decisions:
1. **BM 321 Sprint 3 Mandatory Deliverables (25% Grade Weight, Deadline December 14, 2026, 23:59):** Confirmed all core rubric deliverables — first working version of the MVP (`v0.3.0-mvp`), automated GitHub Actions CI pipeline, automated unit tests achieving `>= 50%` code coverage (team target: `75%–85%`), intact individual Git commit/PR/Issue history across all 7 members, and deployed/Docker-runnable system.
2. **MVP Scope Locked at 6 Must-Have User Stories (36 Story Points):** Selected `US-01`, `US-02`, `US-03`, `US-04`, `US-05`, and `US-10` from the AFLOS Refined Product Backlog to form a complete end-to-end disaster logistics workflow (`Aid Request -> Triage Scoring -> Map Visualization -> Warehouse Capacity Check -> Dispatch Order -> Carrier Delivery`).
3. **Named Roles Preserved Across Cross-Role Collaboration:** Confirmed that every team member keeps their official BM 321 course role (per the Semester Project Specification) while collaborating across Sprint 3 engineering work packages documented in `docs/agile/Sprint3_Ekip_Gorev_Dagitimi_ve_Yol_Haritasi.pdf`.
4. **GitHub Issue & Branch Mapping:** Mapped each work package to dedicated GitHub Issues (`#47`–`#55`) and independent `feature/*`, `role/*`, or `qa/*` branches so individual contributions remain cleanly auditable.
5. **4-Phase Delivery Schedule Aligned:** Confirmed execution milestones across Architecture/DB/CI Skeleton (Week 1), Core Business Logic/APIs/UI (Week 2), Unit Testing/QA/Integration (Week 3), and Cloud Deployment / `v0.3.0-mvp` Release Tag / Microsoft Teams Submission (Delivery Week: Dec 8 – Dec 14).

#### Task Distribution & Assigned GitHub Issues:
| Tracking Issue | Deliverable / Work Package Summary | Official BM 321 Role (Sprint 3 Focus) | Primary Owner | Verified Delivery Status / PR Reference |
|---|---|---|---|---|
| **[#47](https://github.com/CoskunerBerke/AFLOS/issues/47)** | `US-04` Dispatch Orders (`POST /api/v1/dispatch`), `US-05` Mission Status (`PATCH /api/v1/missions/{id}/status`), `US-10` Warehouse `m³` Capacity Control & RBAC Middleware | Scrum Master *(Cross-Role: Backend Developer)* | Mustafa Çebin (`@Noct-0`) | **Closed** — Merged via [PR #56](https://github.com/CoskunerBerke/AFLOS/pull/56) (Dec 7) |
| **[#48](https://github.com/CoskunerBerke/AFLOS/issues/48)** | Responsive Next.js/React MVP Web Client, Leaflet.js/OSM Map (`US-03`), Intake Form (`US-01`), Triage/Dispatch Panel (`US-02`, `US-04`), Field Panel (`US-05`) & Warehouse Cards (`US-10`) | Product Owner *(Frontend & UI Lead)* | Kaan Kılınç (`@kaanklnc`) | **Closed** — Merged via [PR #63](https://github.com/CoskunerBerke/AFLOS/pull/63) (Dec 9) |
| **[#49](https://github.com/CoskunerBerke/AFLOS/issues/49)** | `US-01` Aid Request Ingestion API (`POST /api/v1/requests`), `US-02` Algorithmic Triage (`TriageService`), `US-03` GeoJSON Map Layers (`GET /api/v1/map/layers`) & Swagger/OpenAPI `/docs` | Implementation & Integration Engineer *(Backend Lead)* | Ulaş Balcı (`@ulasbalci0653`) | **Closed** — Merged via [PR #57](https://github.com/CoskunerBerke/AFLOS/pull/57) (Dec 7) |
| **[#50](https://github.com/CoskunerBerke/AFLOS/issues/50)** | PostgreSQL + PostGIS Schema Parity, SQLAlchemy ORM Models & Alembic Migrations (`alembic upgrade head`) | Lead Software Architect *(Database Lead)* | Hüseyin Zor (`@kurdoglu25`) | **Closed** — Merged via [PR #64](https://github.com/CoskunerBerke/AFLOS/pull/64) (Dec 9) |
| **[#51](https://github.com/CoskunerBerke/AFLOS/issues/51)** | Pytest Unit, API Integration & E2E Workflow Test Suite, `>= 50%` Coverage Gate (`--cov-fail-under=50`) & Test Report | QA & Test Automation Engineer *(QA & Test Lead)* | Onur Şahin (`@clickOMorphism`) | **Closed** — Merged via [PR #62](https://github.com/CoskunerBerke/AFLOS/pull/62) (Dec 9; **59/59 passed, 88% cov**) |
| **[#52](https://github.com/CoskunerBerke/AFLOS/issues/52)** | GitHub Actions CI Pipeline (`.github/workflows/ci.yml`), Dockerfiles & `docker-compose.yml`, Render & Vercel Live Deployment Config | DevOps & CI/CD Engineer *(CI/CD, Docker & Server)* | Berke Coşkuner (`@CoskunerBerke`) | **Closed** — Merged via [PR #58](https://github.com/CoskunerBerke/AFLOS/pull/58), [PR #60](https://github.com/CoskunerBerke/AFLOS/pull/60), [PR #65](https://github.com/CoskunerBerke/AFLOS/pull/65) (Dec 7–9) |
| **[#53](https://github.com/CoskunerBerke/AFLOS/issues/53)** | Sprint 3 RACI Matrix (`raci_matrix_sprint3.md`), Ceremonies (`sprint3_ceremonies.md`), Impediment Log (`sprint3_impediment_log.md`) & Board Flow | Scrum Master & Agile Process Coach | Mustafa Çebin (`@Noct-0`) | **In Progress** — Updated Dec 9 |
| **[#54](https://github.com/CoskunerBerke/AFLOS/issues/54)** | Final DoD Verification, `v0.3.0-mvp` Release Tag, `sprint3_submission_manifest.md` & Microsoft Teams Submission | Steering & Delivery Committee *(PO, SM & DevOps)* | Kaan Kılınç, Mustafa Çebin & Berke Coşkuner | **Open** — Scheduled prior to Dec 14, 23:59 |
| **[#55](https://github.com/CoskunerBerke/AFLOS/issues/55)** | Deterministic MVP Seed Data (`seeds.py`: 5 warehouses, 20 requests, 5 vehicles, 10 needs), Concurrency Row Locks & Relational Integrity | Lead Software Architect *(Database & Integrity)* | Mirza Akgöz (`@akgozmirza`) | **Closed** — Merged via [PR #46](https://github.com/CoskunerBerke/AFLOS/pull/46) (Dec 2) |

#### MVP Story Point Allocation Summary (36 Story Points):
| Story ID | User Story Title | SP | Assigned Owners | MVP Status |
| :---: | :--- | :---: | :--- | :---: |
| **US-01** | Citizen Aid Request Intake | 5 | Kaan (PO/FE) + Ulaş (Impl/BE) | Core MVP |
| **US-02** | Algorithmic Triage & Priority Scoring | 5 | Ulaş (Impl/BE) + Onur (QA) | Core MVP |
| **US-03** | GIS Operational Map View (Requests & Warehouses) | 8 | Kaan (PO/FE) + Ulaş (Impl/BE) | Core MVP |
| **US-04** | Digital Dispatch Order Creation | 5 | Mustafa (SM/BE) + Kaan (PO/FE) | Core MVP |
| **US-05** | Real-Time Carrier Mission Status Updates | 8 | Mustafa (SM/BE) + Kaan (PO/FE) | Core MVP |
| **US-10** | Warehouse Slot Capacity & Volume (`m³`) Control | 5 | Mirza & Hüseyin (Arch/DB) + Mustafa (SM/BE) | Core MVP |
| **TOTAL** | **6 Core Must-Have User Stories** | **36 SP** | **All 7 Team Members** | **Sprint 3 Scope** |

---

### 2.2 Sprint 3 Async Stand-up / Check-in Sync Summary (Nov 30 – Dec 9, 2026)

Between November 30 and December 9, 2026, daily status tracking, peer reviews, and integration sequencing were conducted asynchronously through Microsoft Teams / WhatsApp channels and GitHub Pull Request threads (moderated by Scrum Master `@Noct-0`):

| Team Member (Official Role & Sprint 3 Focus) | Completed Verified Deliverables | In Progress / Planned Next | Blockers / Impediments |
|---|---|---|---|
| **Kaan Kılınç** *(Product Owner / Frontend Lead)* | Implemented Next.js/React MVP web client, Leaflet GIS map, citizen/coordinator/field/warehouse portals (`Issue #48`, `PR #63`). | Jointly finalize `Issue #54` submission manifest and E2E product acceptance sign-off. | None. |
| **Mustafa Çebin** *(Scrum Master / Cross-Role BE)* | Delivered `US-04` dispatch, `US-05` mission status, `US-10` capacity APIs & RBAC (`Issue #47`, `PR #56`); authored Sprint 3 Agile docs (`Issue #53`). | Submit `Issue #53` PR (`docs/agile/*`) and support `Issue #54` Teams submission package. | `IMP-S3-02` resolved (Dec 7). |
| **Onur Şahin** *(QA & Test Automation Engineer)* | Built E2E workflow suite (`test_e2e_sprint3_flow.py`), enforced `>= 50%` coverage gate, verified **59/59** tests at **88%** coverage (`Issue #51`, `PR #62`). | Support regression checks before cutting `v0.3.0-mvp`. | None. |
| **Hüseyin Zor** *(Lead Architect / DB Lead)* | Delivered PostgreSQL + PostGIS schema parity, SQLAlchemy models, and Alembic migration scripts/tests (`Issue #50`, `PR #64`). | Verify DB migration readiness for cloud/Docker demo. | None. |
| **Berke Coşkuner** *(DevOps & CI/CD Engineer)* | Configured GitHub Actions CI (lint, pytest, coverage gate, Docker smoke test, FE wiring), Render & Vercel configs (`Issue #52`, `PR #58`, `#60`, `#65`). | Configure cloud PostgreSQL (`DATABASE_URL`) + `AFLOS_CORS_ORIGINS` if using Vercel, cut `v0.3.0-mvp` tag (`Issue #54`). | `IMP-S3-04` documented & monitored (Dec 8). |
| **Mirza Akgöz** *(Lead Architect / DB & Integrity)* | Delivered deterministic `seeds.py`, row-level concurrency locks, and relational integrity tests (`Issue #55`, `PR #46`). | Support DB integrity verification during final demo prep. | None. |
| **Ulaş Balcı** *(Implementation & Integration / BE Lead)* | Implemented `US-01` intake, `US-02` `TriageService`, `US-03` GeoJSON map layers & OpenAPI `/docs`, and unified shared router/app bootstrap (`Issue #49`, `PR #57`). | Assist with final API/demo verification under `Issue #54`. | `IMP-S3-01`, `IMP-S3-02`, `IMP-S3-03` resolved (Dec 7). |

---

### 2.3 Sprint 3 Retrospective & Action Items for Final Submission (Week 10 — 40%)

As MVP implementation reached completion by December 9, the team reviewed Sprint 3 technical lessons and recorded concrete readiness actions ahead of both the **Sprint 3 deadline (Dec 14, 2026)** and the **BM 321 Final Submission (Week 10 — 40% weight)**:

| Retrospective Finding (Sprint 3) | Concrete Action Item for Sprint 3 Close & Week 10 Final Submission | Target Owner(s) |
|---|---|---|
| **Shared Bootstrap Synchronization (`IMP-S3-02`):** Parallel backend branches modified the same 10 bootstrap files (`main.py`, `deps.py`, `router.py`, etc.). | Freeze shared router/entrypoint edits early via a single skeleton PR before parallel feature branches start. | `@Noct-0` & `@ulasbalci0653` |
| **CI Dependency & Script Hygiene (`IMP-S3-01`):** A typo (`httpx2`) went unnoticed until Python tests were wired into CI. | Keep CI test/lint gates active from Day 1 of every sprint so malformed dependencies fail immediately on push. | `@CoskunerBerke` & `@clickOMorphism` |
| **Serverless `/tmp` Persistence & CORS (`IMP-S3-04`):** Evaluating Vercel deployment highlighted stateless `/tmp` SQLite resets and CORS restrictions. | Attach persistent PostgreSQL (`DATABASE_URL`) and configure `AFLOS_CORS_ORIGINS` for cloud demos while keeping one-command `docker compose up --build` (Week 10 requirement) verified. | `@CoskunerBerke` |
| **Week 10 Final Submission Readiness (40% Grade Weight):** Rubric requires one-command Docker startup, E2E test report, SonarQube static-code/technical-debt report, and live architectural defense. | Plan Week 10 SonarQube static-code analysis setup, maintain `docs/testing/` automated E2E evidence, and align C4/UML documentation with implemented code before jury defense. | `@clickOMorphism`, `@kurdoglu25`, `@akgozmirza` & Whole Team |

* **Upcoming Ceremony — Pre-Submission DoD Verification & Release Sign-Off (Before Dec 14, 2026, 23:59):** Final joint check under `Issue #54` (`@kaanklnc`, `@Noct-0`, `@CoskunerBerke`) to confirm live deployment accessibility, cut the official `v0.3.0-mvp` GitHub Release tag on `main`, finalize `docs/submissions/sprint3_submission_manifest.md`, and complete Microsoft Teams submission.

---

## 3. GitHub Projects Board Flow, Process Metrics & DoD Tracking

### 3.1 Board Progression Workflow & Git-Flow Note
* **`Todo`:** Scoped Sprint 3 issues (`#47`–`#55`) created and assigned at the Nov 29 Kickoff meeting.
* **`In Progress`:** Owner implements code/tests/docs on a dedicated `feature/*`, `role/*`, or `qa/*` branch without direct commits to `main`.
* **`In Review`:** Pull Request opened with explicit `Closes #IssueID` reference, triggering automated `ruff`, `pytest --cov-fail-under=50`, and Docker Compose CI validation. *(Sprint 3 PRs targeting `main` were immediately synchronized into `develop` — e.g., `3fded5a`, `1a663f7` — keeping both integration branches aligned).*
* **`Done`:** PR merged after CI pass and peer review; associated tracking issue closed.

### 3.2 Sprint 3 Progress Metrics (As of December 9, 2026)
* **Issue Completion:** **7 of 9** Sprint 3 issues closed (`#47`, `#48`, `#49`, `#50`, `#51`, `#52`, `#55`); remaining open items are `#53` (Agile governance docs) and `#54` (final `v0.3.0-mvp` release & Teams submission).
* **Pull Requests Merged:** `PR #46`, `PR #56`, `PR #57`, `PR #58`, `PR #60`, `PR #62`, `PR #63`, `PR #64`, and `PR #65`.
* **Automated Test & Coverage Status:** **59 / 59** Pytest tests passing with **88%** total code coverage (exceeding both the `>= 50%` BM 321 threshold and the team's `75%–85%` target).

### 3.3 Sprint 3 Definition of Done (DoD) Checklist
- [x] **1. Independent Branch & PR Discipline:** Team members worked in isolated feature/role/QA branches and merged via Pull Requests without rewriting repository history.
- [x] **2. Green CI Pipeline:** GitHub Actions CI passes lint, backend tests, coverage gate, Docker Compose smoke checks, and frontend checks.
- [x] **3. Automated Test Coverage (`>= 50%`):** Pytest coverage verified at **88%** (`docs/testing/sprint3_test_and_coverage_report.md`).
- [x] **4. Single-Command Startup:** Full stack runs cleanly via `docker compose up --build` and is verified in CI.
- [x] **5. End-to-End MVP Flow:** Complete workflow (`Aid Request -> Triage Score -> Warehouse Capacity Check -> Dispatch Order -> Mission Delivery`) verified via `test_e2e_sprint3_flow.py` and UI integration.
- [ ] **6. `v0.3.0-mvp` Release Tag & Teams Submission (`Issue #54`):** Cut `v0.3.0-mvp` tag on `main`, attach live demo URL, finalize submission manifest, and submit on Microsoft Teams before December 14, 2026, 23:59.

---
*Document Recorded by: Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
