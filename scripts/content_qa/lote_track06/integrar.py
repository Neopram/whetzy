"""Integra los candidatos de skill de track06 (37.6 nivel C, ya corregidos y comprobados) en content/.

    python integrar.py CARPETA_CANDIDATOS PAQUETES [--skills sk060306,...]

Escribe content/questions/track06_ai_fundamentals/<skill>_37_6.json, content/lessons/track06/<lección>.json,
añade el término a content/glossary/track06.json (gl06_NN), la skill a su módulo de content/curriculum/tracks.json
y la solución del hueco de cada fill_blank_exec a backend/tests/content/exec_reference_solutions.json.
Quita los campos de trabajo (fid, quote, check, fill, fill_en), rellena `source` y mueve la opción correcta a la
posición que marca un hash del id (sin tocar el orden relativo de los distractores).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
TIEMPO = {"mcq": 25000, "true_false": 15000, "fill_blank": 30000, "code_output": 35000, "fill_blank_exec": 45000}
SALT = "t06x428"


def mover(q: dict) -> None:
    if q["type"] not in ("mcq", "code_output"):
        return
    destino = int(hashlib.sha1((SALT + ":" + q["id"]).encode()).hexdigest(), 16) % 4
    ci = q["correct_index"]
    if ci == destino:
        return
    for k in ("options_es", "options_en"):
        o = q[k]
        o.insert(destino, o.pop(ci))
    q["correct_index"] = destino


def fuente(fr: dict) -> str:
    return f"scikit-learn User Guide, {fr['titulo']}: {fr['url']}"


def main() -> None:
    cand_dir, paq = Path(sys.argv[1]), Path(sys.argv[2])
    solo = set(sys.argv[sys.argv.index("--skills") + 1].split(",")) if "--skills" in sys.argv else None
    cfg = json.loads((HERE / "skills.json").read_text(encoding="utf-8"))
    skills = [s for s in cfg["nuevas"] if (solo is None or s["id"] in solo) and (cand_dir / f"{s['id']}.json").exists()]
    tracks_p = REPO / "content/curriculum/tracks.json"
    tracks_raw = tracks_p.read_text(encoding="utf-8")
    tracks = json.loads(tracks_raw)
    tr = next(t for t in tracks["tracks"] if t["id"] == "track06")
    mods = {m["id"]: m for m in tr["modules"]}
    glos_p = REPO / "content/glossary/track06.json"
    glos = json.loads(glos_p.read_text(encoding="utf-8"))
    sol_p = REPO / "backend/tests/content/exec_reference_solutions.json"
    sol = json.loads(sol_p.read_text(encoding="utf-8"))
    nq = 0
    for s in skills:
        cand = json.loads((cand_dir / f"{s['id']}.json").read_text(encoding="utf-8"))
        frs = {f["fid"]: f for f in json.loads((paq / s["id"] / "fragmentos.json").read_text(encoding="utf-8"))}
        out = []
        for q in cand["questions"]:
            fr = frs[q["fid"]]
            if q["type"] == "fill_blank_exec":
                sol[q["id"]] = {"fill": q["fill"], "kind": "exec", **({"fill_en": q["fill_en"]} if q.get("fill_en") and q["fill_en"] != q["fill"] else {})}
            q = {k: v for k, v in q.items() if k not in ("fid", "quote", "check", "fill", "fill_en")}
            for k in ("options_es", "options_en", "correct_index", "correct_answer_es", "correct_answer_en"):
                q.setdefault(k, None)
            q["source"] = fuente(fr)
            q.setdefault("expected_time_ms", TIEMPO[q["type"]])
            mover(q)
            out.append(q)
        (REPO / "content/questions/track06_ai_fundamentals" / f"{s['id']}_37_6.json").write_text(
            json.dumps({"questions": out}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        nq += len(out)
        m = mods[s["modulo"]]
        if not any(x["id"] == s["id"] for x in m["skills"]):
            m["skills"].append({"id": s["id"], "name_es": s["es"], "name_en": s["en"]})
        le = cand["lesson"]
        fr0 = frs[cand["questions"][0]["fid"]]
        lesson = {"id": s["leccion"], "skill_id": s["id"], "order": len(m["skills"]), "title_es": le["title_es"],
                  "title_en": le["title_en"], "body_es": le["body_es"], "body_en": le["body_en"],
                  "example_code": le["example_code"], "source": fuente(fr0), "example_output": le["example_output"]}
        (REPO / "content/lessons/track06" / f"{s['leccion']}.json").write_text(
            json.dumps(lesson, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        te = cand["term"]
        glos["terms"] = [g for g in glos["terms"] if g["term_en"] != cand["term"]["term_en"]]
        n = max(int(g["id"].split("_")[1]) for g in glos["terms"]) + 1
        glos["terms"].append({"id": f"gl06_{n:02d}", "term_es": te["term_es"], "term_en": te["term_en"],
                              "definition_es": te["definition_es"], "definition_en": te["definition_en"], "source": fuente(frs[te["fid"]])})
    tracks_p.write_text(json.dumps(tracks, ensure_ascii=False, indent=2) + ("\n" if tracks_raw.endswith("\n") else ""), encoding="utf-8")
    glos_p.write_text(json.dumps(glos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sol_p.write_text(json.dumps(sol, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"integradas {len(skills)} skills: +{nq} preguntas, +{len(skills)} lecciones, +{len(skills)} términos")


main()
