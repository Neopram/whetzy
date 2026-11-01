"""Content Studio (Slices 2 y 3, `docs/COMMAND_CENTER.md` §6).

Solo dueño con 2FA (`require_owner`). **Ninguna ruta persiste nada**: ni en disco ni en la base.
Hay dos `GET` (árbol y fichero) y dos `POST` que son cálculos puros sobre un borrador:

* `POST /validate`: la validación estructural de una pregunta como quedaría con el cambio.
* `POST /diff`: el parche `git apply` del borrador y su efecto al desplegarse. El dueño lo aplica y
  abre el PR; el contenido sigue cambiando por PR (ADR-45).

Que el dueño abra un fichero no deja fila en `admin_action_log`: no toca datos de personas.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.admin import require_owner
from app.core.db import get_db
from app.services import content_studio as studio

router = APIRouter(dependencies=[Depends(require_owner)])


class FieldsEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    index: int = Field(ge=0)
    fields: dict[str, Any]


class ValidateBody(FieldsEdit):
    path: str = Field(min_length=1, max_length=300)


class DiffBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1, max_length=300)
    edits: list[FieldsEdit] = Field(min_length=1, max_length=studio.MAX_EDITS)


def _edit_error(e: studio.StudioEditError) -> HTTPException:
    return HTTPException(status_code=422, detail={"code": e.code, "detail": e.detail})


@router.get("/tree")
async def content_tree() -> dict[str, Any]:
    """Todos los ficheros de `content/{questions,lessons,glossary}` con su nº de elementos."""
    files = studio.list_files()
    return {
        "files": [
            {"path": f.path, "section": f.section, "size": f.size, "items": f.items} for f in files
        ],
        "total_files": len(files),
        # `-1` = fichero que no se pudo leer; se cuenta aparte para que no pase por vacío.
        "unreadable": sum(1 for f in files if f.items < 0),
    }


@router.get("/file")
async def content_file(
    path: str = Query(..., min_length=1, max_length=300), db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    """Los elementos de un fichero tal como están en disco, más la validación estructural y, de
    cada pregunta, lo que la base sabe de ella (`db`: versión, si el Elo ya aprendió, respuestas).

    `validation.checked=false` significa que para ese tipo de pregunta no hay validador;
    no significa «correcta». Los avisos vienen de `content_qa._structural_check`, que
    compara opciones sin distinguir mayúsculas: en código (`-D` frente a `-d`) puede dar
    `CORRECT_IS_DUPLICATE_ES` siendo las opciones distintas.
    """
    try:
        body = studio.read_file(path)
    except studio.StudioPathError as e:
        raise HTTPException(status_code=404, detail="content_file_not_found") from e
    except ValueError as e:  # JSON mal formado: se dice, no se traga
        raise HTTPException(status_code=422, detail="content_file_unreadable") from e
    known: dict[str, dict[str, Any]] = {}
    if body["section"] == "questions":
        ids = [str(r["item"]["id"]) for r in body["items"] if r["item"].get("id")]
        known = await studio.impact(db, ids)
    for row in body["items"]:
        row["db"] = known.get(str(row["item"].get("id"))) if body["section"] == "questions" else None
    return {**body, "validator": "content_qa.structural"}


@router.post("/validate")
async def validate_draft(body: ValidateBody) -> dict[str, Any]:
    """Validación de un borrador. No guarda nada."""
    try:
        return studio.validate_edit(body.path, body.index, body.fields)
    except studio.StudioPathError as e:
        raise HTTPException(status_code=404, detail="content_file_not_found") from e
    except studio.StudioEditError as e:
        raise _edit_error(e) from e


@router.post("/diff")
async def draft_patch(body: DiffBody, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """El parche del borrador y qué pasaría con cada pregunta al desplegarlo. No guarda nada."""
    try:
        result = studio.build_patch(body.path, [(e.index, e.fields) for e in body.edits])
    except studio.StudioPathError as e:
        raise HTTPException(status_code=404, detail="content_file_not_found") from e
    except studio.StudioEditError as e:
        raise _edit_error(e) from e
    known = await studio.impact(db, [c["id"] for c in result["changes"]])
    for change in result["changes"]:
        change["effects"] = studio.effects(change, known.get(change["id"]))
    return result
