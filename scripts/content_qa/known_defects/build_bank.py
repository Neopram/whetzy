"""Construye el banco de defectos conocidos (ADR-85, lotes 3 y 4, 2026-10-30/31).

Se ejecutó UNA vez, en el contenedor de la sesión coordinadora, contra:
  * los journals de Workflow (`<sesion>/subagents/workflows/wf_*/journal.jsonl`),
  * los ficheros de ids y veredictos del scratchpad de esa sesión,
  * el historial de git de la rama claude/youthful-allen-i8k7zb-track44.
Ninguna de esas tres fuentes viaja con el repo, por eso se guarda aquí el resultado.
No se ejecuta en CI. Se conserva para poder auditar cómo se construyó.

Reglas de saneado:
  * se quita todo texto copiado de la documentación oficial (`quote`) y los ficheros de
    fragmentos: ADR-46 deja el corpus fuera del repo;
  * se conservan los ids de fragmento (`fragment_id`), que no llevan texto;
  * no se guarda ningún identificador de modelo.
"""

from __future__ import annotations

import glob
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

SESSION = Path(sys.argv[1])  # carpeta de la sesión (journals bajo subagents/workflows)
SCRATCH = Path(sys.argv[2])  # scratchpad con relleno_ids*.json, c4/, c09/, v7_375/
WT = Path(sys.argv[3])  # worktree con el historial de git
OUT = Path(sys.argv[4])  # carpeta de salida (este directorio)

STRIP = {"quote", "fragment", "fragment_text", "fragment_ids"}


def clean(obj):
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items() if k not in STRIP}
    if isinstance(obj, list):
        return [clean(x) for x in obj]
    return obj


def sev_count(defects):
    c = {"blocker": 0, "major": 0, "minor": 0}
    for d in defects or []:
        c[d.get("severity", "minor")] = c.get(d.get("severity", "minor"), 0) + 1
    return c


# --- 1. Borradores del escritor + defectos del revisor (journals) ---------------------
pairs = []
for jf in sorted(glob.glob(str(SESSION / "subagents/workflows/wf_*/journal.jsonl"))):
    wf = Path(jf).parent.name
    rows = [
        json.loads(line)
        for line in Path(jf).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    label = {r["key"]: r.get("label", "") for r in rows if r["type"] == "started"}
    results = {
        label.get(r["key"], ""): r.get("result") for r in rows if r["type"] == "result"
    }
    for lab, res in results.items():
        m = re.match(r"(escribir|reescribir):(.+)", lab)
        if not m or not isinstance(res, dict):
            continue
        qs = res.get("questions") or res.get("items") or []
        qs = [
            q for q in qs if isinstance(q, dict) and q.get("id") and q.get("options_es")
        ]
        if not qs:
            continue
        rev = results.get("revisar:" + m.group(2))
        by_id = {}
        if isinstance(rev, dict):
            if isinstance(rev.get("items"), list):
                by_id = {
                    i["id"]: i.get("defects", [])
                    for i in rev["items"]
                    if isinstance(i, dict) and "id" in i
                }
            elif len(qs) == 1 and isinstance(rev.get("defects"), list):
                by_id = {qs[0]["id"]: rev["defects"]}
        for q in qs:
            if q["id"] not in by_id:
                continue  # sin veredicto atribuible a esta pregunta
            d = by_id[q["id"]]
            pairs.append(
                {
                    "wf": wf,
                    "paso": m.group(1),
                    "unidad": m.group(2),
                    "id": q["id"],
                    "borrador": clean(q),
                    "defectos": d,
                    "cuenta": sev_count(d),
                }
            )

(OUT / "borradores_revisados.json").write_text(
    json.dumps(pairs, ensure_ascii=False, indent=0), encoding="utf-8"
)

# --- 2. Etiquetas del revisor sin borrador recuperable ---------------------------------
labels = {}
for f in sorted(glob.glob(str(SCRATCH / "c4/res4*.json"))):
    data = json.loads(Path(f).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        continue
    for item in data:
        for r in item.get("review", []) or []:
            if isinstance(r, dict) and "id" in r:
                labels.setdefault(r["id"], []).append(
                    {"fichero": Path(f).name, "defectos": r.get("defects", [])}
                )
(OUT / "etiquetas_revisor.json").write_text(
    json.dumps(labels, ensure_ascii=False, indent=0), encoding="utf-8"
)

# --- 3. Versión «antes» de lo reescrito (historial de git) -----------------------------
LISTAS = {  # fichero de ids -> commit cuyo PADRE contiene la versión defectuosa
    "relleno_ids.json": "03c7d4d6",
    "relleno_ids2.json": "a160dceb",
    "relleno_ids4.json": "cbd71109",
    "relleno_ids5.json": "74231abf",
    "relleno_ids6.json": "bfbb3646",
    "relleno_ids7.json": "cb11e17b",
    "relleno_ids8.json": "ca500cea",
}


def git(*a):
    return subprocess.run(
        ["git", "-C", str(WT), *a], capture_output=True, text=True, check=True
    ).stdout


def ids_of(p):
    d = json.loads(Path(p).read_text(encoding="utf-8"))
    if isinstance(d, dict):
        return (
            [i for v in d.values() for i in (v if isinstance(v, list) else [v])]
            if all(isinstance(v, list) for v in d.values())
            else list(d)
        )
    return list(d)


def questions_at(rev):
    out = {}
    for path in git("ls-tree", "-r", "--name-only", rev, "content/questions").split():
        if not re.search(r"/track4[3-6]_", path) or "reservadas" in path:
            continue
        try:
            data = json.loads(git("show", f"{rev}:{path}"))
        except subprocess.CalledProcessError:
            continue
        for q in data if isinstance(data, list) else data.get("questions", []):
            out[q["id"]] = (path, q)
    return out


antes, faltan = {}, defaultdict(list)
for fichero, commit in LISTAS.items():
    ids = ids_of(SCRATCH / fichero)
    snap = questions_at(commit + "^")
    for i in ids:
        if i in snap:
            antes[i] = {
                "familia": fichero,
                "commit_padre": commit + "^",
                "pregunta": clean(snap[i][1]),
            }
        else:
            faltan[fichero].append(i)
tw = json.loads((SCRATCH / "c4/juez/target.json").read_text(encoding="utf-8"))
snap = questions_at("0208c0ab^")
for i in tw:
    if i in snap and i not in antes:
        antes[i] = {
            "familia": "gemelas (target.json)",
            "commit_padre": "0208c0ab^",
            "pregunta": clean(snap[i][1]),
        }
(OUT / "antes_de_reescribir.json").write_text(
    json.dumps(antes, ensure_ascii=False, indent=0), encoding="utf-8"
)

# --- 4. Gemelas ------------------------------------------------------------------------
(OUT / "gemelas_certificaciones.json").write_text(
    json.dumps(tw, ensure_ascii=False, indent=0), encoding="utf-8"
)
(OUT / "gemelas_pcep_candidatas.json").write_text(
    (SCRATCH / "v7_375/twins_top.json").read_text(encoding="utf-8"), encoding="utf-8"
)
(OUT / "gemelas_pcep_ids.json").write_text(
    (SCRATCH / "c09/twins1.json").read_text(encoding="utf-8"), encoding="utf-8"
)
rech = json.loads((SCRATCH / "c09/out.json").read_text(encoding="utf-8"))
(OUT / "pcep_rechazadas.json").write_text(
    json.dumps(clean(rech), ensure_ascii=False, indent=0), encoding="utf-8"
)

resumen = {
    "borradores_con_veredicto": len(pairs),
    "con_blocker_o_major": sum(
        1 for p in pairs if p["cuenta"]["blocker"] or p["cuenta"]["major"]
    ),
    "ids_con_etiqueta_de_revisor": len(labels),
    "ids_con_version_antes": len(antes),
    "ids_sin_version_antes": {k: len(v) for k, v in faltan.items()},
}
(OUT / "resumen.json").write_text(
    json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(resumen, ensure_ascii=False, indent=2))
