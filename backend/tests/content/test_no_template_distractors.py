"""Distractores de plantilla de un generador antiguo (lote 4 de ADR-85, 2026-10-30).

El §7 del lote 3 encontró 122 preguntas de práctica de MLA-C01, AZ-900, AI-901 y
DP-900 que eran una plantilla vacía: «How does <skill> integrate with other
components of the ecosystem?» con tres distractores de saco que ningún alumno
elige («el color del logotipo del servicio», «menos de 50 empleados»…). Se
reescribieron en sitio (mismos ids, para que el cargador las actualice en
producción: quitarlas del JSON no las borra de la base de datos). Estas frases
no tienen sitio en ninguna opción del banco, así que la guarda es a cero.
"""

from __future__ import annotations

import json
import re

from app.services.content_loader import _content_root

TEMPLATE_DISTRACTORS = (
    "color of the service logo", "tutorials available on popular video",
    "exclusively through email", "operates in complete isolation",
    "budget is unlimited", "completely replace the development team",
    "discontinued and replaced by open-source", "fewer than 50 employees",
    "ceo's personal opinion", "manual file transfer in proprietary format",
    "requires complete migration of all existing systems",
    "increases infrastructure costs without clear benefits",
    "compatible with a single cloud service provider",
    "color del logotipo del servicio", "tutoriales disponibles en plataformas de video",
    "exclusivamente a través de correo electrónico", "funciona de forma completamente aislada",
    "presupuesto del proyecto es ilimitado", "reemplazar completamente al equipo de desarrollo",
    "descontinuada y reemplazada por soluciones de código abierto",
    "menos de 50 empleados", "opinión personal del ceo",
    "transferencia manual de archivos en formato propietario",
    "migración completa de todos los sistemas existentes",
    "costos de infraestructura sin beneficios claros",
    "compatible con un único proveedor de servicios en la nube",
    # Segunda familia, hallada por el §7 n.º 3 del lote 4 (2026-10-31): «What is an important limitation…?»
    # y «…fundamental for ensuring security and compliance», con estos distractores de saco.
    "requires an internet connection of at least 10 gbps", "only works with the windows operating system",
    "has no known limitations and works perfectly", "elimination of all activity logs",
    "exclusive use of simple passwords", "manual configuration of each component without using templates",
    "conexión a internet de al menos 10 gbps", "solo funciona con el sistema operativo windows",
    "no tiene ninguna limitación conocida", "eliminación de todos los registros de actividad",
    "uso exclusivo de contraseñas simples", "configuración manual de cada componente sin utilizar plantillas",
    # Tercera familia, hallada por el §7 n.º 4 (2026-10-31): «…best describes the primary function of <skill>?»,
    # con una correcta genérica («Provides tools for the … in an automated and scalable way») y tres de saco.
    "works only in local environments without cloud connectivity",
    "temporary storage service that does not persist data between sessions",
    "focuses exclusively on data visualization and performance metrics",
    "in an automated and scalable way",
    "funciona únicamente en entornos locales sin conexión a la nube",
    "almacenamiento temporal que no persiste los datos entre sesiones",
    "se enfoca exclusivamente en la visualización de datos y métricas de rendimiento",
    "de forma automatizada y escalable",
    # Variante de la primera familia que el §7 n.º 5 halló en MLA-C01 (q430122004), sin «del servicio».
    "color of the logo", "color del logotipo", "total number of employees", "número total de empleados",
    "years old the company", "antigüedad en años de la empresa",
)

# La explicación de la misma plantilla: «<skill>: la respuesta correcta es la opción…».
TEMPLATE_EXPLANATIONS = (re.compile(r"^[^.:]{3,80}: la respuesta correcta es"), re.compile(r"^[^.:]{3,80}: the correct answer is"))


# Cuarta familia (§7 n.º 7, 2026-10-31): definiciones de una línea de AZ-900, AI-901 y DP-900 cuyos distractores
# eran una sola palabra genérica repetida en muchas preguntas («What is SOC 2?» → «Database», «VM»). En la práctica
# de certificación de Azure y MLA un distractor así no tiene sitio; la coletilla se quita antes de comparar.
ONE_WORD_SACK = {
    "database", "storage", "vm", "vms", "a web server", "web server",
    # §7 n.º 8 (2026-10-31): las mismas, con otras palabras genéricas y sufijos que la regex no quitaba.
    "no difference", "a backup", "an application server", "images only", "storage only", "a programming language",
    "only copying", "only storing", "tables only", "stores images", "stores numbers",
}
ONE_WORD_TRACKS = ("track43", "track44", "track45", "track46")
_COLETILLA = re.compile(r"\s*\b(in general|in most cases|according to the specification|as a result|typically|in practice|by default|per the specification)\b\.?$")


def one_word_sack_hits() -> list[str]:
    hits: list[str] = []
    root = _content_root() / "questions"
    for qfile in sorted(root.rglob("*.json")):
        if not qfile.parent.name.startswith(ONE_WORD_TRACKS):
            continue
        payload = json.loads(qfile.read_text(encoding="utf-8"))
        items = payload if isinstance(payload, list) else payload.get("questions", [])
        for q in items:
            ci = q.get("correct_index")
            for j, opt in enumerate(q.get("options_en") or []):
                if j != ci and _COLETILLA.sub("", str(opt).lower()).strip(" .,") in ONE_WORD_SACK:
                    hits.append(f"{q.get('id')} ({qfile.parent.name})")
                    break
    return sorted(set(hits))


def test_no_one_word_sack_distractors() -> None:
    hits = one_word_sack_hits()
    assert not hits, f"{len(hits)} preguntas con distractores de una palabra genérica: {hits[:20]}"


def template_hits() -> list[str]:
    hits: list[str] = []
    root = _content_root() / "questions"
    for qfile in sorted(root.rglob("*.json")):
        payload = json.loads(qfile.read_text(encoding="utf-8"))
        items = payload if isinstance(payload, list) else payload.get("questions", [])
        for q in items:
            for key in ("options_es", "options_en"):
                for opt in q.get(key) or []:
                    low = str(opt).lower()
                    if any(p in low for p in TEMPLATE_DISTRACTORS):
                        hits.append(f"{q.get('id')} ({qfile.parent.name})")
                        break
            for key, rx in zip(("explanation_es", "explanation_en"), TEMPLATE_EXPLANATIONS):
                if rx.search(str(q.get(key) or "")):
                    hits.append(f"{q.get('id')} ({qfile.parent.name})")
    return sorted(set(hits))


def test_no_template_distractors() -> None:
    hits = template_hits()
    assert not hits, f"{len(hits)} preguntas con distractores de plantilla: {hits[:20]}"


# §7 n.º 8 (2026-10-31): q4401053 llevaba options_en copiadas en español y la guarda de idioma, que busca tildes y
# palabras función, no la vio. En AZ-900, AI-901 y DP-900 una lista de opciones EN idéntica a la ES solo es válida si
# son nombres de producto o acrónimos; estas son todas las que hay hoy, leídas una a una (39.47 añade q4401024 y q4601016).
ALLOW_IDENTICAL = {
    "q4401005", "q4401012", "q4401014", "q4401021", "q440204_012", "q440202_017", "q440204_014", "q460102_003",
    "q460102_004", "q460101_005", "q460101_012", "q460101_015", "q460101_018", "q460103_022", "q460104_023",
    "q460203_018", "q460203_023", "q4601039", "q4401024", "q4601016", "q460301_033", "q460303_035", "q460303_038", "q460304_034", "q460403_042",
}


def identical_option_hits() -> list[str]:
    hits: list[str] = []
    root = _content_root() / "questions"
    for qfile in sorted(root.rglob("*.json")):
        if not qfile.parent.name.startswith(("track44", "track45", "track46")):
            continue
        payload = json.loads(qfile.read_text(encoding="utf-8"))
        items = payload if isinstance(payload, list) else payload.get("questions", [])
        for q in items:
            es, en = q.get("options_es"), q.get("options_en")
            if es and es == en and q.get("id") not in ALLOW_IDENTICAL:
                hits.append(str(q.get("id")))
    return sorted(set(hits))


def test_no_untranslated_identical_options() -> None:
    hits = identical_option_hits()
    assert not hits, f"{len(hits)} preguntas con options_en idénticas a options_es y fuera de la lista: {hits[:20]}"


# Cola de saco (§7 n.º 9, 2026-10-31): definiciones antiguas de una línea de AZ-900, AI-901 y DP-900 con al menos dos
# distractores de tres palabras o menos («Store data», «Run VMs», «Counting words»). No se reescriben aquí: pasan al primer
# lote del plan de revisión con Haiku (ids en scripts/content_qa/known_defects/cola_saco_ids.json). Esta es su línea
# base: solo puede bajar.
TAIL_BASELINE = 0  # 39.47 (2026-11-06): de 76 a 0 fuera de ALLOW_SHORT
# Distractores cortos legítimos, leídos uno a uno en 39.47: nombres de servicio o de categoría de Azure («Azure Queues»,
# «A graph store»), cifras («100+», «5») o listas paralelas («Hot, Cool, Archive»). Alargarlos recrearía una pista de
# longitud. Lista nominal: una pregunta nueva con dos distractores de saco no entra, y la lista solo puede encoger.
ALLOW_SHORT = frozenset({
    "q4401001", "q4401002", "q4401004", "q4401005", "q4401012", "q4401014", "q4401015", "q4401021", "q4401024",
    "q4401050", "q4401058", "q440203_028", "q460101_012", "q460101_018", "q460102_007", "q460102_008", "q4601039",
    "q460203_021", "q460301_028", "q460301_031", "q460301_033", "q460404_048", "q460404_057",
})
_SUFIJO = re.compile(
    r"[,;]?\s*\b(by default|per the specification|in general|in most cases|as a result|typically|in practice"
    r"|according to the specification|in this context)\b\.?$",
    re.IGNORECASE,
)


def short_distractor_tail() -> list[str]:
    hits: list[str] = []
    root = _content_root() / "questions"
    for qfile in sorted(root.rglob("*.json")):
        if not qfile.parent.name.startswith(("track44", "track45", "track46")) or "reservadas" in qfile.name:
            continue
        payload = json.loads(qfile.read_text(encoding="utf-8"))
        items = payload if isinstance(payload, list) else payload.get("questions", [])
        for q in items:
            opts, ci = q.get("options_en") or [], q.get("correct_index")
            short = sum(1 for j, o in enumerate(opts) if j != ci and len(_SUFIJO.sub("", str(o)).split()) <= 3)
            if short >= 2:
                hits.append(str(q.get("id")))
    return sorted(set(hits))


def test_short_distractor_tail_only_goes_down() -> None:
    hits = sorted(set(short_distractor_tail()) - ALLOW_SHORT)
    assert len(hits) <= TAIL_BASELINE, f"{len(hits)} preguntas con ≥ 2 distractores cortos (línea base {TAIL_BASELINE}): {hits[:15]}"


def test_short_allowlist_only_shrinks() -> None:
    """Una pregunta exenta que ya no tiene distractores cortos sale de la lista: si no, tapa defectos futuros."""
    stale = sorted(ALLOW_SHORT - set(short_distractor_tail()))
    assert not stale, f"ya no son cola de saco, quítalos de ALLOW_SHORT: {stale}"
