"""Vecinas del banco (TF-IDF sobre TODO el banco) de cada pregunta de un candidato.

    python vecinas_cand.py CANDIDATO.json [K]

Para el juez de gemelas: imprime, por pregunta, las K (6 por defecto) preguntas ya existentes más parecidas,
con su skill, su similitud y su texto, excluyendo las del propio candidato.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv, _args = [sys.argv[0], "/dev/null"], sys.argv[1:]  # preparar.py lee argv al importarse
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("preparar", Path(__file__).resolve().parent / "preparar.py")
src = Path(__file__).resolve().parent / "preparar.py"
code = src.read_text(encoding="utf-8").replace("\nmain()\n", "\n")
ns: dict = {"__file__": str(src), "__name__": "preparar"}
exec(compile(code, str(src), "exec"), ns)  # noqa: S102


def main() -> None:
    cand = json.loads(Path(_args[0]).read_text(encoding="utf-8"))
    k = int(_args[1]) if len(_args) > 1 else 6
    banco = ns["cargar_banco"]()
    mios = {q["id"] for q in cand["questions"]}
    banco = [q for q in banco if q["id"] not in mios]
    tf = ns["Tfidf"](banco)
    for q in cand["questions"]:
        txt = f"{q['question_en']} {' '.join(q.get('options_en') or [])} {q.get('correct_answer_en') or ''}"
        print(f"\n## {q['id']} [{q['type']}] {q['question_en'][:140]}")
        for sc, v in tf.vecinas(txt, k):
            print(f"   {sc:.2f} {v['id']} ({v['skill_id']}): {v['question_en'][:150]} | {(v.get('options_en') or [v.get('correct_answer_en')])[:4]}")


main()
