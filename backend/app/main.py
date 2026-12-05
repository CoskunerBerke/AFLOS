"""AFLOS FastAPI Backend Application Entrypoint & OpenAPI Documentation (Sprint 3 MVP).

Exposes:
- ``/docs`` (Swagger UI) and ``/redoc`` (ReDoc) interactive OpenAPI 3.1.0 documentation
- ``/openapi.json`` live OpenAPI schema
- ``/health`` operational readiness probe
- ``/api/v1/requests`` (US-01, US-02: Aid request submission, deterministic triage, tracking)
- ``/api/v1/map/layers`` (US-03: GeoJSON FeatureCollection for Leaflet operational map)
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.errors import register_exception_handlers
from app.api.v1 import api_v1_router
from app.db.seeds import seed_database
from app.db.session import create_db_engine, create_session_factory, init_db
from app.models.entities import utcnow

APP_VERSION = "0.3.0-mvp"

OPENAPI_TAGS = [
    {
        "name": "System Health",
        "description": "Liveness and readiness probes for Docker Compose and CI/CD pipelines.",
    },
    {
        "name": "Aid Requests & Triage",
        "description": (
            "Citizen/field emergency aid request intake (`US-01`), unique tracking token "
            "issuance (`AFLOS-TRK-*`), deterministic `0-100` priority scoring & `50m/6h` "
            "spatial duplicate detection (`US-02`)."
        ),
    },
    {
        "name": "GIS Map Layers",
        "description": (
            "RFC 7946 GeoJSON `FeatureCollection` endpoint (`US-03`) delivering color-coded "
            "aid request pins, warehouse capacity/occupancy hubs, and active disaster zones "
            "for Leaflet.js / OpenStreetMap clients."
        ),
    },
]


class HealthCheckOut(BaseModel):
    """Service liveness and metadata payload."""

    status: str = Field(default="ok", examples=["ok"])
    service: str = Field(default="aflos-backend", examples=["aflos-backend"])
    version: str = Field(default=APP_VERSION, examples=[APP_VERSION])
    timestamp: datetime


def create_app(
    *,
    session_factory: Optional[sessionmaker[Session]] = None,
    database_url: Optional[str] = None,
    auto_seed: Optional[bool] = None,
) -> FastAPI:
    """Construct and configure the AFLOS FastAPI application instance."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        owned_engine: Optional[Engine] = None
        if session_factory is not None:
            application.state.session_factory = session_factory
        else:
            owned_engine = create_db_engine(database_url)
            init_db(owned_engine)
            factory = create_session_factory(owned_engine)
            application.state.session_factory = factory

            should_seed = (
                auto_seed
                if auto_seed is not None
                else os.getenv("AFLOS_AUTO_SEED", "false").strip().lower()
                in ("1", "true", "yes", "on")
            )
            if should_seed:
                with factory() as seed_session:
                    seed_database(seed_session)

        try:
            yield
        finally:
            if owned_engine is not None:
                owned_engine.dispose()

    application = FastAPI(
        title="AFLOS — Disaster Logistics & Aid Coordination API",
        summary="Sprint 3 Core MVP Backend (Aid Intake, Deterministic Triage & GIS Map Layers)",
        description=(
            "RESTful API powering **AFLOS (Afet Lojistik ve Yardım Koordinasyon Sistemi)**.\n\n"
            "### Core Capabilities\n"
            "- **US-01 (`POST /api/v1/requests`):** Anonymous/field aid request intake with "
            "Türkiye geospatial boundary checks, `Idempotency-Key` replay safety, and "
            "KVKK-compliant `AFLOS-TRK-*` tracking tokens.\n"
            "- **US-02 (`TriageService` & `GET /api/v1/requests`):** Deterministic `0-100` "
            "priority scoring, `1.0-10.0` urgency index, and `50m / 6h` spatial duplicate "
            "clustering.\n"
            "- **US-03 (`GET /api/v1/map/layers`):** Leaflet-optimized GeoJSON `FeatureCollection` "
            "exposing active requests, warehouse occupancy, and disaster coordination zones."
        ),
        version=APP_VERSION,
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        license_info={
            "name": "Apache 2.0",
            "identifier": "Apache-2.0",
        },
        lifespan=lifespan,
    )

    cors_origins_raw = os.getenv(
        "AFLOS_CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173",
    )
    allowed_origins = [
        origin.strip() for origin in cors_origins_raw.split(",") if origin.strip()
    ]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    @application.get(
        "/health",
        response_model=HealthCheckOut,
        tags=["System Health"],
        summary="Service readiness and version probe",
    )
    def health_check() -> HealthCheckOut:
        return HealthCheckOut(timestamp=utcnow())

    application.include_router(api_v1_router)
    return application


app = create_app()
