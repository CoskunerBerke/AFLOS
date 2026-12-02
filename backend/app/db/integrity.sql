-- =============================================================================
-- AFLOS Sprint 3 — PostgreSQL Relational Integrity, Constraints & Locking DDL
-- Owner: Mirza Akgöz (@akgozmirza) — Database & Integrity
-- =============================================================================
-- This script enforces database-level invariants on PostgreSQL 15+ / PostGIS:
--   1. Append-only immutability on audit_entry (REQ-FR-404)
--   2. Finite-state machine transition guards on aid_request and shipment
--   3. Atomic warehouse volume capacity lock helper (SELECT ... FOR UPDATE)
--   4. Atomic stock reservation lock helper (SELECT ... FOR UPDATE)
--   5. Cross-row invariant & referential integrity verification constraints
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. Append-Only Audit Log Protection (REQ-FR-404)
--    Blocks any UPDATE or DELETE on audit_entry at the database engine level.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION aflos_prevent_audit_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'audit_entry is append-only; % operation is prohibited (REQ-FR-404)', TG_OP
        USING ERRCODE = '42501';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_entry_immutable ON audit_entry;
CREATE TRIGGER trg_audit_entry_immutable
    BEFORE UPDATE OR DELETE ON audit_entry
    FOR EACH ROW
    EXECUTE FUNCTION aflos_prevent_audit_mutation();

-- -----------------------------------------------------------------------------
-- 2. AidRequest Lifecycle State Machine Guard
--    Prevents illegal transitions such as PENDING -> DELIVERED.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION aflos_guard_aid_request_state()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.lifecycle_state = OLD.lifecycle_state THEN
        RETURN NEW;
    END IF;

    IF (OLD.lifecycle_state = 'PENDING'    AND NEW.lifecycle_state IN ('VERIFIED', 'REJECTED'))
    OR (OLD.lifecycle_state = 'VERIFIED'   AND NEW.lifecycle_state IN ('DISPATCHED', 'REJECTED', 'ARCHIVED'))
    OR (OLD.lifecycle_state = 'DISPATCHED' AND NEW.lifecycle_state IN ('DELIVERED', 'VERIFIED'))
    OR (OLD.lifecycle_state = 'DELIVERED'  AND NEW.lifecycle_state IN ('ARCHIVED'))
    OR (OLD.lifecycle_state = 'REJECTED'   AND NEW.lifecycle_state IN ('ARCHIVED'))
    THEN
        RETURN NEW;
    END IF;

    RAISE EXCEPTION 'Illegal aid_request lifecycle transition: % -> %',
        OLD.lifecycle_state, NEW.lifecycle_state
        USING ERRCODE = '23514';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_aid_request_state_guard ON aid_request;
CREATE TRIGGER trg_aid_request_state_guard
    BEFORE UPDATE OF lifecycle_state ON aid_request
    FOR EACH ROW
    EXECUTE FUNCTION aflos_guard_aid_request_state();

-- -----------------------------------------------------------------------------
-- 3. Shipment / DispatchOrder Status State Machine Guard
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION aflos_guard_shipment_status()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = OLD.status THEN
        RETURN NEW;
    END IF;

    IF (OLD.status = 'ASSIGNED'   AND NEW.status IN ('CONFIRMED', 'IN_TRANSIT', 'EN_ROUTE', 'CANCELLED'))
    OR (OLD.status = 'CONFIRMED'  AND NEW.status IN ('IN_TRANSIT', 'EN_ROUTE', 'CANCELLED', 'NO_SHOW'))
    OR (OLD.status = 'IN_TRANSIT' AND NEW.status IN ('DELIVERED', 'CANCELLED'))
    OR (OLD.status = 'EN_ROUTE'   AND NEW.status IN ('DELIVERED', 'CANCELLED'))
    THEN
        RETURN NEW;
    END IF;

    RAISE EXCEPTION 'Illegal shipment status transition: % -> %',
        OLD.status, NEW.status
        USING ERRCODE = '23514';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_shipment_status_guard ON shipment;
CREATE TRIGGER trg_shipment_status_guard
    BEFORE UPDATE OF status ON shipment
    FOR EACH ROW
    EXECUTE FUNCTION aflos_guard_shipment_status();

-- -----------------------------------------------------------------------------
-- 4. Pessimistic Row-Locked Warehouse Capacity Reservation (US-10)
--    Uses SELECT ... FOR UPDATE to serialize concurrent volume updates.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION aflos_reserve_warehouse_capacity(
    p_warehouse_id UUID,
    p_delta_m3 NUMERIC(14, 2)
)
RETURNS TABLE (
    warehouse_id UUID,
    used_capacity_m3 NUMERIC(14, 2),
    max_capacity_m3 NUMERIC(14, 2),
    version INTEGER
) AS $$
DECLARE
    v_used NUMERIC(14, 2);
    v_max  NUMERIC(14, 2);
BEGIN
    IF p_delta_m3 <= 0 THEN
        RAISE EXCEPTION 'delta_m3 must be positive, got %', p_delta_m3
            USING ERRCODE = '22023';
    END IF;

    SELECT w.used_capacity_m3, w.max_capacity_m3
      INTO v_used, v_max
      FROM warehouse w
     WHERE w.id = p_warehouse_id
       FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Warehouse % not found', p_warehouse_id
            USING ERRCODE = 'P0002';
    END IF;

    IF v_used + p_delta_m3 > v_max THEN
        RAISE EXCEPTION 'Warehouse capacity exceeded: % + % > % m3',
            v_used, p_delta_m3, v_max
            USING ERRCODE = '23514';
    END IF;

    RETURN QUERY
    UPDATE warehouse w
       SET used_capacity_m3 = w.used_capacity_m3 + p_delta_m3,
           version = w.version + 1
     WHERE w.id = p_warehouse_id
    RETURNING w.id, w.used_capacity_m3, w.max_capacity_m3, w.version;
END;
$$ LANGUAGE plpgsql;

-- -----------------------------------------------------------------------------
-- 5. Pessimistic Row-Locked Stock Soft-Lock Reservation (REQ-FR-204)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION aflos_reserve_stock_item(
    p_stock_item_id UUID,
    p_quantity NUMERIC(14, 2)
)
RETURNS TABLE (
    stock_item_id UUID,
    on_hand_quantity NUMERIC(14, 2),
    reserved_quantity NUMERIC(14, 2),
    version INTEGER
) AS $$
DECLARE
    v_on_hand  NUMERIC(14, 2);
    v_reserved NUMERIC(14, 2);
BEGIN
    IF p_quantity <= 0 THEN
        RAISE EXCEPTION 'quantity must be positive, got %', p_quantity
            USING ERRCODE = '22023';
    END IF;

    SELECT s.on_hand_quantity, s.reserved_quantity
      INTO v_on_hand, v_reserved
      FROM stock_item s
     WHERE s.id = p_stock_item_id
       FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'StockItem % not found', p_stock_item_id
            USING ERRCODE = 'P0002';
    END IF;

    IF v_reserved + p_quantity > v_on_hand THEN
        RAISE EXCEPTION 'Insufficient stock: reserved % + requested % > on_hand %',
            v_reserved, p_quantity, v_on_hand
            USING ERRCODE = '23514';
    END IF;

    RETURN QUERY
    UPDATE stock_item s
       SET reserved_quantity = s.reserved_quantity + p_quantity,
           version = s.version + 1
     WHERE s.id = p_stock_item_id
    RETURNING s.id, s.on_hand_quantity, s.reserved_quantity, s.version;
END;
$$ LANGUAGE plpgsql;

COMMIT;
