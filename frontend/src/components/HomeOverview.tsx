import React from 'react';
import {
  Activity,
  ArrowRight,
  Building2,
  CheckCircle2,
  ClipboardList,
  Lock,
  LogIn,
  ShieldCheck,
  Truck,
  Users,
} from 'lucide-react';
import type { ActiveTab } from '../types/api';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/triage';
import { ROLE_HOME_TAB } from '../utils/rbac';

interface HomeOverviewProps {
  onSelectTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
}

export const HomeOverview: React.FC<HomeOverviewProps> = ({ onSelectTab, onOpenLogin }) => {
  const { user } = useAuth();

  const rolesOverview = [
    {
      icon: <ClipboardList className="w-5 h-5 text-[#DC2626]" />,
      title: 'Vatandaş ve Bölge Temsilcisi',
      desc: 'Doğrulanmış hesapla giriş yaparak afet sonrası gıda, su, barınma ve tıbbi yardım taleplerini iletir, takip koduyla sevkiyat durumunu izler.',
    },
    {
      icon: <Activity className="w-5 h-5 text-[#2563EB]" />,
      title: 'Kriz Koordinatörü',
      desc: 'Gelen ihbarları inceler, sahte veya mükerrer bildirimleri eler, öncelikli taleplere depo ve araç atayarak sevk emri oluşturur.',
    },
    {
      icon: <Truck className="w-5 h-5 text-[#D97706]" />,
      title: 'Taşıyıcı ve Saha Sürücüsü',
      desc: 'Yalnızca kendisine atanan sevkiyat görevlerini ve yükleme saatlerini görür, yola çıkış ve teslimat doğrulamasını kaydeder.',
    },
    {
      icon: <Building2 className="w-5 h-5 text-[#16A34A]" />,
      title: 'Depo Sorumlusu ve Saha Ekibi',
      desc: 'Bölgesel depoların hacim doluluk oranlarını, kritik stok seviyelerini ve sahaya inen yardımların teslimini anlık takip eder.',
    },
  ];

  return (
    <div className="space-y-10">
      {/* Institutional Landing Hero */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#0F172A] via-[#1E293B] to-[#0F172A] text-white p-7 sm:p-12 shadow-lg border border-slate-800">
        <div className="max-w-3xl space-y-5 relative z-10">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/20 border border-blue-400/30 text-blue-200 text-xs font-bold">
            <ShieldCheck className="w-3.5 h-3.5" />
            Afet Sonrası Doğrulanmış Yardım ve Lojistik Koordinasyonu
          </div>

          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight">
            Felaket sonrası yardımları hızlı, düzenli ve güvenilir biçimde koordine edin.
          </h1>

          <p className="text-sm sm:text-lg text-slate-300 leading-relaxed max-w-2xl">
            AFLOS; afet sonrası yardım ihtiyaçlarının doğrulanmış hesaplarla toplanmasını, sahte ve
            mükerrer ihbarların engellenmesini, bölgesel depoların ve taşıyıcı filoların tek merkezden
            yönetilmesini sağlar.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            {user ? (
              <button
                type="button"
                onClick={() => onSelectTab(ROLE_HOME_TAB[user.role])}
                className="min-h-[52px] px-6 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white font-extrabold text-sm inline-flex items-center gap-2 shadow-md transition-colors cursor-pointer"
              >
                {ROLE_LABELS[user.role]} Paneline Geç <ArrowRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="button"
                onClick={onOpenLogin}
                className="min-h-[52px] px-6 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white font-extrabold text-sm inline-flex items-center gap-2 shadow-md transition-colors cursor-pointer"
              >
                <LogIn className="w-4 h-4" />
                Giriş Yap veya Kayıt Ol
              </button>
            )}

            <button
              type="button"
              onClick={() => onSelectTab('about')}
              className="min-h-[52px] px-6 rounded-xl bg-white/10 hover:bg-white/15 border border-white/20 text-white font-bold text-sm inline-flex items-center gap-2 transition-colors cursor-pointer"
            >
              Hakkımızda
            </button>

            <button
              type="button"
              onClick={() => onSelectTab('contact')}
              className="min-h-[52px] px-5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/20 text-white font-bold text-sm inline-flex items-center gap-2 transition-colors cursor-pointer"
            >
              İletişim
            </button>
          </div>
        </div>
      </section>

      {/* Why Verified Access & Anti-Fake Report Architecture */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-3">
          <div className="w-11 h-11 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] flex items-center justify-center">
            <Lock className="w-5 h-5" />
          </div>
          <h2 className="text-base font-extrabold text-slate-900">Sahte İhbar Koruması</h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            Tüm vatandaş ve personel bildirimleri doğrulanmış hesaplar üzerinden alınır. Her talep
            koordinatör onayından geçmeden sevkiyata dönüştürülmez.
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-3">
          <div className="w-11 h-11 rounded-xl bg-blue-50 border border-blue-200 text-[#2563EB] flex items-center justify-center">
            <Users className="w-5 h-5" />
          </div>
          <h2 className="text-base font-extrabold text-slate-900">Rol Bazlı Yetki Ayrımı</h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            Vatandaş, koordinatör, sürücü ve depo sorumlusu yalnızca kendi yetki alanındaki
            ekranları görür ve yalnızca kendi rolüne tanımlı işlemleri gerçekleştirebilir.
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-3">
          <div className="w-11 h-11 rounded-xl bg-emerald-50 border border-emerald-200 text-[#16A34A] flex items-center justify-center">
            <CheckCircle2 className="w-5 h-5" />
          </div>
          <h2 className="text-base font-extrabold text-slate-900">Doğrulanmış Saha Teslimatı</h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            Yükleme zaman dilimleriyle depo yığılması önlenir; teslimatlar araç plakası ve doğrulama
            koduyla kayıt altına alınır.
          </p>
        </div>
      </section>

      {/* Operational Roles Overview */}
      <section className="space-y-5">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="text-2xl font-extrabold text-slate-900">Platform Kullanıcı Rolleri</h2>
          <p className="text-sm text-slate-500 mt-1">
            Giriş yaptığınız hesap türüne göre size özel operasyon ekranı otomatik açılır.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {rolesOverview.map((r) => (
            <div
              key={r.title}
              className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs flex items-start gap-4"
            >
              <div className="w-11 h-11 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-center shrink-0">
                {r.icon}
              </div>
              <div>
                <h3 className="text-base font-extrabold text-slate-900">{r.title}</h3>
                <p className="text-sm text-slate-600 mt-1 leading-relaxed">{r.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Call To Action */}
      <section className="bg-white rounded-3xl border border-slate-200 p-6 sm:p-8 shadow-xs flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
        <div className="space-y-2 max-w-2xl">
          <h2 className="text-xl font-extrabold text-slate-900">
            Canlı Harita ve Yardım Panellerine Erişin
          </h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            İhtiyaç talebi bildirmek, canlı afet haritasını incelemek veya görevli operasyon
            panellerine geçmek için hesabınızla giriş yapın.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <button
            type="button"
            onClick={user ? () => onSelectTab(ROLE_HOME_TAB[user.role]) : onOpenLogin}
            className="min-h-[48px] px-6 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white font-extrabold text-sm inline-flex items-center gap-2 cursor-pointer transition-colors"
          >
            <LogIn className="w-4 h-4" />
            {user ? 'Panelime Git' : 'Giriş Yap'}
          </button>

          <button
            type="button"
            onClick={() => onSelectTab('contact')}
            className="min-h-[48px] px-5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 font-bold text-sm inline-flex items-center gap-1.5 cursor-pointer transition-colors"
          >
            İletişime Geç <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </section>
    </div>
  );
};
