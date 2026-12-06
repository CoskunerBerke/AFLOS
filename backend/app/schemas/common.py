"""Common Pydantic error and coordinate schemas unified across AFLOS API v1."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ErrorEnvelope(BaseModel):
    """Unified JSON error schema matching ``{"code": ..., "detail": ...}``."""

    code: str = Field(..., examples=["ERR_GEO_OUT_OF_BOUNDS"])
    detail: str = Field(
        ...,
        examples=["Coordinates fall outside Türkiye operational boundaries."],
    )
    details: Optional[dict[str, Any]] = Field(default=None)


class GeoCoordinates(BaseModel):
    """WGS-84 latitude/longitude pair."""

    lat: float = Field(..., ge=-90.0, le=90.0, examples=[36.2023])
    lng: float = Field(..., ge=-180.0, le=180.0, examples=[36.1613])
