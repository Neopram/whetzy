"""43.7 (ADR-65 D9): la lección sabe en qué runtime se puede probar su ejemplo.

El playground ejecuta Python, SQL y JS. El JSON de las lecciones trae
`language` en 512 de 730 y el loader no lo guardaba; las 218 sin etiqueta son
Python (las 218 pasan `ast.parse`, medido el 2026-10-17). Shell, YAML, HTTP,
Dockerfile y texto no se pueden ejecutar aquí: sin runtime, sin botón.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from app.models.content import Lesson, Module, Skill, Track
from app.services.content_loader import (
    _LESSON_RUNTIMES,
    _upsert_lesson,
    lesson_code_runtime,
)

LESSONS = Path(__file__).resolve().parents[3] / "content" / "lessons"


@pytest.mark.parametrize(
    ("language", "code", "runtime"),
    [
        ("python", "print(1)", "python"),
        ("sql", "SELECT 1;", "sql"),
        ("javascript", "console.log(1)", "js"),
        ("shell", "ls -la", None),
        ("yaml", "a: 1", None),
        (None, "x = 1\nprint(x)", "python"),
        (None, "SELECT * FROM t WHERE", None),  # sin etiqueta y no es Python
        ("python", None, None),  # sin ejemplo
    ],
)
def test_runtime_del_ejemplo(language, code, runtime):
    data = {"example_code": code}
    if language is not None:
        data["language"] = language
    assert lesson_code_runtime(data) == runtime


def test_el_catalogo_real_tiene_runtime_en_las_de_python_sql_y_js():
    counts: dict[str | None, int] = {}
    for f in LESSONS.rglob("*.json"):
        raw = json.loads(f.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else raw.get("lessons", [raw])
        for lesson in items:
            if isinstance(lesson, dict) and "example_code" in lesson:
                rt = lesson_code_runtime(lesson)
                counts[rt] = counts.get(rt, 0) + 1
    # Suelos, no totales exactos (2026-11-07, 37.6): cada lote de contenido añade lecciones y un
    # total fijo obligaba a todos los PR a tocar esta línea y a chocar entre ellos al fusionar.
    # Medido el 2026-11-06 sobre 730 lecciones: 548 Python, 32 SQL, 28 JS y 122 sin runtime.
    assert counts.get("python", 0) >= 548
    assert counts.get("sql", 0) >= 32
    assert counts.get("js", 0) >= 28
    assert set(counts) <= {"python", "sql", "js", None}


def test_toda_leccion_sin_runtime_es_de_un_lenguaje_que_el_navegador_no_ejecuta():
    """Una lección con ejemplo en Python, SQL o JS nunca se queda sin botón por un fallo del loader."""
    for f in LESSONS.rglob("*.json"):
        raw = json.loads(f.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else raw.get("lessons", [raw])
        for lesson in items:
            if not (isinstance(lesson, dict) and lesson.get("example_code")):
                continue
            if lesson_code_runtime(lesson) is not None:
                continue
            language = lesson.get("language")
            if language is None:
                with pytest.raises(SyntaxError):
                    ast.parse(lesson["example_code"])
            else:
                assert str(language).lower() not in _LESSON_RUNTIMES, f.name



@pytest.mark.parametrize("invalid_order", [True, 1.5, None, []])
async def test_el_loader_rechaza_tipos_de_order_no_admitidos(db_session, invalid_order):
    db_session.add(
        Track(id="t_bad_order", name_es="T", name_en="T", order=98, icon="x", color="#000", total_questions=0)
    )
    db_session.add(
        Module(id="t_bad_order_m1", track_id="t_bad_order", name_es="M", name_en="M", order=1,
               description_es="", description_en="")
    )
    db_session.add(Skill(id="t_bad_order_s1", module_id="t_bad_order_m1", name_es="S", name_en="S", order=1))
    await db_session.flush()
    base = {
        "skill_id": "t_bad_order_s1",
        "title_es": "L",
        "title_en": "L",
        "body_es": "b",
        "body_en": "b",
        "source": "test",
    }
    with pytest.raises(TypeError, match="order must be an integer"):
        await _upsert_lesson(db_session, {**base, "id": "l_bad_order", "order": invalid_order})


@pytest.mark.parametrize("invalid_order", ["", "abc", "-1", "1.5"])
async def test_el_loader_rechaza_cadenas_de_order_no_numericas(db_session, invalid_order):
    db_session.add(
        Track(id="t_bad_order_text", name_es="T", name_en="T", order=98, icon="x", color="#000", total_questions=0)
    )
    db_session.add(
        Module(id="t_bad_order_text_m1", track_id="t_bad_order", name_es="M", name_en="M", order=1,
               description_es="", description_en="")
    )
    db_session.add(Skill(id="t_bad_order_text_s1", module_id="t_bad_order_text_m1", name_es="S", name_en="S", order=1))
    await db_session.flush()
    base = {
        "skill_id": "t_bad_order_text_s1",
        "title_es": "L",
        "title_en": "L",
        "body_es": "b",
        "body_en": "b",
        "source": "test",
    }
    with pytest.raises(ValueError, match="order must be an integer"):
        await _upsert_lesson(db_session, {**base, "id": "l_bad_order_text", "order": invalid_order})


async def test_el_loader_guarda_el_runtime_y_la_api_lo_devuelve(client, db_session):
    db_session.add(
        Track(id="t_pg", name_es="T", name_en="T", order=98, icon="x", color="#000", total_questions=0)
    )
    db_session.add(
        Module(id="t_pg_m1", track_id="t_pg", name_es="M", name_en="M", order=1,
               description_es="", description_en="")
    )
    db_session.add(Skill(id="t_pg_s1", module_id="t_pg_m1", name_es="S", name_en="S", order=1))
    await db_session.flush()
    base = {"skill_id": "t_pg_s1", "title_es": "L", "title_en": "L", "body_es": "b",
            "body_en": "b", "source": "test"}
    await _upsert_lesson(db_session, {**base, "id": "l_sql", "example_code": "SELECT 1;",
                                      "language": "sql", "order": "21"})
    await _upsert_lesson(db_session, {**base, "id": "l_sh", "example_code": "ls",
                                      "language": "shell", "order": 2})
    await db_session.commit()
    sql_lesson = await db_session.get(Lesson, "l_sql")
    assert sql_lesson.code_runtime == "sql"
    assert sql_lesson.order == 21

    r = await client.get("/api/v1/lessons/t_pg_s1")
    assert r.status_code == 200, r.text
    by_id = {lesson["id"]: lesson["code_runtime"] for lesson in r.json()}
    assert by_id == {"l_sql": "sql", "l_sh": None}
