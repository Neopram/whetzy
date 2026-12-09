"""Cifras del catálogo: las pone en los cuatro ficheros que las citan, a partir de project_snapshot.py.

La versión manual de esto (sed global sobre «834») ya tocó texto ajeno una vez. Aquí cada cifra tiene
un patrón anclado a la forma exacta de su línea y **debe casar exactamente una vez**: si una línea
cambia de forma o desaparece, se lanza FormatoInesperado en vez de dejar una cifra vieja sin avisar.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from resolvers import FormatoInesperado, deduplicar_filas


def es(n: int) -> str:
    """13241 -> «13.241» (separador de miles español)."""
    return f"{n:,}".replace(",", ".")


def en(n: int) -> str:
    return f"{n:,}"


def por_skill(preguntas: int, skills: int) -> str:
    return f"{preguntas / skills:.1f}".replace(".", ",")


def leer_snapshot(root: Path, python: str = sys.executable) -> dict:
    """Ejecuta el project_snapshot.py DEL ÁRBOL indicado (cuenta lo que hay en ese árbol)."""
    salida = subprocess.run(
        [python, "scripts/project_snapshot.py", "--raw"],
        cwd=root, capture_output=True, text=True, check=True, env={**os.environ, "PYTHONPATH": "backend"},
    ).stdout
    return json.loads(salida.strip().splitlines()[-1])


# (fichero, [(nombre, patrón con grupos 1..n, función snapshot -> lista de reemplazos por grupo)])
# Un patrón con k grupos de captura reemplaza SOLO los grupos marcados en `numeros`; el resto se conserva.
def _reglas(s: dict) -> dict[str, list[tuple[str, str, tuple[str, ...]]]]:
    q, sk, le, gl, cu, tr = s["questions"], s["skills"], s["lessons"], s["glossary_terms"], s["courses"], s["tracks"]
    return {
        "frontend/src/lib/catalog.ts": [
            ("CATALOG_COURSES", r"(export const CATALOG_COURSES = )\d+(;)", (str(cu),)),
            ("CATALOG_QUESTIONS", r"(export const CATALOG_QUESTIONS = )\d+(;)", (str(q),)),
        ],
        "docs/CATALOGO_MAESTRO.md": [
            ("módulos", r"(\| Módulos \(unidad de presentación[^|\n]*\| \*\*)\d+(\*\* \|)", (str(cu),)),
            ("skills", r"(\| Skills \| \*\*)\d+(\*\* \|)", (str(sk),)),
            ("preguntas", r"(\| Preguntas \| \*\*)[\d.]+(\*\* \|)", (es(q),)),
            ("lecciones", r"(\| Lecciones \| \*\*)\d+( archivos JSON\*\*)", (str(le),)),
            ("glosario", r"(\| Glosario \| \*\*)[\d.]+(\*\*[^|\n]*\|)", (es(gl),)),
            ("lección por skill", r"(\| Lección por skill [^|\n]*\| Pendiente de verificar asociación y calidad; existen )\d+( archivos JSON de lección \|)", (str(le),)),
            ("práctica", r"(\| Práctica adaptativa \(quiz\) \| )[\d.]+( Q \(snapshot de #[^;]+; recuento local pendiente\) \|)", (es(q),)),
            ("glosario (resumen)", r"(\| Glosario \| )[\d.]+( términos \|)", (es(gl),)),
            ("total Whetzy", r"(\| \*\*Whetzy\*\* \|[^|\n]*· )\d+( skills · )[\d.]+( preguntas[^|\n]*\|)", (str(sk), es(q))),
        ],
        "docs/ARCHITECTURE.md": [
            (
                "cifras",
                r"(\*\*)[\d,]+( questions / )\d+( tracks /\n)\d+( skills / )\d+( lessons / )[\d,]+( glossary terms\*\*)",
                (en(q), str(tr), str(sk), str(le), en(gl)),
            ),
        ],
        "docs/AUTONOMOUS_STATE.md": [
            (
                "Contenido",
                (
                    r"(\| Contenido \| \*\*)[\d.]+( preguntas\*\* / )\d+( tracks / )\d+( skills / \*\*)\d+"
                    r"( lecciones \(100 %\)\*\* / \*\*)[\d.]+( términos glosario\*\*)"
                ),
                (es(q), str(tr), str(sk), str(le), es(gl)),
            ),
            ("Alembic HEAD", r"(\| Alembic HEAD \| `)[^`\n]+(` \()\d+( migraciones\) \|)", (s["alembic_head"], str(s["migrations"]))),
        ],
    }


def _sustituir(texto: str, patron: str, valores: tuple[str, ...], donde: str) -> str:
    rx = re.compile(patron)
    encontrados = list(rx.finditer(texto))
    if len(encontrados) != 1:
        raise FormatoInesperado(f"{donde}: el patrón casa {len(encontrados)} veces (debía ser exactamente 1)")
    m = encontrados[0]
    if len(valores) != m.re.groups - 1:
        raise AssertionError("regla mal definida: nº de valores ≠ nº de grupos intermedios")
    partes = [m.group(1)]
    for i, v in enumerate(valores):
        partes.append(v)
        partes.append(m.group(i + 2))
    return texto[: m.start()] + "".join(partes) + texto[m.end():]


def aplicar(root: Path, snap: dict, escribir: bool) -> dict[str, list[str]]:
    """Devuelve {fichero: [líneas cambiadas]}. Con escribir=False no toca el disco (modo --check)."""
    cambios: dict[str, list[str]] = {}
    for fichero, reglas in _reglas(snap).items():
        ruta = root / fichero
        original = ruta.read_text(encoding="utf-8")
        texto = original
        if fichero == "docs/AUTONOMOUS_STATE.md":
            texto, _ = deduplicar_filas(texto, ("| Contenido |", "| Alembic HEAD |"))
        tocadas: list[str] = []
        for nombre, patron, valores in reglas:
            antes = texto
            texto = _sustituir(texto, patron, valores, f"{fichero} · {nombre}")
            if texto != antes:
                tocadas.append(nombre)
        if texto != original:
            cambios[fichero] = tocadas or ["filas duplicadas del ledger"]
            if escribir:
                ruta.write_text(texto, encoding="utf-8")
    return cambios
