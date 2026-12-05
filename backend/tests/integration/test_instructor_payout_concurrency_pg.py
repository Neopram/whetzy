"""PostgreSQL race regression for instructor monthly payout aggregation.

Only a disposable, fully migrated PostgreSQL database can prove FOR UPDATE
serialization. SQLite tests are insufficient for this contract.
"""
from __future__ import annotations

import asyncio
import os
import uuid

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.instructor import (
    Instructor,
    InstructorCourse,
    InstructorEnrollment,
    InstructorPayout,
)
from app.models.user import User
from app.services.instructor_service import InstructorService
from app.services.payment_service import PaymentService

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")
pytestmark = pytest.mark.skipif(PG_URL is None, reason="WHETZY_PG_TEST_URL no definido")


def _new_user(prefix: str) -> User:
    user_id = uuid.uuid4()
    return User(
        id=user_id,
        email=f"{prefix}-{user_id.hex[:10]}@whetzy.test",
        username=f"{prefix[:2]}{user_id.hex[:10]}",
        hashed_password="test-only",
        display_name=prefix,
        language="en",
    )


@pytest.mark.asyncio
async def test_two_concurrent_enrollments_share_one_monthly_payout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=4, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    instructor_user = _new_user("payout-instructor")
    student_a = _new_user("payout-student-a")
    student_b = _new_user("payout-student-b")
    instructor = Instructor(
        id=uuid.uuid4(),
        user_id=instructor_user.id,
        display_name="Payout race instructor",
    )
    course = InstructorCourse(
        id=uuid.uuid4(),
        instructor_id=instructor.id,
        title="PostgreSQL payout race test",
        description="Disposable integration test",
        price_cents=0,
        status="published",
    )

    # Paid enrollment stays gated until a real payment confirmation exists.
    # Return deterministic nonzero components here so both serialized updates
    # exercise the SQL increment path without enabling any payment rail.
    monkeypatch.setattr(
        PaymentService,
        "calculate_instructor_payout",
        staticmethod(
            lambda _gross: {
                "gross_cents": 500,
                "paddle_commission_cents": 0,
                "instructor_gross_cents": 500,
                "tax_withheld_cents": 0,
                "instructor_net_cents": 500,
            }
        ),
    )

    try:
        async with factory() as session:
            session.add_all([instructor_user, student_a, student_b])
            await session.flush()
            session.add(instructor)
            await session.flush()
            session.add(course)
            await session.commit()

        barrier = asyncio.Barrier(2)

        async def enroll(student_id: uuid.UUID) -> dict[str, object]:
            async with factory() as session:
                await barrier.wait()
                return await InstructorService.enroll_student_in_course(
                    session,
                    course.id,
                    student_id,
                )

        results = await asyncio.gather(
            enroll(student_a.id),
            enroll(student_b.id),
        )

        payout_ids = {str(result["payout_id"]) for result in results}
        assert len(payout_ids) == 1, results

        async with factory() as session:
            payout_count = await session.scalar(
                select(func.count()).select_from(InstructorPayout).where(
                    InstructorPayout.instructor_id == instructor.id
                )
            )
            enrollment_count = await session.scalar(
                select(func.count()).select_from(InstructorEnrollment).where(
                    InstructorEnrollment.course_id == course.id
                )
            )
            payout = await session.scalar(
                select(InstructorPayout).where(
                    InstructorPayout.instructor_id == instructor.id
                )
            )
            saved_course = await session.get(InstructorCourse, course.id)

            assert payout_count == 1
            assert enrollment_count == 2
            assert payout is not None
            assert payout.status == "pending"
            assert payout.earnings_cents == 1_000
            assert saved_course is not None and saved_course.enrolled_count == 2
    finally:
        async with factory() as session:
            await session.execute(
                delete(InstructorEnrollment).where(
                    InstructorEnrollment.course_id == course.id
                )
            )
            await session.execute(
                delete(InstructorPayout).where(
                    InstructorPayout.instructor_id == instructor.id
                )
            )
            await session.execute(
                delete(InstructorCourse).where(InstructorCourse.id == course.id)
            )
            await session.execute(
                delete(Instructor).where(Instructor.id == instructor.id)
            )
            await session.execute(
                delete(User).where(
                    User.id.in_([instructor_user.id, student_a.id, student_b.id])
                )
            )
            await session.commit()
        await engine.dispose()
