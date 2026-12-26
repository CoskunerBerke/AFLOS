# SENG 321 — Sprint 4 & Final Project Retrospective

**Project Title:** AFLOS — Disaster Logistics & Aid Coordination System  
**Course:** SENG 321 (BM 321) — Software Engineering Project  
**Scope:** Full Semester Retrospective (Sprint 1 – Sprint 4 / Final Submission `v1.0.0`, Weight: 40%)  
**Submission Deadline:** December 27, 2026, 23:59  
**Role / Document Owner:** Scrum Master & Agile Process Coach — **Mustafa Çebin (230201024)** (`@Noct-0`)  
**Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Tracking Issue:** [Issue #75](https://github.com/CoskunerBerke/AFLOS/issues/75)

---

## 1. Full-Semester Delivery Evolution (Sprint 1 -> Sprint 4)

Over four consecutive sprints, AFLOS evolved from a project proposal and OpenAPI 3.1.0 contract into a containerized, CI-validated, SonarQube-scanned, browser-tested disaster logistics platform:

| Sprint | Release Tag & Date | Grade Weight | Core Deliverables & Verified Metrics | CI Pipeline Jobs | Test & Quality Baseline |
|---|---|---:|---|---|---|
| **Sprint 1** | `v0.1.0-sprint1` *(Nov 4, 2026)* | 15% | Project proposal, system vision & boundary, 3,032-line OpenAPI 3.1.0 draft (`api/openapi.yaml`), RACI/minutes, Git-Flow rules, initial backlog. | 1 job *(OpenAPI & deliverable checks)* | Automated OpenAPI 3.1.0 contract validation (`tools/validate_openapi.py`). |
| **Sprint 2** | `v0.2.0-sprint2` *(Nov 24, 2026)* | 20% | IEEE 830 / ISO 29148 SRS, refined 64 SP backlog, ISO 25010 NFRs, Figma/SVG UI prototypes, C4 (L1–L3) & UML diagrams, SQL schema proposal. | 1 job *(expanded S1+S2 artifacts & OpenAPI)* | Deliverable, architecture & OpenAPI parity checks; NFR verification benchmarks (`docs/quality/nfr_quality_measures.md`). |
| **Sprint 3** | `v0.3.0-mvp` *(Dec 12, 2026)* | 25% | First working MVP (`US-01`–`US-05`, `US-10`, 36 SP): FastAPI + PostgreSQL/PostGIS + Alembic, React/TS + Leaflet GIS SPA, Docker Compose, live Vercel deployment (`https://aflos.vercel.app`). | 4 jobs *(OpenAPI, BE lint/test/cov, FE build/test, Docker PostGIS smoke)* | **63 backend tests passed (91.56% cov)**, **15 frontend Vitest tests passed** (`>= 50%` gate enforced). |
| **Sprint 4 (Final)** | Target `v1.0.0` *(Deadline Dec 27, 2026)* | 40% | Audit logs (`US-10`), live fleet vehicles & time-slots (`PR #77`), SonarQube CI (`PR #78`), zero-drift C4/UML & architecture defense (`PR #79`), debt report & `locks.py`/`integrity.py` refactor (`PR #80`), Playwright E2E (`PR #81`), Playwright CI job / `@v9` Actions / `frontend` healthcheck (`PR #82`), plus ready branches for citizen registration/alerts/dashboard (`#73`) and FE integrations/demo guide (`#72`). | 6 jobs *(adds `SonarQube Static Analysis` + `Playwright E2E Workflow Tests` + FE coverage + NGINX wait loop)* | **105 backend passed, 1 skipped (95% cov)** on `develop`; **28 FE tests (77.91% cov)** on `#72`; **2/2 Playwright E2E (6.09s, running in CI)**; **SonarQube Quality Gate Passed (0.0% dup, 0 hotspots)**. |

---

## 2. What Went Well (Practices to Keep)

1. **Disciplined Modular Monolith & Zero Schema Drift:** Selecting a PostgreSQL 16 + PostGIS 3.4 Modular Monolith kept transactional locking, spatial GiST indexes, and RBAC ownership checks simple and verifiable. Across 16 tables, 3 GiST indexes, and 3 triggers, `alembic check` stayed drift-free (`PR #79`), and `PR #77` added 3 API domains without touching `models/entities.py`.
2. **Effective Cross-Role Collaboration Without Losing Named Ownership:** All 7 members kept their official BM 321 roles in every RACI matrix while pitching in where engineering bottlenecks appeared (e.g., Scrum Master delivering core dispatch/capacity/audit endpoints, PO leading React/Leaflet implementation).
3. **Measurable Technical Debt Reduction (`PR #80`):** Integrating SonarQube early enough for real refactoring enabled Mirza to lower `backend/app/db/locks.py` cognitive complexity from **92 to 56 (-39%)** and raise its coverage from **80.8% to 100%** while maintaining public API compatibility and passing all 19 new retry tests.
4. **Strong Automated Quality Signals:** Backend statement coverage climbed steadily across sprints (**88%** mid-Sprint 3 -> **91.56%** at `v0.3.0-mvp` -> **95%** post-`PR #80`), CI expanded to 6 green jobs (`Run #161`, `Run #162`, including `Playwright E2E Workflow Tests` and `SonarQube Static Analysis`), and `0.0%` code duplication was achieved across both backend and frontend.
5. **Traceable Git History & Peer Review Culture:** Independent feature/role branches, Issue-to-PR `Closes #ID` references, and peer review approvals (`@CoskunerBerke` on `#77`, `@akgozmirza` on `#79`, `@kurdoglu25` on `#80`, `@kaanklnc` on `#62`, etc.) preserved complete contribution transparency across the entire semester.
6. **Transparent Risk & Defect Reporting:** Rather than hiding caveats, the team documented real findings — including the non-Sonar `locks.py` rollback retry edge case, intentional jury-demo passwords (`S2068`), and SQLite vs. PostGIS E2E scope — directly in version-controlled reports for honest architectural defense.

---

## 3. What Could Be Improved & Key Lessons Learned

| Lesson Learned | Concrete Incident / Evidence | Actionable Engineering Takeaway for Future Projects |
|---|---|---|
| **Freeze shared bootstrap files early** | `IMP-S3-02` (10 overlapping files) and `IMP-S4-02` (3 registration files `router.py`, `schemas/__init__.py`, `services/__init__.py` between `#77` and `#73`). | Merge a thin router/interface skeleton first before spawning parallel backend feature branches, or auto-discover routers by convention. |
| **Add readiness probes for every container in CI** | `IMP-S4-01`: `docker-check` waited on `:8000/healthz` but curled `:3000/` immediately, causing intermittent `curl exit code 56` until `d0d60f1` (`PR #79`). | Wrap every containerized service endpoint in bounded health/readiness wait loops from the first CI commit. |
| **Enforce `develop`-first PR targeting & Git author config** | `IMP-S4-03`: `PR #81` merged directly to `main` (later synced to `develop` via `b226697`) and commit `e4b101b` used an unlinked Git author email. | Configure GitHub branch protection requiring PRs to target `develop` with required status checks and add a pre-commit reminder checking `git config user.email`. |
| **Bake accessibility (`htmlFor`/`<button>`) into UI components early** | Baseline SonarQube report (`PR #80`) recorded 25 of 29 total open issues as frontend accessibility code smells (`21` `S6853`, `4` `S6848`). | Enable ESLint/SonarLint accessibility rules in the IDE during Sprint 3 scaffolding rather than fixing them in a final cleanup pass. |
| **Validate multi-step lock retries on real PostgreSQL** | Mirza's `locks.py` review (`PR #80`, Section 6) showed that rolling back the whole session on `OperationalError` inside a nested lock helper can silently discard earlier uncommitted writes in `transfer_capacity` (SQLite ignores `FOR UPDATE`). | Wrap individual retry attempts in savepoints (`session.begin_nested()`) or retry at the outermost transaction boundary, backed by concurrent PostgreSQL integration tests. |

---

## 4. Team Collaboration & Process Metrics Reflection

* **Cumulative Contribution Balance (GitHub Commits on `main`/`develop` Snapshot):** All 7 members hold verifiable Issues, PRs/branches, and repository commits (`@kaanklnc`: 55, `@CoskunerBerke`: 39, `@Noct-0`: 15, `@kurdoglu25`: 10, `@ulasbalci0653`: 8, `@akgozmirza`: 5, `@clickOMorphism`: 3 — excluding unlinked author email commit `e4b101b` and pending `#72`/`#73`/`#75` merges).
* **Ceremony Discipline:** Short, focused synchronous kickoffs (e.g., 13m 53s for Sprint 3 on Nov 29; 16m for Sprint 4 on Dec 20) paired with concise async stand-ups and PR reviews minimized meeting overhead while keeping all 7 members synchronized during final exam weeks.
* **Scrum Master Reflection:** Splitting cross-role backend delivery (`#74`) and Agile/submission governance (`#75`) into separate Issues kept PR `#77` tightly scoped, easily reviewable, and automatically linked to `Closes #74` without dragging documentation edits into backend code review.

---

## 5. Post-`v1.0.0` Technical Roadmap & Deferred Backlog

Items transparently deferred beyond the BM 321 `v1.0.0` submission scope (consistent with `docs/architecture/final_architecture_defense.md` and `docs/quality/sonarqube_technical_debt_report.md`):

| Priority | Deferred Item | Origin / Reference | Recommended Next Step |
|---|---|---|---|
| **P1 (Security)** | Externalize shared demo credentials (`python:S2068`, `typescript:S2068`) | `sonarqube_technical_debt_report.md` §4 | Move demo seed passwords to runtime environment secrets and disable default demo accounts in production profiles. |
| **P1 (Reliability)** | Savepoint-scoped lock retry handling (`session.begin_nested()`) & live PostgreSQL contention tests | `sonarqube_technical_debt_report.md` §6 | Refactor retry scope to outermost transaction / savepoint in `locks.py` and `dispatch_service.py`; run multi-worker `FOR UPDATE` tests in CI. |
| **P2 (QA Automation)** | Run Playwright CI E2E suite against Docker Compose + PostGIS | `PR #81` / `PR #82` / `IMP-S4-03` | Point the existing headless Playwright `e2e-tests` CI job (currently backed by isolated SQLite) at the full Docker Compose stack with PostgreSQL 16 + PostGIS. |
| **P2 (Resilience)** | Offline-first PWA queue & conflict resolution (`SyncQueue`) + cryptographically safe offline tracking IDs (`S2245`) | `final_architecture_defense.md` & `sonarqube_technical_debt_report.md` §4 | Replace `Math.random()` fallback with `crypto.getRandomValues` and add IndexedDB background sync for telecom blackout scenarios. |
| **P3 (Scale-Out)** | Read replicas, Redis rate-limiting & managed cloud PostgreSQL | `IMP-S3-04` & `final_architecture_defense.md` | Replace in-memory rate limits and serverless SQLite fallback with managed PostgreSQL + Redis for nationwide disaster surges. |

---
*Document Recorded by: Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
