"""Business analytics must exclude Owner and Owner-marked internal accounts."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.analytics import AnalyticsEvent
from app.models.session import StudySession
from app.models.user import User, UserSkillState
from app.services.analytics import (
    conversion_d35,
    conversion_steps,
    curr,
    engagement,
    funnel,
    skill_mastery_stats,
    weekly_30min_rate_among_payers,
)

ANALYTICS = "/api/v1/analytics"


def _internal_user(created_at: datetime) -> User:
    suffix = uuid.uuid4().hex[:10]
    return User(
        id=uuid.uuid4(),
        email=f"internal-{suffix}@whetzy.test",
        username=f"internal{suffix}",
        hashed_password=None,
        display_name="Internal synthetic account",
        language="es",
        role="user",
        is_internal=True,
        is_premium=True,
        created_at=created_at,
    )


def _session(user_id: uuid.UUID, started_at: datetime) -> StudySession:
    return StudySession(
        user_id=user_id,
        mode="study",
        started_at=started_at,
        ended_at=started_at + timedelta(minutes=31),
        questions_answered=1,
        correct_count=1,
    )


@pytest.mark.asyncio
async def test_user_scoped_business_metrics_exclude_internal_and_owner(
    db_session, user, owner, content_seed
):
    now = datetime.now(UTC)
    created_at = now - timedelta(days=40)
    internal = _internal_user(created_at)

    user.created_at = created_at
    user.is_premium = True
    owner.created_at = created_at
    owner.is_premium = True

    people = (user, internal, owner)
    db_session.add(internal)

    # Old, well-formed cohorts make all three retention windows eligible.
    for person in people:
        for day in (1, 7, 30):
            db_session.add(_session(person.id, created_at + timedelta(days=day)))

    # Three complete days for CURR, engagement and weekly payer activity.
    today = datetime(now.year, now.month, now.day, tzinfo=UTC)
    reference = today - timedelta(days=2)
    for person in people:
        for start in (
            reference - timedelta(days=1, hours=-9),
            reference + timedelta(hours=9),
            today - timedelta(days=1, hours=-9),
        ):
            db_session.add(_session(person.id, start))

    for person in people:
        db_session.add(
            AnalyticsEvent(
                user_id=person.id,
                event_type="first_quiz_answer",
                created_at=now - timedelta(days=1),
            )
        )
        db_session.add(
            AnalyticsEvent(
                user_id=person.id,
                event_type="subscription_started",
                created_at=created_at + timedelta(days=20),
            )
        )
        db_session.add(
            UserSkillState(
                user_id=person.id,
                skill_id=content_seed["skill_id"],
                p_known={user.id: 0.8, internal.id: 0.1, owner.id: 0.2}[person.id],
            )
        )
    await db_session.commit()

    funnel_data = await funnel(db_session, period_days=90)
    assert funnel_data["registrations"] == 1
    assert funnel_data["first_quiz"] == 1
    assert funnel_data["d1_cohort"] == 1
    assert funnel_data["d7_cohort"] == 1
    assert funnel_data["d30_cohort"] == 1
    assert funnel_data["d1_return"] == 1
    assert funnel_data["d7_return"] == 1
    assert funnel_data["d30_return"] == 1

    conversion = await conversion_d35(db_session, period_days=90)
    assert conversion["eligible"] == 1
    assert conversion["converted"] == 1

    steps = await conversion_steps(db_session, days=90)
    assert steps["registrations"] == 1
    assert steps["first_quiz"] == 1
    assert steps["subscription_started"] == 1
    # These client-side steps remain anonymous visits under ADR-68.
    assert steps["checkout_unit"] == "visits"

    engagement_data = await engagement(db_session, period_days=7)
    assert engagement_data["distinct_active_users"] == 1
    assert engagement_data["total_sessions"] == 3

    curr_data = await curr(db_session)
    assert curr_data["current_user_daus"] == 1
    assert curr_data["returned_next_day"] == 1
    assert curr_data["curr"] == 1.0

    payer_data = await weekly_30min_rate_among_payers(db_session)
    assert payer_data["payers"] == 1
    assert payer_data["at_or_above_30min"] == 1
    assert payer_data["rate"] == 1.0

    mastery = await skill_mastery_stats(db_session)
    assert mastery["total_skills"] == 1
    assert mastery["top_5"][0]["user_count"] == 1
    assert mastery["top_5"][0]["avg_p_known"] == pytest.approx(0.8)


@pytest.mark.asyncio
async def test_client_events_are_not_recorded_for_internal_or_owner_accounts(
    client, db_session, user, owner, auth_headers
):
    internal = _internal_user(datetime.now(UTC))
    db_session.add(internal)
    await db_session.commit()

    payload = {"events": [{"type": "checkout_viewed", "plan": "plus"}]}
    normal = await client.post(f"{ANALYTICS}/client-events", json=payload, headers=auth_headers)
    assert normal.status_code == 202
    assert normal.json() == {"accepted": 1}

    before = len((await db_session.scalars(select(AnalyticsEvent))).all())
    for excluded in (internal, owner):
        response = await client.post(
            f"{ANALYTICS}/client-events",
            json=payload,
            headers={"Authorization": f"Bearer {create_access_token(excluded.id)}"},
        )
        assert response.status_code == 202
        assert response.json() == {"accepted": 0}
    after = len((await db_session.scalars(select(AnalyticsEvent))).all())
    assert after == before

    stored = (await db_session.scalars(select(AnalyticsEvent))).all()
    assert len(stored) == 1
    assert stored[0].event_type == "checkout_viewed"
    assert stored[0].user_id is None
