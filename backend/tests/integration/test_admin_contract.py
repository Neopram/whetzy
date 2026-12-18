"""Panel del dueño: cada campo que lee existe en la respuesta de su endpoint (47.9).

La pestaña vieja leía campos de un endpoint que no los devolvía (Métricas pedía
`total_users` a /metrics/users, que está en /metrics/funnel; Contenido, Economía,
Seguridad y RGPD igual) y el mock del e2e los inventaba. La lista vive en
`tests/fixtures/admin_contract.json` y el frontend comprueba que su cliente
declara exactamente esa (`frontend/src/test/adminContract.test.ts`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

CONTRACT = json.loads(
    (
        Path(__file__).resolve().parents[1] / "fixtures" / "admin_contract.json"
    ).read_text(encoding="utf-8")
)["endpoints"]



_TYPES: dict[str, Any] = {
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "string": lambda v: isinstance(v, str),
    "null": lambda v: v is None,
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
}


def _check(
    node: Any, parts: list[str], spec: str, path: str, empty: set[str]
) -> list[str]:
    """Problemas de `path` en `node`. `lista[]` baja a cada elemento y `*` a cada
    valor de un mapa; una colección vacía no tiene nada que comprobar y se apunta
    en `empty` (el test con datos sembrados exige que no quede ninguna)."""
    if not parts:
        ok = any(_TYPES[t](node) for t in spec.split("|"))
        return [] if ok else [f"{path}: {node!r} no es {spec}"]
    part, rest = parts[0], parts[1:]
    if part == "*":
        if not isinstance(node, dict):
            return [f"{path}: {node!r} no es un mapa"]
        if not node:
            empty.add(path.split(".*")[0])
        return [p for v in node.values() for p in _check(v, rest, spec, path, empty)]
    key = part.removesuffix("[]")
    if not isinstance(node, dict) or key not in node:
        return [f"{path}: falta"]
    node = node[key]
    if part.endswith("[]"):
        if not isinstance(node, list):
            return [f"{path}: {node!r} no es una lista"]
        if not node:
            empty.add(path.split("[]")[0])
        return [p for v in node for p in _check(v, rest, spec, path, empty)]
    return _check(node, rest, spec, path, empty)


async def _problems(
    client: Any, owner: Any, endpoint: str, user_id: str
) -> tuple[list[str], set[str]]:
    res = await client.get(
        f"/api/v1{endpoint.replace('{user_id}', user_id)}",
        headers={"Authorization": f"Bearer {owner.token}"},
    )
    if res.status_code != 200:
        return [f"{endpoint}: {res.status_code} {res.text[:300]}"], set()
    body: Any = res.json()
    empty: set[str] = set()
    problems = [
        p
        for path, spec in CONTRACT[endpoint].items()
        for p in _check(body, path.split("."), spec, path, empty)
    ]
    return problems, empty


@pytest.mark.parametrize("endpoint", sorted(CONTRACT))
async def test_admin_endpoint_returns_what_the_panel_reads(client, owner2fa, endpoint):
    """Con la base vacía: los tipos tienen que valer también sin un solo dato."""
    problems, _ = await _problems(client, owner2fa, endpoint, str(owner2fa.id))
    assert problems == []


async def test_with_data_every_field_and_every_list_element_has_its_type(
    client, owner2fa, user, plus_user, content_seed, db_session
):
    """Verificador §7 de 47.9 (ronda 2): con la base vacía las listas salen vacías y
    los tipos se comprueban sobre ceros. Aquí hay al menos un elemento en cada lista
    y cada mapa que el panel lee, y cada uno se comprueba campo a campo."""
    from datetime import UTC, datetime

    from app.core.security import LOCKOUT_MIN_FAILURES
    from app.models.admin import AdminActionLog, GDPRRequest
    from app.models.payment_provider_event import BillingProviderEvent
    from app.models.auth import AuditLog, LoginAttempt
    from app.models.economy import CreditLedger, Referral
    from app.models.moderation import UserReport
    from app.models.question_report import QuestionReport
    from app.models.session import Response, StudySession
    from app.models.tutor_usage import TutorUsage

    now = datetime.now(UTC)
    session = StudySession(user_id=user.id, mode="study", started_at=now, assistance_audit_version=1)
    db_session.add(session)
    await db_session.flush()
    seeded: list[Any] = [
        Response(
            session_id=session.id,
            question_id=content_seed["question_id"],
            correct=True,
            grade=3,
            response_time_ms=4000,
        ),
        CreditLedger(
            user_id=user.id, amount=50, reason="streak_7", idempotency_key="t:contrato"
        ),
        Referral(referrer_id=plus_user.id, referred_id=user.id, status="credited"),
        QuestionReport(
            user_id=user.id,
            question_id=content_seed["question_id"],
            reason="wrong_answer",
            notes="la b también vale",
        ),
        TutorUsage(user_id=user.id, day=now.date(), explanations=3, tokens_used=900),
        AuditLog(
            user_id=user.id, action="login_success", ip="192.0.2.1", result="success"
        ),
        GDPRRequest(user_id=user.id, request_type="deletion", status="pending"),
        BillingProviderEvent(
            provider="revenuecat",
            event_id="evt_admin_contract_review",
            event_type="INITIAL_PURCHASE",
            user_id=user.id,
            entity_id="sub_admin_contract",
            occurred_at=now,
            status="manual_review",
        ),
        AdminActionLog(
            actor_id=owner2fa.id,
            target_user_id=user.id,
            action="grant_plan",
            reason="prueba",
        ),
        UserReport(
            reporter_id=plus_user.id, reported_id=user.id, reason="harassment", context="league"
        ),
    ]
    seeded += [
        LoginAttempt(email=user.email, ip="192.0.2.2", success=False, created_at=now)
        for _ in range(LOCKOUT_MIN_FAILURES)
    ]
    # Academic Intelligence (Slice 5): una pregunta solo se lista con ≥ 30 respuestas con `expected_p`.
    seeded += [
        Response(
            session_id=session.id,
            question_id=content_seed["question_id"],
            correct=True,
            grade=3,
            response_time_ms=4000,
            expected_p=0.6,
            p_known_before=0.4,
            engine_transition_snapshot={
                "snapshot_version": 1,
                "declared_unknown": False,
                "source": "practice",
                "calibration_eligible": True,
                "assistance_context": {
                    "hints_used": False,
                    "tutor_used": False,
                    "solution_seen": False,
                },
                "outcome": {"correct": True},
                "question": {
                    "id": content_seed["question_id"],
                    "skill_id": content_seed["skill_id"],
                },
                "bkt": {
                    "version": "bkt-hmm-v1",
                    "p_known_before": 0.4,
                    "p_guess_override": None,
                    "params": {
                        "p_l0": 0.1,
                        "p_t": 0.2,
                        "p_g": 0.25,
                        "p_s": 0.1,
                        "p_dk_known": 0.05,
                        "p_dk_unknown": 0.8,
                    },
                },
            },
        )
        for _ in range(30)
    ]
    db_session.add_all(seeded)
    await db_session.commit()

    problems: list[str] = []
    empty: set[str] = set()
    for endpoint in sorted(CONTRACT):
        p, e = await _problems(client, owner2fa, endpoint, str(user.id))
        problems += p
        empty |= {f"{endpoint} {x}" for x in e}
    assert problems == []
    assert empty == set(), "colecciones vacías: el contrato no se comprobó en ellas"


def test_contract_names_only_admin_reads():
    # Una ruta mal escrita aquí haría pasar un test que no prueba nada.
    assert CONTRACT, "el contrato está vacío"
    for endpoint, paths in CONTRACT.items():
        assert endpoint.startswith("/admin/"), endpoint
        assert paths and all(
            set(t.split("|")) <= set(_TYPES) for t in paths.values()
        ), endpoint
        # «no hay dato» es null: un tipo que admite cadena y número deja pasar
        # «sin dato», «low» o «unknown» (verificador §7 de 47.9, ronda 2).
        assert not any(
            {"number", "string"} <= set(t.split("|")) for t in paths.values()
        ), endpoint


async def test_content_gaps_counts_real_practice_questions(
    client, owner2fa, content_seed, db_session
):
    """/content/gaps devolvía `question_count: 0` fijo en todas las skills: el panel
    habría dicho que nada tiene preguntas. Cuenta las de práctica de cada skill; las
    del banco reservado del simulacro no cuentan (ADR-53 §4)."""
    from app.models.content import Question, Skill

    db_session.add(
        Skill(
            id="sk010102", module_id="m0101", name_es="Vacía", name_en="Empty", order=2
        )
    )
    db_session.add(
        Question(
            id="q010101002",
            skill_id="sk010101",
            type="mcq",
            question_es="¿2?",
            question_en="2?",
            options_es=["a", "b"],
            options_en=["a", "b"],
            correct_index=0,
            pool="practica",
        )
    )
    db_session.add(
        Question(
            id="q010101003",
            skill_id="sk010101",
            type="mcq",
            question_es="¿3?",
            question_en="3?",
            options_es=["a", "b"],
            options_en=["a", "b"],
            correct_index=0,
            pool="simulacro",
        )
    )
    await db_session.commit()

    res = await client.get(
        "/api/v1/admin/content/gaps?language=es",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert res.status_code == 200
    cov = res.json()["coverage"]
    assert cov["sk010101"]["question_count"] == 2
    assert cov["sk010102"]["question_count"] == 0


async def test_ttfq_measures_only_the_first_session(client, owner2fa, user, db_session):
    """«Signup to first study session»: antes entraban todas las sesiones, y la
    décima de un alumno un mes después inflaba los percentiles."""
    from datetime import timedelta

    from app.models.session import StudySession

    created = user.created_at
    db_session.add(
        StudySession(user_id=user.id, started_at=created + timedelta(seconds=60))
    )
    db_session.add(
        StudySession(user_id=user.id, started_at=created + timedelta(days=30))
    )
    await db_session.commit()

    res = await client.get(
        "/api/v1/admin/metrics/ttfq?segment=all",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    body = res.json()
    assert body["count"] == 1
    assert body["p50"] == 60


async def test_parity_counts_each_language_instead_of_assuming(
    client, owner2fa, content_seed, db_session
):
    """Devolvía 100 % «asumiendo» que todas tenían los dos idiomas (verificador §7 de 47.9)."""
    from app.models.content import Question

    db_session.add(
        Question(
            id="q010101009",
            skill_id="sk010101",
            type="mcq",
            question_es="¿Solo español?",
            question_en="",
            options_es=["a", "b"],
            options_en=["a", "b"],
            correct_index=0,
        )
    )
    await db_session.commit()
    body = (
        await client.get(
            "/api/v1/admin/content/parity",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert (body["es_count"], body["en_count"]) == (2, 1)
    assert body["parity_percent"] == 50.0


async def test_no_invented_values_where_there_is_no_data(client, owner2fa, monkeypatch):
    """«low» como tasa de error, «unknown» como fecha y 0 % como retención sin usuarios."""
    monkeypatch.delenv("APP_START_TIME", raising=False)
    monkeypatch.delenv("RAILWAY_DEPLOYMENT_ID", raising=False)
    h = {"Authorization": f"Bearer {owner2fa.token}"}
    errors = (await client.get("/api/v1/admin/ops/errors?window=24h", headers=h)).json()
    assert errors["error_rate"] is None
    assert errors["error_count"] is None  # sin fuente en la base (ronda 6)
    deploy = (await client.get("/api/v1/admin/ops/deploy-info", headers=h)).json()
    assert deploy["app_start_time"] is None and deploy["railway_deployment_id"] is None
    eng = (
        await client.get(
            "/api/v1/admin/metrics/engagement?range_days=30&segment=all", headers=h
        )
    ).json()
    assert eng["accuracy_pct"] is None

    # Ronda 2: sin denominador, None y estado «no_data», nunca 0 ni «green». Aquí
    # solo existe el dueño: sin suscripciones, ni sesiones, ni referidos, ni lotes.
    async def get(url: str) -> Any:
        return (await client.get(f"/api/v1/admin{url}", headers=h)).json()

    assert (await get("/revenue/churn?window=30d&segment=all"))["churn_rate"] is None
    ttfq = await get("/metrics/ttfq?segment=all")
    assert (ttfq["p50"], ttfq["p90"]) == (None, None)
    credits = await get("/economy/credits?days=30&segment=all&limit=20")
    assert credits["summary"]["sink_source_ratio"] is None
    card = {
        m["key"]: m
        for m in (await get("/economy/scorecard?days=30&segment=all"))["metrics"]
    }
    for key in ("fraud_pct", "sink_source_ratio", "promo_redemption_rate"):
        assert (card[key]["value"], card[key]["status"]) == (None, "no_data"), key
    kpis = (await get("/kpi/dashboard?segment=all"))["kpis"]
    assert kpis["nps"]["value"] is None and kpis["retention_d30"]["value"] is None


async def test_round7_windows_and_segments_mean_what_they_say(
    client, owner2fa, user, plus_user, db_session
):
    """Verificador §7 de 47.9, ronda 7: DAU usaba el periodo como ventana; el K
    del cuadro era de todos los tiempos; fraude y promos ignoraban el segmento;
    la lista de créditos ignoraba el periodo."""
    from datetime import UTC, datetime, timedelta

    from app.models.antifraud import FraudReviewQueue
    from app.models.economy import CreditLedger, Referral
    from app.models.session import StudySession

    now = datetime.now(UTC)
    db_session.add_all(
        [
            StudySession(
                user_id=user.id, mode="study", started_at=now - timedelta(days=10)
            ),
            Referral(referrer_id=plus_user.id, referred_id=user.id, status="credited"),
            FraudReviewQueue(
                referrer_id=plus_user.id, reason="velocity_exceeded", activation_count=6
            ),
            CreditLedger(
                user_id=user.id,
                amount=10,
                reason="streak_7",
                idempotency_key="t:viejo",
                created_at=now - timedelta(days=40),
            ),
        ]
    )
    await db_session.commit()
    h = {"Authorization": f"Bearer {owner2fa.token}"}

    async def get(url: str) -> Any:
        return (await client.get(f"/api/v1/admin{url}", headers=h)).json()

    users = await get("/metrics/users?range_days=30&segment=all")
    assert (users["dau"], users["active_range"]) == (0, 1)

    def card(body: Any) -> dict[str, Any]:
        return {m["key"]: m["value"] for m in body["metrics"]}

    todos = card(await get("/economy/scorecard?days=30&segment=all"))
    assert (
        todos["fraud_pct"] == 100.0
    )  # 1 bandera / 1 activación (referidor en español)
    assert todos["k_factor"] is not None
    ingles = card(await get("/economy/scorecard?days=30&segment=en"))
    assert ingles["fraud_pct"] is None  # ningún referidor en inglés: no hay dato
    assert ingles["promo_redemption_rate"] is None  # ningún código en inglés

    credits = await get("/economy/credits?days=30&segment=all&limit=20")
    assert credits["entries"] == []  # el único movimiento es de hace 40 días


async def test_round8_top_skills_by_segment_and_promo_rate_never_over_100(
    client, owner2fa, user, content_seed, db_session
):
    """Verificador §7 de 47.9, ronda 8: las skills más practicadas ignoraban el
    segmento, y la tasa de promos contaba canjes de códigos viejos sobre los
    creados en el periodo (podía pasar del 100 %)."""
    from datetime import UTC, datetime, timedelta

    from app.models.economy import CreditLedger, PromoCode, PromoCodeRedemption
    from app.models.session import Response, StudySession

    now = datetime.now(UTC)
    session = StudySession(
        user_id=user.id, mode="study", started_at=now
    )  # alumno en español
    viejo = PromoCode(
        code="VIEJO1",
        code_type="campaign",
        credits=10,
        created_by="test",
        language="es",
        created_at=now - timedelta(days=60),
    )
    nuevo = PromoCode(
        code="NUEVO1",
        code_type="campaign",
        credits=10,
        created_by="test",
        language="es",
    )
    lote = CreditLedger(
        user_id=user.id, amount=10, reason="promo_code", idempotency_key="t:promo"
    )
    db_session.add_all([session, viejo, nuevo, lote])
    await db_session.flush()
    db_session.add_all(
        [
            Response(
                session_id=session.id,
                question_id=content_seed["question_id"],
                correct=True,
                grade=3,
                response_time_ms=3000,
            ),
            PromoCodeRedemption(
                user_id=user.id, promo_code_id=viejo.id, credit_ledger_id=lote.id
            ),
        ]
    )
    await db_session.commit()
    h = {"Authorization": f"Bearer {owner2fa.token}"}

    async def get(url: str) -> Any:
        return (await client.get(f"/api/v1/admin{url}", headers=h)).json()

    assert (await get("/metrics/engagement?range_days=30&segment=es"))["top_skills"]
    assert (await get("/metrics/engagement?range_days=30&segment=en"))[
        "top_skills"
    ] == []

    def promo(body: Any) -> Any:
        return {m["key"]: m["value"] for m in body["metrics"]}["promo_redemption_rate"]

    # Un código creado en el periodo y sin canjear; el canjeado es de hace 60 días.
    assert promo(await get("/economy/scorecard?days=30&segment=all")) == 0.0
    assert promo(await get("/economy/scorecard?days=30&segment=es")) == 0.0
    assert promo(await get("/economy/scorecard?days=30&segment=en")) is None


async def test_round9_deploy_info_reports_the_applied_migration(
    client, owner2fa, db_session
):
    """Verificador §7 de 47.9, ronda 9: «la última migración» era el fichero que
    ordena último por nombre (20261022_track_blueprint), no la cabeza. Ahora es
    la revisión que la base tiene aplicada."""
    from sqlalchemy import text

    await db_session.execute(
        text("CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(64))")
    )
    await db_session.execute(text("DELETE FROM alembic_version"))
    await db_session.execute(
        text("INSERT INTO alembic_version VALUES ('20261022_perfil_publico')")
    )
    await db_session.commit()
    body = (
        await client.get(
            "/api/v1/admin/ops/deploy-info",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert body["alembic_head"] == "20261022_perfil_publico"


async def test_round10_churn_does_not_count_future_expiries(
    client, owner2fa, user, db_session
):
    """Verificador §7 de 47.9, ronda 10: una baja programada (cancelada con el plan
    vigente hasta el mes que viene) contaba ya como baja del periodo."""
    from datetime import UTC, datetime, timedelta

    user.subscription_status = "canceled"
    user.subscription_tier = "plus"
    user.subscription_expires_at = datetime.now(UTC) + timedelta(days=20)
    await db_session.commit()
    body = (
        await client.get(
            "/api/v1/admin/revenue/churn?window=30d&segment=all",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert body["cancelled_subscriptions"] == 0


async def test_round11_spent_is_learner_spending_only(
    client, owner2fa, user, db_session
):
    """Verificador §7 de 47.9, ronda 11: «Gastados» y «Gastado / emitido» sumaban
    toda salida menos la caducidad, así que la recuperación de un clawback y un
    ajuste del dueño contaban como gasto del alumno. Gastar es un `spend_*`."""
    from app.models.economy import CreditLedger

    db_session.add_all(
        [
            CreditLedger(
                user_id=user.id,
                amount=amount,
                reason=reason,
                idempotency_key=f"t:r11:{reason}",
            )
            for amount, reason in [
                (100, "streak_7"),
                (-30, "spend_mock"),
                (-20, "clawback"),
                (-10, "admin_adjust"),
                (-5, "expire"),
            ]
        ]
    )
    await db_session.commit()
    h = {"Authorization": f"Bearer {owner2fa.token}"}
    credits = (
        await client.get(
            "/api/v1/admin/economy/credits?days=30&segment=all&limit=20", headers=h
        )
    ).json()
    assert (credits["summary"]["spent"], credits["summary"]["expired"]) == (30, 5)
    assert credits["summary"]["sink_source_ratio"] == 0.3
    card = (
        await client.get(
            "/api/v1/admin/economy/scorecard?days=30&segment=all", headers=h
        )
    ).json()
    assert {m["key"]: m["value"] for m in card["metrics"]}["sink_source_ratio"] == 0.3


async def test_round11_tutor_window_is_exactly_n_calendar_days(
    client, owner2fa, user, db_session
):
    """Ronda 11: «en 30 días» cogía 31 fechas (de hoy − 30 a hoy, las dos
    incluidas). Ahora son hoy y los 29 días de antes, como la gráfica pinta."""
    from datetime import UTC, datetime, timedelta

    from app.models.tutor_usage import TutorUsage

    today = datetime.now(UTC).date()
    db_session.add_all(
        [
            TutorUsage(user_id=user.id, day=today - timedelta(days=30), explanations=4),
            TutorUsage(user_id=user.id, day=today - timedelta(days=29), explanations=1),
        ]
    )
    await db_session.commit()
    body = (
        await client.get(
            "/api/v1/admin/ops/tutor-usage?days=30",
            headers={"Authorization": f"Bearer {owner2fa.token}"},
        )
    ).json()
    assert [d["total"] for d in body["per_day"]] == [1]
    assert body["per_user"][0]["total_explanations"] == 1
