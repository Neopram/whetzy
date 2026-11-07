"""Integra los candidatos de skill (ya corregidos y comprobados) en content/ (track15, 37.6).

    python integrar.py CARPETA_CANDIDATOS PAQUETES [--skills sk150105,sk150106]

Escribe content/questions/track15_linux/<skill>_37_6.json, content/lessons/track15/l<skill>.json,
añade el término a content/glossary/track15.json y la skill (y los módulos nuevos) a
content/curriculum/tracks.json. Quita de las preguntas los campos de trabajo (fid, quote, check),
rellena `source` con la URL del fragmento y mueve la opción correcta a la posición que marca un hash
del id (sin tocar el orden relativo de los distractores) para repartir las posiciones.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
TIEMPO = {"mcq": 25000, "true_false": 15000, "fill_blank": 30000, "code_output": 40000}
NOMBRE_FUENTE = {"tldr-pages": "tldr-pages", "exercism-bash": "Exercism Bash track",
                 "gnu-bash-manual": "GNU Bash Reference Manual", "the-linux-command-line": "The Linux Command Line, William E. Shotts"}


def mover(q: dict) -> None:
    if q["type"] not in ("mcq", "code_output"):
        return
    destino = int(hashlib.sha1(q["id"].encode()).hexdigest(), 16) % 4
    ci = q["correct_index"]
    if ci == destino:
        return
    for k in ("options_es", "options_en"):
        o = q[k]
        corr = o.pop(ci)
        o.insert(destino, corr)
    q["correct_index"] = destino


def fuente(fr: dict) -> str:
    """Etiqueta con atribución + URL indexada. El ancla `#Sección` del manual de Bash rompe la guarda
    de fuente indexada (compara por prefijo), así que la sección va en la etiqueta y la URL sin ancla."""
    url = fr["url"].split("#")[0]
    if fr["fuente"] in ("tldr-pages", "gnu-bash-manual"):
        return f"{NOMBRE_FUENTE[fr['fuente']]} ({fr['titulo']}) — {url}"
    return f"{NOMBRE_FUENTE[fr['fuente']]} — {url}"


def main() -> None:
    cand_dir, paq = Path(sys.argv[1]), Path(sys.argv[2])
    solo = set(sys.argv[sys.argv.index("--skills") + 1].split(",")) if "--skills" in sys.argv else None
    cfg = json.loads((HERE / "skills.json").read_text(encoding="utf-8"))
    skills = [s for s in cfg["skills"] if (solo is None or s["id"] in solo) and (cand_dir / f"{s['id']}.json").exists()]
    tracks_p = REPO / "content/curriculum/tracks.json"
    tracks_raw = tracks_p.read_text(encoding="utf-8")
    tracks = json.loads(tracks_raw)
    tr = next(t for t in tracks["tracks"] if t["id"] == "track15")
    glos_p = REPO / "content/glossary/track15.json"
    glos = json.loads(glos_p.read_text(encoding="utf-8"))
    mods = {m["id"]: m for m in tr["modules"]}
    for nm in cfg["modulos_nuevos"]:
        if nm["id"] not in mods and any(s["modulo"] == nm["id"] for s in skills):
            m = {"id": nm["id"], "name_es": nm["name_es"], "name_en": nm["name_en"], "order": len(tr["modules"]) + 1,
                 "level": len(tr["modules"]) + 1, "skills": []}
            tr["modules"].append(m)
            mods[m["id"]] = m
    nq = nl = nt = 0
    for s in skills:
        cand = json.loads((cand_dir / f"{s['id']}.json").read_text(encoding="utf-8"))
        frs = {f["fid"]: f for f in json.loads((paq / s["id"] / "fragmentos.json").read_text(encoding="utf-8"))}
        out = []
        for q in cand["questions"]:
            fr = frs[q["fid"]]
            q = {k: v for k, v in q.items() if k not in ("fid", "quote", "check")}
            q.setdefault("options_es", None); q.setdefault("options_en", None)
            q.setdefault("correct_index", None)
            q.setdefault("correct_answer_es", None); q.setdefault("correct_answer_en", None)
            q["source"] = fuente(fr)
            q.setdefault("expected_time_ms", TIEMPO[q["type"]])
            mover(q)
            out.append(q)
        qp = REPO / "content/questions/track15_linux" / f"{s['id']}_37_6.json"
        qp.write_text(json.dumps({"questions": out}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        nq += len(out)
        le = cand["lesson"]
        lid = "l" + s["id"][2:]
        fr0 = frs[cand["questions"][0]["fid"]]
        lesson = {"id": lid, "skill_id": s["id"], "title_es": le["title_es"], "title_en": le["title_en"], "language": "shell",
                  "body_es": le["body_es"], "body_en": le["body_en"], "example_code": le["example_code"],
                  "example_output": le["example_output"], "source": fuente(fr0), "order": 1, "executable": False}
        (REPO / "content/lessons/track15" / f"{lid}.json").write_text(json.dumps(lesson, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        nl += 1
        te = cand["term"]
        glos[:] = [g for g in glos if g.get("skill_id") != s["id"]]
        glos.append({"term_es": te["term_es"], "term_en": te["term_en"], "definition_es": te["definition_es"],
                     "definition_en": te["definition_en"], "skill_id": s["id"], "track_id": "track15"})
        nt += 1
        m = mods[s["modulo"]]
        if not any(x["id"] == s["id"] for x in m["skills"]):
            m["skills"].append({"id": s["id"], "name_es": s["es"], "name_en": s["en"]})
    tracks_p.write_text(json.dumps(tracks, ensure_ascii=False, indent=2) + ("\n" if tracks_raw.endswith("\n") else ""), encoding="utf-8")
    glos_p.write_text(json.dumps(glos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"integradas {len(skills)} skills: +{nq} preguntas, +{nl} lecciones, +{nt} términos")


main()
