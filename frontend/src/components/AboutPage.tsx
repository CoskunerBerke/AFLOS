import React from 'react';
import { ArrowRight } from 'lucide-react';
import type { ActiveTab } from '../types/api';
import { SEEDED_ZONES } from '../data/mockSeedData';

interface AboutPageProps {
  onSelectTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
}

const PILLARS = [
  {
    index: '01',
    title: 'Doğrulanmış ve Güvenilir Bildirim',
    text: 'Afet sonrası yardım taleplerinin doğrulanmış kullanıcı hesapları üzerinden alınmasını sağlayarak sahte ve mükerrer ihbarları engeller.',
  },
  {
    index: '02',
    title: 'Uçtan Uca Lojistik Takibi',
    text: 'Depo stokları, araç kapasiteleri ve yükleme zaman dilimleri tek merkezden koordine edilerek yardımların doğru bölgeye zamanında ulaşması sağlanır.',
  },
  {
    index: '03',
    title: 'KVKK ve Veri Gizliliği',
    text: 'Afetzedelerin iletişim bilgileri ve tam adresleri kamuya açık ekranlarda gizlenir; her işlem kayıt altına alınarak şeffaflık korunur.',
  },
  {
    index: '04',
    title: 'Çok Paydaşlı Koordinasyon',
    text: 'Kriz koordinatörleri, saha sürücüleri, depo sorumluları ve gönüllüler aynı canlı veri kaynağı üzerinden çakışmasız çalışır.',
  },
];

export const AboutPage: React.FC<AboutPageProps> = ({ onSelectTab, onOpenLogin }) => {
  return (
    <div className="w-full">
      <section className="bg-[#0B0D12] text-[#FAF9F6] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 lg:py-20 space-y-5">
          <div className="flex items-center gap-3">
            <span className="w-8 h-px bg-[#E53935]" />
            <span className="font-mono-code text-xs uppercase tracking-[0.2em] text-white/60">
              Kurumsal Hakkımızda
            </span>
          </div>
          <h1 className="text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight max-w-4xl leading-tight">
            AFLOS · Afet Lojistiği ve Yardım Koordinasyon Sistemi
          </h1>
          <p className="text-sm sm:text-base text-white/65 leading-relaxed max-w-2xl">
            AFLOS, afet ve acil durumlarda yardım taleplerinin toplanması, önceliklendirilmesi,
            bölgesel depoların yönetilmesi ve sahaya güvenli sevkiyat yapılması amacıyla geliştirilmiş
            bütünleşik bir koordinasyon platformudur.
          </p>
        </div>
      </section>

      <section className="bg-[#F2F0EA] py-16 border-b border-[#DAD6CC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
          <div className="flex items-center gap-3">
            <span className="w-8 h-px bg-[#C81E1E]" />
            <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-[#4B5162]">
              01 / Çalışma Prensipleri
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {PILLARS.map((p) => (
              <div
                key={p.index}
                className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-7 space-y-3"
              >
                <div className="font-mono-code text-xs font-semibold text-[#C81E1E]">{p.index}</div>
                <h2 className="text-lg font-bold text-[#111318] tracking-tight">{p.title}</h2>
                <p className="text-sm text-[#4B5162] leading-relaxed">{p.text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="bg-[#E8E5DD] py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
            <div className="space-y-2">
              <div className="flex items-center gap-3">
                <span className="w-8 h-px bg-[#C81E1E]" />
                <span className="font-mono-code text-xs uppercase tracking-[0.18em] text-[#4B5162]">
                  02 / Saha Kapsamı
                </span>
              </div>
              <h2 className="text-2xl font-bold text-[#111318] tracking-tight">
                Aktif Koordinasyon Bölgeleri
              </h2>
              <p className="text-sm text-[#4B5162]">
                Sistem beş ana lojistik koridorunda bölgesel depolar ve saha ekipleriyle entegre
                çalışmaktadır.
              </p>
            </div>
          </div>

          <div className="bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] divide-y divide-[#E5E1D8]">
            {SEEDED_ZONES.map((z, idx) => (
              <div
                key={z.id}
                className="px-6 py-4 flex flex-wrap items-center justify-between gap-3"
              >
                <div className="flex items-center gap-4">
                  <span className="font-mono-code text-xs font-semibold text-[#C81E1E]">
                    0{idx + 1}
                  </span>
                  <span className="text-sm font-bold text-[#111318]">{z.name}</span>
                </div>
                <div className="flex items-center gap-6 font-mono-code text-xs text-[#6E7485]">
                  <span>
                    {z.latitude.toFixed(4)}, {z.longitude.toFixed(4)}
                  </span>
                  <span className="text-[#15803D] font-semibold">AKTİF</span>
                </div>
              </div>
            ))}
          </div>

          <div className="pt-2 flex flex-wrap items-center justify-between gap-4">
            <p className="text-xs sm:text-sm text-[#4B5162]">
              Uluslararası insani yardım standartları ve KVKK veri koruma ilkeleriyle uyumludur.
            </p>
            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => onSelectTab('contact')}
                className="min-h-[44px] px-5 rounded-lg border border-[#DAD6CC] bg-[#FAF9F6] hover:border-[#111318] text-[#111318] text-xs font-semibold transition-colors cursor-pointer"
              >
                İletişime Geç
              </button>
              <button
                type="button"
                onClick={onOpenLogin}
                className="min-h-[44px] px-5 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] text-xs font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer"
              >
                Personel Girişi Yap <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
