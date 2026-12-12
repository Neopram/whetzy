"""Business analytics must exclude Owner and Owner-marked internal accounts."""
from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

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
FIXTURE_PATH = (
    Path(__file__).resolve().parents[2]
    / "tests"
    / "fixtures"
    / "analytics"
    / "business_kpi_exclusions.json"
)


def _fixture() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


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


def _session(user_id: uuid.UUID, started_at: datetime, minutes: int = 31) -> StudySession:
    return StudySession(
        user_id=user_id,
        mode="study",
        started_at=started_at,
        ended_at=started_at + timedelta(minutes=minutes),
        questions_answered=1,
        correct_count=1,
    )


@pytest.mark.asyncio
async def test_user_scoped_business_metrics_exclude_internal_and_owner(
    db_session, user, owner, content_seed
):
    fixture = _fixture()
    now = datetime.now(UTC)
    created_at = now - timedelta(days=fixture["cohorts"]["registration_days_ago"])
    internal = _internal_user(created_at)

    user.created_at = created_at
    user.is_premium = True
    owner.created_at = created_at
    owner.is_premium = True

    people = (user, internal, owner)
    db_session.add(internal)

    # Old, well-formed cohorts make all three retention windows eligible.
    for person in people:
        for day in fixture["cohorts"]["return_days"]:
            db_session.add(_session(person.id, created_at + timedelta(days=day)))

    # Three complete days for CURR, engagement and weekly payer activity.
    today = datetime(now.year, now.month, now.day, tzinfo=UTC)
    for person in people:
        for offset in fixture["engagement"]["complete_utc_day_offsets_from_today"]:
            start = today - timedelta(days=offset) + timedelta(hours=9)
            db_session.add(
                _session(person.id, start, minutes=fixture["engagement"]["session_minutes"])
            )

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
                created_at=created_at + timedelta(days=fixture["conversion"]["conversion_days_after_registration"]),
            )
        )
        db_session.add(
            UserSkillState(
                user_id=person.id,
                skill_id=content_seed["skill_id"],
                p_known={
                    user.id: fixture["mastery"]["expected_external_p_known"],
                    internal.id: fixture["mastery"]["internal_p_known"],
                    owner.id: fixture["mastery"]["owner_p_known"],
                }[person.id],
            )
        )
    await db_session.commit()

    funnel_data = await funnel(db_session, period_days=fixture["cohorts"]["period_days"])
    assert funnel_data["registrations"] == fixture["cohorts"]["expected_eligible_registrations"]
    assert funnel_data["first_quiz"] == fixture["cohorts"]["expected_first_quiz_events"]
    assert funnel_data["d1_cohort"] == fixture["cohorts"]["expected_d1_cohort"]
    assert funnel_data["d7_cohort"] == fixture["cohorts"]["expected_d7_cohort"]
    assert funnel_data["d30_cohort"] == fixture["cohorts"]["expected_d30_cohort"]
    assert funnel_data["d1_return"] == fixture["cohorts"]["expected_d1_cohort"]
    assert funnel_data["d7_return"] == fixture["cohorts"]["expected_d7_cohort"]
    assert funnel_data["d30_return"] == fixture["cohorts"]["expected_d30_cohort"]

    conversion = await conversion_d35(db_session, period_days=fixture["cohorts"]["period_days"])
    assert conversion["eligible"] == fixture["conversion"]["expected_eligible_users"]
    assert conversion["converted"] == fixture["conversion"]["expected_converted_users"]

    steps = await conversion_steps(db_session, days=fixture["cohorts"]["period_days"])
    assert steps["registrations"] == fixture["cohorts"]["expected_eligible_registrations"]
    assert steps["first_quiz"] == fixture["cohorts"]["expected_first_quiz_events"]
    assert steps["subscription_started"] == fixture["conversion"]["expected_converted_users"]
    # These client-side steps remain anonymous visits under ADR-68.
    assert steps["checkout_unit"] == "visits"

    engagement_data = await engagement(db_session, period_days=7)
    assert (
        engagement_data["distinct_active_users"]
        == fixture["engagement"]["expected_distinct_active_users"]
    )
    assert engagement_data["total_sessions"] == fixture["engagement"]["expected_sessions"]

    curr_data = await curr(db_session)
    assert curr_data["current_user_daus"] == fixture["engagement"]["expected_current_user_daus"]
    assert curr_data["returned_next_day"] == fixture["engagement"]["expected_returned_next_day"]
    assert curr_data["curr"] == 1.0

    payer_data = await weekly_30min_rate_among_payers(db_session)
    assert payer_data["payers"] == fixture["cohorts"]["expected_eligible_registrations"]
    assert payer_data["at_or_above_30min"] == fixture["cohorts"]["expected_eligible_registrations"]
    assert payer_data["rate"] == 1.0

    mastery = await skill_mastery_stats(db_session)
    assert mastery["total_skills"] == 1
    assert mastery["top_5"][0]["user_count"] == fixture["mastery"]["expected_contributing_users"]
    assert mastery["top_5"][0]["avg_p_known"] == pytest.approx(fixture["mastery"]["expected_external_p_known"])


@pytest.mark.asyncio
async def test_client_events_are_not_recorded_for_internal_or_owner_accounts(
    client, db_session, user, owner, auth_headers
):
    fixture = _fixture()
    internal = _internal_user(datetime.now(UTC))
    db_session.add(internal)
    await db_session.commit()

    payload = {"events": [fixture["anonymous_client_events"]["event"]]}
    normal = await client.post(f"{ANALYTICS}/client-events", json=payload, headers=auth_headers)
    assert normal.status_code == 202
    assert normal.json() == {"accepted": fixture["anonymous_client_events"]["expected_external_accepted"]}

    before = len((await db_session.scalars(select(AnalyticsEvent))).all())
    for excluded in (internal, owner):
        response = await client.post(
            f"{ANALYTICS}/client-events",
            json=payload,
            headers={"Authorization": f"Bearer {create_access_token(excluded.id)}"},
        )
        assert response.status_code == 202
        expected_key = "expected_internal_accepted" if excluded is internal else "expected_owner_accepted"
        assert response.json() == {"accepted": fixture["anonymous_client_events"][expected_key]}
    after = len((await db_session.scalars(select(AnalyticsEvent))).all())
    assert after == before

    stored = (await db_session.scalars(select(AnalyticsEvent))).all()
    assert len(stored) == 1
    assert stored[0].event_type == "checkout_viewed"
    assert stored[0].user_id is fixture["anonymous_client_events"]["persisted_user_id"]
