# Sprint 3 Automated Test & Coverage Report (Issue #51)

- **Branch / Scope:** `AFLOS-feature-sprint3-backend-core` (`backend/`)
- **Execution Date:** 2026-12-08
- **Test Result:** **55 / 55 PASSED** (0 failing tests, execution time: 4.33s)
- **Total Code Coverage:** **88%** (Course minimum: `>= 50%` | Target: `75%–85%`)
- **Status:** **PASSED — Definition of Done Satisfied**

---

## 1. Scope of Work Verification

| Requirement | Status | Verification Details |
| :--- | :---: | :--- |
| **Unit Tests** | DONE | Verified triage boundary cases (vulnerable demographics, sub-zero + infant escalation, ceiling clamp), warehouse capacity overflow (`120m³` into `100m³`), and state-machine transition guards. |
| **API Integration Tests** | DONE | Verified end-to-end flows on isolated test databases for `POST /api/v1/requests`, `GET /api/v1/map/layers`, dispatch lifecycle, and warehouse capacity endpoints. |
| **Coverage Gate** | DONE | Verified `pytest --cov=app --cov-fail-under=50` enforces the 50% threshold and fails the build when coverage drops below the configured gate. |
| **Test Report** | DONE | Documented suite results and module-level coverage metrics in `docs/testing/sprint3_test_and_coverage_report.md`. |

---

## 2. Test Suite Results (55/55 Passed)

| Test Suite | Passed | Failed | Covered Functionality |
| :--- | :---: | :---: | :--- |
| `tests/test_concurrency_locks.py` | 8 | 0 | Warehouse capacity overflow, concurrent capacity/stock reservations, deadlock-free transfers, vehicle slot limits, concurrent delivery confirmation. |
| `tests/test_db_integrity.py` | 7 | 0 | Foreign keys, `RESTRICT`/`CASCADE` rules, capacity/stock/geo check constraints, unique plates & idempotency keys, append-only audit log, state-machine guards. |
| `tests/test_dispatch_and_capacity_api.py` | 17 | 0 | Auth & JWT/API key validation (`401`), RBAC enforcement, dispatch creation/cancellation, carrier scoping, delivery completion, warehouse transfers. |
| `tests/test_map_layers_api.py` | 4 | 0 | GeoJSON `FeatureCollection` structure, layer/category filtering, privacy blur, invalid layer handling, OpenAPI/Swagger endpoints. |
| `tests/test_requests_api.py` | 9 | 0 | `POST /api/v1/requests` intake, auto-triage & tracking code, Turkey geo-bounds check, idempotency replay/conflict, 50m duplicate cluster hint, `422` validation, E2E flow. |
| `tests/test_seeds.py` | 3 | 0 | MVP seed entity counts, strict seeding idempotency, domain invariants. |
| `tests/test_triage_service.py` | 7 | 0 | Category baseline scoring, infant/elderly/injured weighting & ceiling clamp, sub-zero weather escalation (`>8.5`), invalid input rejection, 50m/6h duplicate detection. |
| **Total** | **55** | **0** | **100% Pass Rate** |

---

## 3. Code Coverage Breakdown (`coverage.py` v7.18.0)

| File | Statements | Missing | Statement Cov. | Branches | Partial | Branch Cov. | Total Cov. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `app/api/v1/endpoints/auth.py` | 16 | 0 | 100% | 0 | 0 | 100% | **100%** |
| `app/api/v1/endpoints/dispatch.py` | 23 | 0 | 100% | 0 | 0 | 100% | **100%** |
| `app/api/v1/endpoints/warehouses.py` | 25 | 0 | 100% | 0 | 0 | 100% | **100%** |
| `app/api/v1/router.py` | 9 | 0 | 100% | 0 | 0 | 100% | **100%** |
| `app/api/errors.py` | 20 | 0 | 100% | 2 | 0 | 100% | **100%** |
| `app/models/entities.py` | 237 | 1 | 99% | 2 | 1 | 50% | **99%** |
| `app/db/session.py` | 35 | 0 | 100% | 2 | 1 | 50% | **97%** |
| `app/db/seeds.py` | 105 | 7 | 93% | 32 | 1 | 97% | **94%** |
| `app/db/integrity.py` | 53 | 2 | 96% | 12 | 3 | 75% | **92%** |
| `app/api/v1/endpoints/map_layers.py` | 102 | 7 | 93% | 48 | 7 | 85% | **91%** |
| `app/main.py` | 87 | 5 | 94% | 6 | 3 | 50% | **91%** |
| `app/schemas/auth.py` | 31 | 2 | 94% | 4 | 2 | 50% | **89%** |
| `app/core/security.py` | 104 | 14 | 87% | 22 | 4 | 82% | **86%** |
| `app/api/deps.py` | 48 | 6 | 88% | 10 | 1 | 70% | **84%** |
| `app/models/base.py` | 32 | 4 | 88% | 10 | 3 | 70% | **83%** |
| `app/api/v1/endpoints/requests.py` | 196 | 32 | 84% | 70 | 13 | 64% | **79%** |
| `app/db/locks.py` | 250 | 48 | 81% | 100 | 28 | 62% | **75%** |
| **Total Coverage** | — | — | — | — | — | — | **88%** |

---

## 4. Non-Blocking Warnings

- Two third-party deprecation warnings (`anyio` `CallSpec2` and `starlette.testclient` `httpx`) were observed during test execution; neither originates from application code or affects CI pass status.
