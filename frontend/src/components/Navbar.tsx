import React, { useState } from 'react';
import {
  Activity,
  Building2,
  ClipboardCheck,
  Home,
  Info,
  LogIn,
  LogOut,
  Mail,
  Map as MapIcon,
  Menu,
  Radio,
  ShieldAlert,
  Truck,
  UserCheck,
  X,
} from 'lucide-react';
import type { ActiveTab } from '../types/api';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/triage';
import { getAllowedTabs } from '../utils/rbac';

interface NavbarProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
  pendingCount: number;
  activeMissionCount: number;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  onSelectTab,
  onOpenLogin,
  pendingCount,
  activeMissionCount,
}) => {
  const { user, connectionMode, logout } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const tabCatalog: Record<
    ActiveTab,
    { label: string; icon: React.ReactNode; badge?: number }
  > = {
    home: { label: 'Ana Sayfa', icon: <Home className="w-4 h-4 shrink-0" /> },
    about: { label: 'Hakkımızda', icon: <Info className="w-4 h-4 shrink-0" /> },
    contact: { label: 'İletişim', icon: <Mail className="w-4 h-4 shrink-0" /> },
    map: { label: 'Canlı Harita', icon: <MapIcon className="w-4 h-4 shrink-0" /> },
    request: { label: 'İhtiyaç Bildir', icon: <ShieldAlert className="w-4 h-4 shrink-0" /> },
    coordinator: {
      label: 'Koordinatör Masası',
      icon: <Activity className="w-4 h-4 shrink-0" />,
      badge: pendingCount > 0 ? pendingCount : undefined,
    },
    carrier: {
      label: user?.role === 'CARRIER' ? 'Görevlerim' : 'Sevkiyat Takibi',
      icon: <Truck className="w-4 h-4 shrink-0" />,
      badge: activeMissionCount > 0 ? activeMissionCount : undefined,
    },
    warehouses: { label: 'Depo Durumu', icon: <Building2 className="w-4 h-4 shrink-0" /> },
    audit: { label: 'Denetim Kayıtları', icon: <ClipboardCheck className="w-4 h-4 shrink-0" /> },
  };

  // Before login: strictly public corporate website (Ana Sayfa, Hakkımızda, İletişim)
  // After login: strictly the authenticated role's permitted operational screens
  const visibleTabIds: ActiveTab[] = user
    ? getAllowedTabs(user.role)
    : ['home', 'about', 'contact'];

  const handleSelect = (tab: ActiveTab) => {
    onSelectTab(tab);
    setMobileMenuOpen(false);
  };

  const handleLogout = () => {
    setMobileMenuOpen(false);
    logout();
    onSelectTab('home');
  };

  return (
    <header className="sticky top-0 z-40 bg-[#0F172A] text-white border-b border-slate-800 shadow-md">
      <div className="bg-[#DC2626] px-4 py-1 text-xs font-semibold flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Radio className="w-3.5 h-3.5 animate-pulse" />
          <span>AFLOS · Afet Sonrası Yardım Lojistiği ve Koordinasyon Platformu</span>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-bold ${
            connectionMode === 'live'
              ? 'bg-emerald-950/70 text-emerald-200 border border-emerald-400/40'
              : 'bg-amber-950/70 text-amber-200 border border-amber-400/40'
          }`}
        >
          <span
            className={`w-2 h-2 rounded-full ${
              connectionMode === 'live' ? 'bg-emerald-400' : 'bg-amber-400'
            }`}
          />
          {connectionMode === 'live' ? 'Canlı Sunucu Bağlı' : 'Yerel Önizleme'}
        </span>
      </div>

      <div className="max-w-[1440px] mx-auto px-4 h-16 flex items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => handleSelect('home')}
          className="flex items-center gap-2.5 text-left shrink-0 cursor-pointer"
        >
          <div className="w-10 h-10 rounded-xl bg-[#DC2626] flex items-center justify-center font-extrabold text-lg tracking-tight shadow-inner">
            AF
          </div>
          <div className="leading-tight">
            <div className="font-extrabold text-base tracking-tight text-white">AFLOS</div>
            <div className="text-[11px] text-slate-400 font-medium hidden sm:block">
              Afet Lojistik Koordinasyon
            </div>
          </div>
        </button>

        <nav className="hidden lg:flex items-center gap-1" aria-label="Ana gezinme">
          {visibleTabIds.map((tabId) => {
            const item = tabCatalog[tabId];
            const isActive = activeTab === tabId;
            return (
              <button
                key={tabId}
                type="button"
                onClick={() => handleSelect(tabId)}
                className={`relative inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-semibold whitespace-nowrap transition-all cursor-pointer ${
                  isActive
                    ? 'bg-[#2563EB] text-white shadow-sm'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }`}
              >
                {item.icon}
                <span>{item.label}</span>
                {item.badge !== undefined && (
                  <span
                    className={`ml-0.5 px-1.5 py-0.5 text-[11px] font-bold rounded-full ${
                      isActive ? 'bg-white text-[#2563EB]' : 'bg-[#DC2626] text-white'
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2 shrink-0">
          {user ? (
            <div className="hidden sm:flex items-center gap-2.5 bg-slate-800/90 border border-slate-700 rounded-lg px-3 py-1.5 whitespace-nowrap">
              <UserCheck className="w-4 h-4 text-emerald-400 shrink-0" />
              <div className="leading-tight text-left">
                <div className="text-xs font-bold text-white">{user.full_name}</div>
                <div className="text-[10px] text-slate-400 font-medium">
                  {ROLE_LABELS[user.role]}
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="ml-1 px-2.5 py-1 rounded-md bg-slate-700 hover:bg-red-600 text-xs font-bold text-white inline-flex items-center gap-1 transition-colors cursor-pointer"
              >
                <LogOut className="w-3.5 h-3.5" /> Çıkış
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenLogin}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-xs sm:text-sm font-bold text-white shadow-sm whitespace-nowrap transition-colors cursor-pointer"
            >
              <LogIn className="w-4 h-4" />
              <span>Giriş Yap</span>
            </button>
          )}

          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="lg:hidden p-2.5 rounded-lg bg-slate-800 text-slate-200 hover:bg-slate-700 cursor-pointer"
            aria-label="Menüyü aç veya kapat"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="lg:hidden bg-slate-900 border-t border-slate-800 px-4 py-3 space-y-2">
          <div className="space-y-1">
            {visibleTabIds.map((tabId) => {
              const item = tabCatalog[tabId];
              const isActive = activeTab === tabId;
              return (
                <button
                  key={tabId}
                  type="button"
                  onClick={() => handleSelect(tabId)}
                  className={`w-full flex items-center justify-between px-4 py-3 rounded-lg text-sm font-semibold ${
                    isActive ? 'bg-[#2563EB] text-white' : 'text-slate-300 hover:bg-slate-800'
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    {item.icon}
                    {item.label}
                  </span>
                  {item.badge !== undefined && (
                    <span className="px-2 py-0.5 text-xs font-bold rounded-full bg-[#DC2626] text-white">
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          <div className="pt-2 border-t border-slate-800 flex items-center justify-between">
            {user ? (
              <>
                <div className="text-xs text-slate-300">
                  <strong>{user.full_name}</strong> · {ROLE_LABELS[user.role]}
                </div>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="px-3 py-1.5 rounded-lg bg-red-600 text-white text-xs font-bold"
                >
                  Çıkış Yap
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  onOpenLogin();
                }}
                className="w-full py-2.5 rounded-lg bg-[#2563EB] text-white text-sm font-bold"
              >
                Giriş Yap
              </button>
            )}
          </div>
        </div>
      )}
    </header>
  );
};
