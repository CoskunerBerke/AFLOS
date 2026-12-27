import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, ChevronDown } from 'lucide-react';
import type { ActiveTab } from '../types/api';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/triage';
import { ROLE_HOME_TAB } from '../utils/rbac';
import {
  INITIAL_SEEDED_INVENTORY_ALERTS,
  INITIAL_SEEDED_REQUESTS,
  SEEDED_TIME_SLOTS,
  SEEDED_WAREHOUSES,
  SEEDED_ZONES,
} from '../data/mockSeedData';
import { HeroCanvas } from './HeroCanvas';

interface HomeOverviewProps {
  onSelectTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
}

type ShowcaseTabId = 'map' | 'coordinator' | 'warehouses';

interface ShowcaseTabMeta {
  id: ShowcaseTabId;
  index: string;
  label: string;
  url: string;
  badge: string;
  caption: string;
}

const CORRIDOR_TICKER_ITEMS = [
  'HATAY · ANTAKYA MERKEZ — SAHA DEPOSU 500 m³ · SLOT 08:00–12:00',
  'KAHRAMANMARAŞ · ONİKİŞUBAT — BÖLGE DEPOSU 450 m³ · 5/6 ARAÇ KOTASI BOŞ',
  'GAZİANTEP · NURDAĞI — AKTARMA MERKEZİ 600 m³ · SLOT 12:00–16:00',
  'MALATYA · YEŞİLYURT — SAHA DEPOSU 400 m³ · %20 KRİTİK STOK DENETİMİ',
  'ADANA · ÇUKUROVA LOJİSTİK — ANA İKMAL 1.200 m³ · 7 YARDIM KATEGORİSİ',
];

const CORE_PRINCIPLES = [
  {
    index: '01',
    title: 'Sahte İhbar Koruması',
    desc: 'Tüm vatandaş ve personel bildirimleri doğrulanmış hesaplar üzerinden alınır. Yakın bölge mükerrer kontrolü yapılır ve hiçbir talep koordinatör onayı olmadan sevkiyata dönüşmez.',
    tag: 'TRİYAJ VE TEYİT',
  },
  {
    index: '02',
    title: 'Rol Bazlı Yetki Ayrımı',
    desc: 'Vatandaş, koordinatör, sürücü ve depo sorumlusu yalnızca kendi yetki alanındaki ekranları görür ve yalnızca kendi rolüne tanımlı işlemleri yürütür.',
    tag: '6 ROL MATRİSİ',
  },
  {
    index: '03',
    title: 'Doğrulanmış Saha Teslimatı',
    desc: 'Zaman dilimli varış kotalarıyla depo ve saha yığılması önlenir; teslimatlar araç plakası ve doğrulama koduyla değiştirilemez denetim izine işlenir.',
    tag: 'PLAKA VE KOD KANITI',
  },
];

const SHOWCASE_TABS: ShowcaseTabMeta[] = [
  {
    id: 'map',
    index: '01',
    label: 'Canlı CBS Haritası',
    url: 'aflos.vercel.app/harita',
    badge: 'POSTGIS · GEOJSON',
    caption: 'Bölge yoğunluğu, ikmal rotaları ve KVKK korumalı konum katmanları tek haritada birleşir.',
  },
  {
    id: 'coordinator',
    index: '02',
    label: 'Kriz Masası Triyajı',
    url: 'aflos.vercel.app/koordinator',
    badge: 'ÖNCELİK SKORLAMASI',
    caption: 'Talepler etkilenen kişi, bebek, yaşlı ve yaralı ağırlığına göre otomatik sıralanır.',
  },
  {
    id: 'warehouses',
    index: '03',
    label: 'Depo Hacim Kilidi',
    url: 'aflos.vercel.app/depolar',
    badge: 'OPTİMİSTİK KİLİT · m³',
    caption: 'Eşzamanlı sevklerde hacim aşımı engellenir, %20 altındaki kalemler anında işaretlenir.',
  },
];

const MAP_SCHEMATIC_NODES = [
  { id: 'adana', label: 'Adana', role: 'ANA İKMAL · 1200 m³', x: 82, y: 144, critical: false },
  { id: 'hatay', label: 'Hatay', role: 'ÖNCELİKLİ · 36.20°N', x: 158, y: 196, critical: true },
  { id: 'gaziantep', label: 'Gaziantep', role: 'AKTARMA · 600 m³', x: 214, y: 134, critical: false },
  { id: 'maras', label: 'K.Maraş', role: 'BÖLGE · 37.58°N', x: 234, y: 102, critical: true },
  { id: 'malatya', label: 'Malatya', role: 'DOLULUK %86', x: 346, y: 58, critical: true },
];

const MAP_SCHEMATIC_LINKS: Array<[number, number]> = [
  [0, 1],
  [0, 2],
  [1, 2],
  [2, 3],
  [3, 4],
];

const ROLES_OVERVIEW = [
  {
    index: '01',
    tag: 'SAHA BİLDİRİMİ',
    title: 'Vatandaş ve Bölge Temsilcisi',
    desc: 'Doğrulanmış hesapla giriş yaparak afet sonrası gıda, su, barınma ve tıbbi yardım taleplerini iletir, takip koduyla sevkiyat aşamasını izler.',
  },
  {
    index: '02',
    tag: 'KRİZ MASASI',
    title: 'Kriz Koordinatörü',
    desc: 'Gelen ihbarları inceler, sahte veya mükerrer bildirimleri eler, öncelikli taleplere depo, araç ve varış zaman dilimi atayarak sevk emri açar.',
  },
  {
    index: '03',
    tag: 'FİLO SEVKİYATI',
    title: 'Taşıyıcı ve Saha Sürücüsü',
    desc: 'Yalnızca kendisine atanan sevkiyat görevlerini ve yükleme bilgilerini görür; yola çıkış ve plaka kodlu teslimat doğrulamasını sisteme işler.',
  },
  {
    index: '04',
    tag: 'STOK VE HACİM',
    title: 'Depo Sorumlusu ve Saha Ekibi',
    desc: 'Bölgesel depoların hacim doluluk oranlarını, %20 altındaki kritik stok kalemlerini ve sahaya inen yardımların akışını kesintisiz takip eder.',
  },
];

const WORKFLOW_STEPS = [
  {
    step: '01',
    label: 'Talep Kaydı',
    detail: 'Konum, kişi sayısı ve aciliyet bilgileri ile resmi takip kodu üretilir.',
  },
  {
    step: '02',
    label: 'Koordinatör Teyidi',
    detail: 'İhbar doğrulandıktan sonra öncelik sırasına göre sevk kuyruğuna alınır.',
  },
  {
    step: '03',
    label: 'Kota Kontrollü Sevk',
    detail: 'Müsait araç, kaynak depo ve bölge varış zaman dilimi tek adımda bağlanır.',
  },
  {
    step: '04',
    label: 'Plaka Kodlu Teslim',
    detail: 'Sürücü yola çıkış ve teslimat kanıtını işler, kayıt denetim izine düşer.',
  },
];

const FAQ_ITEMS = [
  {
    id: 'anti-fake',
    index: '01',
    question: 'Sahte veya mükerrer yardım ihbarları nasıl engellenir?',
    answer:
      'Yardım bildirimleri yalnızca doğrulanmış hesaplar üzerinden kabul edilir. Sistem aynı coğrafi yarıçap içinde açılan yakın tarihli talepleri işaretler ve hiçbir bildirim kriz masası koordinatörünün açık onayı olmadan depo rezervasyonuna veya sevkiyata dönüştürülmez.',
  },
  {
    id: 'tc-checksum',
    index: '02',
    question: 'Vatandaş kaydında T.C. Kimlik Numarası nasıl doğrulanır?',
    answer:
      'Kayıt sırasında 11 haneli T.C. Kimlik Numarası dış bir MERNİS servisine çağrı yapılmadan, yerel 10. ve 11. hane modüler sağlama algoritmasıyla anlık doğrulanır. Böylece afet anında dış kurum bağlantısı kesilse dahi kayıt ve kimlik biçimi kontrolü kesintisiz çalışır.',
  },
  {
    id: 'kvkk-blur',
    index: '03',
    question: 'Afetzedelerin konum ve iletişim bilgileri KVKK kapsamında nasıl korunur?',
    answer:
      'Genel harita ve yetkisiz katmanlarda hassas adresler yerine bulanıklaştırılmış bölge düzeyi koordinatları gösterilir. Açık sokak adresi ve telefon bilgisi yalnızca yetkili kriz koordinatörü ile görevi üstlenen taşıyıcıya açılır; tüm erişimler denetim günlüğüne kaydedilir.',
  },
  {
    id: 'warehouse-lock',
    index: '04',
    question: 'Eşzamanlı sevkiyatlarda depo hacmi aşımı ve bağlantı kopmaları nasıl yönetilir?',
    answer:
      'Her bölgesel depo kaydı sürüm numaralı optimistik hacim kilidiyle (m³) güncellenir; aynı anda iki sevk emri aynı boş kapasiteyi aşamaz. Kullanılabilir stok %20 altına düştüğünde otomatik uyarı üretilir ve ağ kesintilerinde yerel önbellek katmanı ekran görünürlüğünü korur.',
  },
];

function useScrollReveal(containerRef: React.RefObject<HTMLDivElement | null>): void {
  useEffect(() => {
    const root = containerRef.current;
    if (!root) return;

    const elements = Array.from(root.querySelectorAll<HTMLElement>('[data-reveal]'));
    if (elements.length === 0) return;

    const prefersReducedMotion =
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (typeof IntersectionObserver === 'undefined' || prefersReducedMotion) {
      for (const el of elements) {
        el.classList.add('aflos-reveal-visible');
      }
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.classList.add('aflos-reveal-visible');
            observer.unobserve(entry.target);
          }
        }
      },
      { threshold: 0.1, rootMargin: '0px 0px -32px 0px' }
    );

    for (const el of elements) {
      observer.observe(el);
    }
    return () => observer.disconnect();
  }, [containerRef]);
}

const MapPreviewPanel: React.FC = () => (
  <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
    <div className="lg:col-span-7 rounded-xl bg-[#0D1017] border border-white/10 p-4 flex flex-col justify-between">
      <div className="flex items-center justify-between gap-2 pb-3 border-b border-white/10 font-mono-code text-[11px] text-white/55">
        <span>DOĞU AKDENİZ – GÜNEYDOĞU İKMAL AĞI</span>
        <span className="text-emerald-400">5 KORİDOR AKTİF</span>
      </div>

      <svg
        viewBox="0 0 440 240"
        className="w-full h-56 sm:h-64 my-2"
        role="img"
        aria-label="AFLOS beş koridorlu lojistik harita şeması"
      >
        <g stroke="rgba(255,255,255,0.06)" strokeWidth="1">
          <line x1="0" y1="60" x2="440" y2="60" />
          <line x1="0" y1="120" x2="440" y2="120" />
          <line x1="0" y1="180" x2="440" y2="180" />
          <line x1="110" y1="0" x2="110" y2="240" />
          <line x1="220" y1="0" x2="220" y2="240" />
          <line x1="330" y1="0" x2="330" y2="240" />
        </g>

        {MAP_SCHEMATIC_LINKS.map(([fromIdx, toIdx]) => {
          const a = MAP_SCHEMATIC_NODES[fromIdx];
          const b = MAP_SCHEMATIC_NODES[toIdx];
          return (
            <line
              key={`${a.id}-${b.id}`}
              x1={a.x}
              y1={a.y}
              x2={b.x}
              y2={b.y}
              stroke="rgba(229,57,53,0.55)"
              strokeWidth="1.5"
              strokeDasharray="4 4"
            />
          );
        })}

        {MAP_SCHEMATIC_NODES.map((node) => (
          <g key={node.id}>
            <circle
              cx={node.x}
              cy={node.y}
              r={node.critical ? 15 : 11}
              fill="none"
              stroke={node.critical ? 'rgba(229,57,53,0.45)' : 'rgba(250,249,246,0.22)'}
              strokeDasharray="2 3"
            />
            <circle
              cx={node.x}
              cy={node.y}
              r="4.5"
              fill={node.critical ? '#E53935' : '#FAF9F6'}
            />
            <text
              x={node.x + 10}
              y={node.y - 4}
              fill="#FAF9F6"
              fontSize="10.5"
              fontFamily="JetBrains Mono, monospace"
              fontWeight="600"
            >
              {node.label}
            </text>
            <text
              x={node.x + 10}
              y={node.y + 9}
              fill="rgba(255,255,255,0.5)"
              fontSize="8.5"
              fontFamily="JetBrains Mono, monospace"
            >
              {node.role}
            </text>
          </g>
        ))}
      </svg>

      <div className="pt-3 border-t border-white/10 flex flex-wrap items-center justify-between gap-2 font-mono-code text-[11px] text-white/50">
        <span>KVKK 500 m KONUM BULANIKLAŞTIRMA ETKİN</span>
        <span>31 AFL 101 · İSKENDERUN – ANTAKYA · 22 DK</span>
      </div>
    </div>

    <div className="lg:col-span-5 flex flex-col justify-between gap-3">
      <div className="rounded-xl bg-[#0D1017] border border-white/10 divide-y divide-white/10">
        {SEEDED_ZONES.map((zone, idx) => (
          <div key={zone.id} className="px-4 py-3 flex items-center justify-between gap-3">
            <div>
              <div className="text-xs font-semibold text-[#FAF9F6]">{zone.name}</div>
              <div className="font-mono-code text-[11px] text-white/45 mt-0.5">
                {zone.latitude.toFixed(2)}°N · {zone.longitude.toFixed(2)}°E
              </div>
            </div>
            <span className="font-mono-code text-[11px] text-white/60 shrink-0">
              {String(idx + 1).padStart(2, '0')}
            </span>
          </div>
        ))}
      </div>

      <div className="rounded-xl bg-[#0D1017] border border-white/10 px-4 py-3 flex items-center justify-between gap-3 font-mono-code text-[11px]">
        <span className="text-white/55">SEVK SLOTLARI</span>
        <span className="text-[#FAF9F6]">
          {SEEDED_TIME_SLOTS.reduce((acc, slot) => acc + slot.available_slots, 0)} /{' '}
          {SEEDED_TIME_SLOTS.reduce((acc, slot) => acc + slot.max_vehicles, 0)} ARAÇ BOŞ
        </span>
      </div>
    </div>
  </div>
);

const TriagePreviewPanel: React.FC = () => {
  const previewRequests = INITIAL_SEEDED_REQUESTS.slice(0, 4);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-lg bg-[#0D1017] border border-white/10 px-4 py-3">
          <div className="font-mono-code text-[10px] uppercase tracking-[0.14em] text-white/45">
            Kuyruktaki Talep
          </div>
          <div className="font-mono-code text-lg font-bold text-[#FAF9F6] mt-1">
            {INITIAL_SEEDED_REQUESTS.length} Kayıt
          </div>
        </div>
        <div className="rounded-lg bg-[#0D1017] border border-white/10 px-4 py-3">
          <div className="font-mono-code text-[10px] uppercase tracking-[0.14em] text-white/45">
            Koordinatör Teyidi
          </div>
          <div className="font-mono-code text-lg font-bold text-emerald-400 mt-1">
            {INITIAL_SEEDED_REQUESTS.filter((r) => r.review_status === 'VERIFIED').length} Onaylı
          </div>
        </div>
        <div className="rounded-lg bg-[#0D1017] border border-white/10 px-4 py-3">
          <div className="font-mono-code text-[10px] uppercase tracking-[0.14em] text-white/45">
            Onay Bekleyen
          </div>
          <div className="font-mono-code text-lg font-bold text-amber-400 mt-1">
            {INITIAL_SEEDED_REQUESTS.filter((r) => r.review_status === 'PENDING_VERIFICATION').length}{' '}
            İhbar
          </div>
        </div>
      </div>

      <div className="rounded-xl bg-[#0D1017] border border-white/10 divide-y divide-white/10 overflow-hidden">
        {previewRequests.map((req) => {
          const isVerified = req.review_status === 'VERIFIED';
          const primaryItem = req.items[0];
          return (
            <div
              key={req.id}
              className="px-4 py-3.5 grid grid-cols-1 sm:grid-cols-12 gap-2 sm:gap-4 items-center"
            >
              <div className="sm:col-span-3 font-mono-code text-xs text-white/80">
                {req.tracking_code}
              </div>
              <div className="sm:col-span-5">
                <div className="text-xs font-semibold text-[#FAF9F6]">
                  {primaryItem ? primaryItem.item_name : req.category} · {req.affected_people} kişi
                </div>
                <div className="text-[11px] text-white/50 mt-0.5">{req.zone_name}</div>
              </div>
              <div className="sm:col-span-2 font-mono-code text-xs text-[#E53935] font-semibold">
                SKOR {req.triage?.priority_score ?? 0}
              </div>
              <div className="sm:col-span-2 sm:text-right font-mono-code text-[11px]">
                <span className={isVerified ? 'text-emerald-400' : 'text-amber-400'}>
                  {isVerified ? 'DOĞRULANDI' : 'İNCELEMEDE'}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const WarehousePreviewPanel: React.FC = () => (
  <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
    <div className="lg:col-span-7 rounded-xl bg-[#0D1017] border border-white/10 divide-y divide-white/10">
      {SEEDED_WAREHOUSES.map((wh) => {
        const isHighLoad = wh.occupancy_percent >= 80;
        return (
          <div key={wh.id} className="px-4 py-3.5 space-y-2">
            <div className="flex items-center justify-between gap-3">
              <span className="text-xs font-semibold text-[#FAF9F6]">{wh.name}</span>
              <span
                className={`font-mono-code text-xs font-semibold shrink-0 ${
                  isHighLoad ? 'text-[#E53935]' : 'text-white/75'
                }`}
              >
                {wh.used_capacity_m3} / {wh.max_capacity_m3} m³ (%{wh.occupancy_percent.toFixed(0)})
              </span>
            </div>
            <div className="w-full h-1.5 rounded-full bg-white/10 overflow-hidden">
              <div
                className={`h-full transition-all duration-300 ${
                  isHighLoad ? 'bg-[#E53935]' : 'bg-[#FAF9F6]/75'
                }`}
                style={{ width: `${Math.min(100, Math.round(wh.occupancy_percent))}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>

    <div className="lg:col-span-5 rounded-xl bg-[#0D1017] border border-white/10 divide-y divide-white/10">
      <div className="px-4 py-3 flex items-center justify-between font-mono-code text-[11px]">
        <span className="text-white/60 uppercase tracking-[0.12em]">%20 Altı Kritik Stoklar</span>
        <span className="text-[#E53935]">{INITIAL_SEEDED_INVENTORY_ALERTS.length} UYARI</span>
      </div>
      {INITIAL_SEEDED_INVENTORY_ALERTS.map((alert) => (
        <div key={alert.stock_item_id} className="px-4 py-3.5 space-y-1">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-[#FAF9F6]">{alert.item_name}</span>
            <span className="font-mono-code text-xs font-bold text-[#E53935]">
              %{alert.availability_percent.toFixed(0)}
            </span>
          </div>
          <div className="text-[11px] text-white/50">{alert.warehouse_name}</div>
          <div className="font-mono-code text-[10px] text-white/40">
            Müsait: {alert.available_quantity} {alert.unit} · Açık: {alert.deficit_quantity}{' '}
            {alert.unit}
          </div>
        </div>
      ))}
    </div>
  </div>
);

export const HomeOverview: React.FC<HomeOverviewProps> = ({ onSelectTab, onOpenLogin }) => {
  const { user } = useAuth();
  const [activeShowcase, setActiveShowcase] = useState<ShowcaseTabId>('map');
  const rootRef = useRef<HTMLDivElement | null>(null);

  useScrollReveal(rootRef);

  const currentShowcase =
    SHOWCASE_TABS.find((tab) => tab.id === activeShowcase) ?? SHOWCASE_TABS[0];

  const handleScrollToPrinciples = () => {
    const target = document.getElementById('ilkeler');
    target?.scrollIntoView({ behavior: 'smooth' });
  };

  const handlePrimaryAction = () => {
    if (user) {
      onSelectTab(ROLE_HOME_TAB[user.role]);
      return;
    }
    onOpenLogin();
  };

  return (
    <div ref={rootRef} className="w-full">
      {/* Full-viewport interactive corridor canvas hero */}
      <section className="relative min-h-[calc(100vh-5rem)] bg-[#0B0D12] text-[#FAF9F6] overflow-hidden flex flex-col justify-between">
        <HeroCanvas />

        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0"
          style={{
            background:
              'linear-gradient(90deg, rgba(11,13,18,0.88) 0%, rgba(11,13,18,0.62) 55%, rgba(11,13,18,0.28) 100%)',
          }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0"
          style={{
            background:
              'linear-gradient(180deg, rgba(11,13,18,0.24) 0%, rgba(11,13,18,0) 45%, rgba(11,13,18,0.82) 100%)',
          }}
        />

        <div className="relative z-10 flex-1 flex items-center">
          <div className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-20 lg:py-24">
            <div className="max-w-3xl space-y-7">
              <div className="flex items-center gap-3">
                <span className="w-8 h-px bg-[#E53935]" />
                <span className="font-mono-code text-xs uppercase tracking-[0.22em] text-white/75">
                  AFET LOJİSTİĞİ VE YARDIM KOORDİNASYONU
                </span>
              </div>

              <h1 className="text-4xl sm:text-5xl lg:text-[60px] font-extrabold tracking-tight leading-[1.06] text-[#FAF9F6]">
                Afet sonrası yardımları tek merkezden, doğrulanmış veriyle koordine edin.
              </h1>

              <p className="text-base sm:text-lg text-white/70 leading-relaxed max-w-2xl">
                AFLOS; yardım taleplerinin doğrulanmış hesaplarla toplanmasını, mükerrer ihbarların
                elenmesini, bölgesel depo hacimlerinin ve taşıyıcı filoların çakışmasız
                yönetilmesini sağlar.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-2">
                {user ? (
                  <button
                    type="button"
                    onClick={() => onSelectTab(ROLE_HOME_TAB[user.role])}
                    className="min-h-[48px] px-6 rounded-lg bg-[#FAF9F6] hover:bg-white text-[#111318] font-semibold text-sm inline-flex items-center gap-2 transition-colors cursor-pointer"
                  >
                    {ROLE_LABELS[user.role]} Paneline Geç <ArrowRight className="w-4 h-4" />
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={onOpenLogin}
                    className="min-h-[48px] px-6 rounded-lg bg-[#FAF9F6] hover:bg-white text-[#111318] font-semibold text-sm inline-flex items-center gap-2 transition-colors cursor-pointer"
                  >
                    Giriş Yap veya Kayıt Ol <ArrowRight className="w-4 h-4" />
                  </button>
                )}

                <button
                  type="button"
                  onClick={() => onSelectTab('about')}
                  className="min-h-[48px] px-6 rounded-lg bg-white/5 hover:bg-white/12 border border-white/20 text-white font-medium text-sm transition-colors cursor-pointer"
                >
                  Hakkımızda
                </button>

                <button
                  type="button"
                  onClick={() => onSelectTab('contact')}
                  className="min-h-[48px] px-5 rounded-lg text-white/75 hover:text-white font-medium text-sm transition-colors cursor-pointer"
                >
                  İletişim
                </button>
              </div>
            </div>
          </div>
        </div>

        <div className="relative z-10 w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-7">
          <div className="pt-5 border-t border-white/12 flex flex-wrap items-center justify-between gap-4">
            <div className="font-mono-code text-[11px] uppercase tracking-[0.14em] text-white/55">
              5 Aktif Koridor · 6 Rol Bazlı Portal · PostGIS &amp; KVKK Uyumlu
            </div>

            <button
              type="button"
              onClick={handleScrollToPrinciples}
              className="group inline-flex items-center gap-3 font-mono-code text-[11px] uppercase tracking-[0.16em] text-white/65 hover:text-white transition-colors cursor-pointer"
            >
              <span>Aşağı Kaydır</span>
              <span aria-hidden="true" className="aflos-scroll-line" />
            </button>
          </div>
        </div>
      </section>

      {/* Continuous operational corridor ticker strip */}
      <section
        className="bg-[#111318] border-y border-white/10 py-3.5 aflos-marquee"
        aria-label="Aktif lojistik koridor akışı"
      >
        <div className="aflos-marquee-track font-mono-code text-[11px] tracking-[0.14em] text-white/65">
          <div className="flex items-center shrink-0">
            {CORRIDOR_TICKER_ITEMS.map((entry) => (
              <span key={`primary-${entry}`} className="inline-flex items-center whitespace-nowrap">
                <span className="px-6">{entry}</span>
                <span aria-hidden="true" className="text-[#E53935]/70">
                  /
                </span>
              </span>
            ))}
          </div>
          <div aria-hidden="true" className="flex items-center shrink-0">
            {CORRIDOR_TICKER_ITEMS.map((entry) => (
              <span key={`clone-${entry}`} className="inline-flex items-center whitespace-nowrap">
                <span className="px-6">{entry}</span>
                <span className="text-[#E53935]/70">/</span>
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* 01 / Core Principles on warm stone */}
      <section id="ilkeler" className="bg-[#F2F0EA] py-20 lg:py-24 border-b border-[#DAD6CC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
          <div data-reveal className="aflos-reveal max-w-2xl space-y-3">
            <div className="flex items-center gap-3">
              <span className="w-8 h-px bg-[#C81E1E]" />
              <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-[#4B5162]">
                01 / Temel İlkeler
              </span>
            </div>
            <h2 className="text-2xl sm:text-3xl lg:text-[38px] font-bold tracking-tight text-[#111318]">
              Doğrulama, Yetki ve İzlenebilirlik
            </h2>
          </div>

          <div
            data-reveal
            className="aflos-reveal grid grid-cols-1 md:grid-cols-3 gap-6"
          >
            {CORE_PRINCIPLES.map((item) => (
              <article
                key={item.index}
                className="group bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] hover:border-[#C81E1E]/60 aflos-card-lift p-7 flex flex-col justify-between space-y-6"
              >
                <div className="space-y-4">
                  <div className="font-mono-code text-xs font-semibold tracking-[0.18em] text-[#C81E1E]">
                    {item.index}
                  </div>
                  <h3 className="text-lg font-bold text-[#111318] tracking-tight">{item.title}</h3>
                  <p className="text-sm text-[#4B5162] leading-relaxed">{item.desc}</p>
                </div>
                <div className="pt-4 border-t border-[#E5E1D8] flex items-center justify-between font-mono-code text-[11px] uppercase tracking-[0.14em] text-[#6E7485] group-hover:text-[#111318] transition-colors">
                  <span>{item.tag}</span>
                  <ArrowRight className="w-3.5 h-3.5 text-[#C81E1E] transition-transform duration-300 group-hover:translate-x-1" />
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* 02 / Interactive Dark Browser-Chrome Showcase */}
      <section className="bg-[#111318] text-[#FAF9F6] py-20 lg:py-24 border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div
            data-reveal
            className="aflos-reveal flex flex-col lg:flex-row lg:items-end justify-between gap-6"
          >
            <div className="space-y-3 max-w-2xl">
              <div className="flex items-center gap-3">
                <span className="w-8 h-px bg-[#E53935]" />
                <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-white/55">
                  02 / Sistem Önizlemesi
                </span>
              </div>
              <h2 className="text-2xl sm:text-3xl lg:text-[38px] font-bold tracking-tight">
                Canlı Operasyon Arayüzü
              </h2>
            </div>

            <div
              role="tablist"
              aria-label="Sistem modül önizlemeleri"
              className="flex flex-wrap items-center gap-2"
            >
              {SHOWCASE_TABS.map((tab) => {
                const isSelected = tab.id === activeShowcase;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    id={`showcase-tab-${tab.id}`}
                    aria-selected={isSelected}
                    aria-controls={`showcase-panel-${tab.id}`}
                    onClick={() => setActiveShowcase(tab.id)}
                    className={`min-h-[42px] px-4 rounded-lg font-mono-code text-xs tracking-wide border transition-colors cursor-pointer inline-flex items-center gap-2 ${
                      isSelected
                        ? 'bg-[#FAF9F6] text-[#111318] border-[#FAF9F6] font-semibold'
                        : 'bg-[#161922] text-white/70 border-white/12 hover:border-white/30 hover:text-white'
                    }`}
                  >
                    <span className={isSelected ? 'text-[#C81E1E]' : 'text-[#E53935]'}>
                      {tab.index}
                    </span>
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div
            data-reveal
            role="tabpanel"
            id={`showcase-panel-${currentShowcase.id}`}
            aria-labelledby={`showcase-tab-${currentShowcase.id}`}
            className="aflos-reveal rounded-2xl bg-[#161922] border border-white/12 overflow-hidden shadow-2xl"
          >
            {/* Browser chrome header */}
            <div className="px-4 sm:px-6 py-3.5 bg-[#10131B] border-b border-white/10 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-2" aria-hidden="true">
                <span className="w-2.5 h-2.5 rounded-full bg-[#E53935]/75" />
                <span className="w-2.5 h-2.5 rounded-full bg-amber-400/65" />
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-400/65" />
              </div>

              <div className="px-3.5 py-1 rounded-md bg-[#0B0D12] border border-white/10 font-mono-code text-[11px] text-white/70">
                {currentShowcase.url}
              </div>

              <span className="hidden sm:inline font-mono-code text-[10px] uppercase tracking-[0.16em] text-white/45">
                {currentShowcase.badge}
              </span>
            </div>

            {/* Interactive preview content */}
            <div className="p-5 sm:p-7">
              {activeShowcase === 'map' && <MapPreviewPanel />}
              {activeShowcase === 'coordinator' && <TriagePreviewPanel />}
              {activeShowcase === 'warehouses' && <WarehousePreviewPanel />}
            </div>

            {/* Chrome footer action bar */}
            <div className="px-5 sm:px-7 py-4 bg-[#10131B] border-t border-white/10 flex flex-wrap items-center justify-between gap-4">
              <p className="text-xs sm:text-sm text-white/60">{currentShowcase.caption}</p>
              <button
                type="button"
                onClick={handlePrimaryAction}
                className="min-h-[40px] px-4 rounded-lg bg-[#E53935] hover:bg-[#C62828] text-white font-semibold text-xs inline-flex items-center gap-2 transition-colors whitespace-nowrap shrink-0 cursor-pointer"
              >
                {user ? `${ROLE_LABELS[user.role]} Paneline Geç` : 'Canlı Panele Giriş Yap'}{' '}
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* 03 / Operational Roles on deep stone */}
      <section className="bg-[#E8E5DD] py-20 lg:py-24 border-b border-[#DAD6CC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
          <div
            data-reveal
            className="aflos-reveal flex flex-col md:flex-row md:items-end justify-between gap-4"
          >
            <div className="space-y-3 max-w-2xl">
              <div className="flex items-center gap-3">
                <span className="w-8 h-px bg-[#C81E1E]" />
                <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-[#4B5162]">
                  03 / Operasyonel Roller
                </span>
              </div>
              <h2 className="text-2xl sm:text-3xl lg:text-[38px] font-bold tracking-tight text-[#111318]">
                Platform Kullanıcı Rolleri
              </h2>
            </div>
            <p className="text-sm text-[#4B5162] max-w-md">
              Giriş yaptığınız hesap türüne göre yalnızca yetkili olduğunuz operasyon ekranları
              otomatik açılır.
            </p>
          </div>

          <div
            data-reveal
            className="aflos-reveal grid grid-cols-1 md:grid-cols-2 gap-6"
          >
            {ROLES_OVERVIEW.map((role) => (
              <article
                key={role.index}
                className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] hover:border-[#111318]/45 aflos-card-lift p-7 space-y-4"
              >
                <div className="flex items-center justify-between border-b border-[#E5E1D8] pb-3.5">
                  <span className="font-mono-code text-xs font-semibold text-[#C81E1E]">
                    {role.index}
                  </span>
                  <span className="font-mono-code text-[11px] uppercase tracking-[0.16em] text-[#6E7485]">
                    {role.tag}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-[#111318] tracking-tight">{role.title}</h3>
                <p className="text-sm text-[#4B5162] leading-relaxed">{role.desc}</p>
              </article>
            ))}
          </div>

          {/* Compact 4-step operational workflow strip */}
          <div
            data-reveal
            className="aflos-reveal bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-[#E5E1D8]"
          >
            {WORKFLOW_STEPS.map((item) => (
              <div key={item.step} className="p-5 sm:p-6 space-y-2">
                <div className="font-mono-code text-xs font-semibold text-[#C81E1E]">
                  {item.step}
                </div>
                <div className="text-sm font-bold text-[#111318]">{item.label}</div>
                <p className="text-xs text-[#4B5162] leading-relaxed">{item.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 04 / Frequently Asked Questions (4/8 split accordion) */}
      <section className="bg-[#F4F2EC] py-20 lg:py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-start">
          <div data-reveal className="aflos-reveal lg:col-span-4 space-y-5">
            <div className="flex items-center gap-3">
              <span className="w-8 h-px bg-[#C81E1E]" />
              <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-[#4B5162]">
                04 / Sık Sorulanlar
              </span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#111318]">
              Güvenlik, Gizlilik ve Saha Dayanıklılığı
            </h2>
            <p className="text-sm text-[#4B5162] leading-relaxed">
              Afet sahasında doğrulama, veri mahremiyeti ve eşzamanlı stok yönetimi süreçlerine dair
              sık yöneltilen operasyonel sorular.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <button
                type="button"
                onClick={handlePrimaryAction}
                className="min-h-[44px] px-5 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] font-semibold text-sm inline-flex items-center gap-2 transition-colors cursor-pointer"
              >
                {user ? 'Panelime Git' : 'Giriş Yap'} <ArrowRight className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => onSelectTab('contact')}
                className="min-h-[44px] px-5 rounded-lg border border-[#DAD6CC] bg-[#FAF9F6] hover:border-[#111318] text-[#111318] font-semibold text-sm transition-colors cursor-pointer"
              >
                İletişime Geç
              </button>
            </div>
          </div>

          <div
            data-reveal
            className="aflos-reveal lg:col-span-8 bg-[#FAF9F6] rounded-2xl border border-[#DAD6CC] divide-y divide-[#E5E1D8] overflow-hidden"
          >
            {FAQ_ITEMS.map((item) => (
              <details key={item.id} className="group">
                <summary className="list-none px-6 py-5 flex items-center justify-between gap-4 cursor-pointer select-none hover:bg-[#F2F0EA]/60 transition-colors">
                  <div className="flex items-baseline gap-4">
                    <span className="font-mono-code text-xs font-semibold text-[#C81E1E] shrink-0">
                      {item.index}
                    </span>
                    <span className="text-sm sm:text-base font-bold text-[#111318] tracking-tight">
                      {item.question}
                    </span>
                  </div>
                  <ChevronDown
                    aria-hidden="true"
                    className="w-4 h-4 text-[#4B5162] shrink-0 transition-transform duration-300 group-open:rotate-180"
                  />
                </summary>
                <div className="px-6 pb-6 pt-1 pl-14 text-sm text-[#4B5162] leading-relaxed">
                  {item.answer}
                </div>
              </details>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
};
