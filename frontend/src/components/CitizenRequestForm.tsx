import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Baby,
  CheckCircle2,
  CloudSnow,
  Copy,
  Crosshair,
  HeartPulse,
  Info,
  MapPin,
  Search,
  Send,
  Users,
} from 'lucide-react';
import type {
  AidCategory,
  AidRequestCreatedReceipt,
  AidRequestTrackingOut,
} from '../types/api';
import { apiClient } from '../services/apiClient';
import {
  AID_CATEGORIES,
  LIFECYCLE_LABELS,
  calculateTriagePreview,
  formatRelativeTime,
  getCategoryMeta,
  priorityToBand,
} from '../utils/triage';
import { SEEDED_ZONES } from '../data/mockSeedData';

interface CitizenRequestFormProps {
  onRequestSubmitted: () => void;
  initialCoords?: { lat: number; lng: number } | null;
}

const SAMPLE_TRACKING_CODES = ['AFLOS-TRK-1001X', 'AFLOS-TRK-1002X', 'AFLOS-TRK-1004X'];

export const CitizenRequestForm: React.FC<CitizenRequestFormProps> = ({
  onRequestSubmitted,
  initialCoords,
}) => {
  const [category, setCategory] = useState<AidCategory>('MEDICAL');
  const [affectedPeople, setAffectedPeople] = useState<number>(4);
  const [hasInfants, setHasInfants] = useState(false);
  const [hasElderly, setHasElderly] = useState(true);
  const [hasInjured, setHasInjured] = useState(true);
  const [severeWeather, setSevereWeather] = useState(false);
  const [latitude, setLatitude] = useState<string>(
    initialCoords ? initialCoords.lat.toFixed(5) : '36.20230'
  );
  const [longitude, setLongitude] = useState<string>(
    initialCoords ? initialCoords.lng.toFixed(5) : '36.16130'
  );
  const [address, setAddress] = useState('');
  const [description, setDescription] = useState('');
  const [contactPhone, setContactPhone] = useState('');
  const [itemQuantity, setItemQuantity] = useState<number>(2);

  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<AidRequestCreatedReceipt | null>(null);
  const [copied, setCopied] = useState(false);
  const [gpsStatus, setGpsStatus] = useState<string | null>(null);

  const [trackingInput, setTrackingInput] = useState('AFLOS-TRK-1001X');
  const [trackingLoading, setTrackingLoading] = useState(false);
  const [trackingError, setTrackingError] = useState<string | null>(null);
  const [trackingResult, setTrackingResult] = useState<AidRequestTrackingOut | null>(null);

  useEffect(() => {
    if (initialCoords) {
      setLatitude(initialCoords.lat.toFixed(5));
      setLongitude(initialCoords.lng.toFixed(5));
      setGpsStatus('Haritadan seçilen nokta koordinatları forma aktarıldı.');
    }
  }, [initialCoords]);

  const liveTriage = useMemo(
    () =>
      calculateTriagePreview({
        category,
        affected_people: affectedPeople,
        has_infants: hasInfants,
        has_elderly: hasElderly,
        has_injured: hasInjured,
        severe_weather: severeWeather,
      }),
    [category, affectedPeople, hasInfants, hasElderly, hasInjured, severeWeather]
  );

  const bandMeta = priorityToBand(liveTriage.priority_score);
  const selectedCategoryMeta = getCategoryMeta(category);

  const handleUseBrowserGps = () => {
    if (!navigator.geolocation) {
      setGpsStatus('Tarayıcı konum servisini desteklemiyor.');
      return;
    }
    setGpsStatus('GPS konumu alınıyor...');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLatitude(pos.coords.latitude.toFixed(5));
        setLongitude(pos.coords.longitude.toFixed(5));
        setGpsStatus('GPS koordinatları başarıyla alındı.');
      },
      () => {
        setGpsStatus('GPS izni verilmedi. Hazır afet bölgesi seçebilir veya manuel girebilirsiniz.');
      },
      { enableHighAccuracy: true, timeout: 6000 }
    );
  };

  const handlePresetZone = (lat: number, lng: number, name: string) => {
    setLatitude(lat.toFixed(5));
    setLongitude(lng.toFixed(5));
    if (!address) setAddress(`${name} bölgesi`);
    setGpsStatus(`${name} koordinatları seçildi.`);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    const parsedLat = Number.parseFloat(latitude);
    const parsedLng = Number.parseFloat(longitude);
    if (Number.isNaN(parsedLat) || Number.isNaN(parsedLng)) {
      setFormError('Geçerli bir enlem ve boylam koordinatı giriniz.');
      return;
    }

    setSubmitting(true);
    try {
      const res = await apiClient.submitAidRequest({
        category,
        latitude: parsedLat,
        longitude: parsedLng,
        affected_people: affectedPeople,
        has_infants: hasInfants,
        has_elderly: hasElderly,
        has_injured: hasInjured,
        severe_weather: severeWeather,
        address: address.trim() || undefined,
        description: description.trim() || undefined,
        contact_phone: contactPhone.trim() || undefined,
        items: [
          {
            category,
            item_name: selectedCategoryMeta.defaultItem,
            quantity: Math.max(1, itemQuantity),
            unit: selectedCategoryMeta.defaultUnit,
          },
        ],
      });
      setReceipt(res);
      setTrackingInput(res.tracking_code);
      onRequestSubmitted();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Talep gönderilirken hata oluştu.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleTrackCode = async (code: string) => {
    if (!code.trim()) return;
    setTrackingInput(code);
    setTrackingLoading(true);
    setTrackingError(null);
    try {
      const result = await apiClient.trackRequest(code);
      setTrackingResult(result);
    } catch (err) {
      setTrackingResult(null);
      setTrackingError(err instanceof Error ? err.message : 'Sorgulama başarısız.');
    } finally {
      setTrackingLoading(false);
    }
  };

  const handleTrackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await handleTrackCode(trackingInput);
  };

  const copyTrackingCode = async (code: string) => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // ignore
    }
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
      <div className="xl:col-span-8 bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] overflow-hidden">
        <div className="bg-[#111318] px-6 py-5 text-[#FAF9F6] border-b border-white/10">
          <div className="flex items-center gap-2.5 mb-2">
            <span className="w-6 h-px bg-[#E53935]" />
            <span className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-white/60">
              Doğrulanmış Hesap ile Yardım Bildirimi
            </span>
          </div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight">
            Afet Sonrası İhtiyaç Talebi Bildir
          </h1>
          <p className="text-xs sm:text-sm text-white/60 mt-1">
            Konum ve ihtiyaç bilgilerinizi eksiksiz iletin. Talebiniz doğrulandıktan sonra uygun
            depodan sevkiyat planlanır.
          </p>
        </div>

        <div className="p-5 sm:p-6">
          {receipt ? (
            <div className="rounded-2xl border-2 border-emerald-500 bg-emerald-50/70 p-6 space-y-5">
              <div className="flex items-start gap-3">
                <CheckCircle2 className="w-7 h-7 text-[#16A34A] shrink-0 mt-0.5" />
                <div>
                  <h2 className="text-lg font-extrabold text-slate-900">
                    Yardım Talebiniz Kaydedildi
                  </h2>
                  <p className="text-sm text-slate-600 mt-1">
                    Takip kodunuzu saklayarak durum sorgulaması yapabilirsiniz. İletişim bilgileriniz
                    gizli tutulur.
                  </p>
                </div>
              </div>

              <div className="bg-white rounded-xl border border-emerald-200 p-4 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                    Resmi Takip Kodunuz
                  </div>
                  <div className="font-mono-code text-2xl sm:text-3xl font-bold text-slate-900 tracking-wider mt-0.5">
                    {receipt.tracking_code}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => copyTrackingCode(receipt.tracking_code)}
                  className="min-h-[44px] px-4 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold inline-flex items-center gap-2 cursor-pointer"
                >
                  <Copy className="w-4 h-4" />
                  {copied ? 'Kopyalandı' : 'Kodu Kopyala'}
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
                <div className="bg-white rounded-xl p-3 border border-slate-200">
                  <div className="text-xs text-slate-500 font-semibold">Aciliyet Seviyesi</div>
                  <div
                    className="text-base font-extrabold mt-0.5"
                    style={{ color: priorityToBand(receipt.triage.priority_score).hex }}
                  >
                    {priorityToBand(receipt.triage.priority_score).labelTr}
                  </div>
                </div>
                <div className="bg-white rounded-xl p-3 border border-slate-200">
                  <div className="text-xs text-slate-500 font-semibold">Kategori · Kişi</div>
                  <div className="font-bold text-slate-900 mt-0.5">
                    {getCategoryMeta(receipt.category).shortLabel} · {receipt.affected_people} kişi
                  </div>
                </div>
                <div className="bg-white rounded-xl p-3 border border-slate-200">
                  <div className="text-xs text-slate-500 font-semibold">Talep Durumu</div>
                  <div className="font-bold text-amber-700 mt-0.5">
                    {LIFECYCLE_LABELS[receipt.lifecycle_state].label}
                  </div>
                </div>
              </div>

              {receipt.duplicate_cluster?.is_duplicate_cluster && (
                <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-300 text-amber-900 text-xs font-medium flex items-start gap-2.5">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600" />
                  <span>
                    <strong>Yakın Bölge Eşleşmesi:</strong> Bu konumun{' '}
                    {receipt.duplicate_cluster.distance_meters} metre yakınında aynı kategoride
                    aktif bir bildirim bulunuyor. Ekipler her iki talebi birlikte değerlendirecektir.
                  </span>
                </div>
              )}

              <button
                type="button"
                onClick={() => setReceipt(null)}
                className="min-h-[48px] px-5 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white font-bold text-sm cursor-pointer"
              >
                Yeni İhtiyaç Talebi Oluştur
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-6">
              {formError && (
                <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm font-semibold">
                  {formError}
                </div>
              )}

              <div>
                <div className="block text-sm font-bold text-[#111318] mb-2.5">
                  1. Birincil İhtiyaç Kategorisi
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2.5">
                  {AID_CATEGORIES.map((cat) => {
                    const selected = category === cat.value;
                    return (
                      <button
                        key={cat.value}
                        type="button"
                        onClick={() => setCategory(cat.value)}
                        className={`min-h-[56px] p-3 rounded-xl border-2 text-left transition-all cursor-pointer ${
                          selected
                            ? 'border-[#DC2626] bg-red-50/70 text-[#991B1B] shadow-xs'
                            : 'border-slate-200 hover:border-slate-300 bg-white text-slate-700'
                        }`}
                      >
                        <div className="text-xs sm:text-sm font-bold leading-snug">
                          {cat.shortLabel}
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5 truncate">
                          {cat.defaultItem}
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                  <div className="flex items-center justify-between">
                    <label
                      htmlFor="affected-people"
                      className="text-sm font-bold text-slate-900 flex items-center gap-2"
                    >
                      <Users className="w-4 h-4 text-[#2563EB]" /> Etkilenen Kişi Sayısı
                    </label>
                    <span className="text-lg font-extrabold text-[#0F172A]">{affectedPeople}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setAffectedPeople((v) => Math.max(1, v - 1))}
                      className="w-12 h-12 rounded-xl border border-slate-300 bg-white text-lg font-bold hover:bg-slate-100 cursor-pointer"
                    >
                      −
                    </button>
                    <input
                      id="affected-people"
                      type="number"
                      min={1}
                      max={10000}
                      value={affectedPeople}
                      onChange={(e) =>
                        setAffectedPeople(Math.max(1, Number.parseInt(e.target.value, 10) || 1))
                      }
                      className="flex-1 h-12 text-center font-bold text-base rounded-xl border border-slate-300 bg-white"
                    />
                    <button
                      type="button"
                      onClick={() => setAffectedPeople((v) => Math.min(10000, v + 1))}
                      className="w-12 h-12 rounded-xl border border-slate-300 bg-white text-lg font-bold hover:bg-slate-100 cursor-pointer"
                    >
                      +
                    </button>
                  </div>

                  <div className="pt-2 border-t border-slate-200 flex items-center justify-between gap-3">
                    <label htmlFor="item-qty" className="text-xs font-semibold text-slate-600">
                      Talep Miktarı · {selectedCategoryMeta.defaultUnit}
                    </label>
                    <input
                      id="item-qty"
                      type="number"
                      min={1}
                      max={5000}
                      value={itemQuantity}
                      onChange={(e) =>
                        setItemQuantity(Math.max(1, Number.parseInt(e.target.value, 10) || 1))
                      }
                      className="w-24 h-10 px-3 rounded-lg border border-slate-300 bg-white text-sm font-bold text-center"
                    />
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
                  <div className="text-sm font-bold text-slate-900">
                    Öncelikli Durum ve Kırılgan Grup
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <button
                      type="button"
                      onClick={() => setHasInjured((v) => !v)}
                      className={`min-h-[48px] px-3 py-2 rounded-xl border text-xs font-bold flex items-center gap-2 transition-colors cursor-pointer ${
                        hasInjured
                          ? 'bg-red-100 border-red-400 text-red-900'
                          : 'bg-white border-slate-200 text-slate-600'
                      }`}
                    >
                      <HeartPulse className="w-4 h-4 shrink-0" />
                      Yaralı veya Hasta Var
                    </button>
                    <button
                      type="button"
                      onClick={() => setHasInfants((v) => !v)}
                      className={`min-h-[48px] px-3 py-2 rounded-xl border text-xs font-bold flex items-center gap-2 transition-colors cursor-pointer ${
                        hasInfants
                          ? 'bg-amber-100 border-amber-400 text-amber-900'
                          : 'bg-white border-slate-200 text-slate-600'
                      }`}
                    >
                      <Baby className="w-4 h-4 shrink-0" />
                      Bebek Var · 0–2 Yaş
                    </button>
                    <button
                      type="button"
                      onClick={() => setHasElderly((v) => !v)}
                      className={`min-h-[48px] px-3 py-2 rounded-xl border text-xs font-bold flex items-center gap-2 transition-colors cursor-pointer ${
                        hasElderly
                          ? 'bg-amber-100 border-amber-400 text-amber-900'
                          : 'bg-white border-slate-200 text-slate-600'
                      }`}
                    >
                      <Users className="w-4 h-4 shrink-0" />
                      Yaşlı Var · 65+
                    </button>
                    <button
                      type="button"
                      onClick={() => setSevereWeather((v) => !v)}
                      className={`min-h-[48px] px-3 py-2 rounded-xl border text-xs font-bold flex items-center gap-2 transition-colors cursor-pointer ${
                        severeWeather
                          ? 'bg-sky-100 border-sky-400 text-sky-900'
                          : 'bg-white border-slate-200 text-slate-600'
                      }`}
                    >
                      <CloudSnow className="w-4 h-4 shrink-0" />
                      Ağır Soğuk veya Yağış
                    </button>
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <MapPin className="w-4 h-4 text-[#DC2626]" /> 2. Konum ve GPS Bilgisi
                  </div>
                  <button
                    type="button"
                    onClick={handleUseBrowserGps}
                    className="min-h-[40px] px-3.5 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer"
                  >
                    <Crosshair className="w-3.5 h-3.5" /> GPS Konumumu Al
                  </button>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {SEEDED_ZONES.map((z) => (
                    <button
                      key={z.id}
                      type="button"
                      onClick={() => handlePresetZone(z.latitude, z.longitude, z.name)}
                      className="px-2.5 py-1.5 rounded-lg bg-white border border-slate-200 hover:border-[#2563EB] text-[11px] font-semibold text-slate-700 cursor-pointer"
                    >
                      {z.name}
                    </button>
                  ))}
                </div>

                {gpsStatus && <p className="text-xs font-medium text-[#2563EB]">{gpsStatus}</p>}

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="req-lat" className="block text-xs font-bold text-[#4B5162] mb-1">
                      Enlem
                    </label>
                    <input
                      id="req-lat"
                      type="text"
                      required
                      value={latitude}
                      onChange={(e) => setLatitude(e.target.value)}
                      className="w-full h-11 px-3 rounded-lg border border-[#DAD6CC] bg-white font-mono-code text-sm"
                    />
                  </div>
                  <div>
                    <label htmlFor="req-lng" className="block text-xs font-bold text-[#4B5162] mb-1">
                      Boylam
                    </label>
                    <input
                      id="req-lng"
                      type="text"
                      required
                      value={longitude}
                      onChange={(e) => setLongitude(e.target.value)}
                      className="w-full h-11 px-3 rounded-lg border border-[#DAD6CC] bg-white font-mono-code text-sm"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label
                      htmlFor="req-address"
                      className="block text-xs font-bold text-[#4B5162] mb-1"
                    >
                      Açık Adres veya Çadır Alanı Tarifi
                    </label>
                    <input
                      id="req-address"
                      type="text"
                      value={address}
                      onChange={(e) => setAddress(e.target.value)}
                      placeholder="Örn: Odabaşı Mah. Atatürk Bulvarı No:12 Antakya"
                      className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="req-phone"
                      className="block text-xs font-bold text-[#4B5162] mb-1"
                    >
                      İletişim Telefonu · İsteğe Bağlı
                    </label>
                    <input
                      id="req-phone"
                      type="tel"
                      value={contactPhone}
                      onChange={(e) => setContactPhone(e.target.value)}
                      placeholder="+90 555 123 45 67"
                      className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm"
                    />
                  </div>
                </div>

                <div>
                  <label
                    htmlFor="req-description"
                    className="block text-xs font-bold text-[#4B5162] mb-1"
                  >
                    Ek Not · İsteğe Bağlı
                  </label>
                  <textarea
                    id="req-description"
                    rows={2}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Örn: 2 aile açık alanda bekliyor, kronik ilaç ihtiyacı mevcut."
                    className="w-full p-3 rounded-lg border border-[#DAD6CC] bg-white text-sm"
                  />
                </div>
              </div>

              <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 pt-2">
                <div className="flex items-center gap-2.5">
                  <span
                    className="w-3.5 h-3.5 rounded-full shrink-0"
                    style={{ backgroundColor: bandMeta.hex }}
                  />
                  <div className="text-sm font-bold text-slate-700">
                    Öncelik Durumu:{' '}
                    <span className="font-extrabold" style={{ color: bandMeta.hex }}>
                      {bandMeta.labelTr}
                    </span>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="min-h-[50px] px-7 rounded-lg bg-[#C81E1E] hover:bg-[#991B1B] text-white font-semibold text-sm inline-flex items-center justify-center gap-2 transition-colors disabled:opacity-50 cursor-pointer"
                >
                  <Send className="w-4 h-4" />
                  {submitting ? 'Gönderiliyor...' : 'Acil Yardım Talebini Gönder'}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>

      <div className="xl:col-span-4 space-y-6">
        <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-5 sm:p-6">
          <div className="flex items-center gap-2 text-[#111318] mb-1">
            <Search className="w-4 h-4 text-[#C81E1E]" />
            <h2 className="text-base font-bold">Talep Durumu Sorgula</h2>
          </div>
          <p className="text-xs text-slate-500 mb-4">
            Size verilen takip kodunu girerek yardım talebinizin güncel aşamasını görebilirsiniz.
          </p>

          <form onSubmit={handleTrackSubmit} className="space-y-3">
            <input
              type="text"
              value={trackingInput}
              onChange={(e) => setTrackingInput(e.target.value)}
              placeholder="AFLOS-TRK-1001X"
              className="w-full h-12 px-4 rounded-xl border border-slate-300 font-mono-code text-sm font-bold uppercase focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            />
            <button
              type="submit"
              disabled={trackingLoading}
              className="w-full min-h-[48px] rounded-xl bg-[#0F172A] hover:bg-slate-800 text-white font-bold text-sm transition-colors cursor-pointer"
            >
              {trackingLoading ? 'Sorgulanıyor...' : 'Takip Kodu ile Sorgula'}
            </button>
          </form>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {SAMPLE_TRACKING_CODES.map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => handleTrackCode(code)}
                className="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 font-mono-code text-[11px] font-bold text-slate-700 cursor-pointer"
              >
                {code}
              </button>
            ))}
          </div>

          {trackingError && (
            <div className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs font-semibold">
              {trackingError}
            </div>
          )}

          {trackingResult && (
            <div className="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono-code text-sm font-bold text-slate-900">
                  {trackingResult.tracking_code}
                </span>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                    LIFECYCLE_LABELS[trackingResult.lifecycle_state].className
                  }`}
                >
                  {LIFECYCLE_LABELS[trackingResult.lifecycle_state].label}
                </span>
              </div>

              <div className="text-xs space-y-1.5 text-slate-700">
                <div>
                  <strong>Bölge:</strong> {trackingResult.zone_name ?? 'Belirleniyor'}
                </div>
                <div>
                  <strong>Kategori:</strong> {getCategoryMeta(trackingResult.category).label} ·{' '}
                  {trackingResult.affected_people} kişi
                </div>
                <div>
                  <strong>Yaklaşık Konum:</strong> {trackingResult.approximate_latitude},{' '}
                  {trackingResult.approximate_longitude}
                </div>
                <div>
                  <strong>Kayıt Zamanı:</strong> {formatRelativeTime(trackingResult.submitted_at)}
                </div>
              </div>

              {trackingResult.items.length > 0 && (
                <div className="pt-2 border-t border-slate-200">
                  <div className="text-[11px] font-bold text-slate-500 uppercase mb-1">
                    Talep Edilen Malzemeler
                  </div>
                  {trackingResult.items.map((it) => (
                    <div key={it.id} className="text-xs font-semibold text-slate-800">
                      • {it.item_name} — {it.quantity} {it.unit}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="bg-[#111318] text-[#FAF9F6] rounded-xl border border-white/10 p-5 space-y-2.5">
          <div className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-[#E53935] flex items-center gap-1.5">
            <Info className="w-3.5 h-3.5" /> Bilgilendirme ve Gizlilik
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">
            Bildiriminiz kriz masasına ulaştığında aciliyetine göre sıralanır ve en yakın uygun
            depodan sevkiyat planlanır.
          </p>
          <p className="text-xs text-slate-400 leading-relaxed">
            Kişisel verileriniz KVKK kapsamında korunur; kamuya açık haritada tam ev adresi veya
            telefon numarası asla paylaşılmaz.
          </p>
        </div>
      </div>
    </div>
  );
};
