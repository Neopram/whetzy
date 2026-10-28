"""El simulador del motor (51.2): reproducible, con el motor de verdad y con
los perfiles adversarios donde deben quedar.

Las comprobaciones de comportamiento son anchas a propósito: el simulador
mide coherencia, no calibra nada (los umbrales con puerta son de 51.3).
"""

from __future__ import annotations

import random
import statistics
from datetime import timedelta

from app.ml import simulator
from app.ml.simulator import build_module, simulate
from app.services import quiz


def test_la_misma_semilla_da_la_misma_traza() -> None:
    a = simulate(seed=7, learners_per_profile=2, days=10)
    b = simulate(seed=7, learners_per_profile=2, days=10)
    assert a == b
    assert a != simulate(seed=8, learners_per_profile=2, days=10)


def test_usa_el_motor_de_quiz_sin_copias() -> None:
    assert simulator._apply_engines is quiz._apply_engines
    assert simulator.pick_skill_by_mastery is quiz.pick_skill_by_mastery
    assert simulator.pick_question_by_elo is quiz.pick_question_by_elo


def test_el_adivinador_nunca_llega_a_fuerte() -> None:
    trace = simulate(seed=11, learners_per_profile=10, days=30, profiles=("adivinador",))
    assert len(trace) > 1000
    assert not any(s.band == "strong" for s in trace)


def test_el_experto_llega_a_fuerte_antes_que_el_principiante() -> None:
    trace = simulate(seed=12, learners_per_profile=10, days=30, profiles=("principiante", "experto"))

    def median_to_strong(profile: str) -> float:
        per_skill: dict[tuple[int, str], list[str]] = {}
        for s in trace:
            if s.profile == profile:
                per_skill.setdefault((s.learner, s.skill_id), []).append(s.band)
        firsts = [bands.index("strong") + 1 for bands in per_skill.values() if "strong" in bands]
        assert firsts, profile
        return statistics.median(firsts)

    assert median_to_strong("experto") < median_to_strong("principiante")


def test_hay_repasos_y_fsrs_no_se_aleja_en_la_primera_sesion() -> None:
    """Con 32.7, una sesión de aciertos rápidos no lleva el repaso a meses."""
    trace = simulate(seed=13, learners_per_profile=10, days=30, profiles=("experto",))
    assert any(s.mode == "review" for s in trace)
    first_day = {}
    for s in trace:
        first_day.setdefault(s.learner, s.day)
    gaps = [
        (s.fsrs_due - (simulator.T0 + timedelta(days=s.day))).days
        for s in trace
        if s.day == first_day[s.learner] and s.fsrs_due is not None
    ]
    assert max(gaps) <= 9, max(gaps)


def test_pick_question_by_elo_sortea_entre_las_cinco_mas_cercanas() -> None:
    qs = build_module(1)["sim_s0"]
    for i, q in enumerate(qs):
        q.elo_rating = 1300.0 + 40 * i
    target = sorted(qs, key=lambda q: abs(quiz.elo.expected_score(1500.0, q.elo_rating) - quiz.TARGET_SUCCESS_PROBABILITY))
    allowed = {q.id for q in target[: quiz.CANDIDATE_POOL_SIZE]}
    rng = random.Random(0)
    picked = {quiz.pick_question_by_elo(qs, 1500.0, rng)[0].id for _ in range(200)}
    assert picked == allowed
