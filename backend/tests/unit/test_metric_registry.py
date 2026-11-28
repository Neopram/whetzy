from __future__ import annotations

import pytest

from app.api.v1.endpoints.admin import _price_for
from app.core.prices import PRICES
from app.services.metric_registry import ADMIN_KPI_REGISTRY


EXPECTED_ADMIN_KPIS = {
    "registered",
    "paying",
    "mrr_usd",
    "retention_d30",
    "nps",
    "k_factor",
    "referral_pct",
}


def test_owner_kpi_registry_covers_the_current_dashboard_contract() -> None:
    assert set(ADMIN_KPI_REGISTRY) == EXPECTED_ADMIN_KPIS

    for key, definition in ADMIN_KPI_REGISTRY.items():
        assert definition.key == key
        assert definition.unit
        assert definition.formula
        assert definition.window
        assert definition.population
        assert definition.null_semantics
        assert isinstance(definition.source, tuple)
        assert len(definition.source) > 0 or key == "nps"


def test_owner_kpi_registry_exposes_unresolved_population_decision() -> None:
    # Do not silently normalize cohort populations before the Owner resolves 55.3.
    assert ADMIN_KPI_REGISTRY["retention_d30"].owner_decision_required
    assert ADMIN_KPI_REGISTRY["k_factor"].owner_decision_required
    assert ADMIN_KPI_REGISTRY["referral_pct"].owner_decision_required
    assert not ADMIN_KPI_REGISTRY["registered"].owner_decision_required
    assert not ADMIN_KPI_REGISTRY["paying"].owner_decision_required


def test_referral_percent_is_a_derived_display_not_a_second_formula() -> None:
    assert "k_factor * 100" in ADMIN_KPI_REGISTRY["referral_pct"].formula
    assert "COUNT(referrals.status='credited')" in ADMIN_KPI_REGISTRY["k_factor"].formula


@pytest.mark.parametrize(
    ("stored_tier", "canonical_price_key"),
    [
        ("plus", "pro"),
        ("pro", "pro_max"),
        ("creator", "creator"),
    ],
)
def test_admin_mrr_uses_canonical_adr41_price_map(
    stored_tier: str, canonical_price_key: str
) -> None:
    assert _price_for(stored_tier) == float(PRICES[canonical_price_key])


@pytest.mark.parametrize("unknown_tier", [None, "", "legacy_unknown"])
def test_unknown_subscription_tier_does_not_invent_mrr(
    unknown_tier: str | None,
) -> None:
    assert _price_for(unknown_tier) == 0.0
