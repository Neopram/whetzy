#!/usr/bin/env python3
"""simulate_engine.py — 51.2: el motor entero frente a alumnos sintéticos.

Corre `app.ml.simulator.simulate` con una semilla fija y resume, por perfil,
lo que hizo la banda: cuántas skills llegan a «Fuerte», tras cuántas
respuestas, y cuántas veces el motor dijo «Fuerte» cuando el alumno, de
verdad, no recordaba (`recall_true < 0,6`). Son alumnos simulados: miden la
coherencia del motor, no a personas (las métricas con puerta son de 51.3).

Usage: python scripts/simulate_engine.py [--seed N] [--learners N] [--days N] [--json PATH] [--report PATH]

`--report` escribe las métricas de 51.3 (`app.ml.engine_metrics.report`) con
sus supuestos: así se genera `docs/ml/engine-sim.json`.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ml.engine_metrics import report
from app.ml.simulator import PROFILES, Step, simulate

FALSE_STRONG_RECALL = 0.6


def summarize(trace: list[Step]) -> dict[str, dict[str, float | int | None]]:
    per_skill: dict[tuple[str, int, str], list[Step]] = defaultdict(list)
    for s in trace:
        per_skill[(s.profile, s.learner, s.skill_id)].append(s)
    out: dict[str, dict[str, float | int | None]] = {}
    for name in PROFILES:
        steps = [s for s in trace if s.profile == name]
        if not steps:
            continue
        first_strong = [
            next(i for i, s in enumerate(v) if s.band == "strong") + 1
            for k, v in per_skill.items()
            if k[0] == name and any(s.band == "strong" for s in v)
        ]
        strong = [s for s in steps if s.band == "strong"]
        out[name] = {
            "respuestas": len(steps),
            "skills": sum(1 for k in per_skill if k[0] == name),
            "skills_fuertes": len(first_strong),
            "respuestas_hasta_fuerte_mediana": statistics.median(first_strong) if first_strong else None,
            "acierto": round(sum(s.correct for s in steps) / len(steps), 3),
            "fuerte_falso": sum(1 for s in strong if s.recall_true < FALSE_STRONG_RECALL),
            "fuerte_total": len(strong),
            "repasos": sum(1 for s in steps if s.mode == "review"),
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=20261028)
    ap.add_argument("--learners", type=int, default=20, help="alumnos por perfil")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--json", type=Path, help="escribe la traza entera en este fichero")
    ap.add_argument("--report", type=Path, help="escribe el informe de métricas (51.3) en este fichero")
    args = ap.parse_args()

    trace = simulate(seed=args.seed, learners_per_profile=args.learners, days=args.days)
    print(f"Alumnos simulados — semilla {args.seed}, {args.learners} por perfil, {args.days} días")
    print(json.dumps(summarize(trace), ensure_ascii=False, indent=2))
    if args.report:
        doc = {
            "que_es": "Métricas del motor con alumnos SIMULADOS (51.3): coherencia interna, no calibración con personas (H.10).",
            "comando": f"python scripts/simulate_engine.py --seed {args.seed} --learners {args.learners} --days {args.days} --report <ruta>",
            "supuestos": {
                "acierto": "IRT 3PL con c = 1/4; el motor no ve la dificultad real",
                "aprendizaje": "rendimientos decrecientes por respuesta (η, L_max por perfil)",
                "olvido": "exponencial, con vida media que crece con cada repaso espaciado",
                "banco": "4 skills × 10 preguntas compartidas por toda la cohorte, Elo de partida 1500",
                "perfiles": {name: vars(p) for name, p in PROFILES.items()},
            },
            "no_cubre": ["desbloqueo de módulos", "lecciones previas", "duelos", "contenido real"],
            "metricas": report(trace, placement_seed=args.seed),
        }
        args.report.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"informe: {args.report}")
    if args.json:
        args.json.write_text(json.dumps([asdict(s) for s in trace], default=str), encoding="utf-8")
        print(f"traza: {args.json} ({len(trace)} respuestas)")


if __name__ == "__main__":
    main()
