import React, { useState } from 'react';
import { LogOut, Menu, X } from 'lucide-react';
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

  const tabCatalog: Record<ActiveTab, { label: string; badge?: number }> = {
    home: { label: 'Ana Sayfa' },
    about: { label: 'Hakkımızda' },
    contact: { label: 'İletişim' },
    map: { label: 'Canlı Harita' },
    request: { label: 'İhtiyaç Bildir' },
    coordinator: {
      label: 'Koordinatör Masası',
      badge: pendingCount > 0 ? pendingCount : undefined,
    },
    carrier: {
      label: user?.role === 'CARRIER' ? 'Görevlerim' : 'Sevkiyat Takibi',
      badge: activeMissionCount > 0 ? activeMissionCount : undefined,
    },
    warehouses: { label: 'Depo Durumu' },
    audit: { label: 'Denetim Kayıtları' },
  };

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
    <header className="sticky top-0 z-40 bg-[#0C0E12]/95 backdrop-blur-xl text-[#FAF9F6] border-b border-white/10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between gap-4">
        <button
          type="button"
          onClick={() => handleSelect('home')}
          className="flex items-center gap-3 text-left shrink-0 cursor-pointer group"
        >
          <div className="w-9 h-9 rounded-lg bg-[#161922] border border-white/15 flex items-center justify-center shrink-0 group-hover:border-[#C81E1E] transition-colors">
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
              className="text-[#E53935]"
            >
              <path
                d="M12 3L21 19H3L12 3Z"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinejoin="round"
              />
              <path d="M12 10V14" stroke="#FAF9F6" strokeWidth="2" strokeLinecap="round" />
              <circle cx="12" cy="17" r="1" fill="#FAF9F6" />
            </svg>
          </div>
          <div className="leading-none">
            <div className="font-bold text-base tracking-tight text-white">AFLOS</div>
            <div className="font-mono-code text-[10px] tracking-[0.18em] text-white/45 mt-1 hidden sm:block">
              AFET LOJİSTİK
            </div>
          </div>
        </button>

        <nav className="hidden lg:flex items-center gap-6" aria-label="Ana gezinme">
          {visibleTabIds.map((tabId) => {
            const item = tabCatalog[tabId];
            const isActive = activeTab === tabId;
            return (
              <button
                key={tabId}
                type="button"
                onClick={() => handleSelect(tabId)}
                className={`relative inline-flex items-center gap-1.5 py-2 text-sm font-medium whitespace-nowrap border-b-2 transition-colors cursor-pointer ${
                  isActive
                    ? 'border-[#E53935] text-white'
                    : 'border-transparent text-white/65 hover:text-white'
                }`}
              >
                <span>{item.label}</span>
                {item.badge !== undefined && (
                  <span className="font-mono-code text-[11px] font-semibold text-[#F87171]">
                    ({item.badge})
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-3 shrink-0">
          <span className="hidden xl:inline-flex items-center gap-2 text-[11px] font-mono-code text-white/50 whitespace-nowrap shrink-0">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                connectionMode === 'live' ? 'bg-emerald-400' : 'bg-amber-400'
              }`}
            />
            {connectionMode === 'live' ? 'Canlı Sunucu' : 'Yerel Önizleme'}
          </span>

          {user ? (
            <div className="hidden sm:flex items-center gap-3 border border-white/12 bg-[#161922] rounded-lg px-3 py-1.5 whitespace-nowrap shrink-0">
              <div className="leading-tight text-left">
                <div className="text-xs font-semibold text-white">{user.full_name}</div>
                <div className="font-mono-code text-[10px] text-white/45">
                  {ROLE_LABELS[user.role]}
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="px-2.5 py-1.5 rounded-md border border-white/15 hover:border-[#E53935] hover:bg-[#E53935] text-xs font-semibold text-white inline-flex items-center gap-1.5 transition-colors whitespace-nowrap shrink-0 cursor-pointer"
              >
                <LogOut className="w-3.5 h-3.5" /> Çıkış
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenLogin}
              className="px-5 py-2.5 rounded-lg bg-[#E53935] hover:bg-[#C62828] text-xs sm:text-sm font-semibold text-white whitespace-nowrap shrink-0 transition-colors cursor-pointer"
            >
              Giriş Yap
            </button>
          )}

          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="lg:hidden p-2.5 rounded-lg border border-white/15 bg-[#161922] text-white/80 hover:text-white cursor-pointer"
            aria-label="Menüyü aç veya kapat"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="lg:hidden bg-[#111318] border-t border-white/10 px-4 py-4 space-y-2">
          <div className="space-y-1">
            {visibleTabIds.map((tabId) => {
              const item = tabCatalog[tabId];
              const isActive = activeTab === tabId;
              return (
                <button
                  key={tabId}
                  type="button"
                  onClick={() => handleSelect(tabId)}
                  className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-lg text-sm font-medium ${
                    isActive
                      ? 'bg-[#161922] text-white border border-white/15'
                      : 'text-white/70 hover:bg-white/5 hover:text-white'
                  }`}
                >
                  <span>{item.label}</span>
                  {item.badge !== undefined && (
                    <span className="font-mono-code text-xs text-[#F87171]">({item.badge})</span>
                  )}
                </button>
              );
            })}
          </div>

          <div className="pt-3 border-t border-white/10 flex items-center justify-between">
            {user ? (
              <>
                <div className="text-xs text-white/75">
                  <strong>{user.full_name}</strong> · {ROLE_LABELS[user.role]}
                </div>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="px-3 py-1.5 rounded-lg bg-[#E53935] text-white text-xs font-semibold"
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
                className="w-full py-2.5 rounded-lg bg-[#E53935] text-white text-sm font-semibold"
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
