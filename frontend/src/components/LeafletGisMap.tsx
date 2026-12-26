import React, { useCallback, useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import {
  AlertOctagon,
  Building2,
  EyeOff,
  Filter,
  Layers,
  MapPinPlus,
  RefreshCw,
  ShieldAlert,
} from 'lucide-react';
import type { AidCategory, MapLayersResponse } from '../types/api';
import { apiClient } from '../services/apiClient';
import { AID_CATEGORIES, WAREHOUSE_TIER_LABELS, getCategoryMeta, priorityToBand } from '../utils/triage';
import { useAuth } from '../context/AuthContext';
import { canAccessTab } from '../utils/rbac';

interface LeafletGisMapProps {
  refreshTrigger: number;
  onReportAtCoords: (coords: { lat: number; lng: number }) => void;
  onGoToCoordinator: () => void;
}

function getWarehousePinColor(occupancyPercent: number): string {
  if (occupancyPercent >= 85) return '#DC2626';
  if (occupancyPercent >= 65) return '#D97706';
  return '#16A34A';
}

function addAidZoneLayer(
  group: L.LayerGroup,
  lat: number,
  lng: number,
  props: Record<string, unknown>,
  onPick: (coords: { lat: number; lng: number }) => void,
  isPickMode: () => boolean
): void {
  const circle = L.circle([lat, lng], {
    radius: 18000,
    color: '#2563EB',
    weight: 1.5,
    dashArray: '6 4',
    fillColor: '#3B82F6',
    fillOpacity: 0.08,
  })
    .bindPopup(
      `<div style="min-width:190px;font-family:Inter,sans-serif;">
        <div style="font-size:11px;font-weight:700;color:#2563EB;text-transform:uppercase;">Koordinasyon Bölgesi</div>
        <div style="font-size:14px;font-weight:800;color:#0F172A;margin-top:2px;">${String(props.name ?? '')}</div>
        <div style="font-size:12px;color:#475569;margin-top:4px;">Afet Türü: <b>${String(props.disaster_type ?? 'Deprem')}</b></div>
      </div>`
    )
    .on('click', (e: L.LeafletMouseEvent) => {
      if (isPickMode()) {
        circle.closePopup();
        onPick({ lat: e.latlng.lat, lng: e.latlng.lng });
      }
    });
  circle.addTo(group);
}

function addWarehouseLayer(
  group: L.LayerGroup,
  lat: number,
  lng: number,
  props: Record<string, unknown>
): void {
  const occ = Number(props.occupancy_percent ?? 0);
  const bgColor = getWarehousePinColor(occ);
  const tierLabel = WAREHOUSE_TIER_LABELS[String(props.tier ?? '')] ?? 'Lojistik Depo';

  const icon = L.divIcon({
    className: '',
    html: `<div style="width:32px;height:32px;border-radius:8px;background:#0F172A;border:2.5px solid ${bgColor};color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:11px;box-shadow:0 3px 10px rgba(0,0,0,0.35);">D</div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 16],
  });

  L.marker([lat, lng], { icon })
    .bindPopup(
      `<div style="min-width:220px;font-family:Inter,sans-serif;">
        <div style="font-size:11px;font-weight:700;color:${bgColor};text-transform:uppercase;">${tierLabel}</div>
        <div style="font-size:14px;font-weight:800;color:#0F172A;margin-top:2px;">${String(props.name ?? '')}</div>
        <div style="margin-top:8px;background:#E2E8F0;height:8px;border-radius:99px;overflow:hidden;">
          <div style="width:${Math.min(100, occ)}%;background:${bgColor};height:100%;"></div>
        </div>
        <div style="font-size:12px;color:#334155;margin-top:6px;">
          Doluluk: <b>%${occ}</b> · ${String(props.used_capacity_m3 ?? 0)} / ${String(props.max_capacity_m3 ?? 0)} m³<br/>
          Boş Hacim: <b>${String(props.available_capacity_m3 ?? 0)} m³</b>
        </div>
      </div>`
    )
    .addTo(group);
}

function addAidRequestLayer(
  group: L.LayerGroup,
  lat: number,
  lng: number,
  props: Record<string, unknown>
): void {
  const score = Number(props.priority_score ?? 50);
  const bandInfo = priorityToBand(score);
  const pulse = bandInfo.band === 'CRITICAL' ? 'aflos-pulse-marker' : '';
  const catMeta = getCategoryMeta(String(props.category ?? 'WATER'));

  const icon = L.divIcon({
    className: '',
    html: `<div class="${pulse}" style="width:24px;height:24px;border-radius:9999px;background:${bandInfo.hex};border:2.5px solid #fff;box-shadow:0 3px 8px rgba(0,0,0,0.3);"></div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });

  const badges: string[] = [];
  if (props.has_injured) badges.push('Yaralı');
  if (props.has_infants) badges.push('Bebek');
  if (props.has_elderly) badges.push('Yaşlı');

  L.marker([lat, lng], { icon })
    .bindPopup(
      `<div style="min-width:220px;font-family:Inter,sans-serif;">
        <div style="font-size:11px;font-weight:800;color:${bandInfo.hex};text-transform:uppercase;">${bandInfo.labelTr}</div>
        <div style="font-size:14px;font-weight:800;color:#0F172A;margin-top:2px;">${catMeta.label}</div>
        <div style="font-size:12px;color:#334155;margin-top:4px;">${String(props.description ?? props.zone_name ?? '')}</div>
        <div style="font-size:11px;color:#475569;margin-top:6px;">
          <b>${String(props.affected_people ?? 1)} kişi</b>${badges.length > 0 ? ` · ${badges.join(' · ')}` : ''}
        </div>
      </div>`
    )
    .addTo(group);
}

export const LeafletGisMap: React.FC<LeafletGisMapProps> = ({
  refreshTrigger,
  onReportAtCoords,
  onGoToCoordinator,
}) => {
  const { user } = useAuth();
  const canSubmitRequest = canAccessTab(user?.role, 'request');
  const canOpenCoordinator = canAccessTab(user?.role, 'coordinator');
  const isCitizen = user?.role === 'REPORTER';

  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);

  const [mapData, setMapData] = useState<MapLayersResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const [showRequests, setShowRequests] = useState(true);
  const [showWarehouses, setShowWarehouses] = useState(true);
  const [showZones, setShowZones] = useState(true);
  const [categoryFilter, setCategoryFilter] = useState<AidCategory | ''>('');
  const [onlyCritical, setOnlyCritical] = useState(false);
  const [privacyBlur, setPrivacyBlur] = useState(isCitizen);
  const [pickMode, setPickMode] = useState(false);

  const pickModeRef = useRef(pickMode);
  pickModeRef.current = pickMode;

  const onReportAtCoordsRef = useRef(onReportAtCoords);
  onReportAtCoordsRef.current = onReportAtCoords;

  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;
    const container = map.getContainer();
    container.style.cursor = pickMode ? 'crosshair' : '';
    map.invalidateSize();
  }, [pickMode]);

  const fetchLayers = useCallback(async () => {
    setLoading(true);
    const activeLayers: string[] = [];
    if (showRequests) activeLayers.push('requests');
    if (showWarehouses) activeLayers.push('warehouses');
    if (showZones) activeLayers.push('zones');

    try {
      const data = await apiClient.getMapLayers({
        layers: activeLayers.length > 0 ? activeLayers.join(',') : 'zones',
        category: categoryFilter,
        min_priority: onlyCritical ? 75 : 0,
        privacy_blur: privacyBlur,
      });
      setMapData(data);
    } finally {
      setLoading(false);
    }
  }, [showRequests, showWarehouses, showZones, categoryFilter, onlyCritical, privacyBlur]);

  useEffect(() => {
    fetchLayers();
  }, [fetchLayers, refreshTrigger]);

  useEffect(() => {
    const host = mapContainerRef.current;
    if (!host || mapInstanceRef.current) return;

    // Create an unmanaged child DOM element so React NEVER mutates Leaflet's className
    host.innerHTML = '';
    const mapEl = document.createElement('div');
    mapEl.style.width = '100%';
    mapEl.style.height = '100%';
    host.appendChild(mapEl);

    const map = L.map(mapEl, {
      center: [37.18, 36.85],
      zoom: 8,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap | AFLOS',
      maxZoom: 18,
    }).addTo(map);

    const group = L.layerGroup().addTo(map);

    map.on('click', (e: L.LeafletMouseEvent) => {
      if (pickModeRef.current) {
        const coords = { lat: e.latlng.lat, lng: e.latlng.lng };
        setPickMode(false);
        setTimeout(() => {
          onReportAtCoordsRef.current(coords);
        }, 0);
      }
    });

    mapInstanceRef.current = map;
    layerGroupRef.current = group;

    return () => {
      map.remove();
      host.innerHTML = '';
      mapInstanceRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const group = layerGroupRef.current;
    if (!group || !mapData) return;
    group.clearLayers();

    const handlePickFromLayer = (coords: { lat: number; lng: number }) => {
      setPickMode(false);
      setTimeout(() => {
        onReportAtCoordsRef.current(coords);
      }, 0);
    };

    for (const feature of mapData.features) {
      const [lng, lat] = feature.geometry.coordinates;
      const props = feature.properties;
      const layerType = String(props.layer_type ?? '');

      if (layerType === 'aid_zone' && showZones) {
        addAidZoneLayer(group, lat, lng, props, handlePickFromLayer, () => pickModeRef.current);
      } else if (layerType === 'warehouse' && showWarehouses) {
        addWarehouseLayer(group, lat, lng, props);
      } else if (layerType === 'aid_request' && showRequests) {
        addAidRequestLayer(group, lat, lng, props);
      }
    }
  }, [mapData, showRequests, showWarehouses, showZones]);

  const summary = mapData?.summary;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-bold text-slate-500 uppercase flex items-center gap-1.5">
            <ShieldAlert className="w-4 h-4 text-[#2563EB]" /> Aktif Yardım Talebi
          </div>
          <div className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1">
            {summary?.active_requests_count ?? '—'}
          </div>
          <div className="text-xs text-slate-500 mt-0.5">
            {summary?.active_zones_count ?? 5} aktif afet bölgesinde
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-red-200 p-4 shadow-xs">
          <div className="text-xs font-bold text-[#DC2626] uppercase flex items-center gap-1.5">
            <AlertOctagon className="w-4 h-4" /> Kritik Aciliyet
          </div>
          <div className="text-2xl sm:text-3xl font-extrabold text-[#DC2626] mt-1">
            {summary?.critical_requests_count ?? '—'}
          </div>
          <div className="text-xs text-red-700/80 mt-0.5">Öncelikli müdahale bekleyen</div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-bold text-slate-500 uppercase flex items-center gap-1.5">
            <Building2 className="w-4 h-4 text-[#16A34A]" /> Aktif Lojistik Depo
          </div>
          <div className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1">
            {summary?.warehouses_count ?? '—'}
          </div>
          <div className="text-xs text-slate-500 mt-0.5">
            Toplam {summary?.total_warehouse_capacity_m3 ?? 0} m³ kapasite
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs">
          <div className="text-xs font-bold text-slate-500 uppercase">Genel Depo Doluluğu</div>
          <div className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1">
            %{summary?.overall_warehouse_occupancy_percent ?? 0}
          </div>
          <div className="w-full h-2 rounded-full bg-slate-200 overflow-hidden mt-2">
            <div
              className="h-full bg-[#2563EB] rounded-full transition-all"
              style={{
                width: `${Math.min(100, summary?.overall_warehouse_occupancy_percent ?? 0)}%`,
              }}
            />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <div className="xl:col-span-9 bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden flex flex-col">
          <div className="px-4 py-3 bg-slate-50 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Layers className="w-4 h-4 text-[#2563EB]" />
              <span className="text-sm font-extrabold text-slate-900">
                Canlı Afet Operasyon Haritası
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {canSubmitRequest && (
                <button
                  type="button"
                  onClick={() => setPickMode((v) => !v)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold inline-flex items-center gap-1.5 transition-colors cursor-pointer ${
                    pickMode
                      ? 'bg-[#DC2626] text-white'
                      : 'bg-white border border-slate-300 text-slate-700 hover:border-[#DC2626]'
                  }`}
                >
                  <MapPinPlus className="w-3.5 h-3.5" />
                  {pickMode ? 'Haritada Bir Noktaya Tıklayın...' : 'Haritadan Konum Seçip Bildir'}
                </button>
              )}
              <button
                type="button"
                onClick={fetchLayers}
                disabled={loading}
                className="px-3 py-1.5 rounded-lg bg-white border border-slate-300 hover:bg-slate-100 text-xs font-bold text-slate-700 inline-flex items-center gap-1.5 cursor-pointer"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                Yenile
              </button>
            </div>
          </div>

          <div className="relative overflow-hidden">
            <div ref={mapContainerRef} className="w-full h-[480px] sm:h-[560px]" />
            {pickMode && (
              <div className="absolute top-3 left-1/2 -translate-x-1/2 z-[400] bg-[#DC2626] text-white px-4 py-2 rounded-full shadow-lg text-xs font-bold pointer-events-none">
                Haritada yardım talep edilecek noktaya tıklayın
              </div>
            )}
          </div>

          <div className="px-4 py-2.5 bg-slate-50 border-t border-slate-200 flex flex-wrap items-center gap-4 text-xs text-slate-600 font-medium">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#DC2626]" /> Kritik
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#EA580C]" /> Yüksek
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#D97706]" /> Orta
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#16A34A]" /> Normal
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-4 h-4 rounded bg-[#0F172A] text-white text-[9px] font-bold inline-flex items-center justify-center">
                D
              </span>{' '}
              Lojistik Depo
            </span>
          </div>
        </div>

        <div className="xl:col-span-3 space-y-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-5">
            <div className="flex items-center gap-2 font-extrabold text-sm text-slate-900">
              <Filter className="w-4 h-4 text-[#2563EB]" /> Katman ve Filtreler
            </div>

            <div className="space-y-2">
              <div className="text-xs font-bold uppercase text-slate-500">Harita Katmanları</div>
              <label className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-slate-200 cursor-pointer">
                <span className="text-xs font-bold text-slate-800">Yardım Talepleri</span>
                <input
                  type="checkbox"
                  checked={showRequests}
                  onChange={(e) => setShowRequests(e.target.checked)}
                  className="w-4 h-4 accent-[#DC2626]"
                />
              </label>
              <label className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-slate-200 cursor-pointer">
                <span className="text-xs font-bold text-slate-800">Lojistik Depolar</span>
                <input
                  type="checkbox"
                  checked={showWarehouses}
                  onChange={(e) => setShowWarehouses(e.target.checked)}
                  className="w-4 h-4 accent-[#2563EB]"
                />
              </label>
              <label className="flex items-center justify-between p-2.5 rounded-xl bg-slate-50 border border-slate-200 cursor-pointer">
                <span className="text-xs font-bold text-slate-800">Koordinasyon Bölgeleri</span>
                <input
                  type="checkbox"
                  checked={showZones}
                  onChange={(e) => setShowZones(e.target.checked)}
                  className="w-4 h-4 accent-[#2563EB]"
                />
              </label>
            </div>

            <div>
              <label className="block text-xs font-bold uppercase text-slate-500 mb-1.5">
                Kategori Filtresi
              </label>
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value as AidCategory | '')}
                className="w-full py-2.5 px-3 rounded-xl border border-slate-300 bg-white text-xs font-semibold"
              >
                <option value="">Tüm Kategoriler</option>
                {AID_CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>

            <label className="flex items-center justify-between p-3 rounded-xl bg-red-50 border border-red-200 cursor-pointer">
              <span className="text-xs font-bold text-red-900">Yalnızca Kritik Talepler</span>
              <input
                type="checkbox"
                checked={onlyCritical}
                onChange={(e) => setOnlyCritical(e.target.checked)}
                className="w-4 h-4 accent-[#DC2626]"
              />
            </label>

            <label className="flex items-center justify-between p-3 rounded-xl bg-amber-50 border border-amber-200 cursor-pointer">
              <span className="text-xs font-bold text-amber-900 flex items-center gap-1.5">
                <EyeOff className="w-3.5 h-3.5" /> KVKK Konum Gizliliği
              </span>
              <input
                type="checkbox"
                checked={isCitizen ? true : privacyBlur}
                disabled={isCitizen}
                onChange={(e) => setPrivacyBlur(e.target.checked)}
                className="w-4 h-4 accent-amber-600"
              />
            </label>

            {canOpenCoordinator && (
              <button
                type="button"
                onClick={onGoToCoordinator}
                className="w-full min-h-[46px] rounded-xl bg-[#0F172A] hover:bg-slate-800 text-white text-xs font-bold transition-colors cursor-pointer"
              >
                Koordinatör Masasına Geç →
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
