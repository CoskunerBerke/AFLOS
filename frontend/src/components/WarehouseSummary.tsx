import React from 'react';
import { AlertTriangle, Building2, CheckCircle2, Layers } from 'lucide-react';
import type { WarehouseCapacityResponse } from '../types/api';
import { WAREHOUSE_TIER_LABELS, getCategoryMeta, getOccupancySeverity } from '../utils/triage';

interface WarehouseSummaryProps {
  warehouses: WarehouseCapacityResponse[];
}

export const WarehouseSummary: React.FC<WarehouseSummaryProps> = ({ warehouses }) => {
  const totalMax = warehouses.reduce((sum, w) => sum + Number(w.max_capacity_m3), 0);
  const totalUsed = warehouses.reduce((sum, w) => sum + Number(w.used_capacity_m3), 0);
  const totalAvail = warehouses.reduce((sum, w) => sum + Number(w.available_capacity_m3), 0);
  const overallPercent = totalMax > 0 ? Math.round((totalUsed / totalMax) * 1000) / 10 : 0;
  const criticalCount = warehouses.filter((w) => w.occupancy_percent >= 85).length;

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#2563EB] mb-1">
            <Building2 className="w-4 h-4" /> Depo Kapasite ve Stok Özeti
          </div>
          <h1 className="text-xl font-extrabold text-slate-900">
            Bölgesel Lojistik Depolar ve Doluluk Durumu
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Tüm depoların anlık hacim doluluk oranları, boş alan durumu ve kritik stok uyarıları.
          </p>
        </div>

        <div className="flex items-center gap-4 bg-slate-50 border border-slate-200 rounded-xl px-4 py-3">
          <div>
            <div className="text-[11px] font-bold uppercase text-slate-500">Genel Doluluk</div>
            <div className="text-xl font-extrabold text-slate-900">%{overallPercent}</div>
          </div>
          <div className="h-8 w-px bg-slate-200" />
          <div>
            <div className="text-[11px] font-bold uppercase text-slate-500">Boş Hacim</div>
            <div className="text-xl font-extrabold text-[#16A34A]">{totalAvail} m³</div>
          </div>
          <div className="h-8 w-px bg-slate-200" />
          <div>
            <div className="text-[11px] font-bold uppercase text-slate-500">Kritik Depo</div>
            <div className="text-xl font-extrabold text-[#DC2626]">{criticalCount}</div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {warehouses.map((wh) => {
          const sev = getOccupancySeverity(wh.occupancy_percent);
          const hasAlerts = (wh.low_stock_alerts?.length ?? 0) > 0;
          const tierLabel = WAREHOUSE_TIER_LABELS[wh.tier] ?? wh.tier;

          return (
            <div
              key={wh.id}
              className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 flex flex-col justify-between space-y-4"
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

              <div className="pt-3 border-t border-slate-100">
                {hasAlerts ? (
                  <div className="p-3 rounded-xl bg-red-50 border border-red-200 space-y-1">
                    <div className="text-xs font-extrabold text-red-800 flex items-center gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5" /> Kritik Stok Uyarısı
                    </div>
                    {wh.low_stock_alerts?.map((alertText) => (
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
                <div className="mt-2.5 flex items-center justify-between text-[11px] text-slate-400">
                  <span className="inline-flex items-center gap-1">
                    <Layers className="w-3 h-3" /> Salt-Okunur Özet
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
    </div>
  );
};
