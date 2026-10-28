"""FSRS por skill dentro de una sesión (fila 32.7, decisión del dueño del 2026-10-28).

`_apply_engines` actualiza FSRS con cada respuesta, y FSRS va por skill: una
sesión le da a la misma skill 5-10 repasos seguidos. Con el FSRS-6 de #349, la
rama de corto plazo multiplicaba S por ~1,7 en cada acierto rápido (nota 4): 10
aciertos rápidos llevaban S de 8,3 a 193,9 y el próximo repaso a 194 días.
El mismo día, la nota que recibe FSRS se limita a 3.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from itertools import pairwise

from app.models.content import Question
from app.models.user import UserSkillState
from app.services.engine.fsrs import FSRSScheduler
from app.services.quiz import _apply_engines

EXPECTED_MS = 30_000
FAST_MS = 3_000   # < 30 % del esperado → nota 4
NORMAL_MS = 15_000  # dentro del esperado → nota 3
T0 = datetime(2026, 10, 28, 10, 0, tzinfo=UTC)


def _state() -> UserSkillState:
    return UserSkillState(
        user_id=uuid.uuid4(), skill_id="sk_fsrs", p_known=0.1, elo_rating=1500.0,
        fsrs_stability=0.0, fsrs_difficulty=0.0, fsrs_due=None, attempts=0,
        correct_count=0, unknown_count=0, practice_attempts=0, updated_at=T0,
    )


def _question() -> Question:
    return Question(
        id="q_fsrs", skill_id="sk_fsrs", type="mcq", correct_index=0,
        options_es=["a", "b", "c", "d"], options_en=["a", "b", "c", "d"],
        elo_rating=1500.0, elo_updates=0, expected_time_ms=EXPECTED_MS,
    )


def _answer(state: UserSkillState, q: Question, correct: bool, ms: int, now: datetime) -> int:
    grade, _ = _apply_engines(state, q, correct, ms, EXPECTED_MS, now, source="practice")
    state.updated_at = now  # lo que hace `onupdate` en la base de datos
    return grade


def test_diez_aciertos_rapidos_el_mismo_dia_no_inflan_la_estabilidad() -> None:
    state, q = _state(), _question()
    for i in range(10):
        _answer(state, q, True, FAST_MS, T0 + timedelta(minutes=2 * i))
    one_easy = FSRSScheduler().initial_stability(4)
    assert state.fsrs_stability <= one_easy + 1e-9, state.fsrs_stability
    assert state.fsrs_due is not None
    assert state.fsrs_due - (T0 + timedelta(minutes=18)) <= timedelta(days=round(one_easy))


def test_el_mismo_dia_un_fallo_baja_s_y_los_aciertos_la_recuperan() -> None:
    state, q = _state(), _question()
    _answer(state, q, True, NORMAL_MS, T0)
    s_ok = state.fsrs_stability
    _answer(state, q, False, NORMAL_MS, T0 + timedelta(minutes=5))
    s_fail = state.fsrs_stability
    assert s_fail < s_ok
    seen = [s_fail]
    for i in range(5):
        _answer(state, q, True, FAST_MS, T0 + timedelta(minutes=10 + 3 * i))
        seen.append(state.fsrs_stability)
    assert seen[-1] > s_fail
    assert all(b >= a for a, b in pairwise(seen))


def test_con_dias_de_por_medio_el_acierto_rapido_si_cuenta_como_facil() -> None:
    capped, free = _state(), _state()
    q = _question()
    for st in (capped, free):
        _answer(st, q, True, NORMAL_MS, T0)
    # Tres días después: el de la izquierda responde rápido (Easy), el otro normal (Good).
    _answer(capped, q, True, FAST_MS, T0 + timedelta(days=3))
    _answer(free, q, True, NORMAL_MS, T0 + timedelta(days=3))
    assert capped.fsrs_stability > free.fsrs_stability


def test_la_nota_devuelta_para_la_xp_no_cambia() -> None:
    state, q = _state(), _question()
    _answer(state, q, True, FAST_MS, T0)
    assert _answer(state, q, True, FAST_MS, T0 + timedelta(minutes=2)) == 4
