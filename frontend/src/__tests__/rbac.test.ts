import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  canAccessTab,
  canCreateDispatch,
  canMutateWarehouseCapacity,
  canReviewRequests,
  canUpdateMissionStatus,
  canViewAuditLogs,
  getAllowedTabs,
  validateTcKimlikNo,
} from '../utils/rbac';
import { apiClient } from '../services/apiClient';
import { DEMO_PASSWORD, SEEDED_TIME_SLOTS, SEEDED_VEHICLES, SEEDED_ZONES } from '../data/mockSeedData';

describe('RBAC permissions & T.C. Kimlik No checksum validation', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new TypeError('Offline test mode'))
    );
    apiClient.resetDemoState();
    apiClient.setAccessToken(null);
  });

  it('restricts unauthenticated visitors strictly to public pages', () => {
    expect(canAccessTab(null, 'home')).toBe(true);
    expect(canAccessTab(null, 'about')).toBe(true);
    expect(canAccessTab(null, 'contact')).toBe(true);
    expect(canAccessTab(null, 'map')).toBe(false);
    expect(canAccessTab(null, 'request')).toBe(false);
    expect(canAccessTab(null, 'coordinator')).toBe(false);
    expect(canAccessTab(null, 'carrier')).toBe(false);
    expect(canAccessTab(null, 'warehouses')).toBe(false);
    expect(canAccessTab(null, 'audit')).toBe(false);
  });

  it('isolates each operational role to its own authorized screens', () => {
    expect(getAllowedTabs('REPORTER')).toEqual(['map', 'request']);
    expect(canAccessTab('REPORTER', 'coordinator')).toBe(false);
    expect(canAccessTab('CARRIER', 'coordinator')).toBe(false);
    expect(canAccessTab('CARRIER', 'warehouses')).toBe(false);
    expect(canAccessTab('WAREHOUSE_STAFF', 'coordinator')).toBe(false);
    expect(canAccessTab('WAREHOUSE_STAFF', 'warehouses')).toBe(true);
    expect(canReviewRequests('COORDINATOR')).toBe(true);
    expect(canReviewRequests('CARRIER')).toBe(false);
    expect(canCreateDispatch('REPORTER')).toBe(false);
    expect(canUpdateMissionStatus('FIELD_STAFF')).toBe(true);
    expect(canUpdateMissionStatus('REPORTER')).toBe(false);
  });

  it('restricts Audit Logs strictly to ADMIN and Warehouse mutations to authorized roles', () => {
    expect(canAccessTab('ADMIN', 'audit')).toBe(true);
    expect(canAccessTab('COORDINATOR', 'audit')).toBe(false);
    expect(canAccessTab('WAREHOUSE_STAFF', 'audit')).toBe(false);
    expect(canAccessTab('CARRIER', 'audit')).toBe(false);
    expect(canAccessTab('REPORTER', 'audit')).toBe(false);

    expect(canViewAuditLogs('ADMIN')).toBe(true);
    expect(canViewAuditLogs('COORDINATOR')).toBe(false);

    expect(canMutateWarehouseCapacity('WAREHOUSE_STAFF')).toBe(true);
    expect(canMutateWarehouseCapacity('COORDINATOR')).toBe(true);
    expect(canMutateWarehouseCapacity('ADMIN')).toBe(true);
    expect(canMutateWarehouseCapacity('CARRIER')).toBe(false);
    expect(canMutateWarehouseCapacity('REPORTER')).toBe(false);
  });

  it('enforces CARRIER mission ownership & blocks unauthorized dispatch in apiClient', async () => {
    await apiClient.login({ email: 'carrier1@aflos.org', password: DEMO_PASSWORD });
    const dispatches = await apiClient.listDispatches();
    expect(dispatches.items.length).toBeGreaterThan(0);
    expect(
      dispatches.items.every((d) => d.carrier_id === '11812156-dbab-5e9c-a3ed-f12eb6b61fe4')
    ).toBe(true);

    await expect(
      apiClient.createDispatch({
        vehicle_id: SEEDED_VEHICLES[0].id,
        target_zone_id: SEEDED_ZONES[0].id,
        time_slot_id: SEEDED_TIME_SLOTS[0].id,
      })
    ).rejects.toThrow();
  });

  it('validates 11-digit Turkish TC Kimlik No checksum mathematically', () => {
    expect(validateTcKimlikNo('10000000146')).toBe(true);
    expect(validateTcKimlikNo('10000000147')).toBe(false);
    expect(validateTcKimlikNo('01234567890')).toBe(false);
    expect(validateTcKimlikNo('12345')).toBe(false);
  });
});
