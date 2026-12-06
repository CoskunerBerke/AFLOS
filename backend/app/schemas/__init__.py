"""Pydantic v2 request and response schemas for AFLOS API v1."""

from __future__ import annotations

from app.schemas.common import ErrorEnvelope, GeoCoordinates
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

__all__ = [
    "AidRequestCreateInput",
    "AidRequestCreatedReceipt",
    "AidRequestDetailOut",
    "AidRequestLineInput",
    "AidRequestLineOut",
    "AidRequestListOut",
    "AidRequestReviewInput",
    "AidRequestTrackingOut",
    "DuplicateClusterHintOut",
    "ErrorEnvelope",
    "GeoCoordinates",
    "GeoJSONFeature",
    "GeoJSONPointGeometry",
    "MapLayersResponse",
    "MapLayersSummary",
    "TriageSummaryOut",
]

# Seamlessly re-export sibling schemas (auth, dispatch, warehouse) when merged.
try:
    from app.schemas.auth import (  # noqa: F401
        CurrentUserResponse,
        TokenRequest,
        TokenResponse,
    )
    from app.schemas.dispatch import (  # noqa: F401
        DispatchCreateRequest,
        DispatchItemInput,
        DispatchListResponse,
        DispatchResponse,
        MissionStatusUpdateRequest,
        ProofMethodEnum,
        ShipmentItemResponse,
        ShipmentStatusEnum,
    )
    from app.schemas.warehouse import (  # noqa: F401
        CapacityMutationRequest,
        CapacityMutationResponse,
        CapacityTransferRequest,
        CapacityTransferResponse,
        WarehouseCapacityResponse,
        WarehouseListResponse,
    )

    __all__.extend(
        [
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
    )
except ModuleNotFoundError:
    pass
