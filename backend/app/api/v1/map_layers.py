"""GIS Map Layers API endpoint optimized for Leaflet.js / OpenStreetMap (US-03).

Provides ``GET /api/v1/map/layers`` returning an RFC 7946 GeoJSON ``FeatureCollection``
combining active ``AidRequest`` markers (color-coded by deterministic triage priority),
``Warehouse`` capacity/inventory hubs, and active ``AidZone`` coordination centroids.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_db
from app.api.errors import APIError
from app.models.entities import (
    AID_CATEGORIES,
    AidRequest,
    AidZone,
    TriageScore,
    Warehouse,
    utcnow,
)
from app.schemas.common import ErrorEnvelope
from app.schemas.map import (
    GeoJSONFeature,
    GeoJSONPointGeometry,
    MapLayersResponse,
    MapLayersSummary,
)
from app.services.triage import TriageService, priority_to_band

router = APIRouter(prefix="/map", tags=["GIS Map Layers"])

_LAYER_ALIASES: dict[str, str] = {
    "requests": "requests",
    "request": "requests",
    "aid_request": "requests",
    "aid_requests": "requests",
    "warehouses": "warehouses",
    "warehouse": "warehouses",
    "zones": "zones",
    "zone": "zones",
    "aid_zone": "zones",
    "aid_zones": "zones",
}


def _parse_layers(layers_param: str) -> set[str]:
    selected: set[str] = set()
    for raw in layers_param.split(","):
        token = raw.strip().lower()
        if not token:
            continue
        mapped = _LAYER_ALIASES.get(token)
        if mapped is None:
            raise APIError(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="ERR_INVALID_MAP_LAYER",
                message=(
                    f"Unsupported map layer '{raw.strip()}'. "
                    "Allowed values: requests, warehouses, zones."
                ),
            )
        selected.add(mapped)
    if not selected:
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="ERR_INVALID_MAP_LAYER",
            message="At least one map layer must be requested.",
        )
    return selected


def _blur_coord(value: Decimal | float, blur: bool) -> float:
    val = float(value)
    if not blur:
        return round(val, 6)
    return round(round(val / 0.005) * 0.005, 4)


@router.get(
    "/layers",
    response_model=MapLayersResponse,
    summary="Fetch GeoJSON layers of active requests, warehouses, and zones (US-03)",
    responses={
        400: {
            "model": ErrorEnvelope,
            "description": "Invalid layer name or category filter.",
        }
    },
)
def get_map_layers(
    layers: str = Query(
        default="requests,warehouses,zones",
        description="Comma-separated layers to include: requests, warehouses, zones.",
    ),
    category: Optional[str] = Query(
        default=None,
        description=f"Optional aid category filter ({', '.join(AID_CATEGORIES)}).",
    ),
    zone_id: Optional[uuid.UUID] = Query(
        default=None,
        description="Optional AidZone UUID scope.",
    ),
    min_priority: Optional[int] = Query(
        default=None,
        ge=0,
        le=100,
        description="Minimum triage priority score (0-100) for request markers.",
    ),
    include_inactive_requests: bool = Query(
        default=False,
        description="Include DELIVERED, ARCHIVED, and REJECTED requests when True.",
    ),
    privacy_blur: bool = Query(
        default=False,
        description="Quantize request coordinates (~500m) for KVKK public map mode.",
    ),
    db: Session = Depends(get_db),
) -> MapLayersResponse:
    """Return Leaflet GeoJSON FeatureCollection with triage & capacity data."""
    selected_layers = _parse_layers(layers)

    normalized_category: Optional[str] = None
    if category is not None:
        normalized_category = category.strip().upper()
        if normalized_category not in AID_CATEGORIES:
            raise APIError(
                status_code=status.HTTP_400_BAD_REQUEST,
                code="ERR_INVALID_CATEGORY",
                message=f"Unsupported category '{category}'.",
            )

    features: list[GeoJSONFeature] = []

    # ------------------------------------------------------------------
    # 1. Aid Requests Layer
    # ------------------------------------------------------------------
    req_stmt = (
        select(AidRequest)
        .outerjoin(TriageScore, TriageScore.request_id == AidRequest.id)
        .options(
            selectinload(AidRequest.triage_score),
            selectinload(AidRequest.zone),
        )
    )
    if not include_inactive_requests:
        req_stmt = req_stmt.where(
            AidRequest.lifecycle_state.in_(("PENDING", "VERIFIED", "DISPATCHED"))
        )
    if normalized_category is not None:
        req_stmt = req_stmt.where(AidRequest.category == normalized_category)
    if zone_id is not None:
        req_stmt = req_stmt.where(AidRequest.zone_id == zone_id)
    if min_priority is not None:
        req_stmt = req_stmt.where(TriageScore.priority_score >= min_priority)

    req_rows = db.scalars(req_stmt.order_by(AidRequest.submitted_at.desc())).all()

    active_requests_count = len(req_rows)
    critical_requests_count = 0

    for req in req_rows:
        if req.triage_score is not None:
            p_score = req.triage_score.priority_score
            u_score = float(req.triage_score.urgency_score)
            band, marker_color = priority_to_band(p_score)
        else:
            fallback = TriageService.calculate(
                category=req.category,
                affected_people=req.affected_people,
                has_infants=req.has_infants,
                has_elderly=req.has_elderly,
                has_injured=req.has_injured,
            )
            p_score = fallback.priority_score
            u_score = float(fallback.urgency_score)
            band = fallback.priority_band
            marker_color = fallback.severity_color

        if band == "CRITICAL":
            critical_requests_count += 1

        if "requests" in selected_layers:
            color_hex_map = {
                "red": "#DC2626",
                "orange": "#EA580C",
                "yellow": "#CA8A04",
                "green": "#16A34A",
            }
            sub_ts = req.submitted_at
            if sub_ts.tzinfo is None:
                from datetime import timezone

                sub_ts = sub_ts.replace(tzinfo=timezone.utc)
            lon = _blur_coord(req.longitude, privacy_blur)
            lat = _blur_coord(req.latitude, privacy_blur)
            features.append(
                GeoJSONFeature(
                    id=f"aid_request:{req.id}",
                    geometry=GeoJSONPointGeometry(coordinates=(lon, lat)),
                    properties={
                        "layer_type": "aid_request",
                        "request_id": str(req.id),
                        "zone_id": str(req.zone_id) if req.zone_id else None,
                        "zone_name": req.zone.name if req.zone else None,
                        "category": req.category,
                        "affected_people": req.affected_people,
                        "has_infants": req.has_infants,
                        "has_elderly": req.has_elderly,
                        "has_injured": req.has_injured,
                        "lifecycle_state": req.lifecycle_state,
                        "review_status": req.review_status,
                        "priority_score": p_score,
                        "urgency_score": u_score,
                        "priority_band": band,
                        "marker_color": marker_color,
                        "marker_hex": color_hex_map.get(marker_color, "#2563EB"),
                        "submitted_at": sub_ts.isoformat(),
                    },
                )
            )

    # ------------------------------------------------------------------
    # 2. Warehouses Layer
    # ------------------------------------------------------------------
    wh_stmt = select(Warehouse).options(selectinload(Warehouse.stock_items))
    if zone_id is not None:
        wh_stmt = wh_stmt.where(Warehouse.zone_id == zone_id)

    wh_rows = db.scalars(wh_stmt.order_by(Warehouse.name.asc())).all()
    if normalized_category is not None:
        wh_rows = [
            wh
            for wh in wh_rows
            if any(
                item.category == normalized_category and item.available_quantity > 0
                for item in wh.stock_items
            )
        ]

    total_wh_cap = sum((float(wh.max_capacity_m3) for wh in wh_rows), 0.0)
    total_wh_used = sum((float(wh.used_capacity_m3) for wh in wh_rows), 0.0)
    overall_occ_pct = (
        round((total_wh_used / total_wh_cap) * 100.0, 2) if total_wh_cap > 0 else 0.0
    )

    if "warehouses" in selected_layers:
        for wh in wh_rows:
            occ_pct = round(wh.occupancy_ratio * 100.0, 2)
            categories_present = sorted(
                {
                    item.category
                    for item in wh.stock_items
                    if item.available_quantity > 0
                }
            )
            low_stock_count = sum(
                1
                for item in wh.stock_items
                if item.on_hand_quantity > 0
                and (item.available_quantity / item.on_hand_quantity) < Decimal("0.20")
            )
            features.append(
                GeoJSONFeature(
                    id=f"warehouse:{wh.id}",
                    geometry=GeoJSONPointGeometry(
                        coordinates=(
                            round(float(wh.longitude), 6),
                            round(float(wh.latitude), 6),
                        )
                    ),
                    properties={
                        "layer_type": "warehouse",
                        "warehouse_id": str(wh.id),
                        "zone_id": str(wh.zone_id) if wh.zone_id else None,
                        "name": wh.name,
                        "tier": wh.tier,
                        "max_capacity_m3": float(wh.max_capacity_m3),
                        "used_capacity_m3": float(wh.used_capacity_m3),
                        "available_capacity_m3": float(wh.available_capacity_m3),
                        "occupancy_percent": occ_pct,
                        "stock_items_count": len(wh.stock_items),
                        "categories_available": categories_present,
                        "low_stock_items_count": low_stock_count,
                    },
                )
            )

    # ------------------------------------------------------------------
    # 3. Active Aid Zones Layer
    # ------------------------------------------------------------------
    zone_stmt = (
        select(AidZone)
        .options(selectinload(AidZone.aid_needs))
        .where(AidZone.status == "ACTIVE")
    )
    if zone_id is not None:
        zone_stmt = zone_stmt.where(AidZone.id == zone_id)

    zone_rows = db.scalars(zone_stmt.order_by(AidZone.name.asc())).all()
    if normalized_category is not None:
        zone_rows = [
            z
            for z in zone_rows
            if any(n.category == normalized_category for n in z.aid_needs)
        ]

    if "zones" in selected_layers:
        for z in zone_rows:
            relevant_needs = (
                [n for n in z.aid_needs if n.category == normalized_category]
                if normalized_category is not None
                else list(z.aid_needs)
            )
            total_deficit = sum((float(n.open_deficit) for n in relevant_needs), 0.0)
            features.append(
                GeoJSONFeature(
                    id=f"aid_zone:{z.id}",
                    geometry=GeoJSONPointGeometry(
                        coordinates=(
                            round(float(z.longitude), 6),
                            round(float(z.latitude), 6),
                        )
                    ),
                    properties={
                        "layer_type": "aid_zone",
                        "zone_id": str(z.id),
                        "name": z.name,
                        "disaster_type": z.disaster_type,
                        "status": z.status,
                        "open_needs_count": sum(
                            1 for n in relevant_needs if n.open_deficit > 0
                        ),
                        "total_open_deficit": round(total_deficit, 2),
                    },
                )
            )

    return MapLayersResponse(
        generated_at=utcnow(),
        privacy_blurred=privacy_blur,
        summary=MapLayersSummary(
            active_requests_count=active_requests_count,
            critical_requests_count=critical_requests_count,
            warehouses_count=len(wh_rows),
            active_zones_count=len(zone_rows),
            total_warehouse_capacity_m3=round(total_wh_cap, 2),
            total_warehouse_used_m3=round(total_wh_used, 2),
            overall_warehouse_occupancy_percent=overall_occ_pct,
        ),
        features=features,
    )
