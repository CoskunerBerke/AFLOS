"""Pydantic v2 request and response schemas for AFLOS API v1."""

from __future__ import annotations

from app.schemas.audit import AuditEntryResponse, AuditLogListResponse
from app.schemas.auth import CurrentUserResponse, TokenRequest, TokenResponse
from app.schemas.common import ErrorEnvelope, GeoCoordinates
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
    "AuditEntryResponse",
    "AuditLogListResponse",
    "CapacityMutationRequest",
    "CapacityMutationResponse",
    "CapacityTransferRequest",
    "CapacityTransferResponse",
    "CurrentUserResponse",
    "DispatchCreateRequest",
    "DispatchItemInput",
    "DispatchListResponse",
    "DispatchResponse",
    "DuplicateClusterHintOut",
    "ErrorEnvelope",
    "GeoCoordinates",
    "GeoJSONFeature",
    "GeoJSONPointGeometry",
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
