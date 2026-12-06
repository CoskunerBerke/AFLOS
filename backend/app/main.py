"""FastAPI application factory, unified error handlers & Swagger docs (Sprint 3 MVP)."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.errors import error_response, register_api_error_handler
from app.api.v1.router import api_v1_router
from app.db.integrity import (
    CapacityExceededError,
    ConcurrencyConflictError,
    EntityNotFoundError,
    ImmutableAuditError,
    InsufficientStockError,
    InvalidStateTransitionError,
    NeedAllocationExceededError,
    SlotCapacityExceededError,
)
from app.db.seeds import seed_database
from app.db.session import create_db_engine, create_session_factory, init_db

APP_VERSION = "0.3.0-mvp"


def create_app(
    database_url: str | None = None,
    *,
    seed_on_startup: bool | None = None,
    session_factory: Optional[sessionmaker[Session]] = None,
) -> FastAPI:
    """Create and configure the unified AFLOS FastAPI application instance."""
    owned_engine: Optional[Engine] = None
    if session_factory is None:
        owned_engine = create_db_engine(database_url)
        init_db(owned_engine)
        resolved_factory = create_session_factory(owned_engine)

        should_seed = (
            seed_on_startup
            if seed_on_startup is not None
            else os.getenv("AFLOS_SEED_ON_STARTUP", "true").strip().lower()
            in ("1", "true", "yes", "on")
        )
        if should_seed:
            with resolved_factory() as session:
                seed_database(session)
    else:
        resolved_factory = session_factory

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            eng = getattr(application.state, "engine", None)
            if eng is not None:
                eng.dispose()

    application = FastAPI(
        title="AFLOS — Disaster Logistics & Aid Coordination API",
        summary="Sprint 3 Core MVP Backend (Intake, Triage, Map, Dispatch & Capacity)",
        description=(
            "Unified RESTful API powering **AFLOS**.\n\n"
            "- **US-01 (`POST /api/v1/requests`):** Citizen/field aid intake & "
            "`AFLOS-TRK-*` tracking tokens.\n"
            "- **US-02 (`TriageService` & `GET /api/v1/requests`):** Deterministic "
            "`0-100` priority scoring & `50m/6h` duplicate clustering.\n"
            "- **US-03 (`GET /api/v1/map/layers`):** GeoJSON `FeatureCollection` "
            "for Leaflet operational map.\n"
            "- **US-04 / US-05 / US-10:** Dispatch orders, mission lifecycle, "
            "warehouse capacity control & RBAC."
        ),
        version=APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        license_info={"name": "Apache 2.0", "identifier": "Apache-2.0"},
        lifespan=lifespan,
    )
    application.state.engine = owned_engine
    application.state.session_factory = resolved_factory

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

    register_api_error_handler(application)

    try:
        from app.core.security import (  # type: ignore[import-not-found]
            AuthenticationError,
            PermissionDeniedError,
        )

        @application.exception_handler(AuthenticationError)
        async def _auth_error_handler(
            _: Request, exc: AuthenticationError
        ) -> JSONResponse:
            return error_response(
                status.HTTP_401_UNAUTHORIZED,
                "UNAUTHENTICATED",
                str(exc),
                headers={"WWW-Authenticate": "Bearer"},
            )

        @application.exception_handler(PermissionDeniedError)
        async def _permission_error_handler(
            _: Request, exc: PermissionDeniedError
        ) -> JSONResponse:
            return error_response(status.HTTP_403_FORBIDDEN, "FORBIDDEN", str(exc))

    except ModuleNotFoundError:
        pass

    @application.exception_handler(EntityNotFoundError)
    async def _not_found_handler(_: Request, exc: EntityNotFoundError) -> JSONResponse:
        return error_response(status.HTTP_404_NOT_FOUND, "NOT_FOUND", str(exc))

    @application.exception_handler(CapacityExceededError)
    async def _capacity_exceeded_handler(
        _: Request, exc: CapacityExceededError
    ) -> JSONResponse:
        return error_response(status.HTTP_409_CONFLICT, "CAPACITY_EXCEEDED", str(exc))

    @application.exception_handler(SlotCapacityExceededError)
    async def _slot_exceeded_handler(
        _: Request, exc: SlotCapacityExceededError
    ) -> JSONResponse:
        return error_response(
            status.HTTP_409_CONFLICT, "SLOT_CAPACITY_EXCEEDED", str(exc)
        )

    @application.exception_handler(InsufficientStockError)
    async def _insufficient_stock_handler(
        _: Request, exc: InsufficientStockError
    ) -> JSONResponse:
        return error_response(status.HTTP_409_CONFLICT, "INSUFFICIENT_STOCK", str(exc))

    @application.exception_handler(NeedAllocationExceededError)
    async def _need_exceeded_handler(
        _: Request, exc: NeedAllocationExceededError
    ) -> JSONResponse:
        return error_response(
            status.HTTP_409_CONFLICT, "NEED_ALLOCATION_EXCEEDED", str(exc)
        )

    @application.exception_handler(ConcurrencyConflictError)
    async def _concurrency_conflict_handler(
        _: Request, exc: ConcurrencyConflictError
    ) -> JSONResponse:
        return error_response(
            status.HTTP_409_CONFLICT, "CONCURRENCY_CONFLICT", str(exc)
        )

    @application.exception_handler(ImmutableAuditError)
    async def _immutable_audit_handler(
        _: Request, exc: ImmutableAuditError
    ) -> JSONResponse:
        return error_response(status.HTTP_409_CONFLICT, "IMMUTABLE_AUDIT", str(exc))

    @application.exception_handler(InvalidStateTransitionError)
    async def _invalid_transition_handler(
        _: Request, exc: InvalidStateTransitionError
    ) -> JSONResponse:
        return error_response(
            status.HTTP_400_BAD_REQUEST, "INVALID_STATE_TRANSITION", str(exc)
        )

    @application.exception_handler(ValueError)
    async def _value_error_handler(_: Request, exc: ValueError) -> JSONResponse:
        return error_response(status.HTTP_400_BAD_REQUEST, "BAD_REQUEST", str(exc))

    @application.exception_handler(RequestValidationError)
    async def _validation_error_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        issues = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": err.get("msg", "Invalid value"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return error_response(
            422,
            "ERR_VALIDATION_FAILED",
            "Request payload failed schema validation.",
            details={"issues": issues},
        )

    @application.get("/api/v1/health", tags=["Health"])
    @application.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        """Lightweight liveness probe compatible across all test & Docker suites."""
        return {"status": "ok", "version": APP_VERSION}

    application.include_router(api_v1_router)
    return application


app = create_app()
