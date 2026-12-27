import React, { useEffect, useState } from 'react';
import { LogOut, Menu, X } from 'lucide-react';
import type { ActiveTab, CurrentUser, UserRole } from '../types/api';
import { useAuth } from '../context/AuthContext';
import { ROLE_LABELS } from '../utils/triage';
import { getAllowedTabs, PUBLIC_TABS } from '../utils/rbac';

interface NavbarProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  onOpenLogin: () => void;
  pendingCount: number;
  activeMissionCount: number;
}

interface NavThemeTokens {
  readonly brandIconBox: string;
  readonly brandTitle: string;
  readonly brandSubtitle: string;
  readonly linkActive: string;
  readonly linkInactive: string;
  readonly badgeText: string;
  readonly statusText: string;
  readonly statusDotLive: string;
  readonly statusDotPreview: string;
  readonly userCard: string;
  readonly userName: string;
  readonly userRole: string;
  readonly logoutBtn: string;
  readonly loginBtn: string;
  readonly mobileToggleBtn: string;
  readonly mobileDrawer: string;
  readonly mobileItemActive: string;
  readonly mobileItemInactive: string;
  readonly mobileDivider: string;
  readonly mobileUserMeta: string;
  readonly mobileUserStrong: string;
  readonly mobileLoginBtn: string;
}

const LIGHT_NAV_THEME: NavThemeTokens = {
  brandIconBox: 'bg-[#111318] border-[#111318] group-hover:border-[#C81E1E]',
  brandTitle: 'text-[#111318]',
  brandSubtitle: 'text-[#4B5162]',
  linkActive: 'text-[#111318] after:bg-[#C81E1E] after:scale-x-100',
  linkInactive: 'text-[#4B5162] hover:text-[#111318] after:bg-[#111318] after:scale-x-0 hover:after:scale-x-100',
  badgeText: 'text-[#C81E1E]',
  statusText: 'text-[#4B5162]',
  statusDotLive: 'bg-emerald-600',
  statusDotPreview: 'bg-amber-600',
  userCard: 'border-[#DAD6CC] bg-[#FAF9F6]',
  userName: 'text-[#111318]',
  userRole: 'text-[#4B5162]',
  logoutBtn: 'border-[#DAD6CC] text-[#111318] hover:border-[#C81E1E] hover:bg-[#C81E1E] hover:text-white',
  loginBtn: 'bg-[#111318] hover:bg-[#C81E1E] text-[#FAF9F6]',
  mobileToggleBtn: 'border-[#DAD6CC] bg-[#FAF9F6] text-[#111318] hover:border-[#111318]',
  mobileDrawer: 'bg-[#FAF9F6] border-[#DAD6CC] text-[#111318]',
  mobileItemActive: 'bg-[#F2F0EA] text-[#111318] border border-[#DAD6CC]',
  mobileItemInactive: 'text-[#4B5162] hover:bg-[#F2F0EA]/70 hover:text-[#111318]',
  mobileDivider: 'border-[#DAD6CC]',
  mobileUserMeta: 'text-[#4B5162]',
  mobileUserStrong: 'text-[#111318]',
  mobileLoginBtn: 'bg-[#111318] text-[#FAF9F6]',
};

const DARK_NAV_THEME: NavThemeTokens = {
  brandIconBox: 'bg-[#161922] border-white/15 group-hover:border-[#C81E1E]',
  brandTitle: 'text-white',
  brandSubtitle: 'text-white/45',
  linkActive: 'text-white after:bg-[#E53935] after:scale-x-100',
  linkInactive: 'text-white/65 hover:text-white after:bg-white/65 after:scale-x-0 hover:after:scale-x-100',
  badgeText: 'text-[#F87171]',
  statusText: 'text-white/50',
  statusDotLive: 'bg-emerald-400',
  statusDotPreview: 'bg-amber-400',
  userCard: 'border-white/12 bg-[#161922]',
  userName: 'text-white',
  userRole: 'text-white/45',
  logoutBtn: 'border-white/15 text-white hover:border-[#E53935] hover:bg-[#E53935]',
  loginBtn: 'bg-[#E53935] hover:bg-[#C62828] text-white',
  mobileToggleBtn: 'border-white/15 bg-[#161922] text-white/80 hover:text-white',
  mobileDrawer: 'bg-[#111318] border-white/10 text-white',
  mobileItemActive: 'bg-[#161922] text-white border border-white/15',
  mobileItemInactive: 'text-white/70 hover:bg-white/5 hover:text-white',
  mobileDivider: 'border-white/10',
  mobileUserMeta: 'text-white/75',
  mobileUserStrong: 'text-white',
  mobileLoginBtn: 'bg-[#E53935] text-white',
};

function getHeaderSurfaceClass(isPublicTab: boolean, isLightTheme: boolean): string {
  if (isLightTheme) {
    return 'bg-[#F2F0EA]/95 text-[#111318] border-[#DAD6CC] shadow-xs';
  }
  if (isPublicTab) {
    return 'bg-[#0B0D12]/95 text-[#FAF9F6] border-white/10';
  }
  return 'bg-[#0C0E12]/95 text-[#FAF9F6] border-white/10';
}

function buildTabCatalog(
  role: UserRole | undefined,
  pendingCount: number,
  activeMissionCount: number
): Record<ActiveTab, { label: string; badge?: number }> {
  return {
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
      label: role === 'CARRIER' ? 'Görevlerim' : 'Sevkiyat Takibi',
      badge: activeMissionCount > 0 ? activeMissionCount : undefined,
    },
    warehouses: { label: 'Depo Durumu' },
    audit: { label: 'Denetim Kayıtları' },
  };
}

interface MobileNavDrawerProps {
  visibleTabIds: ActiveTab[];
  tabCatalog: Record<ActiveTab, { label: string; badge?: number }>;
  activeTab: ActiveTab;
  user: CurrentUser | null;
  theme: NavThemeTokens;
  onSelect: (tab: ActiveTab) => void;
  onLogout: () => void;
  onOpenLogin: () => void;
}

const MobileNavDrawer: React.FC<MobileNavDrawerProps> = ({
  visibleTabIds,
  tabCatalog,
  activeTab,
  user,
  theme,
  onSelect,
  onLogout,
  onOpenLogin,
}) => (
  <div className={`lg:hidden border-t px-4 py-4 space-y-2 transition-colors ${theme.mobileDrawer}`}>
    <div className="space-y-1">
      {visibleTabIds.map((tabId) => {
        const item = tabCatalog[tabId];
        const itemClass = activeTab === tabId ? theme.mobileItemActive : theme.mobileItemInactive;
        return (
          <button
            key={tabId}
            type="button"
            onClick={() => onSelect(tabId)}
            className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-lg text-sm font-medium ${itemClass}`}
          >
            <span>{item.label}</span>
            {item.badge !== undefined && (
              <span className={`font-mono-code text-xs ${theme.badgeText}`}>({item.badge})</span>
            )}
          </button>
        );
      })}
    </div>

    <div className={`pt-3 border-t flex items-center justify-between ${theme.mobileDivider}`}>
      {user ? (
        <>
          <div className={`text-xs ${theme.mobileUserMeta}`}>
            <strong className={theme.mobileUserStrong}>{user.full_name}</strong> ·{' '}
            {ROLE_LABELS[user.role]}
          </div>
          <button
            type="button"
            onClick={onLogout}
            className="px-3 py-1.5 rounded-lg bg-[#E53935] text-white text-xs font-semibold"
          >
            Çıkış Yap
          </button>
        </>
      ) : (
        <button
          type="button"
          onClick={onOpenLogin}
          className={`w-full py-2.5 rounded-lg text-sm font-semibold ${theme.mobileLoginBtn}`}
        >
          Giriş Yap
        </button>
      )}
    </div>
  </div>
);

export const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  onSelectTab,
  onOpenLogin,
  pendingCount,
  activeMissionCount,
}) => {
  const { user, connectionMode, logout } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);

  useEffect(() => {
    const syncScroll = () => {
      setIsScrolled(window.scrollY > 40);
    };
    syncScroll();
    window.addEventListener('scroll', syncScroll, { passive: true });
    return () => window.removeEventListener('scroll', syncScroll);
  }, []);

  const isPublicTab = PUBLIC_TABS.includes(activeTab);
  const isLightTheme = isPublicTab && isScrolled;
  const theme = isLightTheme ? LIGHT_NAV_THEME : DARK_NAV_THEME;
  const headerSurfaceClass = getHeaderSurfaceClass(isPublicTab, isLightTheme);
  const tabCatalog = buildTabCatalog(user?.role, pendingCount, activeMissionCount);
  const visibleTabIds: ActiveTab[] = user
    ? getAllowedTabs(user.role)
    : ['home', 'about', 'contact'];
  const isLive = connectionMode === 'live';

  const handleSelect = (tab: ActiveTab) => {
    onSelectTab(tab);
    setMobileMenuOpen(false);
  };

  const handleLogout = () => {
    setMobileMenuOpen(false);
    logout();
    onSelectTab('home');
  };

  const handleMobileLogin = () => {
    setMobileMenuOpen(false);
    onOpenLogin();
  };

  return (
    <header
      className={`sticky top-0 z-40 backdrop-blur-xl border-b transition-colors duration-300 ${headerSurfaceClass}`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between gap-4">
        <button
          type="button"
          onClick={() => handleSelect('home')}
          className="flex items-center gap-3 text-left shrink-0 whitespace-nowrap cursor-pointer group"
        >
          <div
            className={`w-9 h-9 rounded-lg border flex items-center justify-center shrink-0 transition-colors ${theme.brandIconBox}`}
          >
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
            <div className={`font-bold text-base tracking-tight transition-colors ${theme.brandTitle}`}>
              AFLOS
            </div>
            <div
              className={`font-mono-code text-[10px] tracking-[0.18em] mt-1 hidden sm:block transition-colors ${theme.brandSubtitle}`}
            >
              AFET LOJİSTİK
            </div>
          </div>
        </button>

        <nav className="hidden lg:flex items-center gap-6" aria-label="Ana gezinme">
          {visibleTabIds.map((tabId) => {
            const item = tabCatalog[tabId];
            const linkToneClass = activeTab === tabId ? theme.linkActive : theme.linkInactive;
            return (
              <button
                key={tabId}
                type="button"
                onClick={() => handleSelect(tabId)}
                className={`relative inline-flex items-center gap-1.5 py-2 text-sm font-medium whitespace-nowrap shrink-0 transition-colors cursor-pointer after:content-[''] after:absolute after:left-0 after:right-0 after:bottom-0 after:h-[2px] after:origin-left after:transition-transform after:duration-300 ${linkToneClass}`}
              >
                <span>{item.label}</span>
                {item.badge !== undefined && (
                  <span className={`font-mono-code text-[11px] font-semibold ${theme.badgeText}`}>
                    ({item.badge})
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-3 shrink-0">
          <span
            className={`hidden xl:inline-flex items-center gap-2 text-[11px] font-mono-code whitespace-nowrap shrink-0 transition-colors ${theme.statusText}`}
          >
            <span
              className={`w-1.5 h-1.5 rounded-full ${isLive ? theme.statusDotLive : theme.statusDotPreview}`}
            />
            {isLive ? 'Canlı Sunucu' : 'Yerel Önizleme'}
          </span>

          {user ? (
            <div
              className={`hidden sm:flex items-center gap-3 border rounded-lg px-3 py-1.5 whitespace-nowrap shrink-0 transition-colors ${theme.userCard}`}
            >
              <div className="leading-tight text-left">
                <div className={`text-xs font-semibold ${theme.userName}`}>{user.full_name}</div>
                <div className={`font-mono-code text-[10px] ${theme.userRole}`}>
                  {ROLE_LABELS[user.role]}
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className={`px-2.5 py-1.5 rounded-md border text-xs font-semibold inline-flex items-center gap-1.5 transition-colors whitespace-nowrap shrink-0 cursor-pointer ${theme.logoutBtn}`}
              >
                <LogOut className="w-3.5 h-3.5" aria-hidden="true" /> Çıkış
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenLogin}
              className={`px-5 py-2.5 rounded-lg text-xs sm:text-sm font-semibold whitespace-nowrap shrink-0 transition-colors cursor-pointer ${theme.loginBtn}`}
            >
              Giriş Yap
            </button>
          )}

          <button
            type="button"
            onClick={() => setMobileMenuOpen((v) => !v)}
            aria-expanded={mobileMenuOpen}
            className={`lg:hidden p-2.5 rounded-lg border transition-colors cursor-pointer shrink-0 ${theme.mobileToggleBtn}`}
            aria-label="Menüyü aç veya kapat"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <MobileNavDrawer
          visibleTabIds={visibleTabIds}
          tabCatalog={tabCatalog}
          activeTab={activeTab}
          user={user}
          theme={theme}
          onSelect={handleSelect}
          onLogout={handleLogout}
          onOpenLogin={handleMobileLogin}
        />
      )}
    </header>
  );
};
