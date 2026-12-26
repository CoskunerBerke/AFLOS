"""Situational KPI Dashboard Summary endpoint (GET /api/v1/dashboard/summary)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_db
from app.models.entities import (
    AidNeed,
    AidRequest,
    AidZone,
    Shipment,
    TriageScore,
    Vehicle,
    Warehouse,
    utcnow,
)
from app.schemas.dashboard import (
    DashboardNeedProgressItem,
    DashboardSummaryResponse,
)
from app.services.inventory_alert_service import InventoryAlertService
from app.services.triage import TriageService, priority_to_band

router = APIRouter(prefix="/dashboard", tags=["Situational Dashboard Summary"])

_ACTIVE_REQUEST_STATES = ("PENDING", "VERIFIED", "DISPATCHED")
_ACTIVE_SHIPMENT_STATES = ("ASSIGNED", "CONFIRMED", "IN_TRANSIT", "EN_ROUTE")
_IN_TRANSIT_STATES = ("IN_TRANSIT", "EN_ROUTE")


def _is_critical_request(req: AidRequest) -> bool:
    if req.triage_score is not None:
        band, _ = priority_to_band(req.triage_score.priority_score)
        return band == "CRITICAL"
    calc = TriageService.calculate(
        category=req.category,
        affected_people=req.affected_people,
        has_infants=req.has_infants,
        has_elderly=req.has_elderly,
        has_injured=req.has_injured,
    )
    return calc.priority_band == "CRITICAL"


def _serialize_need_progress(need: AidNeed) -> DashboardNeedProgressItem:
    req_qty = Decimal(need.required_quantity)
    res_qty = Decimal(need.reserved_quantity)
    del_qty = Decimal(need.delivered_quantity)
    deficit = max(Decimal("0.00"), need.open_deficit)

    if req_qty > 0:
        fulfillment_pct = round(float((del_qty / req_qty) * Decimal("100")), 2)
        allocation_pct = round(
            float(((res_qty + del_qty) / req_qty) * Decimal("100")), 2
        )
    else:
        fulfillment_pct = 100.0
        allocation_pct = 100.0

    return DashboardNeedProgressItem(
        need_id=need.id,
        zone_id=need.zone_id,
        zone_name=need.zone.name if need.zone is not None else "",
        category=need.category,
        item_name=need.item_name,
        unit=need.unit,
        required_quantity=round(float(req_qty), 2),
        reserved_quantity=round(float(res_qty), 2),
        delivered_quantity=round(float(del_qty), 2),
        open_deficit=round(float(deficit), 2),
        fulfillment_percent=fulfillment_pct,
        allocation_percent=allocation_pct,
    )


@router.get(
    "/summary",
    response_model=DashboardSummaryResponse,
    summary="Fetch KVKK-safe operational KPI counters and per-zone need fulfillment",
)
def get_dashboard_summary(
    response: Response,
    zone_id: Optional[uuid.UUID] = Query(
        default=None,
        description="Optional AidZone UUID scope for regional KPI filtering.",
    ),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Return aggregated disaster-response counters and humanitarian item progress."""
    response.headers["Cache-Control"] = "public, max-age=15"

    zone_stmt = select(func.count(AidZone.id)).where(AidZone.status == "ACTIVE")
    if zone_id is not None:
        zone_stmt = zone_stmt.where(AidZone.id == zone_id)
    active_zones_count = db.scalar(zone_stmt) or 0

    req_stmt = (
        select(AidRequest)
        .outerjoin(TriageScore, TriageScore.request_id == AidRequest.id)
        .options(selectinload(AidRequest.triage_score))
    )
    if zone_id is not None:
        req_stmt = req_stmt.where(AidRequest.zone_id == zone_id)
    requests = db.scalars(req_stmt).all()

    active_requests = [
        r for r in requests if r.lifecycle_state in _ACTIVE_REQUEST_STATES
    ]
    pending_count = sum(
        1 for r in requests if r.review_status == "PENDING_VERIFICATION"
    )
    verified_count = sum(1 for r in requests if r.lifecycle_state == "VERIFIED")
    dispatched_count = sum(1 for r in requests if r.lifecycle_state == "DISPATCHED")
    delivered_req_count = sum(1 for r in requests if r.lifecycle_state == "DELIVERED")
    critical_count = sum(1 for r in active_requests if _is_critical_request(r))
    affected_people = sum(r.affected_people for r in active_requests)

    ship_stmt = select(Shipment)
    if zone_id is not None:
        ship_stmt = ship_stmt.where(Shipment.target_zone_id == zone_id)
    shipments = db.scalars(ship_stmt).all()

    active_shipments_count = sum(
        1 for s in shipments if s.status in _ACTIVE_SHIPMENT_STATES
    )
    in_transit_vehicles = len(
        {s.vehicle_id for s in shipments if s.status in _IN_TRANSIT_STATES}
    )
    delivered_shipments_count = sum(1 for s in shipments if s.status == "DELIVERED")
    registered_vehicles_count = db.scalar(select(func.count(Vehicle.id))) or 0

    wh_stmt = select(Warehouse)
    if zone_id is not None:
        wh_stmt = wh_stmt.where(Warehouse.zone_id == zone_id)
    warehouses = db.scalars(wh_stmt).all()

    total_cap = sum((Decimal(w.max_capacity_m3) for w in warehouses), Decimal("0.00"))
    total_used = sum(
        (Decimal(w.used_capacity_m3) for w in warehouses), Decimal("0.00")
    )
    avail_cap = max(Decimal("0.00"), total_cap - total_used)
    occupancy_pct = (
        round(float((total_used / total_cap) * Decimal("100")), 2)
        if total_cap > 0
        else 0.0
    )

    alerts_summary = InventoryAlertService.list_alerts(db, zone_id=zone_id)

    need_stmt = (
        select(AidNeed)
        .join(AidZone, AidNeed.zone_id == AidZone.id)
        .options(selectinload(AidNeed.zone))
        .where(AidZone.status == "ACTIVE")
    )
    if zone_id is not None:
        need_stmt = need_stmt.where(AidNeed.zone_id == zone_id)
    needs = db.scalars(
        need_stmt.order_by(AidZone.name.asc(), AidNeed.category.asc(), AidNeed.item_name.asc())
    ).all()

    return DashboardSummaryResponse(
        generated_at=utcnow(),
        active_zones_count=active_zones_count,
        total_requests_count=len(requests),
        active_requests_count=len(active_requests),
        pending_requests_count=pending_count,
        verified_requests_count=verified_count,
        dispatched_requests_count=dispatched_count,
        delivered_requests_count=delivered_req_count,
        critical_requests_count=critical_count,
        total_affected_people=affected_people,
        total_shipments_count=len(shipments),
        active_shipments_count=active_shipments_count,
        in_transit_vehicles_count=in_transit_vehicles,
        delivered_shipments_count=delivered_shipments_count,
        registered_vehicles_count=registered_vehicles_count,
        warehouses_count=len(warehouses),
        total_warehouse_capacity_m3=round(float(total_cap), 2),
        total_warehouse_used_m3=round(float(total_used), 2),
        available_warehouse_capacity_m3=round(float(avail_cap), 2),
        overall_warehouse_occupancy_percent=occupancy_pct,
        critical_stock_alerts_count=alerts_summary.critical_alerts_count,
        item_progress=[_serialize_need_progress(n) for n in needs],
    )
