# Sprint 3 Automated Test & Coverage Report (Issue #51)

- **Branch / Scope:** `main` (`backend/`)
- **Execution Date:** 2026-12-08
- **Test Result:** **59 / 59 PASSED** (0 failing tests)
- **Total Code Coverage:** **88%** (Course minimum: `>= 50%` | Target: `75%–85%`)
- **Status:** **PASSED — Definition of Done Satisfied**

---

## 1. Scope of Work Verification

| Requirement | Status | Verification Details |
| :--- | :---: | :--- |
| **Unit Tests** | DONE | Verified triage boundary cases (vulnerable demographics, sub-zero + infant escalation, ceiling clamp), warehouse capacity overflow (`120m³` into `100m³`), and state-machine transition guards. |
| **API & E2E Integration Tests** | DONE | Verified end-to-end flows on isolated test databases (`POST /api/v1/requests` → triage → coordinator review → `POST /api/v1/dispatch` → carrier delivery → tracking lookup), `GET /api/v1/map/layers`, and warehouse capacity endpoints. |
| **Coverage Gate** | DONE | Verified `pytest --cov=app --cov-fail-under=50` enforces the 50% threshold and fails the build when coverage drops below the configured gate. |
| **Test Report** | DONE | Documented suite results and module-level coverage metrics in `docs/testing/sprint3_test_and_coverage_report.md`. |

---

## 2. Test Suite Results (59/59 Passed)

| Test Suite | Passed | Failed | Covered Functionality |
| :--- | :---: | :---: | :--- |
| `tests/test_concurrency_locks.py` | 8 | 0 | Warehouse capacity overflow, concurrent capacity/stock reservations, deadlock-free transfers, vehicle slot limits, concurrent delivery confirmation. |
| `tests/test_db_integrity.py` | 7 | 0 | Foreign keys, `RESTRICT`/`CASCADE` rules, capacity/stock/geo check constraints, unique plates & idempotency keys, append-only audit log, state-machine guards. |
| `tests/test_dispatch_and_capacity_api.py` | 17 | 0 | Auth & JWT/API key validation (`401`), RBAC enforcement, dispatch creation/cancellation, carrier scoping, delivery completion, warehouse transfers. |
| `tests/test_e2e_sprint3_flow.py` | 4 | 0 | Full Sprint 3 E2E pipeline (intake → triage → coordinator approval → dispatch → driver delivery with proof → public tracking), unverified/rejected dispatch rejection, RBAC ownership & boundary guards. |
| `tests/test_map_layers_api.py` | 4 | 0 | GeoJSON `FeatureCollection` structure, layer/category filtering, privacy blur, invalid layer handling, OpenAPI/Swagger endpoints. |
| `tests/test_requests_api.py` | 9 | 0 | `POST /api/v1/requests` intake, auto-triage & tracking code, Turkey geo-bounds check, idempotency replay/conflict, 50m duplicate cluster hint, `422` validation, E2E flow. |
| `tests/test_seeds.py` | 3 | 0 | MVP seed entity counts, strict seeding idempotency, domain invariants. |
| `tests/test_triage_service.py` | 7 | 0 | Category baseline scoring, infant/elderly/injured weighting & ceiling clamp, sub-zero weather escalation (`>8.5`), invalid input rejection, 50m/6h duplicate detection. |
| **Total** | **59** | **0** | **100% Pass Rate** |

---

## 3. Code Coverage Breakdown (`coverage.py` v7.18.0)

| File | Statements | Missing | Statement Cov. | Branches | Partial | Branch Cov. | Total Cov. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `app/api/v1/endpoints/auth.py` | 16 | 0 | 100% | 0 | 0 | 100% | **100%** |
| `app/api/v1/endpoints/dispatch.py` | 23 | 0 | 100% | 0 | 0 | 100% | **100%** |
| `app/api/v1/endpoints/warehouses.py` | 25 | 0 | 100% | 0 | 0 | 100% | **100%** |
| `app/api/v1/router.py` | 9 | 0 | 100% | 0 | 0 | 100% | **100%** |
| `app/api/errors.py` | 20 | 0 | 100% | 2 | 0 | 100% | **100%** |
| `app/services/warehouse_capacity_service.py` | 55 | 0 | 100% | 2 | 0 | 100% | **100%** |
| `app/models/entities.py` | 237 | 1 | 99% | 2 | 1 | 50% | **99%** |
| `app/schemas/warehouse.py` | 48 | 1 | 98% | 2 | 1 | 50% | **96%** |
| `app/db/seeds.py` | 105 | 7 | 93% | 32 | 1 | 97% | **94%** |
| `app/services/triage.py` | 123 | 7 | 94% | 36 | 6 | 83% | **92%** |
| `app/schemas/requests.py` | 134 | 6 | 96% | 16 | 6 | 63% | **92%** |
| `app/db/integrity.py` | 53 | 2 | 96% | 12 | 3 | 75% | **92%** |
| `app/api/v1/endpoints/map_layers.py` | 102 | 7 | 93% | 48 | 7 | 85% | **91%** |
| `app/services/dispatch_service.py` | 143 | 10 | 93% | 68 | 14 | 79% | **89%** |
| `app/schemas/auth.py` | 31 | 2 | 94% | 4 | 2 | 50% | **89%** |
| `app/main.py` | 118 | 11 | 91% | 14 | 5 | 64% | **86%** |
| `app/core/security.py` | 104 | 14 | 87% | 22 | 4 | 82% | **86%** |
| `app/db/session.py` | 47 | 4 | 91% | 8 | 4 | 50% | **85%** |
| `app/api/deps.py` | 48 | 6 | 88% | 10 | 1 | 70% | **84%** |
| `app/models/base.py` | 32 | 4 | 88% | 10 | 3 | 70% | **83%** |
| `app/schemas/dispatch.py` | 83 | 9 | 89% | 12 | 3 | 75% | **81%** |
| `app/api/v1/endpoints/requests.py` | 196 | 32 | 84% | 70 | 13 | 81% | **79%** |
| `app/db/locks.py` | 250 | 48 | 81% | 100 | 28 | 72% | **75%** |
| **Total Coverage** | **2060** | **171** | **92%** | **470** | **102** | **78%** | **88%** |

---

## 4. Non-Blocking Warnings

- Two third-party deprecation warnings (`anyio` `CallSpec2` and `starlette.testclient` `httpx`) were observed during test execution; neither originates from application code or affects CI pass status.