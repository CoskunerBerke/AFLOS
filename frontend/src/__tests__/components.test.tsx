import React, { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { HomeOverview } from '../components/HomeOverview';
import { AboutPage } from '../components/AboutPage';
import { ContactPage } from '../components/ContactPage';
import { Navbar } from '../components/Navbar';
import { LoginModal } from '../components/LoginModal';
import { WarehouseSummary } from '../components/WarehouseSummary';
import { AuditLogPanel } from '../components/AuditLogPanel';
import { CoordinatorPanel } from '../components/CoordinatorPanel';
import { CarrierMissionPanel } from '../components/CarrierMissionPanel';
import { CitizenRequestForm } from '../components/CitizenRequestForm';
import { App } from '../App';
import { apiClient } from '../services/apiClient';
import {
  DEMO_PASSWORD,
  INITIAL_SEEDED_DISPATCHES,
  INITIAL_SEEDED_INVENTORY_ALERTS,
  INITIAL_SEEDED_REQUESTS,
  SEEDED_WAREHOUSES,
} from '../data/mockSeedData';

(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;

let container: HTMLDivElement;
let root: Root;

async function renderNode(element: React.ReactElement): Promise<void> {
  await act(async () => {
    root.render(element);
  });
}

describe('AFLOS UI components rendering & interactive flows', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new TypeError('Offline test environment'))
    );
    apiClient.resetDemoState();
    apiClient.setAccessToken(null);
    container = document.createElement('div');
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(async () => {
    await act(async () => {
      root.unmount();
    });
    container.remove();
  });

  it('renders public institutional pages cleanly without developer jargon', async () => {
    const onSelectTab = vi.fn();
    const onOpenLogin = vi.fn();

    await renderNode(
      <AuthProvider>
        <HomeOverview onSelectTab={onSelectTab} onOpenLogin={onOpenLogin} />
        <AboutPage onSelectTab={onSelectTab} onOpenLogin={onOpenLogin} />
        <ContactPage />
      </AuthProvider>
    );

    const text = container.textContent ?? '';
    expect(text).toContain('Sahte İhbar Koruması');
    expect(text).toContain('AFLOS · Afet Lojistiği ve Yardım Koordinasyon Sistemi');
    expect(text).toContain('7/24 Kriz Masası İletişim Hattı');
    expect(text).not.toContain('US-01');
  });

  it('renders Navbar and opens LoginModal with Login and Citizen Register modes', async () => {
    const onSelectTab = vi.fn();
    const onClose = vi.fn();
    const onAuthenticated = vi.fn();

    await renderNode(
      <AuthProvider>
        <Navbar
          activeTab="home"
          onSelectTab={onSelectTab}
          onOpenLogin={vi.fn()}
          pendingCount={3}
          activeMissionCount={2}
        />
        <LoginModal open={true} onClose={onClose} onAuthenticated={onAuthenticated} />
      </AuthProvider>
    );

    expect(container.textContent).toContain('Giriş Yap');
    expect(container.textContent).toContain('Vatandaş Kaydı');

    const regTabBtn = Array.from(container.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Vatandaş Kaydı')
    );
    expect(regTabBtn).toBeDefined();

    await act(async () => {
      regTabBtn!.click();
    });
    expect(container.textContent).toContain('T.C. Kimlik Numarası');
  });

  it('renders WarehouseSummary with inventory alerts and opens capacity reserve modal for WAREHOUSE_STAFF', async () => {
    await apiClient.login({ email: 'warehouse.hatay@aflos.org', password: DEMO_PASSWORD });

    await renderNode(
      <AuthProvider>
        <WarehouseSummary
          warehouses={SEEDED_WAREHOUSES}
          inventoryAlerts={INITIAL_SEEDED_INVENTORY_ALERTS}
          onDataChanged={vi.fn()}
        />
      </AuthProvider>
    );

    expect(container.textContent).toContain('Bölgesel Lojistik Depolar ve Doluluk Durumu');
    expect(container.textContent).toContain('Acil Travma Kiti');
    expect(container.textContent).toContain('Hacim Ekle');

    const reserveBtn = Array.from(container.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Hacim Ekle')
    );
    expect(reserveBtn).toBeDefined();

    await act(async () => {
      reserveBtn!.click();
    });
    expect(container.textContent).toContain('Depoya Hacim Ekle');
  });

  it('renders AuditLogPanel for ADMIN with seeded audit entries and filters', async () => {
    await apiClient.login({ email: 'admin@aflos.org', password: DEMO_PASSWORD });

    await renderNode(<AuditLogPanel refreshTrigger={0} />);

    expect(container.textContent).toContain('Sistem Denetim ve İşlem Kayıtları');
    expect(container.textContent).toContain('Sevk Emri Açıldı');
    expect(container.textContent).toContain('Depo Hacmi Eklendi');
  });

  it('renders CoordinatorPanel and opens live Dispatch modal with vehicles and time slots', async () => {
    const vehicles = (await apiClient.listVehicles()).items;
    const timeSlots = (await apiClient.listTimeSlots()).items;

    await renderNode(
      <CoordinatorPanel
        requests={INITIAL_SEEDED_REQUESTS}
        warehouses={SEEDED_WAREHOUSES}
        dispatches={INITIAL_SEEDED_DISPATCHES}
        vehicles={vehicles}
        timeSlots={timeSlots}
        onDataChanged={vi.fn()}
      />
    );

    expect(container.textContent).toContain('Öncelikli Talep Kuyruğu ve Sevk Yönetimi');
    const dispatchBtn = Array.from(container.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Sevk Emri Aç')
    );
    expect(dispatchBtn).toBeDefined();

    await act(async () => {
      dispatchBtn!.click();
    });
    expect(container.textContent).toContain('Sevk Emri Oluştur');
    expect(container.textContent).toContain('31 AFL 101');
  });

  it('renders CarrierMissionPanel without out-of-scope QR options and renders CitizenRequestForm', async () => {
    await apiClient.login({ email: 'carrier1@aflos.org', password: DEMO_PASSWORD });

    await renderNode(
      <AuthProvider>
        <CarrierMissionPanel dispatches={INITIAL_SEEDED_DISPATCHES} onDataChanged={vi.fn()} />
        <CitizenRequestForm onRequestSubmitted={vi.fn()} />
      </AuthProvider>
    );

    const text = container.textContent ?? '';
    expect(text).toContain('Size Atanan Sevk Görevleri');
    expect(text).toContain('Plaka ve Teslimat Doğrulama Kodu');
    expect(text).not.toContain('QR Kodu');
    expect(text).toContain('Afet Sonrası İhtiyaç Talebi Bildir');
  });

  it('renders root App shell on Home tab for unauthenticated visitors', async () => {
    await renderNode(<App />);
    expect(container.textContent).toContain('AFLOS');
    expect(container.textContent).toContain('Giriş Yap veya Kayıt Ol');
  });
});
