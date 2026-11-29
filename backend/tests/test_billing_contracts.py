"""Contract tests for the legacy Stripe checkout rail.

No test in this module contacts Stripe: invalid requests must be rejected before
any provider API method is called.
"""
from __future__ import annotations

from unittest.mock import Mock

import pytest

from app.core.config import settings
from app.services import stripe_service


@pytest.mark.asyncio
async def test_stripe_checkout_requires_withdrawal_waiver(
    client, auth_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "STRIPE_LEGACY_BILLING_ENABLED", True)
    response = await client.post(
        "/api/v1/billing/checkout",
        json={"price_id": "price_plus_test"},
        headers=auth_headers,
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "eu_withdrawal_waiver_required"


@pytest.mark.asyncio
async def test_legacy_stripe_rail_is_closed_by_default(client, auth_headers, monkeypatch):
    monkeypatch.setattr(settings, "STRIPE_LEGACY_BILLING_ENABLED", False)

    checkout = await client.post(
        "/api/v1/billing/checkout",
        json={"price_id": "price_plus_test", "eu_withdrawal_waiver": True},
        headers=auth_headers,
    )
    webhook = await client.post(
        "/api/v1/billing/webhook",
        content=b"{}",
        headers={"stripe-signature": "not-checked-while-disabled"},
    )
    assert checkout.status_code == 410
    assert checkout.json()["detail"] == "stripe_legacy_billing_disabled"
    assert webhook.status_code == 410
    assert webhook.json()["detail"] == "stripe_legacy_billing_disabled"


def test_stripe_checkout_rejects_arbitrary_price_before_provider_call(
    user, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "STRIPE_SECRET_KEY", "sk_test_configured")
    monkeypatch.setattr(settings, "STRIPE_PRICE_PLUS", "price_plus_configured")
    monkeypatch.setattr(settings, "STRIPE_PRICE_PRO", "")
    monkeypatch.setattr(settings, "STRIPE_PRICE_CREATOR", "")
    provider = Mock()
    monkeypatch.setattr(stripe_service, "stripe", provider)

    with pytest.raises(ValueError, match="Unrecognized Stripe price ID"):
        stripe_service.create_checkout_session(user, "price_supplied_by_client")

    provider.Customer.create.assert_not_called()
    provider.checkout.Session.create.assert_not_called()


def test_stripe_checkout_allows_only_configured_catalog_price(
    user, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "STRIPE_SECRET_KEY", "sk_test_configured")
    monkeypatch.setattr(settings, "STRIPE_PRICE_PLUS", "price_plus_configured")
    monkeypatch.setattr(settings, "STRIPE_PRICE_PRO", "")
    monkeypatch.setattr(settings, "STRIPE_PRICE_CREATOR", "")
    provider = Mock()
    provider.Customer.create.return_value = {"id": "cus_test"}
    provider.checkout.Session.create.return_value = {"url": "https://checkout.stripe.test/session"}
    monkeypatch.setattr(stripe_service, "stripe", provider)

    url = stripe_service.create_checkout_session(user, "price_plus_configured")

    assert url == "https://checkout.stripe.test/session"
    provider.Customer.create.assert_called_once()
    provider.checkout.Session.create.assert_called_once()
    assert provider.checkout.Session.create.call_args.kwargs["line_items"] == [
        {"price": "price_plus_configured", "quantity": 1}
    ]
