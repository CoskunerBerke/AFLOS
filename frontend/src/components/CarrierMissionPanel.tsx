import React, { useMemo, useState } from 'react';
import {
  CheckCircle2,
  MapPin,
  Navigation,
  PackageCheck,
  ShieldCheck,
} from 'lucide-react';
import type { DispatchResponse, ShipmentStatus } from '../types/api';
import { apiClient } from '../services/apiClient';
import { SHIPMENT_STATUS_LABELS, formatRelativeTime } from '../utils/triage';
import { useAuth } from '../context/AuthContext';

interface CarrierMissionPanelProps {
  dispatches: DispatchResponse[];
  onDataChanged: () => void;
}

export const CarrierMissionPanel: React.FC<CarrierMissionPanelProps> = ({
  dispatches,
  onDataChanged,
}) => {
  const { user } = useAuth();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [proofHashById, setProofHashById] = useState<Record<string, string>>({});
  const [noteById, setNoteById] = useState<Record<string, string>>({});

  // Strict RBAC parity: CARRIER strictly sees only their own assigned missions
  const visibleMissions = useMemo(() => {
    if (user?.role === 'CARRIER') {
      return dispatches.filter((d) => d.carrier_id === user.id);
    }
    return dispatches;
  }, [dispatches, user]);

  const handleTransition = async (mission: DispatchResponse, nextStatus: ShipmentStatus) => {
    setBusyId(mission.id);
    setStatusMessage(null);
    setErrorMessage(null);

    const defaultCode = `${(mission.vehicle_plate ?? 'AFLOS').replace(/\s+/g, '')}-TESLIM-OK`;
    const proofHash = (proofHashById[mission.id] ?? defaultCode).trim();
    const note = noteById[mission.id]?.trim();

    try {
      await apiClient.updateMissionStatus(mission.id, {
        status: nextStatus,
        note:
          note ||
          (nextStatus === 'EN_ROUTE' || nextStatus === 'IN_TRANSIT'
            ? 'Araç ikmal koridoruna çıktı.'
            : 'Yardım malzemeleri saha sorumlusuna eksiksiz teslim edildi.'),
        ...(nextStatus === 'DELIVERED'
          ? {
              proof_method: 'PLATE_CODE',
              proof_hash: proofHash.length >= 4 ? proofHash : defaultCode,
            }
          : {}),
      });
      setStatusMessage(
        `${mission.vehicle_plate ?? mission.id.slice(0, 8)} plakalı görev "${
          SHIPMENT_STATUS_LABELS[nextStatus].label
        }" olarak güncellendi.`
      );
      onDataChanged();
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Durum güncellenemedi.');
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 mb-1.5">
            <span className="w-6 h-px bg-[#C81E1E]" />
            <span className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-[#4B5162]">
              {user?.role === 'CARRIER'
                ? 'Sürücü Görev Paneli'
                : 'Sevkiyat ve Saha Teslimat Takibi'}
            </span>
          </div>
          <h1 className="text-xl font-bold text-[#111318] tracking-tight">
            {user?.role === 'CARRIER'
              ? 'Size Atanan Sevk Görevleri'
              : 'Aktif Sevkiyatlar ve Teslimat Durumları'}
          </h1>
          <p className="text-xs sm:text-sm text-[#4B5162] mt-0.5">
            Çıkış deposu, hedef bölge ve yük listesini inceleyip yola çıkış veya teslimat onayı
            bildirin.
          </p>
        </div>
      </div>

      {statusMessage && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-300 text-emerald-900 text-sm font-semibold flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {statusMessage}
        </div>
      )}

      {errorMessage && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm font-semibold">
          {errorMessage}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {visibleMissions.map((mission) => {
          const stInfo = SHIPMENT_STATUS_LABELS[mission.status] ?? {
            label: mission.status,
            className: 'bg-slate-100 text-slate-700 border-slate-200',
          };
          const canStartTransit = mission.status === 'ASSIGNED' || mission.status === 'CONFIRMED';
          const canDeliver = mission.status === 'IN_TRANSIT' || mission.status === 'EN_ROUTE';

          const defaultCode = `${(mission.vehicle_plate ?? 'AFLOS').replace(/\s+/g, '')}-TESLIM-OK`;
          const proofHash = proofHashById[mission.id] ?? defaultCode;

          return (
            <div
              key={mission.id}
              className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] overflow-hidden flex flex-col"
            >
              <div className="px-5 py-4 bg-[#111318] text-[#FAF9F6] flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="px-2.5 py-1 rounded-md bg-[#FAF9F6] text-[#111318] font-mono-code font-bold text-sm">
                    {mission.vehicle_plate ?? 'PLAKA YOK'}
                  </div>
                  <div className="leading-tight">
                    <div className="text-sm font-semibold">{mission.carrier_name ?? 'Atanan Sürücü'}</div>
                    <div className="text-[11px] text-white/50">
                      Güncelleme: {formatRelativeTime(mission.updated_at)}
                    </div>
                  </div>
                </div>

                <span
                  className={`px-2.5 py-1 rounded-md text-xs font-bold border ${stInfo.className}`}
                >
                  {stInfo.label}
                </span>
              </div>

              <div className="p-5 space-y-4 flex-1">
                <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2 text-xs sm:text-sm">
                  <div className="flex items-start gap-2">
                    <MapPin className="w-4 h-4 text-[#2563EB] shrink-0 mt-0.5" />
                    <div>
                      <span className="text-slate-500 font-semibold">Çıkış Deposu: </span>
                      <span className="font-bold text-slate-900">
                        {mission.source_warehouse_name ?? 'Bölge Lojistik Deposu'}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-start gap-2">
                    <Navigation className="w-4 h-4 text-[#DC2626] shrink-0 mt-0.5" />
                    <div>
                      <span className="text-slate-500 font-semibold">Hedef Afet Bölgesi: </span>
                      <span className="font-bold text-slate-900">
                        {mission.target_zone_name ?? mission.target_zone_id}
                      </span>
                    </div>
                  </div>
                </div>

                {mission.items.length > 0 && (
                  <div>
                    <div className="text-xs font-bold uppercase text-slate-500 mb-1.5">
                      Yük Listesi · {mission.items.length} kalem
                    </div>
                    <div className="space-y-1.5">
                      {mission.items.map((item) => (
                        <div
                          key={item.id}
                          className="px-3 py-2 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between text-xs"
                        >
                          <span className="font-semibold text-slate-800">
                            {item.item_name ?? 'Yardım Malzemesi'}
                          </span>
                          <span className="font-extrabold text-slate-900">
                            {item.pledged_quantity} {item.unit ?? 'adet'}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {mission.note && (
                  <p className="text-xs text-slate-600 bg-blue-50/60 border border-blue-100 rounded-xl p-3">
                    <strong>Saha Notu:</strong> {mission.note}
                  </p>
                )}

                {mission.status === 'DELIVERED' ? (
                  <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-900 flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold flex items-center gap-1.5">
                      <PackageCheck className="w-4 h-4 text-[#16A34A]" /> Teslimat Tamamlandı
                    </span>
                    {mission.proof_hash && (
                      <span className="font-mono-code font-bold bg-white px-2 py-0.5 rounded border border-emerald-200">
                        {mission.proof_hash}
                      </span>
                    )}
                  </div>
                ) : (
                  <div className="pt-3 border-t border-slate-200 space-y-3">
                    {canDeliver && (
                      <div>
                        <label
                          htmlFor={`proof-code-${mission.id}`}
                          className="block text-[11px] font-bold text-[#4B5162] mb-1 flex items-center gap-1"
                        >
                          <ShieldCheck className="w-3.5 h-3.5 text-[#15803D]" /> Plaka ve Teslimat
                          Doğrulama Kodu
                        </label>
                        <input
                          id={`proof-code-${mission.id}`}
                          type="text"
                          value={proofHash}
                          onChange={(e) =>
                            setProofHashById((prev) => ({
                              ...prev,
                              [mission.id]: e.target.value,
                            }))
                          }
                          className="w-full h-10 px-3 rounded-lg border border-[#DAD6CC] bg-white font-mono-code text-xs font-bold"
                        />
                      </div>
                    )}

                    <input
                      type="text"
                      value={noteById[mission.id] ?? ''}
                      onChange={(e) =>
                        setNoteById((prev) => ({ ...prev, [mission.id]: e.target.value }))
                      }
                      placeholder="Sürücü durum notu · isteğe bağlı"
                      className="w-full h-10 px-3 rounded-lg border border-slate-300 bg-white text-xs"
                    />

                    <div className="flex flex-wrap gap-2">
                      {canStartTransit && (
                        <button
                          type="button"
                          disabled={busyId === mission.id}
                          onClick={() => handleTransition(mission, 'EN_ROUTE')}
                          className="flex-1 min-h-[46px] px-4 rounded-xl bg-[#D97706] hover:bg-amber-700 text-white text-xs font-extrabold inline-flex items-center justify-center gap-1.5 cursor-pointer"
                        >
                          <Navigation className="w-4 h-4" /> Yola Çıktım
                        </button>
                      )}
                      {canDeliver && (
                        <button
                          type="button"
                          disabled={busyId === mission.id}
                          onClick={() => handleTransition(mission, 'DELIVERED')}
                          className="flex-1 min-h-[46px] px-4 rounded-xl bg-[#16A34A] hover:bg-emerald-700 text-white text-xs font-extrabold inline-flex items-center justify-center gap-1.5 cursor-pointer"
                        >
                          <PackageCheck className="w-4 h-4" /> Teslim Edildi
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
