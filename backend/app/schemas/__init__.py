"""Pydantic v2 request and response schemas for AFLOS API v1."""

from __future__ import annotations

from app.schemas.audit import AuditEntryResponse, AuditLogListResponse
from app.schemas.auth import (
    CitizenRegisterRequest,
    CurrentUserResponse,
    TokenRequest,
    TokenResponse,
)
from app.schemas.common import ErrorEnvelope, GeoCoordinates
from app.schemas.dashboard import (
    DashboardNeedProgressItem,
    DashboardSummaryResponse,
)
from app.schemas.dispatch import (
    DispatchCreateRequest,
    DispatchItemInput,
    DispatchListResponse,
    DispatchResponse,
    MissionStatusUpdateRequest,
    ProofMethodEnum,
    ShipmentItemResponse,
    ShipmentStatusEnum,
)
from app.schemas.inventory import (
    AlertSeverity,
    InventoryAlertItem,
    InventoryAlertsResponse,
)
from app.schemas.map import (
    GeoJSONFeature,
    GeoJSONPointGeometry,
    MapLayersResponse,
    MapLayersSummary,
)
from app.schemas.requests import (
    AidRequestCreatedReceipt,
    AidRequestCreateInput,
    AidRequestDetailOut,
    AidRequestLineInput,
    AidRequestLineOut,
    AidRequestListOut,
    AidRequestReviewInput,
    AidRequestTrackingOut,
    DuplicateClusterHintOut,
    TriageSummaryOut,
)
from app.schemas.time_slot import TimeSlotListResponse, TimeSlotResponse
from app.schemas.vehicle import VehicleListResponse, VehicleResponse
from app.schemas.warehouse import (
    CapacityMutationRequest,
    CapacityMutationResponse,
    CapacityTransferRequest,
    CapacityTransferResponse,
    WarehouseCapacityResponse,
    WarehouseListResponse,
)

__all__ = [
    "AidRequestCreateInput",
    "AidRequestCreatedReceipt",
    "AidRequestDetailOut",
    "AidRequestLineInput",
    "AidRequestLineOut",
    "AidRequestListOut",
    "AidRequestReviewInput",
    "AidRequestTrackingOut",
    "AlertSeverity",
    "AuditEntryResponse",
    "AuditLogListResponse",
    "CapacityMutationRequest",
    "CapacityMutationResponse",
    "CapacityTransferRequest",
    "CapacityTransferResponse",
    "CitizenRegisterRequest",
    "CurrentUserResponse",
    "DashboardNeedProgressItem",
    "DashboardSummaryResponse",
    "DispatchCreateRequest",
    "DispatchItemInput",
    "DispatchListResponse",
    "DispatchResponse",
    "DuplicateClusterHintOut",
    "ErrorEnvelope",
    "GeoCoordinates",
    "GeoJSONFeature",
    "GeoJSONPointGeometry",
    "InventoryAlertItem",
    "InventoryAlertsResponse",
    "MapLayersResponse",
    "MapLayersSummary",
    "MissionStatusUpdateRequest",
    "ProofMethodEnum",
    "ShipmentItemResponse",
    "ShipmentStatusEnum",
    "TimeSlotListResponse",
    "TimeSlotResponse",
    "TokenRequest",
    "TokenResponse",
    "TriageSummaryOut",
    "VehicleListResponse",
    "VehicleResponse",
    "WarehouseCapacityResponse",
    "WarehouseListResponse",
]
