# AFLOS — QA Test & Integration Report (Issue #71)

**Project:** AFLOS — Disaster Logistics & Aid Coordination System  
**Issue:** #71 — Playwright E2E, Sprint 4 Integration Tests & Final QA Report  
**Report prepared:** 2026-12-26  
**QA execution environment:** Windows (`win32`), Python 3.14.5, pytest 9.2.0, Node.js 26.15.1, npm 11.21.3  
**QA status:** **Partially complete — local backend, frontend unit/build checks and the two Playwright E2E tests passed; Docker/PostGIS and CI verification remain outstanding.**

---

## 1. Executive Summary

The local QA run produced the following verified results:

- Backend: **86 passed, 0 failed, 1 skipped**; reported backend coverage **92.71%**. The configured 50% backend coverage threshold was reached.
- Frontend: **15 Vitest tests passed** across 3 test files. TypeScript lint/type-check and production build completed successfully.
- Frontend statement/line coverage: **27.88%** (branch coverage 55.72%, function coverage 66%). This is below 50% if the 50% target is also required independently for the frontend.
- Browser E2E: **2 passed, 0 failed** in **6.09 seconds**. The main browser scenario covers Reporter login and aid-request creation, GIS map display, Coordinator approval and dispatch, Carrier delivery, and role-based access checks. The second scenario verifies invalid-login behavior.
- npm install audit: **9 reported vulnerabilities** — 5 moderate, 2 high, and 2 critical. No forced dependency upgrade was performed.

The application workflow has therefore passed the local browser E2E suite. This does **not** yet constitute a full Issue #71 sign-off: Docker/PostgreSQL/PostGIS validation and a GitHub Actions CI run have not been evidenced in the supplied results. Frontend coverage and the npm audit findings also need follow-up.

## 2. Test Environment and Commands

| Area | Environment / command |
|---|---|
| Backend | `pytest --cov=app --cov-report=term-missing --cov-fail-under=50` from `backend/` |
| Frontend unit tests | `npm run test` from `frontend/` |
| Frontend coverage | `npm run test:coverage` from `frontend/` |
| Frontend type-check | `npm run lint` (`tsc --noEmit`) |
| Frontend production build | `npm run build` |
| Browser E2E | `npm run test:e2e` (`python -m pytest e2e -v`) from `frontend/` |
| E2E browser | Playwright Chromium on Windows |

The E2E harness started isolated local backend/frontend processes and used a temporary SQLite database for the browser run. Consequently, the E2E result verifies the browser workflow in that isolated test setup; it is not evidence of a live PostgreSQL/PostGIS run.

## 3. Backend Test Results

**Command:**

```powershell
cd backend
pytest --cov=app --cov-report=term-missing --cov-fail-under=50
```

| Metric | Result |
|---|---:|
| Tests collected | 87 |
| Passed | **86** |
| Failed | **0** |
| Skipped | **1** |
| Duration | 9.49 s |
| Backend coverage | **92.71%** |
| Required backend coverage gate | 50% — **passed** |

The skipped test was `test_live_postgresql_postgis_upgrade_check_seed_and_triggers`. The test is explicitly skipped unless `AFLOS_TEST_POSTGRES_URL` is configured. Therefore live PostgreSQL/PostGIS migration, GiST and trigger validation remains outstanding. Offline PostgreSQL/PostGIS DDL and the other migration tests did run.

The supplied backend output also shows coverage for request handling, authentication/RBAC, map layers, dispatch and capacity, audit logs, vehicles, time slots, triage, database integrity, concurrency and seed data.

## 4. Frontend Test Results

### 4.1 Unit tests

**Command:** `npm run test`

| Metric | Result |
|---|---:|
| Test files | 3 passed |
| Tests | **15 passed** |
| Failed | **0** |

The passing test files were `triage.test.ts`, `rbac.test.ts` and `apiClient.test.ts`.

### 4.2 Coverage

**Command:** `npm run test:coverage`

| Coverage metric | Result |
|---|---:|
| Statements | **27.88%** |
| Lines | **27.88%** |
| Branches | **55.72%** |
| Functions | **66.00%** |

The overall statement/line coverage is below 50%. Much of the UI component and application-shell code is not currently exercised by the unit tests. Playwright E2E success does not automatically increase this Vitest coverage number; component/unit tests are needed if the frontend has its own 50% coverage requirement.

### 4.3 Type-check and production build

- `npm run lint` completed successfully. In this project this script runs `tsc --noEmit`.
- `npm run build` completed successfully.
- Vite emitted a non-blocking warning that the minified JavaScript bundle is larger than 500 kB (reported main JS chunk: 518.29 kB). This is a build optimization warning, not a build failure.

## 5. Playwright Browser E2E Results

**Command:**

```powershell
cd frontend
npm run test:e2e
```

**Final observed result:**

| E2E test | Result |
|---|---|
| `test_reporter_to_coordinator_to_carrier_delivery_flow` | **PASSED** |
| `test_invalid_login_keeps_user_unauthenticated` | **PASSED** |
| Total | **2 passed, 0 failed** |
| Duration | **6.09 s** |

The main browser scenario exercises the following path:

1. Reporter signs in.
2. Reporter creates an aid request and receives a tracking code.
3. GIS map and layer controls are displayed.
4. Reporter is denied access to the admin audit-log endpoint (RBAC check).
5. Coordinator signs in, locates the new request, approves it and creates a dispatch.
6. Carrier signs in, views the assigned mission and completes the delivery workflow.
7. The test verifies the relevant role/permission boundaries.

The second test verifies that invalid credentials do not leave the user authenticated.

During test development, the suite required Windows process-launch compatibility and more specific Playwright locators/filter handling. The final supplied execution after those test-harness adjustments passed both tests. These adjustments were to the QA test harness; no application behavior change is inferred from the locator fixes.

## 6. Dependency Security Findings

The `npm ci` output reported:

| Severity | Count |
|---|---:|
| Moderate | 5 |
| High | 2 |
| Critical | 2 |
| **Total** | **9** |

The supplied install output contains severity counts but not the full package/advisory detail. Run `npm audit` to capture the affected package names, installed/fixed versions, dependency paths and recommended remediation.

`npm audit fix --force` was **not** run. Forced upgrades can introduce breaking dependency changes and should be reviewed by the implementation/DevOps owners before applying them.

## 7. Docker and PostgreSQL/PostGIS Status

**Status: NOT YET VERIFIED.**

Docker Compose has not yet been evidenced as successfully started for this QA run. The live PostgreSQL/PostGIS migration test was skipped because `AFLOS_TEST_POSTGRES_URL` was not supplied.

Remaining verification:

- Start the AFLOS services with `docker compose up --build -d`.
- Confirm service health with `docker compose ps`.
- Confirm the database extension with `SELECT PostGIS_Version();`.
- Run Alembic migration checks against the disposable PostgreSQL/PostGIS test database.
- Re-run the appropriate integration checks against that environment.

Do not use `docker compose down -v` on a shared or valuable database volume; it removes volumes.

## 8. Outstanding QA Items / Risks

| Item | Current status | Next action |
|---|---|---|
| Backend test suite and 50% gate | **Passed** | Retain the test output as evidence. |
| Frontend unit tests | **Passed (15/15)** | Add more UI/component tests where required. |
| Frontend coverage | **27.88%** | Raise to the agreed target; clarify whether 50% applies separately to frontend. |
| Playwright browser E2E | **Passed (2/2)** | Add CI execution and retain the CI/JUnit artifact. |
| Docker Compose | **Pending** | Start and verify all services. |
| Live PostgreSQL/PostGIS migration test | **Skipped / pending** | Configure a disposable `AFLOS_TEST_POSTGRES_URL` and run the test. |
| npm audit findings | **Pending review** | Run `npm audit`, share package/advisory details with Implementation and DevOps, then re-test after approved fixes. |
| GitHub Actions | **No result supplied** | Push the QA branch, open the PR and inspect the workflow result. |
| Final PR review and merge | **Pending** | Obtain at least one approval according to the repository Git-flow rules. |

## 9. QA Change Set and Repository Delivery

The QA-side files expected for the current E2E work are:

- `frontend/e2e/conftest.py` — isolated test-service lifecycle and browser fixtures.
- `frontend/e2e/requirements.txt` — Python E2E dependencies.
- `frontend/e2e/test_aflos_browser_flow.py` — the two Playwright tests.
- `frontend/package.json` — `test:e2e` script.
- `docs/testing/final_integration_and_e2e_report.md` — this report.

Before committing, verify the exact local changes with `git status` and `git diff`. Stage only the QA files that belong to this PR. The repository Git-flow guide specifies `role/qa` as the QA working branch and `develop` as the PR base; it also requires at least one approving review before merge.

Suggested commit message:

```text
[QA] Add Playwright E2E tests and Issue #71 report
```

## 10. Conclusion

The latest local evidence confirms that the backend test suite passes its 50% coverage gate, frontend unit/type-check/build checks complete successfully, and both Playwright browser tests pass. In particular, the Reporter → Aid Request → GIS → Coordinator approval/dispatch → Carrier delivery workflow is now verified by the browser E2E test in the isolated local test environment.

**Issue #71 should remain in progress / partially complete until** Docker and live PostgreSQL/PostGIS validation are performed, frontend coverage expectations are addressed, npm audit advisories are reviewed, and the GitHub Actions result and PR review are available. This report records local test evidence only; it does not claim that the branch has been merged or that CI has passed.
