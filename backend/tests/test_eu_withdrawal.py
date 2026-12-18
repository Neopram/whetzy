"""Tests for EU withdrawal waiver in checkout (21.4)."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_checkout_requires_auth(client: AsyncClient) -> None:
    r = await client.post("/api/v1/billing/checkout", json={"price_id": "price_test"})
    assert r.status_code in (401, 403)


@pytest.mark.asyncio
async def test_legacy_stripe_checkout_is_disabled_even_with_waiver(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    r = await client.post(
        "/api/v1/billing/checkout",
        json={"price_id": "price_test", "eu_withdrawal_waiver": True},
        headers=auth_headers,
    )
    # H.29 selects Paddle for web billing; the legacy Stripe checkout stays disabled.
    assert r.status_code == 410
    assert r.json()["detail"] == "stripe_legacy_billing_disabled"


@pytest.mark.asyncio
async def test_legacy_stripe_checkout_is_disabled_without_waiver(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    r = await client.post(
        "/api/v1/billing/checkout",
        json={"price_id": "price_test"},
        headers=auth_headers,
    )
    # The route is retired regardless of waiver input; no Stripe checkout may start.
    assert r.status_code == 410
    assert r.json()["detail"] == "stripe_legacy_billing_disabled"


@pytest.mark.asyncio
async def test_renewal_reminder_email_template() -> None:
    from app.services.email import _render
    subject, html = _render("renewal_reminder", "en", name="Test", plan_name="Pro", renewal_date="2026-10-26", amount="$14.99")
    assert "Test" in html
    assert "Pro" in html
    assert "2026-10-26" in html
    assert "$14.99" in html
    assert "renew" in subject.lower()

    subject_es, html_es = _render("renewal_reminder", "es", name="Test", plan_name="Pro", renewal_date="2026-10-26", amount="$14.99")
    assert "renueva" in subject_es.lower() or "renovar" in subject_es.lower() or "renuev" in subject_es.lower()
    assert "Test" in html_es
