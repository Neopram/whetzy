"""Prepara los paquetes de fragmentos de track19 (37.6 nivel B) y las vecinas del banco.

    python preparar.py DESTINO [DIR_DESCARGAS]

Fuentes (índice en content/sources/index.json): terraform-docs (cita, páginas de developer.hashicorp.com
leídas con curl y extraídas a DIR_DESCARGAS/tf), github-actions-docs (CC BY 4.0, reusar; clon de github/docs
en DIR_DESCARGAS/github-docs) y kubernetes-website (CC BY 4.0, reusar; DIR_DESCARGAS/k8s-website).
Salida por skill: DESTINO/<skill>/fragmentos.json y, para las skills nuevas, vecinas.json.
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
DL = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/claude-0/-home-user-whetzy/77636fdc-5215-5874-9878-bd70160df415/scratchpad/t19")
MAX_PALABRAS = 2200


def recorta(texto: str, tope: int = MAX_PALABRAS) -> str:
    pal = texto.split()
    return texto.strip() if len(pal) <= tope else " ".join(pal[:tope]) + " […]"


def limpia_md(t: str) -> str:
    """Quita el front matter y las etiquetas Liquid de GitHub Docs; deja el texto."""
    t = re.sub(r"\A---\n.*?\n---\n", "", t, flags=re.DOTALL)
    for _ in range(3):  # {% data reusables.a.b %} -> contenido de data/reusables/a/b.md (hasta 3 niveles)
        def _reu(m: re.Match) -> str:
            f = DL / "github-docs" / "data" / "reusables" / (m.group(1).replace(".", "/") + ".md")
            return re.sub(r"\A---\n.*?\n---\n", "", f.read_text(encoding="utf-8"), flags=re.DOTALL) if f.exists() else ""
        t = re.sub(r"\{%-?\s*data reusables\.([\w\.\-]+)\s*-?%\}", _reu, t)
    reemplazos = {
        r"\{%-?\s*data variables\.product\.prodname_actions\s*-?%\}": "GitHub Actions",
        r"\{%-?\s*data variables\.product\.prodname_dotcom\s*-?%\}": "GitHub",
        r"\{%-?\s*data variables\.product\.github\s*-?%\}": "GitHub",
        r"\{%-?\s*data variables\.product\.prodname_ghe_cloud\s*-?%\}": "GitHub Enterprise Cloud",
        r"\{%-?\s*data variables\.product\.prodname_registry\s*-?%\}": "GitHub Packages",
        r"\{%-?\s*data variables\.product\.prodname_container_registry\s*-?%\}": "Container registry",
        r"\{%-?\s*data variables\.product\.prodname_marketplace\s*-?%\}": "GitHub Marketplace",
    }
    for pat, new in reemplazos.items():
        t = re.sub(pat, new, t)
    t = re.sub(r"\{%-?\s*data [^%]*?%\}", "", t)
    t = re.sub(r"\{%-?[^%]*?-?%\}", "", t)
    t = re.sub(r"\{\{[^}]*\}\}", "", t)
    t = re.sub(r"\[AUTOTITLE\]\([^)]*\)", "the related article", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def frag_tf(page: str) -> dict | None:
    f = DL / "tf" / f"{page.replace('/', '__')}.txt"
    if not f.exists():
        return None
    return {"fid": f"tf:{page}", "fuente": "terraform-docs", "mark": "cita",
            "url": f"https://developer.hashicorp.com/terraform/{page}", "titulo": page.split("/")[-1],
            "texto": recorta(f.read_text(encoding="utf-8"))}


def frag_gh(rel: str) -> dict | None:
    f = DL / "github-docs" / rel
    if not f.exists():
        return None
    url = "https://docs.github.com/en/" + rel.removeprefix("content/").removesuffix(".md")
    return {"fid": "gh:" + rel.removeprefix("content/").removesuffix(".md"), "fuente": "github-actions-docs", "mark": "reusar",
            "url": url, "titulo": rel.rsplit("/", 1)[-1].removesuffix(".md"),
            "texto": recorta(limpia_md(f.read_text(encoding="utf-8")))}


def frag_k8s(rel: str) -> dict | None:
    f = DL / "k8s-website" / rel
    if not f.exists():
        return None
    url = "https://kubernetes.io/docs/" + rel.removeprefix("content/en/docs/").removesuffix(".md") + "/"
    return {"fid": "k8s:" + rel.removeprefix("content/en/docs/").removesuffix(".md"), "fuente": "kubernetes-website", "mark": "reusar",
            "url": url, "titulo": rel.rsplit("/", 1)[-1].removesuffix(".md"),
            "texto": recorta(limpia_md(f.read_text(encoding="utf-8")))}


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
    for grupo, con_vecinas in (("nuevas", True), ("terminos_existentes", False)):
        for s in cfg[grupo]:
            fr, faltan = [], []
            for p in s["tf"]:
                (fr.append(x) if (x := frag_tf(p)) else faltan.append("tf:" + p))
            for p in s["gh"]:
                (fr.append(x) if (x := frag_gh(p)) else faltan.append("gh:" + p))
            for p in s["k8s"]:
                (fr.append(x) if (x := frag_k8s(p)) else faltan.append("k8s:" + p))
            d = dest / s["id"]
            d.mkdir(parents=True, exist_ok=True)
            (d / "fragmentos.json").write_text(json.dumps(fr, ensure_ascii=False, indent=1), encoding="utf-8")
            extra = ""
            if con_vecinas:
                consulta = s["en"] + " " + " ".join(f["titulo"] for f in fr) + " " + " ".join(f["texto"][:300] for f in fr[:6])
                vec = [{"id": q["id"], "skill": q["skill_id"], "sim": round(sc, 3), "q": q["question_en"][:220],
                        "opts": (q.get("options_en") or [q.get("correct_answer_en")])[:4]} for sc, q in tf.vecinas(consulta, 60)]
                (d / "vecinas.json").write_text(json.dumps(vec, ensure_ascii=False, indent=1), encoding="utf-8")
                extra = f"| vecina máx {vec[0]['sim'] if vec else 0}"
            pal = sum(len(f["texto"].split()) for f in fr)
            print(s["id"], f"{len(fr)} fragmentos, {pal} palabras", ("FALTAN " + ",".join(faltan)) if faltan else "", extra)


main()
