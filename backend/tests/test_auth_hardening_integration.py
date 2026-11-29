"""Integration tests for auth hardening in login, refresh, and logout endpoints."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.auth import AuditLog, LoginAttempt
from app.models.email_verification import EmailVerificationToken
from app.models.password_reset import PasswordResetToken
from app.models.user import User


@pytest.mark.asyncio
async def test_login_with_lockout_triggers_429(
    client, db_session: AsyncSession
) -> None:
    """Test that login with lockout triggers 429 status."""
    # Create a test user
    email = f"lockout-test-{uuid.uuid4().hex[:6]}@test.whetzy"
    password = "TestPassword123!"
    user = User(
        id=uuid.uuid4(),
        email=email,
        username=f"lockouttest{uuid.uuid4().hex[:4]}",
        hashed_password=get_password_hash(password),
        display_name="Lockout Test",
        language="en",
    )
    db_session.add(user)
    await db_session.commit()

    # 10 intentos fallidos: con 5 el bloqueo dura 1 s (delay = 2 ** (n - 5),
    # security.check_lockout) y una suite lenta tardaba más de eso entre el
    # insert y el login, así que el test daba 200 al azar (2026-10-01). Con 10
    # dura 32 s y el test sigue probando lo mismo: el bloqueo devuelve 429.
    for i in range(10):
        attempt = LoginAttempt(email=email, ip="127.0.0.1", success=False)
        db_session.add(attempt)
    await db_session.commit()

    # Try to login - should get 429 (Too Many Requests)
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    
    assert response.status_code == 429
    assert "temporarily locked" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_successful_login_records_attempt_and_creates_session(
    client, db_session: AsyncSession
) -> None:
    """Test that successful login records attempt and creates session."""
    # Create a test user
    email = f"success-test-{uuid.uuid4().hex[:6]}@test.whetzy"
    password = "TestPassword123!"
    user = User(
        id=uuid.uuid4(),
        email=email,
        username=f"successtest{uuid.uuid4().hex[:4]}",
        hashed_password=get_password_hash(password),
        display_name="Success Test",
        language="en",
    )
    db_session.add(user)
    await db_session.commit()

    # Login successfully
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

    # Verify login attempt was recorded
    result = await db_session.execute(
        sqlalchemy.select(LoginAttempt).where(
            LoginAttempt.email == email, LoginAttempt.success == True
        )
    )
    attempts = result.scalars().all()
    assert len(attempts) > 0

    # Verify audit log entry was created
    result = await db_session.execute(
        sqlalchemy.select(AuditLog).where(
            AuditLog.action == "login_success", AuditLog.user_id == user.id
        )
    )
    audit_logs = result.scalars().all()
    assert len(audit_logs) > 0


@pytest.mark.asyncio
async def test_failed_login_records_attempt(
    client, db_session: AsyncSession
) -> None:
    """Test that failed login records attempt."""
    # Create a test user
    email = f"failed-test-{uuid.uuid4().hex[:6]}@test.whetzy"
    password = "TestPassword123!"
    user = User(
        id=uuid.uuid4(),
        email=email,
        username=f"failedtest{uuid.uuid4().hex[:4]}",
        hashed_password=get_password_hash(password),
        display_name="Failed Test",
        language="en",
    )
    db_session.add(user)
    await db_session.commit()

    # Try to login with wrong password
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "WrongPassword123!"},
    )
    
    assert response.status_code == 401

    # Verify failed attempt was recorded
    result = await db_session.execute(
        sqlalchemy.select(LoginAttempt).where(
            LoginAttempt.email == email, LoginAttempt.success == False
        )
    )
    attempts = result.scalars().all()
    assert len(attempts) > 0

    # Verify audit log entry was created
    result = await db_session.execute(
        sqlalchemy.select(AuditLog).where(
            AuditLog.action == "login_failed"
        )
    )
    audit_logs = result.scalars().all()
    assert len(audit_logs) > 0


@pytest.mark.asyncio
async def test_audit_trail_is_created(
    client, db_session: AsyncSession
) -> None:
    """Test that audit trail is created for login, refresh, and logout."""
    # Create a test user
    email = f"audit-test-{uuid.uuid4().hex[:6]}@test.whetzy"
    password = "TestPassword123!"
    user = User(
        id=uuid.uuid4(),
        email=email,
        username=f"auditest{uuid.uuid4().hex[:4]}",
        hashed_password=get_password_hash(password),
        display_name="Audit Test",
        language="en",
    )
    db_session.add(user)
    await db_session.commit()

    # Login
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert response.status_code == 200
    tokens = response.json()

    # Verify login_success audit log
    result = await db_session.execute(
        sqlalchemy.select(AuditLog).where(
            AuditLog.action == "login_success", AuditLog.user_id == user.id
        )
    )
    login_logs = result.scalars().all()
    assert len(login_logs) > 0
    assert login_logs[-1].result == "success"

    # Refresh token
    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert response.status_code == 200

    # Verify refresh audit log
    result = await db_session.execute(
        sqlalchemy.select(AuditLog).where(
            AuditLog.action == "refresh_token_issued", AuditLog.user_id == user.id
        )
    )
    refresh_logs = result.scalars().all()
    assert len(refresh_logs) > 0

    # Logout
    response = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert response.status_code == 200

    # Verify logout audit log
    result = await db_session.execute(
        sqlalchemy.select(AuditLog).where(
            AuditLog.action == "logout", AuditLog.user_id == user.id
        )
    )
    logout_logs = result.scalars().all()
    assert len(logout_logs) > 0
    assert logout_logs[-1].result == "success"




@pytest.mark.asyncio
async def test_forgot_password_invalidates_older_links(
    client, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only the newest outstanding reset link remains usable."""
    email = f"reset-links-{uuid.uuid4().hex[:8]}@test.whetzy"
    user = User(
        id=uuid.uuid4(),
        email=email,
        username=f"resetlinks{uuid.uuid4().hex[:8]}",
        hashed_password=get_password_hash("OldPassword123!"),
        display_name="Reset Links",
        language="en",
    )
    db_session.add(user)
    await db_session.commit()

    issued: list[str] = []

    def capture_reset(**kwargs) -> None:
        issued.append(kwargs["token"])

    monkeypatch.setattr("app.services.email.send_password_reset", capture_reset)

    for _ in range(2):
        response = await client.post("/api/v1/auth/forgot-password", json={"email": email})
        assert response.status_code == 200

    assert len(issued) == 2
    rows = (
        await db_session.execute(
            sqlalchemy.select(PasswordResetToken).where(PasswordResetToken.user_id == user.id)
        )
    ).scalars().all()
    by_hash = {row.token_hash: row.used for row in rows}
    assert by_hash[hashlib.sha256(issued[0].encode()).hexdigest()] is True
    assert by_hash[hashlib.sha256(issued[1].encode()).hexdigest()] is False


@pytest.mark.asyncio
async def test_reset_password_atomically_consumes_token_and_invalidates_siblings(
    client, db_session: AsyncSession
) -> None:
    """Redeeming one link consumes it and every other outstanding link for that user."""
    email = f"reset-atomic-{uuid.uuid4().hex[:8]}@test.whetzy"
    user = User(
        id=uuid.uuid4(),
        email=email,
        username=f"resetatomic{uuid.uuid4().hex[:8]}",
        hashed_password=get_password_hash("OldPassword123!"),
        display_name="Reset Atomic",
        language="en",
    )
    now = datetime.now(UTC)
    first_raw = secrets.token_urlsafe(32)
    second_raw = secrets.token_urlsafe(32)
    first = PasswordResetToken(
        user_id=user.id,
        token_hash=hashlib.sha256(first_raw.encode()).hexdigest(),
        expires_at=now + timedelta(hours=1),
    )
    second = PasswordResetToken(
        user_id=user.id,
        token_hash=hashlib.sha256(second_raw.encode()).hexdigest(),
        expires_at=now + timedelta(hours=1),
    )
    db_session.add_all([user, first, second])
    await db_session.commit()

    response = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": first_raw, "new_password": "NewPassword456!"},
    )
    assert response.status_code == 200

    await db_session.refresh(user)
    await db_session.refresh(first)
    await db_session.refresh(second)
    assert user.jwt_version == 1
    assert first.used is True
    assert second.used is True

    replay = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": second_raw, "new_password": "AnotherPassword789!"},
    )
    assert replay.status_code == 400



@pytest.mark.asyncio
async def test_verification_resend_does_not_issue_a_link_after_account_is_verified(
    client, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A resend that waited behind a successful verification must re-check account state."""
    from app.api.v1.endpoints.auth import send_verification_link

    user = User(
        id=uuid.uuid4(),
        email=f"already-verified-{uuid.uuid4().hex[:8]}@test.whetzy",
        username=f"alreadyverified{uuid.uuid4().hex[:8]}",
        hashed_password=get_password_hash("OldPassword123!"),
        display_name="Already Verified",
        language="en",
        email_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    issued: list[str] = []
    monkeypatch.setattr(
        "app.services.email.send_email_verification",
        lambda **kwargs: issued.append(kwargs["token"]),
    )

    result = await send_verification_link(db_session, user)

    assert result is False
    assert issued == []
    tokens = (
        await db_session.execute(
            sqlalchemy.select(EmailVerificationToken).where(
                EmailVerificationToken.user_id == user.id
            )
        )
    ).scalars().all()
    assert tokens == []


@pytest.mark.asyncio
async def test_register_fails_closed_when_production_email_is_unavailable(
    client, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Never create an unverified account when its verification email cannot be sent."""
    email = f"no-mail-{uuid.uuid4().hex[:8]}@test.whetzy"
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr("app.services.email.resolve_provider", lambda: "log")

    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": f"nomail{uuid.uuid4().hex[:8]}",
            "display_name": "No Mail",
            "language": "en",
            "password": "StrongPassword123!",
            "age_confirmed": True,
        },
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "email_not_configured"
    created = await db_session.scalar(sqlalchemy.select(User).where(User.email == email))
    assert created is None


@pytest.mark.asyncio
async def test_email_verification_consumes_sibling_links(
    client, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verifying one link invalidates all other links for that account."""
    user = User(
        id=uuid.uuid4(),
        email=f"verify-siblings-{uuid.uuid4().hex[:8]}@test.whetzy",
        username=f"verifysiblings{uuid.uuid4().hex[:8]}",
        hashed_password=get_password_hash("OldPassword123!"),
        display_name="Verify Siblings",
        language="en",
    )
    now = datetime.now(UTC)
    first_raw = secrets.token_urlsafe(32)
    second_raw = secrets.token_urlsafe(32)
    first = EmailVerificationToken(
        user_id=user.id,
        token_hash=hashlib.sha256(first_raw.encode()).hexdigest(),
        expires_at=now + timedelta(hours=24),
    )
    second = EmailVerificationToken(
        user_id=user.id,
        token_hash=hashlib.sha256(second_raw.encode()).hexdigest(),
        expires_at=now + timedelta(hours=24),
    )
    db_session.add_all([user, first, second])
    await db_session.commit()

    welcome_emails: list[str] = []
    monkeypatch.setattr(
        "app.services.email.send_welcome",
        lambda **kwargs: welcome_emails.append(kwargs["to"]),
    )
    response = await client.post(
        "/api/v1/auth/verify-email",
        json={"token": first_raw},
    )
    assert response.status_code == 200
    await db_session.refresh(user)
    await db_session.refresh(first)
    await db_session.refresh(second)
    assert user.email_verified is True
    assert first.used is True and second.used is True
    assert welcome_emails == [user.email]

    replay = await client.post(
        "/api/v1/auth/verify-email",
        json={"token": second_raw},
    )
    assert replay.status_code == 400
