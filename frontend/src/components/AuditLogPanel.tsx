import React, { useCallback, useEffect, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Clock,
  Filter,
  RefreshCw,
  UserCheck,
} from 'lucide-react';
import type { AuditEntryResponse, UserRole } from '../types/api';
import { apiClient } from '../services/apiClient';
import {
  ROLE_LABELS,
  formatAuditAction,
  formatAuditEntity,
  formatRelativeTime,
} from '../utils/triage';

interface AuditLogPanelProps {
  refreshTrigger: number;
}

const ACTION_OPTIONS = [
  { value: '', label: 'Tüm İşlemler' },
  { value: 'REQUEST_CREATED', label: 'Yardım Talebi Oluşturuldu' },
  { value: 'REQUEST_REVIEWED', label: 'Talep İncelendi' },
  { value: 'DISPATCH_CREATED', label: 'Sevk Emri Açıldı' },
  { value: 'MISSION_STATUS_UPDATED', label: 'Görev Durumu Güncellendi' },
  { value: 'CAPACITY_RESERVED', label: 'Depo Hacmi Eklendi' },
  { value: 'CAPACITY_RELEASED', label: 'Depo Hacmi Boşaltıldı' },
  { value: 'CITIZEN_REGISTERED', label: 'Vatandaş Kaydı' },
];

const ENTITY_OPTIONS = [
  { value: '', label: 'Tüm Kayıt Türleri' },
  { value: 'AidRequest', label: 'Yardım Talebi' },
  { value: 'DispatchMission', label: 'Sevkiyat Görevi' },
  { value: 'Shipment', label: 'Sevkiyat' },
  { value: 'Warehouse', label: 'Lojistik Depo' },
  { value: 'UserAccount', label: 'Kullanıcı Hesabı' },
];

const PAYLOAD_KEY_LABELS: Record<string, string> = {
  vehicle_plate: 'Plaka',
  target_zone: 'Bölge',
  warehouse: 'Depo',
  delta_m3: 'Hacim m³',
  used_capacity_m3: 'Kullanılan m³',
  max_capacity_m3: 'Toplam m³',
  warehouses: 'Depo Sayısı',
  aid_requests: 'Talep Sayısı',
  vehicles: 'Araç Sayısı',
  reason: 'Neden',
  status: 'Durum',
  decision: 'Karar',
  tracking_code: 'Takip Kodu',
  proof_hash: 'Doğrulama',
  category: 'Kategori',
  affected_people: 'Kişi',
  role: 'Rol',
};

function formatPayloadChips(payload: Record<string, unknown> | null): string[] {
  if (!payload) return [];
  const chips: string[] = [];
  for (const [key, val] of Object.entries(payload)) {
    if (val === null || val === undefined || typeof val === 'object') continue;
    if (key === 'tc_algorithm_verified') {
      chips.push(val ? 'Kimlik Algoritması Doğrulandı' : 'Doğrulanmadı');
      continue;
    }
    const label = PAYLOAD_KEY_LABELS[key] ?? key.replaceAll('_', ' ');
    chips.push(`${label}: ${String(val)}`);
    if (chips.length >= 3) break;
  }
  return chips;
}

function getRoleDisplay(role: string | null): string {
  if (!role) return 'Sistem';
  return ROLE_LABELS[role as UserRole] ?? role;
}

export const AuditLogPanel: React.FC<AuditLogPanelProps> = ({ refreshTrigger }) => {
  const [items, setItems] = useState<AuditEntryResponse[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [actionFilter, setActionFilter] = useState('');
  const [entityFilter, setEntityFilter] = useState('');
  const [sortOrder, setSortOrder] = useState<'desc' | 'asc'>('desc');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const pageSize = 15;

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.listAuditLogs({
        page,
        page_size: pageSize,
        action: actionFilter || undefined,
        entity_type: entityFilter || undefined,
        sort_order: sortOrder,
      });
      setItems(res.items);
      setTotal(res.total);
      setHasMore(res.has_more);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Denetim kayıtları yüklenemedi.');
      setItems([]);
    } finally {
      setLoading(false);
    }
  }, [page, actionFilter, entityFilter, sortOrder]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs, refreshTrigger]);

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-5">
      <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 mb-1.5">
            <span className="w-6 h-px bg-[#C81E1E]" />
            <span className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-[#4B5162]">
              Sistem Yöneticisi Denetim İzi
            </span>
          </div>
          <h1 className="text-xl font-bold text-[#111318] tracking-tight">
            Sistem Denetim ve İşlem Kayıtları
          </h1>
          <p className="text-xs sm:text-sm text-[#4B5162] mt-0.5">
            Talep incelemeleri, sevk emirleri, depo hacim güncellemeleri ve kullanıcı hareketleri
            değiştirilemez kronolojik kayıt altında tutulur.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Filter className="w-4 h-4 text-[#4B5162]" />
          <select
            aria-label="İşlem türüne göre filtrele"
            value={actionFilter}
            onChange={(e) => {
              setPage(1);
              setActionFilter(e.target.value);
            }}
            className="py-2 px-3 rounded-lg border border-[#DAD6CC] bg-white text-xs font-semibold text-[#111318]"
          >
            {ACTION_OPTIONS.map((opt) => (
              <option key={opt.value || 'all-actions'} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>

          <select
            aria-label="Kayıt türüne göre filtrele"
            value={entityFilter}
            onChange={(e) => {
              setPage(1);
              setEntityFilter(e.target.value);
            }}
            className="py-2 px-3 rounded-lg border border-[#DAD6CC] bg-white text-xs font-semibold text-[#111318]"
          >
            {ENTITY_OPTIONS.map((opt) => (
              <option key={opt.value || 'all-entities'} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>

          <select
            aria-label="Sıralama düzeni"
            value={sortOrder}
            onChange={(e) => {
              setPage(1);
              setSortOrder(e.target.value as 'desc' | 'asc');
            }}
            className="py-2 px-3 rounded-lg border border-[#DAD6CC] bg-white text-xs font-semibold text-[#111318]"
          >
            <option value="desc">En Yeni Önce</option>
            <option value="asc">En Eski Önce</option>
          </select>

          <button
            type="button"
            onClick={fetchLogs}
            className="py-2 px-3 rounded-lg border border-[#DAD6CC] bg-white hover:border-[#111318] text-xs font-semibold text-[#111318] inline-flex items-center gap-1.5 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Yenile
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm font-semibold text-red-800">
          {error}
        </div>
      )}

      <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[#DAD6CC] bg-[#E8E5DD] flex flex-wrap items-center justify-between gap-2 text-xs text-[#4B5162]">
          <span>
            Toplam <strong>{total}</strong> denetim kaydı
          </span>
          <span>
            Sayfa <strong>{page}</strong> / {totalPages}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Zaman</th>
                <th className="py-3 px-4">İşlemi Yapan</th>
                <th className="py-3 px-4">İşlem</th>
                <th className="py-3 px-4">Kayıt Türü</th>
                <th className="py-3 px-4">Özet Detaylar</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {loading && (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-500">
                    Denetim kayıtları yükleniyor...
                  </td>
                </tr>
              )}

              {!loading && items.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-500">
                    Seçili filtrelere uygun denetim kaydı bulunamadı.
                  </td>
                </tr>
              )}

              {!loading &&
                items.map((entry) => {
                  const actionMeta = formatAuditAction(entry.action);
                  const chips = formatPayloadChips(entry.payload);
                  return (
                    <tr key={entry.id} className="hover:bg-slate-50/80 transition-colors">
                      <td className="py-3.5 px-4 whitespace-nowrap text-slate-600">
                        <span className="inline-flex items-center gap-1.5 font-medium">
                          <Clock className="w-3.5 h-3.5 text-slate-400" />
                          {formatRelativeTime(entry.occurred_at)}
                        </span>
                      </td>

                      <td className="py-3.5 px-4 whitespace-nowrap">
                        <div className="flex items-center gap-2">
                          <UserCheck className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                          <div>
                            <div className="font-bold text-slate-900">
                              {entry.actor_name ?? 'Sistem'}
                            </div>
                            <div className="text-[11px] text-slate-500">
                              {getRoleDisplay(entry.actor_role)}
                            </div>
                          </div>
                        </div>
                      </td>

                      <td className="py-3.5 px-4 whitespace-nowrap">
                        <span
                          className={`inline-flex px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${actionMeta.badgeClass}`}
                        >
                          {actionMeta.label}
                        </span>
                      </td>

                      <td className="py-3.5 px-4 whitespace-nowrap">
                        <div className="font-semibold text-slate-800">
                          {formatAuditEntity(entry.entity_type)}
                        </div>
                        <div className="font-mono-code text-[10px] text-slate-400">
                          {entry.entity_id.slice(0, 8)}
                        </div>
                      </td>

                      <td className="py-3.5 px-4">
                        {chips.length > 0 ? (
                          <div className="flex flex-wrap gap-1.5">
                            {chips.map((chip) => (
                              <span
                                key={chip}
                                className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-[11px] font-medium"
                              >
                                {chip}
                              </span>
                            ))}
                          </div>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
            </tbody>
          </table>
        </div>

        <div className="px-5 py-3.5 border-t border-[#DAD6CC] bg-[#E8E5DD] flex items-center justify-between gap-3">
          <button
            type="button"
            disabled={page <= 1 || loading}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="min-h-[38px] px-3.5 rounded-lg border border-[#DAD6CC] bg-[#FAF9F6] hover:border-[#111318] text-xs font-semibold text-[#111318] inline-flex items-center gap-1 disabled:opacity-40 cursor-pointer"
          >
            <ChevronLeft className="w-4 h-4" /> Önceki
          </button>

          <span className="font-mono-code text-xs font-medium text-[#4B5162]">
            Gösterilen: {items.length} kayıt
          </span>

          <button
            type="button"
            disabled={!hasMore || loading}
            onClick={() => setPage((p) => p + 1)}
            className="min-h-[38px] px-3.5 rounded-lg border border-[#DAD6CC] bg-[#FAF9F6] hover:border-[#111318] text-xs font-semibold text-[#111318] inline-flex items-center gap-1 disabled:opacity-40 cursor-pointer"
          >
            Sonraki <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
