import React from 'react';
import { ArrowRight } from 'lucide-react';
import type { ActiveTab } from '../types/api';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/triage';
import { ROLE_HOME_TAB } from '../utils/rbac';
import { SEEDED_ZONES } from '../data/mockSeedData';

interface HomeOverviewProps {
  onSelectTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
}

const SYSTEM_LAYERS = [
  {
    index: '01',
    title: 'Doğrulanmış Talep ve Triyaj',
    detail: 'Yakın bölge mükerrer tespiti ve öncelik skorlaması',
  },
  {
    index: '02',
    title: 'Depo Hacim Kilidi (m³)',
    detail: 'Eşzamanlı işlem korumalı stok rezervasyonu ve %20 kritik uyarı',
  },
  {
    index: '03',
    title: 'Zaman Dilimli Varış Kotası',
    detail: 'Afet bölgesinde araç yığılmasını önleyen slot bazlı sevk emri',
  },
  {
    index: '04',
    title: 'Değiştirilemez Denetim Kaydı',
    detail: 'Tüm onay, sevkiyat ve kapasite hareketleri için kronolojik iz',
  },
];

const CORE_PRINCIPLES = [
  {
    index: '01',
    title: 'Sahte İhbar Koruması',
    desc: 'Tüm vatandaş ve personel bildirimleri doğrulanmış hesaplar üzerinden alınır. Her talep koordinatör onayından geçmeden sevkiyata dönüştürülmez.',
  },
  {
    index: '02',
    title: 'Rol Bazlı Yetki Ayrımı',
    desc: 'Vatandaş, koordinatör, sürücü ve depo sorumlusu yalnızca kendi yetki alanındaki ekranları görür ve yalnızca kendi rolüne tanımlı işlemleri yürütür.',
  },
  {
    index: '03',
    title: 'Doğrulanmış Saha Teslimatı',
    desc: 'Yükleme zaman dilimleriyle depo yığılması önlenir; teslimatlar araç plakası ve doğrulama koduyla kayıt altına alınır.',
  },
];

const ROLES_OVERVIEW = [
  {
    index: '01',
    tag: 'SAHA BİLDİRİMİ',
    title: 'Vatandaş ve Bölge Temsilcisi',
    desc: 'Doğrulanmış hesapla giriş yaparak afet sonrası gıda, su, barınma ve tıbbi yardım taleplerini iletir, takip koduyla sevkiyat durumunu izler.',
  },
  {
    index: '02',
    tag: 'KRİZ MASASI',
    title: 'Kriz Koordinatörü',
    desc: 'Gelen ihbarları inceler, sahte veya mükerrer bildirimleri eler, öncelikli taleplere depo, araç ve varış zaman dilimi atayarak sevk emri oluşturur.',
  },
  {
    index: '03',
    tag: 'FİLO SEVKİYATI',
    title: 'Taşıyıcı ve Saha Sürücüsü',
    desc: 'Yalnızca kendisine atanan sevkiyat görevlerini ve yükleme bilgilerini görür, yola çıkış ve plaka kodlu teslimat doğrulamasını kaydeder.',
  },
  {
    index: '04',
    tag: 'STOK VE HACİM',
    title: 'Depo Sorumlusu ve Saha Ekibi',
    desc: 'Bölgesel depoların hacim doluluk oranlarını, %20 altındaki kritik stok kalemlerini ve sahaya inen yardımların akışını anlık takip eder.',
  },
];

const WORKFLOW_STEPS = [
  { step: '01', label: 'Talep Kaydı', detail: 'Konum, kişi sayısı ve aciliyet bilgileri ile takip kodu üretilir.' },
  { step: '02', label: 'Koordinatör Teyidi', detail: 'İhbar doğrulandıktan sonra öncelik sırasına göre sevk kuyruğuna alınır.' },
  { step: '03', label: 'Kota Kontrollü Sevk', detail: 'Müsait araç, kaynak depo ve bölge varış zaman dilimi tek adımda bağlanır.' },
  { step: '04', label: 'Plaka Kodlu Teslim', detail: 'Sürücü yola çıkış ve teslimat kanıtını işler, kayıt denetim izine düşer.' },
];

export const HomeOverview: React.FC<HomeOverviewProps> = ({ onSelectTab, onOpenLogin }) => {
  const { user } = useAuth();

  return (
    <div className="w-full">
      {/* Full-bleed dark editorial hero */}
      <section className="relative bg-[#0B0D12] text-[#FAF9F6] overflow-hidden border-b border-white/10">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 opacity-[0.06]"
          style={{
            backgroundImage:
              'linear-gradient(to right, #ffffff 1px, transparent 1px), linear-gradient(to bottom, #ffffff 1px, transparent 1px)',
            backgroundSize: '64px 64px',
          }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0"
          style={{
            background:
              'radial-gradient(circle at 78% 24%, rgba(200, 30, 30, 0.14), transparent 46%)',
          }}
        />

        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16 pb-14 lg:pt-24 lg:pb-20">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-end">
            <div className="lg:col-span-7 space-y-6">
              <div className="flex items-center gap-3">
                <span className="w-8 h-px bg-[#E53935]" />
                <span className="font-mono-code text-xs uppercase tracking-[0.2em] text-white/70">
                  Afet Lojistiği ve Yardım Koordinasyonu
                </span>
              </div>

              <h1 className="text-4xl sm:text-5xl lg:text-[56px] font-bold tracking-tight leading-[1.06] text-[#FAF9F6]">
                Afet sonrası yardımları tek merkezden, doğrulanmış veriyle koordine edin.
              </h1>

              <p className="text-base sm:text-lg text-white/65 leading-relaxed max-w-2xl">
                AFLOS; yardım taleplerinin doğrulanmış hesaplarla toplanmasını, mükerrer ihbarların
                elenmesini, bölgesel depo kapasitelerinin ve taşıyıcı filoların çakışmasız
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
                  className="min-h-[48px] px-6 rounded-lg bg-white/5 hover:bg-white/10 border border-white/20 text-white font-medium text-sm transition-colors cursor-pointer"
                >
                  Hakkımızda
                </button>

                <button
                  type="button"
                  onClick={() => onSelectTab('contact')}
                  className="min-h-[48px] px-5 rounded-lg text-white/70 hover:text-white font-medium text-sm transition-colors cursor-pointer"
                >
                  İletişim
                </button>
              </div>
            </div>

            <div className="lg:col-span-5">
              <div className="rounded-xl bg-[#13161E] border border-white/10 overflow-hidden">
                <div className="px-5 py-3.5 border-b border-white/10 flex items-center justify-between">
                  <span className="font-mono-code text-[11px] uppercase tracking-[0.16em] text-white/50">
                    Operasyon Mimarisi
                  </span>
                  <span className="font-mono-code text-[11px] text-emerald-400">AKTİF</span>
                </div>
                <div className="divide-y divide-white/10">
                  {SYSTEM_LAYERS.map((layer) => (
                    <div key={layer.index} className="px-5 py-4 flex items-start gap-4">
                      <span className="font-mono-code text-xs font-semibold text-[#E53935] pt-0.5 shrink-0">
                        {layer.index}
                      </span>
                      <div>
                        <div className="text-sm font-semibold text-[#FAF9F6]">{layer.title}</div>
                        <div className="text-xs text-white/55 mt-0.5 leading-relaxed">
                          {layer.detail}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="mt-14 pt-6 border-t border-white/10 flex flex-wrap items-center justify-between gap-4 font-mono-code text-[11px] uppercase tracking-[0.14em] text-white/45">
            <span>5 Aktif Koridor · 6 Rol Bazlı Portal · PostGIS &amp; KVKK Uyumlu</span>
            <span>7/24 Kriz Masası Koordinasyonu</span>
          </div>
        </div>
      </section>

      {/* 01 / Core Principles on warm stone */}
      <section className="bg-[#F2F0EA] py-20 border-b border-[#DAD6CC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div className="max-w-2xl space-y-3">
            <div className="flex items-center gap-3">
              <span className="w-8 h-px bg-[#C81E1E]" />
              <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-[#4B5162]">
                01 / Temel İlkeler
              </span>
            </div>
            <h2 className="text-2xl sm:text-3xl lg:text-[36px] font-bold tracking-tight text-[#111318]">
              Doğrulama, Yetki ve İzlenebilirlik
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {CORE_PRINCIPLES.map((item) => (
              <div
                key={item.index}
                className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] hover:border-[#111318]/45 p-7 flex flex-col justify-between space-y-5 transition-colors"
              >
                <div className="space-y-4">
                  <div className="font-mono-code text-xs font-semibold tracking-[0.18em] text-[#C81E1E]">
                    {item.index}
                  </div>
                  <h3 className="text-lg font-bold text-[#111318] tracking-tight">{item.title}</h3>
                  <p className="text-sm text-[#4B5162] leading-relaxed">{item.desc}</p>
                </div>
                <div className="pt-4 border-t border-[#E5E1D8] font-mono-code text-[11px] uppercase tracking-[0.14em] text-[#6E7485]">
                  Sistem Standardı
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 02 / Operational Roles on dark obsidian */}
      <section className="bg-[#111318] text-[#FAF9F6] py-20 border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
            <div className="space-y-3 max-w-2xl">
              <div className="flex items-center gap-3">
                <span className="w-8 h-px bg-[#E53935]" />
                <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-white/55">
                  02 / Operasyonel Roller
                </span>
              </div>
              <h2 className="text-2xl sm:text-3xl lg:text-[36px] font-bold tracking-tight">
                Platform Kullanıcı Rolleri
              </h2>
            </div>
            <p className="text-sm text-white/55 max-w-md">
              Giriş yaptığınız hesap türüne göre yalnızca yetkili olduğunuz operasyon ekranları
              otomatik açılır.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {ROLES_OVERVIEW.map((role) => (
              <div
                key={role.index}
                className="bg-[#161922] rounded-xl border border-white/10 hover:border-white/25 p-7 space-y-4 transition-colors"
              >
                <div className="flex items-center justify-between border-b border-white/10 pb-3.5">
                  <span className="font-mono-code text-xs font-semibold text-[#E53935]">
                    {role.index}
                  </span>
                  <span className="font-mono-code text-[11px] uppercase tracking-[0.16em] text-white/45">
                    {role.tag}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-[#FAF9F6] tracking-tight">{role.title}</h3>
                <p className="text-sm text-white/65 leading-relaxed">{role.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 03 / Workflow & Access Band on deep stone */}
      <section className="bg-[#E8E5DD] py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
          <div className="lg:col-span-7 space-y-6">
            <div className="space-y-3">
              <div className="flex items-center gap-3">
                <span className="w-8 h-px bg-[#C81E1E]" />
                <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-[#4B5162]">
                  03 / Saha Akışı
                </span>
              </div>
              <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#111318]">
                İhbar Anından Saha Teslimatına Dört Adım
              </h2>
            </div>

            <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] divide-y divide-[#E5E1D8]">
              {WORKFLOW_STEPS.map((item) => (
                <div key={item.step} className="p-5 flex items-start gap-4">
                  <span className="font-mono-code text-xs font-semibold text-[#C81E1E] pt-0.5 shrink-0">
                    {item.step}
                  </span>
                  <div>
                    <div className="text-sm font-bold text-[#111318]">{item.label}</div>
                    <p className="text-xs sm:text-sm text-[#4B5162] mt-1 leading-relaxed">
                      {item.detail}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="lg:col-span-5 bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-7 sm:p-8 space-y-6">
            <div className="space-y-2">
              <div className="font-mono-code text-[11px] uppercase tracking-[0.16em] text-[#C81E1E]">
                Canlı Erişim
              </div>
              <h2 className="text-xl font-bold text-[#111318] tracking-tight">
                Canlı Harita ve Yardım Panellerine Erişin
              </h2>
              <p className="text-sm text-[#4B5162] leading-relaxed">
                İhtiyaç talebi bildirmek, canlı afet haritasını incelemek veya görevli operasyon
                panellerine geçmek için hesabınızla giriş yapın.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={user ? () => onSelectTab(ROLE_HOME_TAB[user.role]) : onOpenLogin}
                className="min-h-[46px] px-6 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] font-semibold text-sm inline-flex items-center gap-2 transition-colors cursor-pointer"
              >
                {user ? 'Panelime Git' : 'Giriş Yap'} <ArrowRight className="w-4 h-4" />
              </button>

              <button
                type="button"
                onClick={() => onSelectTab('contact')}
                className="min-h-[46px] px-5 rounded-lg border border-[#DAD6CC] bg-white hover:border-[#111318] text-[#111318] font-semibold text-sm transition-colors cursor-pointer"
              >
                İletişime Geç
              </button>
            </div>

            <div className="pt-5 border-t border-[#E5E1D8] space-y-2">
              <div className="font-mono-code text-[11px] uppercase tracking-[0.14em] text-[#6E7485]">
                Kapsanan Lojistik Koridorları
              </div>
              <div className="flex flex-wrap gap-x-3 gap-y-1 font-mono-code text-xs text-[#111318]">
                {SEEDED_ZONES.map((z) => (
                  <span key={z.id}>{z.name}</span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
