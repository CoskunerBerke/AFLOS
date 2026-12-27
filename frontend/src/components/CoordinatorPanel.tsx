import React, { useMemo, useState } from 'react';
import {
  Check,
  CheckCircle2,
  Clock,
  Filter,
  Send,
  Truck,
  X,
} from 'lucide-react';
import type {
  AidCategory,
  AidRequestDetailOut,
  DispatchResponse,
  TimeSlotResponse,
  VehicleResponse,
  WarehouseCapacityResponse,
} from '../types/api';
import { apiClient } from '../services/apiClient';
import {
  AID_CATEGORIES,
  LIFECYCLE_LABELS,
  SHIPMENT_STATUS_LABELS,
  formatRelativeTime,
  formatVehicleType,
  getCategoryMeta,
  priorityToBand,
} from '../utils/triage';
import { SEEDED_TIME_SLOTS, SEEDED_VEHICLES, SEEDED_ZONES } from '../data/mockSeedData';

interface CoordinatorPanelProps {
  requests: AidRequestDetailOut[];
  warehouses: WarehouseCapacityResponse[];
  dispatches: DispatchResponse[];
  vehicles?: VehicleResponse[];
  timeSlots?: TimeSlotResponse[];
  onDataChanged: () => void;
}

function formatTimeSlotDisplay(slot: TimeSlotResponse): string {
  if (slot.starts_at && slot.ends_at) {
    const startDate = new Date(slot.starts_at);
    const endDate = new Date(slot.ends_at);
    if (!Number.isNaN(startDate.getTime()) && !Number.isNaN(endDate.getTime())) {
      const timeFmt = new Intl.DateTimeFormat('tr-TR', { hour: '2-digit', minute: '2-digit' });
      const quotaText = slot.has_capacity
        ? `${slot.available_slots}/${slot.max_vehicles} araç kotası boş`
        : 'Kota dolu';
      return `${timeFmt.format(startDate)} – ${timeFmt.format(endDate)} · ${slot.zone_name} · ${quotaText}`;
    }
  }
  return slot.label.replaceAll('(', '· ').replaceAll(')', '');
}

export const CoordinatorPanel: React.FC<CoordinatorPanelProps> = ({
  requests,
  warehouses,
  dispatches,
  vehicles = [],
  timeSlots = [],
  onDataChanged,
}) => {
  const [categoryFilter, setCategoryFilter] = useState<AidCategory | ''>('');
  const [stateFilter, setStateFilter] = useState<string>('ALL');
  const [busyId, setBusyId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const fleetOptions = useMemo(() => {
    if (vehicles.length > 0) return vehicles;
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
  }, [vehicles]);

  const slotOptions = useMemo(() => {
    if (timeSlots.length > 0) return timeSlots;
    return SEEDED_TIME_SLOTS.map((s) => ({
      id: s.id,
      zone_id: s.zone_id,
      zone_name: s.zone_name,
      zone_status: 'ACTIVE',
      starts_at: '',
      ends_at: '',
      max_vehicles: s.max_vehicles,
      assigned_vehicles: Math.max(0, s.max_vehicles - s.available_slots),
      available_slots: s.available_slots,
      has_capacity: s.available_slots > 0,
      label: s.label,
      version: 1,
    }));
  }, [timeSlots]);

  const [dispatchTarget, setDispatchTarget] = useState<AidRequestDetailOut | null>(null);
  const [selectedVehicleId, setSelectedVehicleId] = useState(fleetOptions[0]?.id ?? '');
  const [selectedSlotId, setSelectedSlotId] = useState(slotOptions[0]?.id ?? '');
  const [selectedWarehouseId, setSelectedWarehouseId] = useState(
    warehouses[0]?.id ?? '44653430-94a1-5ac7-9884-4a71608171ce'
  );
  const [creatingDispatch, setCreatingDispatch] = useState(false);

  const filteredRequests = useMemo(() => {
    return requests
      .filter((r) => (!categoryFilter ? true : r.category === categoryFilter))
      .filter((r) => (stateFilter === 'ALL' ? true : r.lifecycle_state === stateFilter))
      .sort((a, b) => (b.triage?.priority_score ?? 0) - (a.triage?.priority_score ?? 0));
  }, [requests, categoryFilter, stateFilter]);

  const targetZoneSlots = useMemo(() => {
    if (!dispatchTarget?.zone_id) return slotOptions.slice(0, 5);
    const matched = slotOptions.filter((s) => s.zone_id === dispatchTarget.zone_id);
    return matched.length > 0 ? matched : slotOptions.slice(0, 5);
  }, [dispatchTarget, slotOptions]);

  const handleOpenDispatchModal = (req: AidRequestDetailOut) => {
    setFeedback(null);
    const preferredVehicle = fleetOptions.find((v) => v.is_available) ?? fleetOptions[0];
    if (preferredVehicle) {
      setSelectedVehicleId(preferredVehicle.id);
    }
    const matchingWh = warehouses.find((w) => w.zone_id === req.zone_id) ?? warehouses[0];
    if (matchingWh) {
      setSelectedWarehouseId(matchingWh.id);
    }
    const matchingSlot =
      slotOptions.find((s) => s.zone_id === req.zone_id && s.has_capacity) ??
      slotOptions.find((s) => s.zone_id === req.zone_id) ??
      slotOptions[0];
    if (matchingSlot) {
      setSelectedSlotId(matchingSlot.id);
    }
    setDispatchTarget(req);
  };

  const handleReview = async (req: AidRequestDetailOut, decision: 'VERIFIED' | 'REJECTED') => {
    setBusyId(req.id);
    setFeedback(null);
    try {
      await apiClient.reviewAidRequest(req.id, {
        decision,
        reason:
          decision === 'VERIFIED'
            ? 'Koordinatör tarafından saha teyidi onaylandı.'
            : 'Mükerrer veya geçersiz talep.',
      });
      const code = req.tracking_code ?? req.id.slice(0, 8);
      setFeedback({
        type: 'ok',
        text:
          decision === 'VERIFIED'
            ? `${code} kodlu talep doğrulandı ve sevk için hazır.`
            : `${code} kodlu talep reddedildi.`,
      });
      onDataChanged();
    } catch (err) {
      setFeedback({
        type: 'err',
        text: err instanceof Error ? err.message : 'İşlem başarısız.',
      });
    } finally {
      setBusyId(null);
    }
  };

  const handleCreateDispatch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!dispatchTarget) return;
    setCreatingDispatch(true);
    setFeedback(null);
    try {
      const vehicle = fleetOptions.find((v) => v.id === selectedVehicleId) ?? fleetOptions[0];
      const created = await apiClient.createDispatch({
        vehicle_id: vehicle.id,
        carrier_id: vehicle.carrier_id,
        target_zone_id: dispatchTarget.zone_id ?? SEEDED_ZONES[0].id,
        time_slot_id: selectedSlotId,
        source_warehouse_id: selectedWarehouseId,
        aid_request_id: dispatchTarget.id,
        items: [],
      });
      setFeedback({
        type: 'ok',
        text: `Sevk emri oluşturuldu · Araç: ${created.vehicle_plate ?? vehicle.plate} · Sürücü: ${
          created.carrier_name ?? vehicle.carrier_name ?? 'Atandı'
        }`,
      });
      setDispatchTarget(null);
      onDataChanged();
    } catch (err) {
      setFeedback({
        type: 'err',
        text: err instanceof Error ? err.message : 'Sevk emri oluşturulamadı.',
      });
    } finally {
      setCreatingDispatch(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 mb-1.5">
            <span className="w-6 h-px bg-[#C81E1E]" />
            <span className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-[#4B5162]">
              Kriz Masası Koordinatör Merkezi
            </span>
          </div>
          <h1 className="text-xl font-bold text-[#111318] tracking-tight">
            Öncelikli Talep Kuyruğu ve Sevk Yönetimi
          </h1>
          <p className="text-xs sm:text-sm text-[#4B5162] mt-0.5">
            Gelen talepler aciliyet durumuna göre sıralanır. Doğrulanan her talep tek adımda araç ve
            sürücüye atanabilir.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Filter className="w-4 h-4 text-[#4B5162]" />
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value as AidCategory | '')}
            className="py-2 px-3 rounded-lg border border-[#DAD6CC] bg-white text-xs font-semibold text-[#111318]"
          >
            <option value="">Tüm Kategoriler</option>
            {AID_CATEGORIES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.shortLabel}
              </option>
            ))}
          </select>

          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            className="py-2 px-3 rounded-lg border border-[#DAD6CC] bg-white text-xs font-semibold text-[#111318]"
          >
            <option value="ALL">Tüm Durumlar · {requests.length}</option>
            <option value="PENDING">Onay Bekleyenler</option>
            <option value="VERIFIED">Doğrulananlar</option>
            <option value="DISPATCHED">Sevk Edilenler</option>
            <option value="DELIVERED">Teslim Edilenler</option>
          </select>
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
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 space-y-3">
          {filteredRequests.length === 0 ? (
            <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-slate-500 text-sm">
              Seçili filtrelere uygun yardım talebi bulunamadı.
            </div>
          ) : (
            filteredRequests.map((req) => {
              const score = req.triage?.priority_score ?? 50;
              const band = priorityToBand(score);
              const catMeta = getCategoryMeta(req.category);
              const isSelected = dispatchTarget?.id === req.id;

              return (
                <div
                  key={req.id}
                  className={`bg-white rounded-xl border p-4 sm:p-5 transition-colors ${
                    isSelected
                      ? 'border-[#111318] ring-2 ring-[#111318]/10'
                      : 'border-[#DAD6CC] hover:border-[#111318]/45'
                  }`}
                >
                  <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                    <div className="flex items-start gap-3.5">
                      <div
                        className="w-2.5 self-stretch rounded-full shrink-0"
                        style={{ backgroundColor: band.hex }}
                      />

                      <div className="space-y-1.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className="px-2.5 py-0.5 rounded-full text-[11px] font-extrabold text-white"
                            style={{ backgroundColor: band.hex }}
                          >
                            {band.labelTr}
                          </span>
                          <span className="font-extrabold text-sm sm:text-base text-slate-900">
                            {catMeta.label}
                          </span>
                          <span
                            className={`px-2 py-0.5 rounded-full text-[11px] font-bold border ${
                              LIFECYCLE_LABELS[req.lifecycle_state].className
                            }`}
                          >
                            {LIFECYCLE_LABELS[req.lifecycle_state].label}
                          </span>
                          {req.tracking_code && (
                            <span className="font-mono-code text-[11px] text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
                              {req.tracking_code}
                            </span>
                          )}
                        </div>

                        <p className="text-xs sm:text-sm text-slate-700">
                          {req.description || 'Açıklama belirtilmedi.'}
                        </p>

                        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
                          <span>
                            <strong>Bölge:</strong> {req.zone_name ?? 'Bölge atanmadı'}
                          </span>
                          <span>
                            <strong>{req.affected_people} kişi</strong>
                          </span>
                          {req.has_injured && (
                            <span className="text-red-700 font-bold">• Yaralı</span>
                          )}
                          {req.has_infants && (
                            <span className="text-amber-700 font-bold">• Bebek</span>
                          )}
                          {req.has_elderly && (
                            <span className="text-amber-700 font-bold">• Yaşlı</span>
                          )}
                          <span className="inline-flex items-center gap-1">
                            <Clock className="w-3 h-3" /> {formatRelativeTime(req.submitted_at)}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-row sm:flex-col items-stretch gap-2 shrink-0">
                      {req.review_status === 'PENDING_VERIFICATION' && (
                        <>
                          <button
                            type="button"
                            disabled={busyId === req.id}
                            onClick={() => handleReview(req, 'VERIFIED')}
                            className="min-h-[40px] px-3.5 rounded-xl bg-[#16A34A] hover:bg-emerald-700 text-white text-xs font-bold inline-flex items-center justify-center gap-1.5 cursor-pointer"
                          >
                            <Check className="w-3.5 h-3.5" /> Onayla
                          </button>
                          <button
                            type="button"
                            disabled={busyId === req.id}
                            onClick={() => handleReview(req, 'REJECTED')}
                            className="min-h-[40px] px-3.5 rounded-xl bg-white border border-red-300 text-red-700 hover:bg-red-50 text-xs font-bold inline-flex items-center justify-center gap-1.5 cursor-pointer"
                          >
                            <X className="w-3.5 h-3.5" /> Reddet
                          </button>
                        </>
                      )}

                      {req.lifecycle_state === 'VERIFIED' && (
                        <button
                          type="button"
                          onClick={() => handleOpenDispatchModal(req)}
                          className="min-h-[42px] px-4 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] text-xs font-semibold inline-flex items-center justify-center gap-1.5 cursor-pointer transition-colors"
                        >
                          <Truck className="w-3.5 h-3.5" /> Sevk Emri Aç
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Right Sidebar: Recent Dispatches & Quick Summary */}
        <div className="lg:col-span-4 space-y-5">
          <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-5 sticky top-24 space-y-4">
            <div className="flex items-center gap-2 text-[#111318]">
              <Send className="w-4 h-4 text-[#C81E1E]" />
              <h2 className="text-base font-bold">Son Sevk Emirleri · {dispatches.length}</h2>
            </div>
            <p className="text-xs text-slate-500">
              Yeni sevk başlatmak için soldaki herhangi bir talebin yanındaki{' '}
              <strong className="text-slate-800">“Sevk Emri Aç”</strong> butonuna tıklayın.
            </p>

            <div className="space-y-2.5 max-h-[460px] overflow-y-auto pr-1">
              {dispatches.map((d) => (
                <div
                  key={d.id}
                  className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono-code font-extrabold text-slate-900">
                      {d.vehicle_plate ?? 'Araç'}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                        SHIPMENT_STATUS_LABELS[d.status]?.className ??
                        'bg-slate-100 text-slate-700 border-slate-200'
                      }`}
                    >
                      {SHIPMENT_STATUS_LABELS[d.status]?.label ?? d.status}
                    </span>
                  </div>
                  <div className="font-bold text-slate-800">
                    {d.target_zone_name ?? 'Hedef Bölge'}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Sürücü: {d.carrier_name ?? 'Atandı'} · {formatRelativeTime(d.updated_at)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Instant Dispatch Order Modal — always opens front-and-center on every screen size */}
      {dispatchTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <button
            type="button"
            aria-label="Pencereyi kapat"
            onClick={() => setDispatchTarget(null)}
            className="fixed inset-0 bg-[#0B0D12]/75 backdrop-blur-xs cursor-default"
          />
          <div className="relative z-10 bg-white rounded-xl shadow-2xl border border-[#DAD6CC] max-w-lg w-full overflow-hidden">
            <div className="bg-[#111318] text-[#FAF9F6] px-6 py-4 flex items-center justify-between border-b border-white/10">
              <div className="flex items-center gap-2.5">
                <Truck className="w-5 h-5 text-[#E53935]" />
                <div>
                  <h2 className="font-bold text-base">Sevk Emri Oluştur</h2>
                  <p className="text-xs text-white/55">
                    Araç, çıkış deposu ve hedef bölge varış zaman dilimini seçin
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setDispatchTarget(null)}
                className="p-1.5 rounded-lg hover:bg-white/10 text-white/60 hover:text-white cursor-pointer"
                aria-label="Kapat"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateDispatch} className="p-6 space-y-4">
              <div className="p-3.5 rounded-xl bg-blue-50 border border-blue-200 space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-extrabold text-[#2563EB]">
                    {priorityToBand(dispatchTarget.triage?.priority_score ?? 50).labelTr}
                  </span>
                  {dispatchTarget.tracking_code && (
                    <span className="font-mono-code text-[11px] font-bold text-slate-600">
                      {dispatchTarget.tracking_code}
                    </span>
                  )}
                </div>
                <div className="text-sm font-extrabold text-slate-900">
                  {getCategoryMeta(dispatchTarget.category).label} ·{' '}
                  {dispatchTarget.affected_people} kişi
                </div>
                <div className="text-xs text-slate-600">
                  {dispatchTarget.zone_name} · {dispatchTarget.description}
                </div>
              </div>

              <div>
                <label
                  htmlFor="dispatch-vehicle-select"
                  className="block text-xs font-bold text-slate-600 mb-1.5"
                >
                  Atanacak Araç ve Sürücü
                </label>
                <select
                  id="dispatch-vehicle-select"
                  value={selectedVehicleId}
                  onChange={(e) => setSelectedVehicleId(e.target.value)}
                  className="w-full py-2.5 px-3 rounded-xl border border-slate-300 bg-white text-sm font-semibold"
                >
                  {fleetOptions.map((v) => {
                    const typeText = formatVehicleType(v.vehicle_type);
                    const capText = typeText.includes('m³') ? typeText : `${typeText} · ${v.capacity_m3} m³`;
                    const statusSuffix = v.is_available ? 'Müsait' : 'Görevde';
                    return (
                      <option key={v.id} value={v.id}>
                        {v.plate} · {v.carrier_name ?? 'Sürücü'} · {capText} · {statusSuffix}
                      </option>
                    );
                  })}
                </select>
              </div>

              <div>
                <label
                  htmlFor="dispatch-warehouse-select"
                  className="block text-xs font-bold text-slate-600 mb-1.5"
                >
                  Çıkış Yapılacak Kaynak Depo
                </label>
                <select
                  id="dispatch-warehouse-select"
                  value={selectedWarehouseId}
                  onChange={(e) => setSelectedWarehouseId(e.target.value)}
                  className="w-full py-2.5 px-3 rounded-xl border border-slate-300 bg-white text-sm font-semibold"
                >
                  {warehouses.map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.name} · Doluluk %{w.occupancy_percent}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label
                  htmlFor="dispatch-slot-select"
                  className="block text-xs font-bold text-slate-600 mb-1.5"
                >
                  Hedef Bölge Varış Zaman Dilimi
                </label>
                <select
                  id="dispatch-slot-select"
                  value={selectedSlotId}
                  onChange={(e) => setSelectedSlotId(e.target.value)}
                  className="w-full py-2.5 px-3 rounded-xl border border-slate-300 bg-white text-sm font-semibold"
                >
                  {targetZoneSlots.map((s) => (
                    <option key={s.id} value={s.id} disabled={!s.has_capacity}>
                      {formatTimeSlotDisplay(s)}
                    </option>
                  ))}
                </select>
                <p className="text-[11px] text-slate-500 mt-1">
                  Teslimat noktasında araç yığılmasını önlemek için hedef bölgenin boş varış kotası
                  rezerve edilir.
                </p>
              </div>

              <div className="flex items-center justify-end gap-2.5 pt-2">
                <button
                  type="button"
                  onClick={() => setDispatchTarget(null)}
                  className="min-h-[46px] px-4 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 font-bold text-sm cursor-pointer"
                >
                  Vazgeç
                </button>
                <button
                  type="submit"
                  disabled={creatingDispatch}
                  className="min-h-[46px] px-6 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] font-semibold text-sm inline-flex items-center justify-center gap-2 transition-colors disabled:opacity-50 cursor-pointer"
                >
                  <Truck className="w-4 h-4" />
                  {creatingDispatch ? 'Oluşturuluyor...' : 'Sevk Emrini Onayla'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
