import React, { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { HomeOverview } from '../components/HomeOverview';
import { HeroCanvas } from '../components/HeroCanvas';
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

function createMockCanvasContext(): CanvasRenderingContext2D {
  const mockGradient = { addColorStop: vi.fn() } as unknown as CanvasGradient;
  return {
    fillStyle: '',
    strokeStyle: '',
    lineWidth: 1,
    globalAlpha: 1,
    shadowBlur: 0,
    shadowColor: '',
    font: '',
    textAlign: 'left',
    textBaseline: 'alphabetic',
    lineCap: 'butt',
    lineJoin: 'miter',
    clearRect: vi.fn(),
    fillRect: vi.fn(),
    strokeRect: vi.fn(),
    beginPath: vi.fn(),
    closePath: vi.fn(),
    moveTo: vi.fn(),
    lineTo: vi.fn(),
    quadraticCurveTo: vi.fn(),
    bezierCurveTo: vi.fn(),
    arc: vi.fn(),
    ellipse: vi.fn(),
    stroke: vi.fn(),
    fill: vi.fn(),
    save: vi.fn(),
    restore: vi.fn(),
    setTransform: vi.fn(),
    resetTransform: vi.fn(),
    scale: vi.fn(),
    translate: vi.fn(),
    rotate: vi.fn(),
    setLineDash: vi.fn(),
    fillText: vi.fn(),
    strokeText: vi.fn(),
    measureText: vi.fn().mockReturnValue({ width: 48 }),
    createRadialGradient: vi.fn().mockReturnValue(mockGradient),
    createLinearGradient: vi.fn().mockReturnValue(mockGradient),
  } as unknown as CanvasRenderingContext2D;
}

describe('AFLOS UI components rendering & interactive flows', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new TypeError('Offline test environment'))
    );
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
    Object.defineProperty(window, 'scrollY', {
      value: 0,
      writable: true,
      configurable: true,
    });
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
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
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
    expect(text).toContain('Rol Bazlı Yetki Ayrımı');
    expect(text).toContain('Doğrulanmış Saha Teslimatı');
    expect(text).toContain('Giriş Yap veya Kayıt Ol');
    expect(text).toContain('AFLOS · Afet Lojistiği ve Yardım Koordinasyon Sistemi');
    expect(text).toContain('7/24 Kriz Masası İletişim Hattı');
    expect(text).not.toContain('US-01');
  });

  it('switches HomeOverview showcase tabs, toggles FAQ accordion, triggers scroll cue and observer reveal', async () => {
    const onSelectTab = vi.fn();
    const onOpenLogin = vi.fn();
    const scrollIntoViewMock = vi.fn();
    Element.prototype.scrollIntoView = scrollIntoViewMock;

    let observerCallback: IntersectionObserverCallback | null = null;
    const observeMock = vi.fn();
    const unobserveMock = vi.fn();
    const disconnectMock = vi.fn();

    class MockIntersectionObserver {
      constructor(cb: IntersectionObserverCallback) {
        observerCallback = cb;
      }
      observe = observeMock;
      unobserve = unobserveMock;
      disconnect = disconnectMock;
    }

    vi.stubGlobal('IntersectionObserver', MockIntersectionObserver);

    await renderNode(
      <AuthProvider>
        <HomeOverview onSelectTab={onSelectTab} onOpenLogin={onOpenLogin} />
      </AuthProvider>
    );

    expect(observeMock).toHaveBeenCalled();
    const revealTargets = Array.from(container.querySelectorAll<HTMLElement>('[data-reveal]'));
    expect(revealTargets.length).toBeGreaterThan(0);

    await act(async () => {
      observerCallback?.(
        revealTargets.map(
          (target) =>
            ({
              target,
              isIntersecting: true,
            }) as unknown as IntersectionObserverEntry
        ),
        {} as IntersectionObserver
      );
    });
    expect(revealTargets[0].classList.contains('aflos-reveal-visible')).toBe(true);
    expect(unobserveMock).toHaveBeenCalled();

    // Scroll cue smoothly scrolls to #ilkeler
    const scrollCueBtn = Array.from(container.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Aşağı Kaydır')
    );
    expect(scrollCueBtn).toBeDefined();
    await act(async () => {
      scrollCueBtn!.click();
    });
    expect(scrollIntoViewMock).toHaveBeenCalledWith({ behavior: 'smooth' });

    // Default showcase tab: Canli CBS Haritasi
    expect(container.textContent).toContain('aflos.vercel.app/harita');
    expect(container.textContent).toContain('DOĞU AKDENİZ – GÜNEYDOĞU İKMAL AĞI');

    // Switch to Tab 02: Kriz Masasi Triyaji
    const triageTab = Array.from(
      container.querySelectorAll<HTMLButtonElement>('button[role="tab"]')
    ).find((b) => b.textContent?.includes('Kriz Masası Triyajı'));
    expect(triageTab).toBeDefined();
    await act(async () => {
      triageTab!.click();
    });
    expect(triageTab!.getAttribute('aria-selected')).toBe('true');
    expect(container.textContent).toContain('aflos.vercel.app/koordinator');
    expect(container.textContent).toContain('AFLOS-TRK-1001X');

    // Switch to Tab 03: Depo Hacim Kilidi
    const warehouseTab = Array.from(
      container.querySelectorAll<HTMLButtonElement>('button[role="tab"]')
    ).find((b) => b.textContent?.includes('Depo Hacim Kilidi'));
    expect(warehouseTab).toBeDefined();
    await act(async () => {
      warehouseTab!.click();
    });
    expect(warehouseTab!.getAttribute('aria-selected')).toBe('true');
    expect(container.textContent).toContain('aflos.vercel.app/depolar');
    expect(container.textContent).toContain('Hatay Antakya Saha Deposu');
    expect(container.textContent).toContain('Acil Travma Kiti');

    // Toggle FAQ <details> accordion items
    const detailsItems = Array.from(container.querySelectorAll('details'));
    expect(detailsItems.length).toBe(4);
    const firstSummary = detailsItems[0].querySelector('summary');
    expect(firstSummary).not.toBeNull();
    await act(async () => {
      firstSummary!.click();
    });
    expect(detailsItems[0].textContent).toContain('koordinatörünün');
    expect(detailsItems[1].textContent).toContain('MERNİS');
    expect(detailsItems[2].textContent).toContain('KVKK');
    expect(detailsItems[3].textContent).toContain('optimistik hacim kilidiyle');

    // Navigation & login CTA actions
    const aboutBtn = Array.from(container.querySelectorAll('button')).find(
      (b) => b.textContent?.trim() === 'Hakkımızda'
    );
    const contactBtn = Array.from(container.querySelectorAll('button')).find(
      (b) => b.textContent?.trim() === 'İletişim'
    );
    const showcaseCta = Array.from(container.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Canlı Panele Giriş Yap')
    );

    await act(async () => {
      aboutBtn!.click();
      contactBtn!.click();
      showcaseCta!.click();
    });
    expect(onSelectTab).toHaveBeenCalledWith('about');
    expect(onSelectTab).toHaveBeenCalledWith('contact');
    expect(onOpenLogin).toHaveBeenCalled();

    // Authenticated HomeOverview routes directly to the user's role home tab
    await apiClient.login({ email: 'coordinator@aflos.org', password: DEMO_PASSWORD });
    await renderNode(
      <AuthProvider key="authenticated-home">
        <HomeOverview onSelectTab={onSelectTab} onOpenLogin={onOpenLogin} />
      </AuthProvider>
    );
    const roleCta = Array.from(container.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Paneline Geç')
    );
    expect(roleCta).toBeDefined();
    await act(async () => {
      roleCta!.click();
    });
    expect(onSelectTab).toHaveBeenCalledWith('coordinator');
    const faqPanelBtn = Array.from(container.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Panelime Git')
    );
    expect(faqPanelBtn).toBeDefined();
    await act(async () => {
      faqPanelBtn!.click();
    });
    expect(onSelectTab).toHaveBeenCalledWith('coordinator');
  });

  it('renders HeroCanvas with 2D context animation, pointer parallax, resize, reduced motion, and null context guard', async () => {
    const mockCtx = createMockCanvasContext();
    const getContextSpy = vi
      .spyOn(HTMLCanvasElement.prototype, 'getContext')
      .mockReturnValue(mockCtx as unknown as RenderingContext);
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({
      width: 1280,
      height: 720,
      top: 0,
      left: 0,
      bottom: 720,
      right: 1280,
      x: 0,
      y: 0,
      toJSON: () => ({}),
    });

    let frameCalls = 0;
    const rafSpy = vi.fn((cb: FrameRequestCallback) => {
      frameCalls += 1;
      if (frameCalls <= 3) {
        cb(frameCalls * 400);
      }
      return frameCalls;
    });
    const cafSpy = vi.fn();
    const resizeObserveMock = vi.fn();
    const resizeDisconnectMock = vi.fn();
    class MockResizeObserver {
      observe = resizeObserveMock;
      unobserve = vi.fn();
      disconnect = resizeDisconnectMock;
    }

    vi.stubGlobal('ResizeObserver', MockResizeObserver);
    vi.stubGlobal('requestAnimationFrame', rafSpy);
    vi.stubGlobal('cancelAnimationFrame', cafSpy);
    vi.stubGlobal(
      'matchMedia',
      vi.fn().mockReturnValue({
        matches: false,
        media: '(prefers-reduced-motion: reduce)',
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      })
    );

    await renderNode(
      <div className="relative w-[1280px] h-[720px]">
        <HeroCanvas />
      </div>
    );

    const canvas = container.querySelector('canvas');
    expect(canvas).not.toBeNull();
    expect(getContextSpy).toHaveBeenCalledWith('2d');
    expect(mockCtx.beginPath).toHaveBeenCalled();

    await act(async () => {
      window.dispatchEvent(new MouseEvent('mousemove', { clientX: 640, clientY: 360 }));
      window.dispatchEvent(new Event('resize'));
      window.dispatchEvent(new Event('mouseleave'));
    });

    await act(async () => {
      root.unmount();
    });
    expect(cafSpy).toHaveBeenCalled();
    expect(resizeObserveMock).toHaveBeenCalled();
    expect(resizeDisconnectMock).toHaveBeenCalled();

    // Reduced-motion static render path
    root = createRoot(container);
    vi.stubGlobal(
      'matchMedia',
      vi.fn().mockReturnValue({
        matches: true,
        media: '(prefers-reduced-motion: reduce)',
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      })
    );

    await renderNode(<HeroCanvas />);
    expect(container.querySelector('canvas')).not.toBeNull();
    const clearCallsBeforeResize = (mockCtx.clearRect as ReturnType<typeof vi.fn>).mock.calls.length;
    await act(async () => {
      window.dispatchEvent(new Event('resize'));
    });
    expect(
      (mockCtx.clearRect as ReturnType<typeof vi.fn>).mock.calls.length
    ).toBeGreaterThanOrEqual(clearCallsBeforeResize);

    // Null 2D context safety fallback
    getContextSpy.mockReturnValue(null);
    await act(async () => {
      root.unmount();
    });
    root = createRoot(container);
    await renderNode(<HeroCanvas />);
    expect(container.querySelector('canvas')).not.toBeNull();
  });

  it('renders Navbar with scroll-aware public theme transition and opens LoginModal with Login and Citizen Register modes', async () => {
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

    const headerBeforeScroll = container.querySelector('header');
    expect(headerBeforeScroll).not.toBeNull();
    expect(headerBeforeScroll?.className).toContain('bg-[#0B0D12]/95');

    // Scroll down past threshold to trigger warm stone navbar theme
    await act(async () => {
      Object.defineProperty(window, 'scrollY', {
        value: 120,
        writable: true,
        configurable: true,
      });
      window.dispatchEvent(new Event('scroll'));
    });
    expect(headerBeforeScroll?.className).toContain('bg-[#F2F0EA]/95');

    const menuToggle = container.querySelector('button[aria-label="Menüyü aç veya kapat"]');
    expect(menuToggle).not.toBeNull();
    await act(async () => {
      (menuToggle as HTMLButtonElement).click();
    });

    // Scroll back to top
    await act(async () => {
      Object.defineProperty(window, 'scrollY', {
        value: 0,
        writable: true,
        configurable: true,
      });
      window.dispatchEvent(new Event('scroll'));
    });
    expect(headerBeforeScroll?.className).toContain('bg-[#0B0D12]/95');

    // Authenticated Navbar on scrolled public tab + operational tab + logout
    await apiClient.login({ email: 'coordinator@aflos.org', password: DEMO_PASSWORD });
    await act(async () => {
      Object.defineProperty(window, 'scrollY', {
        value: 120,
        writable: true,
        configurable: true,
      });
      window.dispatchEvent(new Event('scroll'));
    });
    await renderNode(
      <AuthProvider key="authenticated-navbar-home">
        <Navbar
          activeTab="home"
          onSelectTab={onSelectTab}
          onOpenLogin={vi.fn()}
          pendingCount={3}
          activeMissionCount={2}
        />
      </AuthProvider>
    );
    expect(container.textContent).toContain('Kaan Kılınç');
    expect(container.querySelector('header')?.className).toContain('bg-[#F2F0EA]/95');

    await renderNode(
      <AuthProvider key="authenticated-navbar-coordinator">
        <Navbar
          activeTab="coordinator"
          onSelectTab={onSelectTab}
          onOpenLogin={vi.fn()}
          pendingCount={3}
          activeMissionCount={2}
        />
        <LoginModal open={true} onClose={onClose} onAuthenticated={onAuthenticated} />
      </AuthProvider>
    );
    expect(container.querySelector('header')?.className).toContain('bg-[#0C0E12]/95');
    const logoutBtn = Array.from(container.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Çıkış')
    );
    expect(logoutBtn).toBeDefined();
    await act(async () => {
      logoutBtn!.click();
    });
    expect(onSelectTab).toHaveBeenCalledWith('home');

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
