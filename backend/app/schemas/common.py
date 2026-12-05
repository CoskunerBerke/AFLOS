"""Common Pydantic schemas and error envelopes for AFLOS API."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ErrorBody(BaseModel):
    """Structured machine-readable error payload."""

    code: str = Field(..., examples=["ERR_GEO_OUT_OF_BOUNDS"])
    message: str = Field(
        ..., examples=["Coordinates fall outside Türkiye operational boundaries."]
    )
    details: Optional[dict[str, Any]] = Field(default=None)


class ErrorEnvelope(BaseModel):
    """Standardized error response envelope across all AFLOS endpoints."""

    model_config = ConfigDict(extra="forbid")

    error: ErrorBody


class GeoCoordinates(BaseModel):
    """WGS-84 latitude/longitude pair."""

    lat: float = Field(..., ge=-90.0, le=90.0, examples=[36.2023])
    lng: float = Field(..., ge=-180.0, le=180.0, examples=[36.1613])
