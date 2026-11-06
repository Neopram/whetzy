"""Carrera real contra Postgres: dos inscripciones a la vez en cursos del mismo instructor (Pg-6).

Solo corre si `WHETZY_PG_TEST_URL` apunta a un Postgres de pruebas ya migrado
(mismo patrón que `test_spend_fifo_race_pg.py`). `enroll_student_in_course` busca
el `InstructorPayout` pendiente del mes y, si no lo hay, lo crea; sin nada que
serialice a dos inscripciones del mismo instructor, las dos ven «no hay» y crean
dos pagos del mismo periodo, y las dos escriben `enrolled_count` partiendo del
mismo valor. La ventana se abre con una sesión cuyo `flush` espera 0,5 s (el
`flush` de la inscripción va justo antes de buscar el pago).
"""

from __future__ import annotations

import asyncio
import os
import uuid
from typing import Any

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.instructor import Instructor, InstructorCourse, InstructorPayout
from app.models.user import User
from app.services.instructor_service import InstructorService

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")

pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")


class _FlushLento(AsyncSession):
    async def flush(self, objects: Any = None) -> None:
        await super().flush(objects)
        await asyncio.sleep(0.5)


def _user(tag: str) -> User:
    return User(
        id=uuid.uuid4(),
        email=f"pg6-{tag}@example.com",
        username=f"pg6{tag}",
        hashed_password="x",
        display_name="R",
        language="es",
    )


@pytest.mark.asyncio
async def test_dos_inscripciones_a_la_vez_dejan_un_solo_pago_del_mes() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=6)
    rapido = async_sessionmaker(engine, expire_on_commit=False)
    lento = async_sessionmaker(engine, expire_on_commit=False, class_=_FlushLento)
    tag = uuid.uuid4().hex[:8]
    owner, a, b, c = _user(f"o{tag}"), _user(f"a{tag}"), _user(f"b{tag}"), _user(f"c{tag}")
    instructor_id, course_ids = uuid.uuid4(), [uuid.uuid4(), uuid.uuid4()]
    try:
        async with rapido() as s:
            s.add_all([owner, a, b, c])
            await s.flush()
            s.add(Instructor(id=instructor_id, user_id=owner.id, display_name="I"))
            await s.flush()
            for cid in course_ids:
                s.add(
                    InstructorCourse(
                        id=cid, instructor_id=instructor_id, title="C", price_cents=0, status="published"
                    )
                )
            await s.commit()

        async def inscribir(user_id: uuid.UUID, course_id: uuid.UUID) -> dict[str, Any]:
            async with lento() as s:
                return await InstructorService.enroll_student_in_course(s, course_id, user_id)

        # Dos alumnos en el MISMO curso (el contador) y un tercero, a la vez, en OTRO curso del
        # mismo instructor: el pago del mes sigue siendo uno.
        r = await asyncio.gather(
            inscribir(a.id, course_ids[0]), inscribir(b.id, course_ids[0]), inscribir(c.id, course_ids[1])
        )
        assert len(r) == 3

        async with rapido() as s:
            pagos = (
                await s.execute(
                    select(func.count())
                    .select_from(InstructorPayout)
                    .where(InstructorPayout.instructor_id == instructor_id)
                )
            ).scalar()
            inscritos = dict(
                (
                    await s.execute(
                        select(InstructorCourse.id, InstructorCourse.enrolled_count).where(
                            InstructorCourse.id.in_(course_ids)
                        )
                    )
                ).all()
            )
        assert pagos == 1, f"pagos del mes para el mismo instructor: {pagos}"
        assert inscritos == {course_ids[0]: 2, course_ids[1]: 1}, f"enrolled_count: {inscritos}"
    finally:
        async with rapido() as s:
            await s.execute(delete(Instructor).where(Instructor.id == instructor_id))
            await s.execute(delete(User).where(User.id.in_([owner.id, a.id, b.id, c.id])))
            await s.commit()
        await engine.dispose()
