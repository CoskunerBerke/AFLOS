import React from 'react';
import {
  CheckCircle2,
  Globe,
  HeartHandshake,
  Lock,
  MapPin,
  ShieldCheck,
  Truck,
} from 'lucide-react';
import type { ActiveTab } from '../types/api';
import { SEEDED_ZONES } from '../data/mockSeedData';

interface AboutPageProps {
  onSelectTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
}

export const AboutPage: React.FC<AboutPageProps> = ({ onSelectTab, onOpenLogin }) => {
  const pillars = [
    {
      icon: <ShieldCheck className="w-5 h-5 text-[#DC2626]" />,
      title: 'Doğrulanmış ve Güvenilir Bildirim',
      text: 'Afet sonrası yardım taleplerinin doğrulanmış kullanıcı hesapları üzerinden alınmasını sağlayarak sahte ve mükerrer ihbarları engeller.',
    },
    {
      icon: <Truck className="w-5 h-5 text-[#2563EB]" />,
      title: 'Uçtan Uca Lojistik Takibi',
      text: 'Depo stokları, araç kapasiteleri ve yükleme zaman dilimleri tek merkezden koordine edilerek yardımların doğru bölgeye zamanında ulaşması sağlanır.',
    },
    {
      icon: <Lock className="w-5 h-5 text-[#16A34A]" />,
      title: 'KVKK ve Veri Gizliliği',
      text: 'Afetzedelerin iletişim bilgileri ve tam adresleri kamuya açık ekranlarda gizlenir; her işlem kayıt altına alınarak şeffaflık korunur.',
    },
    {
      icon: <HeartHandshake className="w-5 h-5 text-[#D97706]" />,
      title: 'Çok Paydaşlı Koordinasyon',
      text: 'Kriz koordinatörleri, saha sürücüleri, depo sorumluları ve gönüllüler aynı canlı veri kaynağı üzerinden çakışmasız çalışır.',
    },
  ];

  return (
    <div className="space-y-8">
      <section className="rounded-3xl bg-gradient-to-br from-[#0F172A] via-[#1E293B] to-[#0F172A] text-white p-7 sm:p-10 shadow-lg border border-slate-800">
        <div className="max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/20 border border-blue-400/30 text-blue-200 text-xs font-bold">
            <Globe className="w-3.5 h-3.5" /> Hakkımızda
          </div>
          <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight">
            AFLOS · Afet Lojistiği ve Yardım Koordinasyon Sistemi
          </h1>
          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            AFLOS, afet ve acil durumlarda yardım taleplerinin toplanması, önceliklendirilmesi,
            bölgesel depoların yönetilmesi ve sahaya güvenli sevkiyat yapılması amacıyla geliştirilmiş
            bütünleşik bir koordinasyon platformudur.
          </p>
        </div>
      </section>

      <section className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {pillars.map((p) => (
          <div
            key={p.title}
            className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-3"
          >
            <div className="w-11 h-11 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-center">
              {p.icon}
            </div>
            <h2 className="text-base font-extrabold text-slate-900">{p.title}</h2>
            <p className="text-sm text-slate-600 leading-relaxed">{p.text}</p>
          </div>
        ))}
      </section>

      <section className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-xs space-y-5">
        <div>
          <h2 className="text-lg font-extrabold text-slate-900">Aktif Koordinasyon Bölgeleri</h2>
          <p className="text-sm text-slate-500 mt-1">
            Sistem şu anda beş ana lojistik koridorunda bölgesel depolar ve saha ekipleriyle
            entegre çalışmaktadır.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {SEEDED_ZONES.map((z) => (
            <div
              key={z.id}
              className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex items-center gap-3"
            >
              <MapPin className="w-5 h-5 text-[#DC2626] shrink-0" />
              <div>
                <div className="text-sm font-bold text-slate-900">{z.name}</div>
                <div className="text-xs text-slate-500">Aktif Saha Koordinasyonu</div>
              </div>
            </div>
          ))}
        </div>

        <div className="pt-4 border-t border-slate-200 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2 text-xs sm:text-sm text-slate-600 font-medium">
            <CheckCircle2 className="w-4 h-4 text-[#16A34A]" />
            Uluslararası insani yardım standartları ve KVKK veri koruma ilkeleriyle tam uyumludur.
          </div>
          <div className="flex flex-wrap gap-2.5">
            <button
              type="button"
              onClick={() => onSelectTab('contact')}
              className="px-4 py-2.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 text-xs font-bold cursor-pointer"
            >
              İletişime Geç
            </button>
            <button
              type="button"
              onClick={onOpenLogin}
              className="px-4 py-2.5 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white text-xs font-bold cursor-pointer"
            >
              Personel Girişi Yap
            </button>
          </div>
        </div>
      </section>
    </div>
  );
};
