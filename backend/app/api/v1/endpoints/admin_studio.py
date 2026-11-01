"""Content Studio, lado lectura (Slice 2, `docs/COMMAND_CENTER.md` §6, modelo A).

Dos rutas GET, solo dueño con 2FA (`require_owner`). No hay ninguna que escriba: el
contenido sigue cambiando por PR (ADR-45). Que el dueño abra un fichero no deja fila en
`admin_action_log` porque no toca datos de personas.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.v1.endpoints.admin import require_owner
from app.services import content_studio as studio

router = APIRouter(dependencies=[Depends(require_owner)])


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
async def content_file(path: str = Query(..., min_length=1, max_length=300)) -> dict[str, Any]:
    """Los elementos de un fichero tal como están en disco, más la validación estructural.

    `validation.checked=false` significa que para ese tipo de pregunta no hay validador;
    no significa «correcta». Los avisos vienen de `content_qa._structural_check`, que
    compara opciones sin distinguir mayúsculas: en código (`-D` frente a `-d`) puede dar
    `CORRECT_IS_DUPLICATE_ES` siendo las opciones distintas.
    """
    try:
        return {**studio.read_file(path), "validator": "content_qa.structural"}
    except studio.StudioPathError as e:
        raise HTTPException(status_code=404, detail="content_file_not_found") from e
    except ValueError as e:  # JSON mal formado: se dice, no se traga
        raise HTTPException(status_code=422, detail="content_file_unreadable") from e
