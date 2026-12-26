import { beforeEach, describe, expect, it, vi } from 'vitest';
import { apiClient } from '../services/apiClient';
import {
  DEMO_PASSWORD,
  SEEDED_TIME_SLOTS,
  SEEDED_VEHICLES,
  SEEDED_WAREHOUSES,
  SEEDED_ZONES,
} from '../data/mockSeedData';

describe('AflosApiClient end-to-end Sprint 3 & Sprint 4 flows', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new TypeError('Network offline in test environment'))
    );
    apiClient.resetDemoState();
    apiClient.setAccessToken(null);
  });

  it('authenticates seeded coordinator and rejects invalid passwords', async () => {
    const tokenRes = await apiClient.login({
      email: 'coordinator@aflos.org',
      password: DEMO_PASSWORD,
    });
    expect(tokenRes.user.role).toBe('COORDINATOR');
    expect(tokenRes.access_token).toContain('demo-jwt.');

    await expect(
      apiClient.login({ email: 'coordinator@aflos.org', password: 'wrong-password' })
    ).rejects.toThrow();
  });

  it('registers a citizen with valid T.C. Kimlik No and blocks invalid TC or duplicate email', async () => {
    await expect(
      apiClient.registerCitizen({
        full_name: 'Hatalı Vatandaş',
        tc_kimlik_no: '10000000147',
        phone: '+905551112233',
        email: 'badtc@aflos.org',
        password: 'password123',
      })
    ).rejects.toThrow();

    await expect(
      apiClient.registerCitizen({
        full_name: 'Kısa Parola',
        tc_kimlik_no: '10000000146',
        phone: '+905551112233',
        email: 'shortpw@aflos.org',
        password: '123',
      })
    ).rejects.toThrow();

    const registered = await apiClient.registerCitizen({
      full_name: 'Yeni Vatandaş',
      tc_kimlik_no: '10000000146',
      phone: '+905551112233',
      email: 'yeni.vatandas@aflos.org',
      password: 'password123',
    });
    expect(registered.user.role).toBe('REPORTER');
    expect(registered.user.email).toBe('yeni.vatandas@aflos.org');

    await expect(
      apiClient.registerCitizen({
        full_name: 'Aynı Eposta',
        tc_kimlik_no: '10000000146',
        phone: '+905551112233',
        email: 'yeni.vatandas@aflos.org',
        password: 'password123',
      })
    ).rejects.toThrow();
  });

  it('submits a citizen aid request, generates tracking code, and supports lookup', async () => {
    const receipt = await apiClient.submitAidRequest({
      category: 'MEDICAL',
      latitude: 36.2501,
      longitude: 36.1901,
      affected_people: 6,
      has_infants: true,
      has_elderly: false,
      has_injured: true,
      severe_weather: false,
      address: 'Antakya Test Mah.',
    });

    expect(receipt.tracking_code).toMatch(/^AFLOS-TRK-/);
    expect(receipt.triage.priority_band).toBe('CRITICAL');
    expect(receipt.lifecycle_state).toBe('PENDING');

    const tracked = await apiClient.trackRequest(receipt.tracking_code);
    expect(tracked.tracking_code).toBe(receipt.tracking_code);
    expect(tracked.category).toBe('MEDICAL');
  });

  it('detects 50m duplicate clustering when submitting near an existing request', async () => {
    const dup = await apiClient.submitAidRequest({
      category: 'MEDICAL',
      latitude: 36.19851,
      longitude: 36.16481,
      affected_people: 3,
      has_infants: false,
      has_elderly: false,
      has_injured: true,
      severe_weather: false,
    });
    expect(dup.duplicate_cluster?.is_duplicate_cluster).toBe(true);
    expect(dup.duplicate_cluster!.distance_meters).toBeLessThanOrEqual(50);
  });

  it('returns triage-ordered requests and supports coordinator review + dispatch + delivery', async () => {
    const list = await apiClient.listAidRequests();
    expect(list.items.length).toBeGreaterThan(0);
    for (let i = 1; i < list.items.length; i += 1) {
      expect(list.items[i - 1].triage!.priority_score).toBeGreaterThanOrEqual(
        list.items[i].triage!.priority_score
      );
    }

    const pendingReq = list.items.find((r) => r.review_status === 'PENDING_VERIFICATION')!;
    const reviewed = await apiClient.reviewAidRequest(pendingReq.id, { decision: 'VERIFIED' });
    expect(reviewed.lifecycle_state).toBe('VERIFIED');

    const dispatch = await apiClient.createDispatch({
      vehicle_id: SEEDED_VEHICLES[0].id,
      target_zone_id: pendingReq.zone_id ?? SEEDED_ZONES[0].id,
      time_slot_id: SEEDED_TIME_SLOTS[0].id,
      aid_request_id: pendingReq.id,
    });
    expect(dispatch.status).toBe('ASSIGNED');

    const enRoute = await apiClient.updateMissionStatus(dispatch.id, { status: 'EN_ROUTE' });
    expect(enRoute.status).toBe('EN_ROUTE');

    const delivered = await apiClient.updateMissionStatus(dispatch.id, {
      status: 'DELIVERED',
      proof_method: 'PLATE_CODE',
      proof_hash: '31KAA84-OK',
    });
    expect(delivered.status).toBe('DELIVERED');
    expect(delivered.proof_hash).toBe('31KAA84-OK');
  });

  it('builds Leaflet GeoJSON layers with filters and returns warehouses, vehicles, time-slots & inventory alerts', async () => {
    const geo = await apiClient.getMapLayers({
      layers: 'requests,warehouses,zones',
      min_priority: 75,
      privacy_blur: true,
    });
    expect(geo.type).toBe('FeatureCollection');
    expect(geo.summary.warehouses_count).toBe(5);
    const reqFeatures = geo.features.filter((f) => f.properties.layer_type === 'aid_request');
    expect(reqFeatures.every((f) => Number(f.properties.priority_score) >= 75)).toBe(true);

    const whs = await apiClient.listWarehouses();
    expect(whs.total).toBe(5);
    expect(whs.items[0].occupancy_percent).toBeGreaterThan(0);

    const vehicles = await apiClient.listVehicles();
    expect(vehicles.total).toBe(SEEDED_VEHICLES.length);
    expect(vehicles.items[0].is_available).toBe(true);

    const slots = await apiClient.listTimeSlots({
      zone_id: SEEDED_ZONES[0].id,
      available_only: true,
    });
    expect(slots.total).toBeGreaterThan(0);
    expect(slots.items.every((s) => s.zone_id === SEEDED_ZONES[0].id && s.has_capacity)).toBe(true);

    const alerts = await apiClient.listInventoryAlerts();
    expect(alerts.total).toBeGreaterThan(0);
    expect(alerts.threshold_percent).toBe(20);
  });

  it('reserves and releases warehouse capacity with overflow protection and RBAC', async () => {
    await apiClient.login({ email: 'warehouse.hatay@aflos.org', password: DEMO_PASSWORD });
    const wh = SEEDED_WAREHOUSES[0];

    const reserved = await apiClient.reserveWarehouseCapacity(wh.id, {
      volume_m3: 25,
      reason: 'Acil Yardım Tırı Kabulü',
    });
    expect(reserved.status).toBe('APPROVED');
    expect(reserved.warehouse.used_capacity_m3).toBe(wh.used_capacity_m3 + 25);

    // Overflow must be rejected
    await expect(
      apiClient.reserveWarehouseCapacity(wh.id, {
        volume_m3: 9999,
        reason: 'Kapasite Aşımı Testi',
      })
    ).rejects.toThrow();

    const released = await apiClient.releaseWarehouseCapacity(wh.id, {
      volume_m3: 10,
      reason: 'Sevkiyat Çıkışı',
    });
    expect(released.warehouse.used_capacity_m3).toBe(wh.used_capacity_m3 + 15);

    // Unauthorized role must be rejected
    await apiClient.login({ email: 'reporter1@aflos.org', password: DEMO_PASSWORD });
    await expect(
      apiClient.reserveWarehouseCapacity(wh.id, { volume_m3: 5, reason: 'Yetkisiz' })
    ).rejects.toThrow();
  });

  it('lists paginated, filtered audit logs for ADMIN and blocks non-ADMIN roles', async () => {
    await apiClient.login({ email: 'coordinator@aflos.org', password: DEMO_PASSWORD });
    await expect(apiClient.listAuditLogs()).rejects.toThrow();

    await apiClient.login({ email: 'admin@aflos.org', password: DEMO_PASSWORD });
    const allLogs = await apiClient.listAuditLogs({ page: 1, page_size: 2, sort_order: 'desc' });
    expect(allLogs.items.length).toBe(2);
    expect(allLogs.total).toBeGreaterThanOrEqual(5);
    expect(allLogs.has_more).toBe(true);

    const filtered = await apiClient.listAuditLogs({
      entity_type: 'Warehouse',
      action: 'CAPACITY_RESERVED',
    });
    expect(filtered.items.length).toBeGreaterThanOrEqual(1);
    expect(filtered.items.every((e) => e.entity_type === 'Warehouse')).toBe(true);
  });

  it('handles live HTTP responses and structured FastAPI errors cleanly', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValueOnce({
        ok: true,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: async () => ({ items: [], total: 0 }),
      })
    );
    const liveVehicles = await apiClient.listVehicles();
    expect(liveVehicles.total).toBe(0);
    expect(apiClient.getMode()).toBe('live');

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValueOnce({
        ok: false,
        status: 409,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: async () => ({
          error: { code: 'CAPACITY_EXCEEDED', message: 'Depo kapasitesi aşıldı' },
        }),
      })
    );
    await expect(
      apiClient.reserveWarehouseCapacity(SEEDED_WAREHOUSES[0].id, {
        volume_m3: 5000,
        reason: 'Overflow',
      })
    ).rejects.toThrow('Depo kapasitesi aşıldı');
  });

  it('filters vehicles, time slots, inventory alerts, aid requests, and ascending audit logs in offline mode', async () => {
    const vehicles = await apiClient.listVehicles({ available_only: true, vehicle_type: 'TRUCK' });
    expect(vehicles.items.every((v) => v.vehicle_type === 'TRUCK')).toBe(true);

    const targetZone = SEEDED_WAREHOUSES[0].zone_id ?? undefined;
    const slots = await apiClient.listTimeSlots({ zone_id: targetZone, available_only: true });
    expect(slots.items.every((s) => (!targetZone || s.zone_id === targetZone) && s.has_capacity)).toBe(true);

    const alerts = await apiClient.listInventoryAlerts({
      warehouse_id: SEEDED_WAREHOUSES[0].id,
      zone_id: targetZone,
      category: 'MEDICAL',
    });
    expect(alerts.threshold_percent).toBe(20.0);
    expect(alerts.items.every((a) => a.category === 'MEDICAL')).toBe(true);

    const filteredReqs = await apiClient.listAidRequests({
      category: 'MEDICAL',
      review_status: 'VERIFIED',
      lifecycle_state: 'VERIFIED',
    });
    expect(filteredReqs.items.every((r) => r.category === 'MEDICAL')).toBe(true);

    await apiClient.login({ email: 'admin@aflos.org', password: DEMO_PASSWORD });
    const ascLogs = await apiClient.listAuditLogs({ page: 2, page_size: 2, sort_order: 'asc' });
    expect(ascLogs.page).toBe(2);
    expect(ascLogs.items.length).toBeGreaterThanOrEqual(1);
  });

  it('rejects invalid volume, missing warehouse, and release underflow mutations', async () => {
    await apiClient.login({ email: 'warehouse.hatay@aflos.org', password: DEMO_PASSWORD });
    const wh = SEEDED_WAREHOUSES[0];

    await expect(
      apiClient.reserveWarehouseCapacity(wh.id, { volume_m3: 0, reason: 'Zero' })
    ).rejects.toThrow();

    await expect(
      apiClient.reserveWarehouseCapacity('non-existent-warehouse', { volume_m3: 5, reason: 'Missing' })
    ).rejects.toThrow();

    await expect(
      apiClient.releaseWarehouseCapacity(wh.id, { volume_m3: 99999, reason: 'Underflow' })
    ).rejects.toThrow();
  });
});
