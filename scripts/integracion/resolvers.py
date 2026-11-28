"""Reescritores de conflictos de merge: funciones puras, sin git ni disco.

Cada una nace de un choque real de la integración del 2026-11-06/08 (CHANGELOG, ledger, JSON de
referencias, índice de fuentes). Principio común: **fallar en voz alta** antes que resolver mal.
Si dos ramas cambian la misma clave con valores distintos, o un fichero no tiene el formato
esperado, se lanza `Divergencia`/`FormatoInesperado` y el orquestador se detiene.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable

# Las marcas se construyen por partes: este fichero no debe contener una línea que empiece por ellas.
_ABRE = "<" * 7
_SEP = "=" * 7
_CIERRA = ">" * 7
_BASE = "|" * 7

# diff3 añade una sección intermedia con la base; con el estilo por defecto no existe.
_BLOQUE = re.compile(
    rf"^{_ABRE} [^\n]*\n(?P<ours>.*?)(?:^{re.escape(_BASE)} [^\n]*\n(?P<base>.*?))?"
    rf"^{_SEP}\n(?P<theirs>.*?)^{_CIERRA} [^\n]*\n",
    re.DOTALL | re.MULTILINE,
)
_LINEA_MARCA = re.compile(rf"^({_ABRE}|{_CIERRA}) ", re.MULTILINE)


class Divergencia(Exception):
    """Dos ramas cambiaron lo mismo de forma incompatible: lo decide una persona."""


class FormatoInesperado(Exception):
    """El fichero no tiene la forma que el reescritor sabe tratar."""


def hay_marcas(texto: str) -> bool:
    """¿Queda alguna línea de marca de conflicto sin resolver?"""
    return bool(_LINEA_MARCA.search(texto))


def resolver_marcas(texto: str, lado: str) -> tuple[str, int]:
    """Resuelve todos los bloques de conflicto de un texto.

    lado: «ours» (la rama de integración), «theirs» (la que se fusiona) o «union» (ours + theirs).
    Devuelve (texto, nº de bloques). Falla si tras resolver quedan marcas (bloque mal formado).
    """
    if lado not in {"ours", "theirs", "union"}:
        raise ValueError(f"lado desconocido: {lado!r}")
    pick: dict[str, Callable[[re.Match[str]], str]] = {
        "ours": lambda m: m["ours"],
        "theirs": lambda m: m["theirs"],
        "union": lambda m: m["ours"] + m["theirs"],
    }
    nuevo, n = _BLOQUE.subn(pick[lado], texto)
    if hay_marcas(nuevo):
        raise FormatoInesperado("quedan marcas de conflicto tras resolver (bloque mal formado)")
    return nuevo, n


# --------------------------------------------------------------------------------------------
# JSON de claves (p. ej. backend/tests/content/exec_reference_solutions.json)
# --------------------------------------------------------------------------------------------


def _dump_canonico(obj: object) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def fusionar_json_dict(base: str | None, ours: str, theirs: str) -> str:
    """Fusión a tres bandas de un objeto JSON plano. Añade las claves nuevas de `theirs`.

    Falla (Divergencia) si una clave tiene valores distintos en las dos ramas y ninguno es el de la
    base, o si un lado borra una clave que el otro modifica. Falla (FormatoInesperado) si `ours` no está
    en el formato canónico `json.dumps(indent=2, ensure_ascii=False)`: no se reformatea en silencio.
    """
    a, b = json.loads(ours), json.loads(theirs)
    o = json.loads(base) if base else {}
    if not (isinstance(a, dict) and isinstance(b, dict) and isinstance(o, dict)):
        raise FormatoInesperado("se esperaba un objeto JSON en las tres versiones")
    if _dump_canonico(a) != ours:
        raise FormatoInesperado("el fichero no está en formato canónico (indent=2, ensure_ascii=False)")
    choques = [k for k in b if k in a and a[k] != b[k] and a[k] != o.get(k) and b[k] != o.get(k)]
    if choques:
        raise Divergencia(f"{len(choques)} claves con valores distintos en las dos ramas: {choques[:5]}")
    borradas_mal = [k for k in o if k not in b and k in a and a[k] != o[k]]
    if borradas_mal:
        raise Divergencia(f"theirs borra claves que ours modificó: {borradas_mal[:5]}")
    borradas_por_ours_modificadas_por_theirs = [
        k for k in o if k not in a and k in b and b[k] != o[k]
    ]
    if borradas_por_ours_modificadas_por_theirs:
        raise Divergencia(
            "ours borra claves que theirs modificó: "
            f"{borradas_por_ours_modificadas_por_theirs[:5]}"
        )
    fusion = dict(a)
    for k, v in b.items():
        if k not in a:
            if k in o:  # ours la borró y theirs la conserva: gana el borrado
                continue
            fusion[k] = v
        elif a[k] == o.get(k):  # ours no la tocó, theirs sí
            fusion[k] = v
    for k in o:
        if k not in b and k in fusion and fusion[k] == o[k]:  # theirs la borró y ours no la tocó
            del fusion[k]
    return _dump_canonico(fusion)


# --------------------------------------------------------------------------------------------
# Índice de fuentes (content/sources/index.json): lista de objetos con «url», sin formato canónico
# --------------------------------------------------------------------------------------------

_SEPARADOR_BLOQUES = re.compile(r"(?<=\n  \}),\n(?=  \{\n)")


def _bloques_fuentes(texto: str) -> list[tuple[str, str, dict]]:
    if not (texto.startswith("[\n") and texto.endswith("\n]\n")):
        raise FormatoInesperado("el índice de fuentes no tiene la forma «[\\n  {…},\\n  {…}\\n]\\n»")
    salida = []
    for trozo in _SEPARADOR_BLOQUES.split(texto[2:-3]):
        entrada = json.loads(trozo)
        if "url" not in entrada:
            raise FormatoInesperado("una fuente no tiene «url»")
        salida.append((entrada["url"], trozo, entrada))
    return salida


def fusionar_fuentes(base: str | None, ours: str, theirs: str) -> str:
    """Une dos índices de fuentes por `url`, conservando el texto de cada bloque tal cual."""
    A, B = _bloques_fuentes(ours), _bloques_fuentes(theirs)
    O = {u: e for u, _, e in _bloques_fuentes(base)} if base else {}
    ua = {u: e for u, _, e in A}
    resultado = []
    for url, texto, entrada in A:
        nuevo = next((tb for ub, tb, eb in B if ub == url and eb != entrada and entrada == O.get(url)), None)
        resultado.append(nuevo if nuevo is not None else texto)
    for url, texto, entrada in B:
        if url in ua:
            if ua[url] != entrada and ua[url] != O.get(url) and entrada != O.get(url):
                raise Divergencia(f"la fuente {url} cambió en las dos ramas")
            continue
        if url in O:  # estaba en la base y ours la borró
            raise Divergencia(f"la fuente {url} fue borrada en ours y modificada o conservada en theirs")
        resultado.append(texto)
    urls = [json.loads(t)["url"] for t in resultado]
    if len(urls) != len(set(urls)):
        raise Divergencia("el resultado repite alguna url")
    return "[\n" + ",\n".join(resultado) + "\n]\n"


# --------------------------------------------------------------------------------------------
# Ledger: una sola fila «Contenido» y una sola «Alembic HEAD»
# --------------------------------------------------------------------------------------------


def deduplicar_filas(texto: str, prefijos: tuple[str, ...]) -> tuple[str, int]:
    """Deja la primera fila que empiece por cada prefijo y quita el resto. Devuelve (texto, quitadas)."""
    vistos: set[str] = set()
    salida, quitadas = [], 0
    for linea in texto.split("\n"):
        pref = next((p for p in prefijos if linea.startswith(p)), None)
        if pref is not None:
            if pref in vistos:
                quitadas += 1
                continue
            vistos.add(pref)
        salida.append(linea)
    return "\n".join(salida), quitadas
