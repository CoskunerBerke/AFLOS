import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  ArrowDownToLine,
  ArrowUpFromLine,
  CheckCircle2,
  Layers,
  X,
} from 'lucide-react';
import type { InventoryAlertItem, WarehouseCapacityResponse } from '../types/api';
import { useAuth } from '../context/AuthContext';
import { apiClient } from '../services/apiClient';
import { canMutateWarehouseCapacity } from '../utils/rbac';
import {
  WAREHOUSE_TIER_LABELS,
  getAlertSeverityMeta,
  getCategoryMeta,
  getOccupancySeverity,
} from '../utils/triage';

interface WarehouseSummaryProps {
  warehouses: WarehouseCapacityResponse[];
  inventoryAlerts?: InventoryAlertItem[];
  onDataChanged?: () => void;
}

interface CapacityModalState {
  warehouse: WarehouseCapacityResponse;
  action: 'reserve' | 'release';
}

export const WarehouseSummary: React.FC<WarehouseSummaryProps> = ({
  warehouses,
  inventoryAlerts = [],
  onDataChanged,
}) => {
  const { user } = useAuth();
  const allowMutation = canMutateWarehouseCapacity(user?.role);

  const [modalState, setModalState] = useState<CapacityModalState | null>(null);
  const [volumeInput, setVolumeInput] = useState('15');
  const [reasonInput, setReasonInput] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const alertsByWarehouse = useMemo(() => {
    const map = new Map<string, InventoryAlertItem[]>();
    for (const alert of inventoryAlerts) {
      const existing = map.get(alert.warehouse_id) ?? [];
      existing.push(alert);
      map.set(alert.warehouse_id, existing);
    }
    return map;
  }, [inventoryAlerts]);

  const totalMax = warehouses.reduce((sum, w) => sum + Number(w.max_capacity_m3), 0);
  const totalUsed = warehouses.reduce((sum, w) => sum + Number(w.used_capacity_m3), 0);
  const totalAvail = warehouses.reduce((sum, w) => sum + Number(w.available_capacity_m3), 0);
  const overallPercent = totalMax > 0 ? Math.round((totalUsed / totalMax) * 1000) / 10 : 0;
  const criticalCount = warehouses.filter((w) => w.occupancy_percent >= 85).length;

  const openCapacityModal = (
    warehouse: WarehouseCapacityResponse,
    action: 'reserve' | 'release'
  ) => {
    setModalError(null);
    setFeedback(null);
    setVolumeInput('15');
    setReasonInput(action === 'reserve' ? 'Kargo Kabulü' : 'Sevkiyat Çıkışı');
    setModalState({ warehouse, action });
  };

  const handleSubmitMutation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!modalState) return;
    const numericVolume = Number(volumeInput);
    if (!Number.isFinite(numericVolume) || numericVolume <= 0) {
      setModalError('Lütfen sıfırdan büyük geçerli bir hacim değeri girin.');
      return;
    }

    setSubmitting(true);
    setModalError(null);
    try {
      const payload = {
        volume_m3: numericVolume,
        reason: reasonInput.trim() || (modalState.action === 'reserve' ? 'Kargo Kabulü' : 'Sevkiyat Çıkışı'),
      };
      const res =
        modalState.action === 'reserve'
          ? await apiClient.reserveWarehouseCapacity(modalState.warehouse.id, payload)
          : await apiClient.releaseWarehouseCapacity(modalState.warehouse.id, payload);

      const actionText = modalState.action === 'reserve' ? 'eklendi' : 'serbest bırakıldı';
      setFeedback({
        type: 'ok',
        text: `${modalState.warehouse.name} deposunda ${numericVolume} m³ hacim ${actionText} · Yeni doluluk %${res.warehouse.occupancy_percent}`,
      });
      setModalState(null);
      onDataChanged?.();
    } catch (err) {
      setModalError(err instanceof Error ? err.message : 'Kapasite güncellemesi başarısız.');
    } finally {
      setSubmitting(false);
    }
  };

  const isReserve = modalState?.action === 'reserve';
  let submitButtonLabel = isReserve ? 'Hacim Ekle' : 'Hacim Boşalt';
  if (submitting) {
    submitButtonLabel = 'Güncelleniyor...';
  }

  return (
    <div className="space-y-5">
      <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 mb-1.5">
            <span className="w-6 h-px bg-[#C81E1E]" />
            <span className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-[#4B5162]">
              Depo Kapasite ve Stok Yönetimi
            </span>
          </div>
          <h1 className="text-xl font-bold text-[#111318] tracking-tight">
            Bölgesel Lojistik Depolar ve Doluluk Durumu
          </h1>
          <p className="text-xs sm:text-sm text-[#4B5162] mt-0.5">
            {allowMutation
              ? 'Depoların anlık hacim doluluk oranlarını izleyin, mal girişi veya sevkiyat çıkışı için güvenli kapasite güncellemesi yapın.'
              : 'Tüm depoların anlık hacim doluluk oranları, boş alan durumu ve kritik stok uyarıları.'}
          </p>
        </div>

        <div className="flex items-center gap-4 bg-[#E8E5DD] border border-[#DAD6CC] rounded-lg px-4 py-3">
          <div>
            <div className="font-mono-code text-[10px] font-semibold uppercase text-[#4B5162]">Genel Doluluk</div>
            <div className="text-xl font-bold font-mono-code text-[#111318]">%{overallPercent}</div>
          </div>
          <div className="h-8 w-px bg-[#DAD6CC]" />
          <div>
            <div className="font-mono-code text-[10px] font-semibold uppercase text-[#4B5162]">Boş Hacim</div>
            <div className="text-xl font-bold font-mono-code text-[#15803D]">
              {Math.round(totalAvail * 10) / 10} m³
            </div>
          </div>
          <div className="h-8 w-px bg-[#DAD6CC]" />
          <div>
            <div className="font-mono-code text-[10px] font-semibold uppercase text-[#4B5162]">Kritik Depo</div>
            <div className="text-xl font-bold font-mono-code text-[#C81E1E]">{criticalCount}</div>
          </div>
        </div>
      </div>

      {feedback && (
        <div
          className={`p-4 rounded-xl border text-sm font-semibold flex items-center justify-between gap-3 ${
            feedback.type === 'ok'
              ? 'bg-emerald-50 border-emerald-300 text-emerald-900'
              : 'bg-red-50 border-red-300 text-red-800'
          }`}
        >
          <span className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            {feedback.text}
          </span>
          <button
            type="button"
            onClick={() => setFeedback(null)}
            className="p-1 hover:opacity-70 cursor-pointer"
            aria-label="Bildirimi kapat"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {inventoryAlerts.length > 0 && (
        <div className="bg-red-50 border border-red-200 rounded-2xl p-4 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs font-extrabold uppercase tracking-wider text-red-800 flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4" /> Kritik Stok Eşiği Altındaki Kalemler ·{' '}
              {inventoryAlerts.length} Uyarı
            </div>
            <span className="text-[11px] font-semibold text-red-700">
              %20 kullanılabilir stok eşiğinin altındaki kalemler otomatik izlenir
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-2.5">
            {inventoryAlerts.map((alert) => {
              const sevMeta = getAlertSeverityMeta(alert.severity);
              return (
                <div
                  key={alert.stock_item_id}
                  className="bg-white rounded-xl border border-red-200 p-3 flex items-start justify-between gap-2 text-xs"
                >
                  <div className="space-y-0.5">
                    <div className="font-extrabold text-slate-900">{alert.item_name}</div>
                    <div className="text-slate-600">{alert.warehouse_name}</div>
                    <div className="text-[11px] text-slate-500">
                      Kalan: <strong>{alert.available_quantity} {alert.unit}</strong> · Oran{' '}
                      <strong>%{Math.round(alert.stock_ratio_percent)}</strong>
                    </div>
                  </div>
                  <span
                    className={`px-2 py-0.5 rounded-full text-[10px] font-extrabold border shrink-0 ${sevMeta.badgeClass}`}
                  >
                    {sevMeta.label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {warehouses.map((wh) => {
          const sev = getOccupancySeverity(wh.occupancy_percent);
          const liveAlerts = alertsByWarehouse.get(wh.id) ?? [];
          const fallbackAlerts = wh.low_stock_alerts ?? [];
          const hasAlerts = liveAlerts.length > 0 || fallbackAlerts.length > 0;
          const tierLabel = WAREHOUSE_TIER_LABELS[wh.tier] ?? wh.tier;

          return (
            <div
              key={wh.id}
              className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-5 flex flex-col justify-between space-y-4"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                      {tierLabel}
                    </span>
                    <h2 className="text-base font-extrabold text-slate-900 leading-snug mt-0.5">
                      {wh.name}
                    </h2>
                    {wh.zone_name && (
                      <p className="text-xs text-slate-500 mt-0.5">{wh.zone_name}</p>
                    )}
                  </div>
                  <span
                    className={`px-2.5 py-1 rounded-full text-[11px] font-extrabold border shrink-0 ${sev.badgeClass}`}
                  >
                    {sev.label}
                  </span>
                </div>

                <div className="space-y-1.5">
                  <div className="flex items-baseline justify-between">
                    <span className="text-xs font-bold text-slate-600">Hacim Doluluk Oranı</span>
                    <span className="text-lg font-extrabold text-slate-900">
                      %{wh.occupancy_percent}
                    </span>
                  </div>
                  <div className="w-full h-3.5 rounded-full bg-slate-100 border border-slate-200 overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all ${sev.barClass}`}
                      style={{ width: `${Math.min(100, wh.occupancy_percent)}%` }}
                    />
                  </div>
                  <div className="flex items-center justify-between text-xs text-slate-600 pt-0.5">
                    <span>
                      Kullanılan: <strong>{wh.used_capacity_m3} m³</strong>
                    </span>
                    <span>
                      Boş: <strong className="text-[#16A34A]">{wh.available_capacity_m3} m³</strong>{' '}
                      / {wh.max_capacity_m3} m³
                    </span>
                  </div>
                </div>

                {wh.categories_present && wh.categories_present.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {wh.categories_present.map((cat) => (
                      <span
                        key={cat}
                        className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-[11px] font-semibold"
                      >
                        {getCategoryMeta(cat).shortLabel}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="pt-3 border-t border-slate-100 space-y-3">
                {hasAlerts ? (
                  <div className="p-3 rounded-xl bg-red-50 border border-red-200 space-y-1">
                    <div className="text-xs font-extrabold text-red-800 flex items-center gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5" /> Kritik Stok Uyarısı
                    </div>
                    {liveAlerts.length > 0
                      ? liveAlerts.map((alert) => (
                          <div key={alert.stock_item_id} className="text-xs text-red-700 font-medium">
                            • {alert.item_name} · {alert.available_quantity} {alert.unit} kaldı · %
                            {Math.round(alert.stock_ratio_percent)}
                          </div>
                        ))
                      : fallbackAlerts.map((alertText) => (
                          <div key={alertText} className="text-xs text-red-700 font-medium">
                            • {alertText}
                          </div>
                        ))}
                  </div>
                ) : (
                  <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs font-bold text-emerald-800 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#16A34A]" /> Tüm kritik kalemler
                    güvenli stok seviyesinde
                  </div>
                )}

                {allowMutation && (
                  <div className="grid grid-cols-2 gap-2">
                    <button
                      type="button"
                      onClick={() => openCapacityModal(wh, 'reserve')}
                      className="min-h-[40px] px-3 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
                    >
                      <ArrowDownToLine className="w-3.5 h-3.5" /> Hacim Ekle
                    </button>
                    <button
                      type="button"
                      onClick={() => openCapacityModal(wh, 'release')}
                      className="min-h-[40px] px-3 rounded-lg border border-[#DAD6CC] bg-white hover:border-[#111318] text-[#111318] text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
                    >
                      <ArrowUpFromLine className="w-3.5 h-3.5" /> Hacim Boşalt
                    </button>
                  </div>
                )}

                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span className="inline-flex items-center gap-1">
                    <Layers className="w-3 h-3" />{' '}
                    {allowMutation ? 'Kapasite Güncelleme Yetkili' : 'Salt-Okunur Özet'}
                  </span>
                  <span className="font-mono-code">
                    {Number(wh.latitude).toFixed(3)}, {Number(wh.longitude).toFixed(3)}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {modalState && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            aria-label="Pencereyi kapat"
            onClick={() => setModalState(null)}
            className="fixed inset-0 bg-[#0B0D12]/75 backdrop-blur-xs cursor-default"
          />
          <div className="relative z-10 bg-[#FAF9F6] rounded-xl shadow-2xl border border-[#DAD6CC] max-w-md w-full overflow-hidden">
            <div className="bg-[#111318] text-[#FAF9F6] px-6 py-4 flex items-center justify-between border-b border-white/10">
              <div className="flex items-center gap-2.5">
                {modalState.action === 'reserve' ? (
                  <ArrowDownToLine className="w-5 h-5 text-sky-400" />
                ) : (
                  <ArrowUpFromLine className="w-5 h-5 text-emerald-400" />
                )}
                <div>
                  <h2 className="font-extrabold text-base">
                    {modalState.action === 'reserve'
                      ? 'Depoya Hacim Ekle'
                      : 'Depodan Hacim Boşalt'}
                  </h2>
                  <p className="text-xs text-slate-400">{modalState.warehouse.name}</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setModalState(null)}
                className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white cursor-pointer"
                aria-label="Kapat"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSubmitMutation} className="p-6 space-y-4">
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 grid grid-cols-2 gap-3 text-xs">
                <div>
                  <div className="text-slate-500 font-semibold">Kullanılan Hacim</div>
                  <div className="text-base font-extrabold text-slate-900">
                    {modalState.warehouse.used_capacity_m3} m³
                  </div>
                </div>
                <div>
                  <div className="text-slate-500 font-semibold">Mevcut Boş Alan</div>
                  <div className="text-base font-extrabold text-[#16A34A]">
                    {modalState.warehouse.available_capacity_m3} m³
                  </div>
                </div>
              </div>

              {modalError && (
                <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs font-semibold text-red-700">
                  {modalError}
                </div>
              )}

              <div>
                <label
                  htmlFor="capacity-volume-input"
                  className="block text-xs font-bold text-slate-600 mb-1.5"
                >
                  Hacim Miktarı · m³
                </label>
                <input
                  id="capacity-volume-input"
                  type="number"
                  step="0.5"
                  min="0.5"
                  required
                  value={volumeInput}
                  onChange={(e) => setVolumeInput(e.target.value)}
                  className="w-full h-11 px-3.5 rounded-xl border border-slate-300 text-sm font-bold"
                />
              </div>

              <div>
                <label
                  htmlFor="capacity-reason-input"
                  className="block text-xs font-bold text-slate-600 mb-1.5"
                >
                  İşlem Açıklaması
                </label>
                <input
                  id="capacity-reason-input"
                  type="text"
                  required
                  value={reasonInput}
                  onChange={(e) => setReasonInput(e.target.value)}
                  placeholder="Örn. Tır boşaltımı veya sevkiyat çıkışı"
                  className="w-full h-11 px-3.5 rounded-xl border border-slate-300 text-sm"
                />
              </div>

              <div className="flex items-center justify-end gap-2.5 pt-2">
                <button
                  type="button"
                  onClick={() => setModalState(null)}
                  className="min-h-[44px] px-4 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 font-bold text-sm cursor-pointer"
                >
                  Vazgeç
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className={`min-h-[44px] px-5 rounded-lg text-white font-semibold text-sm transition-colors disabled:opacity-50 cursor-pointer ${
                    modalState.action === 'reserve'
                      ? 'bg-[#111318] hover:bg-[#1E222B]'
                      : 'bg-[#15803D] hover:bg-emerald-800'
                  }`}
                >
                  {submitButtonLabel}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
