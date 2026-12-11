"""Evaluación fuera de línea del motor (51.5): AUC, ECE y Brier con los mínimos
de H.10, la misma cuenta para el simulador y para las respuestas reales."""

from __future__ import annotations

import random

import pytest

from app.ml import engine_metrics
from app.ml.offline_eval import (
    _bkt_pair_from_snapshot,
    auc,
    bkt_pairs_from_db,
    bkt_prediction,
    ece,
    evaluate,
    reliability_table,
)
from app.models.session import Response, StudySession
from app.services.engine.bkt import SkillParams
from app.ml.simulator import simulate


@pytest.mark.parametrize("bins", [0, -1, 1.5, True])
def test_metricas_rechazan_un_numero_de_tramos_invalido(bins: int) -> None:
    with pytest.raises(ValueError, match="bins must be a positive integer"):
        ece([(0.5, True)], bins=bins)
    with pytest.raises(ValueError, match="bins must be a positive integer"):
        reliability_table([(0.5, True)], bins=bins)

@pytest.mark.parametrize("probability", [True, False, "0.5"])
def test_metricas_rechazan_probabilidades_booleanas_o_no_numericas(probability) -> None:
    for metric in (auc, ece, reliability_table):
        with pytest.raises(ValueError, match="probabilidad"):
            metric([(probability, True)])
    with pytest.raises(ValueError, match="probabilidad"):
        evaluate([(probability, True)], users=1)


@pytest.mark.parametrize("observed", [0, 1, None, "true"])
def test_metricas_rechazan_resultados_observados_que_no_son_booleanos(observed) -> None:
    for metric in (auc, ece, reliability_table):
        with pytest.raises(ValueError, match="booleano"):
            metric([(0.5, observed)])
    with pytest.raises(ValueError, match="booleano"):
        evaluate([(0.5, observed)], users=1)


def test_auc_ordena_aciertos_por_encima_de_fallos() -> None:
    assert auc([(0.9, True), (0.8, True), (0.2, False), (0.1, False)]) == 1.0
    assert auc([(0.1, True), (0.9, False)]) == 0.0
    assert auc([(0.5, True), (0.5, False)]) == 0.5
    assert auc([(0.5, True), (0.7, True)]) is None

def test_bkt_prediction_accepts_skill_params_and_per_item_guess() -> None:
    params = SkillParams(p_g=0.25, p_s=0.1)
    expected = 0.5 * (1.0 - 0.1) + 0.5 * 0.5
    assert bkt_prediction("skill-1", 0.5, params=params, p_guess=0.5) == pytest.approx(expected)



def test_ece_es_cero_si_lo_predicho_es_lo_que_pasa() -> None:
    rng = random.Random(0)
    pairs = [(p, rng.random() < p) for p in (rng.random() for _ in range(50_000))]
    assert ece(pairs) is not None and ece(pairs) < 0.01
    assert ece([(0.9, False)] * 10) == 0.9
    assert ece([]) is None


@pytest.mark.parametrize("bad", [float("nan"), -0.1, 1.5, float("inf")])
def test_una_probabilidad_imposible_para_en_vez_de_colgarse(bad: float) -> None:
    """§7 de 51.5: con NaN, `auc` no terminaba nunca."""
    pairs = [(bad, True), (0.5, False)]
    for metric in (auc, ece):
        with pytest.raises(ValueError, match="fuera de"):
            metric(pairs)


def test_sin_los_minimos_la_evaluacion_no_cuenta(monkeypatch: pytest.MonkeyPatch) -> None:
    pairs = [(0.6, True), (0.4, False)] * 10
    assert evaluate(pairs, users=3).enough is False
    monkeypatch.setattr("app.core.config.settings.CALIBRATION_MIN_RESPONSES", 20)
    monkeypatch.setattr("app.core.config.settings.CALIBRATION_MIN_USERS", 3)
    assert evaluate(pairs, users=3).enough is True


def test_con_el_simulador_bkt_ordena_mejor_que_el_azar_y_coincide_con_engine_metrics() -> None:
    trace = simulate(seed=5, learners_per_profile=5, days=20)
    pairs = [(bkt_prediction(s.skill_id, s.p_known_before), s.correct) for s in trace]
    ev = evaluate(pairs, users=20)
    assert ev.auc is not None and ev.auc > 0.6, ev
    assert ev.ece == engine_metrics.ece_bkt(trace)
    assert ev.brier is not None and 0.0 < ev.brier < 0.25



def _valid_bkt_snapshot(*, correct: bool = True) -> dict:
    return {
        "snapshot_version": 1,
        "source": "practice",
        "declared_unknown": False,
        "calibration_eligible": True,
        "assistance_context": {
            "hints_used": False,
            "tutor_used": False,
            "solution_seen": False,
        },
        "outcome": {"correct": correct},
        "question": {"id": "question-1", "skill_id": "skill-1"},
        "bkt": {
            "version": "bkt-hmm-v1",
            "params": {
                "p_l0": 0.1, "p_t": 0.2, "p_g": 0.25, "p_s": 0.1,
                "p_dk_known": 0.05, "p_dk_unknown": 0.8,
            },
            "p_known_before": 0.5,
            "p_guess_override": 0.5,
        },
    }


def test_exact_bkt_snapshot_uses_frozen_params_and_item_guess_override() -> None:
    pair = _bkt_pair_from_snapshot(_valid_bkt_snapshot(), True, 0.5, "question-1")
    assert pair is not None
    assert pair[0] == pytest.approx(0.5 * 0.9 + 0.5 * 0.5)
    assert pair[1] is True


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_params", "outcome_mismatch", "state_mismatch", "invalid_guess",
        "legacy", "assisted", "non_practice", "boolean_snapshot_version",
        "assistance_context_missing", "assistance_flag_inconsistent", "question_id_mismatch",
    ],
)
def test_exact_bkt_snapshot_rejects_incomplete_or_inconsistent_evidence(mutation: str) -> None:
    snapshot = _valid_bkt_snapshot()
    response_correct = True
    response_state = 0.5
    if mutation == "missing_params":
        snapshot["bkt"].pop("params")
    elif mutation == "outcome_mismatch":
        snapshot["outcome"]["correct"] = False
    elif mutation == "state_mismatch":
        response_state = 0.4
    elif mutation == "invalid_guess":
        snapshot["bkt"]["p_guess_override"] = float("nan")
    elif mutation == "legacy":
        snapshot.pop("snapshot_version")
    elif mutation == "assisted":
        snapshot["calibration_eligible"] = False
    elif mutation == "non_practice":
        snapshot["source"] = "duel"
    elif mutation == "boolean_snapshot_version":
        snapshot["snapshot_version"] = True
    elif mutation == "assistance_context_missing":
        snapshot.pop("assistance_context")
    elif mutation == "assistance_flag_inconsistent":
        snapshot["assistance_context"]["tutor_used"] = True
    elif mutation == "question_id_mismatch":
        snapshot["question"]["id"] = "different-question"
    assert _bkt_pair_from_snapshot(
        snapshot,
        response_correct,
        response_state,
        "question-1",
    ) is None

@pytest.mark.asyncio
async def test_db_bkt_evaluation_requires_audited_unassisted_matching_evidence(
    db_session, user, content_seed
) -> None:
    question_id = str(content_seed["question_id"])
    track_id = content_seed["track_id"]
    skill_id = content_seed["skill_id"]

    audited = StudySession(
        user_id=user.id,
        mode="study",
        track_id=track_id,
        assistance_audit_version=1,
    )
    legacy = StudySession(
        user_id=user.id,
        mode="study",
        track_id=track_id,
        assistance_audit_version=None,
    )
    inconsistent = StudySession(
        user_id=user.id,
        mode="study",
        track_id=track_id,
        assistance_audit_version=1,
    )
    db_session.add_all([audited, legacy, inconsistent])
    await db_session.flush()

    def response_snapshot(session_id, *, tutor_used: bool = False):
        snapshot = _valid_bkt_snapshot()
        snapshot["question"] = {"id": question_id, "skill_id": skill_id}
        snapshot["assistance_context"]["tutor_used"] = tutor_used
        return Response(
            session_id=session_id,
            question_id=question_id,
            correct=True,
            declared_unknown=False,
            grade=4,
            response_time_ms=1000,
            p_known_before=0.5,
            engine_transition_snapshot=snapshot,
        )

    db_session.add_all([
        response_snapshot(audited.id),
        response_snapshot(legacy.id),
        response_snapshot(inconsistent.id, tutor_used=True),
    ])
    await db_session.commit()

    pairs, users = await bkt_pairs_from_db(db_session)

    assert len(pairs) == 1
    assert pairs[0][1] is True
    assert users == 1

