# SENG 321 — Sprint 3: RACI Responsibility Matrix

**Project Title:** AFLOS — Disaster Logistics & Aid Coordination System  
**Course:** SENG 321 (BM 321) — Software Engineering Project  
**Sprint:** Sprint 3 — MVP, CI/CD & Automated Unit Testing (Weight: 25%)  
**Submission Deadline:** December 14, 2026, 23:59  
**Target Release Tag:** `v0.3.0-mvp`  
**Role / Document Owner:** Scrum Master & Agile Process Coach — **Mustafa Çebin (230201024)** (`@Noct-0`)  
**Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Tracking Issue:** [Issue #53](https://github.com/CoskunerBerke/AFLOS/issues/53)

---

## 1. Team Composition & Role Distribution (7-Member Engineering Team)

In strict accordance with the **BM 321 Software Engineering Semester Team Project Specification and Assessment Rubric** (*"Every student must hold a named role and provide verifiable individual contributions... Teams may collaborate across roles, but role ownership remains visible in the RACI matrix and project repository"*), every team member retains their official named course role while collaborating across Sprint 3 MVP implementation streams:

| # | Team Member | Student Number | Official BM 321 Role | Sprint 3 Implementation Focus | GitHub Username / Handle |
|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | **Product Owner & Requirements Engineer** | Frontend & UI Lead *(Next.js/React, Leaflet GIS Map, Citizen/Coordinator/Field/Warehouse Screens)* | [`@kaanklnc`](https://github.com/kaanklnc) |
| 2 | **Mustafa Çebin** | 230201024 | **Scrum Master & Agile Process Coach** | Cross-Role Backend Developer *(Dispatch `US-04`, Mission Status `US-05`, Capacity `US-10`, RBAC)* & Agile Governance (`Issue #53`) | [`@Noct-0`](https://github.com/Noct-0) |
| 3 | **Onur Şahin** | 230201030 | **Quality Assurance & Test Automation Engineer** | QA & Test Lead *(Pytest Unit, API & E2E Test Suite, Mock Infrastructure, `>= 50%` Coverage Gate & Report)* | [`@clickOMorphism`](https://github.com/clickOMorphism) |
| 4 | **Hüseyin Zor** | 230204042 | **Lead Software Architect & Technical Lead** | Database Lead *(PostgreSQL + PostGIS Schema Parity, SQLAlchemy ORM Models, Alembic Migrations)* | [`@kurdoglu25`](https://github.com/kurdoglu25) |
| 5 | **Berke Coşkuner** | 230201062 | **DevOps & CI/CD Infrastructure Engineer** | CI/CD Pipeline, Dockerfiles & Compose, Cloud Deployment (Render/Vercel), `v0.3.0-mvp` Release Tag | [`@CoskunerBerke`](https://github.com/CoskunerBerke) |
| 6 | **Mirza Akgöz** | 230201005 | **Lead Software Architect & Technical Lead** | Database & Integrity *(Deterministic Seed Data `seeds.py`, Concurrency/Capacity Locks, Relational Integrity)* | [`@akgozmirza`](https://github.com/akgozmirza) |
| 7 | **Ulaş Balcı** | 260201301 | **Implementation & Integration Engineer** | Backend Lead *(FastAPI Intake `US-01`, Algorithmic Triage `US-02`, Map Layers `US-03`, Swagger/OpenAPI `/docs`)* | [`@ulasbalci0653`](https://github.com/ulasbalci0653) |

*(Note on Submission Oversight: Official Sprint 3 DoD verification, `v0.3.0-mvp` release tagging, and Microsoft Teams submission under [Issue #54](https://github.com/CoskunerBerke/AFLOS/issues/54) are jointly validated by the 3-member Steering & Delivery Committee consisting of Product Owner **Kaan Kılınç**, Scrum Master **Mustafa Çebin**, and DevOps Engineer **Berke Coşkuner**.)*

---

## 2. RACI Definitions & Governance Rules

* **R (Responsible):** The specialist who actively authors, implements, tests, or submits the deliverable.
* **A (Accountable):** The **single** role holding ultimate decision authority, approval sign-off, and final accountability for the row.  
  *(Governance Invariant: Exactly **ONE** `A` or `R/A` per row and at least **ONE** `R` or `R/A` per row — zero dual-accountability ambiguity).*
* **C (Consulted):** Subject-matter experts providing technical input, schema/API validation, or peer review feedback.
* **I (Informed):** Team members notified of progress, merged baselines, and integration readiness.
* **R/A:** Designated owner who both directly executes the task and holds single accountability for its completion.

---

## 3. Sprint 3 RACI Responsibility Matrix

> **Sprint 3 Scope:** First Working MVP (`US-01`, `US-02`, `US-03`, `US-04`, `US-05`, `US-10` — 36 Story Points), PostgreSQL/PostGIS & Alembic Migrations, Automated GitHub Actions CI Pipeline, Pytest Unit/API/E2E Suite with `>= 50%` Coverage Gate, Docker Compose & Cloud Deployment, Intact Git History, Official `v0.3.0-mvp` Release Tag, and Microsoft Teams Submission.

### Category 1: Database Architecture, PostGIS & Data Integrity
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S3-ACT-01** | PostgreSQL + PostGIS schema parity & SQLAlchemy ORM models (`AidRequest`, `TriageScore`, `Warehouse`, `InventoryItem`, `DispatchOrder`, `Vehicle`) | I | C | I | **R/A** | I | C | C |
| **S3-ACT-02** | Alembic database migrations & versioning (`alembic upgrade head`; Issue `#50`, PR `#64`) | I | C | I | **R/A** | C | C | C |
| **S3-ACT-03** | Deterministic demo & test seed data (`seeds.py`: 5 warehouses, 20 requests, 5 vehicles, 10 needs; Issue `#55`, PR `#46`) | C | C | C | C | I | **R/A** | C |
| **S3-ACT-04** | Concurrency/capacity row locks, transaction isolation & relational integrity (`US-10` DB layer; Issue `#55`, PR `#46`) | I | C | C | C | I | **R/A** | C |

### Category 2: Core MVP Backend & Security (FastAPI)
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S3-ACT-05** | `US-01` Aid Request Ingestion API (`POST /api/v1/requests`, Pydantic validation, tracking codes; Issue `#49`, PR `#57`) | C | I | C | C | I | I | **R/A** |
| **S3-ACT-06** | `US-02` Algorithmic Triage & Priority Scoring Engine (`TriageService`, 0–100 deterministic score; Issue `#49`, PR `#57`) | C | I | R | C | I | I | **R/A** |
| **S3-ACT-07** | `US-03` GeoJSON Operational Map Layers API (`GET /api/v1/map/layers`; Issue `#49`, PR `#57`) | C | I | C | C | I | C | **R/A** |
| **S3-ACT-08** | FastAPI Swagger / OpenAPI (`/docs`) interactive API documentation maintenance (Issue `#49`, PR `#57`) | C | C | C | I | I | I | **R/A** |
| **S3-ACT-09** | `US-04` Digital Dispatch Order API (`POST /api/v1/dispatch`, slot booking, stock/need allocation; Issue `#47`, PR `#56`) | C | **R/A** | C | C | I | C | C |
| **S3-ACT-10** | `US-05` Carrier Mission Status Lifecycle API (`PATCH /api/v1/missions/{id}/status`, timestamps & handover proof; Issue `#47`, PR `#56`) | C | **R/A** | C | C | I | I | C |
| **S3-ACT-11** | `US-10` Warehouse Slot & Cubic-Meter (`m³`) Capacity Control Service (`/api/v1/warehouses/*`; Issue `#47`, PR `#56`) | C | **R/A** | C | C | I | R | C |
| **S3-ACT-12** | Role-Based Access Control (RBAC) & Authentication (`POST /api/v1/auth/token`, Bearer JWT & `X-API-Key`; Issue `#47`, PR `#56`) | C | **R/A** | C | C | I | I | C |

### Category 3: Core MVP Frontend & Leaflet GIS UI (Next.js / React)
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S3-ACT-13** | `US-01` Responsive Citizen Aid Request Form (category, urgency, headcount, coordinates; Issue `#48`, PR `#63`) | **R/A** | I | C | I | I | I | C |
| **S3-ACT-14** | `US-03` Operational Center GIS Map (Leaflet.js / OpenStreetMap, filterable request & warehouse layers; Issue `#48`, PR `#63`) | **R/A** | I | C | I | I | C | C |
| **S3-ACT-15** | `US-02` & `US-04` Coordinator Triage Review & One-Click Dispatch Assignment Panel (Issue `#48`, PR `#63`) | **R/A** | C | C | I | I | I | C |
| **S3-ACT-16** | `US-05` Field Team Mission Status Panel & `US-10` Read-Only Warehouse Occupancy Cards (Issue `#48`, PR `#63`) | **R/A** | C | C | I | I | C | I |

### Category 4: CI/CD Pipeline, Containerization & Live Deployment (DevOps)
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S3-ACT-17** | GitHub Actions CI Pipeline (`.github/workflows/ci.yml`: lint, pytest, `>= 50%` coverage gate, Docker smoke test, frontend build; Issue `#52`, PR `#58`, `#65`) | C | I | C | I | **R/A** | I | C |
| **S3-ACT-18** | Docker Container Architecture (FE/BE `Dockerfile` & `docker-compose.yml` + PostGIS one-command startup; Issue `#52`, PR `#58`, `#65`) | C | I | C | C | **R/A** | C | C |
| **S3-ACT-19** | Live Demo Cloud Deployment (Vercel / Render config, environment setup & verified access link; Issue `#52`, PR `#58`, `#60`) | C | C | C | C | **R/A** | C | C |

### Category 5: Automated Testing, Code Coverage (>= 50%) & QA
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S3-ACT-20** | Automated Pytest Unit, API Integration & E2E Workflow Test Suite (Issue `#51`, PR `#62`) | I | C | **R/A** | C | C | C | C |
| **S3-ACT-21** | Code Coverage Gate (`pytest --cov=app --cov-fail-under=50`; verified **88%** coverage, **59/59** passed) & QA Report (`docs/testing/sprint3_test_and_coverage_report.md`; Issue `#51`, PR `#62`) | I | C | **R/A** | I | R | I | C |
| **S3-ACT-22** | End-to-End MVP Functional Acceptance & Definition of Done (DoD) Product Sign-Off | **A** | C | R | I | C | C | C |

### Category 6: Agile Governance, Git Hygiene & Formal Course Submission
| Task ID | Deliverable / Engineering Activity | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **S3-ACT-23** | Sprint 3 Agile Governance Docs (`raci_matrix_sprint3.md`, `sprint3_ceremonies.md`, `sprint3_impediment_log.md`) & GitHub Projects Board Administration (Issue `#53`) | C | **R/A** | C | C | C | C | C |
| **S3-ACT-24** | Git-Flow Branching Enforcement, Intact Commit History & Peer-Reviewed PR Discipline *(DevOps enforces branch/CI protection `R/A`; Scrum Master monitors board/PR cadence; all 7 members contribute individually `R`)* | R | R | R | R | **R/A** | R | R |
| **S3-ACT-25** | Official `v0.3.0-mvp` Release Tag, Sprint 3 Submission Manifest (`docs/submissions/sprint3_submission_manifest.md`) & Microsoft Teams Delivery (Issue `#54`) | R | R | C | I | **R/A** | I | I |

---

## 4. User Story Traceability RACI (36 Story Points — 6 Must-Have MVP Stories)

For rubric traceability across the 6 core Must-Have User Stories selected from the AFLOS Refined Product Backlog:

| Story ID | User Story Title | SP | Kaan (PO/FE) | Mustafa (SM/BE) | Onur (QA) | Hüseyin (Arch/DB) | Berke (DevOps) | Mirza (Arch/DB) | Ulaş (Impl/BE) |
|---|---|---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **US-01** | Citizen Aid Request Intake | 5 | **R/A** | I | C | C | I | I | R |
| **US-02** | Algorithmic Triage & Priority Scoring | 5 | C | I | R | C | I | I | **R/A** |
| **US-03** | GIS Operational Map View (Requests & Warehouses) | 8 | **R/A** | I | C | C | I | C | R |
| **US-04** | Digital Dispatch Order Creation | 5 | R | **R/A** | C | C | I | C | C |
| **US-05** | Real-Time Carrier Mission Status Updates | 8 | R | **R/A** | C | C | I | I | C |
| **US-10** | Warehouse Slot Capacity & Volume (`m³`) Control | 5 | C | **R/A** | C | R | I | R | C |

---

## 5. Role Ownership & Execution Summary

In alignment with the BM 321 rubric policy allowing cross-role technical collaboration while preserving named-role ownership:

* **Product Owner & Requirements Engineer (`@kaanklnc` — Kaan Kılınç):** Holds single accountability (`A`) for functional scope (`US-01`–`US-10`), Next.js/React MVP web client, Leaflet GIS map (`Issue #48` / `PR #63`), and functional MVP DoD sign-off.
* **Scrum Master & Agile Process Coach (`@Noct-0` — Mustafa Çebin):** Holds single accountability (`A`) for Sprint 3 Agile governance, ceremonies, stand-up/retrospective tracking, impediment register, RACI matrix, GitHub Projects board administration (`Issue #53`), and cross-role backend delivery of dispatch orders (`US-04`), mission lifecycle (`US-05`), warehouse `m³` capacity control (`US-10`), and RBAC (`Issue #47` / `PR #56`).
* **Quality Assurance & Test Automation Engineer (`@clickOMorphism` — Onur Şahin):** Holds single accountability (`A`) for the automated Pytest unit, API integration, and E2E workflow suite, `>= 50%` coverage gate (**88%** achieved, **59/59** passed), and Sprint 3 Test & Coverage Report (`Issue #51` / `PR #62`).
* **Lead Software Architect & Technical Lead (`@kurdoglu25` — Hüseyin Zor):** Holds single accountability (`A`) for PostgreSQL + PostGIS schema parity, SQLAlchemy ORM modeling, and Alembic migrations (`Issue #50` / `PR #64`).
* **DevOps & CI/CD Infrastructure Engineer (`@CoskunerBerke` — Berke Coşkuner):** Holds single accountability (`A`) for GitHub Actions CI/CD, Docker Compose containerization, cloud deployment (`Issue #52` / `PR #58`, `#60`, `#65`), Git-Flow/branch protection enforcement, `v0.3.0-mvp` release tagging, and official Microsoft Teams submission (`Issue #54`).
* **Lead Software Architect & Technical Lead (`@akgozmirza` — Mirza Akgöz):** Holds single accountability (`A`) for deterministic seed data (`seeds.py`), concurrency/capacity row locks, and relational integrity (`Issue #55` / `PR #46`).
* **Implementation & Integration Engineer (`@ulasbalci0653` — Ulaş Balcı):** Holds single accountability (`A`) for cross-component backend API integration covering citizen request ingestion (`US-01`), deterministic triage scoring (`US-02`), GeoJSON map layer endpoints (`US-03`), and FastAPI Swagger/OpenAPI documentation (`Issue #49` / `PR #57`).

---
*Document Maintained by: Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
