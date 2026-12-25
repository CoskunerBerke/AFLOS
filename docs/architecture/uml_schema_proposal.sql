-- =============================================================================
-- AFLOS — Implemented PostgreSQL 16 + PostGIS 3.4 Schema & Integrity DDL
-- Issue #76: Sprint 4 Final Architecture & Alembic/PostGIS Parity Baseline
-- =============================================================================
-- Synchronized 1-to-1 with:
--   - backend/app/models/base.py (NAMING_CONVENTION, GUID, JSONType)
--   - backend/app/models/entities.py (16 SQLAlchemy 2.0 ORM entities)
--   - backend/alembic/versions/0001_initial_aflos_schema.py (Revision 0001)
--   - backend/app/db/integrity.sql & backend/app/db/integrity.py
--
-- Summary:
--   - 16 relational tables (UUID PKs, JSONB payloads, TIMESTAMPTZ timestamps)
--   - 21 foreign keys with explicit ON DELETE policies (RESTRICT/CASCADE/SET NULL)
--   - 7 UNIQUE constraints & 47 domain CHECK constraints
--   - 26 explicit B-Tree indexes + 3 PostGIS SRID 4326 GiST spatial indexes
--   - 3 PostgreSQL triggers & 5 PL/pgSQL integrity / row-locking functions
-- =============================================================================

BEGIN;

-- PostGIS extension for WGS-84 (SRID 4326) spatial indexing (NFR-PE-03)
CREATE EXTENSION IF NOT EXISTS postgis;

-- -----------------------------------------------------------------------------
-- 1. user_account — Registered system actors across all 6 RBAC roles
-- -----------------------------------------------------------------------------
CREATE TABLE user_account (
    id UUID NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160),
    role VARCHAR(32) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_user_account PRIMARY KEY (id),
    CONSTRAINT ck_user_account_valid_role CHECK (
        role IN ('REPORTER', 'CARRIER', 'FIELD_STAFF', 'WAREHOUSE_STAFF', 'COORDINATOR', 'ADMIN')
    ),
    CONSTRAINT uq_user_account_email UNIQUE (email)
);

-- -----------------------------------------------------------------------------
-- 2. aid_zone — Disaster-affected geographic coordination zones
-- -----------------------------------------------------------------------------
CREATE TABLE aid_zone (
    id UUID NOT NULL,
    name VARCHAR(160) NOT NULL,
    latitude NUMERIC(9, 6) NOT NULL,
    longitude NUMERIC(9, 6) NOT NULL,
    disaster_type VARCHAR(64) NOT NULL,
    status VARCHAR(24) DEFAULT 'ACTIVE' NOT NULL,
    CONSTRAINT pk_aid_zone PRIMARY KEY (id),
    CONSTRAINT ck_aid_zone_valid_status CHECK (status IN ('ACTIVE', 'DEACTIVATED')),
    CONSTRAINT ck_aid_zone_valid_latitude CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT ck_aid_zone_valid_longitude CHECK (longitude BETWEEN -180 AND 180),
    CONSTRAINT uq_aid_zone_name UNIQUE (name)
);

-- -----------------------------------------------------------------------------
-- 3. warehouse — Multi-tiered hubs with atomic m3 volume capacity tracking (US-10)
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse (
    id UUID NOT NULL,
    zone_id UUID,
    name VARCHAR(160) NOT NULL,
    tier VARCHAR(32) DEFAULT 'REGIONAL_HUB' NOT NULL,
    latitude NUMERIC(9, 6) NOT NULL,
    longitude NUMERIC(9, 6) NOT NULL,
    max_capacity_m3 NUMERIC(14, 2) NOT NULL,
    used_capacity_m3 NUMERIC(14, 2) DEFAULT 0.00 NOT NULL,
    version INTEGER DEFAULT 1 NOT NULL,
    CONSTRAINT pk_warehouse PRIMARY KEY (id),
    CONSTRAINT ck_warehouse_valid_tier CHECK (
        tier IN ('CENTRAL_HUB', 'REGIONAL_HUB', 'STAGING_GROUND', 'FIELD_DEPOT')
    ),
    CONSTRAINT ck_warehouse_valid_latitude CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT ck_warehouse_valid_longitude CHECK (longitude BETWEEN -180 AND 180),
    CONSTRAINT ck_warehouse_positive_max_capacity CHECK (max_capacity_m3 > 0),
    CONSTRAINT ck_warehouse_non_negative_used_capacity CHECK (used_capacity_m3 >= 0),
    CONSTRAINT ck_warehouse_used_within_max_capacity CHECK (used_capacity_m3 <= max_capacity_m3),
    CONSTRAINT ck_warehouse_positive_version CHECK (version >= 1),
    CONSTRAINT fk_warehouse_zone_id_aid_zone FOREIGN KEY (zone_id)
        REFERENCES aid_zone (id) ON DELETE SET NULL,
    CONSTRAINT uq_warehouse_name UNIQUE (name)
);

CREATE INDEX ix_warehouse_zone_id ON warehouse (zone_id);

-- -----------------------------------------------------------------------------
-- 4. stock_item (ORM alias: InventoryItem) — Physical warehouse inventory
-- -----------------------------------------------------------------------------
CREATE TABLE stock_item (
    id UUID NOT NULL,
    warehouse_id UUID NOT NULL,
    category VARCHAR(32) NOT NULL,
    item_name VARCHAR(160) NOT NULL,
    unit VARCHAR(32) NOT NULL,
    on_hand_quantity NUMERIC(14, 2) NOT NULL,
    reserved_quantity NUMERIC(14, 2) DEFAULT 0.00 NOT NULL,
    unit_volume_m3 NUMERIC(10, 4) DEFAULT 0.0500 NOT NULL,
    barcode VARCHAR(64),
    lot_number VARCHAR(64),
    version INTEGER DEFAULT 1 NOT NULL,
    CONSTRAINT pk_stock_item PRIMARY KEY (id),
    CONSTRAINT ck_stock_item_valid_category CHECK (
        category IN ('MEDICAL', 'SEARCH_AND_RESCUE', 'SHELTER', 'WATER', 'FOOD', 'HYGIENE', 'POWER_HEATING')
    ),
    CONSTRAINT ck_stock_item_non_negative_on_hand CHECK (on_hand_quantity >= 0),
    CONSTRAINT ck_stock_item_non_negative_reserved CHECK (reserved_quantity >= 0),
    CONSTRAINT ck_stock_item_reserved_within_on_hand CHECK (reserved_quantity <= on_hand_quantity),
    CONSTRAINT ck_stock_item_positive_unit_volume CHECK (unit_volume_m3 > 0),
    CONSTRAINT ck_stock_item_positive_version CHECK (version >= 1),
    CONSTRAINT fk_stock_item_warehouse_id_warehouse FOREIGN KEY (warehouse_id)
        REFERENCES warehouse (id) ON DELETE RESTRICT
);

CREATE INDEX ix_stock_warehouse ON stock_item (warehouse_id);
CREATE INDEX ix_stock_item_category ON stock_item (category);

-- -----------------------------------------------------------------------------
-- 5. aid_request — Citizen/field emergency aid intake with KVKK protection (US-01)
-- -----------------------------------------------------------------------------
CREATE TABLE aid_request (
    id UUID NOT NULL,
    reporter_id UUID,
    zone_id UUID,
    category VARCHAR(32) NOT NULL,
    description TEXT,
    affected_people INTEGER DEFAULT 1 NOT NULL,
    has_infants BOOLEAN DEFAULT false NOT NULL,
    has_elderly BOOLEAN DEFAULT false NOT NULL,
    has_injured BOOLEAN DEFAULT false NOT NULL,
    review_status VARCHAR(32) DEFAULT 'PENDING_VERIFICATION' NOT NULL,
    lifecycle_state VARCHAR(24) DEFAULT 'PENDING' NOT NULL,
    latitude NUMERIC(9, 6) NOT NULL,
    longitude NUMERIC(9, 6) NOT NULL,
    contact_phone_encrypted BYTEA,
    urgency_score NUMERIC(3, 1),
    tracking_token_hash VARCHAR(128),
    submitted_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_aid_request PRIMARY KEY (id),
    CONSTRAINT ck_aid_request_valid_review_status CHECK (
        review_status IN ('PENDING_VERIFICATION', 'VERIFIED', 'REJECTED')
    ),
    CONSTRAINT ck_aid_request_valid_lifecycle_state CHECK (
        lifecycle_state IN ('PENDING', 'VERIFIED', 'DISPATCHED', 'DELIVERED', 'ARCHIVED', 'REJECTED')
    ),
    CONSTRAINT ck_aid_request_valid_category CHECK (
        category IN ('MEDICAL', 'SEARCH_AND_RESCUE', 'SHELTER', 'WATER', 'FOOD', 'HYGIENE', 'POWER_HEATING')
    ),
    CONSTRAINT ck_aid_request_valid_latitude CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT ck_aid_request_valid_longitude CHECK (longitude BETWEEN -180 AND 180),
    CONSTRAINT ck_aid_request_positive_affected_people CHECK (affected_people >= 1),
    CONSTRAINT ck_aid_request_valid_urgency_score CHECK (
        urgency_score IS NULL OR (urgency_score BETWEEN 1.0 AND 10.0)
    ),
    CONSTRAINT fk_aid_request_reporter_id_user_account FOREIGN KEY (reporter_id)
        REFERENCES user_account (id) ON DELETE SET NULL,
    CONSTRAINT fk_aid_request_zone_id_aid_zone FOREIGN KEY (zone_id)
        REFERENCES aid_zone (id) ON DELETE SET NULL,
    CONSTRAINT uq_aid_request_tracking_token_hash UNIQUE (tracking_token_hash)
);

CREATE INDEX ix_request_review_zone ON aid_request (zone_id, review_status);
CREATE INDEX ix_request_state ON aid_request (lifecycle_state);
CREATE INDEX ix_aid_request_reporter_id ON aid_request (reporter_id);
CREATE INDEX ix_aid_request_category_submitted ON aid_request (category, submitted_at);

-- -----------------------------------------------------------------------------
-- 6. aid_request_line — Itemized supply lines belonging to an AidRequest
-- -----------------------------------------------------------------------------
CREATE TABLE aid_request_line (
    id UUID NOT NULL,
    request_id UUID NOT NULL,
    category VARCHAR(32) NOT NULL,
    item_name VARCHAR(160) NOT NULL,
    quantity NUMERIC(14, 2) NOT NULL,
    unit VARCHAR(32) NOT NULL,
    CONSTRAINT pk_aid_request_line PRIMARY KEY (id),
    CONSTRAINT ck_aid_request_line_valid_category CHECK (
        category IN ('MEDICAL', 'SEARCH_AND_RESCUE', 'SHELTER', 'WATER', 'FOOD', 'HYGIENE', 'POWER_HEATING')
    ),
    CONSTRAINT ck_aid_request_line_positive_quantity CHECK (quantity > 0),
    CONSTRAINT fk_aid_request_line_request_id_aid_request FOREIGN KEY (request_id)
        REFERENCES aid_request (id) ON DELETE CASCADE
);

CREATE INDEX ix_aid_request_line_request_id ON aid_request_line (request_id);

-- -----------------------------------------------------------------------------
-- 7. triage_score — Deterministic 0-100 priority scoring (US-02, 1:1 with aid_request)
-- -----------------------------------------------------------------------------
CREATE TABLE triage_score (
    id UUID NOT NULL,
    request_id UUID NOT NULL,
    priority_score INTEGER NOT NULL,
    urgency_score NUMERIC(3, 1) NOT NULL,
    rationale TEXT NOT NULL,
    computed_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_triage_score PRIMARY KEY (id),
    CONSTRAINT ck_triage_score_valid_priority_score CHECK (priority_score BETWEEN 0 AND 100),
    CONSTRAINT ck_triage_score_valid_urgency_score CHECK (urgency_score BETWEEN 1.0 AND 10.0),
    CONSTRAINT fk_triage_score_request_id_aid_request FOREIGN KEY (request_id)
        REFERENCES aid_request (id) ON DELETE CASCADE,
    CONSTRAINT uq_triage_score_request_id UNIQUE (request_id)
);

CREATE INDEX ix_triage_score_priority ON triage_score (priority_score);

-- -----------------------------------------------------------------------------
-- 8. aid_need — Aggregated disaster-zone supply need with reservation tracking
-- -----------------------------------------------------------------------------
CREATE TABLE aid_need (
    id UUID NOT NULL,
    zone_id UUID NOT NULL,
    category VARCHAR(32) NOT NULL,
    item_name VARCHAR(160) NOT NULL,
    unit VARCHAR(32) NOT NULL,
    required_quantity NUMERIC(14, 2) NOT NULL,
    reserved_quantity NUMERIC(14, 2) DEFAULT 0.00 NOT NULL,
    delivered_quantity NUMERIC(14, 2) DEFAULT 0.00 NOT NULL,
    version INTEGER DEFAULT 1 NOT NULL,
    CONSTRAINT pk_aid_need PRIMARY KEY (id),
    CONSTRAINT ck_aid_need_valid_category CHECK (
        category IN ('MEDICAL', 'SEARCH_AND_RESCUE', 'SHELTER', 'WATER', 'FOOD', 'HYGIENE', 'POWER_HEATING')
    ),
    CONSTRAINT ck_aid_need_non_negative_required CHECK (required_quantity >= 0),
    CONSTRAINT ck_aid_need_non_negative_reserved CHECK (reserved_quantity >= 0),
    CONSTRAINT ck_aid_need_non_negative_delivered CHECK (delivered_quantity >= 0),
    CONSTRAINT ck_aid_need_allocated_within_required CHECK (
        reserved_quantity + delivered_quantity <= required_quantity
    ),
    CONSTRAINT ck_aid_need_positive_version CHECK (version >= 1),
    CONSTRAINT fk_aid_need_zone_id_aid_zone FOREIGN KEY (zone_id)
        REFERENCES aid_zone (id) ON DELETE RESTRICT
);

CREATE INDEX ix_aid_need_zone_id ON aid_need (zone_id);

-- -----------------------------------------------------------------------------
-- 9. time_slot — Disaster-zone arrival windows controlling vehicle congestion
-- -----------------------------------------------------------------------------
CREATE TABLE time_slot (
    id UUID NOT NULL,
    zone_id UUID NOT NULL,
    starts_at TIMESTAMP WITH TIME ZONE NOT NULL,
    ends_at TIMESTAMP WITH TIME ZONE NOT NULL,
    max_vehicles INTEGER NOT NULL,
    assigned_vehicles INTEGER DEFAULT 0 NOT NULL,
    version INTEGER DEFAULT 1 NOT NULL,
    CONSTRAINT pk_time_slot PRIMARY KEY (id),
    CONSTRAINT ck_time_slot_valid_time_window CHECK (starts_at < ends_at),
    CONSTRAINT ck_time_slot_positive_max_vehicles CHECK (max_vehicles > 0),
    CONSTRAINT ck_time_slot_assigned_within_max_vehicles CHECK (
        assigned_vehicles >= 0 AND assigned_vehicles <= max_vehicles
    ),
    CONSTRAINT ck_time_slot_positive_version CHECK (version >= 1),
    CONSTRAINT fk_time_slot_zone_id_aid_zone FOREIGN KEY (zone_id)
        REFERENCES aid_zone (id) ON DELETE RESTRICT
);

CREATE INDEX ix_slot_zone ON time_slot (zone_id, starts_at);

-- -----------------------------------------------------------------------------
-- 10. vehicle — Registered relief transport fleet (US-04)
-- -----------------------------------------------------------------------------
CREATE TABLE vehicle (
    id UUID NOT NULL,
    carrier_id UUID NOT NULL,
    license_plate VARCHAR(32) NOT NULL,
    vehicle_type VARCHAR(32) NOT NULL,
    capacity_kg NUMERIC(14, 2) NOT NULL,
    capacity_m3 NUMERIC(10, 2) DEFAULT 15.00 NOT NULL,
    CONSTRAINT pk_vehicle PRIMARY KEY (id),
    CONSTRAINT ck_vehicle_valid_vehicle_type CHECK (
        vehicle_type IN ('PICKUP', 'VAN', 'RIGID_TRUCK', 'ARTICULATED_LORRY')
    ),
    CONSTRAINT ck_vehicle_positive_capacity_kg CHECK (capacity_kg > 0),
    CONSTRAINT ck_vehicle_positive_capacity_m3 CHECK (capacity_m3 > 0),
    CONSTRAINT fk_vehicle_carrier_id_user_account FOREIGN KEY (carrier_id)
        REFERENCES user_account (id) ON DELETE RESTRICT,
    CONSTRAINT uq_vehicle_license_plate UNIQUE (license_plate)
);

CREATE INDEX ix_vehicle_carrier_id ON vehicle (carrier_id);

-- -----------------------------------------------------------------------------
-- 11. shipment (ORM alias: DispatchOrder) — Dispatch missions (US-04, US-05)
-- -----------------------------------------------------------------------------
CREATE TABLE shipment (
    id UUID NOT NULL,
    carrier_id UUID NOT NULL,
    vehicle_id UUID NOT NULL,
    target_zone_id UUID NOT NULL,
    time_slot_id UUID NOT NULL,
    source_warehouse_id UUID,
    status VARCHAR(24) DEFAULT 'ASSIGNED' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_shipment PRIMARY KEY (id),
    CONSTRAINT ck_shipment_valid_status CHECK (
        status IN ('ASSIGNED', 'CONFIRMED', 'IN_TRANSIT', 'EN_ROUTE', 'DELIVERED', 'CANCELLED', 'NO_SHOW')
    ),
    CONSTRAINT fk_shipment_carrier_id_user_account FOREIGN KEY (carrier_id)
        REFERENCES user_account (id) ON DELETE RESTRICT,
    CONSTRAINT fk_shipment_source_warehouse_id_warehouse FOREIGN KEY (source_warehouse_id)
        REFERENCES warehouse (id) ON DELETE RESTRICT,
    CONSTRAINT fk_shipment_target_zone_id_aid_zone FOREIGN KEY (target_zone_id)
        REFERENCES aid_zone (id) ON DELETE RESTRICT,
    CONSTRAINT fk_shipment_time_slot_id_time_slot FOREIGN KEY (time_slot_id)
        REFERENCES time_slot (id) ON DELETE RESTRICT,
    CONSTRAINT fk_shipment_vehicle_id_vehicle FOREIGN KEY (vehicle_id)
        REFERENCES vehicle (id) ON DELETE RESTRICT
);

CREATE INDEX ix_shipment_zone ON shipment (target_zone_id, status);
CREATE INDEX ix_shipment_carrier_id ON shipment (carrier_id);
CREATE INDEX ix_shipment_vehicle_id ON shipment (vehicle_id);
CREATE INDEX ix_shipment_time_slot_id ON shipment (time_slot_id);
CREATE INDEX ix_shipment_source_warehouse_id ON shipment (source_warehouse_id);

-- -----------------------------------------------------------------------------
-- 12. shipment_item — Line items linking a Shipment to an AidNeed
-- -----------------------------------------------------------------------------
CREATE TABLE shipment_item (
    id UUID NOT NULL,
    shipment_id UUID NOT NULL,
    aid_need_id UUID NOT NULL,
    pledged_quantity NUMERIC(14, 2) NOT NULL,
    actual_delivered_quantity NUMERIC(14, 2),
    CONSTRAINT pk_shipment_item PRIMARY KEY (id),
    CONSTRAINT ck_shipment_item_positive_pledged_quantity CHECK (pledged_quantity > 0),
    CONSTRAINT ck_shipment_item_non_negative_actual_delivered CHECK (
        actual_delivered_quantity IS NULL OR actual_delivered_quantity >= 0
    ),
    CONSTRAINT fk_shipment_item_aid_need_id_aid_need FOREIGN KEY (aid_need_id)
        REFERENCES aid_need (id) ON DELETE RESTRICT,
    CONSTRAINT fk_shipment_item_shipment_id_shipment FOREIGN KEY (shipment_id)
        REFERENCES shipment (id) ON DELETE CASCADE
);

CREATE INDEX ix_shipment_item_shipment_id ON shipment_item (shipment_id);
CREATE INDEX ix_shipment_item_aid_need_id ON shipment_item (aid_need_id);

-- -----------------------------------------------------------------------------
-- 13. stock_reservation — Transactional soft-lock reserving StockItem (REQ-FR-204)
-- -----------------------------------------------------------------------------
CREATE TABLE stock_reservation (
    id UUID NOT NULL,
    stock_item_id UUID NOT NULL,
    shipment_item_id UUID NOT NULL,
    quantity NUMERIC(14, 2) NOT NULL,
    status VARCHAR(16) DEFAULT 'ACTIVE' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_stock_reservation PRIMARY KEY (id),
    CONSTRAINT ck_stock_reservation_valid_status CHECK (
        status IN ('ACTIVE', 'RELEASED', 'CONSUMED')
    ),
    CONSTRAINT ck_stock_reservation_positive_quantity CHECK (quantity > 0),
    CONSTRAINT fk_stock_reservation_shipment_item_id_shipment_item FOREIGN KEY (shipment_item_id)
        REFERENCES shipment_item (id) ON DELETE RESTRICT,
    CONSTRAINT fk_stock_reservation_stock_item_id_stock_item FOREIGN KEY (stock_item_id)
        REFERENCES stock_item (id) ON DELETE RESTRICT
);

CREATE INDEX ix_stock_reservation_stock_item_id ON stock_reservation (stock_item_id);
CREATE INDEX ix_stock_reservation_shipment_item_id ON stock_reservation (shipment_item_id);

-- -----------------------------------------------------------------------------
-- 14. handover_proof — Plate-code or signed-QR proof of delivery handover
-- -----------------------------------------------------------------------------
CREATE TABLE handover_proof (
    id UUID NOT NULL,
    shipment_id UUID NOT NULL,
    verifier_user_id UUID NOT NULL,
    proof_method VARCHAR(24) NOT NULL,
    proof_hash VARCHAR(256) NOT NULL,
    confirmed_at TIMESTAMP WITH TIME ZONE,
    server_verified BOOLEAN DEFAULT false NOT NULL,
    CONSTRAINT pk_handover_proof PRIMARY KEY (id),
    CONSTRAINT ck_handover_proof_valid_proof_method CHECK (
        proof_method IN ('PLATE_CODE', 'SIGNED_QR')
    ),
    CONSTRAINT fk_handover_proof_shipment_id_shipment FOREIGN KEY (shipment_id)
        REFERENCES shipment (id) ON DELETE RESTRICT,
    CONSTRAINT fk_handover_proof_verifier_user_id_user_account FOREIGN KEY (verifier_user_id)
        REFERENCES user_account (id) ON DELETE RESTRICT
);

CREATE INDEX ix_handover_proof_shipment_id ON handover_proof (shipment_id);
CREATE INDEX ix_handover_proof_verifier_user_id ON handover_proof (verifier_user_id);

-- -----------------------------------------------------------------------------
-- 15. audit_entry — Append-only tamper-evident audit log (REQ-FR-404 / US-10)
-- -----------------------------------------------------------------------------
CREATE TABLE audit_entry (
    id UUID NOT NULL,
    actor_id UUID,
    entity_type VARCHAR(64) NOT NULL,
    entity_id UUID NOT NULL,
    action VARCHAR(64) NOT NULL,
    occurred_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    payload JSONB NOT NULL,
    CONSTRAINT pk_audit_entry PRIMARY KEY (id),
    CONSTRAINT fk_audit_entry_actor_id_user_account FOREIGN KEY (actor_id)
        REFERENCES user_account (id) ON DELETE SET NULL
);

CREATE INDEX ix_audit_entity ON audit_entry (entity_type, entity_id, occurred_at);
CREATE INDEX ix_audit_entry_actor_id ON audit_entry (actor_id);

-- -----------------------------------------------------------------------------
-- 16. idempotency_record — 24-hour HTTP replay deduplication ledger
-- -----------------------------------------------------------------------------
CREATE TABLE idempotency_record (
    id UUID NOT NULL,
    actor_scope VARCHAR(128) NOT NULL,
    http_method VARCHAR(12) NOT NULL,
    path VARCHAR(256) NOT NULL,
    idempotency_key VARCHAR(128) NOT NULL,
    payload_hash VARCHAR(128) NOT NULL,
    result JSONB NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT pk_idempotency_record PRIMARY KEY (id),
    CONSTRAINT ux_idempotency_request UNIQUE (actor_scope, http_method, path, idempotency_key)
);

CREATE INDEX ix_idempotency_record_expires_at ON idempotency_record (expires_at);

-- =============================================================================
-- PostGIS WGS-84 (SRID 4326) GiST Functional Spatial Indexes (NFR-PE-03)
-- =============================================================================
CREATE INDEX ix_aid_zone_location_gist
    ON aid_zone
    USING GIST (
        ST_SetSRID(
            ST_MakePoint(longitude::double precision, latitude::double precision),
            4326
        )
    );

CREATE INDEX ix_warehouse_location_gist
    ON warehouse
    USING GIST (
        ST_SetSRID(
            ST_MakePoint(longitude::double precision, latitude::double precision),
            4326
        )
    );

CREATE INDEX ix_aid_request_location_gist
    ON aid_request
    USING GIST (
        ST_SetSRID(
            ST_MakePoint(longitude::double precision, latitude::double precision),
            4326
        )
    );

-- =============================================================================
-- PostgreSQL Engine-Level Integrity Triggers & Row-Locking PL/pgSQL Functions
-- Mirrors backend/alembic/versions/0001_initial_aflos_schema.py & integrity.sql
-- =============================================================================

-- 1. Append-only immutability on audit_entry (REQ-FR-404)
CREATE OR REPLACE FUNCTION aflos_prevent_audit_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION
        'audit_entry is append-only; % operation is prohibited (REQ-FR-404)',
        TG_OP
        USING ERRCODE = '42501';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_entry_immutable ON audit_entry;
CREATE TRIGGER trg_audit_entry_immutable
    BEFORE UPDATE OR DELETE ON audit_entry
    FOR EACH ROW
    EXECUTE FUNCTION aflos_prevent_audit_mutation();

-- 2. AidRequest 6-state lifecycle FSM guard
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

-- 3. Shipment / DispatchOrder 7-state status FSM guard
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

-- 4. Pessimistic row-locked warehouse capacity reservation helper (US-10)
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

-- 5. Pessimistic row-locked stock reservation helper (REQ-FR-204)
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
