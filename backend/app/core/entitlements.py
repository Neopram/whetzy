"""Server-side feature entitlements / tier gating (7.3).

Tier hierarchy: free < plus < pro < creator

Nombres de cara al usuario (ADR-41, dueño 2026-09-24): ``plus`` = **Pro**
($14.99/mes), ``pro`` = **Pro Max** ($19.99/mes), ``creator`` = **Creador**
($99.99/mes: todo lo de Pro Max + publicar bootcamps en el marketplace, con
80/20 de cada venta). Los ids internos no cambian: están en la base de datos
y en los webhooks de proveedores de pago.

Callers use ``require_tier`` as a FastAPI Depends factory:

    @router.get("/premium-feature")
    async def premium_feature(
        _: None = Depends(require_tier("plus")),
        user: User = Depends(get_current_user),
    ): ...

Or call ``user_meets_tier`` directly in endpoint bodies for conditional gating
(e.g. when a single endpoint accepts different modes with different tiers).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from fastapi import Depends, HTTPException, status

from app.core.security import get_current_user
from app.models.user import User

_TIER_RANK: dict[str | None, int] = {
    None: 0,
    "free": 0,
    "plus": 1,
    "pro": 2,
    "creator": 3,
}

# Tiers that count as "premium" even when subscription_tier is NULL
# (e.g. grandfathered is_premium accounts)
_PREMIUM_BYPASS_TIERS = {"plus", "pro", "creator"}


def user_meets_tier(user: User, minimum: str) -> bool:
    """Return True if *user* has at least the *minimum* tier.

    Users with ``is_premium=True`` but no explicit ``subscription_tier``
    are treated as "plus" for backwards compatibility.

    A lapsed subscription counts as free (39.31): ``subscription_expires_at``
    is maintained by payment-provider webhooks (Stripe, Paddle and RevenueCat), and
    the ``customer.subscription.deleted`` handler clears ``is_premium`` but
    never resets ``subscription_tier`` — so without this check, a canceled
    or expired paid plan kept full tier access forever through the stale
    field. ``None`` still means "no expiry" (grandfathered accounts that
    predate the payment rails, or accounts an admin set up by hand).

    Plan time won through referrals (``granted_tier``) counts too, while in
    date; the higher of the two wins (``effective_tier``).
    """
    return _TIER_RANK.get(effective_tier(user), 0) >= _TIER_RANK.get(minimum, 0)


def _expired(moment: datetime | None) -> bool:
    if moment is None:
        return False
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment <= datetime.now(UTC)


def effective_tier(user: User) -> str:
    """The higher of the paid subscription and the referral grant.

    The paid tier counts only while the subscription is *live*. The two
    columns say different things and both are needed:

    - `subscription_tier` names the plan the subscription is or was;
    - `is_premium` says whether there is paid access right now.

    Every rail writes them together (Paddle, Stripe and RevenueCat all set
    `is_premium = False` when a subscription is canceled, paused, refunded or
    deleted, and RevenueCat deliberately leaves it alone on a *cancelling*
    event because access continues until the paid period ends). Honouring
    `subscription_tier` on its own let a canceled or refunded subscription
    keep full access, because the tier label was enough to pass
    `user_meets_tier`. The expiry timestamp cannot be the only other thing
    that cuts access: not every revocation path writes it, and comparing it
    against the clock races with the clock's resolution when the revocation
    and the check land in the same tick.

    A lapsed subscription still counts as free (39.31):
    `subscription_expires_at` is only ever written by the payment
    webhooks, and the `customer.subscription.deleted` handler clears
    `is_premium` but never resets `subscription_tier` — so without this
    check, a canceled or expired paid plan kept full tier access forever
    through the stale field. `None` still means "no expiry" (grandfathered
    accounts that predate the payment rails, or accounts an admin set up by
    hand).

    Plan time won through referrals (`granted_tier`) counts too, while in
    date; the higher of the two wins (`effective_tier`).
    """
    paid = user.subscription_tier
    if paid is None and user.is_premium:
        paid = "plus"
    if not user.is_premium or _expired(user.subscription_expires_at):
        paid = "free"
    granted = user.active_granted_tier
    best = max((paid, granted), key=lambda t: _TIER_RANK.get(t, 0))
    return best if best is not None and _TIER_RANK.get(best, 0) > 0 else "free"



def require_tier(minimum: str) -> Callable[[User], Awaitable[None]]:
    """FastAPI dependency factory — raises 403 if the user is below *minimum*."""

    async def _check(user: User = Depends(get_current_user)) -> None:
        if not user_meets_tier(user, minimum):
            tier_display = minimum.capitalize()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This feature requires a {tier_display} subscription.",
            )

    return _check
