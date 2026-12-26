import { describe, expect, it } from 'vitest';
import {
  calculateTriagePreview,
  formatAuditAction,
  formatAuditEntity,
  formatVehicleType,
  getAlertSeverityMeta,
  getCategoryMeta,
  getOccupancySeverity,
  priorityToBand,
} from '../utils/triage';

describe('Triage calculation & UI helpers (US-02, US-10)', () => {
  it('computes high CRITICAL priority for MEDICAL with injured, infants, and elderly', () => {
    const res = calculateTriagePreview({
      category: 'MEDICAL',
      affected_people: 5,
      has_infants: true,
      has_elderly: true,
      has_injured: true,
      severe_weather: true,
    });
    // 50 + 10 + 15 + 10 + 8 + 7 = 100
    expect(res.priority_score).toBe(100);
    expect(res.urgency_score).toBe(10);
    expect(res.priority_band).toBe('CRITICAL');
    expect(res.severity_color).toBe('red');
    expect(res.rationale).toContain('injured (+15)');
    expect(res.rationale).toContain('infants (+10)');
  });

  it('computes lower priority for single-person HYGIENE request with no vulnerable groups', () => {
    const res = calculateTriagePreview({
      category: 'HYGIENE',
      affected_people: 1,
      has_infants: false,
      has_elderly: false,
      has_injured: false,
    });
    // 22 + 2 = 24
    expect(res.priority_score).toBe(24);
    expect(res.priority_band).toBe('LOW');
    expect(res.severity_color).toBe('green');
  });

  it('caps affected_people bonus at +20 and total score at 100', () => {
    const res = calculateTriagePreview({
      category: 'SEARCH_AND_RESCUE',
      affected_people: 500,
      has_infants: true,
      has_elderly: true,
      has_injured: true,
      severe_weather: true,
    });
    expect(res.priority_score).toBe(100);
    expect(res.rationale).toContain('affected_people=500 (+20)');
  });

  it('maps priority bands accurately at boundary thresholds', () => {
    expect(priorityToBand(75).band).toBe('CRITICAL');
    expect(priorityToBand(55).band).toBe('HIGH');
    expect(priorityToBand(35).band).toBe('MEDIUM');
    expect(priorityToBand(34).band).toBe('LOW');
  });

  it('classifies warehouse occupancy severity correctly (US-10)', () => {
    expect(getOccupancySeverity(89).label).toBe('KRİTİK DOLULUK');
    expect(getOccupancySeverity(74).label).toBe('YÜKSEK DOLULUK');
    expect(getOccupancySeverity(47).label).toBe('UYGUN KAPASİTE');
  });

  it('returns fallback metadata for unknown categories gracefully', () => {
    const meta = getCategoryMeta('UNKNOWN_CAT');
    expect(meta.defaultUnit).toBe('adet');
  });

  it('formats vehicle types, audit entries, and alert severities in Turkish', () => {
    expect(formatVehicleType('TRUCK')).toBe('Kamyon');
    expect(formatVehicleType('SEMI_TRAILER')).toBe('Ağır Tonaj Tır');
    expect(formatVehicleType('CUSTOM_VEHICLE')).toBe('CUSTOM_VEHICLE');

    expect(formatAuditAction('DISPATCH_CREATED').label).toBe('Sevk Emri Açıldı');
    expect(formatAuditAction('CUSTOM_EVENT').label).toBe('CUSTOM EVENT');

    expect(formatAuditEntity('Warehouse')).toBe('Lojistik Depo');
    expect(formatAuditEntity('UnknownEntity')).toBe('UnknownEntity');

    expect(getAlertSeverityMeta('STOCKOUT').label).toBe('STOK TÜKENDİ');
    expect(getAlertSeverityMeta('CRITICAL').label).toBe('KRİTİK STOK');
    expect(getAlertSeverityMeta('WARNING').label).toBe('DÜŞÜK STOK');
  });
});
