"""Métricas del motor sobre la traza del simulador (51.3).

Cada cifra responde a una pregunta que el alumno se haría si supiera cómo
funciona el motor, y todas salen de alumnos SIMULADOS (`app.ml.simulator`):
miden la coherencia del motor, no a personas. La calibración con alumnos
reales espera a la cohorte de H.10.

* `respuestas_hasta_banda_estable`: cuántas respuestas hacen falta para que
  «Fuerte» llegue y no se vaya en las siguientes.
* `fuerte_falso`: de las veces que el motor dijo «Fuerte», cuántas el alumno
  de verdad no recordaba (`recall_true < 0,6`).
* `acierto_en_repaso`: lo que acierta el alumno cuando FSRS dice que toca
  repasar (FSRS apunta a recordar el 90 %).
* `elo_spearman`: si el Elo de las preguntas acaba ordenándolas por su
  dificultad real.
* `ece_bkt`: el error de calibración de `predict_correct` de BKT (10 tramos).
* Prueba de nivel: error de θ (RMSE) con la selección y el estimador de
  producción, y un banco cuyas discriminaciones reales varían aunque el motor
  las supone 1.
"""

from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict
from typing import Any

from app.ml.simulator import PROFILES, Step
from app.services.engine.bkt import BKTModel, SkillState
from app.services.engine.placement import IRTItem, PlacementEngine, PlacementState
from app.services.placement import PoolItem, _next_item

FALSE_STRONG_RECALL = 0.6
STABLE_WINDOW = 5
ECE_BINS = 10


def _per_skill(trace: list[Step]) -> dict[tuple[int, str], list[Step]]:
    out: dict[tuple[int, str], list[Step]] = defaultdict(list)
    for s in trace:
        out[(s.learner, s.skill_id)].append(s)
    return out


def answers_to_stable_band(steps: list[Step]) -> int | None:
    """La primera respuesta tras la cual «Fuerte» se mantiene `STABLE_WINDOW`
    respuestas (o hasta el final de la traza, si quedan menos)."""
    bands = [s.band for s in steps]
    for i, b in enumerate(bands):
        if b == "strong" and all(x == "strong" for x in bands[i : i + STABLE_WINDOW]):
            return i + 1
    return None


def _spearman(xs: list[float], ys: list[float]) -> float:
    def ranks(v: list[float]) -> list[float]:
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for pos, i in enumerate(order):
            r[i] = float(pos)
        return r

    rx, ry = ranks(xs), ranks(ys)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


def elo_spearman(trace: list[Step], min_updates: int = 20) -> float | None:
    """Correlación de rangos entre el Elo final de cada pregunta (el banco es
    compartido, como en producción) y su dificultad real."""
    final: dict[str, tuple[float, float]] = {}
    updates: dict[str, int] = defaultdict(int)
    for s in trace:
        final[s.question_id] = (s.item_elo, s.b_true)
        updates[s.question_id] += 1
    pairs = [v for q, v in final.items() if updates[q] >= min_updates]
    if len(pairs) < 5:
        return None
    return round(_spearman([e for e, _ in pairs], [b for _, b in pairs]), 3)


def ece_bkt(trace: list[Step]) -> float | None:
    """ECE de `BKTModel.predict_correct` antes de cada respuesta: lo que BKT
    creía que iba a pasar frente a lo que pasó, en 10 tramos."""
    model = BKTModel()
    bins: list[list[tuple[float, bool]]] = [[] for _ in range(ECE_BINS)]
    for s in trace:
        p = model.predict_correct(SkillState(skill_id=s.skill_id, p_known=s.p_known_before))
        bins[min(ECE_BINS - 1, int(p * ECE_BINS))].append((p, s.correct))
    total = sum(len(b) for b in bins)
    if not total:
        return None
    err = sum(
        len(b) / total * abs(statistics.fmean(p for p, _ in b) - statistics.fmean(c for _, c in b))
        for b in bins
        if b
    )
    return round(err, 4)


def placement_error(seed: int, n_tests: int = 200, bank_size: int = 90) -> dict[str, float]:
    """La prueba de nivel de producción frente a θ conocidas: `_next_item` de
    `services/placement.py` (20 preguntas exactas, 15 estratificadas por banda
    y módulo y 5 adaptativas) y `PlacementEngine.update_ability`. Las
    respuestas se generan con discriminaciones reales en [0,6; 1,6]; el motor
    cree que todas valen 1 (no se calibran sin datos, H.10). La dificultad se
    le da ya calibrada: en producción sale del Elo de cada pregunta."""
    saved = random.getstate()  # `_next_item` sortea con el `random` del módulo
    random.seed(seed)
    try:
        rng = random.Random(seed)
        errors: list[float] = []
        lengths: list[int] = []
        for _ in range(n_tests):
            pool: list[PoolItem] = []
            true_a: dict[str, float] = {}
            for i in range(bank_size):
                b = rng.gauss(0.0, 1.2)
                band = "basic" if b < -0.5 else "intermediate" if b < 0.5 else "advanced"
                irt = IRTItem(item_id=f"p{i}", difficulty=b, discrimination=1.0, guessing=0.25, skill_ids=[f"m{i % 8}"])
                pool.append(PoolItem(item=irt, band=band, module_id=f"m{i % 8}"))
                true_a[irt.item_id] = rng.uniform(0.6, 1.6)
            engine = PlacementEngine([p.item for p in pool])
            state = PlacementState()
            theta = rng.gauss(0.0, 1.0)
            while (item := _next_item(pool, engine, state)) is not None:
                z = true_a[item.item_id] * (theta - item.difficulty)  # la escala del motor, sin 1,7
                p = item.guessing + (1 - item.guessing) / (1 + math.exp(-z))
                engine.update_ability(state, item, rng.random() < p)
            errors.append((state.ability_estimate - theta) ** 2)
            lengths.append(len(state.responses))
    finally:
        random.setstate(saved)
    return {
        "theta_rmse": round(math.sqrt(statistics.fmean(errors)), 3),
        "preguntas_media": round(statistics.fmean(lengths), 1),
        "preguntas_max": max(lengths),
    }


def report(trace: list[Step], *, placement_seed: int) -> dict[str, Any]:
    per_skill = _per_skill(trace)
    out: dict[str, Any] = {"perfiles": {}}
    for name in PROFILES:
        skills = {k: v for k, v in per_skill.items() if v[0].profile == name}
        if not skills:
            continue
        steps = [s for v in skills.values() for s in v]
        strong = [s for s in steps if s.band == "strong"]
        reviews = [s for s in steps if s.mode == "review"]
        stable = [n for n in (answers_to_stable_band(v) for v in skills.values()) if n is not None]
        out["perfiles"][name] = {
            "respuestas": len(steps),
            "skills": len(skills),
            "skills_fuertes_estables": len(stable),
            "respuestas_hasta_banda_estable": statistics.median(stable) if stable else None,
            "fuerte_falso": round(sum(s.recall_true < FALSE_STRONG_RECALL for s in strong) / len(strong), 4) if strong else 0.0,
            "fuerte_total": len(strong),
            "acierto_en_repaso": round(statistics.fmean(s.correct for s in reviews), 3) if reviews else None,
            "repasos": len(reviews),
        }
    strong_all = [s for s in trace if s.band == "strong"]
    out["fuerte_falso_total"] = (
        round(sum(s.recall_true < FALSE_STRONG_RECALL for s in strong_all) / len(strong_all), 4) if strong_all else 0.0
    )
    out["elo_spearman"] = elo_spearman(trace)
    out["ece_bkt"] = ece_bkt(trace)
    out["prueba_de_nivel"] = placement_error(placement_seed)
    return out
