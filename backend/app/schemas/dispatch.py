"""Dispatch order (US-04) and carrier mission status (US-05) Pydantic schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class ShipmentStatusEnum(str, Enum):
    """Allowed Shipment lifecycle states matching entities.SHIPMENT_STATUSES."""

    ASSIGNED = "ASSIGNED"
    CONFIRMED = "CONFIRMED"
    IN_TRANSIT = "IN_TRANSIT"
    EN_ROUTE = "EN_ROUTE"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    NO_SHOW = "NO_SHOW"


class ProofMethodEnum(str, Enum):
    """Handover verification methods matching entities.PROOF_METHODS."""

    PLATE_CODE = "PLATE_CODE"
    SIGNED_QR = "SIGNED_QR"


class DispatchItemInput(BaseModel):
    """Supply line item pledged for a dispatch order."""

    aid_need_id: uuid.UUID
    pledged_quantity: Decimal = Field(..., gt=Decimal("0"))
    stock_item_id: Optional[uuid.UUID] = None


class DispatchCreateRequest(BaseModel):
    """Request body for POST /api/v1/dispatch (US-04)."""

    vehicle_id: uuid.UUID
    target_zone_id: uuid.UUID
    time_slot_id: uuid.UUID
    carrier_id: Optional[uuid.UUID] = None
    source_warehouse_id: Optional[uuid.UUID] = None
    aid_request_id: Optional[uuid.UUID] = None
    items: list[DispatchItemInput] = Field(default_factory=list)


class MissionStatusUpdateRequest(BaseModel):
    """Request body for PATCH /api/v1/missions/{mission_id}/status (US-05)."""

    status: ShipmentStatusEnum
    note: Optional[str] = Field(default=None, max_length=500)
    delivered_quantities: Optional[dict[uuid.UUID, Decimal]] = None
    proof_method: Optional[ProofMethodEnum] = None
    proof_hash: Optional[str] = Field(default=None, min_length=4, max_length=256)

    @field_validator("status", mode="before")
    @classmethod
    def _normalize_status(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("delivered_quantities")
    @classmethod
    def _validate_delivered_quantities(
        cls, value: Optional[dict[uuid.UUID, Decimal]]
    ) -> Optional[dict[uuid.UUID, Decimal]]:
        if value is None:
            return None
        for item_id, qty in value.items():
            if qty <= Decimal("0"):
                raise ValueError(
                    f"Delivered quantity for item {item_id} must be strictly positive."
                )
        return value

    @field_validator("proof_hash")
    @classmethod
    def _strip_proof_hash(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 4:
            raise ValueError(
                "proof_hash must contain at least 4 non-whitespace characters."
            )
        return cleaned


class ShipmentItemResponse(BaseModel):
    """Serialized shipment line item with linked stock reservation IDs."""

    id: uuid.UUID
    aid_need_id: uuid.UUID
    pledged_quantity: Decimal
    actual_delivered_quantity: Optional[Decimal] = None
    reservation_ids: list[uuid.UUID] = Field(default_factory=list)


class DispatchResponse(BaseModel):
    """Full dispatch order / mission representation."""

    id: uuid.UUID
    carrier_id: uuid.UUID
    vehicle_id: uuid.UUID
    vehicle_plate: Optional[str] = None
    carrier_name: Optional[str] = None
    target_zone_id: uuid.UUID
    target_zone_name: Optional[str] = None
    time_slot_id: uuid.UUID
    source_warehouse_id: Optional[uuid.UUID] = None
    status: str
    created_at: datetime
    updated_at: datetime
    items: list[ShipmentItemResponse] = Field(default_factory=list)


class DispatchListResponse(BaseModel):
    """List wrapper for GET /api/v1/dispatch."""

    items: list[DispatchResponse]
    total: int
