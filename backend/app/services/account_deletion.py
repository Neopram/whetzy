"""Borrado de cuenta con 30 días de gracia (ledger 19.12).

Lo que prometen los textos legales publicados (whetzy.com/privacy §4, claves
i18n `legal.privacyP4`; ADR-55) y la pantalla `/delete-account`:

- Pedir el borrado desactiva la cuenta al momento («eliminación suave»).
- Durante 30 días es un periodo de gracia: volver a iniciar sesión la recupera.
- A los 30 días los datos de la cuenta se eliminan de forma permanente.

La solicitud vive en `gdpr_requests` (`request_type="deletion"`), la misma tabla
que ya lista el panel de administración (`/admin/gdpr/deletions`): `pending`
mientras corre la gracia, `cancelled` si el alumno vuelve, `completed` al purgar.

Purgar no borra la fila de `users`: varias tablas la referencian sin
`ON DELETE CASCADE` (registros económicos, de pago y antifraude), y un DELETE
fallaría en Postgres si quedaran esas referencias. En su lugar se borran los
datos personales y de aprendizaje definidos por el servicio y se sustituyen
campos directos de `users` (email, username, nombre y credenciales). Esto es una
seudonimización operativa, no una prueba de anonimización irreversible: los IDs
persistentes de filas económicas, antifraude, solicitudes o auditoría pueden
seguir siendo correlacionables. La matriz `docs/WHETZY_DATA_RETENTION_MATRIX_2026-11-29.md`
registra esas excepciones y las decisiones de retención pendientes.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import Base
from app.models.admin import AdminActionLog, GDPRRequest
from app.models.auth import LoginAttempt
from app.models.newsletter import NewsletterSubscriber
from app.models.user import User
from app.services import account_lifecycle, paddle_billing

logger = logging.getLogger("whetzy")

GRACE_PERIOD = timedelta(days=30)
PURGE_INTERVAL_SECONDS = 6 * 60 * 60
# Clave del lock consultivo del bucle de purga; distinta de la de `periodic`.
PURGE_LOCK_KEY = 290_305

# Datos personales o de aprendizaje del alumno: se borran al purgar. Los hijos
# van antes que sus padres (certificates → mock_exam_attempts) para no depender
# de que la base tenga el CASCADE que declara el modelo.
_OWNED_TABLES: tuple[str, ...] = (
    "certificates",
    "mock_exam_attempts",
    "user_skill_states",
    "user_badges",
    "user_missions",
    "league_entries",
    "lesson_completions",
    "lesson_views",
    "learning_assistance_events",
    "billing_provider_events",
    "experiment_assignments",
    "project_submissions",
    "bootcamp_enrollments",
    "instructor_enrollments",
    "question_reports",
    "tutor_usage",
    "jobs",
    "push_subscriptions",
    "oauth_accounts",
    "refresh_tokens",
    "user_sessions",
    "user_2fa",
    "email_verification_tokens",
    "password_reset_tokens",
    "device_fingerprints",
    "mastery_reports",
)

# Trazas que se conservan pero dejan de apuntar a la persona.
_DETACHED_TABLES: tuple[str, ...] = ("analytics_events", "audit_log", "campaign_clicks")

# Se conservan a propósito: con la fila de `users` anonimizada ya no señalan a
# nadie, y su existencia es obligación contable o es también de otra persona.
# `test_every_table_pointing_at_users_is_classified` exige que toda tabla con
# clave a `users` esté en una de estas listas o en `_purge_user`.
_KEPT_TABLES: dict[str, str] = {
    "certification_purchases": "registro de pago",
    "credit_ledger": "registro económico",
    "credit_expense_caps": "registro económico",
    "paddle_subscriptions": "registro de pago",
    "stripe_customers": "registro de pago",
    "promo_code_redemptions": "registro económico",
    "referral_codes": "registro económico",
    "referrals": "registro económico de dos personas",
    "fraud_review_queue": "antifraude",
    "duels": "también es del otro alumno",
    "gdpr_requests": "prueba de que la solicitud se cumplió",
    # 44.1 (PLAN_BACKOFFICE B6): solo de añadir; es la prueba de qué hizo el
    # titular con cada cuenta, la que promete la política («queda registrado»).
    "admin_action_log": "registro de accesos del titular",
}
_HANDLED_IN_PURGE: frozenset[str] = frozenset(
    {"responses", "study_sessions", "user_blocks", "user_reports", "instructors"}
)


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(ts: datetime) -> datetime:
    """SQLite devuelve fechas sin zona; Postgres, con ella."""
    return ts if ts.tzinfo is not None else ts.replace(tzinfo=UTC)


async def lock_user_for_lifecycle(db: AsyncSession, user_id: uuid.UUID) -> User | None:
    """Acquire the account row before touching its GDPR deletion requests.

    All deletion writers (request, restore, owner cancellation and purge) use
    this lock order: users first, then gdpr_requests. populate_existing refreshes
    objects loaded earlier in the request before decisions are made.
    """
    return await db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def _pending_requests(
    db: AsyncSession, user_id: uuid.UUID, *, for_update: bool = False
) -> list[GDPRRequest]:
    statement = (
        select(GDPRRequest)
        .where(
            GDPRRequest.user_id == user_id,
            GDPRRequest.request_type == "deletion",
            GDPRRequest.status == "pending",
        )
        .order_by(GDPRRequest.created_at.desc(), GDPRRequest.id.desc())
    )
    if for_update:
        statement = statement.with_for_update()
    rows = await db.execute(statement)
    return list(rows.scalars().all())


async def _pending_request(db: AsyncSession, user_id: uuid.UUID) -> GDPRRequest | None:
    rows = await _pending_requests(db, user_id)
    return rows[0] if rows else None


async def request_deletion(db: AsyncSession, user: User) -> datetime:
    """Desactiva la cuenta y abre (o reutiliza) la solicitud de borrado.

    Devuelve la fecha a partir de la cual se purgará. Invalida los tokens
    emitidos (`jwt_version`) para que la sesión abierta deje de valer ya.
    """
    locked_user = await lock_user_for_lifecycle(db, user.id)
    if locked_user is None:
        raise LookupError("user_not_found")
    user = locked_user
    pending = await _pending_request(db, user.id)
    is_new_request = pending is None
    if pending is None:
        pending = GDPRRequest(user_id=user.id, request_type="deletion", status="pending")
        db.add(pending)
        await db.flush()
        await db.refresh(pending)

    # Repeating the request is idempotent: do not bump token versions or ask
    # Paddle to cancel again. If an inconsistent active+pending state is found,
    # restore the local invariant while holding the same account lock.
    if is_new_request or user.is_active:
        user.is_active = False
        user.jwt_version += 1
        await db.execute(
            update(Base.metadata.tables["refresh_tokens"])
            .where(Base.metadata.tables["refresh_tokens"].c.user_id == user.id)
            .values(revoked=True)
        )
    await db.commit()
    if is_new_request and user.paddle_subscription_id and user.subscription_provider == "paddle":
        # Sin más cobros durante la gracia: se cancela al final del periodo ya
        # pagado. Si Paddle no responde, el borrado sigue (queda en el log).
        await paddle_billing.cancel_subscription(user.paddle_subscription_id)
    return _aware(pending.created_at) + GRACE_PERIOD


async def can_restore(db: AsyncSession, user: User, now: datetime | None = None) -> bool:
    """¿Recuperaría `restore_if_pending` esta cuenta? Sin escribir nada.

    El login lo pregunta antes del segundo factor y solo recupera la cuenta en
    `complete_login`, ya pasado el 2FA (B2): una contraseña sola no cancela un
    borrado.
    """
    if user.is_active or user.suspended_at is not None:
        return False
    pending = await _pending_request(db, user.id)
    if pending is None:
        return False
    return _aware(pending.created_at) + GRACE_PERIOD > (now or _now())


async def restore_if_pending(
    db: AsyncSession, user: User, now: datetime | None = None
) -> bool:
    """Si la cuenta está en su periodo de gracia, la recupera y devuelve True.

    Una cuenta suspendida (B1: aunque también tenga un borrado pendiente) o
    cuya gracia ya venció no se toca: devuelve False y el login sigue denegado.
    Solo se llama con el login completo, segundo factor incluido.
    """
    locked_user = await lock_user_for_lifecycle(db, user.id)
    if locked_user is None or locked_user.suspended_at is not None:
        return False
    user = locked_user
    pending_rows = await _pending_requests(db, user.id, for_update=True)
    if not pending_rows:
        return False

    # Re-evaluate the grace period after obtaining the same lock used by purge.
    # This prevents a login that waited behind a purge from restoring stale data.
    now = now or _now()
    latest = pending_rows[0]
    if _aware(latest.created_at) + GRACE_PERIOD <= now:
        return False
    for pending in pending_rows:
        pending.status = "cancelled"
        pending.completed_at = now
    await account_lifecycle.after_deletion_cancelled(db, user)
    await db.commit()
    logger.info("account_deletion_cancelled user=%s", user.id)
    return True


async def _purge_user(db: AsyncSession, user: User, now: datetime) -> None:
    uid = user.id
    tables = Base.metadata.tables

    responses = tables["responses"]
    sessions = tables["study_sessions"]
    await db.execute(
        delete(responses).where(
            responses.c.session_id.in_(select(sessions.c.id).where(sessions.c.user_id == uid))
        )
    )
    await db.execute(delete(sessions).where(sessions.c.user_id == uid))

    # Duels are shared with another learner, so keep the duel row but erase
    # only the purged learner's answers and their private engine snapshots.
    # The opponent's answers and timing remain their own data.
    duels = tables["duels"]
    await db.execute(
        update(duels)
        .where(duels.c.challenger_id == uid)
        .values(challenger_answers=None, challenger_completed_at=None)
    )
    await db.execute(
        update(duels)
        .where(duels.c.opponent_id == uid)
        .values(
            opponent_answers=None,
            opponent_completed_at=None,
            opponent_started_at=None,
        )
    )
    await db.execute(
        update(duels).where(duels.c.winner_id == uid).values(winner_id=None)
    )

    for name in _OWNED_TABLES:
        table = tables[name]
        await db.execute(delete(table).where(table.c.user_id == uid))
    for name in _DETACHED_TABLES:
        table = tables[name]
        await db.execute(update(table).where(table.c.user_id == uid).values(user_id=None))

    # Keep the append-only audit event and its action/result/time, but detach
    # both identity links and erase free-text/payload/IP/request ID that may contain personal
    # data. FK ondelete=SET NULL alone is insufficient because account purge
    # pseudonymizes users instead of physically deleting the row.
    await db.execute(
        update(AdminActionLog)
        .where(
            (AdminActionLog.actor_id == uid)
            | (AdminActionLog.target_user_id == uid)
        )
        .values(
            actor_id=None,
            target_user_id=None,
            reason=None,
            data=None,
            ip=None,
            request_id=None,
        )
    )
    await db.execute(delete(LoginAttempt).where(LoginAttempt.email == user.email))
    # Newsletter subscriptions have no FK to users; the same address is still
    # personal data associated with this deletion request. Match case-insensitively.
    await db.execute(
        delete(NewsletterSubscriber).where(
            func.lower(NewsletterSubscriber.email) == user.email.lower()
        )
    )
    blocks = tables["user_blocks"]
    await db.execute(
        delete(blocks).where((blocks.c.blocker_id == uid) | (blocks.c.blocked_id == uid))
    )
    # Lo que el alumno denunció lo escribió él; lo denunciado sobre él es de
    # moderación y sin la persona ya no identifica a nadie.
    reports = tables["user_reports"]
    await db.execute(delete(reports).where(reports.c.reporter_id == uid))
    # La ficha de instructor la referencian cursos y liquidaciones: se queda la
    # fila y se borra lo que describe a la persona.
    instructors = tables["instructors"]
    await db.execute(
        update(instructors)
        .where(instructors.c.user_id == uid)
        .values(display_name="—", bio=None, avatar_url=None, website=None)
    )

    user.email = f"deleted-{uid.hex}@deleted.invalid"
    user.username = f"deleted_{uid.hex[:16]}"
    user.display_name = "—"
    user.avatar_emoji = "👤"
    user.hashed_password = None
    user.email_verified = False
    user.is_active = False
    # El motivo lo escribió el titular sobre la persona; la fecha no identifica.
    user.suspended_reason = None
    user.jwt_version += 1
    user.stripe_customer_id = None
    user.stripe_subscription_id = None
    user.paddle_subscription_id = None
    user.is_premium = False
    user.subscription_status = None
    user.subscription_tier = None
    user.subscription_expires_at = None
    user.subscription_provider = None
    user.eu_withdrawal_waiver_at = None
    user.last_active = None
    user.last_streak_reminder_at = None
    user.push_streak_enabled = False
    user.leagues_opt_out = True
    user.public_profile_opt_in = False
    user.onboarding_experience = None
    user.onboarding_goal = None
    user.onboarding_weekly_time = None
    user.target_track_id = None
    user.signup_source = None
    user.signup_campaign = None
    user.total_xp = 0
    user.level = 1
    user.current_streak = 0
    user.max_streak = 0


async def purge_due(db: AsyncSession, now: datetime | None = None) -> int:
    """Purga las cuentas cuya gracia venció. Devuelve cuántas purgó.

    Idempotente y segura con varios procesos a la vez: una solicitud ya
    `completed` no se vuelve a tocar, y cada cuenta va en su propio savepoint
    para que un fallo en una no deje a medias ni bloquee a las demás.
    """
    now = now or _now()
    cutoff = now - GRACE_PERIOD
    user_ids = (
        await db.execute(
            select(GDPRRequest.user_id)
            .where(
                GDPRRequest.request_type == "deletion",
                GDPRRequest.status == "pending",
            )
            .distinct()
        )
    ).scalars().all()

    purged = 0
    for user_id in user_ids:
        try:
            async with db.begin_nested():
                # Match request/restore ordering: lock the account first, then
                # re-read and lock its pending GDPR rows. The initial candidate
                # list is only a hint and may be stale by the time we get here.
                user = await lock_user_for_lifecycle(db, user_id)
                if user is None:
                    continue
                pending_rows = await _pending_requests(db, user_id, for_update=True)
                if not pending_rows:
                    continue
                latest = pending_rows[0]
                if _aware(latest.created_at) > cutoff:
                    continue

                await _purge_user(db, user, now)
                # Clean up historical duplicate pending rows as one lifecycle
                # transition, so a second candidate can never purge twice.
                for request in pending_rows:
                    request.status = "completed"
                    request.completed_at = now
        except Exception:  # una cuenta rota no puede frenar el resto
            logger.exception("account_purge_failed user=%s", user_id)
            continue
        purged += 1
        logger.info("account_purged user=%s", user_id)
    await db.commit()
    return purged


async def account_purge_loop(
    db_factory: Callable[..., Any], interval_seconds: int = PURGE_INTERVAL_SECONDS
) -> None:
    """Bucle de fondo: purga lo vencido cada `interval_seconds`.

    No depende de APScheduler (no está instalado en producción: el log de
    arranque lo avisa). Cada worker de gunicorn corre el suyo, pero solo uno
    entra en cada vuelta: el lock consultivo de Postgres (B6, la misma pieza que
    `periodic`, con su propia clave). `purge_due` sigue siendo idempotente.
    """
    from app.services.periodic import _try_lock, _unlock

    while True:
        try:
            async with db_factory() as lock_db:
                if await _try_lock(lock_db, PURGE_LOCK_KEY):
                    try:
                        async with db_factory() as db:
                            count = await purge_due(db)
                        if count:
                            logger.info("account_purge_loop purged=%d", count)
                    finally:
                        await _unlock(lock_db, PURGE_LOCK_KEY)
                await lock_db.commit()
            await asyncio.sleep(interval_seconds)
        except asyncio.CancelledError:
            break
        except Exception:  # el bucle sobrevive a cualquier error
            logger.exception("account_purge_loop error")
            await asyncio.sleep(interval_seconds)
