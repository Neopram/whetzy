"""JWT authentication: token creation/verification, password hashing,
and the `get_current_user` FastAPI dependency.
Also includes auth hardening: lockout, refresh rotation, sessions, 2FA, audit logging.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.models.user import User
from app.schemas.user import TokenPayload

logger = logging.getLogger("whetzy.security")

# bcrypt directo, sin passlib. passlib 1.7.4 (sin mantenimiento desde 2020) no
# arranca con bcrypt 5: lee `bcrypt.__about__`, que ya no existe, y su prueba del
# «wrap bug» hashea 255 bytes, que bcrypt 5 rechaza. El despliegue de `master` del
# 2026-10-02 (be9bb1a, Dependabot #76) entró en bucle de caídas por eso.
# Compatible con los hashes que ya hay: passlib usaba el mismo formato ($2b$, 12
# rondas) y truncaba en silencio a 72 bytes; aquí se trunca igual a propósito.
_BCRYPT_ROUNDS = 12
_BCRYPT_MAX_BYTES = 72


def _secret(password: str) -> bytes:
    return password.encode("utf-8")[:_BCRYPT_MAX_BYTES]


# Dummy hash for constant-time comparison when no user is found (ASVS V2.2 timing attack).
_DUMMY_HASH = bcrypt.hashpw(_secret("dummy-password-for-timing-safety"), bcrypt.gensalt(_BCRYPT_ROUNDS)).decode()

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/login", auto_error=False
)

TokenType = Literal["access", "refresh", "unsubscribe", "mfa"]


# --------------------------------------------------------------------------
# Password hashing
# --------------------------------------------------------------------------
def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(_secret(password), bcrypt.gensalt(_BCRYPT_ROUNDS)).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(_secret(plain_password), hashed_password.encode("utf-8"))
    except ValueError:  # hash con otro formato o corrupto: no casa, nunca un 500
        return False


# --------------------------------------------------------------------------
# Token creation
# --------------------------------------------------------------------------
def _signing_config() -> tuple[str, str]:
    """Return (key, algorithm) for signing new tokens.

    Uses RS256 when JWT_PRIVATE_KEY is configured, falls back to HS256.
    """
    if settings.JWT_PRIVATE_KEY:
        return settings.JWT_PRIVATE_KEY, "RS256"
    return settings.SECRET_KEY, settings.JWT_ALGORITHM


def _create_token(
    subject: str | uuid.UUID,
    token_type: TokenType,
    expires_delta: timedelta,
    jwt_version: int = 1,
    sid: uuid.UUID | None = None,
    jti: str | None = None,
) -> str:
    now = datetime.now(UTC)
    to_encode: dict[str, Any] = {
        "sub": str(subject),
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": now + expires_delta,
        "jvs": jwt_version,
    }
    # B8 (P0-B): la sesión (`user_sessions`) a la que pertenece el token. Con
    # ella, revocar una sesión cierra esa sesión de verdad; sin `sid` (tokens de
    # antes de este cambio) no hay sesión que mirar y vale hasta que caduque.
    if sid is not None:
        to_encode["sid"] = str(sid)
    if jti is not None:
        to_encode["jti"] = jti
    key, algorithm = _signing_config()
    return jwt.encode(to_encode, key, algorithm=algorithm)


def create_access_token(
    subject: str | uuid.UUID,
    expires_delta: timedelta | None = None,
    jwt_version: int = 1,
    sid: uuid.UUID | None = None,
) -> str:
    delta = expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return _create_token(subject, "access", delta, jwt_version, sid)


def create_unsubscribe_token(subject: str | uuid.UUID) -> str:
    """Token del enlace «darse de baja» de los correos de marketing. Su tipo
    no sirve de sesión: `verify_token` exige el tipo esperado. Dura más que
    cualquier correo que lo lleve."""
    return _create_token(subject, "unsubscribe", timedelta(days=400))


def create_mfa_token(subject: str | uuid.UUID, jwt_version: int = 1) -> str:
    """Segundo paso del login con 2FA: prueba que la contraseña fue correcta,
    vale 5 minutos y solo sirve en `POST /auth/2fa/login` junto a un código.
    No es una sesión: `verify_token` exige el tipo esperado."""
    return _create_token(subject, "mfa", timedelta(minutes=5), jwt_version)


def create_refresh_token(
    subject: str | uuid.UUID,
    expires_delta: timedelta | None = None,
    jwt_version: int = 1,
    sid: uuid.UUID | None = None,
    jti: str | None = None,
) -> str:
    delta = expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return _create_token(subject, "refresh", delta, jwt_version, sid, jti)


# S-3: un refresh viejo sigue valiendo este margen tras rotarse, para dos pestañas o dos
# peticiones que refrescan a la vez con el mismo token. Pasado el margen, reutilizarlo cierra la sesión.
REFRESH_GRACE_SECONDS = 30


async def new_refresh_jti(sid: uuid.UUID, db: AsyncSession) -> str:
    """Abre la cadena de refresh de una sesión recién creada y devuelve el `jti` del primero."""
    from app.models.auth import UserSession

    jti = secrets.token_hex(16)
    await db.execute(
        update(UserSession)
        .where(UserSession.id == sid)
        .values(refresh_jti=jti, prev_refresh_jti=None, refreshed_at=None)
    )
    await db.commit()
    return jti


async def rotate_refresh_jti(
    sid: uuid.UUID, presented: str | None, db: AsyncSession
) -> tuple[Literal["rotated", "grace", "reuse"], str | None]:
    """S-3: cambia el refresh presentado por el siguiente de la cadena de la sesión.

    - `rotated`: era el vigente (o la sesión es anterior a la cadena y aún no tiene `jti`).
      Se guarda uno nuevo y se devuelve para emitirlo.
    - `grace`: era el inmediatamente anterior y la rotación fue hace menos de
      `REFRESH_GRACE_SECONDS`. Se devuelve el vigente, sin rotar otra vez.
    - `reuse`: cualquier otro caso. Se revoca la sesión entera.
    """
    from app.models.auth import UserSession

    nuevo = secrets.token_hex(16)
    ahora = datetime.now(UTC)
    # Un solo UPDATE condicional: dos peticiones con el mismo refresh no pueden rotar las dos.
    vigente = UserSession.refresh_jti.is_(None) if presented is None else UserSession.refresh_jti == presented
    res = await db.execute(
        update(UserSession)
        .where(UserSession.id == sid, UserSession.revoked.is_(False), vigente)
        .values(prev_refresh_jti=UserSession.refresh_jti, refresh_jti=nuevo, refreshed_at=ahora)
    )
    await db.commit()
    if res.rowcount == 1:  # type: ignore[attr-defined]
        return "rotated", nuevo

    fila = (await db.execute(select(UserSession).where(UserSession.id == sid))).scalar_one_or_none()
    if (
        fila is not None
        and not fila.revoked
        and fila.refreshed_at is not None
        and fila.prev_refresh_jti == presented
        and (ahora - _as_utc(fila.refreshed_at)).total_seconds() < REFRESH_GRACE_SECONDS
    ):
        return "grace", fila.refresh_jti
    await db.execute(update(UserSession).where(UserSession.id == sid).values(revoked=True))
    await db.commit()
    return "reuse", None


# --------------------------------------------------------------------------
# Token verification
# --------------------------------------------------------------------------
def _verification_keys() -> list[tuple[str, list[str]]]:
    """Return ordered list of (key, algorithms) to try when verifying.

    RS256 first (if configured), then HS256 fallback for pre-migration tokens.
    """
    keys: list[tuple[str, list[str]]] = []
    if settings.JWT_PUBLIC_KEY:
        keys.append((settings.JWT_PUBLIC_KEY, ["RS256"]))
    keys.append((settings.SECRET_KEY, [settings.JWT_ALGORITHM]))
    return keys


def verify_token(token: str, expected_type: TokenType = "access") -> TokenPayload:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = None
    for key, algorithms in _verification_keys():
        try:
            payload = jwt.decode(token, key, algorithms=algorithms)
            break
        except jwt.PyJWTError:
            continue

    if payload is None:
        raise credentials_exception

    token_data = TokenPayload(**payload)
    if token_data.sub is None or token_data.type != expected_type:
        raise credentials_exception
    return token_data


# --------------------------------------------------------------------------
# FastAPI dependencies
# --------------------------------------------------------------------------
async def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    from app.core.cookies import ACCESS_COOKIE

    if token is None:
        token = request.cookies.get(ACCESS_COOKIE)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data = verify_token(token, expected_type="access")

    try:
        user_id = uuid.UUID(token_data.sub)
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        ) from exc

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )
    # Reject tokens issued before a password change/reset (ASVS V3.3).
    token_jvs = getattr(token_data, "jvs", None)
    if token_jvs is not None and int(token_jvs) != user.jwt_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not await session_is_live(user.id, token_data.sid, db):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def session_is_live(user_id: uuid.UUID, sid: str | None, db: AsyncSession) -> bool:
    """B8: un token con `sid` vale mientras su sesión exista y no esté revocada.

    Sin `sid` devuelve True: los tokens emitidos antes de este cambio no
    nombran sesión y siguen valiendo hasta caducar (30 min el access, 30 días
    el refresh; `jwt_version` los sigue cortando de golpe)."""
    if sid is None:
        # Legacy access tokens may finish their original short lifetime.
        # The refresh endpoint separately rejects sid-less refresh tokens so
        # they cannot mint an endless chain outside session revocation.
        return True
    from app.models.auth import UserSession

    try:
        session_id = uuid.UUID(sid)
    except ValueError:
        return False
    revoked = (
        await db.execute(
            select(UserSession.revoked).where(
                UserSession.id == session_id, UserSession.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    return revoked is not None and not revoked



async def get_optional_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """El usuario si la petición trae una sesión válida; None si no.

    Para endpoints públicos que solo cambian algo cuando sabemos quién pide (el
    cupo Free de lecciones, 39.4). Un token caducado o revocado no convierte una
    lectura pública en un 401: se trata como anónimo.
    """
    try:
        return await get_current_user(request, token, db)
    except HTTPException:
        return None

async def get_current_active_premium_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_premium:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This feature requires a premium subscription",
        )
    return current_user


# --------------------------------------------------------------------------
# Progressive Account Lockout
# --------------------------------------------------------------------------
def _as_utc(value: datetime) -> datetime:
    """Devuelve el datetime en UTC aware.

    Postgres guarda `TIMESTAMPTZ` y asyncpg lo devuelve aware, pero SQLite (la
    suite de tests) y cualquier fila escrita sin zona lo devuelven naive:
    compararlos con `datetime.now(UTC)` reventaba con
    `TypeError: can't compare offset-naive and offset-aware datetimes`.
    """
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


# Los lee también el panel (`/admin/security/lockouts`), para enseñar los
# mismos bloqueos que aplica el login y no otra regla parecida.
LOCKOUT_WINDOW_MINUTES = 15
LOCKOUT_MIN_FAILURES = 5
# S-6: el bloqueo por (correo, IP) no frena a quien reparte los intentos entre IPs.
# El de cuenta suma los fallos de todas las IPs desde el último acceso correcto, con
# umbral alto y espera con tope: frena el reparto sin servir para dejar fuera a la víctima.
ACCOUNT_LOCKOUT_FAILURES = 20
ACCOUNT_LOCKOUT_MAX_DELAY_SECONDS = 60
KNOWN_IP_DAYS = 30


async def check_lockout(email: str, ip: str, db: AsyncSession) -> bool:
    """Check if (email, ip) combo is locked out. Returns True if locked."""
    from app.models.auth import LoginAttempt

    result = await db.execute(
        select(LoginAttempt).where(
            LoginAttempt.email == email,
            LoginAttempt.ip == ip,
            LoginAttempt.success == False,
            LoginAttempt.created_at > datetime.now(UTC) - timedelta(minutes=LOCKOUT_WINDOW_MINUTES),
        ).order_by(LoginAttempt.created_at.desc())
    )
    attempts = result.scalars().all()

    if len(attempts) >= LOCKOUT_MIN_FAILURES:
        # Calculate delay: 5 attempts -> 1s, 6 -> 2s, 7 -> 4s, etc.
        delay_seconds = 2 ** (len(attempts) - 5)
        time_since_last = (datetime.now(UTC) - _as_utc(attempts[0].created_at)).total_seconds()
        if time_since_last < delay_seconds:
            return True

    return await _account_locked(email, ip, db)


async def _account_locked(email: str, ip: str, db: AsyncSession) -> bool:
    """S-6: bloqueo por cuenta, con los fallos de todas las IPs desde el último acceso correcto.

    Una IP desde la que esta cuenta entró bien en los últimos KNOWN_IP_DAYS días queda
    exenta: así quien reparte intentos desde otras IPs no deja fuera a la persona en su
    sitio habitual. Sigue valiendo el bloqueo por pareja correo + IP."""
    from app.models.auth import LoginAttempt

    conocida = (
        await db.execute(
            select(func.count(LoginAttempt.id)).where(
                LoginAttempt.email == email,
                LoginAttempt.ip == ip,
                LoginAttempt.success == True,
                LoginAttempt.created_at > datetime.now(UTC) - timedelta(days=KNOWN_IP_DAYS),
            )
        )
    ).scalar_one()
    if conocida:
        return False

    desde = datetime.now(UTC) - timedelta(minutes=LOCKOUT_WINDOW_MINUTES)
    last_ok = (
        await db.execute(
            select(func.max(LoginAttempt.created_at)).where(
                LoginAttempt.email == email, LoginAttempt.success == True
            )
        )
    ).scalar_one_or_none()
    if last_ok is not None:
        desde = max(desde, _as_utc(last_ok))
    filtro = (
        LoginAttempt.email == email,
        LoginAttempt.success == False,
        LoginAttempt.created_at > desde,
    )
    n, ultimo = (await db.execute(select(func.count(LoginAttempt.id), func.max(LoginAttempt.created_at)).where(*filtro))).one()
    if n < ACCOUNT_LOCKOUT_FAILURES:
        return False
    delay = min(2 ** (n - ACCOUNT_LOCKOUT_FAILURES), ACCOUNT_LOCKOUT_MAX_DELAY_SECONDS)
    return bool((datetime.now(UTC) - _as_utc(ultimo)).total_seconds() < delay)


async def record_login_attempt(email: str, ip: str, success: bool, db: AsyncSession) -> None:
    """Record login attempt; reset lockout on success."""
    from app.models.auth import LoginAttempt

    # `created_at` con el reloj de la app, el mismo que usa `check_lockout`. El
    # `server_default=now()` de SQLite (banco de tests) guarda texto truncado al
    # segundo: con 5 fallos el bloqueo dura 1 s, y si el 6.º intento caía al
    # otro lado de un cambio de segundo salía 400 en vez de 429, al azar
    # (test_2fa_login, nivel 2 del #104, 2026-10-03).
    db.add(LoginAttempt(email=email, ip=ip, success=success, created_at=datetime.now(UTC)))
    await db.commit()

    if success:
        # Clear old failed attempts for this combo
        result = await db.execute(
            select(LoginAttempt).where(
                LoginAttempt.email == email,
                LoginAttempt.ip == ip,
                LoginAttempt.success == False,
            )
        )
        for attempt in result.scalars().all():
            await db.delete(attempt)
        await db.commit()


# --------------------------------------------------------------------------
# Refresh Token Rotation
# --------------------------------------------------------------------------
async def create_opaque_refresh_token(user_id: uuid.UUID, db: AsyncSession) -> tuple[str, uuid.UUID]:
    """Create opaque refresh token; store hash in DB. Returns (token, family_id)."""
    from app.models.auth import RefreshToken

    token = secrets.token_urlsafe(64)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    family_id = uuid.uuid4()

    refresh_token = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        family_id=family_id,
        expires_at=datetime.now(UTC) + timedelta(days=30),
    )
    db.add(refresh_token)
    await db.commit()

    return token, family_id


async def verify_opaque_refresh_token(token: str, db: AsyncSession) -> dict[str, Any]:
    """Verify opaque refresh token; detect replays. Returns {user_id, family_id}."""
    from app.models.auth import RefreshToken

    token_hash = hashlib.sha256(token.encode()).hexdigest()
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    rt = result.scalar_one_or_none()

    if not rt or rt.revoked or _as_utc(rt.expires_at) < datetime.now(UTC):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    return {"user_id": rt.user_id, "family_id": rt.family_id}


async def refresh_token_rotation(
    token: str,
    db: AsyncSession,
    request_ip: str | None = None,
) -> dict[str, str]:
    """Exchange refresh token for new access + refresh token pair.

    Detects replay attacks using family_id tracking.
    Returns {access_token, refresh_token}.
    """
    from app.models.auth import RefreshToken

    # 1. Verify & get user_id, family_id
    payload = await verify_opaque_refresh_token(token, db)
    user_id = payload["user_id"]
    family_id = payload["family_id"]

    # 2. Check for replays in same family
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.family_id == family_id,
            RefreshToken.user_id == user_id,
            RefreshToken.issued_at > datetime.now(UTC) - timedelta(minutes=5),
        )
    )
    replays = result.scalars().all()

    if len(replays) > 1:
        # Replay detected: revoke entire family
        result = await db.execute(
            select(RefreshToken).where(RefreshToken.family_id == family_id)
        )
        for rt in result.scalars().all():
            rt.revoked = True
        await db.commit()

        # Alert user
        await log_audit_event(
            user_id,
            "refresh_replay_attack",
            ip=request_ip,
            result="blocked",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token replay detected; session revoked",
        )

    # 3. Issue new token pair (new opaque refresh, same family)
    new_access = create_access_token(user_id)
    new_refresh_token, _ = await create_opaque_refresh_token(user_id, db)

    # 4. Mark old token as used (revoke)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    old_token = result.scalar_one_or_none()
    if old_token:
        old_token.revoked = True
        await db.commit()

    await log_audit_event(user_id, "refresh_token_issued", ip=request_ip)

    return {"access_token": new_access, "refresh_token": new_refresh_token}


# --------------------------------------------------------------------------
# Session Management
# --------------------------------------------------------------------------
async def create_session(
    user_id: uuid.UUID,
    request_ip: str,
    user_agent: str,
    db: AsyncSession,
) -> uuid.UUID:
    """Create new session; limit to max 5 per user.

    Revokes oldest session if limit exceeded.
    Returns session_id.
    """
    from app.models.auth import UserSession

    fingerprint = hashlib.sha256(f"{user_agent}{request_ip}".encode()).hexdigest()

    # Check active sessions
    result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == user_id,
            UserSession.revoked == False,
            UserSession.last_activity > datetime.now(UTC) - timedelta(days=30),
        )
    )
    active = result.scalars().all()

    if len(active) >= 5:
        # Revoke oldest session
        oldest = min(active, key=lambda s: s.last_activity)
        oldest.revoked = True
        await db.commit()
        await log_audit_event(
            user_id,
            "session_evoked",
            ip=oldest.ip,
            metadata={"evicted_session_id": str(oldest.id)},
            db=db,
        )

    session = UserSession(
        user_id=user_id,
        fingerprint=fingerprint,
        ip=request_ip,
        user_agent=user_agent,
        device_name=parse_user_agent(user_agent),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    await log_audit_event(
        user_id,
        "session_created",
        ip=request_ip,
        user_agent=user_agent,
        metadata={"session_id": str(session.id)},
        db=db,
    )

    return session.id


async def get_user_sessions(user_id: uuid.UUID, db: AsyncSession) -> list[Any]:
    """Get all active sessions for user (not revoked, within 30-day inactivity)."""
    from app.models.auth import UserSession

    result = await db.execute(
        select(UserSession).where(
            UserSession.user_id == user_id,
            UserSession.revoked == False,
        ).order_by(UserSession.last_activity.desc())
    )
    return list(result.scalars().all())


async def revoke_session(
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    db: AsyncSession,
) -> None:
    """Remote logout: revoke session."""
    from app.models.auth import UserSession

    result = await db.execute(
        select(UserSession).where(
            UserSession.id == session_id,
            UserSession.user_id == user_id,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    session.revoked = True
    await db.commit()
    await log_audit_event(
        user_id,
        "session_revoked",
        ip=session.ip,
        metadata={"session_id": str(session.id)},
        db=db,
    )


# --------------------------------------------------------------------------
# Two-Factor Authentication (TOTP)
# --------------------------------------------------------------------------
async def user_has_2fa(user_id: uuid.UUID, db: AsyncSession) -> bool:
    """True si el usuario tiene la verificación en dos pasos activada."""
    from app.models.auth import User2FA

    result = await db.execute(
        select(User2FA.enabled).where(User2FA.user_id == user_id)
    )
    return bool(result.scalar())


async def disable_2fa(user_id: uuid.UUID, code: str, db: AsyncSession) -> bool:
    """Desactiva la 2FA con un código válido (TOTP o de respaldo)."""
    from app.models.auth import User2FA

    if not await verify_2fa(user_id, code, db=db):
        return False
    result = await db.execute(select(User2FA).where(User2FA.user_id == user_id))
    u2fa = result.scalar_one_or_none()
    if u2fa is not None:
        await db.delete(u2fa)
        await db.commit()
    await log_audit_event(user_id, "2fa_disabled")
    return True


async def setup_2fa(user_id: uuid.UUID, db: AsyncSession) -> dict[str, Any]:
    """Generate TOTP secret and backup codes for 2FA setup.

    Returns {qr_uri, backup_codes}.
    Caller must print backup codes to user (never send via email/SMS).
    """
    try:
        import pyotp
    except ImportError:
        raise RuntimeError("pyotp not installed; 2FA unavailable")

    from app.models.auth import User2FA

    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)

    # Get user email for QR code
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    qr_uri = totp.provisioning_uri(name=user.email, issuer_name="Whetzy")

    # Generate 10 one-time backup codes
    backup_codes = [secrets.token_hex(4) for _ in range(10)]
    backup_codes_hash = [hashlib.sha256(code.encode()).hexdigest() for code in backup_codes]

    # Check if 2FA already setup
    existing_2fa = (
        await db.execute(select(User2FA).where(User2FA.user_id == user_id))
    ).scalar_one_or_none()
    if existing_2fa is not None and existing_2fa.enabled:
        # Rehacer el alta pondría `enabled=False`: con una sesión robada se
        # apagaría la 2FA sin código. Para cambiarla, primero se desactiva con uno.
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="2fa_already_enabled")

    if existing_2fa:
        # Update existing 2FA (disabled state)
        existing_2fa.secret_key = secret
        existing_2fa.backup_codes = backup_codes_hash
        existing_2fa.enabled = False
        existing_2fa.last_used = None  # era el paso aceptado del secreto anterior
    else:
        # Create new 2FA record
        u2fa = User2FA(
            user_id=user_id,
            secret_key=secret,
            backup_codes=backup_codes_hash,
            enabled=False,
        )
        db.add(u2fa)

    await db.commit()

    return {
        "qr_uri": qr_uri,
        "secret": secret,
        "backup_codes": backup_codes,
    }


def _matching_totp_step(totp: Any, code: str, now: float) -> int | None:
    """Paso de 30 s al que corresponde `code`, dentro de la ventana ±1 (la misma de `valid_window=1`).

    Se compara en bytes y en tiempo constante: `compare_digest` lanza `TypeError` con un `str` no ASCII."""
    base = int(now // totp.interval)
    given = str(code).encode()
    for step in (base, base - 1, base + 1):
        if hmac.compare_digest(totp.at(step * totp.interval).encode(), given):
            return step
    return None


async def _consume_totp_step(user_id: uuid.UUID, step: int, interval: int, db: AsyncSession) -> bool:
    """Gasta el paso `step`: solo vale si es posterior al último aceptado (RFC 6238 §5.2).

    Un `UPDATE` condicional hace que dos peticiones simultáneas con el mismo código no pasen las dos."""
    from app.models.auth import User2FA

    step_time = datetime.fromtimestamp(step * interval, UTC)
    result = await db.execute(
        update(User2FA)
        .where(User2FA.user_id == user_id, or_(User2FA.last_used.is_(None), User2FA.last_used < step_time))
        .values(last_used=step_time)
    )
    await db.commit()
    return bool(result.rowcount == 1)  # type: ignore[attr-defined]


async def enable_2fa(
    user_id: uuid.UUID, totp_code: str, db: AsyncSession, *, cut_other_sessions: bool = False
) -> bool:
    """Verify TOTP code and enable 2FA.

    S-4: con `cut_other_sessions` el mismo commit que activa la 2FA sube `jwt_version`
    y revoca las sesiones registradas, así no queda la 2FA activa con una sesión
    anterior abierta si algo falla después. El llamador emite la sesión nueva."""
    try:
        import pyotp
    except ImportError:
        raise RuntimeError("pyotp not installed; 2FA unavailable")

    from app.models.auth import User2FA

    result = await db.execute(select(User2FA).where(User2FA.user_id == user_id))
    u2fa = result.scalar_one_or_none()

    if not u2fa:
        return False

    totp = pyotp.TOTP(u2fa.secret_key)

    step = _matching_totp_step(totp, totp_code, time.time())
    if step is None or not await _consume_totp_step(user_id, step, totp.interval, db):
        return False

    u2fa.enabled = True
    if cut_other_sessions:
        from app.models.auth import UserSession

        await db.execute(update(User).where(User.id == user_id).values(jwt_version=User.jwt_version + 1))
        await db.execute(
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked.is_(False))
            .values(revoked=True)
        )
    await db.commit()
    await log_audit_event(user_id, "2fa_enabled")

    return True


async def verify_2fa(
    user_id: uuid.UUID,
    totp_code: str,
    db: AsyncSession,
) -> bool:
    """Verify TOTP code or backup code.

    Returns True if valid.
    Backup codes are one-time use (removed on success).
    """
    try:
        import pyotp
    except ImportError:
        raise RuntimeError("pyotp not installed; 2FA unavailable")

    from app.models.auth import User2FA

    result = await db.execute(select(User2FA).where(User2FA.user_id == user_id))
    u2fa = result.scalar_one_or_none()

    if not u2fa or not u2fa.enabled:
        return False

    totp = pyotp.TOTP(u2fa.secret_key)

    # Try TOTP first. Un código vale una sola vez: el paso debe ser posterior al último aceptado.
    step = _matching_totp_step(totp, totp_code, time.time())
    if step is not None:
        if await _consume_totp_step(user_id, step, totp.interval, db):
            return True
        await log_audit_event(user_id, "2fa_replay_rejected")
        return False

    # Try backup code
    code_hash = hashlib.sha256(totp_code.encode()).hexdigest()
    if code_hash in u2fa.backup_codes:
        # One-time use: remove from list
        remaining = [c for c in u2fa.backup_codes if c != code_hash]
        u2fa.backup_codes = remaining
        await db.commit()
        await log_audit_event(user_id, "2fa_backup_code_used")
        return True

    return False


# --------------------------------------------------------------------------
# Audit Logging
# --------------------------------------------------------------------------
async def log_audit_event(
    user_id: uuid.UUID | None,
    action: str,
    ip: str | None = None,
    user_agent: str | None = None,
    result: str = "success",
    error_message: str | None = None,
    metadata: dict[str, Any] | None = None,
    db: AsyncSession | None = None,
) -> None:
    """Log security-relevant action; immutable append-only.

    No interrumpe el flujo principal si falla, pero deja el error en el log
    (`whetzy.security`). Usa la sesion recibida si la hay.
    """
    from app.models.auth import AuditLog

    try:
        if db is not None:
            audit_entry = AuditLog(
                user_id=user_id,
                action=action,
                ip=ip,
                user_agent=user_agent,
                result=result,
                error_message=error_message,
                event_data=metadata,
            )
            db.add(audit_entry)
            await db.commit()
        else:
            from app.core.db import AsyncSessionLocal

            async with AsyncSessionLocal() as session:
                audit_entry = AuditLog(
                    user_id=user_id,
                    action=action,
                    ip=ip,
                    user_agent=user_agent,
                    result=result,
                    error_message=error_message,
                    event_data=metadata,
                )
                session.add(audit_entry)
                await session.commit()
    except Exception:
        # El audit log no puede tumbar el flujo principal, pero tampoco puede
        # desaparecer en silencio: es una pieza de cumplimiento (22.3).
        logger.exception("audit log failed: action=%s result=%s", action, result)


# --------------------------------------------------------------------------
# Utility Functions
# --------------------------------------------------------------------------
def parse_user_agent(user_agent: str) -> str:
    """Parse user agent into device name (e.g., 'Chrome on Windows')."""
    if not user_agent:
        return "Unknown"

    # Simple parsing; could use user-agents library for more detail
    if "Windows" in user_agent:
        os_name = "Windows"
    elif "Macintosh" in user_agent or "Mac OS" in user_agent:
        os_name = "macOS"
    elif "Linux" in user_agent:
        os_name = "Linux"
    elif "iPhone" in user_agent:
        os_name = "iOS"
    elif "Android" in user_agent:
        os_name = "Android"
    else:
        os_name = "Unknown"

    if "Chrome" in user_agent:
        browser = "Chrome"
    elif "Safari" in user_agent:
        browser = "Safari"
    elif "Firefox" in user_agent:
        browser = "Firefox"
    elif "Edge" in user_agent:
        browser = "Edge"
    else:
        browser = "Unknown"

    return f"{browser} on {os_name}"










