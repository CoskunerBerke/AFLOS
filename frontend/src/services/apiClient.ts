import type {
  AidCategory,
  AidRequestCreateInput,
  AidRequestCreatedReceipt,
  AidRequestDetailOut,
  AidRequestListOut,
  AidRequestReviewInput,
  AidRequestTrackingOut,
  AuditEntryResponse,
  AuditLogListResponse,
  CapacityMutationRequest,
  CapacityMutationResponse,
  CurrentUser,
  DispatchCreateRequest,
  DispatchListResponse,
  DispatchResponse,
  GeoJSONFeature,
  InventoryAlertItem,
  InventoryAlertsResponse,
  MapLayersResponse,
  MissionStatusUpdateRequest,
  TimeSlotListResponse,
  TimeSlotResponse,
  TokenRequest,
  TokenResponse,
  VehicleListResponse,
  VehicleResponse,
  WarehouseCapacityResponse,
  WarehouseListResponse,
} from '../types/api';
import {
  DEMO_PASSWORD,
  INITIAL_SEEDED_AUDIT_LOGS,
  INITIAL_SEEDED_DISPATCHES,
  INITIAL_SEEDED_INVENTORY_ALERTS,
  INITIAL_SEEDED_REQUESTS,
  SEEDED_TIME_SLOTS,
  SEEDED_USERS,
  SEEDED_VEHICLES,
  SEEDED_WAREHOUSES,
  SEEDED_ZONES,
} from '../data/mockSeedData';
import { calculateTriagePreview, getCategoryMeta, priorityToBand } from '../utils/triage';
import {
  canCreateDispatch,
  canMutateWarehouseCapacity,
  canReviewRequests,
  canUpdateMissionStatus,
  canViewAuditLogs,
  validateTcKimlikNo,
} from '../utils/rbac';

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '');

export type BackendConnectionMode = 'live' | 'demo';

export interface CitizenRegisterInput {
  full_name: string;
  tc_kimlik_no: string;
  phone: string;
  email: string;
  password: string;
}

export interface AuditLogQueryParams {
  page?: number;
  page_size?: number;
  action?: string;
  entity_type?: string;
  sort_order?: 'asc' | 'desc';
}

type LiveFetchResult<T> =
  | { ok: true; data: T }
  | { ok: false; networkError: boolean; status?: number; message: string };

function generateLocalId(prefix: string): string {
  return typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID()
    : `${prefix}-${Date.now()}`;
}

function mapSeededVehicles(): VehicleResponse[] {
  return SEEDED_VEHICLES.map((v) => ({
    id: v.id,
    plate: v.plate,
    license_plate: v.plate,
    vehicle_type: v.vehicle_type,
    capacity_kg: Math.round(v.capacity_m3 * 250),
    capacity_m3: v.capacity_m3,
    carrier_id: v.carrier_id,
    carrier_name: v.carrier_name,
    active_mission_id: null,
    is_available: true,
  }));
}

function mapSeededTimeSlots(): TimeSlotResponse[] {
  const baseDate = new Date();
  baseDate.setMinutes(0, 0, 0);
  return SEEDED_TIME_SLOTS.map((s) => {
    const start = new Date(baseDate.getTime() + 60 * 60 * 1000);
    const end = new Date(start.getTime() + 4 * 60 * 60 * 1000);
    return {
      id: s.id,
      zone_id: s.zone_id,
      zone_name: s.zone_name,
      zone_status: 'ACTIVE',
      starts_at: start.toISOString(),
      ends_at: end.toISOString(),
      max_vehicles: s.max_vehicles,
      assigned_vehicles: Math.max(0, s.max_vehicles - s.available_slots),
      available_slots: s.available_slots,
      has_capacity: s.available_slots > 0,
      label: s.label,
      version: 1,
    };
  });
}

class AflosApiClient {
  private token: string | null = null;
  private mode: BackendConnectionMode = 'demo';
  private listeners: Set<(mode: BackendConnectionMode) => void> = new Set();

  private demoUsers: CurrentUser[] = structuredClone(SEEDED_USERS);
  private demoPasswords: Map<string, string> = new Map(
    SEEDED_USERS.filter((u) => u.email).map((u) => [u.email!.toLowerCase(), DEMO_PASSWORD])
  );
  private demoRequests: AidRequestDetailOut[] = structuredClone(INITIAL_SEEDED_REQUESTS);
  private demoDispatches: DispatchResponse[] = structuredClone(INITIAL_SEEDED_DISPATCHES);
  private demoWarehouses: WarehouseCapacityResponse[] = structuredClone(SEEDED_WAREHOUSES);
  private demoAuditLogs: AuditEntryResponse[] = structuredClone(INITIAL_SEEDED_AUDIT_LOGS);
  private demoInventoryAlerts: InventoryAlertItem[] = structuredClone(
    INITIAL_SEEDED_INVENTORY_ALERTS
  );

  constructor() {
    try {
      const savedToken = localStorage.getItem('aflos_access_token');
      if (savedToken) this.token = savedToken;
    } catch {
      // ignore storage errors
    }
  }

  public getMode(): BackendConnectionMode {
    return this.mode;
  }

  public subscribeMode(listener: (mode: BackendConnectionMode) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private setMode(nextMode: BackendConnectionMode): void {
    if (this.mode !== nextMode) {
      this.mode = nextMode;
      this.listeners.forEach((fn) => fn(nextMode));
    }
  }

  public setAccessToken(token: string | null): void {
    this.token = token;
    try {
      if (token) {
        localStorage.setItem('aflos_access_token', token);
      } else {
        localStorage.removeItem('aflos_access_token');
      }
    } catch {
      // ignore
    }
  }

  public getAccessToken(): string | null {
    return this.token;
  }

  public resetDemoState(): void {
    this.demoUsers = structuredClone(SEEDED_USERS);
    this.demoPasswords = new Map(
      SEEDED_USERS.filter((u) => u.email).map((u) => [u.email!.toLowerCase(), DEMO_PASSWORD])
    );
    this.demoRequests = structuredClone(INITIAL_SEEDED_REQUESTS);
    this.demoDispatches = structuredClone(INITIAL_SEEDED_DISPATCHES);
    this.demoWarehouses = structuredClone(SEEDED_WAREHOUSES);
    this.demoAuditLogs = structuredClone(INITIAL_SEEDED_AUDIT_LOGS);
    this.demoInventoryAlerts = structuredClone(INITIAL_SEEDED_INVENTORY_ALERTS);
  }

  private getDemoCurrentUser(): CurrentUser | null {
    if (!this.token || !this.token.startsWith('demo-jwt.')) return null;
    try {
      const parsed = JSON.parse(atob(this.token.replace('demo-jwt.', ''))) as { sub: string };
      return this.demoUsers.find((u) => u.id === parsed.sub) ?? null;
    } catch {
      return null;
    }
  }

  private recordDemoAudit(
    entityType: string,
    entityId: string,
    action: string,
    payload: Record<string, unknown>,
    explicitActor?: CurrentUser | null
  ): void {
    const actor = explicitActor ?? this.getDemoCurrentUser();
    const entry: AuditEntryResponse = {
      id: generateLocalId('audit'),
      actor_id: actor?.id ?? null,
      actor_name: actor?.full_name ?? 'Sistem',
      actor_role: actor?.role ?? null,
      entity_type: entityType,
      entity_id: entityId,
      action,
      occurred_at: new Date().toISOString(),
      payload,
    };
    this.demoAuditLogs = [entry, ...this.demoAuditLogs];
  }

  private buildUrl(path: string): string {
    return `${API_BASE}${path}`;
  }

  private getHeaders(extra?: Record<string, string>): Record<string, string> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...extra,
    };
    if (this.token) {
      headers.Authorization = `Bearer ${this.token}`;
    }
    return headers;
  }

  public async checkHealth(): Promise<BackendConnectionMode> {
    try {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 1500);
      const res = await fetch(this.buildUrl('/api/v1/health'), {
        signal: controller.signal,
      });
      clearTimeout(timeout);
      if (res.ok) {
        this.setMode('live');
        return 'live';
      }
    } catch {
      // Fallback to Demo mode
    }
    this.setMode('demo');
    return 'demo';
  }

  private async extractErrorMessage(res: Response): Promise<{
    message: string;
    isStructured: boolean;
  }> {
    const contentType = res.headers.get('content-type') ?? '';
    let message = `HTTP ${res.status}`;
    let isStructured = false;
    if (!contentType.includes('application/json')) {
      return { message, isStructured };
    }
    try {
      const errJson = await res.json();
      if (typeof errJson?.error?.message === 'string') {
        message = errJson.error.message;
        isStructured = true;
      } else if (typeof errJson?.detail === 'string') {
        message = errJson.detail;
        isStructured = true;
      } else if (Array.isArray(errJson?.detail) && errJson.detail[0]?.msg) {
        message = String(errJson.detail[0].msg);
        isStructured = true;
      }
    } catch {
      // ignore non-JSON body
    }
    return { message, isStructured };
  }

  private async tryLiveFetch<T>(path: string, init?: RequestInit): Promise<LiveFetchResult<T>> {
    try {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 2500);
      const res = await fetch(this.buildUrl(path), {
        ...init,
        headers: this.getHeaders(init?.headers as Record<string, string> | undefined),
        signal: controller.signal,
      });
      clearTimeout(timeout);

      if (!res.ok) {
        const { message, isStructured } = await this.extractErrorMessage(res);
        if (res.status >= 500 && !isStructured) {
          this.setMode('demo');
          return { ok: false, networkError: true, status: res.status, message: 'Sunucu çevrimdışı' };
        }
        return { ok: false, networkError: false, status: res.status, message };
      }

      const data = (await res.json()) as T;
      this.setMode('live');
      return { ok: true, data };
    } catch {
      this.setMode('demo');
      return { ok: false, networkError: true, message: 'Sunucu çevrimdışı' };
    }
  }

  public async login(payload: TokenRequest): Promise<TokenResponse> {
    const live = await this.tryLiveFetch<TokenResponse>('/api/v1/auth/token', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (live.ok) {
      this.setAccessToken(live.data.access_token);
      return live.data;
    }
    if (!live.networkError) {
      throw new Error(live.message);
    }

    const emailKey = payload.email.trim().toLowerCase();
    const user = this.demoUsers.find((u) => u.email?.toLowerCase() === emailKey);
    const expectedPw = this.demoPasswords.get(emailKey);
    if (!user || !expectedPw || payload.password !== expectedPw) {
      throw new Error('E-posta veya parola hatalı. Lütfen bilgilerinizi kontrol edin.');
    }

    const demoToken = `demo-jwt.${btoa(
      JSON.stringify({ sub: user.id, role: user.role, email: user.email })
    )}`;
    this.setAccessToken(demoToken);
    return {
      access_token: demoToken,
      token_type: 'bearer',
      expires_in: 86400,
      user,
    };
  }

  public async registerCitizen(payload: CitizenRegisterInput): Promise<TokenResponse> {
    if (!validateTcKimlikNo(payload.tc_kimlik_no)) {
      throw new Error(
        'Geçersiz T.C. Kimlik Numarası formatı. 11 haneli doğrulama kuralına uygun bir numara giriniz.'
      );
    }
    if (payload.password.trim().length < 6) {
      throw new Error('Parola en az 6 karakter olmalıdır.');
    }

    const live = await this.tryLiveFetch<TokenResponse>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify({
        full_name: payload.full_name.trim(),
        tc_kimlik_no: payload.tc_kimlik_no.trim(),
        phone: payload.phone.trim() || undefined,
        email: payload.email.trim().toLowerCase(),
        password: payload.password,
      }),
    });
    if (live.ok) {
      this.setAccessToken(live.data.access_token);
      return live.data;
    }
    if (!live.networkError && live.status !== 404) {
      throw new Error(live.message);
    }

    const emailKey = payload.email.trim().toLowerCase();
    const existing = this.demoUsers.find((u) => u.email?.toLowerCase() === emailKey);
    if (existing) {
      throw new Error('Bu e-posta adresi ile kayıtlı bir hesap zaten mevcut.');
    }

    const newUser: CurrentUser = {
      id: generateLocalId('citizen'),
      full_name: payload.full_name.trim(),
      email: emailKey,
      role: 'REPORTER',
    };
    this.demoUsers = [...this.demoUsers, newUser];
    this.demoPasswords.set(emailKey, payload.password);
    this.recordDemoAudit(
      'UserAccount',
      newUser.id,
      'CITIZEN_REGISTERED',
      { role: 'REPORTER', tc_algorithm_verified: true },
      newUser
    );

    const demoToken = `demo-jwt.${btoa(
      JSON.stringify({ sub: newUser.id, role: newUser.role, email: newUser.email })
    )}`;
    this.setAccessToken(demoToken);
    return {
      access_token: demoToken,
      token_type: 'bearer',
      expires_in: 86400,
      user: newUser,
    };
  }

  public async getCurrentUser(): Promise<CurrentUser | null> {
    if (!this.token) return null;
    const live = await this.tryLiveFetch<CurrentUser>('/api/v1/auth/me');
    if (live.ok) return live.data;
    if (!live.networkError) return null;

    return this.getDemoCurrentUser();
  }

  public async submitAidRequest(
    payload: AidRequestCreateInput
  ): Promise<AidRequestCreatedReceipt> {
    const live = await this.tryLiveFetch<AidRequestCreatedReceipt>('/api/v1/requests', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (live.ok) return live.data;
    if (!live.networkError) {
      throw new Error(live.message);
    }

    const id = generateLocalId('req');
    const randomHex = Math.random().toString(16).slice(2, 10).toUpperCase();
    const tracking_code = `AFLOS-TRK-${randomHex}`;
    const triage = calculateTriagePreview({
      category: payload.category,
      affected_people: payload.affected_people,
      has_infants: payload.has_infants,
      has_elderly: payload.has_elderly,
      has_injured: payload.has_injured,
      severe_weather: payload.severe_weather,
    });

    const nearestZone = this.findNearestSeedZone(payload.latitude, payload.longitude);
    const duplicate_cluster = this.detectDemoDuplicate(payload);

    const meta = getCategoryMeta(payload.category);
    const items =
      payload.items && payload.items.length > 0
        ? payload.items.map((line, i) => ({
            id: `${id}-line-${i}`,
            category: line.category ?? payload.category,
            item_name: line.item_name,
            quantity: line.quantity,
            unit: line.unit,
          }))
        : [
            {
              id: `${id}-line-0`,
              category: payload.category,
              item_name: meta.defaultItem,
              quantity: Math.max(1, Math.ceil(payload.affected_people / 2)),
              unit: meta.defaultUnit,
            },
          ];

    const submitted_at = new Date().toISOString();
    const combinedDesc =
      payload.address && payload.description
        ? `${payload.address} — ${payload.description}`
        : payload.address || payload.description || null;

    const createdDetail: AidRequestDetailOut = {
      id,
      tracking_code,
      zone_id: payload.zone_id ?? nearestZone.id,
      zone_name: nearestZone.name,
      category: payload.category,
      description: combinedDesc,
      affected_people: payload.affected_people,
      has_infants: payload.has_infants,
      has_elderly: payload.has_elderly,
      has_injured: payload.has_injured,
      review_status: 'PENDING_VERIFICATION',
      lifecycle_state: 'PENDING',
      latitude: payload.latitude,
      longitude: payload.longitude,
      has_contact_phone: Boolean(payload.contact_phone),
      triage,
      items,
      submitted_at,
    };

    this.demoRequests = [createdDetail, ...this.demoRequests];
    this.recordDemoAudit('AidRequest', id, 'REQUEST_CREATED', {
      tracking_code,
      category: payload.category,
      affected_people: payload.affected_people,
    });

    return {
      id,
      tracking_code,
      zone_id: createdDetail.zone_id,
      category: payload.category,
      affected_people: payload.affected_people,
      review_status: 'PENDING_VERIFICATION',
      lifecycle_state: 'PENDING',
      triage,
      duplicate_cluster,
      submitted_at,
    };
  }

  private findNearestSeedZone(latitude: number, longitude: number) {
    let nearestZone = SEEDED_ZONES[0];
    let minDist = Infinity;
    for (const z of SEEDED_ZONES) {
      const dist = Math.hypot(z.latitude - latitude, z.longitude - longitude);
      if (dist < minDist) {
        minDist = dist;
        nearestZone = z;
      }
    }
    return nearestZone;
  }

  private detectDemoDuplicate(
    payload: AidRequestCreateInput
  ): AidRequestCreatedReceipt['duplicate_cluster'] {
    for (const existing of this.demoRequests) {
      const dLat = (existing.latitude - payload.latitude) * 111320;
      const dLng =
        (existing.longitude - payload.longitude) *
        111320 *
        Math.cos((payload.latitude * Math.PI) / 180);
      const distMeters = Math.hypot(dLat, dLng);
      if (distMeters <= 50 && existing.category === payload.category) {
        return {
          is_duplicate_cluster: true,
          primary_request_id: existing.id,
          distance_meters: Math.round(distMeters * 10) / 10,
          confidence_score: 0.92,
        };
      }
    }
    return null;
  }

  public async trackRequest(trackingCode: string): Promise<AidRequestTrackingOut> {
    const cleaned = trackingCode.trim().toUpperCase();
    const live = await this.tryLiveFetch<AidRequestTrackingOut>(
      `/api/v1/requests/track/${encodeURIComponent(cleaned)}`
    );
    if (live.ok) return live.data;
    if (!live.networkError) {
      throw new Error(live.message);
    }

    const found = this.demoRequests.find((r) => r.tracking_code?.toUpperCase() === cleaned);
    if (!found) {
      throw new Error(`'${cleaned}' takip koduna ait talep bulunamadı.`);
    }

    return {
      id: found.id,
      tracking_code: found.tracking_code ?? cleaned,
      zone_name: found.zone_name,
      category: found.category,
      affected_people: found.affected_people,
      review_status: found.review_status,
      lifecycle_state: found.lifecycle_state,
      approximate_latitude: Math.round(found.latitude * 200) / 200,
      approximate_longitude: Math.round(found.longitude * 200) / 200,
      priority_band: found.triage?.priority_band ?? null,
      items: found.items,
      submitted_at: found.submitted_at,
    };
  }

  public async listAidRequests(params?: {
    category?: AidCategory | '';
    review_status?: string;
    lifecycle_state?: string;
  }): Promise<AidRequestListOut> {
    const qs = new URLSearchParams();
    if (params?.category) qs.set('category', params.category);
    if (params?.review_status) qs.set('review_status', params.review_status);
    if (params?.lifecycle_state) qs.set('lifecycle_state', params.lifecycle_state);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';

    const live = await this.tryLiveFetch<AidRequestListOut>(`/api/v1/requests${suffix}`);
    if (live.ok) return live.data;

    let items = [...this.demoRequests];
    if (params?.category) items = items.filter((r) => r.category === params.category);
    if (params?.review_status) items = items.filter((r) => r.review_status === params.review_status);
    if (params?.lifecycle_state) {
      items = items.filter((r) => r.lifecycle_state === params.lifecycle_state);
    }

    const sorted = [...items].sort(
      (a, b) => (b.triage?.priority_score ?? 0) - (a.triage?.priority_score ?? 0)
    );

    return { items: sorted, page: 1, page_size: 50, total: sorted.length };
  }

  public async reviewAidRequest(
    requestId: string,
    payload: AidRequestReviewInput
  ): Promise<AidRequestDetailOut> {
    const live = await this.tryLiveFetch<AidRequestDetailOut>(
      `/api/v1/requests/${requestId}/review`,
      {
        method: 'PATCH',
        body: JSON.stringify(payload),
      }
    );
    if (live.ok) return live.data;
    if (!live.networkError) {
      throw new Error(live.message);
    }

    const actor = this.getDemoCurrentUser();
    if (actor && !canReviewRequests(actor.role)) {
      throw new Error('Bu işlem için Kriz Koordinatörü yetkisi gereklidir.');
    }

    const idx = this.demoRequests.findIndex((r) => r.id === requestId);
    if (idx === -1) throw new Error('Talep bulunamadı.');
    const updated: AidRequestDetailOut = {
      ...this.demoRequests[idx],
      review_status: payload.decision,
      lifecycle_state: payload.decision === 'VERIFIED' ? 'VERIFIED' : 'REJECTED',
    };
    this.demoRequests[idx] = updated;
    this.recordDemoAudit('AidRequest', requestId, 'REQUEST_REVIEWED', {
      decision: payload.decision,
      tracking_code: updated.tracking_code,
    });
    return updated;
  }

  public async getMapLayers(params?: {
    layers?: string;
    category?: AidCategory | '';
    min_priority?: number;
    privacy_blur?: boolean;
  }): Promise<MapLayersResponse> {
    const qs = new URLSearchParams();
    qs.set('layers', params?.layers ?? 'requests,warehouses,zones');
    if (params?.category) qs.set('category', params.category);
    if (params?.min_priority && params.min_priority > 0) {
      qs.set('min_priority', String(params.min_priority));
    }
    if (params?.privacy_blur) qs.set('privacy_blur', 'true');

    const live = await this.tryLiveFetch<MapLayersResponse>(`/api/v1/map/layers?${qs.toString()}`);
    if (live.ok) return live.data;

    return this.buildDemoMapLayers(params);
  }

  private buildDemoMapLayers(params?: {
    layers?: string;
    category?: AidCategory | '';
    min_priority?: number;
    privacy_blur?: boolean;
  }): MapLayersResponse {
    const selectedLayers = new Set((params?.layers ?? 'requests,warehouses,zones').split(','));
    const features: GeoJSONFeature[] = [];

    let activeReqs = this.demoRequests.filter((r) =>
      ['PENDING', 'VERIFIED', 'DISPATCHED'].includes(r.lifecycle_state)
    );
    if (params?.category) activeReqs = activeReqs.filter((r) => r.category === params.category);
    if (params?.min_priority) {
      activeReqs = activeReqs.filter(
        (r) => (r.triage?.priority_score ?? 0) >= (params.min_priority ?? 0)
      );
    }

    let criticalCount = 0;
    for (const req of activeReqs) {
      const pScore = req.triage?.priority_score ?? 50;
      const bandInfo = priorityToBand(pScore);
      if (bandInfo.band === 'CRITICAL') criticalCount += 1;

      if (selectedLayers.has('requests')) {
        const lat = params?.privacy_blur ? Math.round(req.latitude * 200) / 200 : req.latitude;
        const lng = params?.privacy_blur ? Math.round(req.longitude * 200) / 200 : req.longitude;
        features.push({
          type: 'Feature',
          id: `aid_request:${req.id}`,
          geometry: { type: 'Point', coordinates: [lng, lat] },
          properties: {
            layer_type: 'aid_request',
            request_id: req.id,
            tracking_code: req.tracking_code,
            zone_id: req.zone_id,
            zone_name: req.zone_name,
            category: req.category,
            description: req.description,
            affected_people: req.affected_people,
            has_infants: req.has_infants,
            has_elderly: req.has_elderly,
            has_injured: req.has_injured,
            lifecycle_state: req.lifecycle_state,
            review_status: req.review_status,
            priority_score: pScore,
            urgency_score: req.triage?.urgency_score ?? pScore / 10,
            priority_band: bandInfo.band,
            marker_color: bandInfo.color,
            marker_hex: bandInfo.hex,
            submitted_at: req.submitted_at,
          },
        });
      }
    }

    let whRows = [...this.demoWarehouses];
    if (params?.category) {
      whRows = whRows.filter((w) => w.categories_present?.includes(params.category as AidCategory));
    }

    const totalCap = whRows.reduce((s, w) => s + w.max_capacity_m3, 0);
    const totalUsed = whRows.reduce((s, w) => s + w.used_capacity_m3, 0);

    if (selectedLayers.has('warehouses')) {
      for (const wh of whRows) {
        features.push({
          type: 'Feature',
          id: `warehouse:${wh.id}`,
          geometry: { type: 'Point', coordinates: [wh.longitude, wh.latitude] },
          properties: {
            layer_type: 'warehouse',
            warehouse_id: wh.id,
            zone_id: wh.zone_id,
            name: wh.name,
            tier: wh.tier,
            max_capacity_m3: wh.max_capacity_m3,
            used_capacity_m3: wh.used_capacity_m3,
            available_capacity_m3: wh.available_capacity_m3,
            occupancy_percent: wh.occupancy_percent,
            low_stock_count: wh.low_stock_alerts?.length ?? 0,
          },
        });
      }
    }

    if (selectedLayers.has('zones')) {
      for (const z of SEEDED_ZONES) {
        features.push({
          type: 'Feature',
          id: `aid_zone:${z.id}`,
          geometry: { type: 'Point', coordinates: [z.longitude, z.latitude] },
          properties: {
            layer_type: 'aid_zone',
            zone_id: z.id,
            name: z.name,
            disaster_type: z.disaster_type,
          },
        });
      }
    }

    return {
      type: 'FeatureCollection',
      generated_at: new Date().toISOString(),
      summary: {
        active_requests_count: activeReqs.length,
        critical_requests_count: criticalCount,
        warehouses_count: whRows.length,
        active_zones_count: SEEDED_ZONES.length,
        total_warehouse_capacity_m3: totalCap,
        total_warehouse_used_m3: totalUsed,
        overall_warehouse_occupancy_percent:
          totalCap > 0 ? Math.round((totalUsed / totalCap) * 1000) / 10 : 0,
      },
      features,
    };
  }

  public async listDispatches(statusFilter?: string): Promise<DispatchListResponse> {
    const suffix = statusFilter ? `?mission_status=${encodeURIComponent(statusFilter)}` : '';
    const live = await this.tryLiveFetch<DispatchListResponse>(`/api/v1/dispatch${suffix}`);
    if (live.ok) return live.data;

    const actor = this.getDemoCurrentUser();
    let items = [...this.demoDispatches];
    if (actor && actor.role === 'CARRIER') {
      items = items.filter((d) => d.carrier_id === actor.id);
    }
    if (statusFilter) items = items.filter((d) => d.status === statusFilter);
    return { items, total: items.length };
  }

  public async createDispatch(payload: DispatchCreateRequest): Promise<DispatchResponse> {
    const live = await this.tryLiveFetch<DispatchResponse>('/api/v1/dispatch', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (live.ok) return live.data;
    if (!live.networkError) {
      throw new Error(live.message);
    }

    const actor = this.getDemoCurrentUser();
    if (actor && !canCreateDispatch(actor.role)) {
      throw new Error('Sevk emri oluşturmak için Kriz Koordinatörü yetkisi gereklidir.');
    }

    const vehicle = SEEDED_VEHICLES.find((v) => v.id === payload.vehicle_id) ?? SEEDED_VEHICLES[0];
    const zone = SEEDED_ZONES.find((z) => z.id === payload.target_zone_id) ?? SEEDED_ZONES[0];
    const warehouse = this.demoWarehouses.find((w) => w.id === payload.source_warehouse_id);
    const linkedReq = this.demoRequests.find((r) => r.id === payload.aid_request_id);

    const now = new Date().toISOString();
    const newDispatch: DispatchResponse = {
      id: generateLocalId('dsp'),
      carrier_id: payload.carrier_id ?? vehicle.carrier_id,
      vehicle_id: vehicle.id,
      vehicle_plate: vehicle.plate,
      carrier_name: vehicle.carrier_name,
      target_zone_id: zone.id,
      target_zone_name: zone.name,
      time_slot_id: payload.time_slot_id,
      source_warehouse_id: warehouse?.id ?? null,
      source_warehouse_name: warehouse?.name ?? 'Hatay Antakya Saha Deposu',
      aid_request_id: payload.aid_request_id ?? null,
      status: 'ASSIGNED',
      note: linkedReq
        ? `Talep ${linkedReq.tracking_code ?? linkedReq.id.slice(0, 8)} için oluşturulan öncelikli sevk emri.`
        : 'Koordinatör tarafından oluşturulan sevk emri.',
      created_at: now,
      updated_at: now,
      items: linkedReq
        ? linkedReq.items.map((it) => ({
            id: generateLocalId('shp'),
            aid_need_id: it.id,
            pledged_quantity: it.quantity,
            actual_delivered_quantity: null,
            reservation_ids: [generateLocalId('res')],
            item_name: it.item_name,
            unit: it.unit,
          }))
        : [],
    };

    this.demoDispatches = [newDispatch, ...this.demoDispatches];
    if (linkedReq) {
      linkedReq.lifecycle_state = 'DISPATCHED';
      linkedReq.review_status = 'VERIFIED';
    }
    this.recordDemoAudit('DispatchMission', newDispatch.id, 'DISPATCH_CREATED', {
      vehicle_plate: vehicle.plate,
      target_zone: zone.name,
    });

    return newDispatch;
  }

  public async updateMissionStatus(
    missionId: string,
    payload: MissionStatusUpdateRequest
  ): Promise<DispatchResponse> {
    const live = await this.tryLiveFetch<DispatchResponse>(
      `/api/v1/missions/${missionId}/status`,
      {
        method: 'PATCH',
        body: JSON.stringify(payload),
      }
    );
    if (live.ok) return live.data;
    if (!live.networkError) {
      throw new Error(live.message);
    }

    const actor = this.getDemoCurrentUser();
    if (actor && !canUpdateMissionStatus(actor.role)) {
      throw new Error('Görev durumu güncellemek için yetkiniz bulunmamaktadır.');
    }

    const idx = this.demoDispatches.findIndex((d) => d.id === missionId);
    if (idx === -1) throw new Error('Sevk görevi bulunamadı.');
    const existing = this.demoDispatches[idx];

    if (actor && actor.role === 'CARRIER' && existing.carrier_id !== actor.id) {
      throw new Error('Yalnızca kendinize atanan sevkiyat görevlerini güncelleyebilirsiniz.');
    }

    const updated: DispatchResponse = {
      ...existing,
      status: payload.status,
      note: payload.note ?? existing.note,
      proof_method: payload.proof_method ?? existing.proof_method,
      proof_hash: payload.proof_hash ?? existing.proof_hash,
      updated_at: new Date().toISOString(),
      items: existing.items.map((it) => ({
        ...it,
        actual_delivered_quantity:
          payload.status === 'DELIVERED' ? it.pledged_quantity : it.actual_delivered_quantity,
      })),
    };
    this.demoDispatches[idx] = updated;

    if (payload.status === 'DELIVERED' && existing.aid_request_id) {
      const req = this.demoRequests.find((r) => r.id === existing.aid_request_id);
      if (req) req.lifecycle_state = 'DELIVERED';
    }
    this.recordDemoAudit('DispatchMission', missionId, 'MISSION_STATUS_UPDATED', {
      status: payload.status,
      proof_method: payload.proof_method,
    });

    return updated;
  }

  public async listWarehouses(): Promise<WarehouseListResponse> {
    const live = await this.tryLiveFetch<WarehouseListResponse>('/api/v1/warehouses');
    if (live.ok) return live.data;

    return {
      items: this.demoWarehouses,
      total: this.demoWarehouses.length,
    };
  }

  public async reserveWarehouseCapacity(
    warehouseId: string,
    payload: CapacityMutationRequest
  ): Promise<CapacityMutationResponse> {
    const body = {
      volume_m3: Number(payload.volume_m3),
      reason: payload.reason?.trim() || 'Kargo Kabulü',
    };
    const live = await this.tryLiveFetch<CapacityMutationResponse>(
      `/api/v1/warehouses/${warehouseId}/capacity/reserve`,
      {
        method: 'POST',
        body: JSON.stringify(body),
      }
    );
    if (live.ok) return live.data;
    if (!live.networkError) {
      throw new Error(live.message);
    }

    return this.mutateDemoWarehouseCapacity(warehouseId, body.volume_m3, body.reason, 'RESERVE');
  }

  public async releaseWarehouseCapacity(
    warehouseId: string,
    payload: CapacityMutationRequest
  ): Promise<CapacityMutationResponse> {
    const body = {
      volume_m3: Number(payload.volume_m3),
      reason: payload.reason?.trim() || 'Sevkiyat Çıkışı',
    };
    const live = await this.tryLiveFetch<CapacityMutationResponse>(
      `/api/v1/warehouses/${warehouseId}/capacity/release`,
      {
        method: 'POST',
        body: JSON.stringify(body),
      }
    );
    if (live.ok) return live.data;
    if (!live.networkError) {
      throw new Error(live.message);
    }

    return this.mutateDemoWarehouseCapacity(warehouseId, body.volume_m3, body.reason, 'RELEASE');
  }

  private mutateDemoWarehouseCapacity(
    warehouseId: string,
    volumeM3: number,
    reason: string,
    action: 'RESERVE' | 'RELEASE'
  ): CapacityMutationResponse {
    const actor = this.getDemoCurrentUser();
    if (actor && !canMutateWarehouseCapacity(actor.role)) {
      throw new Error('Depo kapasitesi güncelleme yetkiniz bulunmamaktadır.');
    }
    if (!Number.isFinite(volumeM3) || volumeM3 <= 0) {
      throw new Error('Hacim miktarı sıfırdan büyük olmalıdır.');
    }

    const idx = this.demoWarehouses.findIndex((w) => w.id === warehouseId);
    if (idx === -1) throw new Error('Depo bulunamadı.');

    const wh = this.demoWarehouses[idx];
    const nextUsed =
      action === 'RESERVE'
        ? Math.round((wh.used_capacity_m3 + volumeM3) * 100) / 100
        : Math.round((wh.used_capacity_m3 - volumeM3) * 100) / 100;

    if (action === 'RESERVE' && nextUsed > wh.max_capacity_m3) {
      throw new Error(
        `Depo kapasitesi aşıldı. Maksimum boş alan ${wh.available_capacity_m3} m³.`
      );
    }
    if (action === 'RELEASE' && nextUsed < 0) {
      throw new Error(
        `Serbest bırakılacak hacim kullanılan miktardan fazla olamaz · mevcut ${wh.used_capacity_m3} m³.`
      );
    }

    const nextAvailable = Math.round((wh.max_capacity_m3 - nextUsed) * 100) / 100;
    const nextPercent =
      wh.max_capacity_m3 > 0 ? Math.round((nextUsed / wh.max_capacity_m3) * 1000) / 10 : 0;

    const updated: WarehouseCapacityResponse = {
      ...wh,
      used_capacity_m3: nextUsed,
      available_capacity_m3: nextAvailable,
      occupancy_percent: nextPercent,
      version: wh.version + 1,
    };
    this.demoWarehouses[idx] = updated;

    this.recordDemoAudit(
      'Warehouse',
      wh.id,
      action === 'RESERVE' ? 'CAPACITY_RESERVED' : 'CAPACITY_RELEASED',
      { warehouse: wh.name, delta_m3: volumeM3, reason }
    );

    return {
      status: 'APPROVED',
      action,
      delta_m3: action === 'RESERVE' ? volumeM3 : -volumeM3,
      warehouse: updated,
      actor_id: actor?.id ?? SEEDED_USERS[3].id,
      actor_role: actor?.role ?? 'WAREHOUSE_STAFF',
    };
  }

  public async listVehicles(params?: {
    available_only?: boolean;
    vehicle_type?: string;
  }): Promise<VehicleListResponse> {
    const qs = new URLSearchParams();
    if (params?.available_only) qs.set('available_only', 'true');
    if (params?.vehicle_type) qs.set('vehicle_type', params.vehicle_type);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';

    const live = await this.tryLiveFetch<VehicleListResponse>(`/api/v1/vehicles${suffix}`);
    if (live.ok) return live.data;

    let items = mapSeededVehicles();
    if (params?.vehicle_type) {
      items = items.filter((v) => v.vehicle_type === params.vehicle_type);
    }
    return { items, total: items.length };
  }

  public async listTimeSlots(params?: {
    zone_id?: string;
    available_only?: boolean;
  }): Promise<TimeSlotListResponse> {
    const qs = new URLSearchParams();
    if (params?.zone_id) qs.set('zone_id', params.zone_id);
    if (params?.available_only) qs.set('available_only', 'true');
    const suffix = qs.toString() ? `?${qs.toString()}` : '';

    const live = await this.tryLiveFetch<TimeSlotListResponse>(`/api/v1/time-slots${suffix}`);
    if (live.ok) return live.data;

    let items = mapSeededTimeSlots();
    if (params?.zone_id) {
      items = items.filter((s) => s.zone_id === params.zone_id);
    }
    if (params?.available_only) {
      items = items.filter((s) => s.has_capacity);
    }
    return { items, total: items.length };
  }

  public async listInventoryAlerts(params?: {
    warehouse_id?: string;
    zone_id?: string;
    category?: AidCategory | '';
  }): Promise<InventoryAlertsResponse> {
    const qs = new URLSearchParams();
    if (params?.warehouse_id) qs.set('warehouse_id', params.warehouse_id);
    if (params?.zone_id) qs.set('zone_id', params.zone_id);
    if (params?.category) qs.set('category', params.category);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';

    const live = await this.tryLiveFetch<InventoryAlertsResponse>(
      `/api/v1/inventory/alerts${suffix}`
    );
    if (live.ok) return live.data;

    let items = [...this.demoInventoryAlerts];
    if (params?.warehouse_id) {
      items = items.filter((i) => i.warehouse_id === params.warehouse_id);
    }
    if (params?.zone_id) {
      items = items.filter((i) => i.zone_id === params.zone_id);
    }
    if (params?.category) {
      items = items.filter((i) => i.category === params.category);
    }

    const warehouseIds = new Set(items.map((i) => i.warehouse_id));
    return {
      generated_at: new Date().toISOString(),
      threshold_percent: 20.0,
      total_evaluated_items: 18,
      critical_alerts_count: items.filter((i) => i.severity !== 'WARNING').length,
      affected_warehouses_count: warehouseIds.size,
      items,
      total: items.length,
    };
  }

  public async listAuditLogs(params?: AuditLogQueryParams): Promise<AuditLogListResponse> {
    const page = Math.max(1, params?.page ?? 1);
    const pageSize = Math.min(100, Math.max(1, params?.page_size ?? 20));
    const sortOrder = params?.sort_order ?? 'desc';

    const qs = new URLSearchParams();
    qs.set('page', String(page));
    qs.set('page_size', String(pageSize));
    qs.set('sort_order', sortOrder);
    if (params?.action) qs.set('action', params.action);
    if (params?.entity_type) qs.set('entity_type', params.entity_type);

    const live = await this.tryLiveFetch<AuditLogListResponse>(
      `/api/v1/admin/audit-logs?${qs.toString()}`
    );
    if (live.ok) return live.data;
    if (!live.networkError) {
      throw new Error(live.message);
    }

    const actor = this.getDemoCurrentUser();
    if (actor && !canViewAuditLogs(actor.role)) {
      throw new Error('Denetim kayıtlarını görüntülemek için Sistem Yöneticisi yetkisi gereklidir.');
    }

    let items = [...this.demoAuditLogs];
    if (params?.action) {
      items = items.filter((e) => e.action === params.action);
    }
    if (params?.entity_type) {
      items = items.filter((e) => e.entity_type === params.entity_type);
    }
    items.sort((a, b) => {
      const diff = new Date(a.occurred_at).getTime() - new Date(b.occurred_at).getTime();
      return sortOrder === 'asc' ? diff : -diff;
    });

    const total = items.length;
    const startIdx = (page - 1) * pageSize;
    const paged = items.slice(startIdx, startIdx + pageSize);

    return {
      items: paged,
      page,
      page_size: pageSize,
      total,
      has_more: startIdx + pageSize < total,
    };
  }
}

export const apiClient = new AflosApiClient();
