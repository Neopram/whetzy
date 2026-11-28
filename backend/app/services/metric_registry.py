"""Metadata registry for the existing Owner KPI dashboard.

This is the first W2 slice, not the complete admin metric registry required by
series 55.5. Other dashboard endpoints must be migrated only after their
current definitions and owner/population contracts have been reconciled.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True, slots=True)
class MetricDefinition:
    key: str
    unit: str
    source: tuple[str, ...]
    formula: str
    window: str
    population: str
    null_semantics: str
    limitations: tuple[str, ...] = ()
    owner_decision_required: bool = False


ADMIN_KPI_REGISTRY: Mapping[str, MetricDefinition] = MappingProxyType({
    "registered": MetricDefinition(
        key="registered",
        unit="users",
        source=("users.id", "users.role", "users.is_internal"),
        formula="COUNT(users.id) WHERE role != 'owner' AND is_internal = false",
        window="current snapshot at request time",
        population="Excludes owner role and rows marked is_internal=false? No: only rows where is_internal is false are included.",
        null_semantics="null when there are no eligible users; otherwise integer count",
    ),
    "paying": MetricDefinition(
        key="paying",
        unit="users",
        source=("users.subscription_status", "users.role", "users.is_internal"),
        formula="COUNT(users.id) WHERE subscription_status IN PAYING_STATUSES AND role != 'owner' AND is_internal = false",
        window="current snapshot at request time",
        population="Excludes owner role and rows marked internal; current PAYING_STATUSES contains active only.",
        null_semantics="null when there are no eligible users; otherwise integer count",
    ),
    "mrr_usd": MetricDefinition(
        key="mrr_usd",
        unit="USD/month",
        source=("users.subscription_tier", "users.subscription_status", "core.prices.PRICES"),
        formula="SUM(monthly canonical price for each paying, non-owner, non-internal subscription tier)",
        window="current recurring monthly run-rate; not historical revenue recognized in the selected month",
        population="Excludes owner role and rows marked internal; counts only PAYING_STATUSES (currently active).",
        null_semantics="null when there are no eligible users; otherwise 0 or a positive USD amount",
        limitations=("Does not equal cash collected or recognized accounting revenue.",),
    ),
    "retention_d30": MetricDefinition(
        key="retention_d30",
        unit="percent",
        source=("users.created_at", "study_sessions.user_id", "study_sessions.started_at"),
        formula="COUNT(DISTINCT eligible users with a session in the last 7 days) / COUNT(users created at least 30 days ago) * 100",
        window="eligible cohort is 30+ days old; activity window is the last 7 days",
        population="Current implementation does not exclude owner/internal accounts; owner policy 55.3 remains unresolved.",
        null_semantics="null when the eligible cohort denominator is zero",
        limitations=("The D30 label means cohort age >= 30 days, not activity on exactly day 30.",),
        owner_decision_required=True,
    ),
    "nps": MetricDefinition(
        key="nps",
        unit="score",
        source=(),
        formula="not available; no NPS survey model or response source exists",
        window="not measured",
        population="not measured",
        null_semantics="always null until an approved survey source and methodology exist",
        limitations=("Do not replace missing data with an estimate.",),
    ),
    "k_factor": MetricDefinition(
        key="k_factor",
        unit="ratio",
        source=("referrals.status", "users.id", "users.is_internal"),
        formula="COUNT(referrals.status='credited') / COUNT(non-owner, non-internal users)",
        window="all-time credited referrals divided by current user snapshot",
        population="Denominator excludes owner/internal; referral numerator is not filtered to the same population. Owner policy 55.3 remains unresolved.",
        null_semantics="null when the eligible user denominator is zero",
        limitations=("Descriptive ratio only; not causal viral coefficient proof.",),
        owner_decision_required=True,
    ),
    "referral_pct": MetricDefinition(
        key="referral_pct",
        unit="percent",
        source=("referrals.status", "users.id", "users.is_internal"),
        formula="k_factor * 100 (same underlying credited-referral count and denominator)",
        window="all-time credited referrals divided by current user snapshot",
        population="Same mixed numerator/denominator population as k_factor; owner policy 55.3 remains unresolved.",
        null_semantics="null when the eligible user denominator is zero",
        limitations=("A display conversion of k_factor, not an independent metric.",),
        owner_decision_required=True,
    ),
})

if len(ADMIN_KPI_REGISTRY) != len(set(ADMIN_KPI_REGISTRY)):
    raise RuntimeError("Duplicate Admin KPI registry keys")

for _key, _definition in ADMIN_KPI_REGISTRY.items():
    if _key != _definition.key:
        raise RuntimeError(f"Metric registry key mismatch: {_key} != {_definition.key}")
