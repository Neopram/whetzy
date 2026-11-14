"""Prepara los paquetes del piloto v3 (fragmentos, banco y capítulo) desde cpython-docs-312.

    python preparar.py DESTINO [TUTORIAL_DIR]

`TUTORIAL_DIR` por defecto es `corpus/cpython-docs-312/raw/Doc/tutorial`; en esta máquina se pasó
una copia de los 10 capítulos descargada del sha 3d6d2a63a23e. Los paquetes NO se commitean.
"""
from __future__ import annotations

import glob
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cortar import cortar  # noqa: E402

REPO = Path(__file__).resolve().parents[3]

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
    for f in sorted(glob.glob(str(REPO / "content/questions/track01_python_basics/*.json"))):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        for q in d if isinstance(d, list) else d["questions"]:
            if q["skill_id"] in skills:
                out.append(
                    {
                        "id": q["id"],
                        "type": q["type"],
                        "q_es": q["question_es"],
                        "q_en": q["question_en"],
                        "options_en": q.get("options_en"),
                        "correct_index": q.get("correct_index"),
                    }
                )
    return sorted(out, key=lambda q: q["id"])


def main() -> None:
    dest = Path(sys.argv[1])
    tut = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "corpus/cpython-docs-312/raw/Doc/tutorial"
    dest.mkdir(parents=True, exist_ok=True)
    resumen = {}
    for lid, (cap, skill, skills, fids) in LECCIONES.items():
        src = tut / f"{cap}.rst"
        secs = {s["fid"]: s for s in cortar(src.read_text(encoding="utf-8"))}
        pool = [
            {"fid": f, "encabezado": secs[f]["encabezado"], "texto": secs[f]["texto"]}
            for f in fids
        ]
        (dest / f"{lid}_fragmentos.json").write_text(
            json.dumps(pool, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        preguntas = banco(skills)
        (dest / f"{lid}_banco.json").write_text(
            json.dumps(preguntas, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        shutil.copy(src, dest / f"{lid}_capitulo.rst")
        resumen[lid] = {
            "capitulo": f"Doc/tutorial/{cap}.rst",
            "skill": skill,
            "fragmentos": fids,
            "palabras_fuente": sum(len(s["texto"].split()) for s in pool),
            "preguntas_banco": len(preguntas),
        }
        print(lid, skill, fids, resumen[lid]["palabras_fuente"], "palabras,", len(preguntas), "preguntas")
    (dest / "paquetes.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
