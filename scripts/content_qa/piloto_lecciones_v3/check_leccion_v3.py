"""Comprobaciones mecánicas nuevas del piloto v3 de lecciones largas (PLAN_CONTENIDO §5.6).

    python check_leccion_v3.py LECCION.json FRAGMENTOS.json BANCO.json HECHOS.json [--python PY]

Imprime una línea por problema, con su código entre corchetes, y «OK» si no hay ninguno.
Sale con 1 si hay problemas. No sustituye a `check_leccion.py` del v2: se ejecutan los dos.

Las cinco comprobaciones que el v2 no tenía:

1. `token_fuera`: todo nombre de excepción, CamelCase o identificador con punto que aparece en la
   prosa (título o cuerpo) existe literalmente en los fragmentos asignados. Mata los `TypeError`,
   `NameError`, `AttributeError`, `Counter` y `Decimal` que el escritor del v2 sacó de su cabeza.
2. `cifra`: una cifra anunciada en un título o en el resumen coincide con la colección que nombra
   (formas → filas de la tabla, pasos → pasos del ejemplo, errores → items, métodos → llamadas
   distintas del código, puntos → puntos del resumen). Mata el «cuatro formas» con cinco filas.
3. `cita_falsa` / `cita_larga` / `token_fuera_de_cita`: cada hecho de `hechos.json` declara una cita
   textual de ≤ 8 palabras que es subcadena del fragmento y contiene su token clave.
4. `mini_pregunta_ajena`: cada mini-pregunta comparte al menos 3 palabras de contenido con el cuerpo
   de la lección, además de existir en el banco.
5. `variante_igual` / `sin_variante` / `sin_demuestra`: cada programa declara qué demuestra y una
   variante que elimina el constructo; las dos se ejecutan y deben imprimir cosas distintas.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

MAX_CITA = 8
MIN_PALABRAS_MINI = 3

NUM = {
    "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}
# Cada nombre anunciado apunta a la colección que lo demuestra en la propia lección.
AFINIDAD = {
    "formas": "filas", "maneras": "filas", "ways": "filas", "forms": "filas",
    "pasos": "pasos", "steps": "pasos",
    "errores": "errores", "mistakes": "errores", "errors": "errores",
    "métodos": "metodos", "metodos": "metodos", "methods": "metodos",
    "puntos": "puntos", "points": "puntos",
}
PATRON_CIFRA = re.compile(
    r"\b(\d+|" + "|".join(NUM) + r")\s+(?:\w+\s+){0,2}?(" + "|".join(AFINIDAD) + r")\b",
    re.IGNORECASE,
)

EXCEPCION = re.compile(r"\b[A-Z][A-Za-z0-9]*(?:Error|Exception|Warning)\b")
CAMEL = re.compile(r"\b[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*\b")
ENTRE_COMILLAS = re.compile(r"`([^`\n]{1,60})`")
IGNORAR_TOKENS = {"True", "False", "None"}

STOP_ES = {
    "para", "como", "este", "esta", "esto", "estos", "estas", "cuando", "donde", "porque", "sobre",
    "entre", "desde", "hasta", "según", "tiene", "tienen", "hace", "hacen", "puede", "pueden", "sirve",
    "usar", "usa", "unos", "unas", "otro", "otra", "otros", "otras", "todo", "toda", "todos", "todas",
    "mismo", "misma", "cada", "solo", "también", "además", "pero", "sino", "aunque", "mientras",
    "antes", "después", "dentro", "fuera", "clase", "parte", "forma", "cosa", "ejemplo", "lección",
}
STOP_EN = {
    "what", "when", "where", "which", "with", "from", "into", "this", "that", "these", "those",
    "there", "their", "have", "has", "does", "doing", "your", "yours", "will", "would", "should",
    "about", "after", "before", "between", "because", "while", "each", "same", "also", "more", "most",
    "some", "such", "only", "just", "than", "then", "them", "they", "used", "uses", "using", "example",
    "lesson", "class", "part", "thing",
}


def norm(t: str) -> list[str]:
    return re.findall(r"[a-záéíóúñü0-9_]+", t.lower())


def palabras_contenido(t: str, idioma: str) -> set[str]:
    stop = STOP_ES if idioma == "es" else STOP_EN
    return {w for w in norm(t) if len(w) >= 4 and w not in stop}


def textos(node: Any) -> list[str]:
    """Todas las cadenas visibles de los bloques, sin tocar las claves de código ni ids."""
    out: list[str] = []

    def walk(x: Any) -> None:
        if isinstance(x, dict):
            if isinstance(x.get("es"), str) and set(x) <= {"es", "en"}:
                out.append(x["es"])
                if isinstance(x.get("en"), str):
                    out.append(x["en"])
                return
            for k, v in x.items():
                if k in {"id", "tipo", "skill_id", "fuentes_fid", "ids", "codigo_ref", "url", "fuente_fichero"}:
                    continue
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str):
            out.append(x)

    walk(node)
    return out


def texto_fragmentos(fragmentos: list[dict[str, Any]]) -> str:
    return "\n".join(str(f.get("encabezado", "")) + "\n" + str(f.get("texto", "")) for f in fragmentos)


def tokens_de_codigo(texto: str) -> set[str]:
    tokens = set(EXCEPCION.findall(texto)) | set(CAMEL.findall(texto))
    for bruto in ENTRE_COMILLAS.findall(texto):
        base = bruto.strip().split("(")[0].strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*", base):
            continue
        # Solo nombres, no valores: con punto, excepciones o PascalCase (`Counter`, `Decimal`).
        if "." in base or base.endswith(("Error", "Exception", "Warning")) or re.fullmatch(r"[A-Z][a-z0-9]{2,}", base):
            tokens.add(base)
    return tokens - IGNORAR_TOKENS


def tokens_de_pregunta(texto: str) -> set[str]:
    """Nombres que la mini-pregunta usa en su código o en sus comillas, no sus valores.

    Los literales de cadena se borran antes de buscar (`print("Hello")` no enseña `Hello`) y los
    nombres con punto se dejan fuera: `nums.sort` es una llamada sobre una variable, no un nombre
    del temario; para eso ya está la comprobación de palabras de contenido.
    """
    trozos = re.findall(r"```[A-Za-z0-9_+-]*\n(.*?)```", texto, re.S) + ENTRE_COMILLAS.findall(texto)
    crudo = re.sub(r"'[^'\n]*'|\"[^\"\n]*\"", "", "\n".join(trozos))
    tokens = set(EXCEPCION.findall(crudo)) | set(CAMEL.findall(crudo))
    tokens |= {t for t in re.findall(r"\b[A-Z][a-z0-9]{2,}\b", crudo) if t not in IGNORAR_TOKENS}
    return tokens


def _cifras(texto: str) -> list[tuple[int, str, str]]:
    out = []
    for m in PATRON_CIFRA.finditer(texto):
        n = int(m.group(1)) if m.group(1).isdigit() else NUM[m.group(1).lower()]
        out.append((n, AFINIDAD[m.group(2).lower()], m.group(0)))
    return out


def _metodos(leccion: dict[str, Any], refs: set[str]) -> set[str]:
    metodos: set[str] = set()
    for c in leccion.get("codigos", []):
        if refs and str(c.get("id")) not in refs:
            continue
        try:
            arbol = ast.parse(str(c.get("codigo", "")))
        except SyntaxError:
            continue
        metodos |= {
            n.func.attr for n in ast.walk(arbol) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
        }
    return metodos


def revisar_cifras(leccion: dict[str, Any]) -> list[str]:
    """Cifras anunciadas contra la colección que nombran en su propio bloque (comprobación 2).

    Solo se aplica al bloque que tiene la colección (tabla, pasos, errores); el resumen se
    compara únicamente si repite un nombre que ya usa un bloque con colección, para no confundir
    «dos formas de salir de un bucle» con una tabla de cinco filas de otro tema.
    """
    problemas: list[str] = []
    largos: dict[str, set[int]] = {}
    for b in leccion.get("bloques", []):
        tipo = b.get("tipo")
        titulos = [str(b.get(k, "")) for k in ("titulo_es", "titulo_en")]
        if tipo == "visual":
            filas = b.get("visual", {}).get("datos", {}).get("filas")
            if not isinstance(filas, list):
                continue
            for texto in titulos:
                for n, col, frase in _cifras(texto):
                    if col != "filas":
                        continue
                    largos.setdefault("filas", set()).add(len(filas))
                    if n != len(filas):
                        problemas.append(f"[cifra] «{frase}» anuncia {n} y la tabla tiene {len(filas)} filas")
        elif tipo == "ejemplo":
            pasos = b.get("pasos")
            if isinstance(pasos, list):
                for texto in titulos:
                    for n, col, frase in _cifras(texto):
                        if col != "pasos":
                            continue
                        largos.setdefault("pasos", set()).add(len(pasos))
                        if n != len(pasos):
                            problemas.append(f"[cifra] «{frase}» anuncia {n} y el ejemplo tiene {len(pasos)} pasos")
            refs = set(re.findall(r'"codigo_ref":\s*"(c\d+)"', json.dumps(b)))
            metodos = _metodos(leccion, refs)
            if metodos:
                for texto in titulos:
                    for n, col, frase in _cifras(texto):
                        if col != "metodos":
                            continue
                        largos.setdefault("metodos", set()).add(len(metodos))
                        if n != len(metodos):
                            problemas.append(
                                f"[cifra] «{frase}» anuncia {n} y el código llama a {len(metodos)} métodos distintos"
                            )
        elif tipo == "errores":
            items = b.get("items")
            if isinstance(items, list):
                for texto in titulos:
                    for n, col, frase in _cifras(texto):
                        if col != "errores":
                            continue
                        largos.setdefault("errores", set()).add(len(items))
                        if n != len(items):
                            problemas.append(f"[cifra] «{frase}» anuncia {n} y hay {len(items)} errores en la lista")
    for b in leccion.get("bloques", []):
        if b.get("tipo") != "resumen":
            continue
        for key in ("puntos_es", "puntos_en"):
            for texto in b.get(key, []):
                for n, col, frase in _cifras(str(texto)):
                    valores = largos.get(col, set())
                    if len(valores) == 1 and n not in valores:
                        problemas.append(
                            f"[cifra] el resumen dice «{frase}» y la colección «{col}» tiene {sorted(valores)}"
                        )
    return problemas


def ejecuta(py: str, codigo: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run([py, "-I", "-c", codigo], cwd=d, capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired:
            return False, "TIMEOUT"
    if r.returncode != 0:
        return False, (r.stderr or "")[-200:]
    return True, (r.stdout or "").strip()


def revisar_tokens(leccion: dict[str, Any], fragmentos: list[dict[str, Any]]) -> list[str]:
    """Tokens de código en la prosa que no están en el fragmento (comprobación 1)."""
    problemas: list[str] = []
    fuente = texto_fragmentos(fragmentos)
    prosa = "\n".join(textos(leccion.get("bloques", [])))
    for token in sorted(tokens_de_codigo(prosa)):
        if token not in fuente:
            problemas.append(f"[token_fuera] «{token}» no aparece en los fragmentos asignados")
    return problemas


def revisar_citas(hechos: list[dict[str, Any]], fragmentos: list[dict[str, Any]]) -> list[str]:
    """Cada hecho con su cita textual, ≤ 8 palabras y con su token clave (comprobación 3)."""
    problemas: list[str] = []
    fragmento_por_fid = {str(f.get("fid")): str(f.get("texto", "")) for f in fragmentos}
    if not hechos:
        problemas.append("[sin_hechos] hechos.json está vacío")
    for hecho in hechos:
        hid = hecho.get("id", "?")
        fid = str(hecho.get("fuente_fid", ""))
        cita = " ".join(str(hecho.get("cita", "")).split())
        if fid not in fragmento_por_fid:
            problemas.append(f"[hecho_sin_fuente] {hid}: fuente_fid {fid!r} no está en el paquete")
            continue
        if not cita:
            problemas.append(f"[hecho_sin_cita] {hid}: no declara cita")
            continue
        if len(cita.split()) > MAX_CITA:
            problemas.append(f"[cita_larga] {hid}: {len(cita.split())} palabras (máximo {MAX_CITA})")
        if cita.casefold() not in " ".join(fragmento_por_fid[fid].split()).casefold():
            problemas.append(f"[cita_falsa] {hid}: la cita no es subcadena de {fid}: «{cita[:80]}»")
        clave = hecho.get("token_clave")
        if clave and str(clave) not in cita:
            problemas.append(f"[token_fuera_de_cita] {hid}: la cita no contiene {clave!r}")
    return problemas


def revisar_mini(leccion: dict[str, Any], banco: list[dict[str, Any]]) -> list[str]:
    """Mini-preguntas que hablan de algo que la lección no enseña (comprobación 4)."""
    problemas: list[str] = []
    preguntas = {str(q.get("id")): q for q in banco}
    cuerpo = "\n".join(textos(leccion.get("bloques", [])))
    ensenado = cuerpo + "\n" + "\n".join(str(c.get("codigo", "")) for c in leccion.get("codigos", []))
    for b in leccion.get("bloques", []):
        if b.get("tipo") != "mini_preguntas":
            continue
        for qid in b.get("ids", []):
            q = preguntas.get(str(qid))
            if q is None:
                problemas.append(f"[mini_pregunta_inexistente] {qid} no está en el banco")
                continue
            q_es = str(q.get("q_es", ""))
            q_en = str(q.get("q_en", ""))
            if q_es:
                comunes = palabras_contenido(q_es, "es") & palabras_contenido(cuerpo, "es")
                if len(comunes) < MIN_PALABRAS_MINI:
                    problemas.append(
                        f"[mini_pregunta_ajena] {qid}: solo {len(comunes)} palabras de contenido en común con el cuerpo ES"
                    )
            if q_en:
                comunes = palabras_contenido(q_en, "en") & palabras_contenido(cuerpo, "en")
                if len(comunes) < MIN_PALABRAS_MINI:
                    problemas.append(
                        f"[mini_pregunta_ajena] {qid}: solo {len(comunes)} palabras de contenido en común con el cuerpo EN"
                    )
            for token in sorted(tokens_de_pregunta(q_es + "\n" + q_en)):
                if token not in ensenado:
                    problemas.append(f"[mini_pregunta_ajena] {qid}: «{token}» no aparece en la lección")
    return problemas


def revisar_variantes(leccion: dict[str, Any], python: str) -> list[str]:
    """Cada programa demuestra algo y su variante cambia la salida (comprobación 5)."""
    problemas: list[str] = []
    for c in leccion.get("codigos", []):
        cid = str(c.get("id", "?"))
        if not str(c.get("demuestra", "")).strip():
            problemas.append(f"[sin_demuestra] {cid}: no declara qué demuestra")
        if not str(c.get("variante", "")).strip():
            problemas.append(f"[sin_variante] {cid}: no declara la variante que elimina el constructo")
            continue
        ok, salida = ejecuta(python, str(c.get("codigo", "")))
        if not ok:
            problemas.append(f"[codigo_falla] {cid}: {salida[:140]}")
            continue
        esperada = str(c.get("salida_esperada", "")).strip()
        if salida != esperada:
            problemas.append(f"[salida] {cid}: imprime {salida[:80]!r}, no la salida_esperada")
        ok_var, salida_var = ejecuta(python, str(c.get("variante", "")))
        if not ok_var:
            problemas.append(f"[variante_falla] {cid}: {salida_var[:140]}")
        elif salida_var == salida:
            problemas.append(f"[variante_igual] {cid}: la variante imprime lo mismo que el programa")
    return problemas


def revisar(
    leccion: dict[str, Any],
    fragmentos: list[dict[str, Any]],
    banco: list[dict[str, Any]],
    hechos: list[dict[str, Any]],
    python: str = sys.executable,
) -> list[str]:
    return [
        *revisar_tokens(leccion, fragmentos),
        *revisar_cifras(leccion),
        *revisar_citas(hechos, fragmentos),
        *revisar_mini(leccion, banco),
        *revisar_variantes(leccion, python),
    ]


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:] if not a.startswith("--")]
    python = sys.executable
    if "--python" in argv:
        python = argv[argv.index("--python") + 1]
        args = [a for a in args if a != python]
    if len(args) != 4:
        print(__doc__)
        return 2
    lec_p, frag_p, banco_p, hechos_p = (Path(a) for a in args)
    leccion = json.loads(lec_p.read_text(encoding="utf-8"))
    fragmentos = json.loads(frag_p.read_text(encoding="utf-8"))
    banco = json.loads(banco_p.read_text(encoding="utf-8"))
    hechos = json.loads(hechos_p.read_text(encoding="utf-8"))
    problemas = revisar(leccion, fragmentos, banco, hechos, python)
    print("\n".join(problemas) if problemas else "OK")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
