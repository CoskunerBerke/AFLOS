"""Fleet vehicle query service with live mission availability (US-04)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.security import PermissionDeniedError
from app.db.integrity import EntityNotFoundError
from app.models.entities import Shipment, UserAccount, Vehicle
from app.schemas.vehicle import VehicleListResponse, VehicleResponse

_ACTIVE_SHIPMENT_STATUSES = ("ASSIGNED", "CONFIRMED", "IN_TRANSIT", "EN_ROUTE")


class VehicleService:
    """Read-only fleet query service computing active mission occupancy."""

    @staticmethod
    def _active_missions_by_vehicle(
        session: Session,
        vehicle_ids: set[uuid.UUID],
    ) -> dict[uuid.UUID, uuid.UUID]:
        if not vehicle_ids:
            return {}
        rows = session.execute(
            select(Shipment.vehicle_id, Shipment.id)
            .where(
                Shipment.vehicle_id.in_(vehicle_ids),
                Shipment.status.in_(_ACTIVE_SHIPMENT_STATUSES),
            )
            .order_by(Shipment.created_at.desc())
        ).all()
        active_map: dict[uuid.UUID, uuid.UUID] = {}
        for vehicle_id, shipment_id in rows:
            active_map.setdefault(vehicle_id, shipment_id)
        return active_map

    @staticmethod
    def _to_response(
        vehicle: Vehicle,
        active_mission_id: Optional[uuid.UUID],
    ) -> VehicleResponse:
        carrier_name = (
            vehicle.carrier.full_name if vehicle.carrier is not None else None
        )
        return VehicleResponse(
            id=vehicle.id,
            plate=vehicle.license_plate,
            license_plate=vehicle.license_plate,
            vehicle_type=vehicle.vehicle_type,
            capacity_kg=Decimal(vehicle.capacity_kg),
            capacity_m3=Decimal(vehicle.capacity_m3),
            carrier_id=vehicle.carrier_id,
            carrier_name=carrier_name,
            active_mission_id=active_mission_id,
            is_available=active_mission_id is None,
        )

    @staticmethod
    def list_vehicles(
        session: Session,
        *,
        vehicle_type: Optional[str] = None,
        carrier_id: Optional[uuid.UUID] = None,
        available_only: bool = False,
        min_capacity_m3: Optional[Decimal] = None,
    ) -> VehicleListResponse:
        """List registered fleet vehicles with optional filters and live status."""
        stmt = (
            select(Vehicle)
            .options(selectinload(Vehicle.carrier))
            .order_by(Vehicle.license_plate.asc())
        )
        if vehicle_type is not None:
            stmt = stmt.where(Vehicle.vehicle_type == vehicle_type)
        if carrier_id is not None:
            stmt = stmt.where(Vehicle.carrier_id == carrier_id)
        if min_capacity_m3 is not None:
            stmt = stmt.where(Vehicle.capacity_m3 >= min_capacity_m3)

        vehicles = session.execute(stmt).scalars().all()
        active_map = VehicleService._active_missions_by_vehicle(
            session, {v.id for v in vehicles}
        )

        items: list[VehicleResponse] = []
        for vehicle in vehicles:
            active_mission_id = active_map.get(vehicle.id)
            if available_only and active_mission_id is not None:
                continue
            items.append(VehicleService._to_response(vehicle, active_mission_id))

        return VehicleListResponse(items=items, total=len(items))

    @staticmethod
    def get_vehicle(
        session: Session,
        vehicle_id: uuid.UUID,
        *,
        requester: Optional[UserAccount] = None,
    ) -> VehicleResponse:
        """Fetch a single vehicle by UUID, enforcing carrier ownership rules."""
        vehicle = session.execute(
            select(Vehicle)
            .options(selectinload(Vehicle.carrier))
            .where(Vehicle.id == vehicle_id)
        ).scalar_one_or_none()
        if vehicle is None:
            raise EntityNotFoundError(f"Vehicle {vehicle_id} not found.")

        if (
            requester is not None
            and requester.role.upper() == "CARRIER"
            and vehicle.carrier_id != requester.id
        ):
            raise PermissionDeniedError(
                "Carriers may only inspect their own registered vehicles."
            )

        active_map = VehicleService._active_missions_by_vehicle(session, {vehicle.id})
        return VehicleService._to_response(vehicle, active_map.get(vehicle.id))
