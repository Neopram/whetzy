"""Evaluación fuera de línea del motor (51.5): AUC, ECE y Brier con los mínimos
de H.10, la misma cuenta para el simulador y para las respuestas reales."""

from __future__ import annotations

import random

import pytest

from app.ml import engine_metrics
from app.ml.offline_eval import auc, bkt_prediction, ece, evaluate
from app.services.engine.bkt import SkillParams
from app.ml.simulator import simulate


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
