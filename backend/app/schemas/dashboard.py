"""Schemas for GET /api/v1/dashboard/summary operational KPI overview."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DashboardNeedProgressItem(BaseModel):
    """Per-zone humanitarian supply need fulfillment progress (KVKK-safe)."""

    need_id: uuid.UUID
    zone_id: uuid.UUID
    zone_name: str
    category: str
    item_name: str
    unit: str
    required_quantity: float = Field(..., ge=0.0)
    reserved_quantity: float = Field(..., ge=0.0)
    delivered_quantity: float = Field(..., ge=0.0)
    open_deficit: float = Field(..., ge=0.0)
    fulfillment_percent: float = Field(..., ge=0.0)
    allocation_percent: float = Field(..., ge=0.0)


class DashboardSummaryResponse(BaseModel):
    """Aggregated situational awareness KPIs and zone need fulfillment summary."""

    generated_at: datetime
    active_zones_count: int = Field(..., ge=0)
    total_requests_count: int = Field(..., ge=0)
    active_requests_count: int = Field(..., ge=0)
    pending_requests_count: int = Field(..., ge=0)
    verified_requests_count: int = Field(..., ge=0)
    dispatched_requests_count: int = Field(..., ge=0)
    delivered_requests_count: int = Field(..., ge=0)
    critical_requests_count: int = Field(..., ge=0)
    total_affected_people: int = Field(..., ge=0)
    total_shipments_count: int = Field(..., ge=0)
    active_shipments_count: int = Field(..., ge=0)
    in_transit_vehicles_count: int = Field(..., ge=0)
    delivered_shipments_count: int = Field(..., ge=0)
    registered_vehicles_count: int = Field(..., ge=0)
    warehouses_count: int = Field(..., ge=0)
    total_warehouse_capacity_m3: float = Field(..., ge=0.0)
    total_warehouse_used_m3: float = Field(..., ge=0.0)
    available_warehouse_capacity_m3: float = Field(..., ge=0.0)
    overall_warehouse_occupancy_percent: float = Field(..., ge=0.0)
    critical_stock_alerts_count: int = Field(..., ge=0)
    item_progress: list[DashboardNeedProgressItem]
