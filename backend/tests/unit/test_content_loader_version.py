"""Editar una pregunta en `content/` sube su `content_version` (2026-10-31).

`content_loader` corre en cada arranque y reescribía la clave de respuesta sin
tocar la versión: `Response.question_version` decía «1» para una pregunta cuya
respuesta correcta había cambiado, y ningún historial era interpretable. Ahora
el loader compara lo que el alumno ve (enunciado, opciones, clave, código,
explicación) con la fila y sube la versión cuando difiere. Reordenar ficheros,
cambiar `source`, `difficulty_tier` o `pool` no es otra versión.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import Question
from app.services.content_loader import load_content

QID = "q970101_001"


def _track() -> dict[str, Any]:
    return {
        "id": "track97",
        "name_es": "Ruta 97",
        "name_en": "Track 97",
        "order": 1,
        "modules": [
            {
                "id": "m9701",
                "name_es": "M",
                "name_en": "M",
                "skills": [{"id": "sk970101", "name_es": "S", "name_en": "S"}],
            }
        ],
    }


def _question(**over: Any) -> dict[str, Any]:
    q: dict[str, Any] = {
        "id": QID,
        "skill_id": "sk970101",
        "type": "mcq",
        "question_es": "¿Cuánto es 1 + 1?",
        "question_en": "What is 1 + 1?",
        "options_es": ["1", "2", "3", "4"],
        "options_en": ["1", "2", "3", "4"],
        "correct_index": 1,
        "explanation_es": "Dos.",
        "explanation_en": "Two.",
        "source": "https://example.com/a",
    }
    q.update(over)
    return q


def _write(root: Path, q: dict[str, Any]) -> None:
    (root / "curriculum").mkdir(parents=True, exist_ok=True)
    (root / "questions").mkdir(parents=True, exist_ok=True)
    (root / "curriculum" / "tracks.json").write_text(
        json.dumps({"tracks": [_track()]}), encoding="utf-8"
    )
    (root / "questions" / "bank.json").write_text(json.dumps([q]), encoding="utf-8")


async def _version(db: AsyncSession) -> int:
    row = await db.get(Question, QID)
    assert row is not None
    await db.refresh(row)
    return row.content_version


@pytest.mark.asyncio
async def test_misma_pregunta_dos_arranques_misma_version(
    db_session, tmp_path, monkeypatch
):
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path))
    _write(tmp_path, _question())
    await load_content(db_session)
    assert await _version(db_session) == 1
    await load_content(db_session)
    assert await _version(db_session) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "cambio",
    [
        {"correct_index": 2},
        {"question_es": "¿Cuánto es uno más uno?"},
        {"options_en": ["1", "2", "3", "5"]},
        {"explanation_es": "Uno y uno."},
    ],
    ids=["clave", "enunciado", "opciones", "explicacion"],
)
async def test_cambiar_lo_que_ve_el_alumno_sube_la_version(
    db_session, tmp_path, monkeypatch, cambio
):
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path))
    _write(tmp_path, _question())
    await load_content(db_session)
    _write(tmp_path, _question(**cambio))
    await load_content(db_session)
    assert await _version(db_session) == 2
    await load_content(db_session)
    assert await _version(db_session) == 2, "sin más cambios, no sube otra vez"


@pytest.mark.asyncio
async def test_cambiar_metadatos_no_sube_la_version(db_session, tmp_path, monkeypatch):
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path))
    _write(tmp_path, _question())
    await load_content(db_session)
    _write(
        tmp_path,
        _question(
            source="https://example.com/b",
            difficulty_tier="hard",
            expected_time_ms=9000,
        ),
    )
    await load_content(db_session)
    assert await _version(db_session) == 1
