import type {
  AidCategory,
  LifecycleState,
  PriorityBand,
  ShipmentStatus,
  TriageSummaryOut,
  UserRole,
} from '../types/api';

export interface CategoryMeta {
  value: AidCategory;
  label: string;
  shortLabel: string;
  defaultItem: string;
  defaultUnit: string;
  baseWeight: number;
}

export const AID_CATEGORIES: CategoryMeta[] = [
  {
    value: 'SEARCH_AND_RESCUE',
    label: 'Arama ve Kurtarma',
    shortLabel: 'Arama Kurtarma',
    defaultItem: 'Enkaz Kurtarma Ekibi',
    defaultUnit: 'ekip',
    baseWeight: 55,
  },
  {
    value: 'MEDICAL',
    label: 'Acil Tıbbi ve Sağlık',
    shortLabel: 'Tıbbi Yardım',
    defaultItem: 'Acil Travma ve İlk Yardım Kiti',
    defaultUnit: 'kutu',
    baseWeight: 50,
  },
  {
    value: 'SHELTER',
    label: 'Barınma ve Çadır',
    shortLabel: 'Barınma',
    defaultItem: 'Kışlık Afet Çadırı',
    defaultUnit: 'adet',
    baseWeight: 35,
  },
  {
    value: 'WATER',
    label: 'Temiz İçme Suyu',
    shortLabel: 'İçme Suyu',
    defaultItem: 'İçme Suyu Paketi',
    defaultUnit: 'paket',
    baseWeight: 32,
  },
  {
    value: 'POWER_HEATING',
    label: 'Isınma ve Enerji',
    shortLabel: 'Isınma ve Enerji',
    defaultItem: 'Katalitik Çadır Isıtıcısı',
    defaultUnit: 'adet',
    baseWeight: 30,
  },
  {
    value: 'FOOD',
    label: 'Gıda ve Bebek Maması',
    shortLabel: 'Gıda',
    defaultItem: 'Hazır Gıda Kumanya Paketi',
    defaultUnit: 'koli',
    baseWeight: 28,
  },
  {
    value: 'HYGIENE',
    label: 'Hijyen ve Bebek Bakımı',
    shortLabel: 'Hijyen',
    defaultItem: 'Bebek Bezi ve Hijyen Seti',
    defaultUnit: 'paket',
    baseWeight: 22,
  },
];

export function getCategoryMeta(category: AidCategory | string): CategoryMeta {
  return (
    AID_CATEGORIES.find((c) => c.value === category) ?? {
      value: 'WATER',
      label: category,
      shortLabel: category,
      defaultItem: 'Acil İhtiyaç Paketi',
      defaultUnit: 'adet',
      baseWeight: 25,
    }
  );
}

export function priorityToBand(score: number): {
  band: PriorityBand;
  color: string;
  hex: string;
  labelTr: string;
} {
  if (score >= 75) {
    return { band: 'CRITICAL', color: 'red', hex: '#DC2626', labelTr: 'Kritik Öncelik' };
  }
  if (score >= 55) {
    return { band: 'HIGH', color: 'orange', hex: '#EA580C', labelTr: 'Yüksek Öncelik' };
  }
  if (score >= 35) {
    return { band: 'MEDIUM', color: 'yellow', hex: '#D97706', labelTr: 'Orta Öncelik' };
  }
  return { band: 'LOW', color: 'green', hex: '#16A34A', labelTr: 'Normal Öncelik' };
}

/**
 * Deterministic backend-compatible priority calculation.
 */
export function calculateTriagePreview(params: {
  category: AidCategory;
  affected_people: number;
  has_infants: boolean;
  has_elderly: boolean;
  has_injured: boolean;
  severe_weather?: boolean;
}): TriageSummaryOut {
  const meta = getCategoryMeta(params.category);
  let score = meta.baseWeight;
  const reasons: string[] = [`category=${params.category} (+${meta.baseWeight})`];

  const peopleBonus = Math.min(Math.max(1, params.affected_people) * 2, 20);
  score += peopleBonus;
  reasons.push(`affected_people=${params.affected_people} (+${peopleBonus})`);

  if (params.has_injured) {
    score += 15;
    reasons.push('injured (+15)');
  }
  if (params.has_infants) {
    score += 10;
    reasons.push('infants (+10)');
  }
  if (params.has_elderly) {
    score += 8;
    reasons.push('elderly (+8)');
  }
  if (params.severe_weather) {
    score += 7;
    reasons.push('severe_weather (+7)');
  }

  const priority_score = Math.max(1, Math.min(100, score));
  const urgency_score = Math.round(Math.max(1.0, Math.min(10.0, priority_score / 10)) * 10) / 10;
  const { band, color } = priorityToBand(priority_score);

  return {
    priority_score,
    urgency_score,
    priority_band: band,
    severity_color: color,
    rationale: reasons.join('; '),
    computed_at: new Date().toISOString(),
  };
}

export const LIFECYCLE_LABELS: Record<LifecycleState, { label: string; className: string }> = {
  PENDING: { label: 'Onay Bekliyor', className: 'bg-amber-100 text-amber-800 border-amber-200' },
  VERIFIED: { label: 'Doğrulandı', className: 'bg-blue-100 text-blue-800 border-blue-200' },
  DISPATCHED: { label: 'Sevk Edildi', className: 'bg-indigo-100 text-indigo-800 border-indigo-200' },
  DELIVERED: { label: 'Teslim Edildi', className: 'bg-emerald-100 text-emerald-800 border-emerald-200' },
  ARCHIVED: { label: 'Arşivlendi', className: 'bg-slate-100 text-slate-600 border-slate-200' },
  REJECTED: { label: 'Reddedildi', className: 'bg-red-100 text-red-800 border-red-200' },
};

export const SHIPMENT_STATUS_LABELS: Record<ShipmentStatus, { label: string; className: string }> = {
  ASSIGNED: { label: 'Görev Atandı', className: 'bg-slate-100 text-slate-800 border-slate-300' },
  CONFIRMED: { label: 'Onaylandı', className: 'bg-sky-100 text-sky-800 border-sky-200' },
  IN_TRANSIT: { label: 'Yolda', className: 'bg-amber-100 text-amber-800 border-amber-300' },
  EN_ROUTE: { label: 'Yolda', className: 'bg-amber-100 text-amber-800 border-amber-300' },
  DELIVERED: { label: 'Teslim Edildi', className: 'bg-emerald-100 text-emerald-800 border-emerald-300' },
  CANCELLED: { label: 'İptal Edildi', className: 'bg-red-100 text-red-800 border-red-200' },
  NO_SHOW: { label: 'Ulaşılamadı', className: 'bg-rose-100 text-rose-800 border-rose-200' },
};

export const ROLE_LABELS: Record<UserRole, string> = {
  ADMIN: 'Sistem Yöneticisi',
  COORDINATOR: 'Kriz Koordinatörü',
  WAREHOUSE_STAFF: 'Depo Sorumlusu',
  FIELD_STAFF: 'Saha Görevlisi',
  CARRIER: 'Taşıyıcı · Sürücü',
  REPORTER: 'Vatandaş',
};

export const WAREHOUSE_TIER_LABELS: Record<string, string> = {
  FIELD_DEPOT: 'Saha Deposu',
  REGIONAL_HUB: 'Bölge Ana Deposu',
  STAGING_GROUND: 'Aktarma Merkezi',
  CENTRAL_HUB: 'Merkez İkmal Üssü',
  FORWARD_BASE: 'İleri Saha Deposu',
  CENTRAL_RESERVE: 'Merkez İkmal Üssü',
};

export const VEHICLE_TYPE_LABELS: Record<string, string> = {
  TRUCK: 'Kamyon',
  RIGID_TRUCK: 'Kamyon',
  ARTICULATED_LORRY: 'Ağır Tonaj Tır',
  SEMI_TRAILER: 'Ağır Tonaj Tır',
  VAN: 'Panelvan',
  PICKUP: 'Saha Kamyoneti',
  AMBULANCE: 'Ambulans',
  REFRIGERATED_TRUCK: 'Soğuk Zincir Aracı',
};

export function formatVehicleType(rawType: string): string {
  return VEHICLE_TYPE_LABELS[rawType.toUpperCase()] ?? rawType;
}

export const AUDIT_ACTION_LABELS: Record<string, { label: string; badgeClass: string }> = {
  CITIZEN_REGISTERED: {
    label: 'Vatandaş Kaydı',
    badgeClass: 'bg-sky-100 text-sky-800 border-sky-200',
  },
  REQUEST_CREATED: {
    label: 'Yardım Talebi Oluşturuldu',
    badgeClass: 'bg-blue-100 text-blue-800 border-blue-200',
  },
  REQUEST_REVIEWED: {
    label: 'Talep İncelendi',
    badgeClass: 'bg-indigo-100 text-indigo-800 border-indigo-200',
  },
  DISPATCH_CREATED: {
    label: 'Sevk Emri Açıldı',
    badgeClass: 'bg-purple-100 text-purple-800 border-purple-200',
  },
  MISSION_STATUS_UPDATED: {
    label: 'Görev Durumu Güncellendi',
    badgeClass: 'bg-amber-100 text-amber-800 border-amber-200',
  },
  CAPACITY_RESERVED: {
    label: 'Depo Hacmi Eklendi',
    badgeClass: 'bg-orange-100 text-orange-800 border-orange-200',
  },
  CAPACITY_RELEASED: {
    label: 'Depo Hacmi Boşaltıldı',
    badgeClass: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  },
  WAREHOUSE_CAPACITY_RESERVED: {
    label: 'Depo Hacmi Eklendi',
    badgeClass: 'bg-orange-100 text-orange-800 border-orange-200',
  },
  WAREHOUSE_CAPACITY_RELEASED: {
    label: 'Depo Hacmi Boşaltıldı',
    badgeClass: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  },
  LOGIN_SUCCESS: {
    label: 'Oturum Açıldı',
    badgeClass: 'bg-slate-100 text-slate-700 border-slate-200',
  },
  MVP_SEED_LOADED: {
    label: 'Sistem Başlangıç Verisi Yüklendi',
    badgeClass: 'bg-slate-100 text-slate-700 border-slate-200',
  },
};

export const AUDIT_ENTITY_LABELS: Record<string, string> = {
  AidRequest: 'Yardım Talebi',
  DispatchMission: 'Sevkiyat Görevi',
  Shipment: 'Sevkiyat Görevi',
  Warehouse: 'Lojistik Depo',
  UserAccount: 'Kullanıcı Hesabı',
  TimeSlot: 'Varış Zaman Dilimi',
  StockItem: 'Depo Stoku',
  System: 'Sistem',
};

export function formatAuditAction(action: string): { label: string; badgeClass: string } {
  return (
    AUDIT_ACTION_LABELS[action] ?? {
      label: action.replaceAll('_', ' '),
      badgeClass: 'bg-slate-100 text-slate-700 border-slate-200',
    }
  );
}

export function formatAuditEntity(entityType: string): string {
  return AUDIT_ENTITY_LABELS[entityType] ?? entityType;
}

export function getAlertSeverityMeta(severity: 'STOCKOUT' | 'CRITICAL' | 'WARNING'): {
  label: string;
  badgeClass: string;
  cardClass: string;
} {
  if (severity === 'STOCKOUT') {
    return {
      label: 'STOK TÜKENDİ',
      badgeClass: 'bg-red-700 text-white border-red-800',
      cardClass: 'bg-red-50 border-red-300 text-red-900',
    };
  }
  if (severity === 'CRITICAL') {
    return {
      label: 'KRİTİK STOK',
      badgeClass: 'bg-red-100 text-red-800 border-red-200',
      cardClass: 'bg-red-50 border-red-200 text-red-800',
    };
  }
  return {
    label: 'DÜŞÜK STOK',
    badgeClass: 'bg-amber-100 text-amber-800 border-amber-200',
    cardClass: 'bg-amber-50 border-amber-200 text-amber-900',
  };
}

export function getOccupancySeverity(percent: number): {
  label: string;
  barClass: string;
  badgeClass: string;
} {
  if (percent >= 85) {
    return {
      label: 'KRİTİK DOLULUK',
      barClass: 'bg-[#DC2626]',
      badgeClass: 'bg-red-100 text-red-800 border-red-200',
    };
  }
  if (percent >= 65) {
    return {
      label: 'YÜKSEK DOLULUK',
      barClass: 'bg-[#D97706]',
      badgeClass: 'bg-amber-100 text-amber-800 border-amber-200',
    };
  }
  return {
    label: 'UYGUN KAPASİTE',
    barClass: 'bg-[#16A34A]',
    badgeClass: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  };
}

export function formatRelativeTime(isoDate: string): string {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return isoDate;
  return new Intl.DateTimeFormat('tr-TR', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}
