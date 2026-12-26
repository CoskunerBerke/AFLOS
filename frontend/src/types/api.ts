// Exact TypeScript DTO contracts matching AFLOS FastAPI /api/v1/* schemas

export type AidCategory =
  | 'SEARCH_AND_RESCUE'
  | 'MEDICAL'
  | 'SHELTER'
  | 'WATER'
  | 'FOOD'
  | 'POWER_HEATING'
  | 'HYGIENE';

export type ReviewStatus = 'PENDING_VERIFICATION' | 'VERIFIED' | 'REJECTED';
export type ReviewDecision = 'VERIFIED' | 'REJECTED';

export type LifecycleState =
  | 'PENDING'
  | 'VERIFIED'
  | 'DISPATCHED'
  | 'DELIVERED'
  | 'ARCHIVED'
  | 'REJECTED';

export type PriorityBand = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';

export type ShipmentStatus =
  | 'ASSIGNED'
  | 'CONFIRMED'
  | 'IN_TRANSIT'
  | 'EN_ROUTE'
  | 'DELIVERED'
  | 'CANCELLED'
  | 'NO_SHOW';

export type ProofMethod = 'PLATE_CODE' | 'SIGNED_QR';

export type UserRole =
  | 'ADMIN'
  | 'COORDINATOR'
  | 'WAREHOUSE_STAFF'
  | 'FIELD_STAFF'
  | 'CARRIER'
  | 'REPORTER';

export interface CurrentUser {
  id: string;
  full_name: string;
  email: string | null;
  role: UserRole;
}

export interface TokenRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: CurrentUser;
}

export interface AidRequestLineInput {
  category?: AidCategory;
  item_name: string;
  quantity: number;
  unit: string;
}

export interface AidRequestCreateInput {
  category: AidCategory;
  latitude: number;
  longitude: number;
  affected_people: number;
  has_infants: boolean;
  has_elderly: boolean;
  has_injured: boolean;
  severe_weather: boolean;
  address?: string;
  description?: string;
  contact_phone?: string;
  zone_id?: string;
  items?: AidRequestLineInput[];
}

export interface AidRequestLineOut {
  id: string;
  category: string;
  item_name: string;
  quantity: number;
  unit: string;
}

export interface TriageSummaryOut {
  priority_score: number;
  urgency_score: number;
  priority_band: PriorityBand;
  severity_color: string;
  rationale: string;
  computed_at: string;
}

export interface DuplicateClusterHintOut {
  is_duplicate_cluster: boolean;
  primary_request_id: string;
  distance_meters: number;
  confidence_score: number;
}

export interface AidRequestCreatedReceipt {
  id: string;
  tracking_code: string;
  zone_id: string | null;
  category: AidCategory;
  affected_people: number;
  review_status: ReviewStatus;
  lifecycle_state: LifecycleState;
  triage: TriageSummaryOut;
  duplicate_cluster: DuplicateClusterHintOut | null;
  submitted_at: string;
}

export interface AidRequestDetailOut {
  id: string;
  zone_id: string | null;
  zone_name: string | null;
  category: AidCategory;
  description: string | null;
  affected_people: number;
  has_infants: boolean;
  has_elderly: boolean;
  has_injured: boolean;
  review_status: ReviewStatus;
  lifecycle_state: LifecycleState;
  latitude: number;
  longitude: number;
  has_contact_phone: boolean;
  tracking_code?: string;
  triage: TriageSummaryOut | null;
  items: AidRequestLineOut[];
  submitted_at: string;
}

export interface AidRequestTrackingOut {
  id: string;
  tracking_code: string;
  zone_name: string | null;
  category: AidCategory;
  affected_people: number;
  review_status: ReviewStatus;
  lifecycle_state: LifecycleState;
  approximate_latitude: number;
  approximate_longitude: number;
  priority_band: PriorityBand | null;
  items: AidRequestLineOut[];
  submitted_at: string;
}

export interface AidRequestListOut {
  items: AidRequestDetailOut[];
  page: number;
  page_size: number;
  total: number;
}

export interface AidRequestReviewInput {
  decision: ReviewDecision;
  reason?: string;
  zone_id?: string;
}

export interface GeoJSONPointGeometry {
  type: 'Point';
  coordinates: [number, number]; // [longitude, latitude]
}

export interface GeoJSONFeature {
  type: 'Feature';
  id: string;
  geometry: GeoJSONPointGeometry;
  properties: Record<string, unknown>;
}

export interface MapLayersSummary {
  active_requests_count: number;
  critical_requests_count: number;
  warehouses_count: number;
  active_zones_count: number;
  total_warehouse_capacity_m3: number;
  total_warehouse_used_m3: number;
  overall_warehouse_occupancy_percent: number;
}

export interface MapLayersResponse {
  type: 'FeatureCollection';
  generated_at: string;
  summary: MapLayersSummary;
  features: GeoJSONFeature[];
}

export interface ShipmentItemResponse {
  id: string;
  aid_need_id: string;
  pledged_quantity: number;
  actual_delivered_quantity: number | null;
  reservation_ids: string[];
  item_name?: string;
  unit?: string;
}

export interface DispatchCreateRequest {
  vehicle_id: string;
  target_zone_id: string;
  time_slot_id: string;
  carrier_id?: string;
  source_warehouse_id?: string;
  aid_request_id?: string;
  items?: Array<{
    aid_need_id: string;
    pledged_quantity: number;
    stock_item_id?: string;
  }>;
}

export interface DispatchResponse {
  id: string;
  carrier_id: string;
  vehicle_id: string;
  vehicle_plate: string | null;
  carrier_name: string | null;
  target_zone_id: string;
  target_zone_name: string | null;
  time_slot_id: string;
  source_warehouse_id: string | null;
  source_warehouse_name?: string | null;
  aid_request_id?: string | null;
  status: ShipmentStatus;
  note?: string | null;
  proof_method?: ProofMethod | null;
  proof_hash?: string | null;
  created_at: string;
  updated_at: string;
  items: ShipmentItemResponse[];
}

export interface DispatchListResponse {
  items: DispatchResponse[];
  total: number;
}

export interface MissionStatusUpdateRequest {
  status: ShipmentStatus;
  note?: string;
  delivered_quantities?: Record<string, number>;
  proof_method?: ProofMethod;
  proof_hash?: string;
}

export interface WarehouseCapacityResponse {
  id: string;
  zone_id: string | null;
  zone_name?: string | null;
  name: string;
  tier: string;
  latitude: number;
  longitude: number;
  max_capacity_m3: number;
  used_capacity_m3: number;
  available_capacity_m3: number;
  occupancy_percent: number;
  version: number;
  low_stock_alerts?: string[];
  categories_present?: AidCategory[];
}

export interface WarehouseListResponse {
  items: WarehouseCapacityResponse[];
  total: number;
}

export interface VehicleOption {
  id: string;
  plate: string;
  vehicle_type: string;
  capacity_m3: number;
  carrier_id: string;
  carrier_name: string;
}

export interface VehicleResponse {
  id: string;
  plate: string;
  license_plate: string;
  vehicle_type: string;
  capacity_kg: number | string;
  capacity_m3: number | string;
  carrier_id: string;
  carrier_name: string | null;
  active_mission_id: string | null;
  is_available: boolean;
}

export interface VehicleListResponse {
  items: VehicleResponse[];
  total: number;
}

export interface TimeSlotOption {
  id: string;
  zone_id: string;
  zone_name: string;
  label: string;
  available_slots: number;
  max_vehicles: number;
}

export interface TimeSlotResponse {
  id: string;
  zone_id: string;
  zone_name: string;
  zone_status: string;
  starts_at: string;
  ends_at: string;
  max_vehicles: number;
  assigned_vehicles: number;
  available_slots: number;
  has_capacity: boolean;
  label: string;
  version: number;
}

export interface TimeSlotListResponse {
  items: TimeSlotResponse[];
  total: number;
}

export interface CapacityMutationRequest {
  volume_m3: number;
  reason?: string;
}

export interface CapacityMutationResponse {
  status: string;
  action: string;
  delta_m3: number;
  warehouse: WarehouseCapacityResponse;
  actor_id: string;
  actor_role: string;
}

export type AlertSeverity = 'STOCKOUT' | 'CRITICAL' | 'WARNING';

export interface InventoryAlertItem {
  stock_item_id: string;
  warehouse_id: string;
  warehouse_name: string;
  warehouse_tier: string;
  zone_id: string | null;
  zone_name: string | null;
  category: string;
  item_name: string;
  unit: string;
  on_hand_quantity: number;
  reserved_quantity: number;
  available_quantity: number;
  zone_required_quantity: number | null;
  availability_percent: number;
  demand_coverage_percent: number | null;
  stock_ratio_percent: number;
  threshold_percent: number;
  deficit_quantity: number;
  severity: AlertSeverity;
  message: string;
}

export interface InventoryAlertsResponse {
  generated_at: string;
  threshold_percent: number;
  total_evaluated_items: number;
  critical_alerts_count: number;
  affected_warehouses_count: number;
  items: InventoryAlertItem[];
  total: number;
}

export interface AuditEntryResponse {
  id: string;
  actor_id: string | null;
  actor_name: string | null;
  actor_role: string | null;
  entity_type: string;
  entity_id: string;
  action: string;
  occurred_at: string;
  payload: Record<string, unknown> | null;
}

export interface AuditLogListResponse {
  items: AuditEntryResponse[];
  page: number;
  page_size: number;
  total: number;
  has_more: boolean;
}

export interface AidZoneOption {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
  disaster_type: string;
}

export type ActiveTab =
  | 'home'
  | 'about'
  | 'contact'
  | 'map'
  | 'request'
  | 'coordinator'
  | 'carrier'
  | 'warehouses'
  | 'audit';
