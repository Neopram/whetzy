"""Content Studio, lado lectura (Slice 2 del Command Center, `docs/COMMAND_CENTER.md` §6, modelo A).

Solo lee `content/` y valida; no escribe nada, ni en disco ni en la base. Los JSON de
`content/` siguen siendo la fuente de verdad (la imagen los trae y `content_loader` los
carga en cada arranque), así que este módulo no ofrece ninguna forma de guardar: un
cambio de contenido sigue siendo un cambio del repo, revisado y fusionado por el dueño.

La validación estructural es la que ya hay en `content_qa._structural_check`; aquí solo se
decide a qué preguntas se aplica. Esa comprobación exige 4 opciones y `correct_index` 0-3,
así que vale para las de elección múltiple y daría falsos CRITICAL en el resto. Lo que no se
puede validar sale como «no comprobado», nunca como «correcto».
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.models.content import Question
from app.services import content_qa
from app.services.content_loader import ELO_TIER_PRIOR, _content_root

SECTIONS = ("questions", "lessons", "glossary")

# Tipos de pregunta a los que `content_qa._structural_check` se aplica: 4 opciones.
CHOICE_TYPES = frozenset({"mcq", "multiple_choice"})


class StudioPathError(ValueError):
    """La ruta pedida no es un fichero de contenido legible."""


@dataclass(frozen=True)
class FileEntry:
    path: str  # relativa a `content/`, con `/` siempre
    section: str
    size: int
    items: int


def content_root() -> Path:
    return _content_root().resolve()


def resolve_file(rel: str) -> Path:
    """`rel` → ruta absoluta dentro de `content/<sección>/`, o `StudioPathError`.

    Se resuelven los enlaces antes de comprobar que sigue dentro: un `..` o un enlace
    simbólico no pueden sacar la lectura de la carpeta de contenido.
    """
    if not rel or rel.startswith(("/", "\\")) or "\x00" in rel:
        raise StudioPathError("ruta no válida")
    parts = Path(rel.replace("\\", "/")).parts
    if not parts or parts[0] not in SECTIONS or any(p in ("", ".", "..") for p in parts):
        raise StudioPathError("ruta fuera de las secciones de contenido")
    root = content_root()
    full = (root / Path(*parts)).resolve()
    section_dir = (root / parts[0]).resolve()
    if not full.is_relative_to(section_dir) or full.suffix != ".json" or not full.is_file():
        raise StudioPathError("no es un fichero JSON de contenido")
    return full


def _items_of(payload: Any, section: str) -> list[dict[str, Any]]:
    """Mismas formas que acepta `content_loader`: lista, `{questions|terms|lessons: [...]}`
    o, en lecciones, un objeto suelto."""
    if isinstance(payload, list):
        found = payload
    elif isinstance(payload, dict):
        key = {"questions": "questions", "glossary": "terms", "lessons": "lessons"}[section]
        if key in payload:
            found = payload[key]
        else:
            found = [payload] if section == "lessons" else []
    else:
        found = []
    return [i for i in found if isinstance(i, dict)]


def _load(path: Path) -> Any:
    # `utf-8-sig`: algún fichero del banco lleva BOM y `json.loads` de `str` lo rechaza.
    return json.loads(path.read_text(encoding="utf-8-sig"))


@lru_cache(maxsize=1024)
def _count(path_str: str, mtime_ns: int, size: int, section: str) -> int:
    return len(_items_of(_load(Path(path_str)), section))


def list_files() -> list[FileEntry]:
    root = content_root()
    out: list[FileEntry] = []
    for section in SECTIONS:
        base = root / section
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*.json")):
            if not f.is_file() or not f.resolve().is_relative_to(base.resolve()):
                continue
            st = f.stat()
            try:
                n = _count(str(f), st.st_mtime_ns, st.st_size, section)
            except (OSError, ValueError):
                n = -1  # fichero ilegible: se muestra, no se esconde
            out.append(FileEntry(f.relative_to(root).as_posix(), section, st.st_size, n))
    return out


def _tier_for_check(item: dict[str, Any]) -> str:
    """El nivel según el loader, no según `content_qa`.

    `content_loader` pone `medium` cuando la pregunta no trae `difficulty_tier` y conoce
    `expert`; `content_qa` solo conoce easy/medium/hard. Sin esto, 5335 preguntas sin nivel
    y 158 `expert` (medido el 2026-11-01) saldrían como `BAD_DIFFICULTY_TIER` siendo válidas.
    Un nivel que el loader tampoco conoce sí se pasa tal cual y se marca.
    """
    raw = item.get("difficulty_tier") or "medium"
    return "medium" if raw in ELO_TIER_PRIOR else str(raw)


def validate_item(item: dict[str, Any]) -> dict[str, Any]:
    """`checked=False` + `reason` cuando no hay validador para ese tipo."""
    qtype = item.get("type")
    if qtype not in CHOICE_TYPES:
        return {"checked": False, "reason": "no_validator_for_type", "issues": []}
    q = Question(
        id=str(item.get("id", "")),
        question_es=item.get("question_es") or "",
        question_en=item.get("question_en") or "",
        options_es=item.get("options_es") or [],
        options_en=item.get("options_en") or [],
        correct_index=item.get("correct_index"),
        explanation_es=item.get("explanation_es") or "",
        explanation_en=item.get("explanation_en") or "",
        source=item.get("source") or "",
        difficulty_tier=_tier_for_check(item),
    )
    issues = content_qa._structural_check(q)
    return {
        "checked": True,
        "reason": None,
        "issues": [
            {"severity": i.severity.value, "code": i.code, "message": i.message} for i in issues
        ],
    }


def read_file(rel: str) -> dict[str, Any]:
    full = resolve_file(rel)
    section = Path(rel.replace("\\", "/")).parts[0]
    items = _items_of(_load(full), section)
    return {
        "path": full.relative_to(content_root()).as_posix(),
        "section": section,
        "items": [
            {"index": n, "item": it, "validation": validate_item(it) if section == "questions" else None}
            for n, it in enumerate(items)
        ],
    }
