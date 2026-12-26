"""Pydantic v2 schemas for fleet vehicles (US-04 dispatch assignment)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class VehicleResponse(BaseModel):
    """Serialized transport vehicle with live dispatch availability status."""

    id: uuid.UUID
    plate: str
    license_plate: str
    vehicle_type: str
    capacity_kg: Decimal
    capacity_m3: Decimal
    carrier_id: uuid.UUID
    carrier_name: Optional[str] = None
    active_mission_id: Optional[uuid.UUID] = None
    is_available: bool


class VehicleListResponse(BaseModel):
    """List wrapper for GET /api/v1/vehicles."""

    items: list[VehicleResponse]
    total: int
