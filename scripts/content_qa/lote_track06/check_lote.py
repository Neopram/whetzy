"""Comprobación a máquina de un candidato de skill de track06 (37.6 nivel C: IA/ML con Python stdlib).

    python check_lote.py CANDIDATO.json FRAGMENTOS.json

Imprime un problema por línea y «OK» si no hay ninguno; sale con 1 si hay problemas. Forma de la skill:
10 preguntas = 4 mcq + 1 true_false + 1 fill_blank + 1 code_output + 3 fill_blank_exec, una lección ejecutable y
un término. Comprueba: ids, tipos, 4 opciones ES/EN, la correcta ni única más corta ni única más larga (ES y EN),
cita literal de la fuente `reusar` (scikit-learn, BSD-3), los ejecutables (bloque ```python con UN `___`, módulos
solo de la stdlib y fuera de los bloqueados por el sandbox de Pyodide, la solución `fill` da la salida
publicada en ES y EN con `python3 -I`, el hueco vacío NO la da), el code_output (`check.script` imprime la
opción correcta) y la lección (150–300 palabras ES/EN; example_code se ejecuta y da example_output).
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TIPOS = {"mcq", "true_false", "fill_blank", "code_output", "fill_blank_exec"}
MEZCLA = {"mcq": 4, "true_false": 1, "fill_blank": 1, "code_output": 1, "fill_blank_exec": 3}
BLOQUEADOS = {"os", "subprocess", "socket", "multiprocessing", "threading", "unittest", "doctest", "pathlib", "glob",
              "tempfile", "sys", "shutil", "asyncio", "sqlite3", "ctypes", "urllib", "http", "requests", "numpy", "pandas",
              "sklearn", "scipy", "signal", "mmap", "fcntl", "fnmatch", "matplotlib", "torch", "tensorflow"}
CAMPOS_Q = ["id", "skill_id", "type", "difficulty_tier", "question_es", "question_en", "explanation_es", "explanation_en", "fid"]
CODE_RE = re.compile(r"```[a-zA-Z]*\n?([\s\S]*?)```")


def nspace(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


def ejecuta(code: str) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as cwd:
        try:
            r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, encoding="utf-8", errors="replace",
                               cwd=cwd, timeout=8, check=False, env={"PYTHONIOENCODING": "utf-8", "PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired:
            return 124, "timeout"
    return r.returncode, (r.stdout if r.returncode == 0 else r.stderr[-300:])


def importa_mal(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"sintaxis: {e.msg}"]
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split(".")[0])
    return sorted(mods & BLOQUEADOS)


def opciones_ok(t: str, q: dict, p: list[str]) -> None:
    oe, on, ci = q.get("options_es"), q.get("options_en"), q.get("correct_index")
    if not (isinstance(oe, list) and isinstance(on, list) and len(oe) == 4 and len(on) == 4):
        p.append(f"{t}: hacen falta 4 opciones en ES y en EN")
        return
    if not isinstance(ci, int) or not 0 <= ci < 4:
        p.append(f"{t}: correct_index inválido")
        return
    if len({o.strip().lower() for o in on}) != 4 or len({o.strip().lower() for o in oe}) != 4 or any(not o.strip() for o in on + oe):
        p.append(f"{t}: opciones repetidas o vacías")
    for idi, ops in (("EN", on), ("ES", oe)):
        lg = [len(o) for o in ops]
        if max(lg) != min(lg) and lg.count(lg[ci]) == 1 and lg[ci] in (max(lg), min(lg)):
            p.append(f"{t}: la correcta es la única opción más {'larga' if lg[ci] == max(lg) else 'corta'} ({idi})")


def exec_ok(t: str, q: dict, p: list[str]) -> None:
    fill = q.get("fill")
    if not fill:
        p.append(f"{t}: falta `fill` (la solución del hueco)")
        return
    for lang in ("es", "en"):
        m = CODE_RE.search(q.get("question_" + lang, ""))
        if not m:
            p.append(f"{t}: sin bloque ```python en question_{lang}")
            continue
        code = m.group(1)
        if code.count("___") != 1:
            p.append(f"{t}: question_{lang} debe tener UN solo hueco ___")
            continue
        for mod in importa_mal(code.replace("___", fill)):
            p.append(f"{t}: question_{lang} usa {mod} (bloqueado o no stdlib)")
        esperado = (q.get("correct_answer_" + lang) or "").strip()
        f = q.get("fill_en", fill) if lang == "en" else fill
        rc, out = ejecuta(code.replace("___", f, 1))
        if rc != 0 or out.strip() != esperado:
            p.append(f"{t}: [{lang}] con fill={f!r} sale {out.strip()[:80]!r} (rc {rc}), se publica {esperado!r}")
        rc, out = ejecuta(code.replace("___", "", 1))
        if rc == 0 and out.strip() == esperado:
            p.append(f"{t}: [{lang}] el hueco vacío ya da la respuesta")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cand = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    frs = {f["fid"]: f for f in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))}
    p: list[str] = []
    sk = cand.get("skill_id", "")
    qs = cand.get("questions", [])
    if len(qs) != 10:
        p.append(f"hay {len(qs)} preguntas, deben ser 10")
    cuenta: dict[str, int] = {}
    digitos = sk.replace("sk", "")
    for q in qs:
        t = str(q.get("id"))
        cuenta[q.get("type")] = cuenta.get(q.get("type"), 0) + 1
        for c in CAMPOS_Q:
            if not q.get(c):
                p.append(f"{t}: falta {c}")
        if not re.fullmatch(rf"q{digitos}(ex)?\d{{3}}", t):
            p.append(f"{t}: id inválido (q{digitos}NNN o q{digitos}exNNN)")
        if q.get("skill_id") != sk:
            p.append(f"{t}: skill_id distinto de {sk}")
        ty = q.get("type")
        if ty not in TIPOS:
            p.append(f"{t}: tipo {ty} no permitido")
            continue
        if (ty == "fill_blank_exec") != ("ex" in t):
            p.append(f"{t}: el id lleva «ex» solo en fill_blank_exec")
        if q.get("difficulty_tier") not in ("easy", "medium", "hard"):
            p.append(f"{t}: difficulty_tier inválido")
        if ty in ("mcq", "code_output"):
            opciones_ok(t, q, p)
        elif ty == "true_false":
            if q.get("options_es") != ["Verdadero", "Falso"] or q.get("options_en") != ["True", "False"] or q.get("correct_index") not in (0, 1):
                p.append(f"{t}: true_false debe llevar Verdadero/Falso, True/False y correct_index 0/1")
        elif ty == "fill_blank":
            if "___" not in q.get("question_es", "") or "___" not in q.get("question_en", ""):
                p.append(f"{t}: fill_blank sin hueco ___")
            if not q.get("correct_answer_es") or not q.get("correct_answer_en") or q.get("options_es") or q.get("options_en"):
                p.append(f"{t}: fill_blank necesita correct_answer y no lleva opciones")
        elif ty == "fill_blank_exec":
            exec_ok(t, q, p)
        if ty == "code_output":
            ch = q.get("check") or {}
            rc, out = ejecuta(ch.get("script", "")) if ch.get("script") else (1, "sin script")
            if importa_mal(ch.get("script", "")):
                p.append(f"{t}: check.script usa módulos no permitidos")
            ci = q.get("correct_index")
            if rc != 0 or not isinstance(ci, int) or out.strip() != (q.get("options_en") or [""] * 4)[ci].strip():
                p.append(f"{t}: check.script imprime {out.strip()[:60]!r} y la opción correcta EN es distinta")
            if (q.get("options_es") or [""] * 4)[ci if isinstance(ci, int) else 0].strip() != (q.get("options_en") or [""] * 4)[ci if isinstance(ci, int) else 0].strip():
                p.append(f"{t}: en code_output las opciones ES y EN deben ser idénticas (salidas)")
        fr = frs.get(q.get("fid", ""))
        if not fr:
            p.append(f"{t}: fid {q.get('fid')} no está en los fragmentos")
        elif ty != "fill_blank_exec" or q.get("quote"):
            qt = q.get("quote", "")
            if len(qt.split()) < 4 or nspace(qt) not in nspace(fr["texto"]):
                p.append(f"{t}: quote no aparece literal en el fragmento {fr['fid']}")
    if cuenta != MEZCLA:
        p.append(f"mezcla de tipos {cuenta}, debe ser {MEZCLA}")
    le = cand.get("lesson") or {}
    for c in ("title_es", "title_en", "body_es", "body_en", "example_code", "example_output"):
        if not le.get(c):
            p.append(f"lección: falta {c}")
    for lang in ("es", "en"):
        n = len(re.findall(r"\S+", le.get("body_" + lang, "")))
        if not 150 <= n <= 300:
            p.append(f"lección: body_{lang} tiene {n} palabras (150–300)")
    if le.get("example_code"):
        for mod in importa_mal(le["example_code"]):
            p.append(f"lección: example_code usa {mod} (bloqueado o no stdlib)")
        rc, out = ejecuta(le["example_code"])
        if rc != 0 or out.strip() != le.get("example_output", "").strip():
            p.append(f"lección: example_code (rc {rc}) imprime {out.strip()[:80]!r}, example_output es distinto")
    te = cand.get("term") or {}
    for c in ("term_es", "term_en", "definition_es", "definition_en"):
        if not te.get(c):
            p.append(f"término: falta {c}")
    fr = frs.get(te.get("fid", ""))
    if te.get("fid") and not fr:
        p.append(f"término: fid {te.get('fid')} no está en los fragmentos")
    if fr and te.get("quote") and nspace(te["quote"]) not in nspace(fr["texto"]):
        p.append("término: quote no aparece literal en el fragmento")
    print("\n".join(p) if p else "OK")
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
