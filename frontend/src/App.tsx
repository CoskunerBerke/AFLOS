import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Lock } from 'lucide-react';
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

  // Enforce strict RBAC whenever user logs out or switches roles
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

  return (
    <div className="min-h-screen flex flex-col bg-[#F8FAFC]">
      <Navbar
        activeTab={activeTab}
        onSelectTab={handleSelectTab}
        onOpenLogin={() => setLoginOpen(true)}
        pendingCount={pendingCount}
        activeMissionCount={activeMissionCount}
      />

      <main className="flex-1 max-w-[1440px] w-full mx-auto px-4 sm:px-6 py-6">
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

        {!PUBLIC_TABS.includes(activeTab) && (!user || !isAuthorized) && (
          <div className="max-w-lg mx-auto my-12 bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-4 shadow-sm">
            <div className="w-12 h-12 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] flex items-center justify-center mx-auto">
              <Lock className="w-6 h-6" />
            </div>
            <h2 className="text-lg font-extrabold text-slate-900">Erişim Yetkisi Gereklidir</h2>
            <p className="text-sm text-slate-600">
              Bu operasyon ekranını görüntüleyebilmek için yetkili hesabınızla giriş yapmalısınız.
            </p>
            <button
              type="button"
              onClick={() => setLoginOpen(true)}
              className="min-h-[46px] px-6 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white font-bold text-sm cursor-pointer"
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

      <footer className="bg-[#0F172A] text-slate-400 border-t border-slate-800 py-8 px-4 text-xs mt-10">
        <div className="max-w-[1440px] mx-auto grid grid-cols-1 md:grid-cols-3 gap-6 items-start">
          <div className="space-y-2">
            <div className="font-extrabold text-white text-sm">
              AFLOS · Afet Lojistiği ve Yardım Koordinasyon Sistemi
            </div>
            <p className="text-slate-400 leading-relaxed">
              Afet sonrası yardım taleplerinin doğrulanması, bölgesel depo yönetimi ve güvenli
              sevkiyat koordinasyonu platformu.
            </p>
          </div>

          <div className="space-y-2">
            <div className="font-bold text-white uppercase tracking-wider text-[11px]">
              Kurumsal
            </div>
            <div className="flex flex-wrap gap-x-4 gap-y-1.5">
              <button
                type="button"
                onClick={() => handleSelectTab('home')}
                className="hover:text-white cursor-pointer"
              >
                Ana Sayfa
              </button>
              <button
                type="button"
                onClick={() => handleSelectTab('about')}
                className="hover:text-white cursor-pointer"
              >
                Hakkımızda
              </button>
              <button
                type="button"
                onClick={() => handleSelectTab('contact')}
                className="hover:text-white cursor-pointer"
              >
                İletişim
              </button>
              {!user && (
                <button
                  type="button"
                  onClick={() => setLoginOpen(true)}
                  className="text-sky-300 hover:text-white font-semibold cursor-pointer"
                >
                  Giriş Yap
                </button>
              )}
            </div>
          </div>

          <div className="space-y-2 md:text-right">
            <div className="font-bold text-white uppercase tracking-wider text-[11px]">
              7/24 Koordinasyon Hattı
            </div>
            <div className="text-white font-bold">+90 312 000 11 22</div>
            <div>koordinasyon@aflos.org</div>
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
