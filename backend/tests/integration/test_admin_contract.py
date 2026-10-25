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

from app.models.auth import User2FA

CONTRACT = json.loads(
    (
        Path(__file__).resolve().parents[1] / "fixtures" / "admin_contract.json"
    ).read_text(encoding="utf-8")
)["endpoints"]


@pytest.fixture
async def owner2fa(db_session, owner):
    db_session.add(
        User2FA(
            user_id=owner.id,
            secret_key="JBSWY3DPEHPK3PXP",
            backup_codes=[],
            enabled=True,
        )
    )
    await db_session.commit()
    return owner


_TYPES: dict[str, Any] = {
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "string": lambda v: isinstance(v, str),
    "null": lambda v: v is None,
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
}


def _problem(body: Any, path: str, spec: str) -> str | None:
    node = body
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return f"{path}: falta"
        node = node[part]
    if not any(_TYPES[t](node) for t in spec.split("|")):
        return f"{path}: {node!r} no es {spec}"
    return None


@pytest.mark.parametrize("endpoint", sorted(CONTRACT))
async def test_admin_endpoint_returns_what_the_panel_reads(client, owner2fa, endpoint):
    res = await client.get(
        f"/api/v1{endpoint}", headers={"Authorization": f"Bearer {owner2fa.token}"}
    )
    assert res.status_code == 200, (endpoint, res.status_code, res.text[:300])
    body = res.json()
    problems = [
        p
        for path, spec in CONTRACT[endpoint].items()
        if (p := _problem(body, path, spec))
    ]
    assert problems == [], f"{endpoint}: {problems}; devuelve {sorted(body)}"


def test_contract_names_only_admin_reads():
    # Una ruta mal escrita aquí haría pasar un test que no prueba nada.
    assert CONTRACT, "el contrato está vacío"
    for endpoint, paths in CONTRACT.items():
        assert endpoint.startswith("/admin/"), endpoint
        assert paths and all(
            set(t.split("|")) <= set(_TYPES) for t in paths.values()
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
    deploy = (await client.get("/api/v1/admin/ops/deploy-info", headers=h)).json()
    assert deploy["app_start_time"] is None and deploy["railway_deployment_id"] is None
    eng = (
        await client.get(
            "/api/v1/admin/metrics/engagement?range_days=30&segment=all", headers=h
        )
    ).json()
    assert eng["accuracy_pct"] is None
