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

import copy
import difflib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import Question
from app.models.session import Response, StudySession
from app.services import content_qa
from app.services.content_loader import ELO_TIER_PRIOR, _content_root, student_view
from app.services.question_revisions import compare_revisions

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


# ── Borradores: un cambio propuesto sobre un fichero, convertido en un parche ──────────────────
#
# El Studio no escribe nunca: ni en disco ni en la base. Un borrador es un conjunto de cambios
# sobre campos permitidos de preguntas de elección; de él sale (1) su validación, (2) el efecto
# que tendría al desplegarse y (3) un parche que el dueño aplica con `git apply` y abre como PR.

# Solo lo que un revisor corrige a mano. Ni `id`, ni `skill_id`, ni el tipo, ni la dificultad:
# cambiar el id sería crear otra pregunta, y la dificultad no tiene efecto si la pregunta ya se
# calibró (el loader solo resiembra el Elo con `elo_updates == 0`).
EDITABLE_FIELDS = (
    "question_es", "question_en", "options_es", "options_en", "correct_index",
    "explanation_es", "explanation_en", "source",
)
LIST_FIELDS = ("options_es", "options_en")
MAX_EDITS = 50
MAX_FIELD_CHARS = 5000
MAX_OPTIONS = 8


class StudioEditError(ValueError):
    """Un borrador que no se puede aceptar. `code` es estable (la interfaz lo traduce)."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


def _clean_fields(fields: dict[str, Any]) -> dict[str, Any]:
    if not fields:
        raise StudioEditError("empty_edit")
    for key, value in fields.items():
        if key not in EDITABLE_FIELDS:
            raise StudioEditError("field_not_editable", key)
        if key in LIST_FIELDS:
            ok = isinstance(value, list) and len(value) <= MAX_OPTIONS and all(isinstance(x, str) for x in value)
            size = sum(len(x) for x in value) if ok else 0
        elif key == "correct_index":
            ok = isinstance(value, int) and not isinstance(value, bool)
            size = 0
        else:
            ok = isinstance(value, str)
            size = len(value) if ok else 0
        if not ok:
            raise StudioEditError("bad_value", key)
        if size > MAX_FIELD_CHARS:
            raise StudioEditError("too_long", key)
    return dict(fields)


@dataclass(frozen=True)
class _Loaded:
    text: str
    payload: Any
    container: list[Any]


def _load_questions_file(rel: str) -> _Loaded:
    """El fichero tal cual, y solo si reescribirlo no cambiaría nada más que el borrador."""
    full = resolve_file(rel)
    if Path(rel.replace("\\", "/")).parts[0] != "questions":
        raise StudioEditError("section_not_editable")
    raw = full.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise StudioEditError("bom_not_supported")
    text = raw.decode("utf-8")
    payload = json.loads(text)
    container = payload if isinstance(payload, list) else (payload or {}).get("questions")
    if not isinstance(container, list):
        raise StudioEditError("unknown_file_shape")
    # Si el fichero no se reserializa idéntico, el parche arrastraría cambios de formato ajenos.
    if json.dumps(payload, indent=2, ensure_ascii=False) + "\n" != text:
        raise StudioEditError("not_canonical_format")
    return _Loaded(text=text, payload=payload, container=container)


def _item_at(loaded: _Loaded, index: int) -> dict[str, Any]:
    if not 0 <= index < len(loaded.container) or not isinstance(loaded.container[index], dict):
        raise StudioEditError("bad_index", str(index))
    item: dict[str, Any] = loaded.container[index]
    if item.get("type") not in CHOICE_TYPES:
        raise StudioEditError("type_not_editable", str(item.get("type")))
    return item


def validate_edit(rel: str, index: int, fields: dict[str, Any]) -> dict[str, Any]:
    """La validación estructural de la pregunta como quedaría con el cambio."""
    loaded = _load_questions_file(rel)
    item = _item_at(loaded, index)
    return validate_item({**item, **_clean_fields(fields)})


def _bumps_version(old: dict[str, Any], new: dict[str, Any]) -> bool:
    try:
        return student_view(old) != student_view(new)
    except KeyError:
        return True  # sin enunciado el loader ni la cargaría: tratarlo como cambio


def build_patch(rel: str, edits: list[tuple[int, dict[str, Any]]]) -> dict[str, Any]:
    """Parche `git apply`-able de los cambios, y qué cambia en cada pregunta. No toca nada."""
    if len(edits) > MAX_EDITS:
        raise StudioEditError("too_many_edits")
    if len({i for i, _ in edits}) != len(edits):
        raise StudioEditError("duplicate_index")
    loaded = _load_questions_file(rel)
    new_payload = copy.deepcopy(loaded.payload)
    new_container: list[Any] = new_payload if isinstance(new_payload, list) else new_payload["questions"]
    changes: list[dict[str, Any]] = []
    for index, fields in sorted(edits, key=lambda e: e[0]):
        clean = _clean_fields(fields)
        old = _item_at(loaded, index)
        changed = [k for k, v in clean.items() if old.get(k) != v]
        if not changed:
            continue  # un borrador que no cambia nada no genera nada
        new = {**old, **clean}
        new_container[index] = new
        changes.append(
            {
                "index": index,
                "id": str(old.get("id", "")),
                "fields": changed,
                "bumps_version": _bumps_version(old, new),
                # Shadow-only dimensional impact; no writes or version bumps.
                "revision_impact": compare_revisions(old, new),
            }
        )
    new_text = json.dumps(new_payload, indent=2, ensure_ascii=False) + "\n"
    patch = "".join(
        difflib.unified_diff(
            loaded.text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"a/content/{rel}",
            tofile=f"b/content/{rel}",
        )
    )
    return {"patch": patch, "changes": changes}


async def impact(db: AsyncSession, ids: list[str]) -> dict[str, dict[str, Any]]:
    """Lo que la base sabe de esas preguntas: versión, si el Elo ya aprendió y cuántas respuestas
    reales hay (sin «no lo sé»). Una pregunta que la base no tiene no sale."""
    if not ids:
        return {}
    qs = (
        await db.execute(
            select(Question.id, Question.content_version, Question.elo_updates).where(Question.id.in_(ids))
        )
    ).all()
    counts: dict[str, int] = {
        row[0]: row[1]
        for row in (
            await db.execute(
                select(Response.question_id, func.count())
                .join(StudySession, StudySession.id == Response.session_id)
                .where(Response.question_id.in_(ids), Response.declared_unknown.is_(False))
                .group_by(Response.question_id)
            )
        ).all()
    }
    return {
        qid: {"content_version": cv, "elo_updates": eu, "responses": int(counts.get(qid, 0))}
        for qid, cv, eu in qs
    }


def effects(change: dict[str, Any], known: dict[str, Any] | None) -> dict[str, Any]:
    """Qué pasa con esa pregunta al desplegar el cambio. `notes` son códigos estables.

    * `version_bump`: el loader sube `content_version` (de `from_version` a `to_version`).
    * `old_responses_keep_old_version`: las respuestas ya dadas se quedan con la versión vieja.
    * `calibration_not_reseeded`: el Elo ya aprendió (`elo_updates > 0`) y el loader no lo
      resiembra: sigue calibrado para la pregunta anterior.
    * `answer_key_changed`: cambia qué opción es la correcta.
    """
    notes: list[str] = []
    from_version = known["content_version"] if known else None
    if change["bumps_version"]:
        notes.append("version_bump")
        if known and known["responses"] > 0:
            notes.append("old_responses_keep_old_version")
        if known and known["elo_updates"] > 0:
            notes.append("calibration_not_reseeded")
    if "correct_index" in change["fields"]:
        notes.append("answer_key_changed")
    return {
        "in_database": known is not None,
        "from_version": from_version,
        "to_version": from_version + 1 if (from_version is not None and change["bumps_version"]) else from_version,
        "responses": known["responses"] if known else 0,
        "elo_updates": known["elo_updates"] if known else 0,
        "notes": notes,
    }

