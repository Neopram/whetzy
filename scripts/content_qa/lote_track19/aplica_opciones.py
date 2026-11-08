"""Aplica out/opc_<skill>.json a las mcq de track19: solo options_es/options_en de los ids indicados, mismas 4 opciones,
mismo correct_index. Rechaza cualquier otro cambio. Uso: python aplica_opciones.py DIR_OUT"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
out = Path(sys.argv[1])
n = 0
for f in sorted((REPO / "content/questions/track19_iac_cicd").glob("sk*_37_6.json")):
    sk = f.name[:8]
    p = out / f"opc_{sk}.json"
    if not p.exists():
        continue
    cambios = json.loads(p.read_text(encoding="utf-8"))
    d = json.loads(f.read_text(encoding="utf-8"))
    for q in d["questions"]:
        c = cambios.get(q["id"])
        if not c:
            continue
        for k in ("options_es", "options_en"):
            assert isinstance(c[k], list) and len(c[k]) == 4 and all(isinstance(x, str) and x.strip() for x in c[k]), q["id"]
        assert c.get("correct_index", q["correct_index"]) == q["correct_index"], f"{q['id']}: correct_index cambiado"
        q["options_es"], q["options_en"] = c["options_es"], c["options_en"]
        n += 1
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("opciones reescritas:", n)
