import React, { useCallback, useEffect, useMemo, useState } from 'react';
import type {
  ActiveTab,
  AidRequestDetailOut,
  DispatchResponse,
  InventoryAlertItem,
  TimeSlotResponse,
  VehicleResponse,
  WarehouseCapacityResponse,
} from './types/api';
import { AuthProvider, useAuth } from './context/AuthContext';
import { apiClient } from './services/apiClient';
import { canAccessTab, PUBLIC_TABS, ROLE_HOME_TAB } from './utils/rbac';
import { SEEDED_ZONES } from './data/mockSeedData';
import { Navbar } from './components/Navbar';
import { LoginModal } from './components/LoginModal';
import { HomeOverview } from './components/HomeOverview';
import { AboutPage } from './components/AboutPage';
import { ContactPage } from './components/ContactPage';
import { LeafletGisMap } from './components/LeafletGisMap';
import { CitizenRequestForm } from './components/CitizenRequestForm';
import { CoordinatorPanel } from './components/CoordinatorPanel';
import { CarrierMissionPanel } from './components/CarrierMissionPanel';
import { WarehouseSummary } from './components/WarehouseSummary';
import { AuditLogPanel } from './components/AuditLogPanel';

const AflosShell: React.FC = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<ActiveTab>('home');
  const [loginOpen, setLoginOpen] = useState(false);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [pickedCoords, setPickedCoords] = useState<{ lat: number; lng: number } | null>(null);

  const [requests, setRequests] = useState<AidRequestDetailOut[]>([]);
  const [dispatches, setDispatches] = useState<DispatchResponse[]>([]);
  const [warehouses, setWarehouses] = useState<WarehouseCapacityResponse[]>([]);
  const [vehicles, setVehicles] = useState<VehicleResponse[]>([]);
  const [timeSlots, setTimeSlots] = useState<TimeSlotResponse[]>([]);
  const [inventoryAlerts, setInventoryAlerts] = useState<InventoryAlertItem[]>([]);

  const loadAllOperationalData = useCallback(async () => {
    if (!user) {
      setRequests([]);
      setDispatches([]);
      setWarehouses([]);
      setVehicles([]);
      setTimeSlots([]);
      setInventoryAlerts([]);
      return;
    }

    const canViewCoordinator = canAccessTab(user.role, 'coordinator');
    const canViewDispatches = canAccessTab(user.role, 'carrier') || canViewCoordinator;
    const canViewWarehouses = canAccessTab(user.role, 'warehouses') || canViewCoordinator;

    const [reqRes, dispRes, whRes, vehRes, slotRes, alertRes] = await Promise.all([
      apiClient.listAidRequests(),
      canViewDispatches ? apiClient.listDispatches() : Promise.resolve({ items: [], total: 0 }),
      canViewWarehouses ? apiClient.listWarehouses() : Promise.resolve({ items: [], total: 0 }),
      canViewCoordinator ? apiClient.listVehicles() : Promise.resolve({ items: [], total: 0 }),
      canViewCoordinator ? apiClient.listTimeSlots() : Promise.resolve({ items: [], total: 0 }),
      canViewWarehouses
        ? apiClient.listInventoryAlerts()
        : Promise.resolve({
            generated_at: '',
            threshold_percent: 20,
            total_evaluated_items: 0,
            critical_alerts_count: 0,
            affected_warehouses_count: 0,
            items: [],
            total: 0,
          }),
    ]);
    setRequests(reqRes.items);
    setDispatches(dispRes.items);
    setWarehouses(whRes.items);
    setVehicles(vehRes.items);
    setTimeSlots(slotRes.items);
    setInventoryAlerts(alertRes.items);
  }, [user]);

  useEffect(() => {
    loadAllOperationalData();
  }, [loadAllOperationalData, refreshTrigger]);

  useEffect(() => {
    if (!user && !PUBLIC_TABS.includes(activeTab)) {
      setActiveTab('home');
    } else if (user && !canAccessTab(user.role, activeTab)) {
      setActiveTab(ROLE_HOME_TAB[user.role]);
    }
  }, [user, activeTab]);

  const handleSelectTab = useCallback(
    (tab: ActiveTab) => {
      if (PUBLIC_TABS.includes(tab)) {
        setActiveTab(tab);
        return;
      }
      if (!user) {
        setLoginOpen(true);
        return;
      }
      if (!canAccessTab(user.role, tab)) {
        setActiveTab(ROLE_HOME_TAB[user.role]);
        return;
      }
      setActiveTab(tab);
    },
    [user]
  );

  const handleDataChanged = useCallback(() => {
    setRefreshTrigger((n) => n + 1);
  }, []);

  const handleReportAtCoords = useCallback(
    (coords: { lat: number; lng: number }) => {
      if (!user || !canAccessTab(user.role, 'request')) return;
      setPickedCoords(coords);
      setActiveTab('request');
    },
    [user]
  );

  const pendingCount = useMemo(
    () => requests.filter((r) => r.review_status === 'PENDING_VERIFICATION').length,
    [requests]
  );

  const activeMissionCount = useMemo(
    () =>
      dispatches.filter((d) =>
        ['ASSIGNED', 'CONFIRMED', 'IN_TRANSIT', 'EN_ROUTE'].includes(d.status)
      ).length,
    [dispatches]
  );

  const isAuthorized = canAccessTab(user?.role, activeTab);
  const isPublicPage = PUBLIC_TABS.includes(activeTab);

  return (
    <div className="min-h-screen flex flex-col bg-[#F2F0EA] text-[#111318]">
      <Navbar
        activeTab={activeTab}
        onSelectTab={handleSelectTab}
        onOpenLogin={() => setLoginOpen(true)}
        pendingCount={pendingCount}
        activeMissionCount={activeMissionCount}
      />

      <main className={isPublicPage ? 'flex-1 w-full' : 'flex-1 max-w-[1440px] w-full mx-auto px-4 sm:px-6 py-7'}>
        {activeTab === 'home' && (
          <HomeOverview
            onSelectTab={handleSelectTab}
            onOpenLogin={() => setLoginOpen(true)}
          />
        )}

        {activeTab === 'about' && (
          <AboutPage onSelectTab={handleSelectTab} onOpenLogin={() => setLoginOpen(true)} />
        )}

        {activeTab === 'contact' && <ContactPage />}

        {!isPublicPage && (!user || !isAuthorized) && (
          <div className="max-w-lg mx-auto my-12 bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-8 text-center space-y-4">
            <div className="font-mono-code text-xs uppercase tracking-[0.18em] text-[#C81E1E]">
              YETKİLİ ERİŞİM
            </div>
            <h2 className="text-xl font-bold text-[#111318]">Erişim Yetkisi Gereklidir</h2>
            <p className="text-sm text-[#4B5162]">
              Bu operasyon ekranını görüntüleyebilmek için yetkili hesabınızla giriş yapmalısınız.
            </p>
            <button
              type="button"
              onClick={() => setLoginOpen(true)}
              className="min-h-[44px] px-6 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] font-semibold text-sm cursor-pointer transition-colors"
            >
              Giriş Yap
            </button>
          </div>
        )}

        {user && isAuthorized && activeTab === 'map' && (
          <LeafletGisMap
            refreshTrigger={refreshTrigger}
            onReportAtCoords={handleReportAtCoords}
            onGoToCoordinator={() => handleSelectTab('coordinator')}
          />
        )}

        {user && isAuthorized && activeTab === 'request' && (
          <CitizenRequestForm
            onRequestSubmitted={handleDataChanged}
            initialCoords={pickedCoords}
          />
        )}

        {user && isAuthorized && activeTab === 'coordinator' && (
          <CoordinatorPanel
            requests={requests}
            warehouses={warehouses}
            dispatches={dispatches}
            vehicles={vehicles}
            timeSlots={timeSlots}
            onDataChanged={handleDataChanged}
          />
        )}

        {user && isAuthorized && activeTab === 'carrier' && (
          <CarrierMissionPanel dispatches={dispatches} onDataChanged={handleDataChanged} />
        )}

        {user && isAuthorized && activeTab === 'warehouses' && (
          <WarehouseSummary
            warehouses={warehouses}
            inventoryAlerts={inventoryAlerts}
            onDataChanged={handleDataChanged}
          />
        )}

        {user && isAuthorized && activeTab === 'audit' && (
          <AuditLogPanel refreshTrigger={refreshTrigger} />
        )}
      </main>

      <footer className="bg-[#0D0F14] text-white/60 border-t border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-10">
          <div className="space-y-3">
            <div className="flex items-center gap-2.5">
              <span className="w-7 h-7 rounded-md bg-[#C81E1E] text-white font-mono-code font-bold text-xs inline-flex items-center justify-center">
                AF
              </span>
              <span className="font-bold text-white text-base tracking-tight">AFLOS</span>
            </div>
            <p className="text-xs text-white/55 leading-relaxed">
              Afet Lojistiği ve Yardım Koordinasyon Sistemi. Afet sonrası yardım taleplerinin
              doğrulanması, bölgesel depo hacim yönetimi ve zaman dilimli saha sevkiyatı.
            </p>
          </div>

          <div className="space-y-3">
            <div className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-white/45">
              Kurumsal
            </div>
            <div className="flex flex-col items-start gap-2 text-xs">
              <button
                type="button"
                onClick={() => handleSelectTab('home')}
                className="text-white/70 hover:text-white transition-colors cursor-pointer"
              >
                Ana Sayfa
              </button>
              <button
                type="button"
                onClick={() => handleSelectTab('about')}
                className="text-white/70 hover:text-white transition-colors cursor-pointer"
              >
                Hakkımızda
              </button>
              <button
                type="button"
                onClick={() => handleSelectTab('contact')}
                className="text-white/70 hover:text-white transition-colors cursor-pointer"
              >
                İletişim
              </button>
              {!user && (
                <button
                  type="button"
                  onClick={() => setLoginOpen(true)}
                  className="text-[#F87171] hover:text-white font-semibold transition-colors cursor-pointer"
                >
                  Hesap Girişi
                </button>
              )}
            </div>
          </div>

          <div className="space-y-3">
            <div className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-white/45">
              Aktif Koridorlar
            </div>
            <ul className="space-y-1.5 text-xs text-white/65">
              {SEEDED_ZONES.map((z) => (
                <li key={z.id}>{z.name}</li>
              ))}
            </ul>
          </div>

          <div className="space-y-3">
            <div className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.16em] text-white/45">
              7/24 Koordinasyon Hattı
            </div>
            <div className="text-sm font-semibold text-white font-mono-code">
              +90 312 000 11 22
            </div>
            <div className="text-xs text-white/65">koordinasyon@aflos.org</div>
            <div className="text-xs text-white/45 leading-relaxed">
              Ankara · Ulusal Lojistik Koordinasyon Yerleşkesi
            </div>
          </div>
        </div>

        <div className="border-t border-white/10">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono-code text-white/40">
            <span>AFLOS · AFET LOJİSTİĞİ VE YARDIM KOORDİNASYON SİSTEMİ</span>
            <span>KVKK UYUMLU · APACHE 2.0</span>
          </div>
        </div>
      </footer>

      <LoginModal
        open={loginOpen}
        onClose={() => setLoginOpen(false)}
        onAuthenticated={setActiveTab}
      />
    </div>
  );
};

export function App() {
  return (
    <AuthProvider>
      <AflosShell />
    </AuthProvider>
  );
}

export default App;
