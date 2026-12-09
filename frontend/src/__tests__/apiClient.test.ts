import { beforeEach, describe, expect, it, vi } from 'vitest';
import { apiClient } from '../services/apiClient';
import { DEMO_PASSWORD, SEEDED_TIME_SLOTS, SEEDED_VEHICLES, SEEDED_ZONES } from '../data/mockSeedData';

describe('AflosApiClient end-to-end MVP flows (US-01..US-05, US-10)', () => {
  beforeEach(() => {
    // Force offline demo fallback cleanly so tests never depend on a live local server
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

  it('submits a citizen aid request (US-01), generates tracking code, and supports lookup', async () => {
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

  it('returns triage-ordered requests and supports coordinator review + dispatch + delivery (US-02, US-04, US-05)', async () => {
    const list = await apiClient.listAidRequests();
    expect(list.items.length).toBeGreaterThan(0);
    // Verify descending triage priority sort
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

  it('builds Leaflet GeoJSON layers with filters and returns warehouses (US-03, US-10)', async () => {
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
  });
});
