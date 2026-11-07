"""Comprobación a máquina de un candidato de skill (track15, 37.6 nivel A).

    python check_lote.py CANDIDATO.json FRAGMENTOS.json [--sin-bash]

El candidato lo escribe el escritor (y lo corrige el corrector): 10 preguntas + 1 lección + 1 término.
Imprime un problema por línea y «OK» si no hay ninguno; sale con 1 si hay problemas.
Comprueba: forma de cada pregunta (tipo, 4+4 opciones, correcta ni la más larga ni vacía, paridad ES/EN,
true_false, fill_blank con hueco), ids, bloqueo de módulos del sandbox de Pyodide en cualquier código
Python, cita literal (fuentes `reusar`: `quote` aparece en el fragmento) o copia ≤ 8 palabras (fuentes
`cita`: ninguna racha de 9 palabras del fragmento en la pregunta), `check` ejecutado de verdad en bash
(la salida es la respuesta correcta), longitud de la lección (150–300 palabras ES y EN), el ejemplo de la
lección ejecutado y su salida, y el término.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TIPOS = {"mcq", "true_false", "fill_blank", "code_output"}
BLOQUEADOS = {"os", "subprocess", "socket", "multiprocessing", "threading", "unittest", "doctest", "pathlib",
              "glob", "tempfile", "shutil", "sys", "asyncio", "concurrent", "ctypes", "signal", "select",
              "http", "urllib", "ftplib", "smtplib", "sqlite3", "numpy", "pandas", "requests"}
MAX_COPIA = 8
CAMPOS_Q = ["id", "skill_id", "type", "difficulty_tier", "question_es", "question_en", "explanation_es",
            "explanation_en", "fid"]


def norm(t: str) -> list[str]:
    return re.findall(r"[a-záéíóúñü0-9_\-\.]+", t.lower())


def nspace(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


def racha(palabras: list[str], src: list[str]) -> int:
    s = " " + " ".join(src) + " "
    best = 0
    for a in range(len(palabras)):
        b = a + best + 1
        while b <= min(len(palabras), a + 60) and " " + " ".join(palabras[a:b]) + " " in s:
            best = b - a
            b += 1
    return best


def bash(script: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run(["bash", "--noprofile", "--norc", "-c", script], cwd=d, capture_output=True, text=True,
                               timeout=10, check=False, env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LC_ALL": "C", "HOME": d, "TZ": "UTC"})
        except subprocess.TimeoutExpired:
            return False, "TIMEOUT"
    return r.returncode == 0, r.stdout.strip() if r.returncode == 0 else (r.stdout + r.stderr)[-200:]


def codigo_python(texto: str) -> list[str]:
    bloques = re.findall(r"```(?:python|py)\n(.*?)```", texto, re.DOTALL | re.IGNORECASE)
    return bloques


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cand = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    frs = {f["fid"]: f for f in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))}
    con_bash = "--sin-bash" not in sys.argv
    sk = cand.get("skill_id", "")
    p: list[str] = []
    qs = cand.get("questions", [])
    if len(qs) != 10:
        p.append(f"hay {len(qs)} preguntas, deben ser 10")
    sk_digits = sk.replace("sk", "")
    for i, q in enumerate(qs, 1):
        t = f"{q.get('id')}"
        for c in CAMPOS_Q:
            if not q.get(c):
                p.append(f"{t}: falta {c}")
        if q.get("id") != f"q{sk_digits}{i:03d}":
            p.append(f"{t}: el id debe ser q{sk_digits}{i:03d}")
        if q.get("skill_id") != sk:
            p.append(f"{t}: skill_id distinto de {sk}")
        ty = q.get("type")
        if "code" in q:
            p.append(f"{t}: lleva campo `code`; en track15 el comando va en el enunciado (el botón «Ejecutar» lo correría en Pyodide)")
        if ty not in TIPOS:
            p.append(f"{t}: tipo {ty} no permitido")
            continue
        if q.get("difficulty_tier") not in ("easy", "medium", "hard"):
            p.append(f"{t}: difficulty_tier inválido")
        oe, on = q.get("options_es"), q.get("options_en")
        if ty in ("mcq", "code_output"):
            if not (isinstance(oe, list) and isinstance(on, list) and len(oe) == 4 and len(on) == 4):
                p.append(f"{t}: hacen falta 4 opciones en ES y en EN")
            else:
                ci = q.get("correct_index")
                if not isinstance(ci, int) or not 0 <= ci < 4:
                    p.append(f"{t}: correct_index inválido")
                else:
                    if len({o.strip().lower() for o in on}) != 4 or len({o.strip().lower() for o in oe}) != 4:
                        p.append(f"{t}: opciones repetidas")
                    if len(on[ci]) >= max(len(o) for o in on) and len({len(o) for o in on}) > 1:
                        p.append(f"{t}: la correcta es la opción más larga")
                    if any(not o.strip() for o in on + oe):
                        p.append(f"{t}: opción vacía")
        elif ty == "true_false":
            if oe != ["Verdadero", "Falso"] or on != ["True", "False"] or q.get("correct_index") not in (0, 1):
                p.append(f"{t}: true_false debe llevar Verdadero/Falso, True/False y correct_index 0/1")
        elif ty == "fill_blank":
            if "___" not in q.get("question_es", "") or "___" not in q.get("question_en", ""):
                p.append(f"{t}: fill_blank sin hueco ___")
            if not q.get("correct_answer_es") or not q.get("correct_answer_en"):
                p.append(f"{t}: fill_blank sin correct_answer")
            if oe or on:
                p.append(f"{t}: fill_blank no lleva opciones")
        # sandbox de Pyodide: ningún bloque Python importa módulos bloqueados
        todo = " ".join(str(q.get(k) or "") for k in ("question_es", "question_en", "explanation_es", "explanation_en"))
        for b in codigo_python(todo):
            for m in re.findall(r"^\s*(?:from|import)\s+([A-Za-z_][\w]*)", b, re.MULTILINE):
                if m in BLOQUEADOS:
                    p.append(f"{t}: código Python importa {m}, bloqueado en el sandbox de Pyodide")
        # fuente: cita literal o copia
        fr = frs.get(q.get("fid", ""))
        if not fr:
            p.append(f"{t}: fid {q.get('fid')} no está en los fragmentos")
        else:
            if fr["mark"] == "reusar":
                qt = q.get("quote", "")
                if len(qt.split()) < 4 or nspace(qt) not in nspace(fr["texto"]):
                    p.append(f"{t}: quote no aparece literal en el fragmento {fr['fid']}")
            else:
                en = norm(" ".join(str(x) for x in [q.get("question_en"), *(on or []), q.get("correct_answer_en"), q.get("explanation_en")] if x))
                n = racha(en, norm(fr["texto"]))
                if n > MAX_COPIA:
                    p.append(f"{t}: copia {n} palabras seguidas del fragmento {fr['fid']} (variante cita, máximo {MAX_COPIA})")
        # ejecución real en bash
        ck = q.get("check")
        if ty == "code_output" and not ck:
            p.append(f"{t}: code_output sin check ejecutable")
        if ck and con_bash:
            ans = q.get("correct_answer_en") if ty == "fill_blank" else None
            script = ck.get("script", "")
            if ty == "fill_blank":
                if "{ANS}" not in script:
                    p.append(f"{t}: el check de fill_blank necesita {{ANS}}")
                script = script.replace("{ANS}", ans or "")
            ok, sal = bash(script)
            esp = (ck.get("expected") or "").strip()
            if not ok:
                p.append(f"{t}: el check falla al ejecutarse: {sal[:120]}")
            elif sal != esp:
                p.append(f"{t}: el check imprime {sal[:80]!r} y expected dice {esp[:80]!r}")
            elif ty == "code_output" and isinstance(q.get("correct_index"), int) and on:
                resp = re.sub(r"^`|`$", "", on[q["correct_index"]].strip())
                if resp.replace("\\n", "\n").strip() != esp:
                    p.append(f"{t}: la opción correcta {resp[:60]!r} no coincide con la salida real {esp[:60]!r}")
    # sesgo de posición dentro de la skill
    pos = [q["correct_index"] for q in qs if q.get("type") in ("mcq", "code_output") and isinstance(q.get("correct_index"), int)]
    if pos and max(pos.count(k) for k in range(4)) > max(3, (len(pos) * 3) // 5):
        p.append(f"correcta en la misma posición en demasiadas preguntas: {[pos.count(k) for k in range(4)]}")
    # lección
    le = cand.get("lesson") or {}
    for c in ("title_es", "title_en", "body_es", "body_en", "example_code", "example_output"):
        if not le.get(c):
            p.append(f"lección: falta {c}")
    for lang in ("es", "en"):
        n = len(re.findall(r"\S+", le.get("body_" + lang, "")))
        if not 150 <= n <= 300:
            p.append(f"lección: body_{lang} tiene {n} palabras (150–300)")
    if le.get("example_code") and con_bash:
        ok, sal = bash(le["example_code"])
        if not ok:
            p.append(f"lección: example_code falla: {sal[:120]}")
        elif sal != le.get("example_output", "").strip():
            p.append(f"lección: example_code imprime {sal[:80]!r} y example_output dice {le.get('example_output', '')[:80]!r}")
    # copia de la lección contra los fragmentos `cita`
    cita = [norm(f["texto"]) for f in frs.values() if f["mark"] == "cita"]
    for lang in ("es", "en"):
        cuerpo = norm(le.get("body_" + lang, ""))
        for s in cita:
            n = racha(cuerpo, s)
            if n > MAX_COPIA:
                p.append(f"lección body_{lang}: copia {n} palabras seguidas de una fuente `cita`")
    te = cand.get("term") or {}
    for c in ("term_es", "term_en", "definition_es", "definition_en"):
        if not te.get(c):
            p.append(f"término: falta {c}")
    print("\n".join(p) if p else "OK")
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
