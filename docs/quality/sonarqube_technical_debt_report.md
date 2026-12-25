# AFLOS — SonarQube Technical Debt & Code Quality Report

| Metadata | Details |
| :--- | :--- |
| **Project** | AFLOS (Disaster Logistics & Aid Coordination System) |
| **Sprint** | Sprint 4 — Final |
| **Related Issue** | [#70](https://github.com/CoskunerBerke/AFLOS/issues/70) |
| **Author** | Mirza Akgöz (`@akgozmirza`) |
| **Report date** | 2026-12-25 |
| **Scope** | `backend/app`, `frontend/src` (see [`sonar-project.properties`](../../sonar-project.properties)) |

## 1. Summary

- The **Quality Gate passes** before and after this work.
- SonarQube reports **29 open issues**: 1 bug, 3 vulnerabilities and 25 code smells. None is in `backend/app/db/`.
- `locks.py` had no open issue, but it was the **most complex backend file** (cognitive complexity 92). The refactor brings it to **56 (−39%)** and its test coverage from 80.8% to **100%**.
- The 29 issues are unchanged by this work; section 4 lists what is left to fix.
- The review also found one existing data-integrity risk that SonarQube does not detect (section 6). It is **not fixed** here.

## 2. How the results were measured

| | Before | After |
| :--- | :--- | :--- |
| **Code** | `main` @ `1914e3f`; local rescan of `develop` @ `41558da` | `develop` @ `41558da` + this refactor |
| **Engine** | SonarCloud (CI) and local SonarQube Community 26.10 | Local SonarQube Community 26.10 |

SonarCloud only analyses pushed code, so both versions were also scanned on one local server with the same settings. The local "before" scan matched SonarCloud on issues (29), debt (125 min), cognitive complexity (803) and cyclomatic complexity (1183), so the two engines are comparable here.

Two local figures are not comparable with SonarCloud: lines of code (10,698 against 10,839 for the same baseline) and overall coverage, because the frontend coverage report was not generated locally. The 71.0% in the "after" screenshot is therefore **not** an improvement over SonarCloud's 52.0%.

Live dashboard: [SonarCloud — CoskunerBerke_AFLOS](https://sonarcloud.io/summary/overall?id=CoskunerBerke_AFLOS&branch=main)

## 3. Project results

| Metric | Before | After |
| :--- | ---: | ---: |
| Quality Gate | Passed | Passed |
| Bugs (Reliability rating) | 1 (C) | 1 (C) |
| Vulnerabilities (Security rating) | 3 (C) | 3 (C) |
| Security Hotspots | 0 | 0 |
| Code Smells (Maintainability rating) | 25 (A) | 25 (A) |
| Duplicated lines | 0.0% | 0.0% |
| Technical debt (code smells) | 125 min (2 h 5 min) | 125 min (2 h 5 min) |
| Cognitive complexity | 803 | 764 |
| Cyclomatic complexity | 1183 | 1178 |
| Lines of code (local scan) | 10,698 | 10,590 |

Fixing the bug adds an estimated 5 min and the vulnerabilities 70 min, for a total of **200 min (3 h 20 min)**.

The counts above use SonarQube's issue types. The dashboard screenshots group the same 29 issues by software quality, where one issue can count under several: 3 security, 26 reliability, 4 maintainability.

The gate checks **new code** only, which is why it passes with C ratings on overall code.

## 4. Open issues

| Type | Rule | Location | Count | Effort |
| :--- | :--- | :--- | ---: | ---: |
| Vulnerability | `python:S2068` hard-coded credential | `backend/app/core/security.py:25` | 1 | 30 min |
| Vulnerability | `typescript:S2068` hard-coded password | `frontend/src/data/mockSeedData.ts:12` | 1 | 30 min |
| Vulnerability | `typescript:S2245` weak random generator | `frontend/src/services/apiClient.ts:294` | 1 | 10 min |
| Bug | `typescript:S9383` unhandled promise | `frontend/src/context/AuthContext.tsx:36` | 1 | 5 min |
| Code smell | `typescript:S6853` label without a control | `CitizenRequestForm` (6), `LoginModal` (7), `ContactPage` (4), `CoordinatorPanel` (3), `LeafletGisMap` (1) | 21 | 105 min |
| Code smell | `typescript:S6848` non-native interactive element | `CoordinatorPanel` (2), `LoginModal` (2) | 4 | 20 min |

**Assessment and suggested order**

1. **Demo password (`S2068`, 2 issues).** Both lines hold the shared demo password. It is intentional for the jury demo, but it must move to configuration before any real deployment.
2. **Unhandled promise (`S9383`).** If the startup call in `AuthContext` fails, `setLoading(false)` never runs and the app can stay in its loading state. Add error handling.
3. **Accessibility (`S6853`, `S6848`, 25 issues).** Link labels with `htmlFor`/`id` and use real `<button>` elements. This removes all of the measured code-smell debt.
4. **Weak random generator (`S2245`).** It creates the tracking code only when the client is working offline. `crypto.getRandomValues` is a direct replacement.

Items 2–4 are frontend work, tracked in [#72](https://github.com/CoskunerBerke/AFLOS/issues/72).

## 5. Refactor of the database lock and integrity modules

| Metric (SonarQube) | `locks.py` before | `locks.py` after | `integrity.py` before | `integrity.py` after |
| :--- | ---: | ---: | ---: | ---: |
| Cognitive complexity | 92 | **56** | 11 | **8** |
| Cyclomatic complexity | 63 | 60 | 17 | 15 |
| Lines of code | 634 | **531** | 94 | 89 |
| Test coverage | 80.8% | **100%** | 96.2% | 96.1% |
| Open issues | 0 | 0 | 0 | 0 |

The highest complexity of a single function in `locks.py` fell from 15 to 11 (measured with the Python `cognitive_complexity` package). SonarQube's default limit is 15, which explains why it raised no issue: `reserve_capacity` and `release_capacity` were at the limit, not over it.

**`locks.py`** — six methods repeated the same lock, check, conditional update and retry loop. That loop now exists once:

| Helper | Responsibility |
| :--- | :--- |
| `_lock_row` | `SELECT ... FOR UPDATE`, or `EntityNotFoundError` |
| `_versioned_update` | Update only if the version is unchanged and the limits still hold |
| `_retry_on_conflict` | Retry, back-off and `ConcurrencyConflictError` |
| `_lock_active_reservation`, `_close_reservation` | Steps shared by consuming and releasing a reservation |
| `_audit_capacity`, `_audit_reservation` | Audit records |

**`integrity.py`** — the two state-machine listeners share `_guard_lifecycle_change`, and the SQLite settings are chosen once per engine.

**What stayed the same:** public classes, method signatures, exception types, lock order, version checks, limits and audit records. The only visible difference is the wording of the lock-contention error messages, which is now uniform.

### Verification

| Check | Result |
| :--- | :--- |
| Full backend test suite | 105 passed, 1 skipped (needs a live PostgreSQL) |
| Backend coverage | 95% (was 93%) |
| Ruff, same rules as CI | Passed |
| New `test_lock_retry_paths.py` (19 tests) | Passes on **both** the old and the new code |

The tests ran on SQLite, which ignores `FOR UPDATE`. Real PostgreSQL row locking was not exercised locally.

## 6. Known risk not detected by SonarQube

When the database raises a lock error (`OperationalError`), the retry loop rolls back the **whole transaction** and then repeats only its own step. Work done earlier in the same transaction is lost without an error.

- **Reproduced** with a simulated lock error in the second half of `transfer_capacity`, moving 10 m³ between two warehouses at 200 m³ each. Expected 190 / 210; the result was **200 / 210**.
- **The old code gives the same result**, so the refactor did not introduce it.
- `reserve_stock_batch` and dispatch creation in `dispatch_service.py` also run several lock steps in one transaction, so they follow the same pattern. They were not tested.
- **Suggested fix:** let the outermost caller retry the full transaction, or wrap each attempt in a savepoint (`session.begin_nested()`). This changes transaction behaviour, so it should be a separate, reviewed change with PostgreSQL tests.

## 7. Screenshots

### Before — SonarCloud, `main` @ `1914e3f`

![Overview before](screenshots/sonar_before_overview.png)

![Open issues before](screenshots/sonar_before_issues.png)

`locks.py` is second in the project with 92:

![Cognitive complexity before](screenshots/sonar_before_complexity.png)

### After — local SonarQube Community 26.10

![Overview after](screenshots/sonar_after_overview.png)

`locks.py` is fourth with 56:

![Cognitive complexity after](screenshots/sonar_after_complexity.png)

## 8. Reproducing the scan

Start the server and run the scanner as described in the [README](../../README.md#sonarqube-static-analysis). Generate the backend coverage first:

```bash
cd backend && pytest --cov=app --cov-report=xml
```
