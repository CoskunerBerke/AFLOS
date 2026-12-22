"""Automated 20% Critical Inventory Deficit Warning Engine (US-11 / REQ-FR-205)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.entities import AidNeed, StockItem, Warehouse, utcnow
from app.schemas.inventory import (
    AlertSeverity,
    InventoryAlertItem,
    InventoryAlertsResponse,
)

DEFAULT_CRITICAL_THRESHOLD_PERCENT = 20.0
_HUNDRED = Decimal("100")


def _resolve_zone_demand(
    item: StockItem,
    zone_needs: Sequence[AidNeed],
) -> Optional[Decimal]:
    """Match a warehouse StockItem against active AidNeeds in the same zone."""
    if not zone_needs:
        return None

    normalized_name = item.item_name.strip().lower()
    for need in zone_needs:
        if (
            need.category == item.category
            and need.item_name.strip().lower() == normalized_name
            and Decimal(need.required_quantity) > 0
        ):
            return Decimal(need.required_quantity)

    category_total = sum(
        (
            Decimal(need.required_quantity)
            for need in zone_needs
            if need.category == item.category and Decimal(need.required_quantity) > 0
        ),
        Decimal("0.00"),
    )
    return category_total if category_total > 0 else None


def _classify_severity(
    available: Decimal,
    effective_percent: float,
    threshold_percent: float,
) -> AlertSeverity:
    if available <= 0:
        return "STOCKOUT"
    if effective_percent < (threshold_percent / 2.0):
        return "CRITICAL"
    return "WARNING"


def evaluate_stock_item_alert(
    item: StockItem,
    warehouse: Warehouse,
    zone_needs: Sequence[AidNeed],
    *,
    threshold_percent: float = DEFAULT_CRITICAL_THRESHOLD_PERCENT,
) -> Optional[InventoryAlertItem]:
    """Evaluate a single ``StockItem`` and return an alert if below ``threshold_percent``."""
    on_hand = Decimal(item.on_hand_quantity)
    reserved = Decimal(item.reserved_quantity)
    available = item.available_quantity

    availability_pct = (
        round(float((available / on_hand) * _HUNDRED), 2) if on_hand > 0 else 0.0
    )

    zone_req = _resolve_zone_demand(item, zone_needs)
    demand_cov_pct = (
        round(float((available / zone_req) * _HUNDRED), 2)
        if zone_req is not None and zone_req > 0
        else None
    )

    effective_pct = (
        min(availability_pct, demand_cov_pct)
        if demand_cov_pct is not None
        else availability_pct
    )
    if effective_pct >= threshold_percent:
        return None

    baseline_qty = max(on_hand, zone_req or Decimal("0.00"))
    target_floor = (baseline_qty * Decimal(str(threshold_percent))) / _HUNDRED
    deficit_qty = max(Decimal("0.00"), target_floor - available)
    severity = _classify_severity(available, effective_pct, threshold_percent)

    pct_label = round(effective_pct, 1)
    message = f"{item.item_name} · %{pct_label:g} kaldı ({warehouse.name})"

    return InventoryAlertItem(
        stock_item_id=item.id,
        warehouse_id=warehouse.id,
        warehouse_name=warehouse.name,
        warehouse_tier=warehouse.tier,
        zone_id=warehouse.zone_id,
        zone_name=warehouse.zone.name if warehouse.zone is not None else None,
        category=item.category,
        item_name=item.item_name,
        unit=item.unit,
        on_hand_quantity=round(float(on_hand), 2),
        reserved_quantity=round(float(reserved), 2),
        available_quantity=round(float(available), 2),
        zone_required_quantity=(
            round(float(zone_req), 2) if zone_req is not None else None
        ),
        availability_percent=availability_pct,
        demand_coverage_percent=demand_cov_pct,
        stock_ratio_percent=effective_pct,
        threshold_percent=threshold_percent,
        deficit_quantity=round(float(deficit_qty), 2),
        severity=severity,
        message=message,
    )


class InventoryAlertService:
    """Domain service evaluating US-11 (<20%) critical stock deficit alerts."""

    @staticmethod
    def build_warehouse_alert_labels(
        warehouse: Warehouse,
        zone_needs: Sequence[AidNeed] = (),
        *,
        threshold_percent: float = DEFAULT_CRITICAL_THRESHOLD_PERCENT,
    ) -> list[str]:
        """Return compact Turkish low-stock alert labels for a single warehouse card."""
        alerts: list[InventoryAlertItem] = []
        for item in warehouse.stock_items:
            evaluated = evaluate_stock_item_alert(
                item,
                warehouse,
                zone_needs,
                threshold_percent=threshold_percent,
            )
            if evaluated is not None:
                alerts.append(evaluated)
        alerts.sort(key=lambda a: (a.stock_ratio_percent, a.item_name))
        return [
            f"{a.item_name} · %{round(a.stock_ratio_percent, 1):g} kaldı"
            for a in alerts
        ]

    @staticmethod
    def list_alerts(
        session: Session,
        *,
        threshold_percent: float = DEFAULT_CRITICAL_THRESHOLD_PERCENT,
        warehouse_id: Optional[uuid.UUID] = None,
        zone_id: Optional[uuid.UUID] = None,
        category: Optional[str] = None,
    ) -> InventoryAlertsResponse:
        """Evaluate matching stock items and return sorted critical deficit alerts."""
        stmt = (
            select(StockItem)
            .join(Warehouse, StockItem.warehouse_id == Warehouse.id)
            .options(selectinload(StockItem.warehouse).selectinload(Warehouse.zone))
        )
        if warehouse_id is not None:
            stmt = stmt.where(StockItem.warehouse_id == warehouse_id)
        if zone_id is not None:
            stmt = stmt.where(Warehouse.zone_id == zone_id)
        if category is not None:
            stmt = stmt.where(StockItem.category == category)

        stock_rows = session.scalars(stmt.order_by(StockItem.item_name.asc())).all()

        zone_ids = {
            row.warehouse.zone_id
            for row in stock_rows
            if row.warehouse is not None and row.warehouse.zone_id is not None
        }
        needs_by_zone: dict[uuid.UUID, list[AidNeed]] = {}
        if zone_ids:
            need_rows = session.scalars(
                select(AidNeed).where(AidNeed.zone_id.in_(zone_ids))
            ).all()
            for need in need_rows:
                needs_by_zone.setdefault(need.zone_id, []).append(need)

        alerts: list[InventoryAlertItem] = []
        for item in stock_rows:
            wh = item.warehouse
            zone_needs = (
                needs_by_zone.get(wh.zone_id, ()) if wh.zone_id is not None else ()
            )
            evaluated = evaluate_stock_item_alert(
                item,
                wh,
                zone_needs,
                threshold_percent=threshold_percent,
            )
            if evaluated is not None:
                alerts.append(evaluated)

        alerts.sort(
            key=lambda a: (a.stock_ratio_percent, a.warehouse_name, a.item_name)
        )
        affected_wh = len({a.warehouse_id for a in alerts})

        return InventoryAlertsResponse(
            generated_at=utcnow(),
            threshold_percent=threshold_percent,
            total_evaluated_items=len(stock_rows),
            critical_alerts_count=len(alerts),
            affected_warehouses_count=affected_wh,
            items=alerts,
            total=len(alerts),
        )
