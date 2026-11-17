"""Medida a máquina del piloto de lecciones largas con Sonnet (ADR-99 #4).

Copia adaptada de ../piloto_lecciones/medir.py al formato de bloques tipados:
ejecuta cada programa de `codigos` con `python3 -I`, compara su salida,
mide la racha máxima de palabras copiadas de la fuente, cuenta palabras y
comprueba que los ids de mini-preguntas existen en el banco.

    python scripts/content_qa/piloto_lecciones_sonnet/medir.py [OUT] [FUENTE_DIR] [--sufijo X]
"""
from __future__ import annotations

import glob
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

QA = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else QA / "out"
FUENTE = Path(sys.argv[2]) if len(sys.argv) > 2 else QA.parents[2] / "corpus/cpython-docs/raw"
REPO = QA.parents[2]


def norm(t: str) -> list[str]:
    return re.findall(r"[a-záéíóúñü0-9_]+", t.lower())


INTERPRETES = ["python3.12", "python3.13"]  # Pyodide del Playground es 3.12; el local, 3.13


def ejecuta(codigo: str, esperado: str) -> tuple[bool, str]:
    """Verdadero solo si TODOS los intérpretes dan la salida esperada."""
    for py in INTERPRETES:
        with tempfile.TemporaryDirectory() as d:
            try:
                r = subprocess.run([py, "-I", "-c", codigo], cwd=d, capture_output=True, text=True, timeout=10)
            except subprocess.TimeoutExpired:
                return False, f"{py}: TIMEOUT"
        if r.returncode != 0:
            return False, f"{py}: {r.stderr[-200:]}"
        if r.stdout.strip() != esperado.strip():
            return False, f"{py}: salida distinta: {r.stdout.strip()[:200]}"
    return True, esperado.strip()[:200]


def textos(les: dict, lang: str) -> str:
    out: list[str] = []

    def rec(x, key=""):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("codigo", "salida_esperada", "codigo_ref", "ids", "url", "visual", "id", "tipo", "skill_id", "fuente_fichero"):
                    continue
                rec(v, k)
        elif isinstance(x, list):
            for v in x:
                rec(v, key)
        elif isinstance(x, str) and (key.endswith("_" + lang) or key in (lang,)):
            out.append(x)

    rec(les)
    return " ".join(out)


def banco_ids() -> set[str]:
    ids: set[str] = set()
    for f in glob.glob(str(REPO / "content/questions/track01_python_basics/*.json")):
        d = json.load(open(f))
        for q in d if isinstance(d, list) else d["questions"]:
            ids.add(q["id"])
    return ids


def racha(les: list[str], src: str) -> int:
    srcs = " " + " ".join(norm(src)) + " "
    best = 0
    for a in range(len(les)):
        b = a + best + 1
        while b <= min(len(les), a + 200) and " " + " ".join(les[a:b]) + " " in srcs:
            best = b - a
            b += 1
    return best


def main() -> None:
    ids = banco_ids()
    res: dict = {}
    for f in sorted(glob.glob(str(OUT / "pl[0-9][0-9].json"))):
        lid = Path(f).stem
        try:
            L = json.load(open(f))
        except json.JSONDecodeError as e:
            res[lid] = {"error": f"JSON inválido: {e}"}
            continue
        cods = L.get("codigos", [])
        ejec = {c["id"]: ejecuta(c["codigo"], c["salida_esperada"]) for c in cods}
        refs = re.findall(r'"codigo_ref":\s*"(c\d+)', json.dumps(L))
        src = (FUENTE / L["fuente_fichero"]).read_text(encoding="utf-8", errors="ignore")
        es, en = norm(textos(L, "es")), norm(textos(L, "en"))
        mini = [i for b in L["bloques"] if b["tipo"] == "mini_preguntas" for i in b["ids"]]
        vis = [b for b in L["bloques"] if b["tipo"] == "visual"]
        res[lid] = {
            "codigos": len(cods),
            "codigo_ok": bool(cods) and all(v[0] for v in ejec.values()),
            "codigo_fallos": {k: v[1] for k, v in ejec.items() if not v[0]},
            "refs_sin_codigo": sorted(set(r for r in refs if r not in ejec)),
            "palabras_es": len(es),
            "palabras_en": len(en),
            "copia_max_es": racha(es, src),
            "copia_max_en": racha(en, src),
            "mini_ok": bool(mini) and all(i in ids for i in mini),
            "mini": mini,
            "visual_con_alt": all(b.get("alt_es") and b.get("alt_en") for b in vis) and bool(vis),
            "tipos": [b["tipo"] for b in L["bloques"]],
        }
        r = res[lid]
        print(lid, "cod", r["codigo_ok"], "es/en", r["palabras_es"], r["palabras_en"], "copia", r["copia_max_es"], r["copia_max_en"], "mini", r["mini_ok"], "vis", r["visual_con_alt"])
    json.dump(res, open(OUT / "medicion.json", "w"), ensure_ascii=False, indent=1)


main()
