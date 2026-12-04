"""Authentication endpoints: register, login, refresh, current user, password reset."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cookies import clear_auth_cookies, set_auth_cookies
from app.core.db import get_db
from app.core.security import (
    _DUMMY_HASH,
    check_lockout,
    create_access_token,
    create_mfa_token,
    create_refresh_token,
    create_session,
    get_current_user,
    get_password_hash,
    log_audit_event,
    new_refresh_jti,
    record_login_attempt,
    rotate_refresh_jti,
    session_is_live,
    user_has_2fa,
    verify_password,
    verify_token,
)
from app.core.security_middleware import client_ip as _client_ip
from app.models.auth import UserSession
from app.models.content import Track
from app.models.email_verification import EmailVerificationToken
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.schemas.user import RefreshRequest, Token, UserCreate, UserRead
from app.services import account_deletion, attribution
from app.services.user_lookup import user_by_email, username_taken
from app.services.username_filter import contains_blocked_word

router = APIRouter()


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class VerifyEmailRequest(BaseModel):
    token: str


class SignupAttribution(BaseModel):
    """Lo que el navegador vio al llegar (D-23). Se clasifica en el servidor."""

    utm_source: str | None = Field(default=None, max_length=64)
    utm_medium: str | None = Field(default=None, max_length=64)
    utm_campaign: str | None = Field(default=None, max_length=64)
    referred: bool = False


class UpdateProfileRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    avatar_emoji: str | None = Field(default=None, max_length=16)
    language: str | None = Field(default=None, pattern="^(es|en)$")
    # 24.8: publicar o quitar el perfil público. False es un valor, no «ausente».
    public_profile_opt_in: bool | None = None
    # Respuestas del onboarding (índice de opción, 0-2). 34.11.
    onboarding_experience: int | None = Field(default=None, ge=0, le=2)
    # 0-3: el onboarding anterior; 43.3 (D2) usa 0 aprender, 3 certificarme, 4 ambos.
    onboarding_goal: int | None = Field(default=None, ge=0, le=4)
    onboarding_weekly_time: int | None = Field(default=None, ge=0, le=2)
    # D-20: la ruta elegida en el onboarding, guardada en el servidor.
    target_track_id: str | None = Field(default=None, max_length=20)
    # 43.3 (D2): el onboarding terminó. Solo cuenta la primera vez.
    onboarding_completed: bool | None = None
    # 43.3 (D2): certificación relacionada, opcional; tiene que ser un track
    # de certificación.
    target_certification_id: str | None = Field(default=None, max_length=20)
    # D-23: origen del alta; solo cuenta la primera vez que llega.
    signup_attribution: SignupAttribution | None = None

    @field_validator("display_name")
    @classmethod
    def _sin_palabra_bloqueada(cls, value: str | None) -> str | None:
        # 19.11: filtro mínimo al editar el nombre visible.
        if value is not None and contains_blocked_word(value):
            raise ValueError("That name isn't allowed")
        return value


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)



# 43.2: compartido con OAuth (`services/user_lookup.py`).
_user_by_email = user_by_email

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserCreate,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> Token:
    if not payload.age_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Age confirmation is required (must be 16 or older)",
        )

    # Do not create an account that can never receive its verification link.
    # In production the helper rejects the log-only fallback with a 503.
    require_outbound_email()

    # 43.2: el 409 dice qué campo choca (la UI lo traduce), y el email se
    # compara sin caja: las cuentas de antes guardaban la caja original.
    if await _user_by_email(db, payload.email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "email_taken", "field": "email"},
        )
    if await username_taken(db, payload.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "username_taken", "field": "username"},
        )

    user = User(
        email=payload.email,
        username=payload.username,
        hashed_password=get_password_hash(payload.password),
        display_name=payload.display_name,
        language=payload.language,
        email_verified=False,
        age_confirmed=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Fire-and-forget email verification.
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    evt = EmailVerificationToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(hours=24),
    )
    db.add(evt)
    from app.services.analytics import track as analytics_track
    await analytics_track(db, "user_registered", user_id=user.id)
    await db.commit()
    from app.services import email as email_svc
    email_svc.send_email_verification(
        to=user.email, name=user.display_name, token=raw_token, lang=user.language
    )
    # 45.2 (ADR-66 E2): un solo correo al registrarse. La bienvenida sale al verificar.

    # B8: también el registro abre una sesión revocable, como el login.
    sid = await create_session(user.id, _client_ip(request), request.headers.get("user-agent", ""), db)
    token = Token(
        access_token=create_access_token(user.id, jwt_version=user.jwt_version, sid=sid),
        refresh_token=create_refresh_token(
            user.id, jwt_version=user.jwt_version, sid=sid, jti=await new_refresh_jti(sid, db)
        ),
    )
    set_auth_cookies(response, token.access_token, token.refresh_token)
    return token


class MfaChallenge(BaseModel):
    """La contraseña es correcta y la cuenta tiene 2FA: falta el código
    (`POST /auth/2fa/login`). No hay sesión todavía."""

    mfa_required: bool = True
    mfa_token: str


async def complete_login(
    user: User, email: str, client_ip: str, user_agent: str, response: Response, db: AsyncSession
) -> Token:
    """Lo que cierra un login correcto: intento bueno, sesión, auditoría y
    cookies. Lo comparten la contraseña sin 2FA y el segundo paso con código.

    Si la cuenta estaba en la gracia de un borrado, se recupera aquí, con el
    login ya completo (B2); `restore_if_pending` no hace nada con una activa."""
    await account_deletion.restore_if_pending(db, user)
    if not user.is_active:
        # The account may have crossed the purge boundary while login/2FA was
        # in progress. Never mint a session when the locked re-check refused it.
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")
    await record_login_attempt(email, client_ip, True, db)
    # B8: los tokens llevan la sesión; revocarla en Ajustes los corta.
    sid = await create_session(user.id, client_ip, user_agent, db)
    await log_audit_event(
        user.id,
        "login_success",
        ip=client_ip,
        user_agent=user_agent,
        result="success",
        db=db,
    )
    token = Token(
        access_token=create_access_token(user.id, jwt_version=user.jwt_version, sid=sid),
        refresh_token=create_refresh_token(
            user.id, jwt_version=user.jwt_version, sid=sid, jti=await new_refresh_jti(sid, db)
        ),
    )
    set_auth_cookies(response, token.access_token, token.refresh_token)
    return token


@router.post("/login", response_model=Token | MfaChallenge)
async def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> Token | MfaChallenge:
    """Login with email and password. Includes auth hardening with progressive lockout and session tracking.

    Con 2FA activada no hay sesión todavía: devuelve `MfaChallenge` y el login
    se completa en `POST /auth/2fa/login` con el código. Antes la 2FA se podía
    activar y el login la ignoraba.
    """
    # Extract IP and user-agent from request
    client_ip = _client_ip(request)  # B11: la del cliente, no la del proxy
    user_agent = request.headers.get("user-agent", "")

    # OAuth2PasswordRequestForm's `username` field carries the user's email.
    # 43.2: sin espacios y en minúsculas, como se guarda desde el registro.
    email = form_data.username.strip().lower()

    # Check if account is locked out
    is_locked = await check_lockout(email, client_ip, db)
    if is_locked:
        # S-6: el intento rechazado por el bloqueo NO se registra como fallo. No comprobó
        # ninguna contraseña, y contarlo alargaba la espera: con un intento por minuto de un
        # tercero (o de la propia víctima) la cuenta no se desbloqueaba nunca.
        await log_audit_event(
            None,
            "login_lockout",
            ip=client_ip,
            user_agent=user_agent,
            result="blocked",
            db=db,
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Account temporarily locked due to too many failed login attempts",
        )

    user = await _user_by_email(db, email)

    # Always call verify_password to prevent timing-based user enumeration (ASVS V2.2).
    # OAuth-only accounts have hashed_password=None — treat as wrong password.
    hash_to_check = (user.hashed_password if user is not None and user.hashed_password else _DUMMY_HASH)
    password_ok = verify_password(form_data.password, hash_to_check)

    if user is None or not password_ok:
        # Record failed attempt
        await record_login_attempt(email, client_ip, False, db)
        await log_audit_event(
            None,
            "login_failed",
            ip=client_ip,
            user_agent=user_agent,
            result="failed",
            db=db,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # B2: aquí solo se pregunta; la cuenta se recupera en `complete_login`,
    # con el segundo factor ya comprobado.
    if not user.is_active and not await account_deletion.can_restore(db, user):
        await log_audit_event(
            user.id,
            "login_failed",
            ip=client_ip,
            user_agent=user_agent,
            result="failed",
            error_message="Inactive user",
            db=db,
        )
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")

    if await user_has_2fa(user.id, db):
        # Contraseña correcta, pero sin código no hay sesión. No se registra el
        # intento como bueno: el bloqueo progresivo sigue contando hasta el código.
        await log_audit_event(
            user.id, "login_mfa_required", ip=client_ip, user_agent=user_agent,
            result="pending", db=db,
        )
        return MfaChallenge(mfa_token=create_mfa_token(user.id, jwt_version=user.jwt_version))

    return await complete_login(user, email, client_ip, user_agent, response, db)


@router.post("/refresh", response_model=Token)
async def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> Token:
    """Refresh access token using refresh token. Includes audit logging."""
    from app.core.cookies import REFRESH_COOKIE

    client_ip = _client_ip(request)  # B11: la del cliente, no la del proxy
    user_agent = request.headers.get("user-agent", "")

    refresh_tok = (payload.refresh_token if payload and payload.refresh_token else None)
    if not refresh_tok:
        refresh_tok = request.cookies.get(REFRESH_COOKIE)
    if not refresh_tok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")
    token_data = verify_token(refresh_tok, expected_type="refresh")
    if not token_data.sid:
        await log_audit_event(
            None,
            "refresh_failed",
            ip=client_ip,
            user_agent=user_agent,
            result="failed",
            error_message="Refresh token missing session id",
            db=db,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")


    try:
        user_id = uuid.UUID(token_data.sub) if token_data.sub else None
    except ValueError:
        user_id = None
    if user_id is None:
        await log_audit_event(
            None,
            "refresh_failed",
            ip=client_ip,
            user_agent=user_agent,
            result="failed",
            error_message="Invalid refresh token",
            db=db,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        await log_audit_event(
            user_id,
            "refresh_failed",
            ip=client_ip,
            user_agent=user_agent,
            result="failed",
            error_message="User not found or inactive",
            db=db,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    # S.1: un refresh token emitido antes de un cambio de contraseña o de "cerrar
    # sesión en todos los dispositivos" (ambos suben jwt_version) seguía siendo
    # válido aquí y volvía a dar acceso — el mismo chequeo que ya hace /2fa/login
    # con el mfa_token, que a este endpoint le faltaba. Activar la 2FA NO sube
    # jwt_version (decisión del dueño pendiente: S-4); este comentario decía lo contrario.
    if token_data.jvs != user.jwt_version:
        await log_audit_event(
            user.id,
            "refresh_failed",
            ip=client_ip,
            user_agent=user_agent,
            result="failed",
            error_message="Refresh token revoked (jwt_version mismatch)",
            db=db,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    # B8: un refresh de una sesión revocada (Ajustes → Sesiones) ya no da tokens.
    if not await session_is_live(user.id, token_data.sid, db):
        await log_audit_event(
            user.id,
            "refresh_failed",
            ip=client_ip,
            user_agent=user_agent,
            result="failed",
            error_message="Session revoked",
            db=db,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    sid = uuid.UUID(token_data.sid) if token_data.sid else None
    if sid is not None:
        # Revisión adversaria: nadie movía `last_activity`. La purga de 90 días
        # (`purge_security_logs`) borraba la sesión de quien la usa a diario (y
        # con ella su token), y el tope de 5 sesiones cerraba la más usada.
        await db.execute(
            update(UserSession).where(UserSession.id == sid).values(last_activity=datetime.now(UTC))
        )

    # S-3: el refresh se cambia por otro en cada uso. Reutilizar uno ya rotado cierra la sesión.
    jti: str | None = None
    if sid is not None:
        verdict, jti = await rotate_refresh_jti(sid, token_data.jti, db)
        if verdict == "reuse":
            await log_audit_event(
                user.id,
                "refresh_reuse_detected",
                ip=client_ip,
                user_agent=user_agent,
                result="blocked",
                error_message="Refresh token reused; session revoked",
                db=db,
            )
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    # Log token refresh
    await log_audit_event(
        user.id,
        "refresh_token_issued",
        ip=client_ip,
        user_agent=user_agent,
        result="success",
        db=db,
    )

    token = Token(
        access_token=create_access_token(user.id, jwt_version=user.jwt_version, sid=sid),
        refresh_token=create_refresh_token(user.id, jwt_version=user.jwt_version, sid=sid, jti=jti),
    )
    set_auth_cookies(response, token.access_token, token.refresh_token)
    return token


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Logout: revoke current session, clear cookies, and log the event."""
    client_ip = _client_ip(request)  # B11: la del cliente, no la del proxy
    user_agent = request.headers.get("user-agent", "")

    # 41.18: antes de esto, logout solo borraba cookies y registraba el
    # evento — el refresh que ya tuviera el navegador (o cualquier otro
    # cliente con el mismo refresh) seguía dando tokens nuevos hasta sus 30
    # días. Mismo mecanismo que ya usan el cambio de contraseña y su reset
    # (ASVS V3.3): subir `jwt_version` invalida de golpe todo lo emitido
    # antes, access y refresh, porque los dos llevan `jvs` y tanto
    # `get_current_user` como `/auth/refresh` lo comparan contra la columna.
    current_user.jwt_version = current_user.jwt_version + 1
    # B8: lo mismo en la lista de sesiones: subir `jwt_version` las corta todas,
    # así que ninguna debe seguir saliendo como abierta en Ajustes.
    await db.execute(
        update(UserSession)
        .where(UserSession.user_id == current_user.id, UserSession.revoked.is_(False))
        .values(revoked=True)
    )
    await db.commit()

    await log_audit_event(
        current_user.id,
        "logout",
        ip=client_ip,
        user_agent=user_agent,
        result="success",
        db=db,
    )

    clear_auth_cookies(response)
    return {"message": "Logged out successfully"}

@router.get("/me", response_model=UserRead)
async def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.delete("/me/account", status_code=status.HTTP_200_OK)
async def delete_account(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Borrado con 30 días de gracia (19.12): desactiva ya, purga a los 30 días.

    Volver a iniciar sesión dentro de la gracia recupera la cuenta
    (`account_deletion.restore_if_pending`).
    """
    email, name, lang = current_user.email, current_user.display_name, current_user.language
    purge_at = await account_deletion.request_deletion(db, current_user)
    from app.services import email as email_svc

    email_svc.send_account_deletion(email, name, purge_at.date().isoformat(), lang)
    # La cuenta ya no vale (403), pero sin esto el navegador seguía guardando
    # la sesión: «atrás» volvía a Hoy (iPhone del dueño, 2026-10-17).
    clear_auth_cookies(response)
    return {
        "message": (
            "Cuenta desactivada. Se borrará permanentemente en 30 días; "
            "si vuelves a iniciar sesión antes, se recupera."
        ),
        "purge_after": purge_at.isoformat(),
    }


@router.patch("/me", response_model=UserRead, status_code=status.HTTP_200_OK)
async def update_profile(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Update editable profile fields. Only provided fields are changed."""
    if payload.display_name is not None:
        current_user.display_name = payload.display_name
    if payload.avatar_emoji is not None:
        current_user.avatar_emoji = payload.avatar_emoji
    if payload.language is not None:
        current_user.language = payload.language
    if payload.public_profile_opt_in is not None:
        current_user.public_profile_opt_in = payload.public_profile_opt_in
    for field in ("onboarding_experience", "onboarding_goal", "onboarding_weekly_time"):
        value = getattr(payload, field)
        if value is not None:
            setattr(current_user, field, value)
    if payload.target_track_id is not None:
        if await db.get(Track, payload.target_track_id) is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown track")
        current_user.target_track_id = payload.target_track_id
    if payload.target_certification_id is not None:
        cert = await db.get(Track, payload.target_certification_id)
        if cert is None or not cert.is_certification:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown certification")
        current_user.target_certification_id = payload.target_certification_id
    if payload.onboarding_completed and current_user.onboarding_completed_at is None:
        current_user.onboarding_completed_at = datetime.now(UTC)
    if payload.signup_attribution is not None and current_user.signup_source is None:
        a = payload.signup_attribution
        current_user.signup_source, current_user.signup_campaign = attribution.classify(
            utm_source=a.utm_source,
            utm_medium=a.utm_medium,
            utm_campaign=a.utm_campaign,
            referred=a.referred,
        )
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.patch("/me/password", status_code=status.HTTP_200_OK)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Change password — requires current password for confirmation."""
    if current_user.hashed_password is None or not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    current_user.hashed_password = get_password_hash(payload.new_password)
    # Invalidate all existing tokens by bumping the version (ASVS V3.3).
    current_user.jwt_version = current_user.jwt_version + 1
    await db.commit()
    await log_audit_event(
        current_user.id, "password_change", db=db,
    )
    from app.services import email as email_svc

    email_svc.send_security_notice(
        current_user.email, current_user.display_name, "password_changed", current_user.language
    )
    return {"message": "Password changed successfully. Please log in again with your new password."}


@router.post("/verify-email", status_code=status.HTTP_200_OK)
async def verify_email(
    payload: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Consume an email verification link (single-use, 24h TTL).

    0.2: reutilizaba `ResetPasswordRequest` -- que exige `new_password` --
    y por tanto cualquier cliente que mandara solo `{token}` (lo correcto
    aquí, no se cambia ninguna contraseña) recibía un 422 sin tocar la
    lógica de abajo. Nadie lo notó porque no había ni página ni test que
    llamara a este endpoint de verdad.
    """
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    result = await db.execute(
        select(EmailVerificationToken).where(EmailVerificationToken.token_hash == token_hash)
    )
    evt = result.scalar_one_or_none()
    now = datetime.now(UTC)
    if evt is None or evt.used or evt.expires_at.replace(tzinfo=UTC) < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification link",
        )

    # Lock the account before claiming a token. This gives verification and
    # resend the same lock order (user first, token rows second), preventing two
    # different links from racing each other or a concurrent resend.
    result2 = await db.execute(
        select(User).where(User.id == evt.user_id).with_for_update()
    )
    user = result2.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token")

    # Claim only if the token is still unused and unexpired after acquiring the
    # account lock. A link that expires while waiting cannot be redeemed.
    claimed = await db.execute(
        update(EmailVerificationToken)
        .where(
            EmailVerificationToken.id == evt.id,
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used.is_(False),
            EmailVerificationToken.expires_at > now,
        )
        .execution_options(synchronize_session=False)
        .values(used=True)
    )
    if claimed.rowcount != 1:  # type: ignore[attr-defined]
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification link",
        )
    verified_now = await db.execute(
        update(User)
        .where(User.id == user.id, User.email_verified.is_(False))
        .values(email_verified=True)
    )
    first_time = verified_now.rowcount == 1  # type: ignore[attr-defined]
    # The first successful verification consumes every sibling link. The user
    # row lock makes this safe against concurrent verification/resend requests.
    await db.execute(
        update(EmailVerificationToken)
        .where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used.is_(False),
        )
        .values(used=True)
    )
    await db.commit()
    await db.refresh(user)
    if first_time:
        # 45.2 (ADR-66 E2): la bienvenida sale al verificar, una sola vez.
        from app.services import email as email_svc

        email_svc.send_welcome(to=user.email, name=user.display_name, lang=user.language)
    return {"message": "Email verified. You now have full access."}


class ResendVerificationRequest(BaseModel):
    email: str


def require_outbound_email() -> None:
    """H.30: in production with no provider, the `log` fallback sends nothing.

    Registration, verification resend and password-reset flows must not claim
    an email will arrive when the only effective provider is the log fallback.
    The check depends only on server configuration, never on the email asked
    for, so it reveals nothing about which accounts exist.
    """
    from app.core.config import settings
    from app.services import email as email_svc

    if settings.ENVIRONMENT == "production" and email_svc.resolve_provider() == "log":
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="email_not_configured")


@router.post("/resend-verification", status_code=status.HTTP_200_OK)
async def resend_verification(
    payload: ResendVerificationRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Resend the email verification link (rate limited: max 1 pending token per user)."""
    require_outbound_email()
    user = await _user_by_email(db, payload.email)

    if user and user.is_active and not user.email_verified:
        await send_verification_link(db, user)

    return {"message": "If that email is registered and unverified, a new link has been sent."}


async def send_verification_link(db: AsyncSession, user: User) -> bool:
    """Invalida los enlaces sin usar y manda uno nuevo de 24 h.

    La usan «reenviar» del alumno y la acción del back-office (44.2). El bloqueo
    por usuario serializa reenvíos concurrentes en PostgreSQL: solo queda vigente
    el último token emitido. El estado se refresca tras el lock para no emitir
    un enlace si una verificación concurrente ya completó la cuenta.
    """
    locked = await db.scalar(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked is None or not locked.is_active or locked.email_verified:
        return False
    user = locked
    await db.execute(
        update(EmailVerificationToken)
        .where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used.is_(False),
        )
        .values(used=True)
    )

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    evt = EmailVerificationToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(hours=24),
    )
    db.add(evt)
    await db.commit()
    from app.services import email as email_svc
    email_svc.send_email_verification(
        to=user.email, name=user.display_name, token=raw_token, lang=user.language
    )
    return True


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Request a password reset. Always returns 200 to prevent user enumeration."""
    require_outbound_email()
    user = await _user_by_email(db, payload.email)

    if user and user.is_active:
        # A reset link supersedes every older outstanding link for this account.
        # Locking the user serializes two simultaneous forgot-password requests
        # on PostgreSQL, so only the newest issued token remains usable.
        await db.execute(select(User.id).where(User.id == user.id).with_for_update())
        await db.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.used.is_(False),
            )
            .values(used=True)
        )
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        expires_at = datetime.now(UTC) + timedelta(hours=1)

        prt = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        db.add(prt)
        await db.commit()

        from app.services import email as email_svc
        email_svc.send_password_reset(
            to=user.email,
            name=user.display_name,
            token=raw_token,
            lang=user.language,
        )

    return {"message": "If that email is registered, a reset link has been sent."}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Consume a password-reset token (single-use, expires in 1h) and set a new password."""
    if len(payload.new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must be at least 8 characters",
        )

    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    result = await db.execute(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    prt = result.scalar_one_or_none()

    now = datetime.now(UTC)
    if prt is None or prt.used or prt.expires_at.replace(tzinfo=UTC) < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    # Serialize every reset for one account. On PostgreSQL this prevents two
    # different still-valid links from being redeemed concurrently.
    result2 = await db.execute(
        select(User).where(User.id == prt.user_id).with_for_update()
    )
    user = result2.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    # Claim the token with a conditional UPDATE instead of relying on the
    # earlier SELECT. A concurrent/replayed request can only win once.
    claimed = await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.id == prt.id,
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used.is_(False),
            PasswordResetToken.expires_at > now,
        )
        .execution_options(synchronize_session=False)
        .values(used=True)
    )
    if claimed.rowcount != 1:  # type: ignore[attr-defined]
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    # A successful reset invalidates every other outstanding link as well.
    await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.id != prt.id,
            PasswordResetToken.used.is_(False),
        )
        .values(used=True)
    )
    user.hashed_password = get_password_hash(payload.new_password)
    # Invalidate all existing sessions and refresh tokens (ASVS V3.3).
    user.jwt_version = user.jwt_version + 1
    await db.commit()
    from app.services import email as email_svc

    email_svc.send_security_notice(user.email, user.display_name, "password_changed", user.language)

    return {"message": "Password updated. You can now log in with your new password."}




