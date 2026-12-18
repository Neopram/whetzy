"""Academic Intelligence (Slice 5): calibración del motor y estadísticas por pregunta y versión.

Los datos se siembran con un resultado que se puede calcular a mano: 40 respuestas, 30
aciertos y `expected_p` = 0,5 en todas → acierto 0,75, Brier 0,25 y ECE 0,25 exactos.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.core.authz import route_policies
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models.session import Response, StudySession
from app.services import academic

API = "/api/v1/admin/academic"


def _bearer(u):
    return {"Authorization": f"Bearer {create_access_token(u.id)}"}


async def _session(db, user, mode="study"):
    s = StudySession(
        user_id=user.id,
        mode=mode,
        started_at=datetime.now(UTC),
        assistance_audit_version=1 if mode != "placement" else None,
    )
    db.add(s)
    await db.flush()
    return s


def _resp(session, qid, *, correct, version=1, expected=0.5, p_known=0.5, unknown=False):
    return Response(
        session_id=session.id, question_id=qid, correct=correct, grade=3 if correct else 1,
        response_time_ms=4000, question_version=version, expected_p=expected,
        p_known_before=p_known, declared_unknown=unknown,
        engine_transition_snapshot=(
            {
                "snapshot_version": 1,
                "declared_unknown": False,
                "source": "practice",
                "calibration_eligible": True,
                "assistance_context": {
                    "hints_used": False,
                    "tutor_used": False,
                    "solution_seen": False,
                },
                "outcome": {"correct": correct},
                "question": {"id": qid, "skill_id": "skill-test"},
                "bkt": {
                    "version": "bkt-hmm-v1",
                    "p_known_before": p_known,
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
            }
            if not unknown
            else None
        ),
    )


@pytest.fixture
async def sembrado(db_session, user, content_seed):
    """40 respuestas válidas (20 en v1 con 10 aciertos, 20 en v2 con 20), más 5 «no lo sé»
    y 5 de prueba de nivel que NO deben contar."""
    qid = content_seed["question_id"]
    s = await _session(db_session, user)
    rows = [_resp(s, qid, correct=n < 10, version=1) for n in range(20)]
    rows += [_resp(s, qid, correct=True, version=2) for _ in range(20)]
    rows += [_resp(s, qid, correct=False, unknown=True) for _ in range(5)]
    placement = await _session(db_session, user, mode="placement")
    rows += [_resp(placement, qid, correct=False) for _ in range(5)]
    db_session.add_all(rows)
    await db_session.commit()
    return qid


async def test_sin_respuestas_no_hay_cifras_ni_se_inventan(db_session):
    c = await academic.calibration(db_session)
    for model in ("bkt", "elo"):
        assert c[model] == {"n": 0, "users": 0, "brier": None, "ece": None, "auc": None, "enough": False, "bins": []}
    q = await academic.question_stats(db_session)
    assert q["questions"] == [] and q["questions_with_responses"] == 0


async def test_el_elo_se_calibra_con_las_respuestas_validas_y_a_mano(db_session, sembrado):
    c = (await academic.calibration(db_session))["elo"]
    assert c["n"] == 40 and c["users"] == 1  # ni «no lo sé» ni prueba de nivel
    assert c["brier"] == 0.25 and c["ece"] == 0.25
    assert c["bins"] == [{"lo": 0.5, "hi": 0.6, "n": 40, "predicted": 0.5, "observed": 0.75}]
    assert c["enough"] is False  # 40 respuestas y 1 alumno: lejos de 3000 / 30


async def test_bkt_usa_p_known_before_y_la_misma_regla_de_exclusion(db_session, sembrado):
    c = (await academic.calibration(db_session))["bkt"]
    assert c["n"] == 40 and c["users"] == 1
    assert c["bins"] and sum(b["n"] for b in c["bins"]) == 40


async def test_enough_solo_con_los_minimos_de_respuestas_y_de_alumnos(db_session, sembrado, monkeypatch):
    monkeypatch.setattr(settings, "CALIBRATION_MIN_RESPONSES", 40)
    monkeypatch.setattr(settings, "CALIBRATION_MIN_USERS", 1)
    assert (await academic.calibration(db_session))["elo"]["enough"] is True
    monkeypatch.setattr(settings, "CALIBRATION_MIN_USERS", 2)
    assert (await academic.calibration(db_session))["elo"]["enough"] is False


async def test_por_pregunta_acierto_frente_a_lo_esperado_y_por_version(db_session, sembrado):
    q = await academic.question_stats(db_session)
    assert (q["questions_with_responses"], q["questions_eligible"], q["questions_multi_version"]) == (1, 1, 1)
    row = q["questions"][0]
    assert row["question_id"] == sembrado
    assert (row["n"], row["accuracy"], row["expected"], row["gap"]) == (40, 0.75, 0.5, 0.25)
    # Lo que `question_version` guardaba sin que nadie lo leyera: la v2 acierta el doble que la v1.
    assert row["versions"] == [
        {"version": 1, "n": 20, "accuracy": 0.5},
        {"version": 2, "n": 20, "accuracy": 1.0},
    ]
    assert row["mean_time_ms"] == 4000 and row["skill_id"] and row["content_version"] >= 1


async def test_con_menos_de_la_muestra_minima_la_pregunta_no_se_lista(db_session, user, content_seed):
    s = await _session(db_session, user)
    db_session.add_all(_resp(s, content_seed["question_id"], correct=True) for _ in range(academic.QUESTION_MIN_RESPONSES - 1))
    await db_session.commit()
    q = await academic.question_stats(db_session)
    assert q["questions_with_responses"] == 1 and q["questions_eligible"] == 0 and q["questions"] == []


async def test_la_api_es_solo_del_dueno_con_2fa_y_no_filtra_personas(client, user, owner, owner2fa, sembrado):
    for path in ("calibration", "questions"):
        assert (await client.get(f"{API}/{path}")).status_code in (401, 403)
        assert (await client.get(f"{API}/{path}", headers=_bearer(user))).status_code == 403
    cal = await client.get(f"{API}/calibration", headers=_bearer(owner2fa))
    qs = await client.get(f"{API}/questions", headers=_bearer(owner2fa))
    assert cal.status_code == 200 and qs.status_code == 200
    assert str(user.id) not in cal.text + qs.text and user.email not in cal.text + qs.text


def test_solo_hay_dos_rutas_de_lectura_y_son_de_admin():
    rutas = {k: v for k, v in route_policies(app).items() if f" {API}/" in k}
    assert set(rutas) == {f"GET {API}/calibration", f"GET {API}/questions"}
    assert set(rutas.values()) == {"admin"}
