"""Pydantic v2 schemas for aid-zone arrival time slots (US-04)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class TimeSlotResponse(BaseModel):
    """Serialized zone arrival window aligned with frontend TimeSlotOption."""

    id: uuid.UUID
    zone_id: uuid.UUID
    zone_name: str
    zone_status: str
    starts_at: datetime
    ends_at: datetime
    max_vehicles: int
    assigned_vehicles: int
    available_slots: int
    has_capacity: bool
    label: str
    version: int


class TimeSlotListResponse(BaseModel):
    """List wrapper for GET /api/v1/time-slots."""

    items: list[TimeSlotResponse]
    total: int
