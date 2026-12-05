"""RFC 7946 GeoJSON schemas for GIS Map Layers API (GET /api/v1/map/layers, US-03)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class GeoJSONPointGeometry(BaseModel):
    """GeoJSON Point geometry using standard [longitude, latitude] coordinate order."""

    type: Literal["Point"] = "Point"
    coordinates: tuple[float, float] = Field(
        ...,
        description="[longitude, latitude] in WGS-84 decimal degrees.",
        examples=[[36.1613, 36.2023]],
    )


class GeoJSONFeature(BaseModel):
    """Single GeoJSON Feature representing an AidRequest, Warehouse, or AidZone."""

    type: Literal["Feature"] = "Feature"
    id: str = Field(..., examples=["aid_request:3fa85f64-5717-4562-b3fc-2c963f66afa6"])
    geometry: GeoJSONPointGeometry
    properties: dict[str, Any]


class MapLayersSummary(BaseModel):
    """Macroscopic situational awareness counters bundled with map layers."""

    active_requests_count: int
    critical_requests_count: int
    warehouses_count: int
    active_zones_count: int
    total_warehouse_capacity_m3: float
    total_warehouse_used_m3: float
    overall_warehouse_occupancy_percent: float


class MapLayersResponse(BaseModel):
    """GeoJSON FeatureCollection optimized for Leaflet.js / OpenStreetMap rendering."""

    type: Literal["FeatureCollection"] = "FeatureCollection"
    generated_at: datetime
    privacy_blurred: bool = Field(
        default=False,
        description="True when request coordinates are quantized (~500m) for KVKK privacy.",
    )
    summary: MapLayersSummary
    features: list[GeoJSONFeature]
