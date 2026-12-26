# SENG 321 – Full-Semester Individual Contributions (`CONTRIBUTIONS.md`)

**Project Title:** AFLOS – Disaster Logistics & Aid Coordination System  
**Course:** SENG 321 (BM 321) – Software Engineering Project  
**Scope:** Sprint 1 – Sprint 4 (Final Submission, Target Release `v1.0.0`)  
**Repository:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  

This document records the individual roles, responsibilities, completed deliverables across Sprints 1–4, and verifiable GitHub evidence (Issues, Pull Requests, Active Branches, Peer Reviews, and Commits) for all 7 members of the AFLOS project team.

---

## 1. Summary of Team Members

| # | Full Name | Student Number | GitHub Username | Role Title | Primary Sprint 1 Deliverables & RACI Scope |
|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | [`@kaanklnc`](https://github.com/kaanklnc) | Product Owner and Requirements Engineer | Deliverables 01, 02, 06 (`ACT-01`..`ACT-07`, `ACT-16`, `ACT-20`..`ACT-22`) |
| 2 | **Mustafa Çebin** | 230201024 | [`@Noct-0`](https://github.com/Noct-0) | Scrum Master and Agile Process Coach | Deliverables 04, 05 (`ACT-11`..`ACT-14`, `ACT-19`, `ACT-22`, `ACT-23`) |
| 3 | **Mirza Akgöz** | 230201005 | [`@akgozmirza`](https://github.com/akgozmirza) | Lead Software Architect and Technical Lead | Deliverable 03 (`ACT-07`..`ACT-10`, `ACT-23`) |
| 4 | **Hüseyin Zor** | 230204042 | [`@kurdoglu25`](https://github.com/kurdoglu25) | Lead Software Architect and Technical Lead | Deliverable 03 (`ACT-07`..`ACT-09`, `ACT-23`) |
| 5 | **Berke Coşkuner** | 230201062 | [`@CoskunerBerke`](https://github.com/CoskunerBerke) | DevOps and CI/CD Infrastructure Engineer | Deliverable 05 (`ACT-15`..`ACT-19`, `ACT-23`) |
| 6 | **Onur Şahin** | 230201030 | [`@clickOMorphism`](https://github.com/clickOMorphism) | Quality Assurance and Test Automation Engineer | QA Verification & DoR/Rubric Validation (`ACT-10`, `ACT-21`, `ACT-23`) |
| 7 | **Ulaş Balcı** | 260201301 | [`@ulasbalci0653`](https://github.com/ulasbalci0653) | Implementation and Integration Engineer | Technical Risk/License & API Resource Spike (`ACT-04`, `ACT-08`, `ACT-23`) |

---

## 2. Detailed Individual Contributions & GitHub Evidence

### 2.1. Kaan Kılınç (230204047)
- **GitHub Account:** [`@kaanklnc`](https://github.com/kaanklnc)
- **Role:** Product Owner and Requirements Engineer
- **Responsibilities (RACI):**
  - `ACT-01`, `ACT-02`, `ACT-03`, `ACT-04` (`R/A`, `A`): Authoring the Project Proposal, problem statement, 5 post-disaster coordination failure baselines, stakeholder influence-dependence matrix, 8-risk register, and Apache 2.0 open-source license selection.
  - `ACT-05`, `ACT-06`, `ACT-07` (`R/A`, `A`): Formulating the System Vision, RBAC operational roles, MVP scope boundaries, Mermaid System Context Diagram, and 15 external context interaction contracts (`CTX-01` to `CTX-15`).
  - `ACT-16` (`R`): Initializing standard Git-Flow working branches (`main`, `develop`, and `role/*`).
  - `ACT-20`, `ACT-21`, `ACT-22` (`R/A`, `A`): Authoring the Initial Product Backlog across Epics and prioritized User Stories (`US-01` to `US-10`) with Fibonacci story point estimates, Definition of Ready (DoR), Definition of Done (DoD), and Gherkin (`GIVEN-WHEN-THEN`) acceptance criteria.
- **Completed Artifacts:**
  - [`docs/requirements/01-project-proposal.md`](docs/requirements/01-project-proposal.md)
  - [`docs/requirements/02-system-vision-and-boundary.md`](docs/requirements/02-system-vision-and-boundary.md)
  - [`docs/requirements/06-initial-product-backlog.md`](docs/requirements/06-initial-product-backlog.md)
- **GitHub Traceability Links:**
  - **Issues:**
    - [Issue #1 – [PO] Deliverable 01: Project Proposal & Problem Statement](https://github.com/CoskunerBerke/AFLOS/issues/1)
    - [Issue #2 – [PO] Deliverable 02: System Vision, Boundary Specification & Context Diagram](https://github.com/CoskunerBerke/AFLOS/issues/2)
    - [Issue #6 – [PO] Deliverable 06: Initial Product Backlog & Prioritized User Stories](https://github.com/CoskunerBerke/AFLOS/issues/6)
  - **Pull Requests:**
    - [PR #17 – [PO] Sprint 1 Deliverables: Proposal, System Vision & Initial Backlog (Deliverables 01, 02, 06)](https://github.com/CoskunerBerke/AFLOS/pull/17)
  - **Commits:**
    - [`4999a2b`](https://github.com/CoskunerBerke/AFLOS/commit/4999a2b) – `[PO] Add Sprint 1 Deliverable 1: Detailed Project Proposal`
    - [`a8d17d6`](https://github.com/CoskunerBerke/AFLOS/commit/a8d17d6) – `[PO] Add 4-step anti-false-report verification and refine scope in Project Proposal`
    - [`c9307eb`](https://github.com/CoskunerBerke/AFLOS/commit/c9307eb) – `[PO] Add no-show rollback, partial delivery, road vehicle compatibility, and KVKK encryption requirements`
    - [`389866b`](https://github.com/CoskunerBerke/AFLOS/commit/389866b) – `[PO] Add DDoS protection, zero-cost 2FA handover verification, and multi-drop out-of-scope rule`
    - [`86c6979`](https://github.com/CoskunerBerke/AFLOS/commit/86c6979) – `[PO] Add over-pledging cap, zone-scoped RBAC, cancellation grace period, and single-command docker-compose feasibility`
    - [`4938d38`](https://github.com/CoskunerBerke/AFLOS/commit/4938d38) – `[PO] Add emergency zone evacuation rerouting and driver device failure fallback to Proposal`
    - [`b4da702`](https://github.com/CoskunerBerke/AFLOS/commit/b4da702) – `[PO] Add Sprint 1 Deliverable 2: System Vision, Boundary Specification, and Mermaid Context Diagram`
    - [`5be634f`](https://github.com/CoskunerBerke/AFLOS/commit/5be634f) – `[PO] Add Sprint 1 Deliverable 6: Initial Product Backlog & Prioritized User Stories (Closes #6)`
    - [`e642d36`](https://github.com/CoskunerBerke/AFLOS/commit/e642d36) – `[PO] Align requirements & backlog with Lead Architect review decisions`

---

### 2.2. Mustafa Çebin (230201024)
- **GitHub Account:** [`@Noct-0`](https://github.com/Noct-0)
- **Role:** Scrum Master and Agile Process Coach
- **Responsibilities (RACI):**
  - `ACT-11`, `ACT-12`, `ACT-13`, `ACT-14` (`R/A`): Authoring the Sprint 1 RACI Responsibility Matrix (`ACT-01` to `ACT-23`), facilitating the Sprint 1 Kickoff, Mid-Sprint Stand-up, and Sprint 1 Retrospective ceremonies, maintaining the Impediment Tracking Log (`IMP-01`, `IMP-02`), and administering the GitHub Projects board.
  - `ACT-19`, `ACT-22`, `ACT-23` (`A`, `R`): Enforcing Git-Flow governance, assisting with initial Git-Flow rules and CI workflow bootstrapping, and cross-verifying Sprint 1 deliverable completeness.
- **Completed Artifacts:**
  - [`docs/scrum/04-raci-matrix.md`](docs/scrum/04-raci-matrix.md)
  - [`docs/scrum/04-meeting-minutes.md`](docs/scrum/04-meeting-minutes.md)
  - [`docs/git_flow_rules.md`](docs/git_flow_rules.md) (Initial draft)
- **GitHub Traceability Links:**
  - **Issues:**
    - [Issue #14 – Deliverable 04: Scrum Master (Meeting Minutes & RACI Matrix)](https://github.com/CoskunerBerke/AFLOS/issues/14)
    - [Issue #7 – [DevOps] Deliverable 05: GitHub Repository and Git-Flow Workflow](https://github.com/CoskunerBerke/AFLOS/issues/7)
  - **Pull Requests:**
    - [PR #16 – [SM] Deliverable 04: Meeting Minutes & RACI Matrix](https://github.com/CoskunerBerke/AFLOS/pull/16)
    - [PR #10 – [DevOps] Deliverable 05: GitHub Repository and Git-Flow Workflow](https://github.com/CoskunerBerke/AFLOS/pull/10)
  - **Commits:**
    - [`00c718a`](https://github.com/CoskunerBerke/AFLOS/commit/00c718a) – `[SM] Deliverable 04: Meeting Minutes & RACI Matrix`
    - [`28ed7ac`](https://github.com/CoskunerBerke/AFLOS/commit/28ed7ac) – `Merge pull request #16 from CoskunerBerke/role/scrum-master`
    - [`6ea2746`](https://github.com/CoskunerBerke/AFLOS/commit/6ea2746) – `Add Git-Flow workflow and rules documentation`
    - [`37f34d1`](https://github.com/CoskunerBerke/AFLOS/commit/37f34d1) – `Add CI pipeline configuration for GitHub Actions`
    - [`31528c4`](https://github.com/CoskunerBerke/AFLOS/commit/31528c4) – `Merge pull request #10 from CoskunerBerke/role/devops`

---

### 2.3. Mirza Akgöz (230201005)
- **GitHub Account:** [`@akgozmirza`](https://github.com/akgozmirza)
- **Role:** Lead Software Architect and Technical Lead
- **Responsibilities (RACI):**
  - `ACT-07` (`R`): Modeling external system interactions, context boundaries, and telecommunication blackout fallback flows.
  - `ACT-08`, `ACT-09`, `ACT-10` (`A`, `R/A`): Leading the domain modeling spike, authoring the 3,032-line OpenAPI 3.1.0 specification (`api/openapi.yaml`) and the Architecture Specification Guide (`docs/architecture/03-openapi-draft-guide.md`), and building the automated Python OpenAPI validator (`tools/validate_openapi.py`).
- **Completed Artifacts:**
  - [`api/openapi.yaml`](api/openapi.yaml)
  - [`docs/architecture/03-openapi-draft-guide.md`](docs/architecture/03-openapi-draft-guide.md)
  - [`docs/architecture/openapi-validation-report.json`](docs/architecture/openapi-validation-report.json)
  - [`tools/validate_openapi.py`](tools/validate_openapi.py)
- **GitHub Traceability Links:**
  - **Issues:**
    - [Issue #21 – [ARCH] Deliverable 03: OpenAPI 3.1.0 Contract Draft & Architecture Specification](https://github.com/CoskunerBerke/AFLOS/issues/21)
  - **Pull Requests:**
    - [PR #20 – [ARCH] Deliverable 03: OpenAPI 3.1 Contract Draft & Architecture Specification](https://github.com/CoskunerBerke/AFLOS/pull/20)
  - **Commits:**
    - [`e741277`](https://github.com/CoskunerBerke/AFLOS/commit/e741277) – `[ARCH] Add Sprint 1 Deliverable 3: OpenAPI 3.1 Contract, Architecture Guide, and Validation Tools`
    - [`85efeae`](https://github.com/CoskunerBerke/AFLOS/commit/85efeae) – `[ARCH] Translate OpenAPI architecture guide to English (Deliverable 3)`
    - [`cbda991`](https://github.com/CoskunerBerke/AFLOS/commit/cbda991) – `Merge branch 'develop' into role/architect-mirza`

---

### 2.4. Hüseyin Zor (230204042)
- **GitHub Account:** [`@kurdoglu25`](https://github.com/kurdoglu25)
- **Role:** Lead Software Architect and Technical Lead
- **Responsibilities (RACI):**
  - `ACT-07`, `ACT-08`, `ACT-09` (`R`): Co-designing external context boundaries, emergency aid REST resource modeling, transaction isolation rules for atomic time-slot booking, 5-state shipment lifecycle (`CONFIRMED`, `IN_TRANSIT`, `DELIVERED`, `CANCELLED`, `NO_SHOW`), and 3-tier need deficit formulas in Deliverable 03.
  - `ACT-23` (`R`): Architectural traceability review across Product Backlog (`US-01` to `US-10`) and OpenAPI 3.1.0 endpoints.
- **Completed Artifacts:**
  - Co-author and architectural reviewer of [`api/openapi.yaml`](api/openapi.yaml) and [`docs/architecture/03-openapi-draft-guide.md`](docs/architecture/03-openapi-draft-guide.md)
- **GitHub Traceability Links:**
  - **Issues:**
    - [Issue #21 – [ARCH] Deliverable 03: OpenAPI 3.1.0 Contract Draft & Architecture Specification (Co-Assignee)](https://github.com/CoskunerBerke/AFLOS/issues/21)
  - **Pull Requests:**
    - [PR #20 – [ARCH] Deliverable 03: OpenAPI 3.1 Contract Draft & Architecture Specification](https://github.com/CoskunerBerke/AFLOS/pull/20)

---

### 2.5. Berke Coşkuner (230201062)
- **GitHub Account:** [`@CoskunerBerke`](https://github.com/CoskunerBerke)
- **Role:** DevOps and CI/CD Infrastructure Engineer
- **Responsibilities (RACI):**
  - `ACT-15`, `ACT-16`, `ACT-17`, `ACT-18`, `ACT-19` (`R/A`, `A`, `R`): Creating and administering the shared GitHub repository (`CoskunerBerke/AFLOS`), managing collaborator access for all 7 team members and course evaluators, authoring the comprehensive Git-Flow and branch protection documentation (`docs/git_flow_rules.md`), configuring the automated GitHub Actions CI pipeline (`.github/workflows/ci.yml`) with Python OpenAPI 3.1.0 schema validation, and preparing `README.md`, `CONTRIBUTIONS.md`, and the Sprint 1 release tag (`v0.1.0-sprint1`).
- **Completed Artifacts:**
  - [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
  - [`docs/git_flow_rules.md`](docs/git_flow_rules.md)
  - [`README.md`](README.md)
  - [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md)
- **GitHub Traceability Links:**
  - **Issues:**
    - [Issue #7 – [DevOps] Deliverable 05: GitHub Repository and Git-Flow Workflow](https://github.com/CoskunerBerke/AFLOS/issues/7)
    - [Issue #22 – [DevOps] Deliverable 05: CI Pipeline Validation, Repository Documentation & CONTRIBUTIONS.md](https://github.com/CoskunerBerke/AFLOS/issues/22)
  - **Pull Requests & Peer Reviews:**
    - [PR #20 – Approved & Merged Deliverable 03 OpenAPI 3.1.0 Specification into `develop`](https://github.com/CoskunerBerke/AFLOS/pull/20)
    - [PR #10 – Deliverable 05 Git-Flow & CI Workflow](https://github.com/CoskunerBerke/AFLOS/pull/10)
  - **Commits:**
    - [`84dac75`](https://github.com/CoskunerBerke/AFLOS/commit/84dac75) – `[DevOps] Initial repository structure, role workspaces and system docs`
    - [`f8c34bb`](https://github.com/CoskunerBerke/AFLOS/commit/f8c34bb) – `Merge pull request #8 from CoskunerBerke/role/devops`
    - [`b8befa8`](https://github.com/CoskunerBerke/AFLOS/commit/b8befa8) – `Merge pull request #20 from CoskunerBerke/role/architect-mirza`

---

### 2.6. Onur Şahin (230201030)
- **GitHub Account:** [`@clickOMorphism`](https://github.com/clickOMorphism)
- **Role:** Quality Assurance and Test Automation Engineer
- **Responsibilities (RACI):**
  - `ACT-10` (`R`): Validating the OpenAPI 3.1.0 contract syntax and deterministic HTTP error responses (`400`, `401`, `403`, `404`, `409`, `422`, `429`).
  - `ACT-21` (`R`): Reviewing and verifying testable Gherkin Acceptance Criteria (`GIVEN-WHEN-THEN`) and Definition of Ready (DoR) across all Sprint 1 User Stories (`US-01` to `US-10`).
  - `ACT-23` (`A`): Accountable for cross-verifying Sprint 1 deliverable quality, peer reviewing requirements and backlog Pull Requests, and establishing the Sprint 2 test automation strategy baseline ($\ge 50\%$ coverage requirement).
- **GitHub Traceability Links:**
  - **Issues:**
    - [Issue #19 – [QA] Sprint 2 Test Automation Strategy and Framework Setup](https://github.com/CoskunerBerke/AFLOS/issues/19)
  - **Pull Request Reviews & Merges:**
    - [PR #17 – Peer Reviewed (`APPROVED`) and Merged Sprint 1 Requirements & Backlog (Deliverables 01, 02, 06)](https://github.com/CoskunerBerke/AFLOS/pull/17)
  - **Commits:**
    - [`e64a335`](https://github.com/CoskunerBerke/AFLOS/commit/e64a335) – `Merge pull request #17 from CoskunerBerke/role/product-owner`

---

### 2.7. Ulaş Balcı (260201301)
- **GitHub Account:** [`@ulasbalci0653`](https://github.com/ulasbalci0653)
- **Role:** Implementation and Integration Engineer
- **Responsibilities (RACI):**
  - `ACT-04` (`R`): Evaluating technical implementation risks, single-command `docker-compose` deployment feasibility, and Apache 2.0 open-source license compatibility in Deliverable 01.
  - `ACT-08` (`R`): Conducting the REST resource domain modeling spike and Leaflet interactive map integration feasibility analysis for Deliverable 03.
  - `ACT-23` (`R`): Conducting peer reviews on Sprint 1 deliverables (`PR #16` and `PR #17`) and establishing the application scaffolding baseline for Sprint 2.
- **GitHub Traceability Links:**
  - **Issues:**
    - [Issue #18 – [DEV] Project Scaffolding and Docker Container Baseline](https://github.com/CoskunerBerke/AFLOS/issues/18)
  - **Pull Request Peer Reviews:**
    - [PR #16 – Peer Reviewed (`APPROVED`) Deliverable 04: Meeting Minutes & RACI Matrix](https://github.com/CoskunerBerke/AFLOS/pull/16)
    - [PR #17 – Peer Reviewed (`APPROVED`) Sprint 1 Deliverables: Proposal, System Vision & Initial Backlog](https://github.com/CoskunerBerke/AFLOS/pull/17)

---

## 3. Sprint 2 Individual Contributions & Verifiable GitHub Evidence

Sprint 2 focused on **Detailed Requirements Engineering (IEEE 830 / ISO 29148 SRS & Refined Backlog)**, **ISO/IEC 25010 Quality Measures (NFR)**, **Interactive High-Fidelity UI/UX Prototyping (Figma & Vector HUDs)**, and **Software Architecture (C4 Model & UML Diagrams)**.

### Summary Table for Sprint 2 Deliverables:

| # | Team Member | Student ID | Primary Sprint 2 Deliverables & RACI Scope | Assigned GitHub Issues | Pull Requests & Reviews |
|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | Deliverables 01, 01-B, 02, 03 (IEEE 830 SRS, Refined Backlog, ISO 25010 NFR, User Flows & Figma UI/UX Suite) | [#25](https://github.com/CoskunerBerke/AFLOS/issues/25), [#26](https://github.com/CoskunerBerke/AFLOS/issues/26), [#27](https://github.com/CoskunerBerke/AFLOS/issues/27), [#28](https://github.com/CoskunerBerke/AFLOS/issues/28), [#32](https://github.com/CoskunerBerke/AFLOS/issues/32) | [PR #29](https://github.com/CoskunerBerke/AFLOS/pull/29) (Author), [PR #42](https://github.com/CoskunerBerke/AFLOS/pull/42) (Author), Reviews: [PR #40](https://github.com/CoskunerBerke/AFLOS/pull/40) (Approved), [PR #41](https://github.com/CoskunerBerke/AFLOS/pull/41) (Approved), [PR #39](https://github.com/CoskunerBerke/AFLOS/pull/39) (Approved) |
| 2 | **Hüseyin Zor** | 230204042 | Deliverable 04 (C4 Model Architecture Level 1-3, ADRs, UML Class, Sequence, State, ERD & SQL Schema) | [#30](https://github.com/CoskunerBerke/AFLOS/issues/30), [#31](https://github.com/CoskunerBerke/AFLOS/issues/31) | [PR #40](https://github.com/CoskunerBerke/AFLOS/pull/40) (Author), [PR #41](https://github.com/CoskunerBerke/AFLOS/pull/41) (Author) |
| 3 | **Mirza Akgöz** | 230201005 | Deliverable 04 (Architectural Spikes, C4 Workspace DSL, Sequence Handover Alignment) | [#30](https://github.com/CoskunerBerke/AFLOS/issues/30), [#31](https://github.com/CoskunerBerke/AFLOS/issues/31) | [PR #40](https://github.com/CoskunerBerke/AFLOS/pull/40) (Co-Author), [PR #41](https://github.com/CoskunerBerke/AFLOS/pull/41) (Co-Author) |
| 4 | **Onur Şahin** | 230201030 | Deliverable 02 (NFR Verification Benchmarks, ISO 25010 Measurement Protocols, Load Test Targets) | [#33](https://github.com/CoskunerBerke/AFLOS/issues/33), [#26](https://github.com/CoskunerBerke/AFLOS/issues/26) | [PR #38](https://github.com/CoskunerBerke/AFLOS/pull/38) (Author), [PR #43](https://github.com/CoskunerBerke/AFLOS/pull/43) (Author), Reviews: [PR #29](https://github.com/CoskunerBerke/AFLOS/pull/29) (Approved) |
| 5 | **Mustafa Çebin** | 230201024 | Sprint 2 RACI Responsibility Matrix, Ceremonies & Impediment Log | [#34](https://github.com/CoskunerBerke/AFLOS/issues/34), [#35](https://github.com/CoskunerBerke/AFLOS/issues/35), [#37](https://github.com/CoskunerBerke/AFLOS/issues/37) | [PR #39](https://github.com/CoskunerBerke/AFLOS/pull/39) (Author), [PR #44](https://github.com/CoskunerBerke/AFLOS/pull/44) (Author) |
| 6 | **Berke Coşkuner** | 230201062 | Sprint 2 Release Governance, CI Workflow Integrity, Submission Manifest & Git-Flow Merge Management | [#36](https://github.com/CoskunerBerke/AFLOS/issues/36), [#37](https://github.com/CoskunerBerke/AFLOS/issues/37) | [PR #45](https://github.com/CoskunerBerke/AFLOS/pull/45) (Author), Reviews: [PR #44](https://github.com/CoskunerBerke/AFLOS/pull/44) (Approved & Merged), Tagging (`v0.2.0-sprint2`) |
| 7 | **Ulaş Balcı** | 260201301 | UI/UX Prototyping Review, Component Specifications & Sprint 3 Scaffolding Alignment | [#32](https://github.com/CoskunerBerke/AFLOS/issues/32) | [PR #42](https://github.com/CoskunerBerke/AFLOS/pull/42) (Co-Author) |

---

### Detailed Sprint 2 Records by Member:

#### 3.1. Kaan Kılınç (230204047) — Product Owner & Requirements Engineer
* **Role & Governance:** Product Owner & Lead Requirements Engineer (`@kaanklnc`). Single point of accountability (`A`) for official system specifications and product backlog.
* **Sprint 2 Deliverables Produced:**
  * **Deliverable 01 (Detailed SRS):** [`docs/requirements/07-software-requirements-specification.md`](docs/requirements/07-software-requirements-specification.md) — IEEE Std 830-1998 / ISO/IEC/IEEE 29148:2018 specification encompassing 23 formal requirements (`REQ-FR-101` to `REQ-FR-405`), 4 Use Cases, and Requirements Traceability Matrix (RTM).
  * **Deliverable 01-B (Refined Backlog):** [`docs/requirements/06-refined-product-backlog.md`](docs/requirements/06-refined-product-backlog.md) — Master backlog sized at 64 Story Points (Fibonacci), MoSCoW prioritization, and Gherkin (`GIVEN-WHEN-THEN`) acceptance criteria.
  * **Deliverable 02 (NFR Quality Specification):** [`docs/requirements/08-non-functional-requirements.md`](docs/requirements/08-non-functional-requirements.md) — ISO/IEC 25010 quality metrics (<=200ms latency, 10,000 active users, 1,500 TPS, 99.9% uptime SLO, Offline-First PWA sync).
  * **Deliverable 03 (UI/UX & User-Flows):** [`docs/requirements/09-user-flows-and-ui-spec.md`](docs/requirements/09-user-flows-and-ui-spec.md) & [`docs/ui_ux/figma_prototype.md`](docs/ui_ux/figma_prototype.md) — 4 end-to-end Mermaid user flows, design system tokens, public Figma prototype links, and 6 high-fidelity SVG vector frames.
* **GitHub Traceability Links:**
  * **Issues:** [#25](https://github.com/CoskunerBerke/AFLOS/issues/25), [#26](https://github.com/CoskunerBerke/AFLOS/issues/26), [#27](https://github.com/CoskunerBerke/AFLOS/issues/27), [#28](https://github.com/CoskunerBerke/AFLOS/issues/28), [#32](https://github.com/CoskunerBerke/AFLOS/issues/32)
  * **Pull Requests:** 
    * [PR #29 – [PO] Sprint 2 Requirements Engineering: Detailed SRS, ISO 25010 NFRs, User-Flows & Refined Backlog](https://github.com/CoskunerBerke/AFLOS/pull/29) (Merged)
    * [PR #42 – [UX] Deliverable 03: Interactive Figma UI/UX Prototypes & Vector Screens](https://github.com/CoskunerBerke/AFLOS/pull/42) (Merged)
  * **Peer Review Approvals Given:**
    * Approved [PR #40](https://github.com/CoskunerBerke/AFLOS/pull/40) (C4 Architecture Model by Hüseyin)
    * Approved [PR #41](https://github.com/CoskunerBerke/AFLOS/pull/41) (UML Diagrams by Hüseyin)
    * Approved [PR #39](https://github.com/CoskunerBerke/AFLOS/pull/39) (RACI Matrix by Mustafa)

#### 3.2. Hüseyin Zor (230204042) — Lead Software Architect
* **Role & Governance:** Lead Software Architect (`@kurdoglu25`). Single point of accountability (`A`) for structural and behavioral architectural modeling.
* **Sprint 2 Deliverables Produced:**
  * **Deliverable 04 (C4 Architecture Model):** [`docs/architecture/c4_model.md`](docs/architecture/c4_model.md) — C4 Context (Level 1), Containers (Level 2), and Components (Level 3) with Structurizr DSL (`aflos_c4_workspace.dsl`), DOT, MMD, and SVG diagrams.
  * **Deliverable 04 (UML Structural & Behavioral Modeling):** [`docs/architecture/uml_diagrams.md`](docs/architecture/uml_diagrams.md) — UML Class Diagram, Entity Relationship Diagram (ERD), State Machine Diagram (Aid Request Lifecycle), Sequence Diagrams (Citizen Request, Allocation & Dispatch, Offline Sync), and relational SQL schema (`uml_schema_proposal.sql`).
* **GitHub Traceability Links:**
  * **Issues:** [#30](https://github.com/CoskunerBerke/AFLOS/issues/30), [#31](https://github.com/CoskunerBerke/AFLOS/issues/31)
  * **Pull Requests:** [PR #40](https://github.com/CoskunerBerke/AFLOS/pull/40) (Merged), [PR #41](https://github.com/CoskunerBerke/AFLOS/pull/41) (Merged)

#### 3.3. Mirza Akgöz (230201005) — Lead Software Architect
* **Role & Governance:** Lead Software Architect (`@akgozmirza`). Co-architect for system boundaries and data integrity.
* **Sprint 2 Deliverables Produced:**
  * Co-designed C4 Container boundaries and microservice data models in alignment with the OpenAPI 3.1.0 contract.
  * Reviewed and validated UML Sequence diagrams against offline-first telecommunication blackout constraints.
* **GitHub Traceability Links:**
  * **Issues:** [#30](https://github.com/CoskunerBerke/AFLOS/issues/30), [#31](https://github.com/CoskunerBerke/AFLOS/issues/31)
  * **Pull Requests:** [PR #40](https://github.com/CoskunerBerke/AFLOS/pull/40), [PR #41](https://github.com/CoskunerBerke/AFLOS/pull/41)

#### 3.4. Onur Şahin (230201030) — Quality Assurance & Test Automation Lead
* **Role & Governance:** QA & Test Automation Lead (`@clickOMorphism`). Single point of accountability (`A`) for quality measure verification and test benchmarks.
* **Sprint 2 Deliverables Produced:**
  * **Deliverable 02 (QA NFR Benchmarks):** [`docs/quality/nfr_quality_measures.md`](docs/quality/nfr_quality_measures.md) — Load testing benchmarks, Locust/k6 test execution criteria, PostGIS query thresholds, and ISO 25010 verification protocols.
* **GitHub Traceability Links:**
  * **Issues:** [#33](https://github.com/CoskunerBerke/AFLOS/issues/33)
  * **Pull Requests:** [PR #38](https://github.com/CoskunerBerke/AFLOS/pull/38) (Merged to `role/qa`), [PR #43](https://github.com/CoskunerBerke/AFLOS/pull/43) (Merged to `develop`)
  * **Peer Review Approvals Given:** Approved [PR #29](https://github.com/CoskunerBerke/AFLOS/pull/29) (Sprint 2 Requirements Engineering)

#### 3.5. Mustafa Çebin (230201024) — Scrum Master & Agile Coach
* **Role & Governance:** Scrum Master (`@Noct-0`). Responsible for team operating model, Agile ceremony cadence, and RACI governance.
* **Sprint 2 Deliverables Produced:**
  * **Sprint 2 RACI Matrix:** [`docs/agile/raci_matrix_sprint2.md`](docs/agile/raci_matrix_sprint2.md) — Balanced responsibility matrix covering all 24 engineering activities across Sprint 2.
  * **Agile Ceremonies & Impediment Log:** [`docs/agile/sprint2_ceremonies.md`](docs/agile/sprint2_ceremonies.md) & [`docs/agile/impediment_log.md`](docs/agile/impediment_log.md) — Sprint 1 retrospective improvements, Sprint 2 kickoff & pre-submission review minutes, and impediment tracking register (`IMP-S2-01`).
* **GitHub Traceability Links:**
  * **Issues:** [#34](https://github.com/CoskunerBerke/AFLOS/issues/34), [#35](https://github.com/CoskunerBerke/AFLOS/issues/35), [#37](https://github.com/CoskunerBerke/AFLOS/issues/37)
  * **Pull Requests:** [PR #39](https://github.com/CoskunerBerke/AFLOS/pull/39) (Merged), [PR #44](https://github.com/CoskunerBerke/AFLOS/pull/44) (Merged)

#### 3.6. Berke Coşkuner (230201062) — DevOps & CI/CD Infrastructure Lead
* **Role & Governance:** DevOps Engineer (`@CoskunerBerke`). Single point of accountability (`A`) for Git-Flow governance, release tags (`v0.2.0-sprint2`), automated CI pipelines, and official Microsoft Teams submission (`S2-ACT-16`, `S2-ACT-17`, `S2-ACT-24`).
* **Sprint 2 Deliverables Produced:**
  * **CI Pipeline Upgrade:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) — Automated verification of all Sprint 1 and Sprint 2 deliverables, architecture models (C4, UML, SQL schema), and OpenAPI 3.1.0 validation.
  * **Sprint 2 Submission Manifest & Cover Sheet:** [`docs/submissions/sprint2_submission_manifest.md`](docs/submissions/sprint2_submission_manifest.md) & updated [`README.md`](README.md) indexing all Sprint 2 deliverables.
  * **Git-Flow Merge & Release Management:** Peer review approval and merge of `PR #44`, integration into `develop` and `main`, and publication of official GitHub Release [`v0.2.0-sprint2`](https://github.com/CoskunerBerke/AFLOS/releases/tag/v0.2.0-sprint2).
* **GitHub Traceability Links:**
  * **Issues:** [#36](https://github.com/CoskunerBerke/AFLOS/issues/36), [#37](https://github.com/CoskunerBerke/AFLOS/issues/37)
  * **Pull Requests & Peer Reviews:** [PR #45](https://github.com/CoskunerBerke/AFLOS/pull/45) (Author & Merged), Approved & Merged [PR #44](https://github.com/CoskunerBerke/AFLOS/pull/44)

#### 3.7. Ulaş Balcı (260201301) — Implementation & UI Co-Designer
* **Role & Governance:** Implementation & Integration Engineer (`@ulasbalci0653`). Responsible for UI component specifications and Sprint 3 backend preparation.
* **Sprint 2 Deliverables Produced:**
  * Review and validation of UI/UX design components against the Sphere humanitarian taxonomy and technical database entity constraints.
* **GitHub Traceability Links:**
  * **Issues:** [#32](https://github.com/CoskunerBerke/AFLOS/issues/32)
  * **Pull Requests:** [PR #42](https://github.com/CoskunerBerke/AFLOS/pull/42)

---

## 4. Sprint 3 Individual Contributions & GitHub Evidence (`v0.3.0-mvp`)

Sprint 3 delivered the first working MVP (`backend/` FastAPI + PostgreSQL/PostGIS + Alembic, `frontend/` React + TypeScript + Leaflet GIS), a 4-job GitHub Actions CI pipeline, automated unit/integration/E2E tests (**63 backend passed at 91.56% coverage** + **15 frontend passed**), full-stack Docker Compose, and live deployment at [https://aflos.vercel.app](https://aflos.vercel.app).

| # | Team Member | Student ID | Sprint 3 Role & Scope | Issues | Pull Requests & Reviews |
|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | Frontend MVP (`frontend/`), Leaflet GIS map, 6 RBAC portals, 15 Vitest unit tests, `frontend/Dockerfile` | [#48](https://github.com/CoskunerBerke/AFLOS/issues/48), [#54](https://github.com/CoskunerBerke/AFLOS/issues/54) | [PR #63](https://github.com/CoskunerBerke/AFLOS/pull/63) (Author), Review: [PR #62](https://github.com/CoskunerBerke/AFLOS/pull/62) (Approved) |
| 2 | **Ulaş Balcı** | 260201301 | Backend Core: Request intake (US-01), Triage engine (US-02), GeoJSON Map Layers (US-03), unit/API tests | [#49](https://github.com/CoskunerBerke/AFLOS/issues/49) | [PR #57](https://github.com/CoskunerBerke/AFLOS/pull/57) (Author) |
| 3 | **Mustafa Çebin** | 230201024 | Backend Dispatch (US-04), Mission Status (US-05), Warehouse Capacity (US-10), RBAC, Sprint 3 RACI & ceremonies | [#47](https://github.com/CoskunerBerke/AFLOS/issues/47), [#53](https://github.com/CoskunerBerke/AFLOS/issues/53), [#54](https://github.com/CoskunerBerke/AFLOS/issues/54) | [PR #56](https://github.com/CoskunerBerke/AFLOS/pull/56) (Author), [PR #66](https://github.com/CoskunerBerke/AFLOS/pull/66) (Author) |
| 4 | **Hüseyin Zor** | 230204042 | PostgreSQL/PostGIS schema parity, SQLAlchemy ORM audit, Alembic migrations & migration tests | [#50](https://github.com/CoskunerBerke/AFLOS/issues/50) | [PR #64](https://github.com/CoskunerBerke/AFLOS/pull/64) (Author) |
| 5 | **Mirza Akgöz** | 230201005 | Demo seed data (`seeds.py`), row-level concurrency locks (`locks.py`), DB integrity constraints & tests | [#55](https://github.com/CoskunerBerke/AFLOS/issues/55) | [PR #46](https://github.com/CoskunerBerke/AFLOS/pull/46) (Author) |
| 6 | **Onur Şahin** | 230201030 | Sprint 3 E2E workflow tests (`test_e2e_sprint3_flow.py`), coverage gate verification & QA test report | [#51](https://github.com/CoskunerBerke/AFLOS/issues/51) | [PR #62](https://github.com/CoskunerBerke/AFLOS/pull/62) (Author) |
| 7 | **Berke Coşkuner** | 230201062 | Docker & Compose (`backend`, `db`, `frontend`), GitHub Actions CI (`>=50%` cov, artifacts, Docker smoke test), Vercel live deploy (`aflos.vercel.app`), PR reviews & `v0.3.0-mvp` release | [#52](https://github.com/CoskunerBerke/AFLOS/issues/52), [#54](https://github.com/CoskunerBerke/AFLOS/issues/54) | [PR #58](https://github.com/CoskunerBerke/AFLOS/pull/58), [PR #60](https://github.com/CoskunerBerke/AFLOS/pull/60), [PR #65](https://github.com/CoskunerBerke/AFLOS/pull/65), Reviews: [PR #57](https://github.com/CoskunerBerke/AFLOS/pull/57), [PR #63](https://github.com/CoskunerBerke/AFLOS/pull/63), [PR #64](https://github.com/CoskunerBerke/AFLOS/pull/64), [PR #66](https://github.com/CoskunerBerke/AFLOS/pull/66) |

### Key Sprint 3 Artifacts by Member
- **Kaan Kılınç (`@kaanklnc`):** [`frontend/`](frontend/), [`docs/agile/sprint3_action_plan.md`](docs/agile/sprint3_action_plan.md)
- **Ulaş Balcı (`@ulasbalci0653`):** [`backend/app/api/v1/endpoints/requests.py`](backend/app/api/v1/endpoints/requests.py), [`backend/app/api/v1/endpoints/map_layers.py`](backend/app/api/v1/endpoints/map_layers.py), [`backend/app/services/triage.py`](backend/app/services/triage.py), [`backend/tests/test_requests_api.py`](backend/tests/test_requests_api.py), [`backend/tests/test_map_layers_api.py`](backend/tests/test_map_layers_api.py), [`backend/tests/test_triage_service.py`](backend/tests/test_triage_service.py)
- **Mustafa Çebin (`@Noct-0`):** [`backend/app/api/v1/endpoints/dispatch.py`](backend/app/api/v1/endpoints/dispatch.py), [`backend/app/api/v1/endpoints/warehouses.py`](backend/app/api/v1/endpoints/warehouses.py), [`backend/app/core/security.py`](backend/app/core/security.py), [`backend/app/services/dispatch_service.py`](backend/app/services/dispatch_service.py), [`backend/app/services/warehouse_capacity_service.py`](backend/app/services/warehouse_capacity_service.py), [`docs/agile/raci_matrix_sprint3.md`](docs/agile/raci_matrix_sprint3.md), [`docs/agile/sprint3_ceremonies.md`](docs/agile/sprint3_ceremonies.md), [`docs/agile/sprint3_impediment_log.md`](docs/agile/sprint3_impediment_log.md)
- **Hüseyin Zor (`@kurdoglu25`):** [`backend/alembic/`](backend/alembic/), [`backend/alembic.ini`](backend/alembic.ini), [`backend/app/models/entities.py`](backend/app/models/entities.py), [`backend/tests/test_alembic_migrations.py`](backend/tests/test_alembic_migrations.py)
- **Mirza Akgöz (`@akgozmirza`):** [`backend/app/db/seeds.py`](backend/app/db/seeds.py), [`backend/app/db/locks.py`](backend/app/db/locks.py), [`backend/app/db/integrity.py`](backend/app/db/integrity.py), [`backend/app/db/integrity.sql`](backend/app/db/integrity.sql), [`backend/tests/test_concurrency_locks.py`](backend/tests/test_concurrency_locks.py), [`backend/tests/test_db_integrity.py`](backend/tests/test_db_integrity.py), [`backend/tests/test_seeds.py`](backend/tests/test_seeds.py)
- **Onur Şahin (`@clickOMorphism`):** [`backend/tests/test_e2e_sprint3_flow.py`](backend/tests/test_e2e_sprint3_flow.py), [`docs/testing/sprint3_test_and_coverage_report.md`](docs/testing/sprint3_test_and_coverage_report.md)
- **Berke Coşkuner (`@CoskunerBerke`):** [`backend/Dockerfile`](backend/Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`backend/vercel.json`](backend/vercel.json), [`backend/index.py`](backend/index.py), [`render.yaml`](render.yaml), [`.env.example`](.env.example), [`docs/submissions/sprint3_submission_manifest.md`](docs/submissions/sprint3_submission_manifest.md)


---

## 5. Sprint 4 / Final Delivery Individual Contributions & Verifiable GitHub Evidence (`v1.0.0`)

Sprint 4 / Final Submission (Weight: **40%**, Deadline: **December 27, 2026, 23:59**) expands AFLOS with immutable admin audit logs (`US-10`), live fleet vehicle and time-slot APIs, SonarQube static code analysis and Playwright browser E2E tests integrated into a 6-job GitHub Actions CI pipeline, zero-drift C4/UML alignment with an architecture defense dossier, and technical-debt refactoring (`locks.py` / `integrity.py`).

| # | Team Member | Student ID | Sprint 4 Official Role & Focus | Issues | Pull Requests / Active Branches & Reviews |
|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | Product Owner & Requirements Engineer *(Frontend Lead & PO)* | [#72](https://github.com/CoskunerBerke/AFLOS/issues/72) | Ready on branch `feature/issue72-sprint4-frontend-po` (`7ebc962`, [CI Run #149](https://github.com/CoskunerBerke/AFLOS/actions/runs/51830942431) passed; awaiting PR merge into `develop`) |
| 2 | **Mustafa Çebin** | 230201024 | Scrum Master & Agile Process Coach *(Cross-Role BE & SM)* | [#74](https://github.com/CoskunerBerke/AFLOS/issues/74), [#75](https://github.com/CoskunerBerke/AFLOS/issues/75) | [PR #77](https://github.com/CoskunerBerke/AFLOS/pull/77) (Author, merged into `develop` `9078dd8`); `#75` In Progress (`docs/agile/*`, `CONTRIBUTIONS.md`, `final_submission_manifest.md`) |
| 3 | **Ulaş Balcı** | 260201301 | Implementation & Integration Engineer *(Backend Lead)* | [#73](https://github.com/CoskunerBerke/AFLOS/issues/73) | Ready on branch `feature/sprint4-backend-core` (`e02247a`; awaiting `develop` sync & PR merge) |
| 4 | **Hüseyin Zor** | 230204042 | Lead Software Architect & Technical Lead *(DB Lead)* | [#76](https://github.com/CoskunerBerke/AFLOS/issues/76) | [PR #79](https://github.com/CoskunerBerke/AFLOS/pull/79) (Author, merged into `develop` `9730385`); Review: [PR #80](https://github.com/CoskunerBerke/AFLOS/pull/80) (Approved) |
| 5 | **Mirza Akgöz** | 230201005 | Lead Software Architect & Technical Lead *(SonarQube & DB)* | [#70](https://github.com/CoskunerBerke/AFLOS/issues/70) | [PR #80](https://github.com/CoskunerBerke/AFLOS/pull/80) (Author, merged into `develop` `4781729`); Review: [PR #79](https://github.com/CoskunerBerke/AFLOS/pull/79) (Approved) |
| 6 | **Onur Şahin** | 230201030 | Quality Assurance & Test Automation Engineer *(E2E Lead)* | [#71](https://github.com/CoskunerBerke/AFLOS/issues/71) | [PR #81](https://github.com/CoskunerBerke/AFLOS/pull/81) (Author, merged into `main` `25de6d5`, synced into `develop` `b226697`, automated in CI via `PR #82`); written report `docs/testing/final_integration_and_e2e_report.md` pending |
| 7 | **Berke Coşkuner** | 230201062 | DevOps & CI/CD Infrastructure Engineer *(SonarQube & Release)* | [#69](https://github.com/CoskunerBerke/AFLOS/issues/69) | [PR #78](https://github.com/CoskunerBerke/AFLOS/pull/78) (merged `41558da`) & [PR #82](https://github.com/CoskunerBerke/AFLOS/pull/82) (merged `d6165a3`, 6/6 CI green on Runs `#161`–`#162`); Review: [PR #77](https://github.com/CoskunerBerke/AFLOS/pull/77) (Approved); `v1.0.0` tag pending final merges |

### Key Sprint 4 Artifacts & Verified Commits by Member
- **Mustafa Çebin (`@Noct-0`):** Commit [`9695c7a`](https://github.com/CoskunerBerke/AFLOS/commit/9695c7a) (`PR #77` — `backend/app/api/v1/endpoints/admin.py`, `vehicles.py`, `time_slots.py`, `backend/app/services/audit_service.py`, `vehicle_service.py`, `time_slot_service.py`, `backend/app/schemas/audit.py`, `vehicle.py`, `time_slot.py`, `backend/tests/test_sprint4_audit_vehicles_slots.py`; 23 new tests, 82/82 passed at 92.67% cov standalone); Issue `#75` artifacts (`docs/agile/raci_matrix_sprint4.md`, `docs/agile/sprint4_ceremonies.md`, `docs/agile/sprint4_impediment_log.md`, `docs/agile/sprint4_retrospective.md`, `docs/submissions/final_submission_manifest.md`, updated `CONTRIBUTIONS.md`).
- **Berke Coşkuner (`@CoskunerBerke`):** Commits [`40705ba`](https://github.com/CoskunerBerke/AFLOS/commit/40705ba) (`PR #78` — `sonar-project.properties`, `docker-compose.sonar.yml`, `.dockerignore`, `.github/workflows/ci.yml` SonarQube scan + FE coverage + Sprint 4 Docker checks, `README.md`) and [`ac8f724`](https://github.com/CoskunerBerke/AFLOS/commit/ac8f724) (`PR #82` — `d6165a3`, upgraded CI actions to Node 24 / `@v7` / `@v8` / SonarQube `@v9`, added `e2e-tests` Playwright Chromium CI job, added `frontend` healthcheck in `docker-compose.yml`, updated `.dockerignore`, `.gitignore`, `README.md`); merge & sync commits `9078dd8`, `41558da`, `1914e3f`, `b226697` (6/6 CI green on Runs `#161`–`#162`); peer review approval on `PR #77`.
- **Hüseyin Zor (`@kurdoglu25`):** Commits `8d35948`, `8fb3eb4`, `259206c`, `d0d60f1` (`PR #79` — `backend/tests/test_alembic_migrations.py`, `docs/architecture/c4_model.md`, `docs/architecture/uml_diagrams.md`, `docs/architecture/uml_schema_proposal.sql`, 9 updated SVGs, `docs/architecture/final_architecture_defense.md`, and CI NGINX `:3000` readiness loop fix); peer review approval on `PR #80`.
- **Mirza Akgöz (`@akgozmirza`):** Commits `f4e0313`, `50426a2`, `dfa7168` (`PR #80` — `docs/quality/sonarqube_technical_debt_report.md` + 5 before/after screenshots under `docs/quality/screenshots/`, refactored `backend/app/db/locks.py` [cognitive complexity `92 -> 56`, coverage `80.8% -> 100%`] and `backend/app/db/integrity.py` [`11 -> 8`], `backend/tests/test_lock_retry_paths.py` [19 new tests]; post-merge `develop` suite **105 passed, 1 skipped, 95% cov**); peer review approval on `PR #79`.
- **Onur Şahin (`@clickOMorphism`):** Commit `e4b101b` (`PR #81` — `frontend/e2e/conftest.py`, `frontend/e2e/requirements.txt`, `frontend/e2e/test_aflos_browser_flow.py`, `frontend/package.json`; **2/2 Playwright E2E workflows passed in 6.09s** against isolated SQLite, synced to `develop` via `b226697`, and running in CI via `PR #82`). *(Note: Git author email on `e4b101b` is unlinked from GitHub profile; Docker/PostGIS E2E check and `docs/testing/final_integration_and_e2e_report.md` remain tracked under `IMP-S4-03`.)*
- **Kaan Kılınç (`@kaanklnc`):** Branch `feature/issue72-sprint4-frontend-po`, commit `7ebc962` (green [CI Run #149](https://github.com/CoskunerBerke/AFLOS/actions/runs/51830942431) — `frontend/src/components/AuditLogPanel.tsx`, updated `CoordinatorPanel.tsx`, `WarehouseSummary.tsx`, `apiClient.ts`, `frontend/vite.config.ts`, **28 Vitest tests at 77.91% statement/line coverage**, frontend SonarQube cleanup, and `docs/submissions/final_demo_and_defense_guide.md`). *(Awaiting PR open & merge into `develop`.)*
- **Ulaş Balcı (`@ulasbalci0653`):** Branch `feature/sprint4-backend-core`, commit `e02247a` (`backend/alembic/versions/0002_sprint4_citizen_registration_fields.py`, `backend/app/api/v1/endpoints/auth.py`, `dashboard.py`, `inventory.py`, `backend/app/services/inventory_alert_service.py`, `backend/tests/test_sprint4_auth_inventory_dashboard.py`; 80/80 pytest ~92% cov standalone). *(Awaiting `develop` sync & PR merge into `develop`.)*

---

## 6. Full-Semester Cumulative Role Ownership Summary (Sprints 1–4)

| # | Team Member | Student ID | Named BM 321 Role | Sprint 1 (`v0.1.0-sprint1`) | Sprint 2 (`v0.2.0-sprint2`) | Sprint 3 (`v0.3.0-mvp`) | Sprint 4 (`v1.0.0` Target) |
|---|---|---|---|---|---|---|---|
| 1 | **Kaan Kılınç** | 230204047 | Product Owner & Requirements Engineer | Proposal, Vision, Initial Backlog (`PR #17`) | SRS, Refined Backlog, NFR, Figma (`PR #29`, `#42`) | React/TS + Leaflet GIS MVP (`PR #63`) | Live Sprint 4 UI, SonarQube FE, Demo Guide (`#72` branch) |
| 2 | **Mustafa Çebin** | 230201024 | Scrum Master & Agile Process Coach | RACI, Minutes, Git-Flow init (`PR #16`, `#10`) | Sprint 2 RACI, Ceremonies, Impediments (`PR #39`, `#44`) | Dispatch/Mission/Capacity/RBAC (`PR #56`) & Agile docs (`PR #66`) | Audit/Vehicles/Time-Slots (`PR #77`) & Final Governance/Manifest (`#75`) |
| 3 | **Onur Şahin** | 230201030 | QA & Test Automation Engineer | OpenAPI/DoR QA Review (`PR #17` review) | NFR Quality Measures (`PR #38`, `#43`) | Pytest E2E & Coverage Report (`PR #62`) | Playwright Browser E2E (`PR #81`) & Final QA Report (`#71`) |
| 4 | **Hüseyin Zor** | 230204042 | Lead Software Architect & Technical Lead | OpenAPI 3.1.0 Co-Author (`PR #20`) | C4 Model & UML Diagrams (`PR #40`, `#41`) | PostGIS Parity & Alembic (`PR #64`) | Alembic Parity, C4/UML SVGs, Defense Dossier (`PR #79`) |
| 5 | **Berke Coşkuner** | 230201062 | DevOps & CI/CD Infrastructure Engineer | Repo, CI & Git-Flow (`PR #10`, `#20`) | CI Upgrade, Manifest & `v0.2.0` (`PR #45`) | Docker, CI, Vercel & `v0.3.0-mvp` (`PR #58`, `#60`, `#65`) | SonarQube & E2E CI (`PR #78`, `#82`), Final Docker/Vercel & `v1.0.0` (`#69`) |
| 6 | **Mirza Akgöz** | 230201005 | Lead Software Architect & Technical Lead | OpenAPI 3.1.0 & Validator (`PR #20`) | C4 DSL & Sequence Alignment (`PR #40`, `#41`) | Seeds, Locks & DB Integrity (`PR #46`) | SonarQube Debt Report & Lock Refactor (`PR #80`) |
| 7 | **Ulaş Balcı** | 260201301 | Implementation & Integration Engineer | Risk/License Spike & Reviews (`PR #16`, `#17`) | UI/UX Component Co-Design (`PR #42`) | Request Intake, Triage, Map Layers (`PR #57`) | Citizen Register, Alerts & Dashboard (`#73` branch) |
