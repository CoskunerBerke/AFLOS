"""Dispatch order creation (US-04) and mission lifecycle management (US-05)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.security import PermissionDeniedError
from app.db.integrity import (
    AID_REQUEST_TRANSITIONS,
    SHIPMENT_TRANSITIONS,
    EntityNotFoundError,
    InvalidStateTransitionError,
    validate_state_transition,
)
from app.db.locks import (
    AidNeedLockService,
    StockReservationLockService,
    TimeSlotLockService,
)
from app.models.entities import (
    AidRequest,
    AidZone,
    AuditEntry,
    HandoverProof,
    Shipment,
    ShipmentItem,
    TimeSlot,
    UserAccount,
    Vehicle,
    Warehouse,
    utcnow,
)
from app.schemas.dispatch import (
    DispatchCreateRequest,
    DispatchListResponse,
    DispatchResponse,
    MissionStatusUpdateRequest,
    ShipmentItemResponse,
    ShipmentStatusEnum,
)

CARRIER_ELIGIBLE_ROLES = frozenset({"CARRIER", "FIELD_STAFF"})


class DispatchService:
    """Service orchestrating US-04 dispatch creation and US-05 status transitions."""

    @staticmethod
    def _to_dispatch_response(
        session: Session,
        shipment: Shipment,
        *,
        vehicles_by_id: dict[uuid.UUID, Vehicle] | None = None,
        carriers_by_id: dict[uuid.UUID, UserAccount] | None = None,
        zones_by_id: dict[uuid.UUID, AidZone] | None = None,
    ) -> DispatchResponse:
        vehicle = (
            vehicles_by_id.get(shipment.vehicle_id)
            if vehicles_by_id is not None
            else session.get(Vehicle, shipment.vehicle_id)
        )
        carrier = (
            carriers_by_id.get(shipment.carrier_id)
            if carriers_by_id is not None
            else session.get(UserAccount, shipment.carrier_id)
        )
        zone = (
            zones_by_id.get(shipment.target_zone_id)
            if zones_by_id is not None
            else session.get(AidZone, shipment.target_zone_id)
        )

        item_responses = [
            ShipmentItemResponse(
                id=item.id,
                aid_need_id=item.aid_need_id,
                pledged_quantity=Decimal(item.pledged_quantity),
                actual_delivered_quantity=(
                    Decimal(item.actual_delivered_quantity)
                    if item.actual_delivered_quantity is not None
                    else None
                ),
                reservation_ids=[res.id for res in item.reservations],
            )
            for item in shipment.items
        ]

        return DispatchResponse(
            id=shipment.id,
            carrier_id=shipment.carrier_id,
            vehicle_id=shipment.vehicle_id,
            vehicle_plate=vehicle.license_plate if vehicle else None,
            carrier_name=carrier.full_name if carrier else None,
            target_zone_id=shipment.target_zone_id,
            target_zone_name=zone.name if zone else None,
            time_slot_id=shipment.time_slot_id,
            source_warehouse_id=shipment.source_warehouse_id,
            status=shipment.status,
            created_at=shipment.created_at,
            updated_at=shipment.updated_at,
            items=item_responses,
        )

    @staticmethod
    def create_dispatch(
        session: Session,
        payload: DispatchCreateRequest,
        actor: UserAccount,
    ) -> DispatchResponse:
        """Create a new dispatch order (US-04) with atomic slot & stock reservations."""
        try:
            vehicle = session.get(Vehicle, payload.vehicle_id)
            if vehicle is None:
                raise EntityNotFoundError(f"Vehicle {payload.vehicle_id} not found.")

            carrier_id = payload.carrier_id or vehicle.carrier_id
            carrier = session.get(UserAccount, carrier_id)
            if carrier is None:
                raise EntityNotFoundError(f"Carrier user {carrier_id} not found.")
            if carrier.role not in CARRIER_ELIGIBLE_ROLES:
                raise ValueError(
                    f"Assigned carrier {carrier_id} has invalid role {carrier.role!r}; "
                    f"expected one of {sorted(CARRIER_ELIGIBLE_ROLES)}."
                )

            zone = session.get(AidZone, payload.target_zone_id)
            if zone is None:
                raise EntityNotFoundError(
                    f"AidZone {payload.target_zone_id} not found."
                )
            if zone.status != "ACTIVE":
                raise ValueError(
                    f"AidZone '{zone.name}' is not ACTIVE (status={zone.status!r})."
                )

            slot = session.get(TimeSlot, payload.time_slot_id)
            if slot is None:
                raise EntityNotFoundError(
                    f"TimeSlot {payload.time_slot_id} not found."
                )
            if slot.zone_id != payload.target_zone_id:
                raise ValueError(
                    f"TimeSlot {payload.time_slot_id} belongs to zone {slot.zone_id}, "
                    f"not target zone {payload.target_zone_id}."
                )

            if payload.source_warehouse_id is not None:
                warehouse = session.get(Warehouse, payload.source_warehouse_id)
                if warehouse is None:
                    raise EntityNotFoundError(
                        f"Warehouse {payload.source_warehouse_id} not found."
                    )

            aid_request: Optional[AidRequest] = None
            if payload.aid_request_id is not None:
                aid_request = session.get(AidRequest, payload.aid_request_id)
                if aid_request is None:
                    raise EntityNotFoundError(
                        f"AidRequest {payload.aid_request_id} not found."
                    )
                validate_state_transition(
                    "AidRequest",
                    aid_request.lifecycle_state,
                    "DISPATCHED",
                    AID_REQUEST_TRANSITIONS,
                )

            # Book one vehicle slot atomically (raises SlotCapacityExceededError).
            TimeSlotLockService.book_vehicle_slot(
                session, payload.time_slot_id, count=1
            )

            shipment = Shipment(
                carrier_id=carrier_id,
                vehicle_id=vehicle.id,
                target_zone_id=zone.id,
                time_slot_id=slot.id,
                source_warehouse_id=payload.source_warehouse_id,
                status="ASSIGNED",
            )
            session.add(shipment)
            session.flush()

            for item_in in payload.items:
                AidNeedLockService.reserve_need(
                    session, item_in.aid_need_id, item_in.pledged_quantity
                )
                shipment_item = ShipmentItem(
                    shipment_id=shipment.id,
                    aid_need_id=item_in.aid_need_id,
                    pledged_quantity=item_in.pledged_quantity,
                )
                session.add(shipment_item)
                session.flush()

                if item_in.stock_item_id is not None:
                    StockReservationLockService.reserve_stock(
                        session,
                        stock_item_id=item_in.stock_item_id,
                        shipment_item_id=shipment_item.id,
                        quantity=item_in.pledged_quantity,
                        actor_id=actor.id,
                    )

            if aid_request is not None:
                aid_request.lifecycle_state = "DISPATCHED"

            session.add(
                AuditEntry(
                    actor_id=actor.id,
                    entity_type="Shipment",
                    entity_id=shipment.id,
                    action="DISPATCH_CREATED",
                    payload={
                        "vehicle_id": str(vehicle.id),
                        "carrier_id": str(carrier_id),
                        "target_zone_id": str(zone.id),
                        "time_slot_id": str(slot.id),
                        "source_warehouse_id": (
                            str(payload.source_warehouse_id)
                            if payload.source_warehouse_id
                            else None
                        ),
                        "aid_request_id": (
                            str(payload.aid_request_id)
                            if payload.aid_request_id
                            else None
                        ),
                        "item_count": len(payload.items),
                    },
                )
            )
            session.commit()

            refreshed = session.execute(
                select(Shipment)
                .options(
                    selectinload(Shipment.items).selectinload(
                        ShipmentItem.reservations
                    )
                )
                .where(Shipment.id == shipment.id)
            ).scalar_one()
            return DispatchService._to_dispatch_response(session, refreshed)
        except Exception:
            session.rollback()
            raise

    @staticmethod
    def list_dispatches(
        session: Session,
        *,
        status_filter: Optional[str] = None,
        carrier_id: Optional[uuid.UUID] = None,
        zone_id: Optional[uuid.UUID] = None,
    ) -> DispatchListResponse:
        """List dispatch orders with optional status, carrier, and zone filters."""
        stmt = (
            select(Shipment)
            .options(
                selectinload(Shipment.items).selectinload(ShipmentItem.reservations)
            )
            .order_by(Shipment.created_at.desc())
        )
        if status_filter is not None:
            stmt = stmt.where(Shipment.status == status_filter.strip().upper())
        if carrier_id is not None:
            stmt = stmt.where(Shipment.carrier_id == carrier_id)
        if zone_id is not None:
            stmt = stmt.where(Shipment.target_zone_id == zone_id)

        shipments = session.execute(stmt).scalars().all()
        if not shipments:
            return DispatchListResponse(items=[], total=0)

        vehicle_ids = {s.vehicle_id for s in shipments}
        carrier_ids = {s.carrier_id for s in shipments}
        zone_ids = {s.target_zone_id for s in shipments}

        vehicles_by_id = {
            v.id: v
            for v in session.execute(
                select(Vehicle).where(Vehicle.id.in_(vehicle_ids))
            ).scalars()
        }
        carriers_by_id = {
            u.id: u
            for u in session.execute(
                select(UserAccount).where(UserAccount.id.in_(carrier_ids))
            ).scalars()
        }
        zones_by_id = {
            z.id: z
            for z in session.execute(
                select(AidZone).where(AidZone.id.in_(zone_ids))
            ).scalars()
        }

        items = [
            DispatchService._to_dispatch_response(
                session,
                s,
                vehicles_by_id=vehicles_by_id,
                carriers_by_id=carriers_by_id,
                zones_by_id=zones_by_id,
            )
            for s in shipments
        ]
        return DispatchListResponse(items=items, total=len(items))

    @staticmethod
    def get_dispatch(
        session: Session,
        mission_id: uuid.UUID,
        *,
        requester: Optional[UserAccount] = None,
    ) -> DispatchResponse:
        """Fetch a single dispatch order, enforcing carrier ownership if applicable."""
        shipment = session.execute(
            select(Shipment)
            .options(
                selectinload(Shipment.items).selectinload(ShipmentItem.reservations)
            )
            .where(Shipment.id == mission_id)
        ).scalar_one_or_none()
        if shipment is None:
            raise EntityNotFoundError(f"Mission {mission_id} not found.")

        if (
            requester is not None
            and requester.role == "CARRIER"
            and shipment.carrier_id != requester.id
        ):
            raise PermissionDeniedError(
                "Carriers may only inspect their own assigned missions."
            )

        return DispatchService._to_dispatch_response(session, shipment)

    @staticmethod
    def update_mission_status(
        session: Session,
        mission_id: uuid.UUID,
        payload: MissionStatusUpdateRequest,
        actor: UserAccount,
    ) -> DispatchResponse:
        """Transition a mission status (US-05) and settle stock/slot reservations."""
        try:
            shipment = session.execute(
                select(Shipment)
                .options(
                    selectinload(Shipment.items).selectinload(
                        ShipmentItem.reservations
                    )
                )
                .where(Shipment.id == mission_id)
            ).scalar_one_or_none()
            if shipment is None:
                raise EntityNotFoundError(f"Mission {mission_id} not found.")

            if actor.role == "CARRIER" and shipment.carrier_id != actor.id:
                raise PermissionDeniedError(
                    "Carriers can only update the status of their own missions."
                )

            old_status = shipment.status
            new_status = payload.status.value
            if old_status == new_status:
                raise InvalidStateTransitionError(
                    f"Mission {mission_id} is already in state {old_status!r}; "
                    f"no-op state transitions are rejected."
                )

            validate_state_transition(
                "Shipment", old_status, new_status, SHIPMENT_TRANSITIONS
            )

            shipment.status = new_status
            shipment.updated_at = utcnow()

            if payload.status == ShipmentStatusEnum.DELIVERED:
                delivered_map = payload.delivered_quantities or {}
                for item in shipment.items:
                    actual_qty = delivered_map.get(
                        item.id, Decimal(item.pledged_quantity)
                    )
                    if actual_qty <= Decimal("0"):
                        raise ValueError(
                            f"Actual delivered quantity for item {item.id} "
                            "must be positive."
                        )
                    item.actual_delivered_quantity = actual_qty

                    for res in item.reservations:
                        if res.status == "ACTIVE":
                            StockReservationLockService.consume_reservation(
                                session, res.id, actor_id=actor.id
                            )

                    AidNeedLockService.confirm_delivery(
                        session,
                        item.aid_need_id,
                        reserved_consumed=item.pledged_quantity,
                        actual_delivered=actual_qty,
                    )

                if payload.proof_method is not None and payload.proof_hash is not None:
                    session.add(
                        HandoverProof(
                            shipment_id=shipment.id,
                            verifier_user_id=actor.id,
                            proof_method=payload.proof_method.value,
                            proof_hash=payload.proof_hash,
                            confirmed_at=utcnow(),
                            server_verified=True,
                        )
                    )

            elif payload.status in {
                ShipmentStatusEnum.CANCELLED,
                ShipmentStatusEnum.NO_SHOW,
            }:
                slot = session.get(TimeSlot, shipment.time_slot_id)
                if slot is not None and slot.assigned_vehicles >= 1:
                    TimeSlotLockService.release_vehicle_slot(
                        session, shipment.time_slot_id, count=1
                    )

                for item in shipment.items:
                    for res in item.reservations:
                        if res.status == "ACTIVE":
                            StockReservationLockService.release_reservation(
                                session, res.id, actor_id=actor.id
                            )

            session.add(
                AuditEntry(
                    actor_id=actor.id,
                    entity_type="Shipment",
                    entity_id=shipment.id,
                    action="SHIPMENT_STATUS_UPDATED",
                    payload={
                        "from_status": old_status,
                        "to_status": new_status,
                        "note": payload.note,
                    },
                )
            )
            session.commit()

            refreshed = session.execute(
                select(Shipment)
                .options(
                    selectinload(Shipment.items).selectinload(
                        ShipmentItem.reservations
                    )
                )
                .where(Shipment.id == shipment.id)
            ).scalar_one()
            return DispatchService._to_dispatch_response(session, refreshed)
        except Exception:
            session.rollback()
            raise
