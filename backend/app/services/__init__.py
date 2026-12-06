"""Business logic services for AFLOS Sprint 3 MVP."""

from __future__ import annotations

from app.services.triage import DuplicateMatch, TriageResult, TriageService

__all__ = ["DuplicateMatch", "TriageResult", "TriageService"]

try:
    from app.services.dispatch_service import DispatchService  # noqa: F401
    from app.services.warehouse_capacity_service import (  # noqa: F401
        WarehouseCapacityService,
    )

    __all__.extend(["DispatchService", "WarehouseCapacityService"])
except ModuleNotFoundError:
    pass
