"""Playwright acceptance tests for the Sprint 4 AFLOS operational workflow."""

from __future__ import annotations

import re
import uuid

from playwright.sync_api import Page, expect

DEMO_PASSWORD = "aflos-demo-2026"
VEHICLE_THREE_ID = "e17d9bdb-061a-51bd-8426-7d63f433c738"


def sign_in(page: Page, email: str, full_name: str) -> None:
    """Authenticate through the visible login modal, not a preloaded token."""
    page.locator("header").get_by_role(
        "button", name="Giriş Yap", exact=True
    ).click()
    page.locator('input[type="email"]').fill(email)
    page.locator('input[type="password"]').fill(DEMO_PASSWORD)
    page.get_by_role("button", name="Giriş Yap", exact=True).last.click()
    expect(page.locator("header").get_by_text(full_name, exact=True)).to_be_visible()
    expect(page.locator('input[type="email"]')).to_have_count(0)


def sign_out(page: Page) -> None:
    page.locator("header").get_by_role(
        "button", name="Çıkış", exact=True
    ).click()
    expect(
        page.locator("header").get_by_role("button", name="Giriş Yap", exact=True)
    ).to_be_visible()


def bearer_token(page: Page) -> str:
    token = page.evaluate("window.localStorage.getItem('aflos_access_token')")
    assert isinstance(token, str) and token
    return token


def test_reporter_to_coordinator_to_carrier_delivery_flow(
    page: Page, e2e_urls: dict[str, str]
) -> None:
    """Exercise Login -> Aid Request -> GIS -> Approval/Dispatch -> Delivery -> RBAC."""
    # 1. Reporter logs in and submits a real aid request through the UI.
    sign_in(page, "reporter1@aflos.org", "Ayşe Şimşek")
    navigation = page.get_by_role("navigation", name="Ana gezinme")
    expect(navigation.get_by_role("button", name="İhtiyaç Bildir")).to_be_visible()
    expect(navigation.get_by_role("button", name="Koordinatör Masası")).to_have_count(0)

    unique_note = f"Playwright QA request {uuid.uuid4()}"
    navigation.get_by_role("button", name="İhtiyaç Bildir").click()
    expect(
        page.get_by_role("heading", name="Afet Sonrası İhtiyaç Talebi Bildir")
    ).to_be_visible()
    page.locator("#affected-people").fill("10000")
    page.get_by_placeholder(
        "Örn: Odabaşı Mah. Atatürk Bulvarı No:12 Antakya"
    ).fill("Playwright test alanı, Antakya/Hatay")
    page.get_by_placeholder("+90 555 123 45 67").fill("+90 555 000 00 71")
    page.get_by_placeholder(
        "Örn: 2 aile açık alanda bekliyor, kronik ilaç ihtiyacı mevcut."
    ).fill(unique_note)
    page.get_by_role(
        "button", name="Acil Yardım Talebini Gönder", exact=True
    ).click()
    expect(
        page.get_by_role("heading", name="Yardım Talebiniz Kaydedildi")
    ).to_be_visible()
    tracking_code = page.get_by_text("Resmi Takip Kodunuz", exact=True).locator(
        "xpath=following-sibling::div[1]"
    )
    expect(tracking_code).to_have_text(re.compile(r"^AFLOS-TRK-[A-Z0-9]{8}$"))

    # 2. GIS map loads the backend GeoJSON layers for the authenticated reporter.
    navigation.get_by_role("button", name="Canlı Harita").click()
    expect(page.locator(".leaflet-container")).to_be_visible()
    expect(page.get_by_text("Katman ve Filtreler", exact=True)).to_be_visible()

    reporter_token = bearer_token(page)
    reporter_audit = page.context.request.get(
        f"{e2e_urls['backend']}/api/v1/admin/audit-logs",
        headers={"Authorization": f"Bearer {reporter_token}"},
    )
    assert reporter_audit.status == 403, reporter_audit.text()

    # 3. Coordinator verifies the just-created request and opens a dispatch order.
    sign_out(page)
    sign_in(page, "coordinator@aflos.org", "Kaan Kılınç")
    expect(
        page.get_by_text("Kriz Masası Koordinatör Merkezi", exact=True)
    ).to_be_visible()
    # The API client requests the supported 100-item page so this new request
    # remains visible even when seeded requests have higher triage scores.
    state_filter = page.get_by_role("combobox").nth(1)
    state_filter.select_option("PENDING")

    request_text = page.locator("p").filter(has_text=unique_note)
    expect(request_text).to_have_count(1)
    expect(request_text).to_be_visible()
    request_card = request_text.locator(
        "xpath=ancestor::div[contains(@class, 'bg-white') and contains(@class, 'border')][1]"
    )
    request_card.get_by_role("button", name="Onayla", exact=True).click()

    # Once approved, the request is no longer part of the PENDING filter.
    # Wait until it disappears, then switch to VERIFIED to access its dispatch action.
    expect(
        page.get_by_text("talep doğrulandı ve sevk için hazır.", exact=False)
    ).to_be_visible()
    expect(request_text).to_have_count(0)
    state_filter.select_option("VERIFIED")

    request_text = page.locator("p").filter(has_text=unique_note)
    expect(request_text).to_have_count(1)
    request_card = request_text.locator(
        "xpath=ancestor::div[contains(@class, 'bg-white') and contains(@class, 'border')][1]"
    )
    dispatch_button = request_card.get_by_role(
        "button", name="Sevk Emri Aç", exact=True
    )
    expect(dispatch_button).to_be_visible()
    dispatch_button.click()

    dispatch_modal = page.get_by_role("heading", name="Sevk Emri Oluştur").locator(
        "xpath=ancestor::div[contains(@class, 'bg-white')][1]"
    )
    # Vehicle 1 and 2 already have seeded missions; use available vehicle 3.
    dispatch_modal.locator("select").nth(0).select_option(value=VEHICLE_THREE_ID)
    dispatch_modal.get_by_role(
        "button", name="Sevk Emrini Onayla", exact=True
    ).click()
    expect(page.get_by_text("Sevk emri oluşturuldu", exact=False)).to_be_visible()

    # 4. The assigned carrier starts transit and completes the handover.
    sign_out(page)
    sign_in(page, "carrier3@aflos.org", "Fatma Kaya")
    expect(
        page.get_by_role("heading", name="Size Atanan Sevk Görevleri")
    ).to_be_visible()
    expect(page.get_by_text("27 AFL 303", exact=True)).to_be_visible()
    page.get_by_role("button", name="Yola Çıktım", exact=True).click()
    page.get_by_role("button", name="Teslim Edildi", exact=True).wait_for(
        state="visible"
    )
    page.get_by_role("button", name="Teslim Edildi", exact=True).click()
    expect(page.get_by_text("Teslimat Tamamlandı", exact=True)).to_be_visible()

    # 5. Carrier has no coordinator UI access and is denied the admin audit API.
    carrier_navigation = page.get_by_role("navigation", name="Ana gezinme")
    expect(
        carrier_navigation.get_by_role("button", name="Koordinatör Masası")
    ).to_have_count(0)
    carrier_token = bearer_token(page)
    carrier_audit = page.context.request.get(
        f"{e2e_urls['backend']}/api/v1/admin/audit-logs",
        headers={"Authorization": f"Bearer {carrier_token}"},
    )
    assert carrier_audit.status == 403, carrier_audit.text()


def test_invalid_login_keeps_user_unauthenticated(page: Page) -> None:
    """An invalid password must not expose authenticated navigation or a token."""
    page.locator("header").get_by_role(
        "button", name="Giriş Yap", exact=True
    ).click()
    page.locator('input[type="email"]').fill("reporter1@aflos.org")
    page.locator('input[type="password"]').fill("not-the-demo-password")
    page.get_by_role("button", name="Giriş Yap", exact=True).last.click()

    expect(page.get_by_text("Invalid credentials.", exact=True)).to_be_visible()
    expect(
        page.get_by_role("navigation", name="Ana gezinme").get_by_role(
            "button", name="Canlı Harita"
        )
    ).to_have_count(0)
    assert page.evaluate("window.localStorage.getItem('aflos_access_token')") is None
