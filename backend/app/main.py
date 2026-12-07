"""FastAPI application factory and exception mappings for AFLOS Sprint 3 MVP."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_v1_router
from app.core.security import AuthenticationError, PermissionDeniedError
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


def _error_response(
    status_code: int,
    code: str,
    detail: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"code": code, "detail": detail},
        headers=headers,
    )


def create_app(
    database_url: str | None = None,
    *,
    seed_on_startup: bool = True,
) -> FastAPI:
    """Create and configure the AFLOS FastAPI application instance."""
    engine = create_db_engine(database_url)
    init_db(engine)
    session_factory = create_session_factory(engine)

    if seed_on_startup:
        with session_factory() as session:
            seed_database(session)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            application.state.engine.dispose()

    application = FastAPI(
        title="AFLOS — Disaster Logistics & Aid Coordination API",
        version=APP_VERSION,
        description=(
            "Sprint 3 MVP backend providing RBAC authentication, Dispatch Order "
            "creation (US-04), Carrier Mission Lifecycle (US-05), and atomic "
            "Warehouse Capacity Control (US-10) built on Mirza's SQLAlchemy lock layer."
        ),
        lifespan=lifespan,
    )
    application.state.engine = engine
    application.state.session_factory = session_factory

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(AuthenticationError)
    async def _auth_error_handler(
        _: Request, exc: AuthenticationError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_401_UNAUTHORIZED,
            "UNAUTHENTICATED",
            str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        )

    @application.exception_handler(PermissionDeniedError)
    async def _permission_error_handler(
        _: Request, exc: PermissionDeniedError
    ) -> JSONResponse:
        return _error_response(status.HTTP_403_FORBIDDEN, "FORBIDDEN", str(exc))

    @application.exception_handler(EntityNotFoundError)
    async def _not_found_handler(
        _: Request, exc: EntityNotFoundError
    ) -> JSONResponse:
        return _error_response(status.HTTP_404_NOT_FOUND, "NOT_FOUND", str(exc))

    @application.exception_handler(CapacityExceededError)
    async def _capacity_exceeded_handler(
        _: Request, exc: CapacityExceededError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT, "CAPACITY_EXCEEDED", str(exc)
        )

    @application.exception_handler(SlotCapacityExceededError)
    async def _slot_exceeded_handler(
        _: Request, exc: SlotCapacityExceededError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT, "SLOT_CAPACITY_EXCEEDED", str(exc)
        )

    @application.exception_handler(InsufficientStockError)
    async def _insufficient_stock_handler(
        _: Request, exc: InsufficientStockError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT, "INSUFFICIENT_STOCK", str(exc)
        )

    @application.exception_handler(NeedAllocationExceededError)
    async def _need_exceeded_handler(
        _: Request, exc: NeedAllocationExceededError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT, "NEED_ALLOCATION_EXCEEDED", str(exc)
        )

    @application.exception_handler(ConcurrencyConflictError)
    async def _concurrency_conflict_handler(
        _: Request, exc: ConcurrencyConflictError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT, "CONCURRENCY_CONFLICT", str(exc)
        )

    @application.exception_handler(ImmutableAuditError)
    async def _immutable_audit_handler(
        _: Request, exc: ImmutableAuditError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT, "IMMUTABLE_AUDIT", str(exc)
        )

    @application.exception_handler(InvalidStateTransitionError)
    async def _invalid_transition_handler(
        _: Request, exc: InvalidStateTransitionError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_400_BAD_REQUEST, "INVALID_STATE_TRANSITION", str(exc)
        )

    @application.exception_handler(ValueError)
    async def _value_error_handler(_: Request, exc: ValueError) -> JSONResponse:
        return _error_response(
            status.HTTP_400_BAD_REQUEST, "BAD_REQUEST", str(exc)
        )

    @application.get("/api/v1/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        """Lightweight liveness endpoint."""
        return {"status": "ok", "version": APP_VERSION}

    application.include_router(api_v1_router)
    return application


app = create_app()
