"""Simulador del motor entero con alumnos sintéticos (51.2).

Sin usuarios no hay datos para medir el motor; un simulador es la única forma
de comprobar cada cambio antes de tenerlos. Aquí el motor es el de verdad:
`_apply_engines` (Elo, BKT y FSRS de una respuesta), `pick_skill_by_mastery`
y `pick_question_by_elo` (las políticas de selección de `quiz.py`) y
`evidence_band` (la banda que ve el alumno). No se copia ninguna regla.

Los alumnos se generan con un modelo DISTINTO del que se evalúa, para que el
simulador no se dé la razón a sí mismo:

* Acierto con IRT 3PL: `P = c + (1 − c)·σ(1,7·(θ − b))`, con `c` = 1/opciones
  (BKT, en cambio, supone «sabe o no sabe» con resbalón y adivinanza).
* Aprendizaje con rendimientos decrecientes: cada respuesta suma
  `η·e^(−L/L_max)` al conocimiento aprendido `L`.
* Olvido exponencial de lo aprendido, `L·e^(−días/τ)`, con una vida media `τ`
  que crece con cada repaso espaciado (no con los del mismo día). FSRS usa
  otra curva (potencia), así que su fecha de repaso también se pone a prueba.
* Tiempo de respuesta log-normal: más rápido cuanto más seguro. El adivinador
  contesta deprisa, que es el caso que a FSRS le da «Easy» sin saber nada.

Lo que NO cubre (dicho para no venderlo de más): el desbloqueo de módulos, las
lecciones previas, los duelos, la prueba de nivel ni el contenido real; un
módulo sintético de skills con 10 preguntas cada una (ADR-54). Las métricas y
la puerta van en 51.3; esto produce la traza.
"""

from __future__ import annotations

import math
import random
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from app.core.mastery import EvidenceBand, evidence_band
from app.models.content import Question
from app.models.user import UserSkillState
from app.services.quiz import (
    _apply_engines,
    pick_question_by_elo,
    pick_skill_by_mastery,
)

EXPECTED_TIME_MS = 15_000  # el valor por defecto de `Question.expected_time_ms`
OPTIONS = 4
SESSION_ANSWERS = 10
T0 = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)


@dataclass(frozen=True)
class Profile:
    """Cómo es un tipo de alumno. Las cifras son supuestos, no datos: el
    simulador mide coherencia interna, y por eso hay perfiles adversarios."""

    name: str
    theta_mean: float  # habilidad de partida (logits)
    learn_rate: float  # η: lo que suma una respuesta al conocimiento aprendido
    learn_max: float  # L_max: techo de lo aprendible
    half_life_days: float  # τ inicial del olvido
    study_prob: float  # probabilidad de estudiar un día cualquiera
    guesser: bool = False  # contesta al azar, deprisa, sin aprender


PROFILES: dict[str, Profile] = {
    "principiante": Profile("principiante", -1.2, 0.35, 3.0, 4.0, 0.8),
    "experto": Profile("experto", 1.5, 0.15, 1.5, 20.0, 0.7),
    "adivinador": Profile("adivinador", -2.0, 0.0, 0.0, 1.0, 0.9, guesser=True),
    "olvidadizo": Profile("olvidadizo", -0.5, 0.35, 3.0, 1.0, 0.5),
}

# Grupo de control (fuera de la cohorte por defecto): no aprende ni olvida ni
# adivina. Con él, lo único que mueve el Elo de las preguntas es su dificultad,
# así que debe ordenarlas bien (ρ 0,91–0,98 medido); la puerta de 51.3 lo usa
# para vigilar que el Elo aprende algo (verificador §7, 2026-10-28).
CONTROL = Profile("control", 0.0, 0.0, 1.0, 5.0, 0.9)
_ALL_PROFILES: dict[str, Profile] = {**PROFILES, "control": CONTROL}


@dataclass
class _Skill:
    theta0: float
    learned: float = 0.0
    half_life: float = 1.0
    last_seen: datetime | None = None


@dataclass
class Learner:
    id: int
    profile: Profile
    skills: dict[str, _Skill]
    states: dict[str, UserSkillState] = field(default_factory=dict)

    def theta(self, skill_id: str, now: datetime) -> float:
        sk = self.skills[skill_id]
        if sk.last_seen is None:
            return sk.theta0
        days = max(0.0, (now - sk.last_seen).total_seconds() / 86_400)
        return sk.theta0 + sk.learned * math.exp(-days / sk.half_life)


@dataclass(frozen=True)
class Step:
    """Una respuesta de la traza: lo que sabía el alumno de verdad y lo que el
    motor creyó después de verla."""

    learner: int
    profile: str
    day: int
    mode: str  # "study" | "review"
    skill_id: str
    question_id: str
    p_true: float  # P(acierto) real con esa pregunta, adivinanza incluida
    recall_true: float  # P(acierto) real sin adivinanza en una pregunta media (b = 0)
    correct: bool
    grade: int
    p_known: float
    band: EvidenceBand
    practice_attempts: int
    elo_rating: float
    expected_p: float  # acierto que esperaba Elo al elegir la pregunta
    p_known_before: float  # lo que creía BKT antes de ver la respuesta
    b_true: float  # dificultad real de la pregunta (el motor no la ve)
    item_elo: float  # Elo de la pregunta después de la respuesta
    fsrs_stability: float
    fsrs_due: datetime | None


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def build_module(n_skills: int) -> dict[str, list[Question]]:
    """Un módulo sintético: `n_skills` skills × 10 preguntas de 4 opciones, con
    el Elo de partida de producción (1500). Su dificultad real va en un mapa
    aparte (`_difficulties`): el motor no la ve, como no la ve en producción."""
    module: dict[str, list[Question]] = {}
    for s in range(n_skills):
        sid = f"sim_s{s}"
        module[sid] = [
            Question(
                id=f"{sid}_q{q}", skill_id=sid, type="mcq", correct_index=0,
                options_es=["a", "b", "c", "d"], options_en=["a", "b", "c", "d"],
                elo_rating=1500.0, elo_updates=0, expected_time_ms=EXPECTED_TIME_MS,
            )
            for q in range(10)
        ]
    return module


def _difficulties(module: dict[str, list[Question]], rng: random.Random) -> dict[str, float]:
    return {q.id: rng.gauss(0.0, 0.8) for qs in module.values() for q in qs}


def _new_state(skill_id: str, now: datetime) -> UserSkillState:
    return UserSkillState(
        user_id=uuid.uuid4(), skill_id=skill_id, p_known=0.1, elo_rating=1500.0,
        fsrs_stability=0.0, fsrs_difficulty=0.0, fsrs_due=None, attempts=0,
        correct_count=0, unknown_count=0, practice_attempts=0, updated_at=now,
    )


def make_learner(lid: int, profile: Profile, skill_ids: list[str], rng: random.Random) -> Learner:
    skills = {
        sid: _Skill(theta0=rng.gauss(profile.theta_mean, 0.5), half_life=profile.half_life_days)
        for sid in skill_ids
    }
    return Learner(id=lid, profile=profile, skills=skills)


def _answer(learner: Learner, question: Question, b: float, now: datetime, rng: random.Random) -> tuple[bool, int, float]:
    """El alumno contesta: devuelve acierto, tiempo en ms y P(acierto) real."""
    c = 1.0 / OPTIONS
    if learner.profile.guesser:
        p = c
        median = 0.25
    else:
        p = c + (1 - c) * _sigmoid(1.7 * (learner.theta(question.skill_id, now) - b))
        median = 1.2 - 0.8 * p
    correct = rng.random() < p
    ms = int(EXPECTED_TIME_MS * median * math.exp(rng.gauss(0.0, 0.35)))
    return correct, max(500, ms), p


def _learn(learner: Learner, skill_id: str, now: datetime) -> None:
    prof, sk = learner.profile, learner.skills[skill_id]
    if prof.guesser:
        return
    if sk.last_seen is not None:
        days = (now - sk.last_seen).total_seconds() / 86_400
        sk.learned *= math.exp(-days / sk.half_life)
        if days >= 1.0:  # repaso espaciado: se olvida más despacio
            sk.half_life *= 1.0 + min(days / sk.half_life, 2.0)
    sk.learned += prof.learn_rate * math.exp(-sk.learned / prof.learn_max)
    sk.last_seen = now


def run_day(
    learner: Learner,
    module: dict[str, list[Question]],
    difficulty: dict[str, float],
    day: int,
    rng: random.Random,
) -> list[Step]:
    """Un día de un alumno: si estudia, una sesión de repaso si hay skills
    vencidas (como el modo `review`) o una de estudio."""
    trace: list[Step] = []
    skill_ids = list(module)
    if rng.random() >= learner.profile.study_prob:
        return trace
    start = T0 + timedelta(days=day, minutes=rng.randint(0, 600))
    due = [
        sid for sid, st in learner.states.items()
        if st.fsrs_due is not None and st.fsrs_due <= start
    ]
    mode, candidates = ("review", due) if due else ("study", skill_ids)
    seen: set[str] = set()
    for i in range(SESSION_ANSWERS):
        now = start + timedelta(seconds=40 * i)
        mastery = {sid: st.p_known for sid, st in learner.states.items()}
        sid = candidates[0] if len(candidates) == 1 else pick_skill_by_mastery(candidates, mastery, rng)
        state = learner.states.get(sid) or _new_state(sid, now)
        learner.states[sid] = state
        pool = [q for q in module[sid] if q.id not in seen] or module[sid]
        question, expected_p = pick_question_by_elo(pool, state.elo_rating, rng)
        seen.add(question.id)
        p_known_before = state.p_known
        correct, ms, p_true = _answer(learner, question, difficulty[question.id], now, rng)
        grade, _ = _apply_engines(state, question, correct, ms, EXPECTED_TIME_MS, now, source="practice")
        state.updated_at = now  # lo que hace `onupdate` en la base de datos
        _learn(learner, sid, now)
        recall = 0.0 if learner.profile.guesser else _sigmoid(1.7 * learner.theta(sid, now))
        trace.append(Step(
            learner=learner.id, profile=learner.profile.name, day=day, mode=mode,
            skill_id=sid, question_id=question.id, p_true=p_true, recall_true=recall,
            correct=correct, grade=grade, p_known=state.p_known,
            band=evidence_band(state.p_known, state.practice_attempts, state.attempts, state.correct_count),
            practice_attempts=state.practice_attempts, elo_rating=state.elo_rating,
            expected_p=expected_p, p_known_before=p_known_before,
            b_true=difficulty[question.id], item_elo=question.elo_rating, fsrs_stability=state.fsrs_stability, fsrs_due=state.fsrs_due,
        ))
    return trace


def simulate(
    *,
    seed: int,
    learners_per_profile: int = 20,
    days: int = 30,
    n_skills: int = 4,
    profiles: tuple[str, ...] = tuple(PROFILES),
) -> list[Step]:
    """La cohorte entera con una semilla fija: mismo `seed`, misma traza.

    Como en producción, todos comparten el banco de preguntas (su Elo aprende
    de todos) y estudian intercalados: cada día, en un orden sorteado."""
    rng = random.Random(seed)
    module = build_module(n_skills)
    difficulty = _difficulties(module, rng)
    learners = [
        make_learner(lid, _ALL_PROFILES[name], list(module), rng)
        for lid, name in enumerate(n for n in profiles for _ in range(learners_per_profile))
    ]
    trace: list[Step] = []
    for day in range(days):
        for learner in rng.sample(learners, len(learners)):
            trace.extend(run_day(learner, module, difficulty, day, rng))
    return trace
