"""Exportación RGPD completa (P0-C, 2026-11-01).

`test_export.py` fija el contrato de la versión 1 (seis apartados). Aquí:

1. toda tabla con clave a `users` está clasificada (sale o se dice por qué no);
2. lo que antes faltaba sale (créditos, sesiones, avisos, intentos de login…);
3. ningún secreto sale, ni el dato de otra persona (quién reportó, el titular);
4. cada exportación queda registrada y no toca el estado de la cuenta.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.models.admin import AdminActionLog, GDPRRequest
from app.models.auth import LoginAttempt, RefreshToken, User2FA
from app.models.economy import CreditLedger
from app.models.moderation import UserBlock, UserReport
from app.models.payment_provider_event import BillingProviderEvent
from app.models.push_subscription import PushSubscription
from app.models.user import User
from app.models.content import Module, Question, Skill, Track
from app.models.exam import MockExamAttempt
from app.models.learning_assistance import LearningAssistanceEvent
from app.models.session import Response, StudySession
from app.services import account_lifecycle, data_export

URL = "/api/v1/export/data"
TOTP_SECRET = "JBSWY3DPEHPK3PXPSECRETO"
TOKEN_HASH = "f" * 64
PUSH_AUTH = "clave-auth-del-navegador"


def test_every_user_table_is_classified_for_export() -> None:
    tables = data_export.user_tables()
    exported, excluded = set(data_export.EXPORTED), set(data_export.EXCLUDED)
    assert not exported & excluded
    unclassified = sorted(set(tables) - exported - excluded)
    stale = sorted((exported | excluded) - set(tables))
    assert not unclassified, (
        f"tablas con clave a users sin clasificar para la exportación RGPD: {unclassified}. "
        "Añádelas a EXPORTED (con su Rule) o a EXCLUDED (con el motivo) en services/data_export.py"
    )
    assert not stale, f"clasificadas pero ya no existen: {stale}"
    for name, rule in data_export.EXPORTED.items():
        assert set(rule.match) <= set(tables[name]), (name, rule.match, tables[name])


async def _stranger(db) -> User:
    u = User(
        id=uuid.uuid4(), email=f"otra-{uuid.uuid4().hex[:6]}@whetzy.test",
        username=f"otra{uuid.uuid4().hex[:6]}", hashed_password="x", display_name="Otra", language="es",
    )
    db.add(u)
    await db.commit()
    return u


@pytest.fixture
async def seeded(db_session, user: User, owner: User):
    other = await _stranger(db_session)
    now = datetime.now(UTC)
    db_session.add_all([
        User2FA(user_id=user.id, secret_key=TOTP_SECRET, backup_codes=["c" * 64], enabled=True),
        RefreshToken(user_id=user.id, token_hash=TOKEN_HASH, family_id=uuid.uuid4(), expires_at=now),
        PushSubscription(user_id=user.id, endpoint="https://push.example/x", p256dh="p" * 20, auth=PUSH_AUTH),
        CreditLedger(user_id=user.id, amount=300, reason="referral", idempotency_key=f"k-{uuid.uuid4()}"),
        BillingProviderEvent(
            provider="revenuecat",
            event_id=f"evt_{uuid.uuid4().hex}",
            event_type="RENEWAL",
            user_id=user.id,
            entity_id="original-transaction-export",
            occurred_at=now,
            status="processed",
        ),
        LoginAttempt(email=user.email, ip="203.0.113.4", success=False, created_at=now),
        # Otra persona la reporta y la bloquea; ella bloquea a otra.
        UserReport(reporter_id=other.id, reported_id=user.id, reason="spam", context="duel"),
        UserBlock(blocker_id=other.id, blocked_id=user.id),
        UserBlock(blocker_id=user.id, blocked_id=other.id),
        AdminActionLog(
            actor_id=owner.id, target_user_id=user.id, action="view",
            reason="support action for this learner", data={"other_user_id": str(owner.id)},
            ip="198.51.100.200", request_id="request-owned-by-owner",
        ),
        AdminActionLog(
            actor_id=user.id, target_user_id=other.id, action="change",
            reason="internal note about another learner", data={"other_user_id": str(other.id)},
            ip="198.51.100.201", request_id="request-owned-by-learner",
        ),
    ])
    await db_session.commit()
    return other


@pytest.mark.asyncio
async def test_tables_that_used_to_be_missing_are_exported(client, auth_headers, seeded) -> None:
    data = (await client.get(URL, headers=auth_headers)).json()
    tables = data["tables"]
    assert [r["amount"] for r in tables["credit_ledger"]] == [300]
    [billing_event] = tables["billing_provider_events"]
    assert billing_event["provider"] == "revenuecat"
    assert billing_event["event_type"] == "RENEWAL"
    assert billing_event["entity_id"] == "original-transaction-export"
    assert "user_id" not in billing_event  # internal linkage is not needed in the titular's export
    assert [r["endpoint"] for r in tables["push_subscriptions"]] == ["https://push.example/x"]
    assert [r["ip"] for r in tables["login_attempts"]] == ["203.0.113.4"]
    assert [r["enabled"] for r in tables["user_2fa"]] == [True]
    assert len(tables["refresh_tokens"]) == 1
    assert {r["action"] for r in tables["admin_action_log"]} == {"view", "change"}
    assert data["export_meta"]["version"] == 4
    assert set(data["export_meta"]["excluded_tables"]) == set(data_export.EXCLUDED)


@pytest.mark.asyncio
async def test_no_secret_ever_leaves(client, auth_headers, seeded) -> None:
    text = (await client.get(URL, headers=auth_headers)).text
    for secret in (TOTP_SECRET, TOKEN_HASH, PUSH_AUTH, "c" * 64):
        assert secret not in text
    for column in data_export.SECRET_COLUMNS:
        assert f'"{column}"' not in text


@pytest.mark.asyncio
async def test_other_peoples_data_stays_out(client, auth_headers, seeded, owner: User, user: User) -> None:
    other = seeded
    data = (await client.get(URL, headers=auth_headers)).json()
    [report] = data["tables"]["user_reports"]
    assert "reporter_id" not in report and report["reported_id"] == str(user.id)
    # Solo el bloqueo que hizo ella; el que le hicieron diría quién.
    assert [b["blocked_id"] for b in data["tables"]["user_blocks"]] == [str(other.id)]
    logs = data["tables"]["admin_action_log"]
    assert {row["action"] for row in logs} == {"view", "change"}
    by_action = {row["action"]: row for row in logs}
    assert by_action["view"]["reason"] == "support action for this learner"
    assert "reason" not in by_action["change"]  # actor-side notes may refer to another learner
    assert all("actor_id" not in row and "target_user_id" not in row and "ip" not in row for row in logs)
    assert all("request_id" not in row and "data" not in row for row in logs)
    text = str(data)
    assert str(owner.id) not in text and "198.51.100.200" not in text and "198.51.100.201" not in text


@pytest.mark.asyncio
async def test_each_export_is_recorded_and_keeps_the_account_active(
    client, auth_headers, db_session, user: User
) -> None:
    assert (await client.get(URL, headers=auth_headers)).status_code == 200
    assert (await client.get(URL, headers=auth_headers)).status_code == 200
    rows = (await db_session.execute(
        select(GDPRRequest.request_type, GDPRRequest.status).where(GDPRRequest.user_id == user.id)
    )).all()
    assert rows == [("export", "completed"), ("export", "completed")]
    await db_session.refresh(user)
    assert (await account_lifecycle.account_state(db_session, user)).label == "active"


@pytest.mark.asyncio
async def test_nulls_and_json_columns_keep_their_type(client, auth_headers, db_session, user: User, owner) -> None:
    db_session.add(AdminActionLog(actor_id=owner.id, target_user_id=user.id, action="suspend",
                                  reason="r", data={"status": "suspended"}))
    await db_session.commit()
    data = (await client.get(URL, headers=auth_headers)).json()
    [log] = data["tables"]["admin_action_log"]
    assert log["result"] == "success"
    assert log["reason"] == "r"  # the subject's own action reason remains exportable
    assert "data" not in log and "request_id" not in log
    assert data["profile"]["suspended_at"] is None  # antes salía "None"


@pytest.mark.asyncio
async def test_a_duel_exports_my_answers_not_my_opponents(client, auth_headers, db_session, user: User) -> None:
    """Revisión adversaria: el duelo salía entero, con las respuestas del rival."""
    from app.models.duel import Duel

    other = await _stranger(db_session)
    transition = {
        "snapshot_version": 1,
        "source": "duel",
        "bkt": {"p_known_before": 0.1, "p_known_after_unbounded": 0.2},
    }
    db_session.add(Duel(
        challenger_id=user.id,
        opponent_id=other.id,
        skill_id="sk",
        challenger_answers=[{
            "question_id": "q1",
            "correct": True,
            "engine_transition_snapshot": transition,
        }],
        opponent_answers=[{"question_id": "q2", "correct": False}],
    ))
    await db_session.commit()
    [duel] = (await client.get(URL, headers=auth_headers)).json()["tables"]["duels"]
    assert duel["challenger_answers"][0]["engine_transition_snapshot"] == transition
    assert "opponent_answers" not in duel


@pytest.mark.asyncio
async def test_the_newsletter_subscription_is_exported_by_email(client, auth_headers, db_session, user: User) -> None:
    from app.models.newsletter import NewsletterSubscriber

    db_session.add(NewsletterSubscriber(email=user.email.upper(), language="es"))
    await db_session.commit()
    rows = (await client.get(URL, headers=auth_headers)).json()["tables"]["newsletter_subscribers"]
    assert [r["language"] for r in rows] == ["es"]


@pytest.mark.asyncio
async def test_export_includes_immutable_quiz_placement_and_timed_exam_snapshots(
    db_session, user: User,
) -> None:
    now = datetime.now(UTC)
    db_session.add(Track(
        id="trk_snapshot_export", name_es="Pista", name_en="Track", order=97,
    ))
    db_session.add(Module(
        id="mod_snapshot_export", track_id="trk_snapshot_export",
        name_es="Módulo", name_en="Module", order=1,
        description_es="", description_en="",
    ))
    db_session.add(Skill(
        id="sk_snapshot_export", module_id="mod_snapshot_export",
        name_es="Skill", name_en="Skill", order=1,
    ))
    db_session.add(Question(
        id="q_snapshot_export", skill_id="sk_snapshot_export",
        type="mcq", difficulty_tier="easy",
        question_es="Pregunta", question_en="Question",
        options_es=["a", "b"], options_en=["a", "b"],
        correct_index=1, explanation_es="", explanation_en="",
    ))
    snapshot = {
        "version": 1,
        "track": {"id": "trk_snapshot_export"},
        "domains": [],
        "questions": [{
            "id": "q_snapshot_export",
            "public": {"id": "q_snapshot_export", "question_en": "Frozen"},
            "grader": {"correct_index": 2},
            "evidence": {"skill_id": "sk_snapshot_export"},
        }],
    }
    session_snapshot = {
        "snapshot_version": 1,
        "id": "q_snapshot_export",
        "public": {"id": "q_snapshot_export", "question_en": "Frozen"},
        "grader": {"correct_index": 1},
        "evidence": {"skill_id": "sk_snapshot_export"},
    }
    study_session = StudySession(
        user_id=user.id, mode="study", track_id="trk_snapshot_export",
        current_question_id="q_snapshot_export",
        current_question_snapshot=session_snapshot,
    )
    db_session.add(study_session)
    await db_session.flush()
    db_session.add(LearningAssistanceEvent(
        user_id=user.id,
        session_id=study_session.id,
        question_id="q_snapshot_export",
        kind="tutor",
    ))
    db_session.add(Response(
        session_id=study_session.id,
        question_id="q_snapshot_export",
        correct=True,
        grade=3,
        response_time_ms=1500,
        question_version=1,
        question_snapshot=session_snapshot,
        result_snapshot={"correct": True, "correct_index": 1},
        engine_transition_snapshot={"snapshot_version": 1, "fsrs": {"grade_effective": 3}},
    ))
    db_session.add(MockExamAttempt(
        user_id=user.id,
        track_id="trk_snapshot_export",
        kind="track_final",
        question_ids=["q_snapshot_export"],
        question_snapshots=snapshot,
        engine_transition_ledger=[{
            "question_id": "q_snapshot_export",
            "transition": {"snapshot_version": 1, "source": "test_out"},
        }],
        duration_minutes=15,
        started_at=now,
        expires_at=now,
    ))
    await db_session.commit()

    exported = await data_export.build_export(db_session, user)
    [attempt] = exported["tables"]["mock_exam_attempts"]
    assert attempt["question_snapshots"] == snapshot
    assert attempt["engine_transition_ledger"] == [{
        "question_id": "q_snapshot_export",
        "transition": {"snapshot_version": 1, "source": "test_out"},
    }]
    [session_row] = exported["study_sessions"]
    assert session_row["current_question_snapshot"] == session_snapshot
    [response_row] = exported["responses"]
    assert response_row["question_snapshot"] == session_snapshot
    assert response_row["result_snapshot"] == {"correct": True, "correct_index": 1}
    assert response_row["engine_transition_snapshot"] == {
        "snapshot_version": 1, "fsrs": {"grade_effective": 3}
    }
    [assistance_row] = exported["tables"]["learning_assistance_events"]
    assert assistance_row["kind"] == "tutor"
    assert assistance_row["question_id"] == "q_snapshot_export"
    assert assistance_row["session_id"] == str(study_session.id)
