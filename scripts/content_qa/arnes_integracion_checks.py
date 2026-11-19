#!/usr/bin/env python3
"""Comprobaciones de datos del arnés de integración (`arnes_integracion.sh`).

Solo biblioteca estándar: se ejecuta con el Python que le dé el arnés.

    contar [--raiz DIR]                 cuenta lo que debería cargar `content_loader`
    datos [--raiz DIR]                  ids únicos y columnas enteras
    claves [--umbral-retardo X] FICH..  posiciones, retardos y longitudes de las claves

Por qué existe: la integración 3 (2026-11-08) encontró defectos que `tests/content` con Python
3.13 y SQLite no veían. Uno: 12 lecciones con `"order": "21"` en texto; SQLite lo acepta y
asyncpg no, así que el despliegue de #460 falló hasta el hotfix #471. Otro: claves de opción
múltiple casi periódicas (el 82 % de las correctas coincidía con la de 5 puestos antes), que un
alumno puede aprender sin leer.

Salida: una línea por problema; código 0 si no hay nada que reportar, 1 si hay problemas.
`claves` imprime AVISO y devuelve 1 salvo `--solo-aviso`.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
MAX_LINEAS = 25  # no inundar la salida si un defecto se repite en cientos de ficheros

# Columnas enteras de la base (backend/app/models/content.py) que viajan en el JSON.
INT_TRACK = ("order", "total_questions", "exam_question_count", "exam_duration_minutes")
INT_MODULE = ("order", "level")
INT_SKILL = ("order",)
INT_QUESTION = ("correct_index", "expected_time_ms", "content_version")
INT_LESSON = ("order",)
INT_TERM = ("order",)


def _es_entero(v: Any) -> bool:
    """Entero JSON de verdad: ni texto («21»), ni decimal (21.0), ni booleano."""
    return isinstance(v, int) and not isinstance(v, bool)


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _preguntas(raiz: Path):
    for f in sorted((raiz / "questions").rglob("*.json")):
        d = _json(f)
        items = d if isinstance(d, list) else d.get("questions", [])
        for q in items:
            yield f, q


def _terminos(raiz: Path):
    """Términos de glosario con el id que les daría `content_loader` si no lo traen."""
    gdir = raiz / "glossary"
    if not gdir.is_dir():
        return
    for f in sorted(gdir.glob("*.json")):
        d = _json(f)
        lista = d if isinstance(d, list) else d.get("terms", [])
        track = None if isinstance(d, list) else d.get("track_id")
        for orden, t in enumerate(lista, start=1):
            tid = t.get("id")
            if tid is None:
                tr = t.get("track_id", track)
                tid = f"gl{tr.replace('track', '') if tr else '00'}_{orden:02d}"
            yield f, orden, tid, t


def _lecciones(raiz: Path):
    ldir = raiz / "lessons"
    if not ldir.is_dir():
        return
    for f in sorted(ldir.rglob("*.json")):
        d = _json(f)
        if isinstance(d, list):
            items = d
        elif isinstance(d, dict) and "lessons" in d:
            items = d["lessons"]
        else:
            items = [d]
        for lec in items:
            yield f, lec


def cmd_contar(raiz: Path) -> int:
    curriculo = _json(raiz / "curriculum" / "tracks.json")
    n_q = sum(1 for _ in _preguntas(raiz))
    n_g = sum(1 for _ in _terminos(raiz))
    n_l = sum(1 for _ in _lecciones(raiz))
    print(
        json.dumps(
            {
                "tracks": len(curriculo.get("tracks", [])),
                "questions": n_q,
                "glossary": n_g,
                "lessons": n_l,
            }
        )
    )
    return 0


def cmd_datos(raiz: Path) -> int:
    problemas: list[str] = []

    # --- ids únicos entre tracks -------------------------------------------------
    q_ids = Counter(q.get("id") for _, q in _preguntas(raiz))
    l_ids = Counter(lec.get("id") for _, lec in _lecciones(raiz))
    g_ids = Counter(tid for _, _, tid, _ in _terminos(raiz))
    for nombre, cnt in (
        ("pregunta", q_ids),
        ("lección", l_ids),
        ("término de glosario", g_ids),
    ):
        for i, n in sorted(cnt.items(), key=lambda x: str(x[0])):
            if i is None:
                problemas.append(f"{nombre} sin id ({n} veces)")
            elif n > 1:
                problemas.append(f"id de {nombre} repetido: {i} ({n} veces)")

    # --- columnas enteras --------------------------------------------------------
    def revisar(donde: str, obj: dict, claves: tuple[str, ...]) -> None:
        for k in claves:
            if k in obj and obj[k] is not None and not _es_entero(obj[k]):
                problemas.append(
                    f"{donde}: «{k}» debe ser un entero JSON y es {obj[k]!r} ({type(obj[k]).__name__})"
                )

    curriculo = _json(raiz / "curriculum" / "tracks.json")
    for tr in curriculo.get("tracks", []):
        revisar(f"tracks.json {tr.get('id')}", tr, INT_TRACK)
        revisar(
            f"tracks.json {tr.get('id')} (certification)",
            tr.get("certification") or {},
            INT_TRACK,
        )
        for m in tr.get("modules", []):
            revisar(f"tracks.json {m.get('id')}", m, INT_MODULE)
            for s in m.get("skills", []):
                revisar(f"tracks.json {s.get('id')}", s, INT_SKILL)
    for f, q in _preguntas(raiz):
        revisar(f"{f.relative_to(raiz)} {q.get('id')}", q, INT_QUESTION)
    for f, lec in _lecciones(raiz):
        revisar(f"{f.relative_to(raiz)} {lec.get('id')}", lec, INT_LESSON)
    for f, orden, tid, t in _terminos(raiz):
        revisar(f"{f.relative_to(raiz)} {tid}", t, INT_TERM)

    for p in problemas[:MAX_LINEAS]:
        print("DATOS  " + p)
    if len(problemas) > MAX_LINEAS:
        print(f"DATOS  ... y {len(problemas) - MAX_LINEAS} más")
    if not problemas:
        print(
            f"datos ok: {sum(q_ids.values())} preguntas, {sum(l_ids.values())} lecciones y "
            f"{sum(g_ids.values())} términos con ids únicos; columnas enteras bien tipadas"
        )
    return 1 if problemas else 0


# ---------------------------------------------------------------------------------------
# Claves: posiciones, retardos y longitudes
# ---------------------------------------------------------------------------------------


def _cuatro_opciones(ficheros: list[Path]) -> list[dict]:
    qs: list[dict] = []
    for f in ficheros:
        d = _json(f)
        items = d if isinstance(d, list) else d.get("questions", [])
        for q in items:
            ops = q.get("options_es")
            if (
                isinstance(ops, list)
                and len(ops) == 4
                and _es_entero(q.get("correct_index"))
            ):
                qs.append(q)
    return sorted(qs, key=lambda q: str(q.get("id")))


def cmd_claves(
    ficheros: list[Path], umbral_retardo: float, n_minimo: int, solo_aviso: bool
) -> int:
    qs = _cuatro_opciones(ficheros)
    n = len(qs)
    if n == 0:
        print("claves: sin preguntas de 4 opciones en los ficheros dados")
        return 0
    k = [q["correct_index"] for q in qs]
    avisos: list[str] = []

    cuenta = [k.count(i) for i in range(4)]
    print(
        f"claves: {n} preguntas de 4 opciones en {len(ficheros)} fichero(s); posiciones {cuenta}"
    )
    if n >= n_minimo:
        medio = n / 4
        for i, c in enumerate(cuenta):
            if abs(c - medio) / medio > 0.15:
                avisos.append(
                    f"posición {i} usada {c} veces de {n} (esperado ≈ {medio:.1f}, tolerancia ±15 %)"
                )

    retardos = []
    for r in range(1, 13):
        if n - r < 1:
            break
        retardos.append(sum(k[i] == k[i - r] for i in range(r, n)) / (n - r))
    if retardos:
        lista = " ".join(f"{x:.2f}" for x in retardos)
        print(
            f"claves: coincidencia con la de k puestos antes, k=1..{len(retardos)}: {lista}"
        )
        mejor = max(retardos)
        if n >= n_minimo and mejor > umbral_retardo:
            avisos.append(
                f"retardo k={retardos.index(mejor) + 1}: coincidencia {mejor:.2f} > {umbral_retardo} "
                f"(azar ≈ 0,25): la secuencia de claves es predecible"
            )

    # Correcta única más larga / más corta, en ES y EN. Con n preguntas y azar puro, la fracción
    # esperada es 0,25 (una de cuatro) con desviación sqrt(0,25·0,75/n): avisa por encima de 3σ.
    sigma = math.sqrt(0.25 * 0.75 / n)
    limite = 0.25 + 3 * sigma
    for idioma in ("es", "en"):
        largas = cortas = validas = 0
        for q in qs:
            ops = q.get(f"options_{idioma}")
            if not (isinstance(ops, list) and len(ops) == 4):
                continue
            validas += 1
            lon = [len(str(o)) for o in ops]
            c = q["correct_index"]
            otras = [lon[i] for i in range(4) if i != c]
            largas += all(lon[c] > x for x in otras)
            cortas += all(lon[c] < x for x in otras)
        if validas:
            fl, fc = largas / validas, cortas / validas
            print(
                f"claves: {idioma.upper()} correcta única más larga {fl:.0%}, única más corta {fc:.0%} "
                f"(límite {limite:.0%} = 25 % + 3σ con n={validas})"
            )
            if fl > limite:
                avisos.append(
                    f"{idioma.upper()}: la correcta es la única más larga en el {fl:.0%} (> {limite:.0%})"
                )
            if fc > limite:
                avisos.append(
                    f"{idioma.upper()}: la correcta es la única más corta en el {fc:.0%} (> {limite:.0%})"
                )

    for a in avisos:
        print("AVISO  claves: " + a)
    if not avisos:
        print("claves ok")
    return 0 if (not avisos or solo_aviso) else 1


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nombre in ("contar", "datos"):
        p = sub.add_parser(nombre)
        p.add_argument(
            "--raiz",
            default=str(REPO / "content"),
            help="directorio content/ (por defecto el del repo)",
        )
    p = sub.add_parser("claves")
    p.add_argument("--umbral-retardo", type=float, default=0.33)
    p.add_argument(
        "--n-minimo",
        type=int,
        default=40,
        help="por debajo, las medidas de azar son demasiado ruidosas para avisar",
    )
    p.add_argument(
        "--solo-aviso", action="store_true", help="imprime AVISO pero devuelve 0"
    )
    p.add_argument("ficheros", nargs="*", type=Path)
    a = ap.parse_args()
    if a.cmd == "contar":
        return cmd_contar(Path(a.raiz))
    if a.cmd == "datos":
        return cmd_datos(Path(a.raiz))
    return cmd_claves(a.ficheros, a.umbral_retardo, a.n_minimo, a.solo_aviso)


if __name__ == "__main__":
    sys.exit(main())
