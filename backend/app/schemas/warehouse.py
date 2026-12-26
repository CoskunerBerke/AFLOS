"""Warehouse m3 capacity monitoring and mutation schemas (US-10)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class CapacityMutationRequest(BaseModel):
    """Request body for reserving or releasing warehouse cubic-meter capacity."""

    volume_m3: Decimal = Field(
        ..., gt=Decimal("0"), description="Positive volume delta in cubic meters"
    )
    reason: str = Field(default="CARGO_INTAKE", min_length=1, max_length=120)

    @field_validator("reason")
    @classmethod
    def _validate_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reason cannot be empty.")
        return cleaned


class CapacityTransferRequest(BaseModel):
    """Request body for deadlock-free capacity transfer between two warehouses."""

    source_warehouse_id: uuid.UUID
    target_warehouse_id: uuid.UUID
    volume_m3: Decimal = Field(..., gt=Decimal("0"))


class WarehouseCapacityResponse(BaseModel):
    """Serialized warehouse capacity snapshot."""

    id: uuid.UUID
    zone_id: Optional[uuid.UUID] = None
    zone_name: Optional[str] = None
    name: str
    tier: str
    latitude: Decimal
    longitude: Decimal
    max_capacity_m3: Decimal
    used_capacity_m3: Decimal
    available_capacity_m3: Decimal
    occupancy_percent: float
    version: int
    low_stock_alerts: list[str] = Field(default_factory=list)
    categories_present: list[str] = Field(default_factory=list)


class WarehouseListResponse(BaseModel):
    """List wrapper for GET /api/v1/warehouses."""

    items: list[WarehouseCapacityResponse]
    total: int


class CapacityMutationResponse(BaseModel):
    """Confirmation returned after reserving or releasing warehouse capacity."""

    status: str = "APPROVED"
    action: str
    delta_m3: Decimal
    warehouse: WarehouseCapacityResponse
    actor_id: uuid.UUID
    actor_role: str


class CapacityTransferResponse(BaseModel):
    """Confirmation returned after transferring capacity between two warehouses."""

    status: str = "APPROVED"
    volume_m3: Decimal
    source: WarehouseCapacityResponse
    target: WarehouseCapacityResponse
    actor_id: uuid.UUID
    actor_role: str
