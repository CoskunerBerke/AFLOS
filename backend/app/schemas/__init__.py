"""Pydantic v2 request and response schemas for AFLOS API v1."""

from app.schemas.auth import CurrentUserResponse, TokenRequest, TokenResponse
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
from app.schemas.warehouse import (
    CapacityMutationRequest,
    CapacityMutationResponse,
    CapacityTransferRequest,
    CapacityTransferResponse,
    WarehouseCapacityResponse,
    WarehouseListResponse,
)

__all__ = [
    "CurrentUserResponse",
    "TokenRequest",
    "TokenResponse",
    "DispatchCreateRequest",
    "DispatchItemInput",
    "DispatchListResponse",
    "DispatchResponse",
    "MissionStatusUpdateRequest",
    "ProofMethodEnum",
    "ShipmentItemResponse",
    "ShipmentStatusEnum",
    "CapacityMutationRequest",
    "CapacityMutationResponse",
    "CapacityTransferRequest",
    "CapacityTransferResponse",
    "WarehouseCapacityResponse",
    "WarehouseListResponse",
]
