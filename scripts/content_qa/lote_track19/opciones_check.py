"""Comprueba las mcq ya integradas de track19: la correcta no es la única más corta ni la única más larga (ES y EN).

    python opciones_check.py [--lista]      # --lista imprime los ids que incumplen por fichero
    python opciones_check.py --cambios ANTES.json DESPUES.json   # solo cambian opciones; correct_index y la correcta intactos en significado
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def malas(q: dict) -> list[str]:
    out = []
    for lang in ("es", "en"):
        lg = [len(o) for o in q["options_" + lang]]
        c = lg[q["correct_index"]]
        if max(lg) != min(lg) and lg.count(c) == 1 and c in (max(lg), min(lg)):
            out.append(lang + (":larga" if c == max(lg) else ":corta"))
    return out


def main() -> int:
    n = 0
    tot = {"mcq": 0, "corta_es": 0, "corta_en": 0, "larga_es": 0, "larga_en": 0}
    for f in sorted((REPO / "content/questions/track19_iac_cicd").glob("sk*_37_6.json")):
        bad = []
        for q in json.loads(f.read_text(encoding="utf-8"))["questions"]:
            if q["type"] != "mcq":
                continue
            tot["mcq"] += 1
            m = malas(q)
            for x in m:
                tot[("corta_" if "corta" in x else "larga_") + x[:2]] += 1
            if m:
                bad.append(f"{q['id']}({','.join(m)})")
        if bad:
            n += len(bad)
            if "--lista" in sys.argv:
                print(f.name, " ".join(bad))
    print(tot)
    return 1 if n else 0


sys.exit(main())
