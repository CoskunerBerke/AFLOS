# AFLOS — MVP Web Frontend (Issue #48)

Responsive React + TypeScript + Tailwind CSS + Leaflet.js GIS web client for **AFLOS (Disaster Logistics & Aid Coordination System)** covering all Sprint 3 MVP user stories.

## Covered User Stories
- **US-01:** Mobile-responsive Citizen Emergency Need Intake Form + Anonymous KVKK-safe Tracking Code Lookup (`/api/v1/requests`, `/api/v1/requests/track/{code}`).
- **US-02:** Algorithmic Triage Priority Queue (0–100 score, P1–P4 severity bands) & Coordinator Approve/Reject review (`/api/v1/requests/{id}/review`).
- **US-03:** Interactive Leaflet.js / OpenStreetMap Operations Center GIS Map displaying color-coded aid requests, warehouse occupancy pins, coordination zones, category & priority filters, and KVKK ~500m privacy blur (`/api/v1/map/layers`).
- **US-04:** Coordinator One-Click Dispatch Order creation panel (`/api/v1/dispatch`).
- **US-05:** Field Carrier Mission panel displaying assigned route summary, `EN_ROUTE` / `DELIVERED` transitions, and `PLATE_CODE` handover proof (`/api/v1/missions/{id}/status`).
- **US-10:** Read-only Warehouse Capacity Summary cards with occupancy percentage bars and critical stock alerts (`/api/v1/warehouses`).

## Local Development

```bash
cd frontend
npm install
npm run dev
```

App runs on `http://localhost:3000`. By default, `/api/*` requests proxy to `http://127.0.0.1:8000` (FastAPI backend). If the FastAPI backend is offline, the client automatically falls back to a stateful demo simulation seeded identically to `backend/app/db/seeds.py`.

## Build & Tests

```bash
npm run build
npm run test
npm run test:coverage
```
