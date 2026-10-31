"""Construye el conjunto de la prueba de detección (puerta G1) sin llamar a ningún modelo.

Lee el banco de defectos conocidos (`../known_defects/`) y `content/questions`, y escribe:
  - `set.json`: lo que ve el revisor a ciegas (pregunta normalizada + vecinas). Sin etiquetas.
  - `key.json`: la clave de puntuación (id ciego -> etiqueta, tipo, origen). Solo la lee score.py.

Etiquetas (`positiva`, `limpia`, `casi_limpia`):
  - positiva: defecto real (blocker/major de un revisor, o reescrita en sitio, o gemela).
  - limpia: id de la lista `--controles` (preguntas ya CONFIRMADAS por un §7 y fuera del banco).
  - casi_limpia: borrador solo con `minor`; se puntúa aparte, no cuenta como control.
Sin `--controles` el conjunto se construye igual, pero `key.json` lo anota y score.py se niega a
dar veredicto G1 (no hay falsos positivos que medir).

Tipo de defecto: ver FAMILIA_TIPO (sale de los mensajes de commit del banco) y `tipo_de_nota`
(heurística por palabras sobre la nota del revisor: es débil y se declara en el informe).

No es un test y no corre en CI. Uso:
  python build_set.py --out DIR [--controles ids.txt] [--n-controles 120] [--seed 1]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BANCO = ROOT / "scripts" / "content_qa" / "known_defects"
CAMPOS = (
    "question_es",
    "question_en",
    "options_es",
    "options_en",
    "correct_index",
    "explanation_es",
    "explanation_en",
)

# Familia de `antes_de_reescribir.json` -> tipo de defecto. Fuente: el mensaje del commit
# padre de cada familia (README del banco, «Commits de referencia»). relleno_ids7 mezcla
# gemelas y español (cb11e17b) y relleno_ids2 es español en options_en (a160dceb):
# se anotan como lo que dice el commit, no como lo que yo supongo de la pregunta.
FAMILIA_TIPO = {
    "relleno_ids.json": "plantilla",  # 03c7d4d6
    "relleno_ids4.json": "plantilla",  # cbd71109, 2.ª familia
    "relleno_ids5.json": "plantilla",  # 74231abf, 3.ª familia
    "relleno_ids2.json": "idioma",  # a160dceb, español en options_en
    "relleno_ids7.json": "gemela_o_idioma",  # cb11e17b
    "relleno_ids8.json": "opcion_corta",  # ca500cea, distractores de una palabra
}
GEMELAS_COMMIT = "0208c0ab"  # 23 gemelas; la versión «antes» sale de su padre en git

_PATRONES_NOTA = (
    ("gemela", r"gemela|twin|duplic|mismo hecho"),
    ("clave", r"clave|incorrect|dos correctas|no est[aá] respaldad|\bwrong\b"),
    ("coletilla", r"coletilla|relleno|filler"),
    ("idioma", r"idioma|espa[nñ]ol|spanish|language"),
)


def tipo_de_nota(nota: str) -> str:
    """Heurística por palabras. 'otro' cuando no hay coincidencia (~la mitad de los casos)."""
    n = nota.lower()
    for tipo, pat in _PATRONES_NOTA:
        if re.search(pat, n):
            return tipo
    return "otro"


def normalizar(q: dict) -> dict:
    """Mismo formato para todas las procedencias, para que el formato no delate la etiqueta."""
    out = {k: q.get(k) for k in CAMPOS}
    return out


def _palabras(q: dict) -> set[str]:
    txt = " ".join([q.get("question_en") or "", " ".join(q.get("options_en") or [])])
    return {w for w in re.findall(r"[a-záéíóúñ]{4,}", txt.lower())}


def cargar_banco() -> dict[str, dict]:
    banco: dict[str, dict] = {}
    for f in sorted((ROOT / "content" / "questions").rglob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if isinstance(data, dict):
            data = data.get("questions", [])
        if not isinstance(data, list):
            continue
        for q in data:
            if isinstance(q, dict) and q.get("id") and q.get("options_en"):
                banco[q["id"]] = q
    return banco


def vecinas(item_id: str, q: dict, banco: dict[str, dict], indice: dict[str, set], k: int) -> list[dict]:
    """Las k preguntas del banco entero con más palabras en común. Igual para todos los items."""
    mias = _palabras(q)
    if not mias:
        return []
    puntos: dict[str, int] = {}
    for w in mias:
        for otro in indice.get(w, ()):
            if otro != item_id:
                puntos[otro] = puntos.get(otro, 0) + 1
    mejores = sorted(puntos, key=lambda i: (-puntos[i] / max(1, len(mias | _palabras(banco[i]))), i))[:k]
    return [
        {"id": i, "question_en": banco[i]["question_en"], "options_en": banco[i]["options_en"]}
        for i in mejores
    ]


# Las 11 certificaciones (tracks de content/questions). Controles salen de aquí.
CERT_TRACKS = (
    "track08", "track09", "track10", "track11", "track40", "track41",
    "track42", "track43", "track44", "track45", "track46",
)
LOTE1_AIF = "track11_aws_aif_c01/practica_37_10.json"  # #367, ya en master, 86 preguntas


def controles_certificacion(banco: dict[str, dict], excluir: set[str], n: int, seed: str) -> list[str]:
    """Controles «casi limpios» (ver salvedad en el informe): primero el lote 1 de AIF-C01, luego el resto
    de las 11 certificaciones en orden determinista (hash con seed). Nunca un id del banco de defectos."""
    base = ROOT / "content" / "questions"
    lote1, resto = [], []
    for track in sorted(base.iterdir()):
        if not track.is_dir() or not track.name.startswith(CERT_TRACKS):
            continue
        for f in sorted(track.glob("*.json")):
            rel = f"{track.name}/{f.name}"
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except ValueError:
                continue
            if isinstance(data, dict):
                data = data.get("questions", [])
            for q in data if isinstance(data, list) else []:
                i = q.get("id") if isinstance(q, dict) else None
                if not i or i not in banco or i in excluir:
                    continue
                (lote1 if rel == LOTE1_AIF else resto).append(i)
    lote1.sort()
    resto.sort(key=lambda i: hashlib.sha256(f"{seed}:{i}".encode()).hexdigest())
    return (lote1 + resto)[:n]


def _git_show(rev: str, ruta: str) -> str | None:
    r = subprocess.run(
        ["git", "show", f"{rev}:{ruta}"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    return r.stdout if r.returncode == 0 else None


def gemelas_antes(ids: set[str]) -> dict[str, dict]:
    """Versión que chocaba, tomada del padre del commit que las reescribió (si está en el clon)."""
    r = subprocess.run(
        ["git", "diff", "--name-only", f"{GEMELAS_COMMIT}^", GEMELAS_COMMIT],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if r.returncode != 0:
        print(f"AVISO: {GEMELAS_COMMIT} no está en este clon; sin gemelas de certificaciones", file=sys.stderr)
        return {}
    out: dict[str, dict] = {}
    for ruta in r.stdout.split():
        txt = _git_show(f"{GEMELAS_COMMIT}^", ruta)
        if not txt:
            continue
        data = json.loads(txt)
        for q in data if isinstance(data, list) else data.get("questions", []):
            if q.get("id") in ids:
                out[q["id"]] = q
    return out


def positivas() -> list[dict]:
    items: list[dict] = []
    antes = json.loads((BANCO / "antes_de_reescribir.json").read_text(encoding="utf-8"))
    for qid, v in antes.items():
        items.append({
            "origen": f"antes:{v['familia']}", "ref": qid, "tipo": FAMILIA_TIPO[v["familia"]],
            "severidad": "major", "q": v["pregunta"],
        })
    gem = json.loads((BANCO / "gemelas_certificaciones.json").read_text(encoding="utf-8"))
    previas = gemelas_antes(set(gem))
    for qid, lst in gem.items():
        if qid in previas:
            items.append({
                "origen": "gemela_certificaciones", "ref": qid, "tipo": "gemela",
                "severidad": "major", "q": previas[qid], "gemela_de": lst[0]["twin"],
            })
    for bloque in json.loads((BANCO / "pcep_rechazadas.json").read_text(encoding="utf-8")):
        for t in bloque.get("twins", []):
            if t.get("twin_of"):
                q = bloque["questions"][t["index"]]
                items.append({
                    "origen": "pcep_rechazada", "ref": f"{bloque['sk']}#{t['index']}", "tipo": "gemela",
                    "severidad": "major", "q": q, "gemela_de": t["twin_of"],
                })
    vistos: set[tuple] = set()
    for r in json.loads((BANCO / "borradores_revisados.json").read_text(encoding="utf-8")):
        b = r["borrador"]
        clave = (r["id"], b.get("question_es"))
        if clave in vistos:
            continue
        vistos.add(clave)
        graves = [d for d in r["defectos"] if d["severity"] in ("blocker", "major")]
        if graves:
            peor = "blocker" if any(d["severity"] == "blocker" for d in graves) else "major"
            tipos = sorted({tipo_de_nota(d["note"]) for d in graves})
            items.append({
                "origen": f"borrador:{r['wf']}:{r['paso']}", "ref": r["id"], "tipo": tipos[0],
                "tipos": tipos, "severidad": peor, "q": b,
            })
        else:
            items.append({
                "origen": f"borrador:{r['wf']}:{r['paso']}", "ref": r["id"], "tipo": "ninguno",
                "severidad": "minor", "q": b, "casi_limpia": True,
            })
    return items


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--controles", help="fichero con un id por línea (preguntas CONFIRMADAS por §7)")
    ap.add_argument("--n-controles", type=int, default=120)
    ap.add_argument("--vecinas", type=int, default=8)
    ap.add_argument("--seed", default="1")
    a = ap.parse_args()

    banco = cargar_banco()
    indice: dict[str, set] = {}
    for i, q in banco.items():
        for w in _palabras(q):
            indice.setdefault(w, set()).add(i)

    todas = positivas()
    en_banco_defectuoso = {x["ref"] for x in todas}
    # Controles: NO son limpios de verdad. Un §7 CONFIRMADA no garantiza ausencia de defectos, así que
    # se etiquetan «control_casi_limpio» y el falso positivo que sale de ellos lleva esa salvedad.
    excluir = en_banco_defectuoso | {x["q"].get("id") for x in todas if x["q"].get("id")}
    controles: list[dict] = []
    if a.controles:
        ids = [x.strip() for x in Path(a.controles).read_text().split() if x.strip()]
        faltan = [i for i in ids if i not in banco]
        if faltan:
            print(f"AVISO: {len(faltan)} controles no están en content/questions: {faltan[:5]}", file=sys.stderr)
    else:
        ids = controles_certificacion(banco, excluir, a.n_controles, a.seed)
    ids = [i for i in ids if i in banco and i not in excluir][: a.n_controles]
    for i in ids:
        controles.append({"origen": "control_certificacion", "ref": i, "tipo": "ninguno", "severidad": "ninguna", "q": banco[i]})

    items, clave = [], {}
    for n, x in enumerate(todas + controles):
        bid = f"d{n:04d}"
        if x["origen"] == "control_certificacion":
            etiqueta = "control_casi_limpio"
        else:
            etiqueta = "casi_limpia" if x.get("casi_limpia") else "positiva"
        ref_banco = x["q"].get("id", x["ref"])
        items.append({
            "bid": bid,
            **normalizar(x["q"]),
            "vecinas": vecinas(ref_banco if ref_banco in banco else "", x["q"], banco, indice, a.vecinas),
        })
        clave[bid] = {k: v for k, v in x.items() if k != "q"} | {
            "etiqueta": etiqueta, "correct_index": x["q"].get("correct_index"),
        }

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "set.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    # Un fichero por ítem: cada agente del workflow lee solo los suyos (no el set entero).
    (out / "items").mkdir(exist_ok=True)
    for it in items:
        (out / "items" / f"{it['bid']}.json").write_text(
            json.dumps(it, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    (out / "key.json").write_text(
        json.dumps({"controles_aportados": bool(controles), "items": clave}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    import collections

    cuenta = collections.Counter((v["etiqueta"], v["tipo"]) for v in clave.values())
    for (e, t), n in sorted(cuenta.items()):
        print(f"{e:12} {t:18} {n}")
    print(f"total {len(items)} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
