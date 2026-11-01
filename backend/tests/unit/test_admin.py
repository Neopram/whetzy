"""Admin panel endpoints tests."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import status
from httpx import AsyncClient

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.user import User


@pytest.mark.asyncio
async def test_admin_metrics_users(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/metrics/users?range_days=7",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "dau" in data
    assert "wau" in data
    assert "mau" in data
    assert data["range_days"] == 7


@pytest.mark.asyncio
async def test_admin_metrics_funnel(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/metrics/funnel?segment=es",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "total_users" in data
    assert "active_7d" in data
    assert "active_1d" in data
    assert "retention_d1" in data
    assert "retention_d7" in data


@pytest.mark.asyncio
async def test_admin_security_auth_events(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/security/auth-events?limit=50&offset=0",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "events" in data
    assert "limit" in data
    assert "offset" in data


@pytest.mark.asyncio
async def test_admin_security_lockouts(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/security/lockouts?active_only=true",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "lockouts" in data
    assert "active_only" in data


@pytest.mark.asyncio
async def test_admin_ops_health(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/ops/health",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "status" in data
    assert "database" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_admin_ops_database(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/ops/database",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "tables" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_admin_gdpr_exports(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/gdpr/exports?status=pending&limit=50&offset=0",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "exports" in data
    assert "limit" in data


@pytest.mark.asyncio
async def test_admin_gdpr_deletions(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/gdpr/deletions?status=pending&limit=50&offset=0",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "deletions" in data
    assert "limit" in data


@pytest.mark.asyncio
async def test_admin_revenue_mrr(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/revenue/mrr?month=2026-09",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "month" in data
    assert "mrr" in data
    assert data["status"] == "test_mode"


@pytest.mark.asyncio
async def test_admin_economy_credits(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/economy/credits?limit=50&offset=0",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "entries" in data
    assert "limit" in data


@pytest.mark.asyncio
async def test_admin_economy_scorecard(client: AsyncClient, owner2fa: User) -> None:
    """Regression: PromoCodeRedemption has `redeemed_at`, not `created_at` — the
    scorecard's promo_redemption_rate query used the wrong column name and crashed
    every real call with AttributeError (no test exercised this endpoint before)."""
    response = await client.get(
        "/api/v1/admin/economy/scorecard?segment=all&days=30",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "metrics" in data
    assert "targets" in data
    keys = {m["key"] for m in data["metrics"]}
    assert keys == {
        "referral_registration_pct",
        "k_factor",
        "fraud_pct",
        "sink_source_ratio",
        "promo_redemption_rate",
    }


@pytest.mark.asyncio
async def test_admin_economy_referrals(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/economy/referrals?status=all&limit=50&offset=0",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "referrals" in data
    assert "limit" in data


async def _seed_referrals(db_session, statuses: list[str], language: str = "es") -> list[str]:
    """Un referido por estado, el primero el más antiguo. Devuelve sus ids."""
    from app.models.economy import Referral

    now = datetime.now(UTC)
    referrer = User(
        id=uuid.uuid4(),
        email=f"ref-{uuid.uuid4().hex[:8]}@whetzy.test",
        username=f"ref{uuid.uuid4().hex[:6]}",
        hashed_password="x",
        display_name="Referente",
        language=language,
    )
    db_session.add(referrer)
    ids: list[str] = []
    for i, st in enumerate(statuses):
        referred = User(
            id=uuid.uuid4(),
            email=f"new-{uuid.uuid4().hex[:8]}@whetzy.test",
            username=f"new{uuid.uuid4().hex[:6]}",
            hashed_password="x",
            display_name="Referido",
            language=language,
        )
        db_session.add(referred)
        r = Referral(
            referrer_id=referrer.id,
            referred_id=referred.id,
            status=st,
            created_at=now - timedelta(minutes=len(statuses) - i),
        )
        db_session.add(r)
        await db_session.flush()
        ids.append(str(r.id))
    await db_session.commit()
    return ids


@pytest.mark.asyncio
async def test_admin_referrals_old_credited_one_is_reachable(
    client: AsyncClient, owner2fa: User, db_session
) -> None:
    """44.3 (verificador de 47.9): el panel pedía los 100 últimos de cualquier estado
    y filtraba en el cliente, así que un abonado con 100 pendientes más nuevos no
    salía nunca y el dueño no podía hacerle clawback."""
    [old, *_] = await _seed_referrals(db_session, ["credited"] + ["pending"] * 100)
    h = {"Authorization": f"Bearer {owner2fa.token}"}

    before = (await client.get("/api/v1/admin/economy/referrals?status=all&limit=100", headers=h)).json()
    assert old not in [r["id"] for r in before["referrals"]]

    res = await client.get(
        "/api/v1/admin/economy/referrals?status=activated,credited&limit=20&offset=0", headers=h
    )
    assert res.status_code == status.HTTP_200_OK
    body = res.json()
    assert [r["id"] for r in body["referrals"]] == [old]
    assert body["total"] == 1


@pytest.mark.asyncio
async def test_admin_referrals_several_statuses_total_and_offset(
    client: AsyncClient, owner2fa: User, db_session
) -> None:
    ids = await _seed_referrals(
        db_session, ["activated", "pending", "credited", "clawed_back", "credited", "rejected", "activated"]
    )
    wanted = {ids[0], ids[2], ids[4], ids[6]}
    h = {"Authorization": f"Bearer {owner2fa.token}"}
    url = "/api/v1/admin/economy/referrals?status=activated,credited&limit=3"

    first = (await client.get(f"{url}&offset=0", headers=h)).json()
    second = (await client.get(f"{url}&offset=3", headers=h)).json()
    assert {r["status"] for r in first["referrals"] + second["referrals"]} == {"activated", "credited"}
    assert (len(first["referrals"]), len(second["referrals"])) == (3, 1)
    assert {r["id"] for r in first["referrals"] + second["referrals"]} == wanted
    # El total es el del filtro, no el de la página.
    assert first["total"] == second["total"] == 4

    one = (await client.get("/api/v1/admin/economy/referrals?status=clawed_back", headers=h)).json()
    assert ([r["id"] for r in one["referrals"]], one["total"]) == ([ids[3]], 1)
    every = (await client.get("/api/v1/admin/economy/referrals?status=all", headers=h)).json()
    assert every["total"] == 7


@pytest.mark.asyncio
async def test_admin_referrals_total_respects_segment(
    client: AsyncClient, owner2fa: User, db_session
) -> None:
    await _seed_referrals(db_session, ["credited", "activated"], language="es")
    await _seed_referrals(db_session, ["credited"], language="en")
    h = {"Authorization": f"Bearer {owner2fa.token}"}
    url = "/api/v1/admin/economy/referrals?status=activated,credited"
    es = (await client.get(f"{url}&segment=es", headers=h)).json()
    en = (await client.get(f"{url}&segment=en", headers=h)).json()
    assert (len(es["referrals"]), es["total"]) == (2, 2)
    assert (len(en["referrals"]), en["total"]) == (1, 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["activated,bogus", "all,credited", "", "credited,", ",credited"])
async def test_admin_referrals_rejects_bad_status_lists(
    client: AsyncClient, owner2fa: User, bad: str
) -> None:
    res = await client.get(
        f"/api/v1/admin/economy/referrals?status={bad}",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert res.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT, bad


@pytest.mark.asyncio
async def test_admin_economy_k_factor(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/economy/k-factor",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "k_factor" in data
    assert "total_users" in data
    assert "successful_referrals" in data


@pytest.mark.asyncio
async def test_admin_unauthorized_user(client: AsyncClient, user: User) -> None:
    """Regular users should not access admin endpoints."""
    response = await client.get(
        "/api/v1/admin/metrics/users",
        headers={"Authorization": f"Bearer {user.token}"},
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.asyncio
async def test_admin_unauthenticated(client: AsyncClient) -> None:
    """Unauthenticated requests should fail."""
    response = await client.get("/api/v1/admin/metrics/users")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED



# --- 22.8: los tres endpoints de revenue leen la DB, no una constante -------
# El verificador adversario refuto 22.8 porque devolvian valores fijos
# ("mrr": 0, "churn_rate": 0.0) con independencia de los datos. Estos tests
# fallan si alguien vuelve a poner una constante: crean un suscriptor real y
# exigen que el numero se mueva.


async def _make_subscriber(db_session, *, tier: str, language: str = "es",
                           subscription_status: str = "active"):
    u = User(
        id=uuid.uuid4(),
        email=f"sub-{uuid.uuid4().hex[:8]}@whetzy.test",
        username=f"sub{uuid.uuid4().hex[:6]}",
        hashed_password=get_password_hash("Passw0rd!"),
        display_name="Subscriber",
        language=language,
        subscription_status=subscription_status,
        subscription_tier=tier,
    )
    db_session.add(u)
    await db_session.commit()
    return u


@pytest.mark.asyncio
async def test_admin_revenue_mrr_reads_the_database(
    client: AsyncClient, owner2fa: User, db_session
) -> None:
    """Un suscriptor 'pro' activo tiene que mover el MRR y aparecer por tier."""
    before = (
        await client.get(
            "/api/v1/admin/revenue/mrr",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert before["mrr"] == 0
    assert before["source"] == "db"

    await _make_subscriber(db_session, tier="pro")

    after = (
        await client.get(
            "/api/v1/admin/revenue/mrr",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert after["active_subscriptions"] == 1
    assert after["by_tier"] == {"pro": 1}
    assert after["mrr"] == pytest.approx(settings.PLAN_PRICE_PRO_USD)
    assert after["price_table_usd"]["pro"] == settings.PLAN_PRICE_PRO_USD


@pytest.mark.asyncio
async def test_admin_revenue_mrr_filters_by_segment(
    client: AsyncClient, owner2fa: User, db_session
) -> None:
    """El filtro de idioma tiene que excluir al suscriptor del otro segmento."""
    await _make_subscriber(db_session, tier="plus", language="en")

    es = (
        await client.get(
            "/api/v1/admin/revenue/mrr?segment=es",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    en = (
        await client.get(
            "/api/v1/admin/revenue/mrr?segment=en",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert es["active_subscriptions"] == 0
    assert es["mrr"] == 0
    assert en["active_subscriptions"] == 1


@pytest.mark.asyncio
async def test_admin_revenue_conversions_reads_the_database(
    client: AsyncClient, owner2fa: User, db_session
) -> None:
    """Con un registro que convierte, la tasa deja de ser 0."""
    await _make_subscriber(db_session, tier="plus")

    data = (
        await client.get(
            "/api/v1/admin/revenue/conversions?range_days=30",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert data["registered"] >= 1
    assert data["conversions"] == 1
    assert data["conversion_rate"] > 0
    assert data["source"] == "db"


@pytest.mark.asyncio
async def test_admin_revenue_churn_reads_the_database(
    client: AsyncClient, owner2fa: User, db_session
) -> None:
    """Una cancelacion dentro de la ventana tiene que mover el churn."""
    u = await _make_subscriber(db_session, tier="pro", subscription_status="canceled")
    u.subscription_expires_at = datetime.now(UTC) - timedelta(days=3)
    db_session.add(u)
    await db_session.commit()

    data = (
        await client.get(
            "/api/v1/admin/revenue/churn?window=30d",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert data["cancelled_subscriptions"] == 1
    assert data["churn_rate"] == pytest.approx(1.0)
    assert data["source"] == "db"


@pytest.mark.asyncio
async def test_admin_revenue_never_claims_live_without_a_live_key(
    client: AsyncClient, owner2fa: User
) -> None:
    """Sin PADDLE_ENVIRONMENT=production con clave, ningún endpoint puede decir que esto es ingreso real."""
    for path in ("revenue/mrr", "revenue/conversions", "revenue/churn"):
        data = (
            await client.get(
                f"/api/v1/admin/{path}",
                headers={"Authorization": f"Bearer {owner2fa.token}"},
            )
        ).json()
        assert data["billing_provider"] == "paddle"
        assert data["billing_mode"] in ("unconfigured", "sandbox")
        assert data["status"] == "test_mode"


@pytest.mark.asyncio
async def test_admin_tutor_usage(
    client: AsyncClient, owner2fa: User, db_session
) -> None:
    """Tutor usage endpoint returns per-user and per-day data (22.16)."""
    from datetime import date

    from app.models.tutor_usage import TutorUsage

    today = date.today()
    row = TutorUsage(user_id=owner2fa.id, day=today, explanations=5)
    db_session.add(row)
    await db_session.commit()

    resp = await client.get(
        "/api/v1/admin/ops/tutor-usage?days=7",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert resp.status_code == status.HTTP_200_OK
    data = resp.json()
    assert data["days"] == 7
    assert len(data["per_user"]) >= 1
    assert data["per_user"][0]["total_explanations"] == 5
    assert len(data["per_day"]) >= 1
    assert data["per_day"][0]["total"] == 5


@pytest.mark.asyncio
async def test_kpi_dashboard_returns_all_kpis(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/kpi/dashboard",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "kpis" in data
    assert "segment" in data
    kpis = data["kpis"]
    for key in ("registered", "paying", "mrr_usd", "retention_d30", "nps", "k_factor", "referral_pct"):
        assert key in kpis, f"Missing KPI: {key}"
        assert "value" in kpis[key]
        assert "query" in kpis[key]
        assert "objectives" in kpis[key]
        obj = kpis[key]["objectives"]
        assert "m3" in obj and "m6" in obj and "m12" in obj


@pytest.mark.asyncio
async def test_kpi_dashboard_requires_owner(client: AsyncClient) -> None:
    response = await client.get("/api/v1/admin/kpi/dashboard")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# --- 22.1 gap closers ---------------------------------------------------


@pytest.mark.asyncio
async def test_admin_engagement_metrics(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/metrics/engagement?range_days=7",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "quiz_sessions" in data
    assert "accuracy_pct" in data
    assert "retention_d30" in data
    assert "duels_total" in data
    assert "top_skills" in data
    assert data["range_days"] == 7


@pytest.mark.asyncio
async def test_admin_engagement_with_segment(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/metrics/engagement?range_days=30&segment=es",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["segment"] == "es"


@pytest.mark.asyncio
async def test_admin_reports_metrics(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/metrics/reports?range_days=30",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "total_reports" in data
    assert "by_reason" in data
    assert "most_reported" in data


@pytest.mark.asyncio
async def test_admin_deploy_info(client: AsyncClient, owner2fa: User) -> None:
    response = await client.get(
        "/api/v1/admin/ops/deploy-info",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "alembic_head" in data
    assert "python_version" in data
