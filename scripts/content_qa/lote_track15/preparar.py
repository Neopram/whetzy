"""Prepara los paquetes de fragmentos de track15 (37.6 nivel A) y las vecinas del banco.

    python preparar.py DESTINO

Fuentes (todas leídas en esta sesión, ver content/sources/index.json):
  tldr-pages (CC BY 4.0, reusar), exercism-bash (MIT, reusar),
  gnu-bash-manual (GFDL 1.3, cita) y the-linux-command-line (CC BY-NC-ND, cita).
Salida por skill: DESTINO/<skill>/fragmentos.json y DESTINO/<skill>/vecinas.json.
"""
from __future__ import annotations

import html
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
CORPUS = REPO / "corpus"
DL = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/claude-0/-home-user-whetzy/77636fdc-5215-5874-9878-bd70160df415/scratchpad/dl")
MAX_PALABRAS = 2200

TLCL_LINEAS = {  # (inicio, fin) sobre tlcl.txt, 1-based
    "links": (1841, 1960),
    "setuid": (5190, 5262),
    "storage": (8873, 9010),
    "packages": (8437, 8560),
}
BASH_SLICES = {  # recortes de secciones enormes
    "Redirections": (r"Here Documents", r"Duplicating File Descriptors"),
    "Bourne-Shell-Builtins": (r"\btrap\b", r"\bumask\b"),
}


def recorta(texto: str, tope: int = MAX_PALABRAS) -> str:
    pal = texto.split()
    if len(pal) <= tope:
        return texto.strip()
    cortado = " ".join(pal[:tope])
    return cortado + " […]"


def frag_tldr(ref: str) -> dict | None:
    plat, page = ref.split("/")
    f = CORPUS / "tldr-pages/raw/pages" / plat / f"{page}.md"
    if not f.exists():
        alt = CORPUS / "tldr-pages/raw/pages/common" / f"{page}.md"
        if alt.exists():
            f, plat = alt, "common"
        else:
            return None
    return {"fid": f"tldr:{plat}/{page}", "fuente": "tldr-pages", "mark": "reusar",
            "url": f"https://github.com/tldr-pages/tldr/blob/main/pages/{plat}/{page}.md",
            "titulo": page, "texto": recorta(f.read_text(encoding="utf-8"))}


def frag_exercism(c: str) -> dict | None:
    d = CORPUS / "exercism-bash/raw/concepts" / c
    if not d.exists():
        return None
    partes = []
    for n in ("introduction.md", "about.md"):
        if (d / n).exists():
            partes.append((d / n).read_text(encoding="utf-8"))
    return {"fid": f"exercism:{c}", "fuente": "exercism-bash", "mark": "reusar",
            "url": f"https://github.com/exercism/bash/blob/main/concepts/{c}/about.md",
            "titulo": c, "texto": recorta("\n\n".join(partes))}


_BASH: dict[str, str] | None = None


def bash_secciones() -> dict[str, str]:
    global _BASH
    if _BASH is not None:
        return _BASH
    t = (DL / "bash.html").read_text(encoding="utf-8", errors="ignore")
    marcas = [(m.start(), re.sub(r"-\d+$", "", m.group(1)))
              for m in re.finditer(r'<h\d[^>]*class="[a-z]*(?:chapter|section|subsection|subsubsection)"[^>]*id="([^"]+)"', t)]
    out: dict[str, str] = {}
    for i, (ini, nom) in enumerate(marcas):
        fin = marcas[i + 1][0] if i + 1 < len(marcas) else len(t)
        bruto = t[ini:fin]
        bruto = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", bruto, flags=re.DOTALL)
        txt = html.unescape(re.sub(r"<[^>]+>", "", bruto))
        out[nom] = re.sub(r"[ \t]+\n", "\n", re.sub(r"\n{3,}", "\n\n", txt)).strip()
    _BASH = out
    return out


def frag_bash(nom: str) -> dict | None:
    s = bash_secciones()
    nom = {"Lists": "Lists-of-Commands"}.get(nom, nom)
    if nom not in s:
        return None
    txt = s[nom]
    if nom in BASH_SLICES:
        a, b = BASH_SLICES[nom]
        ma = re.search(a, txt)
        mb = re.search(b, txt[ma.end():]) if ma else None
        if ma:
            txt = txt[ma.start(): ma.end() + (mb.start() if mb else len(txt))]
    return {"fid": f"bashman:{nom}", "fuente": "gnu-bash-manual", "mark": "cita",
            "url": f"https://www.gnu.org/software/bash/manual/bash.html#{nom}",
            "titulo": nom.replace("_002d", "-").replace("-", " "), "texto": recorta(txt)}


def frag_tlcl(clave: str) -> dict | None:
    if clave not in TLCL_LINEAS:
        return None
    a, b = TLCL_LINEAS[clave]
    lineas = (DL / "tlcl.txt").read_text(encoding="utf-8", errors="ignore").splitlines()[a - 1:b]
    txt = re.sub(r"-\n(?=[a-z])", "", "\n".join(lineas))
    return {"fid": f"tlcl:{clave}", "fuente": "the-linux-command-line", "mark": "cita",
            "url": "https://linuxcommand.org/tlcl.php", "titulo": f"TLCL — {clave}", "texto": recorta(txt)}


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
    for s in cfg["skills"]:
        fr, faltan = [], []
        for ref in s["tldr"]:
            (fr.append(x) if (x := frag_tldr(ref)) else faltan.append("tldr:" + ref))
        for c in s["exercism"]:
            (fr.append(x) if (x := frag_exercism(c)) else faltan.append("exercism:" + c))
        for n in s["bash"]:
            (fr.append(x) if (x := frag_bash(n)) else faltan.append("bash:" + n))
        for k in s["tlcl"]:
            (fr.append(x) if (x := frag_tlcl(k)) else faltan.append("tlcl:" + k))
        d = dest / s["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "fragmentos.json").write_text(json.dumps(fr, ensure_ascii=False, indent=1), encoding="utf-8")
        # vecinas: las más parecidas de TODO el banco a lo que cubren los fragmentos y al nombre de la skill
        consulta = s["en"] + " " + " ".join(f["titulo"] for f in fr) + " " + " ".join(f["texto"][:300] for f in fr[:6])
        vec = [{"id": q["id"], "skill": q["skill_id"], "sim": round(sc, 3), "q": q["question_en"][:220],
                "opts": (q.get("options_en") or [q.get("correct_answer_en")])[:4]} for sc, q in tf.vecinas(consulta, 60)]
        (d / "vecinas.json").write_text(json.dumps(vec, ensure_ascii=False, indent=1), encoding="utf-8")
        pal = sum(len(f["texto"].split()) for f in fr)
        print(s["id"], f"{len(fr)} fragmentos, {pal} palabras", ("FALTAN " + ",".join(faltan)) if faltan else "", f"| vecina máx {vec[0]['sim'] if vec else 0}")


main()
