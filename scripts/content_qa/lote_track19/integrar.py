"""Integra los candidatos de skill de track19 (37.6 nivel B, ya corregidos y comprobados) en content/.

    python integrar.py CARPETA_CANDIDATOS PAQUETES [--skills sk190105,...]
    python integrar.py CARPETA_TERMINOS PAQUETES --terminos        # términos de las 20 skills existentes

Skill nueva: escribe content/questions/track19_iac_cicd/<skill>_37_6.json y content/lessons/track19/<les>.json,
añade el término a content/glossary/track19.json y la skill a su módulo de content/curriculum/tracks.json.
Quita los campos de trabajo (fid, quote, check), rellena `source` y mueve la opción correcta a la posición que
marca un hash del id (sin tocar el orden relativo de los distractores).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
TIEMPO = {"mcq": 25000, "true_false": 15000, "fill_blank": 30000}
NOMBRE_FUENTE = {"terraform-docs": "Terraform Documentation", "github-actions-docs": "GitHub Docs",
                 "kubernetes-website": "Kubernetes Documentation"}


def mover(q: dict) -> None:
    if q["type"] != "mcq":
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
    url = fr["url"].split("#")[0]
    return f"{NOMBRE_FUENTE.get(fr['fuente'], fr['fuente'])}, {fr['titulo']} ({url})"


def cargar_glosario() -> tuple[Path, list]:
    p = REPO / "content/glossary/track19.json"
    return p, (json.loads(p.read_text(encoding="utf-8")) if p.exists() else [])


def poner_termino(glos: list, te: dict, sk: str) -> None:
    glos[:] = [g for g in glos if g.get("skill_id") != sk]
    glos.append({"term_es": te["term_es"], "term_en": te["term_en"], "definition_es": te["definition_es"],
                 "definition_en": te["definition_en"], "skill_id": sk, "track_id": "track19"})


def main() -> None:
    cand_dir, paq = Path(sys.argv[1]), Path(sys.argv[2])
    cfg = json.loads((HERE / "skills.json").read_text(encoding="utf-8"))
    glos_p, glos = cargar_glosario()
    if "--terminos" in sys.argv:
        n = 0
        for f in sorted(cand_dir.glob("*.json")):
            for te in json.loads(f.read_text(encoding="utf-8"))["terms"]:
                poner_termino(glos, te, te["skill_id"])
                n += 1
        glos_p.write_text(json.dumps(glos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"integrados {n} términos de skills existentes")
        return
    solo = set(sys.argv[sys.argv.index("--skills") + 1].split(",")) if "--skills" in sys.argv else None
    skills = [s for s in cfg["nuevas"] if (solo is None or s["id"] in solo) and (cand_dir / f"{s['id']}.json").exists()]
    tracks_p = REPO / "content/curriculum/tracks.json"
    tracks_raw = tracks_p.read_text(encoding="utf-8")
    tracks = json.loads(tracks_raw)
    tr = next(t for t in tracks["tracks"] if t["id"] == "track19")
    mods = {m["id"]: m for m in tr["modules"]}
    nq = nl = nt = 0
    for s in skills:
        cand = json.loads((cand_dir / f"{s['id']}.json").read_text(encoding="utf-8"))
        frs = {f["fid"]: f for f in json.loads((paq / s["id"] / "fragmentos.json").read_text(encoding="utf-8"))}
        out = []
        for q in cand["questions"]:
            fr = frs[q["fid"]]
            q = {k: v for k, v in q.items() if k not in ("fid", "quote", "check")}
            q.setdefault("options_es", None)
            q.setdefault("options_en", None)
            q.setdefault("correct_index", None)
            q.setdefault("correct_answer_es", None)
            q.setdefault("correct_answer_en", None)
            q["source"] = fuente(fr)
            q.setdefault("expected_time_ms", TIEMPO[q["type"]])
            mover(q)
            out.append(q)
        qp = REPO / "content/questions/track19_iac_cicd" / f"{s['id']}_37_6.json"
        qp.write_text(json.dumps({"questions": out}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        nq += len(out)
        le = cand["lesson"]
        fr0 = frs[cand["questions"][0]["fid"]]
        lesson = {"id": s["leccion"], "skill_id": s["id"], "description_es": le["description_es"],
                  "description_en": le["description_en"], "duration_minutes": le["duration_minutes"],
                  "title_es": le["title_es"], "title_en": le["title_en"], "body_es": le["body_es"],
                  "body_en": le["body_en"], "language": le["language"], "example_code": le["example_code"],
                  "example_output": le["example_output"], "source": fuente(fr0), "executable": False}
        (REPO / "content/lessons/track19" / f"{s['leccion']}.json").write_text(
            json.dumps(lesson, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        nl += 1
        poner_termino(glos, cand["term"], s["id"])
        nt += 1
        m = mods[s["modulo"]]
        if not any(x["id"] == s["id"] for x in m["skills"]):
            m["skills"].append({"id": s["id"], "name_es": s["es"], "name_en": s["en"]})
    tracks_p.write_text(json.dumps(tracks, ensure_ascii=False, indent=2) + ("\n" if tracks_raw.endswith("\n") else ""), encoding="utf-8")
    glos_p.write_text(json.dumps(glos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"integradas {len(skills)} skills: +{nq} preguntas, +{nl} lecciones, +{nt} términos")


main()
