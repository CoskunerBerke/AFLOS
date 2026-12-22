"""Warehouse cubic-meter capacity monitoring & mutation service (US-10)."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.integrity import EntityNotFoundError
from app.db.locks import WarehouseCapacityLockService
from app.models.entities import AidZone, UserAccount, Warehouse
from app.schemas.warehouse import (
    CapacityMutationRequest,
    CapacityMutationResponse,
    CapacityTransferRequest,
    CapacityTransferResponse,
    WarehouseCapacityResponse,
    WarehouseListResponse,
)
from app.services.inventory_alert_service import InventoryAlertService


class WarehouseCapacityService:
    """Service wrapping Mirza's concurrency-safe WarehouseCapacityLockService."""

    @staticmethod
    def _to_warehouse_response(wh: Warehouse) -> WarehouseCapacityResponse:
        zone_needs = wh.zone.aid_needs if wh.zone is not None else ()
        categories = sorted(
            {
                item.category
                for item in wh.stock_items
                if item.available_quantity > 0
            }
        )
        low_stock_labels = InventoryAlertService.build_warehouse_alert_labels(
            wh, zone_needs
        )
        return WarehouseCapacityResponse(
            id=wh.id,
            zone_id=wh.zone_id,
            zone_name=wh.zone.name if wh.zone is not None else None,
            name=wh.name,
            tier=wh.tier,
            latitude=Decimal(wh.latitude),
            longitude=Decimal(wh.longitude),
            max_capacity_m3=Decimal(wh.max_capacity_m3),
            used_capacity_m3=Decimal(wh.used_capacity_m3),
            available_capacity_m3=wh.available_capacity_m3,
            occupancy_percent=round(wh.occupancy_ratio * 100.0, 2),
            version=wh.version,
            low_stock_alerts=low_stock_labels,
            categories_present=categories,
        )

    @staticmethod
    def list_warehouses(session: Session) -> WarehouseListResponse:
        """Return capacity snapshots for all warehouses ordered by name."""
        warehouses = (
            session.execute(
                select(Warehouse)
                .options(
                    selectinload(Warehouse.stock_items),
                    selectinload(Warehouse.zone).selectinload(AidZone.aid_needs),
                )
                .order_by(Warehouse.name.asc())
            )
            .scalars()
            .all()
        )
        items = [
            WarehouseCapacityService._to_warehouse_response(w)
            for w in warehouses
        ]
        return WarehouseListResponse(items=items, total=len(items))

    @staticmethod
    def get_warehouse_capacity(
        session: Session, warehouse_id: uuid.UUID
    ) -> WarehouseCapacityResponse:
        """Return a single warehouse's current m3 capacity snapshot."""
        warehouse = session.get(Warehouse, warehouse_id)
        if warehouse is None:
            raise EntityNotFoundError(f"Warehouse {warehouse_id} not found.")
        return WarehouseCapacityService._to_warehouse_response(warehouse)

    @staticmethod
    def reserve_capacity(
        session: Session,
        warehouse_id: uuid.UUID,
        payload: CapacityMutationRequest,
        actor: UserAccount,
    ) -> CapacityMutationResponse:
        """Atomically reserve cubic-meter capacity inside a warehouse (US-10)."""
        try:
            warehouse = WarehouseCapacityLockService.reserve_capacity(
                session,
                warehouse_id,
                payload.volume_m3,
                actor_id=actor.id,
                reason=payload.reason,
                record_audit=True,
            )
            session.commit()
            session.refresh(warehouse)
            return CapacityMutationResponse(
                status="APPROVED",
                action="CAPACITY_RESERVED",
                delta_m3=payload.volume_m3,
                warehouse=WarehouseCapacityService._to_warehouse_response(warehouse),
                actor_id=actor.id,
                actor_role=actor.role,
            )
        except Exception:
            session.rollback()
            raise

    @staticmethod
    def release_capacity(
        session: Session,
        warehouse_id: uuid.UUID,
        payload: CapacityMutationRequest,
        actor: UserAccount,
    ) -> CapacityMutationResponse:
        """Atomically release cubic-meter capacity from a warehouse (US-10)."""
        try:
            warehouse = WarehouseCapacityLockService.release_capacity(
                session,
                warehouse_id,
                payload.volume_m3,
                actor_id=actor.id,
                reason=payload.reason,
                record_audit=True,
            )
            session.commit()
            session.refresh(warehouse)
            return CapacityMutationResponse(
                status="APPROVED",
                action="CAPACITY_RELEASED",
                delta_m3=payload.volume_m3,
                warehouse=WarehouseCapacityService._to_warehouse_response(warehouse),
                actor_id=actor.id,
                actor_role=actor.role,
            )
        except Exception:
            session.rollback()
            raise

    @staticmethod
    def transfer_capacity(
        session: Session,
        payload: CapacityTransferRequest,
        actor: UserAccount,
    ) -> CapacityTransferResponse:
        """Atomically transfer occupied volume m3 between two warehouses."""
        try:
            source, target = WarehouseCapacityLockService.transfer_capacity(
                session,
                payload.source_warehouse_id,
                payload.target_warehouse_id,
                payload.volume_m3,
                actor_id=actor.id,
            )
            session.commit()
            session.refresh(source)
            session.refresh(target)
            return CapacityTransferResponse(
                status="APPROVED",
                volume_m3=payload.volume_m3,
                source=WarehouseCapacityService._to_warehouse_response(source),
                target=WarehouseCapacityService._to_warehouse_response(target),
                actor_id=actor.id,
                actor_role=actor.role,
            )
        except Exception:
            session.rollback()
            raise
