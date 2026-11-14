"""Comprobación local de una lección larga (reglas del v2, intérpretes locales).

    python check_leccion_base.py LECCION.json CAPITULO.rst BANCO.json FRAGMENTOS.json

Imprime una línea por problema y «OK» si no hay ninguno. Sale con 1 si hay problemas.

Es el `check_leccion.py` del piloto v2 con una sola diferencia: los intérpretes. En vez de
`python3.12` y `python3.13` (que en Windows no existen con ese nombre) usa:

    PY312, por defecto `sys.executable`      (Python 3.12 de la máquina)
    PY313, por defecto `%TEMP%\\python-3.13.17-embed\\python.exe`

Se pueden pisar con las variables de entorno `PILOTO_PY312` y `PILOTO_PY313`. Se ejecutan las dos
en cada programa: el criterio es código 10/10 en 3.12 y 3.13.

Comprueba: esquema de bloques; fuentes_fid dentro del paquete de fragmentos; referencias de código
huérfanas en los dos sentidos; cada programa en 3.12 y 3.13 con su salida exacta; copia máxima de la
lección contra el capítulo (≤ 8 palabras seguidas); 1.200–1.800 palabras en ES y EN; ids de
mini-preguntas en el banco; visual con datos bilingües y alt; conteos anunciados («siete métodos»,
«cinco pasos») en el escenario y el ejemplo contra el código y los pasos del ejemplo.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_COPIA = 8
RANGO = (1200, 1800)
TIPOS = {"escenario", "concepto", "ejemplo", "visual", "errores", "mini_preguntas", "resumen", "fuentes"}
NUM = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
       "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
SUST = r"(m[eé]todos|methods|pasos|steps)"
CLAVES_NO_TEXTO = {"codigo", "salida_esperada", "codigo_ref", "ids", "url", "id", "tipo", "skill_id",
                   "fuente_fichero", "fuentes_fid", "forma", "forma_visual", "demuestra", "variante"}


def interpretes() -> list[tuple[str, str]]:
    py313 = os.environ.get("PILOTO_PY313") or str(
        Path(tempfile.gettempdir()) / "python-3.13.17-embed" / "python.exe"
    )
    py312 = os.environ.get("PILOTO_PY312") or sys.executable
    return [("3.12", py312), ("3.13", py313)]


def norm(t: str) -> list[str]:
    return re.findall(r"[a-záéíóúñü0-9_]+", t.lower())


def textos(x, lang: str, key: str = "", out: list[str] | None = None) -> list[str]:
    out = [] if out is None else out
    if isinstance(x, dict):
        if "es" in x and "en" in x and isinstance(x.get("es"), str):  # celda bilingüe {es,en}
            out.append(x[lang])
            return out
        for k, v in x.items():
            if k in CLAVES_NO_TEXTO:
                continue
            textos(v, lang, k, out)
    elif isinstance(x, list):
        for v in x:
            textos(v, lang, key, out)
    elif isinstance(x, str) and (key.endswith("_" + lang) or key == lang):
        out.append(x)
    return out


def ejecuta(py: str, codigo: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run([py, "-I", "-c", codigo], cwd=d, capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired:
            return False, "TIMEOUT"
    return r.returncode == 0, (r.stdout.strip() if r.returncode == 0 else r.stderr[-200:])


def racha(les: list[str], src: str) -> tuple[int, str]:
    srcs = " " + " ".join(norm(src)) + " "
    best, frag = 0, ""
    for a in range(len(les)):
        b = a + best + 1
        while b <= min(len(les), a + 200) and " " + " ".join(les[a:b]) + " " in srcs:
            best, frag = b - a, " ".join(les[a:b])
            b += 1
    return best, frag


def celdas_visual(d) -> list:
    out = []
    if isinstance(d, dict):
        if "es" in d and "en" in d and isinstance(d.get("es"), str):
            return []  # bilingüe: correcta
        for v in d.values():
            out += celdas_visual(v)
    elif isinstance(d, list):
        for v in d:
            out += celdas_visual(v)
    elif isinstance(d, str):
        out.append(d)
    return out


def neutral(s: str) -> bool:
    """Una cadena suelta en una visual es válida solo si no lleva palabras: números, símbolos o código."""
    return not any(re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}", t) for t in s.split())


def main() -> int:
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    lec_p, cap_p, banco_p, frag_p = (Path(a) for a in sys.argv[1:])
    prob: list[str] = []
    try:
        L = json.loads(lec_p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"JSON inválido: {e}")
        return 1
    cap = cap_p.read_text(encoding="utf-8", errors="ignore")
    banco = {q["id"] for q in json.loads(banco_p.read_text(encoding="utf-8"))}
    pool = {f["fid"] for f in json.loads(frag_p.read_text(encoding="utf-8"))}
    bl = L.get("bloques", [])
    for b in bl:
        if b.get("tipo") not in TIPOS:
            prob.append(f"bloque con tipo desconocido: {b.get('tipo')}")
    tipos = [b.get("tipo") for b in bl]
    for t in ("escenario", "ejemplo", "visual", "errores", "mini_preguntas", "resumen", "fuentes"):
        if t not in tipos:
            prob.append(f"falta el bloque {t}")
    if tipos.count("concepto") < 2:
        prob.append("hacen falta al menos 2 bloques concepto")
    for b in bl:
        if b.get("tipo") in ("escenario", "concepto", "ejemplo", "errores", "resumen"):
            f = b.get("fuentes_fid")
            if not f or not set(f) <= pool:
                prob.append(f"bloque {b.get('tipo')}: fuentes_fid {f} no está en el paquete {sorted(pool)}")
    # referencias de código en los dos sentidos
    cods = {c["id"]: c for c in L.get("codigos", [])}
    refs = set(re.findall(r'"codigo_ref":\s*"(c\d+)"', json.dumps(L)))
    for r in sorted(refs - set(cods)):
        prob.append(f"codigo_ref {r} no existe en codigos")
    for c in sorted(set(cods) - refs):
        prob.append(f"el programa {c} no lo referencia ningún bloque (el alumno nunca lo ve)")
    # ejecución en 3.12 y 3.13
    for cid, c in cods.items():
        for etiqueta, py in interpretes():
            if not os.path.exists(py):
                prob.append(f"no existe el intérprete {etiqueta}: {py}")
                continue
            ok, sal = ejecuta(py, c["codigo"])
            if not ok:
                prob.append(f"{cid} falla en {etiqueta}: {sal[:120]}")
            elif sal != c["salida_esperada"].strip():
                prob.append(f"{cid} en {etiqueta} imprime {sal[:80]!r}, no la salida_esperada")
    # copia, longitud
    for lang in ("es", "en"):
        pal = norm(" ".join(textos(L, lang)))
        n, frag = racha(pal, cap)
        if n > MAX_COPIA:
            prob.append(f"copia de {n} palabras seguidas del capítulo ({lang}): «{frag}»")
        if not RANGO[0] <= len(pal) <= RANGO[1]:
            prob.append(f"{len(pal)} palabras {lang.upper()} (rango {RANGO[0]}–{RANGO[1]})")
    # mini-preguntas
    mini = [i for b in bl if b.get("tipo") == "mini_preguntas" for i in b.get("ids", [])]
    if not 1 <= len(mini) <= 2 or not set(mini) <= banco:
        prob.append(f"mini_preguntas {mini}: hacen falta 1–2 ids existentes en el banco")
    # visual
    for b in bl:
        if b.get("tipo") == "visual":
            if not (b.get("alt_es") and b.get("alt_en")):
                prob.append("visual sin alt_es/alt_en")
            for s in celdas_visual(b.get("visual", {}).get("datos", {})):
                if not neutral(s):
                    prob.append(f"visual: celda solo en un idioma: {s[:50]!r} (usa {{\"es\":..,\"en\":..}})")
    # conteos anunciados
    ej = next((b for b in bl if b.get("tipo") == "ejemplo"), None)
    if ej:
        metodos: set[str] = set()
        for r in set(re.findall(r'"codigo_ref":\s*"(c\d+)"', json.dumps(ej))):
            try:
                tree = ast.parse(cods[r]["codigo"])
            except (KeyError, SyntaxError):
                continue
            metodos |= {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        npasos = len(ej.get("pasos", []))
        for lang in ("es", "en"):
            alltxt = " ".join(textos([b for b in bl if b.get("tipo") in ("escenario", "ejemplo")], lang))
            for m in re.finditer(r"\b(\d+|" + "|".join(NUM) + r")\s+(?:\w+\s+){0,2}?" + SUST + r"\b", alltxt, re.I):
                n = int(m.group(1)) if m.group(1).isdigit() else NUM[m.group(1).lower()]
                noun = m.group(2).lower()
                if noun.startswith(("método", "metodo", "method")) and metodos and n != len(metodos):
                    prob.append(f"anuncia «{m.group(0)}» ({lang}) y el código del ejemplo llama a {len(metodos)} métodos distintos: {sorted(metodos)}")
                if noun in ("pasos", "steps") and n != npasos:
                    prob.append(f"anuncia «{m.group(0)}» ({lang}) y el ejemplo tiene {npasos} pasos")
    print("\n".join(prob) if prob else "OK")
    return 1 if prob else 0


if __name__ == "__main__":
    sys.exit(main())
