"""Prepara los paquetes de fragmentos y bancos del piloto v2 (un directorio por ejecución).

    python preparar.py DESTINO

Fuente: rama 3.12 de la documentación de cpython (corpus/cpython-docs-312, PSF-2.0). Para cada
lección escribe plNN_fragmentos.json (solo las secciones asignadas), plNN_banco.json (preguntas
existentes de las skills indicadas) y plNN_capitulo.rst (capítulo entero, solo para medir copia).
"""
from __future__ import annotations

import glob
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cortar import cortar

REPO = Path(__file__).resolve().parents[3]
TUT = REPO / "corpus/cpython-docs-312/raw/Doc/tutorial"
# lección: (capítulo, skill, skills del banco, secciones asignadas)
LECCIONES = {
    "pl01": ("introduction", "sk010103", ["sk010103"], ["f04"]),
    "pl02": ("controlflow", "sk010204", ["sk010204"], ["f03", "f04", "f05", "f06"]),
    "pl03": ("datastructures", "sk010402", ["sk010402"], ["f02", "f03", "f04"]),
    "pl04": ("modules", "sk010801", ["sk010801"], ["f01", "f02", "f03", "f04"]),
    "pl05": ("inputoutput", "sk010901", ["sk010901"], ["f07", "f08"]),
    "pl06": ("errors", "sk010701", ["sk010701"], ["f03", "f04", "f08"]),
    "pl07": ("classes", "sk011101", ["sk011101"], ["f06", "f07", "f08", "f09", "f10"]),
    "pl08": ("stdlib", "sk011203", ["sk011203", "sk011202"], ["f07", "f09", "f11", "f12", "f13"]),
    "pl09": ("stdlib2", "sk010802", ["sk010802"], ["f02", "f06", "f08", "f09"]),
    "pl10": ("floatingpoint", "sk010102", ["sk010102"], ["f01", "f02"]),
}


def banco(skills: list[str]) -> list[dict]:
    out = []
    for f in glob.glob(str(REPO / "content/questions/track01_python_basics/*.json")):
        with open(f, encoding="utf-8") as source:
            d = json.load(source)
        for q in d if isinstance(d, list) else d["questions"]:
            if q["skill_id"] in skills:
                out.append({"id": q["id"], "type": q["type"], "q_es": q["question_es"], "q_en": q["question_en"],
                            "options_en": q.get("options_en"), "correct_index": q.get("correct_index")})
    return sorted(out, key=lambda q: q["id"])


def main() -> None:
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    resumen = {}
    for lid, (cap, skill, skills, fids) in LECCIONES.items():
        src = TUT / f"{cap}.rst"
        secs = {s["fid"]: s for s in cortar(src.read_text(encoding="utf-8"))}
        pool = [{"fid": f, "encabezado": secs[f]["encabezado"], "texto": secs[f]["texto"]} for f in fids]
        (dest / f"{lid}_fragmentos.json").write_text(json.dumps(pool, ensure_ascii=False, indent=1), encoding="utf-8")
        (dest / f"{lid}_banco.json").write_text(json.dumps(banco(skills), ensure_ascii=False, indent=0), encoding="utf-8")
        shutil.copy(src, dest / f"{lid}_capitulo.rst")
        resumen[lid] = {"capitulo": f"Doc/tutorial/{cap}.rst", "skill": skill, "fragmentos": fids,
                        "palabras_fuente": sum(len(s["texto"].split()) for s in pool), "preguntas_banco": len(banco(skills))}
    (dest / "paquetes.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in resumen.items():
        print(k, v["skill"], v["fragmentos"], v["palabras_fuente"], "palabras fuente,", v["preguntas_banco"], "preguntas")


main()
