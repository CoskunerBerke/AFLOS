# SENG 321 — Sprint 4 (Final Submission): Agile Ceremonies & Process Governance

**Project Title:** AFLOS — Disaster Logistics & Aid Coordination System  
**Course:** SENG 321 (BM 321) — Software Engineering Project  
**Sprint:** Sprint 4 — Final Product, E2E Testing, SonarQube & Jury Defense (Weight: 40%)  
**Submission Deadline:** December 27, 2026, 23:59  
**Target Release Tag:** `v1.0.0`  
**Role / Document Owner:** Scrum Master & Agile Process Coach — **Mustafa Çebin (230201024)** (`@Noct-0`)  
**Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Tracking Issue:** [Issue #75](https://github.com/CoskunerBerke/AFLOS/issues/75)

---

## 1. Sprint 3 Retrospective Action Items & Verified Adoption in Sprint 4

Following the `v0.3.0-mvp` release on December 12, 2026, the team carried forward four concrete process actions from `docs/agile/sprint3_ceremonies.md` into Sprint 4:

| Area of Improvement | Lesson from Sprint 3 | Verified Adoption in Sprint 4 | Owner(s) | Verification Evidence |
|---|---|---|---|---|
| **Shared Bootstrap File Isolation** | Parallel Sprint 3 branches conflicted across 10 shared bootstrap files (`IMP-S3-02`). | Backend work packages kept new routers/schemas/services in separate files, limiting overlap between `#74` and `#73` to only 3 registration files (`router.py`, `schemas/__init__.py`, `services/__init__.py`) with zero changes to `models/entities.py` on `#74`. | `@Noct-0` & `@ulasbalci0653` | Cross-branch test merge verified locally (`99 passed, 93.32% cov`); `PR #77` merged cleanly (`9078dd8`). |
| **Day-1 CI & Static Quality Gates** | Dependency typos (`IMP-S3-01`) and missing static analysis needed automated enforcement. | Upgraded `.github/workflows/ci.yml` to a **6-job pipeline** adding frontend coverage artifacts, `SonarSource/sonarqube-scan-action@v9`, `Playwright E2E Workflow Tests`, Node 24 action upgrades, and `docker-compose.sonar.yml`. | `@CoskunerBerke` & `@akgozmirza` | `PR #78`, `PR #80`, `PR #82`, passing Actions Runs [`#161`](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851787819) and [`#162`](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851790010) (**6/6 jobs green**). |
| **Single-Command Docker & Cloud Reliability** | Serverless `/tmp` fallback & CORS limits (`IMP-S3-04`) plus flaky `:3000` startup in CI needed hardening. | Added Sprint 4 endpoint smoke checks (`PR #78`), an explicit frontend NGINX `:3000` readiness wait loop (`d0d60f1` in `PR #79`), and a `frontend` container healthcheck in `docker-compose.yml` (`PR #82`), keeping `docker compose up --build` and `https://aflos.vercel.app` stable. | `@CoskunerBerke` & `@kurdoglu25` | `IMP-S4-01` resolved Dec 24; Docker smoke job passed on Runs `#150`–`#162`. |
| **Final Rubric Readiness (E2E, SonarQube, Defense)** | Week 10 (40%) requires E2E test evidence, SonarQube technical debt report, aligned C4/UML diagrams, and jury defense dossiers. | Delivered Playwright E2E suite (`PR #81`, wired into CI via `PR #82`), SonarQube debt report + `locks.py`/`integrity.py` refactor (`PR #80`), C4/UML + 9 SVGs + architecture defense (`PR #79`), and jury demo guide on `feature/issue72-sprint4-frontend-po`. | Whole Team | Merged PRs `#77`–`#82` and ready-to-merge branches `#72`, `#73`. |

---

## 2. Sprint 4 Ceremony Records

### 2.1 Ceremony 1: Sprint 4 Kickoff, Task Distribution & Progress Review Meeting
* **Date & Time:** December 20, 2026 | 23:00 – 23:16 (16 minutes)
* **Platform:** Microsoft Teams
* **Moderator (Scrum Master):** Mustafa Çebin (`@Noct-0`)
* **Attendees:**
  * Kaan Kılınç (230204047) — Product Owner & Requirements Engineer *(Sprint 4 Focus: Frontend Lead & PO)* (`@kaanklnc`)
  * Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach *(Sprint 4 Cross-Role Focus: Backend Dev & Scrum Master)* (`@Noct-0`)
  * Onur Şahin (230201030) — Quality Assurance & Test Automation Engineer *(Sprint 4 Focus: QA & Automated E2E Test Lead)* (`@clickOMorphism`)
  * Hüseyin Zor (230204042) — Lead Software Architect & Technical Lead *(Sprint 4 Focus: Lead Architect & DB Lead)* (`@kurdoglu25`)
  * Berke Coşkuner (230201062) — DevOps & CI/CD Infrastructure Engineer *(Sprint 4 Focus: DevOps, SonarQube & Release Lead)* (`@CoskunerBerke`)
  * Mirza Akgöz (230201005) — Lead Software Architect & Technical Lead *(Sprint 4 Focus: SonarQube Analysis, Technical Debt & DB)* (`@akgozmirza`)
  * Ulaş Balcı (260201301) — Implementation & Integration Engineer *(Sprint 4 Focus: Backend Lead)* (`@ulasbalci0653`)  
  *(All 7 team members present)*

#### Agenda & Key Decisions:
1. **BM 321 Final Submission Requirements (40% Grade Weight, Deadline December 27, 2026, 23:59):** Confirmed all four mandatory deliverables — (a) fully functional software launched via single-command `docker compose up --build`, (b) automated integration and E2E test reports, (c) SonarQube static code analysis and technical debt reports, and (d) live product demonstration and architectural defense before the jury — plus complete Teams submission links and intact Git history.
2. **Task Distribution Across All 7 Members (`#69`–`#76`):** Formally assigned each team member's concrete Sprint 4 deliverables, PR targets, and defense documentation ownership under Milestone `#4` (*Sprint 4 - Final Product, E2E Testing, SonarQube & Jury Defense*).
3. **Current Project Progress & Status Review:** Reviewed the working `v0.3.0-mvp` baseline (`main` & `develop` synchronized post-`PR #68` single-domain Vercel deployment) and evaluated remaining backend/frontend integration gaps (`auth/register`, `inventory/alerts`, `dashboard/summary`, `admin/audit-logs`, `vehicles`, `time-slots`, Warehouse `m³` UI).
4. **SonarQube Baseline Sequencing:** Agreed to keep feature branches isolated from `main`/`develop` until Berke configures baseline SonarQube scanning (`sonar-project.properties` and CI job), allowing Mirza to collect clean before/after technical debt measurements (`#70`).
5. **Final Week Cadence (Dec 20 – Dec 27):** Aligned on asynchronous progress tracking over Microsoft Teams/WhatsApp and GitHub PR threads, peer-reviewed merges into `develop`, final Docker + Vercel verification, `v1.0.0` release tagging, and pre-jury rehearsal.

#### Task Distribution & Assigned GitHub Issues (`#69`–`#76`):
| Tracking Issue | Deliverable / Work Package Summary | Official BM 321 Role (Sprint 4 Focus) | Primary Owner | Verified Delivery Status (As of Dec 26, 2026) |
|---|---|---|---|---|
| **[#69](https://github.com/CoskunerBerke/AFLOS/issues/69)** | `sonar-project.properties`, `docker-compose.sonar.yml`, CI `sonarqube-scan` & `e2e-tests` jobs, Node 24 / `@v9` upgrade, `frontend` healthcheck, final `docker compose up --build` & `aflos.vercel.app` check, `v1.0.0` release tag | DevOps & CI/CD Engineer *(SonarQube & Release Lead)* | Berke Coşkuner (`@CoskunerBerke`) | **Open (CI Complete)** — Merged via [PR #78](https://github.com/CoskunerBerke/AFLOS/pull/78) (Dec 24) and [PR #82](https://github.com/CoskunerBerke/AFLOS/pull/82) (Dec 25; 6-job CI & `main`/`develop` synced); final Docker check & `v1.0.0` tag pending `#72`/`#73`/`#75`. |
| **[#70](https://github.com/CoskunerBerke/AFLOS/issues/70)** | `docs/quality/sonarqube_technical_debt_report.md` (+ 5 screenshots) & `locks.py` / `integrity.py` refactor + 19 retry tests | Lead Software Architect *(SonarQube & DB)* | Mirza Akgöz (`@akgozmirza`) | **Closed** — Merged via [PR #80](https://github.com/CoskunerBerke/AFLOS/pull/80) (Dec 25; `locks.py` complexity `92 -> 56`, `100%` cov). |
| **[#71](https://github.com/CoskunerBerke/AFLOS/issues/71)** | Playwright E2E test suite (`frontend/e2e/`), Sprint 4 endpoint integration tests & `docs/testing/final_integration_and_e2e_report.md` | QA & Test Automation Engineer *(E2E Lead)* | Onur Şahin (`@clickOMorphism`) | **Closed** — Playwright suite merged via [PR #81](https://github.com/CoskunerBerke/AFLOS/pull/81) (Dec 25; `2/2` E2E passed in `6.09s`), synced into `develop` (`b226697`) and automated in CI ([PR #82](https://github.com/CoskunerBerke/AFLOS/pull/82)); written report & Git email tracked (`IMP-S4-03`). |
| **[#72](https://github.com/CoskunerBerke/AFLOS/issues/72)** | Live Citizen Registration, Warehouse `m³` UI, Admin Audit Log viewer, live vehicles/slots dropdowns, Frontend SonarQube cleanup, Vite chunking & Jury Demo Guide | Product Owner *(Frontend Lead & PO)* | Kaan Kılınç (`@kaanklnc`) | **Open (Ready on Branch)** — Pushed on `feature/issue72-sprint4-frontend-po` (`7ebc962`, Dec 25; green CI Run `#149`, 28 Vitest tests at `77.91%` cov). Pending PR merge. |
| **[#73](https://github.com/CoskunerBerke/AFLOS/issues/73)** | `POST /api/v1/auth/register` (T.C. check + migration `0002`), `GET /api/v1/inventory/alerts` (`US-11`), `GET /api/v1/dashboard/summary` & SonarQube hygiene | Implementation & Integration Engineer *(Backend Lead)* | Ulaş Balcı (`@ulasbalci0653`) | **Open (Ready on Branch)** — Pushed on `feature/sprint4-backend-core` (`e02247a`, Dec 22; 80/80 pytest ~92% cov standalone). Pending `develop` sync & PR merge (`IMP-S4-02`). |
| **[#74](https://github.com/CoskunerBerke/AFLOS/issues/74)** | `GET /api/v1/admin/audit-logs` (`US-10`), `GET /api/v1/vehicles` (+ `/{vehicle_id}`), `GET /api/v1/time-slots` (+ `/{slot_id}`) & 23 API/RBAC tests | Scrum Master *(Cross-Role: Backend Dev)* | Mustafa Çebin (`@Noct-0`) | **Closed** — Merged via [PR #77](https://github.com/CoskunerBerke/AFLOS/pull/77) (Dec 24; 82/82 pytest `92.67%` cov standalone). |
| **[#75](https://github.com/CoskunerBerke/AFLOS/issues/75)** | Sprint 4 RACI, ceremonies, impediment log, `sprint4_retrospective.md`, updated `CONTRIBUTIONS.md` & `final_submission_manifest.md` | Scrum Master & Agile Process Coach | Mustafa Çebin (`@Noct-0`) | **In Progress** — Updated Dec 26 ahead of Dec 27, 23:59. |
| **[#76](https://github.com/CoskunerBerke/AFLOS/issues/76)** | Alembic/PostGIS zero-drift verification (`alembic check`), C4/UML + 9 SVG alignment & `final_architecture_defense.md` (+ CI NGINX wait fix) | Lead Software Architect *(DB Lead)* | Hüseyin Zor (`@kurdoglu25`) | **Closed** — Merged via [PR #79](https://github.com/CoskunerBerke/AFLOS/pull/79) (Dec 25). |

---

### 2.2 Sprint 4 Async Stand-up / Check-in Sync Summary (Dec 21 – Dec 26, 2026)

Daily status updates, code reviews, and merge coordination were conducted asynchronously via Microsoft Teams, WhatsApp, and GitHub Pull Request threads (moderated by Scrum Master `@Noct-0`):

| Team Member (Official Role & Sprint 4 Focus) | Completed Verified Deliverables | In Progress / Planned Next (Before Dec 27, 23:59) | Blockers / Impediments |
|---|---|---|---|
| **Kaan Kılınç** *(Product Owner / Frontend Lead)* | Wired live Sprint 4 APIs, `AuditLogPanel.tsx`, Warehouse `m³` UI, SonarQube cleanup, Vite chunking (`<250 kB`), 28 Vitest tests (`77.91%` cov), and `final_demo_and_defense_guide.md` (`7ebc962`, Run `#149` green). | Open & merge PR from `feature/issue72-sprint4-frontend-po` into `develop` (`Closes #72`); lead live jury demo rehearsal. | None. |
| **Mustafa Çebin** *(Scrum Master / Cross-Role BE)* | Merged `admin/audit-logs` (`US-10`), `vehicles`, `time-slots` + 23 tests (`PR #77`, `#74`); created Milestone `#4` & Issues `#69`–`#76`; authored Sprint 4 Agile docs, retrospective, `CONTRIBUTIONS.md` & final submission manifest (`#75`). | Submit `#75` PR and finalize post-merge references ahead of `v1.0.0` tagging. | `IMP-S4-01` resolved (Dec 24); `IMP-S4-02` coordinated. |
| **Onur Şahin** *(QA & Test Automation Engineer)* | Merged Playwright E2E suite (`frontend/e2e/test_aflos_browser_flow.py`, `PR #81`, `2/2` E2E passed in `6.09s` on SQLite); now synced to `develop` (`b226697`) and automated in CI (`PR #82`). | Verify E2E against Docker/PostGIS, author `docs/testing/final_integration_and_e2e_report.md`, and align local Git author email. | `IMP-S4-03` partially resolved / monitored. |
| **Hüseyin Zor** *(Lead Architect / DB Lead)* | Verified zero Alembic/PostGIS drift (`test_alembic_migrations.py`), aligned C4/UML + SQL DDL + 9 SVGs, authored `final_architecture_defense.md`, fixed CI NGINX `:3000` readiness loop (`PR #79`, `#76`). | Re-verify `alembic check` after Ulaş's `0002` migration merges; defend architecture before jury. | None. |
| **Berke Coşkuner** *(DevOps, SonarQube & Release)* | Merged `sonar-project.properties`, `docker-compose.sonar.yml`, frontend coverage, CI `sonarqube-scan` & Docker checks (`PR #78`); synced `PR #81` into `develop` (`b226697`), upgraded CI to 6 jobs with Playwright E2E, Node 24 / `@v9` actions & `frontend` healthcheck (`PR #82`); approved/merged `PR #77` & synced `main`/`develop`. | Run final clean `docker compose up --build` & `https://aflos.vercel.app` check after `#72`/`#73`/`#75` merge; cut `v1.0.0` release tag (`#69`). | None. |
| **Mirza Akgöz** *(Lead Architect / SonarQube & DB)* | Authored `sonarqube_technical_debt_report.md` + 5 screenshots; refactored `locks.py` (`92 -> 56`, `100%` cov) & `integrity.py` (`11 -> 8`); added 19 retry tests (`105 passed, 95% cov` on `develop`, `PR #80`, `#70`). | Present SonarQube debt metrics & known retry caveat during jury Q&A. | `IMP-S4-04` mitigated & documented. |
| **Ulaş Balcı** *(Implementation / Backend Lead)* | Implemented `POST /api/v1/auth/register` (+ migration `0002`), `GET /api/v1/inventory/alerts` (`US-11`), `GET /api/v1/dashboard/summary` & tests on `feature/sprint4-backend-core` (`e02247a`). | Rebase/merge with `develop` (3 shared registration files), open PR (`Closes #73`), verify `alembic check` & SonarQube scan. | `IMP-S4-02` coordinated. |

---

### 2.3 Pre-Submission Final Sync & Release Plan (Dec 26 – Dec 27, 2026)

Ahead of the **December 27, 2026, 23:59** deadline, the team follows this final integration sequence:
1. Merge `feature/sprint4-backend-core` (`#73` — `@ulasbalci0653`) into `develop` with the 3 shared registration files unified alongside `PR #77`, confirming `alembic upgrade head` + `alembic check` pass in CI.
2. Merge `feature/issue72-sprint4-frontend-po` (`#72` — `@kaanklnc`) into `develop`, confirming live API integrations, Vitest 28/28, Vite chunk build, and reduced SonarQube issue count.
3. Complete `docs/testing/final_integration_and_e2e_report.md` and verify E2E against Docker/PostGIS (`@clickOMorphism`; `PR #81` is already synced into `develop` via `b226697` and running in CI via `PR #82`).
4. Update final merged PR references in `#75` Agile/Manifest docs and merge into `develop` (`@Noct-0`).
5. Sync `develop` -> `main`, run final clean `docker compose up --build` & `https://aflos.vercel.app` check, tag **`v1.0.0`** on `main` (`@CoskunerBerke`), and submit final package on Microsoft Teams.

---

## 3. GitHub Projects Board Flow, Progress Metrics & Final DoD Checklist

### 3.1 Board Workflow & Git-Flow Status
* **Merged PRs (6):** `PR #77` (`feature/sprint4-audit-vehicles-slots -> develop`), `PR #78` (`role/devops -> develop`), `PR #79` (`feature/issue76-arch-defense-parity -> develop`), `PR #80` (`role/architect-mirza -> develop`), `PR #81` (`role/qa -> main`, synced to `develop` via `b226697`), and `PR #82` (`role/devops -> develop`, Playwright E2E CI job & Node 24 / `@v9` upgrade).
* **Peer Review Approvals Verified:** `@CoskunerBerke` approved `PR #77`, `@akgozmirza` approved `PR #79`, `@kurdoglu25` approved `PR #80`.
* **In-Flight Ready Branches (2):** `feature/sprint4-backend-core` (`e02247a`) and `feature/issue72-sprint4-frontend-po` (`7ebc962`, Run `#149` green).

### 3.2 Sprint 4 Metrics Snapshot (As of December 26, 2026)
* **Issue Completion:** **4 of 8** Sprint 4 issues closed (`#70`, `#71`, `#74`, `#76`); **4 open** (`#69` final Docker & `v1.0.0` release, `#72` ready on branch, `#73` ready on branch, `#75` in progress).
* **CI Pipeline Health:** **6 / 6 jobs green** on both `develop` ([Run `#161`](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851787819)) and `main` ([Run `#162`](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851790010)), including `Playwright E2E Workflow Tests` and `SonarQube Static Analysis`.
* **Automated Test Coverage:** Backend **105 passed, 1 skipped** at **95%** coverage on `develop` (post-PR `#80`); Frontend **28 passed** at **77.91%** coverage on `feature/issue72-sprint4-frontend-po`; Playwright E2E **2 / 2 passed** (`6.09s` on SQLite, running in CI).
* **SonarQube Baseline (`PR #80`):** **Quality Gate Passed**, **0.0%** duplicated lines, **0** Security Hotspots, `locks.py` cognitive complexity reduced **92 -> 56 (-39%)** with **100%** coverage.

### 3.3 Final Project Definition of Done (DoD) Checklist
- [x] **1. Core Backend Read-Only Endpoints (`#74`):** `admin/audit-logs`, `vehicles`, `time-slots` merged via `PR #77`.
- [x] **2. SonarQube & CI Pipeline Integration (`#69` CI Scope):** `sonar-project.properties`, `docker-compose.sonar.yml`, `sonarqube-scan` (`@v9`), `e2e-tests` job, Node 24 actions & `frontend` healthcheck merged via `PR #78` and `PR #82`.
- [x] **3. Architecture Alignment & Defense Dossier (`#76`):** Zero Alembic/PostGIS drift, C4/UML + 9 SVGs aligned, `final_architecture_defense.md` merged via `PR #79`.
- [x] **4. Technical Debt Report & DB Lock Refactor (`#70`):** `sonarqube_technical_debt_report.md` (+ 5 screenshots) & `locks.py`/`integrity.py` refactor merged via `PR #80`.
- [x] **5. Automated Playwright Browser E2E Suite (`#71`):** `frontend/e2e/test_aflos_browser_flow.py` merged via `PR #81` (`2/2` passed), synced to `develop` (`b226697`), and automated in CI via `PR #82`.
- [ ] **6. Final Feature Merges (`#72`, `#73`) & Written QA Report:** Merge Kaan's frontend/demo guide & Ulaş's registration/alerts/dashboard branches and add `docs/testing/final_integration_and_e2e_report.md`.
- [ ] **7. Governance Docs & `v1.0.0` Final Release (`#75`, `#69` Release Scope):** Merge `#75` docs, execute final clean `docker compose up --build` & `aflos.vercel.app` check, tag `v1.0.0` on `main`, and submit on Microsoft Teams before December 27, 2026, 23:59.

---
*Document Recorded by: Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
