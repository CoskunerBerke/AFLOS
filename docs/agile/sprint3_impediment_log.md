# SENG 321 — Sprint 3: Impediment Tracking Register

**Project Title:** AFLOS — Disaster Logistics & Aid Coordination System  
**Course:** SENG 321 (BM 321) — Software Engineering Project  
**Sprint:** Sprint 3 — MVP, CI/CD & Automated Unit Testing (Weight: 25%)  
**Submission Deadline:** December 14, 2026, 23:59  
**Target Release Tag:** `v0.3.0-mvp`  
**Role / Document Owner:** Scrum Master & Agile Process Coach — **Mustafa Çebin (230201024)** (`@Noct-0`)  
**Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  
**Tracking Issue:** [Issue #53](https://github.com/CoskunerBerke/AFLOS/issues/53)

---

## 1. Overview & Objective

The **Impediment Log** is a mandatory Scrum Master deliverable under the BM 321 agile governance framework. Its purpose during Sprint 3 is to:
1. Capture actual dependency, Git integration, workflow, and deployment blockers/risks as soon as they surface.
2. Assign clear ownership and concrete mitigation steps so MVP delivery and CI stability remain protected.
3. Record verified resolution dates and turnaround times for full audit transparency.

---

## 2. Sprint 3 Impediment Status Summary

> **Current Sprint Status (As of December 9, 2026):**  
> **"Zero blocking impediments remain open."**  
> All three backend integration issues identified on December 7 (`IMP-S3-01`, `IMP-S3-02`, `IMP-S3-03`) were resolved the same day, resulting in clean merged builds (`PR #56` and `PR #57`) and passing CI checks. The Vercel serverless deployment trade-offs identified on December 8 (`IMP-S3-04`) have documented environment mitigations (`DATABASE_URL` and `AFLOS_CORS_ORIGINS`), while `render.yaml` and `docker-compose.yml` remain intact as verified fallback targets. No other impediments occurred during Sprint 3.

---

## 3. Sprint 3 Impediment Tracking Register

| Log ID | Date Logged | Reported By | Category | Severity | Description of Blocker / Risk | Current Status | Resolution / Action Taken | Resolved Date | Time to Resolution |
|---|---|---|---|---|---|---|---|---|---|
| **IMP-S3-01** | Dec 7, 2026 | Backend Team (`@Noct-0`, `@ulasbalci0653`) | Dependency / CI Risk | **Medium (P3)** | Invalid duplicate dependency entry `httpx2>=2.0.0,<3.0.0` existed in `backend/requirements.txt` on `feature/sprint3-backend-core` (`httpx` was already declared above it), causing `pip install` and backend CI checks to fail once Python tests were wired into CI. | **Resolved** | Removed the erroneous `httpx2` line in commit `c7e2ec8` and verified clean dependency installation and green CI execution. | Dec 7, 2026 | **Same Day (< 2 hours)** |
| **IMP-S3-02** | Dec 7, 2026 | Mustafa Çebin (`@Noct-0`) & Ulaş Balcı (`@ulasbalci0653`) | Git / Parallel Integration | **High (P2)** | Parallel backend branches `feature/dispatch-capacity-rbac` (`PR #56`) and `feature/sprint3-backend-core` (`PR #57`) both edited the same 10 shared bootstrap/config files (`main.py`, `deps.py`, `router.py`, `services/__init__.py`, `schemas/__init__.py`, `api/__init__.py`, `api/v1/__init__.py`, `api/v1/endpoints/__init__.py`, `pytest.ini`, `requirements.txt`), blocking simultaneous merges due to merge conflicts. | **Resolved** | Sequenced backend merges cleanly without history rewriting: merged `PR #56` (`40ff6db`) into `main` first, then synced `feature/sprint3-backend-core` with `git pull origin main`, unified all 10 shared files in commit `4c8e0a5`, verified all `pytest` suites passed together, and merged `PR #57` (`a82dc6d`). | Dec 7, 2026 | **Same Day (~7.5 hours)** |
| **IMP-S3-03** | Dec 7, 2026 | Backend Review (`@Noct-0`, `@ulasbalci0653`) | Process / Git-Flow | **Low (P4)** | Core backend implementation (`US-01`, `US-02`, `US-03`) on `feature/sprint3-backend-core` initially lacked an open Pull Request linked to Issue `#49`, delaying formal peer review and integration coordination. | **Resolved** | Opened `PR #57` (`feature/sprint3-backend-core -> main`) referencing `Closes #49`, passed CI validation, and completed merge cleanly (`a82dc6d`). | Dec 7, 2026 | **Same Day (< 1 hour to open; merged same day)** |
| **IMP-S3-04** | Dec 8, 2026 | Berke Coşkuner (`@CoskunerBerke`) | DevOps / Deployment Architecture | **Medium (P3)** | Evaluating full-stack deployment on Vercel instead of Render/Railway (`PR #60`, commit `8dea967`, adding `backend/vercel.json`, `backend/index.py`, and `/tmp/aflos_dev.db` SQLite fallback) introduced two operational risks: (1) ephemeral serverless `/tmp` storage can reset stateful dispatch, mission, and warehouse-capacity writes across cold starts, and (2) default `AFLOS_CORS_ORIGINS` (`localhost`) would block requests from a deployed Vercel frontend. | **Mitigated / Monitored** | Audited backend compatibility (`security.py` HMAC JWT works across cold starts; lazy DB init added in `PR #60`) with zero backend code changes required. Documented required Vercel environment setup for DevOps: attach managed PostgreSQL (Neon/Supabase) via `DATABASE_URL` and add the deployed frontend URL to `AFLOS_CORS_ORIGINS`; retained `render.yaml` and `docker-compose.yml` as verified fallback deployment targets. | Dec 8, 2026 | **Same Day (< 2 hours)** |

---

## 4. Impediment Severity Classification Standard

* **Critical / Blocker (P1):** Work is completely halted across multiple team members or blocks submission; urgent Scrum Master intervention required within 4 hours.
* **High (P2):** Significant merge, build, or quality gate risk affecting core deliverables; resolution path required within 24 hours.
* **Medium (P3):** Configuration, dependency, or deployment risk with clear technical mitigation; tracked until verified in CI/staging.
* **Low / Nominal (P4):** Minor workflow or traceability gap resolved immediately during standard review cycles.

---

## 5. Sprint 3 Impediment Governance Policy

1. **Continuous Channel Monitoring:** Blockers and PR dependencies are monitored continuously across team channels (Microsoft Teams / WhatsApp) and GitHub Pull Requests ahead of the December 14, 2026 submission deadline.
2. **History-Preserving Escalation:** Any merge conflict is resolved strictly through standard merge commits (`git pull origin main`) without `push --force` or history rewrites, preserving BM 321 contribution auditability.
3. **Audit Trail:** This register records only verified Sprint 3 impediments and mitigations for transparent evaluation against the BM 321 Agile governance rubric.

---
*Document Maintained by: Mustafa Çebin (230201024) — Scrum Master & Agile Process Coach (`@Noct-0`)*  
*AFLOS Team 2 | BM 321 / SENG 321 Software Engineering Project*
