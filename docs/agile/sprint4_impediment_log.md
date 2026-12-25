# SENG 321 — Sprint 4 (Final Submission): Impediment Tracking Register

**Project Title:** AFLOS — Disaster Logistics & Aid Coordination System  
**Course:** SENG 321 (BM 321) — Software Engineering Project  
**Sprint:** Sprint 4 — Final Product, E2E Testing, SonarQube & Jury Defense (Weight: 40%)  
**Submission Deadline:** December 27, 2026, 23:59  
**Target Release Tag:** `v1.0.0`  
**Role / Document Owner:** Scrum Master & Agile Process Coach — **Mustafa Çebin (230201024)** (`@Noct-0`)  
**Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Tracking Issue:** [Issue #75](https://github.com/CoskunerBerke/AFLOS/issues/75)

---

## 1. Overview & Objective

The **Impediment Log** tracks verified technical, CI/CD, branch-integration, and code-quality blockers encountered during Sprint 4 (Final Submission). Its objective is to ensure transparent risk ownership, measurable mitigation actions, and intact Git history ahead of the **December 27, 2026, 23:59** final deadline and jury defense.

---

## 2. Sprint 4 Impediment Status Summary

> **Current Sprint Status (As of December 26, 2026):**  
> **1 resolved** (`IMP-S4-01`), **2 mitigated / coordinated** (`IMP-S4-02`, `IMP-S4-04`), and **1 partially resolved / monitored** (`IMP-S4-03`).  
> All **6** GitHub Actions CI jobs pass on both `develop` ([Run `#161`](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851787819)) and `main` ([Run `#162`](https://github.com/CoskunerBerke/AFLOS/actions/runs/51851790010)), including `Playwright E2E Workflow Tests` and `SonarQube Static Analysis`. No hard blocker prevents completing the remaining pre-`v1.0.0` merges before the deadline.

---

## 3. Sprint 4 Impediment Tracking Register

| Log ID | Date Logged | Reported By | Category | Severity | Description of Blocker / Risk | Current Status | Resolution / Mitigation Action Taken | Resolved / Updated Date | Time to Resolution / Target |
|---|---|---|---|---|---|---|---|---|---|
| **IMP-S4-01** | Dec 22, 2026 | Mustafa Çebin (`@Noct-0`) | CI/CD / Docker Smoke Test | **Medium (P3)** | Intermittent `Docker Compose Build & Smoke Test` failure (`curl exit code 56` on `http://127.0.0.1:3000/`, e.g., CI Run `#136` on `PR #77` push) occurred because `.github/workflows/ci.yml` waited for backend `:8000/healthz` but immediately curled frontend `:3000/` before NGINX finished initializing. | **Resolved** | Left `ci.yml` untouched in backend `PR #77` to keep scope clean; Hüseyin Zor (`@kurdoglu25`) added a 15-attempt readiness wait loop for `http://127.0.0.1:3000/` in commit `d0d60f1` (`PR #79`), and Berke Coşkuner (`@CoskunerBerke`) added a `frontend` container healthcheck in `PR #82`. Verified green on Runs `#150`-`#162`. | Dec 24, 2026 | **~2 days (Resolved permanently)** |
| **IMP-S4-02** | Dec 22, 2026 | Ulaş Balcı (`@ulasbalci0653`) & Mustafa Çebin (`@Noct-0`) | Git / Merge Sequencing | **High (P2)** | Two Sprint 4 backend streams (`PR #77` merged Dec 24 and `feature/sprint4-backend-core` commit `e02247a` pushed Dec 22) were intentionally sequenced around Berke's baseline SonarQube CI scan (`PR #78`). Three shared registration files (`backend/app/api/v1/router.py`, `backend/app/schemas/__init__.py`, `backend/app/services/__init__.py`) will need both sides' imports preserved when merging `#73` into `develop`. | **Mitigated / Coordinated** | Verified zero file conflicts across all feature modules and zero `models/entities.py` edits in `PR #77`. Executed a temporary combined integration test locally (**99 passed, 0 failed, 93.32% coverage**, plus cross-module `CITIZEN_REGISTERED` audit-log smoke check). Scheduled clean `develop` merge for `#73` prior to `v1.0.0` tagging. | Dec 26, 2026 *(Updated)* | **Target: Before Dec 27, 23:59** |
| **IMP-S4-03** | Dec 25, 2026 | Scrum Master Review (`@Noct-0`) | Process / Branch Hygiene & QA Report | **Medium (P3)** | `PR #81` (Playwright E2E tests by `@clickOMorphism`) merged directly into `main` (`25de6d5`) instead of `develop`, left `docs/testing/final_integration_and_e2e_report.md` and Docker/PostGIS E2E verification pending (currently SQLite-only), and used an unlinked Git author email on commit `e4b101b` (affecting contributor graph linkage). | **Partially Resolved / Monitored** | Berke Coşkuner (`@CoskunerBerke`) synced `main` (`PR #81`) into `develop` (`b226697`) and automated `frontend/e2e` inside GitHub Actions CI (`PR #82`, Runs `#161`-`#162` green). Remaining before `v1.0.0` freeze: add written `docs/testing/final_integration_and_e2e_report.md`, verify E2E on Docker/PostGIS, and align local Git `user.email` with GitHub account for future commits (without rewriting history). | Dec 26, 2026 *(Updated)* | **Target: Before Dec 27, 23:59** |
| **IMP-S4-04** | Dec 25, 2026 | Mirza Akgöz (`@akgozmirza`) | Code Quality / Technical Debt | **Medium (P3)** | Baseline SonarQube scan (`PR #80`) passed the new-code Quality Gate but reported **29 open overall issues** (`1` bug `typescript:S9383`, `3` vulnerabilities `S2068`/`S2245`, `25` frontend accessibility smells `S6853`/`S6848`; **125 min** smell debt / **200 min** total). Independently, code review reproduced a non-Sonar transaction-rollback retry caveat in `locks.py` (`transfer_capacity` / multi-step retries rolling back earlier writes on `OperationalError`). | **Mitigated / Documented** | Mirza refactored `locks.py` (cognitive complexity `92 -> 56`, `-39%`; coverage `80.8% -> 100%`) and `integrity.py` (`11 -> 8`) with 19 new retry tests (`test_lock_retry_paths.py`). Kaan addressed frontend SonarQube code smells on `feature/issue72-sprint4-frontend-po` (`7ebc962`, awaiting merge). Intentional demo credentials (`S2068`) and post-`v1.0.0` `session.begin_nested()` savepoint hardening are documented for transparent jury Q&A. | Dec 25, 2026 | **Same Day (Documented & Tracked)** |

---

## 4. Impediment Severity Classification Standard

* **Critical / Blocker (P1):** Development or submission is completely halted across multiple members; urgent Scrum Master intervention within 4 hours.
* **High (P2):** Merge sequencing, database migration, or quality gate risk affecting core deliverables; concrete resolution path required within 24 hours.
* **Medium (P3):** CI flakiness, process hygiene, or technical-debt risk with documented mitigation; tracked until verified prior to release tagging.
* **Low / Nominal (P4):** Minor documentation or workflow gap resolved during standard peer review.

---

## 5. Sprint 4 Impediment Governance Policy

1. **Intact Commit History:** Conflicts and branch syncs (`main` <-> `develop`, `#73` registration files) are resolved strictly via standard merge commits — no `git push --force` or history rewriting, preserving BM 321 auditability for all 7 contributors.
2. **Honest Evidence Trail:** Every open item, SonarQube finding, and known architectural caveat (`locks.py` savepoint behavior, demo credentials `S2068`, SQLite vs. PostGIS E2E scope) is recorded factually rather than obscured, supporting transparent architectural defense before the jury.
3. **Pre-Release Gate Verification:** Open actions (`IMP-S4-02`, `IMP-S4-03`) are checked during the final Dec 26-27 integration pass before Berke tags `v1.0.0`.

---
*Document Maintained by: Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
