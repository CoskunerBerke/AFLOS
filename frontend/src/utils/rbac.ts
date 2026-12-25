import type { ActiveTab, UserRole } from '../types/api';

export const PUBLIC_TABS: ActiveTab[] = ['home', 'about', 'contact'];

export const ROLE_ALLOWED_TABS: Record<UserRole, ActiveTab[]> = {
  REPORTER: ['map', 'request'],
  CARRIER: ['carrier', 'map'],
  WAREHOUSE_STAFF: ['warehouses', 'map'],
  FIELD_STAFF: ['map', 'carrier', 'request'],
  COORDINATOR: ['map', 'coordinator', 'carrier', 'warehouses'],
  ADMIN: ['map', 'coordinator', 'carrier', 'warehouses', 'request', 'audit'],
};

export const ROLE_HOME_TAB: Record<UserRole, ActiveTab> = {
  REPORTER: 'map',
  CARRIER: 'carrier',
  WAREHOUSE_STAFF: 'warehouses',
  FIELD_STAFF: 'map',
  COORDINATOR: 'coordinator',
  ADMIN: 'coordinator',
};

export function getAllowedTabs(role: UserRole | null | undefined): ActiveTab[] {
  if (!role) return PUBLIC_TABS;
  return ROLE_ALLOWED_TABS[role] ?? ['map'];
}

export function canAccessTab(role: UserRole | null | undefined, tab: ActiveTab): boolean {
  if (PUBLIC_TABS.includes(tab)) return true;
  if (!role) return false;
  return getAllowedTabs(role).includes(tab);
}

export function canReviewRequests(role: UserRole | null | undefined): boolean {
  return role === 'COORDINATOR' || role === 'ADMIN';
}

export function canCreateDispatch(role: UserRole | null | undefined): boolean {
  return role === 'COORDINATOR' || role === 'ADMIN';
}

export function canUpdateMissionStatus(role: UserRole | null | undefined): boolean {
  return (
    role === 'CARRIER' ||
    role === 'FIELD_STAFF' ||
    role === 'COORDINATOR' ||
    role === 'ADMIN'
  );
}

export function canMutateWarehouseCapacity(role: UserRole | null | undefined): boolean {
  return role === 'WAREHOUSE_STAFF' || role === 'COORDINATOR' || role === 'ADMIN';
}

export function canViewAuditLogs(role: UserRole | null | undefined): boolean {
  return role === 'ADMIN';
}

/**
 * Pure local mathematical 11-digit Turkish Republic ID (T.C. Kimlik No) checksum validator.
 * Performs offline algorithmic check only — zero external government intranet integration.
 */
export function validateTcKimlikNo(tc: string): boolean {
  const cleaned = tc.replace(/\s+/g, '');
  if (!/^[1-9][0-9]{10}$/.test(cleaned)) return false;
  const digits = cleaned.split('').map(Number);

  const oddSum = digits[0] + digits[2] + digits[4] + digits[6] + digits[8];
  const evenSum = digits[1] + digits[3] + digits[5] + digits[7];
  const d10 = ((oddSum * 7 - evenSum) % 10 + 10) % 10;
  if (d10 !== digits[9]) return false;

  const first10Sum = digits.slice(0, 10).reduce((acc, n) => acc + n, 0);
  return first10Sum % 10 === digits[10];
}
