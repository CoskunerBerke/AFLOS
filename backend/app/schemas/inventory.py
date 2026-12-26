"""Schemas for US-11 Critical Inventory Deficit Warning Engine (<20% threshold)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

AlertSeverity = Literal["STOCKOUT", "CRITICAL", "WARNING"]


class InventoryAlertItem(BaseModel):
    """Single stock item falling below the critical deficit threshold (US-11)."""

    stock_item_id: uuid.UUID
    warehouse_id: uuid.UUID
    warehouse_name: str
    warehouse_tier: str
    zone_id: Optional[uuid.UUID] = None
    zone_name: Optional[str] = None
    category: str
    item_name: str
    unit: str
    on_hand_quantity: float = Field(..., ge=0.0)
    reserved_quantity: float = Field(..., ge=0.0)
    available_quantity: float = Field(..., ge=0.0)
    zone_required_quantity: Optional[float] = Field(default=None, ge=0.0)
    availability_percent: float = Field(..., ge=0.0)
    demand_coverage_percent: Optional[float] = Field(default=None, ge=0.0)
    stock_ratio_percent: float = Field(..., ge=0.0)
    threshold_percent: float = Field(..., gt=0.0, le=100.0)
    deficit_quantity: float = Field(..., ge=0.0)
    severity: AlertSeverity
    message: str


class InventoryAlertsResponse(BaseModel):
    """Envelope returned by GET /api/v1/inventory/alerts."""

    generated_at: datetime
    threshold_percent: float
    total_evaluated_items: int = Field(..., ge=0)
    critical_alerts_count: int = Field(..., ge=0)
    affected_warehouses_count: int = Field(..., ge=0)
    items: list[InventoryAlertItem]
    total: int = Field(..., ge=0)
