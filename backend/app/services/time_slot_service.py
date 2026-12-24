"""Aid-zone arrival time-slot query service (US-04)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.integrity import EntityNotFoundError
from app.models.entities import AidZone, TimeSlot
from app.schemas.time_slot import TimeSlotListResponse, TimeSlotResponse
from app.services.audit_service import normalize_query_dt


def _format_slot_label(slot: TimeSlot, zone_name: str, available_slots: int) -> str:
    start_str = slot.starts_at.strftime("%H:%M")
    end_str = slot.ends_at.strftime("%H:%M")
    return (
        f"{start_str} - {end_str} | {zone_name} | "
        f"{available_slots}/{slot.max_vehicles} araç kotası boş"
    )


class TimeSlotService:
    """Read-only query service for zone arrival time windows and quotas."""

    @staticmethod
    def _to_response(slot: TimeSlot) -> TimeSlotResponse:
        zone_name = slot.zone.name if slot.zone is not None else ""
        zone_status = slot.zone.status if slot.zone is not None else "ACTIVE"
        available_slots = max(0, slot.max_vehicles - slot.assigned_vehicles)
        return TimeSlotResponse(
            id=slot.id,
            zone_id=slot.zone_id,
            zone_name=zone_name,
            zone_status=zone_status,
            starts_at=slot.starts_at,
            ends_at=slot.ends_at,
            max_vehicles=slot.max_vehicles,
            assigned_vehicles=slot.assigned_vehicles,
            available_slots=available_slots,
            has_capacity=available_slots > 0,
            label=_format_slot_label(slot, zone_name, available_slots),
            version=slot.version,
        )

    @staticmethod
    def list_time_slots(
        session: Session,
        *,
        zone_id: Optional[uuid.UUID] = None,
        available_only: bool = False,
        active_zones_only: bool = True,
        from_ts: Optional[datetime] = None,
        to_ts: Optional[datetime] = None,
    ) -> TimeSlotListResponse:
        """List zone arrival time slots ordered chronologically by start time."""
        stmt = (
            select(TimeSlot)
            .join(AidZone, TimeSlot.zone_id == AidZone.id)
            .options(selectinload(TimeSlot.zone))
            .order_by(TimeSlot.starts_at.asc(), AidZone.name.asc())
        )
        if zone_id is not None:
            stmt = stmt.where(TimeSlot.zone_id == zone_id)
        if active_zones_only:
            stmt = stmt.where(AidZone.status == "ACTIVE")
        if available_only:
            stmt = stmt.where(TimeSlot.assigned_vehicles < TimeSlot.max_vehicles)
        if from_ts is not None:
            stmt = stmt.where(TimeSlot.ends_at >= normalize_query_dt(session, from_ts))
        if to_ts is not None:
            stmt = stmt.where(TimeSlot.starts_at <= normalize_query_dt(session, to_ts))

        slots = session.execute(stmt).scalars().all()
        items = [TimeSlotService._to_response(slot) for slot in slots]
        return TimeSlotListResponse(items=items, total=len(items))

    @staticmethod
    def get_time_slot(
        session: Session,
        slot_id: uuid.UUID,
    ) -> TimeSlotResponse:
        """Fetch a single arrival time slot by UUID."""
        slot = session.execute(
            select(TimeSlot)
            .options(selectinload(TimeSlot.zone))
            .where(TimeSlot.id == slot_id)
        ).scalar_one_or_none()
        if slot is None:
            raise EntityNotFoundError(f"TimeSlot {slot_id} not found.")
        return TimeSlotService._to_response(slot)
