"""Prepara los paquetes de fragmentos de track06 (37.6 nivel C) y las vecinas del banco.

    python preparar.py DESTINO [CLON_SKLEARN]

Fuente: scikit-learn-docs (BSD 3-Clause, `reusar`; COPYING del clon comprobado). Los fragmentos salen de
doc/modules/<fichero>.rst por rango de líneas (skills.json), con los roles de Sphinx reducidos a texto.
Salida por skill: DESTINO/<skill>/fragmentos.json y vecinas.json.
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
SK = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/claude-0/-home-user-whetzy/77636fdc-5215-5874-9878-bd70160df415/scratchpad/t06/sk")
MAX_PALABRAS = 2600


def limpia_rst(t: str) -> str:
    t = re.sub(r":(?:\w+:)+`~?([^`]+)`", lambda m: m.group(1).split(".")[-1].split("<")[0].strip(), t)
    out = []
    for ln in t.splitlines():
        if re.match(r"^\.\. (?:_[\w\-]+:|currentmodule|image|figure|rubric|topic|versionadded|versionchanged|include|dropdown|table)", ln):
            continue
        if re.match(r"^\s+:(?:target|scale|align|width|height|class|name|alt|caption|doc):", ln):
            continue
        out.append(re.sub(r"^\.\. (?:code-block|doctest|prompt|note|warning|math)::.*$", "", ln))
    return "\n".join(out)


def recorta(texto: str, tope: int = MAX_PALABRAS) -> str:
    pal = texto.split()
    return texto.strip() if len(pal) <= tope else " ".join(pal[:tope]) + " […]"


def frag_sk(spec: dict) -> dict | None:
    f = SK / "doc/modules" / (spec["file"] + ".rst")
    if not f.exists():
        return None
    lines = f.read_text(encoding="utf-8").splitlines()
    texto = recorta(limpia_rst("\n".join(lines[spec["from"] - 1:spec["to"]])))
    return {"fid": f"sk:{spec['file']}:{spec['from']}-{spec['to']}", "fuente": "scikit-learn-docs", "mark": "reusar",
            "url": f"https://scikit-learn.org/stable/modules/{spec['file']}.html", "titulo": spec["title"], "texto": texto}


# ---- vecinas TF-IDF sobre todo el banco --------------------------------------------------
def tokens(t: str) -> list[str]:
    return re.findall(r"[a-záéíóúñü0-9_\-\.]{2,}", t.lower())


def cargar_banco() -> list[dict]:
    qs = []
    for f in sorted((REPO / "content/questions").rglob("*.json")):
        if "_quarantine" in f.parts:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            d = None
        if d is None:
            continue
        for q in d if isinstance(d, list) else d.get("questions", []):
            if isinstance(q, dict) and q.get("question_en"):
                qs.append(q)
    return qs


def texto_q(q: dict) -> str:
    o = q.get("options_en") or []
    return f"{q['question_en']} {' '.join(o)} {q.get('correct_answer_en') or ''}"


class Tfidf:
    def __init__(self, qs: list[dict]):
        self.qs = qs
        docs = [Counter(tokens(texto_q(q))) for q in qs]
        df: Counter = Counter()
        for d in docs:
            df.update(d.keys())
        n = len(docs)
        self.idf = {w: math.log((1 + n) / (1 + c)) + 1 for w, c in df.items()}
        self.vec = [self._v(d) for d in docs]

    def _v(self, d: Counter) -> dict[str, float]:
        v = {w: (1 + math.log(c)) * self.idf.get(w, 1.0) for w, c in d.items()}
        nrm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {w: x / nrm for w, x in v.items()}

    def vecinas(self, texto: str, k: int) -> list[tuple[float, dict]]:
        v = self._v(Counter(tokens(texto)))
        sc = []
        for i, u in enumerate(self.vec):
            s = sum(x * u.get(w, 0.0) for w, x in v.items())
            if s > 0:
                sc.append((s, i))
        sc.sort(reverse=True)
        return [(s, self.qs[i]) for s, i in sc[:k]]


def main() -> None:
    dest = Path(sys.argv[1])
    cfg = json.loads((HERE / "skills.json").read_text(encoding="utf-8"))
    banco = cargar_banco()
    tf = Tfidf(banco)
    print(f"banco: {len(banco)} preguntas")
    for s in cfg["nuevas"]:
        fr, faltan = [], []
        for spec in s["fragmentos"]:
            (fr.append(x) if (x := frag_sk(spec)) else faltan.append(spec["file"]))
        d = dest / s["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "fragmentos.json").write_text(json.dumps(fr, ensure_ascii=False, indent=1), encoding="utf-8")
        consulta = s["en"] + " " + " ".join(f["titulo"] for f in fr) + " " + " ".join(f["texto"][:300] for f in fr[:6])
        vec = [{"id": q["id"], "skill": q["skill_id"], "sim": round(sc, 3), "q": q["question_en"][:220],
                "opts": (q.get("options_en") or [q.get("correct_answer_en")])[:4]} for sc, q in tf.vecinas(consulta, 60)]
        (d / "vecinas.json").write_text(json.dumps(vec, ensure_ascii=False, indent=1), encoding="utf-8")
        pal = sum(len(f["texto"].split()) for f in fr)
        print(s["id"], f"{len(fr)} fragmentos, {pal} palabras", ("FALTAN " + ",".join(faltan)) if faltan else "", f"| vecina máx {vec[0]['sim'] if vec else 0}")


main()
