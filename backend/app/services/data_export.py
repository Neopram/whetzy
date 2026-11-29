"""Exportación RGPD completa (art. 15 y 20; P0-C, 2026-11-01).

Antes la exportación sacaba seis apartados a mano (perfil, estados de skill,
sesiones, respuestas, insignias y reportes de preguntas) y dejaba fuera unas
treinta tablas con datos del alumno: compras, créditos, simulacros,
certificados, sesiones abiertas, avisos… Ahora recorre **toda tabla con clave
a `users`** según la clasificación de abajo, y un test
(`test_every_user_table_is_classified_for_export`) exige que una tabla nueva
entre en `EXPORTED` o en `EXCLUDED` antes de que la suite pase.

Qué no sale nunca, aunque esté en una tabla exportada:

- secretos: el hash de la contraseña, el secreto TOTP y los códigos de
  respaldo, el hash de cada token, las claves de los avisos push;
- datos de terceros: quién reportó o bloqueó al alumno; en `admin_action_log`
  se omiten IDs, IP, request ID y payload JSON de terceros, y también la nota
  actor-side que pudiera describir a otra persona (art. 15.4).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Table, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import Base
from app.models.admin import GDPRRequest
from app.models.auth import LoginAttempt
from app.models.session import Response as QuizResponse
from app.models.session import StudySession
from app.models.user import User

EXPORT_VERSION = 4

# Columnas que no salen de ninguna tabla: credenciales o claves, no datos sobre
# la persona (ASVS V8.3). El perfil sale de `users` sin la contraseña.
SECRET_COLUMNS: frozenset[str] = frozenset(
    {"hashed_password", "secret_key", "backup_codes", "token_hash", "p256dh", "auth"}
)


@dataclass(frozen=True)
class Rule:
    """Cómo sale una tabla: por qué columnas es del alumno y qué se quita.

    `drop` quita columnas solo en las filas que llegan por esa columna: un
    reporte que hizo el alumno sale entero; uno sobre él, sin quién lo hizo."""

    match: tuple[str, ...] = ("user_id",)
    drop: dict[str, frozenset[str]] = field(default_factory=dict)


EXPORTED: dict[str, Rule] = {
    name: Rule()
    for name in (
        "analytics_events", "audit_log", "billing_provider_events", "bootcamp_enrollments", "campaign_clicks",
        "certificates", "certification_purchases", "credit_expense_caps", "credit_ledger",
        "email_verification_tokens", "experiment_assignments", "gdpr_requests",
        "instructor_enrollments", "instructors", "jobs", "learning_assistance_events", "league_entries",
        "lesson_completions", "lesson_views", "mastery_reports", "mock_exam_attempts",
        "oauth_accounts", "paddle_subscriptions", "password_reset_tokens",
        "project_submissions", "promo_code_redemptions", "push_subscriptions",
        "question_reports", "referral_codes", "refresh_tokens", "stripe_customers",
        "study_sessions", "tutor_usage", "user_2fa", "user_badges", "user_missions",
        "user_sessions", "user_skill_states",
    )
}
EXPORTED |= {
    # Ledger mínimo de proveedores: se exporta al titular, pero se omite la FK
    # interna user_id porque el apartado tables ya está dentro de su export.
    "billing_provider_events": Rule(drop={"user_id": frozenset({"user_id"})}),
    # Un duelo y un referido son de dos personas; el otro solo aparece por su id.
    "duels": Rule(
        match=("challenger_id", "opponent_id"),
        drop={
            "challenger_id": frozenset({"opponent_answers", "opponent_completed_at", "opponent_started_at"}),
            "opponent_id": frozenset({"challenger_answers", "challenger_completed_at"}),
        },
    ),
    "referrals": Rule(match=("referrer_id", "referred_id")),
    # Los bloqueos que hizo el alumno; los que le hicieron dirían quién (art. 15.4).
    "user_blocks": Rule(match=("blocker_id",)),
    "user_reports": Rule(
        match=("reporter_id", "reported_id"),
        drop={"reported_id": frozenset({"reporter_id", "resolved_by_id"})},
    ),
    # Lo que el titular hizo con su cuenta, sin el id ni la IP del titular.
    "admin_action_log": Rule(
        match=("actor_id", "target_user_id"),
        drop={
            # Actor-side notes may describe another learner or contain internal support context.
            "actor_id": frozenset({
                "actor_id", "target_user_id", "ip", "request_id", "reason", "data",
            }),
            # For the affected learner, keep the reason about their own case only.
            "target_user_id": frozenset({
                "actor_id", "target_user_id", "ip", "request_id", "data",
            }),
        },
    ),
}

# Tablas con clave a `users` que no salen, con su motivo. Las antifraude son
# una decisión del titular (art. 23.1 RGPD permite limitar el acceso para
# prevenir fraude); hasta que la tome, no salen y lo dice el propio fichero.
EXCLUDED: dict[str, str] = {
    "device_fingerprints": "antifraude: huellas de dispositivo e IP (pendiente de decisión del titular)",
    "fraud_review_queue": "antifraude: revisión de referidos (pendiente de decisión del titular)",
}

# Apartados de la versión 1, que se conservan con su nombre: el contrato de
# `GET /export/data` no pierde ninguna clave.
_LEGACY_SECTIONS: dict[str, str] = {
    "skill_states": "user_skill_states",
    "study_sessions": "study_sessions",
    "badges": "user_badges",
    "question_reports": "question_reports",
}


def _serialize(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _serialize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize(v) for v in value]
    if isinstance(value, (uuid.UUID, Decimal)):
        return str(value)
    return str(value)


def user_tables() -> dict[str, list[str]]:
    """Toda tabla con clave a `users.id` → sus columnas que apuntan a `users`."""
    users = Base.metadata.tables["users"]
    out: dict[str, list[str]] = {}
    for table in Base.metadata.tables.values():
        cols = sorted({fk.parent.name for fk in table.foreign_keys if fk.column.table is users})
        if cols:
            out[table.name] = cols
    return out


async def _rows(db: AsyncSession, table: Table, rule: Rule, user_id: uuid.UUID) -> list[dict[str, Any]]:
    seen: dict[Any, dict[str, Any]] = {}
    for col in rule.match:
        result = await db.execute(select(table).where(table.c[col] == user_id))
        drop = SECRET_COLUMNS | rule.drop.get(col, frozenset())
        for row in result.mappings():
            key = tuple(row[c.name] for c in table.primary_key.columns) or id(row)
            data = {k: _serialize(v) for k, v in row.items() if k not in drop}
            # La misma fila por dos columnas (p. ej. se reportó a sí mismo): la
            # versión con menos columnas, la más prudente.
            if key not in seen or len(data) < len(seen[key]):
                seen[key] = data
    return list(seen.values())


async def build_export(db: AsyncSession, user: User) -> dict[str, Any]:
    tables = Base.metadata.tables
    by_table = {
        name: await _rows(db, tables[name], rule, user.id) for name, rule in sorted(EXPORTED.items())
    }

    profile = {
        c.name: _serialize(getattr(user, c.key))
        for c in User.__table__.columns
        if c.name not in SECRET_COLUMNS
    }

    session_ids = select(StudySession.id).where(StudySession.user_id == user.id)
    responses = [
        {c.name: _serialize(getattr(r, c.key)) for c in QuizResponse.__table__.columns}
        for r in (
            await db.execute(select(QuizResponse).where(QuizResponse.session_id.in_(session_ids)))
        ).scalars()
    ]
    # Los intentos de inicio de sesión no tienen clave a `users`: van por el correo.
    attempts = [
        {c.name: _serialize(getattr(a, c.key)) for c in LoginAttempt.__table__.columns}
        for a in (
            await db.execute(select(LoginAttempt).where(LoginAttempt.email == user.email))
        ).scalars()
    ]

    payload: dict[str, Any] = {"profile": profile, "responses": responses}
    for section, table in _LEGACY_SECTIONS.items():
        payload[section] = by_table.pop(table)
    # La suscripción al boletín tampoco tiene clave a `users`: va por el correo.
    from app.models.newsletter import NewsletterSubscriber

    newsletter = [
        {c.name: _serialize(getattr(n, c.key)) for c in NewsletterSubscriber.__table__.columns}
        for n in (
            await db.execute(
                select(NewsletterSubscriber).where(
                    func.lower(NewsletterSubscriber.email) == user.email.lower()
                )
            )
        ).scalars()
    ]
    payload["tables"] = {**by_table, "login_attempts": attempts, "newsletter_subscribers": newsletter}
    payload["export_meta"] = {
        "version": EXPORT_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "sections": {section: table for section, table in _LEGACY_SECTIONS.items()},
        "excluded_tables": EXCLUDED,
        # Sin nombres de columna: la prueba de que no salen es que no aparecen.
        "never_exported": "credenciales: contraseña, secreto y códigos de la 2FA, tokens, claves de avisos push",
    }
    return payload


async def record_export(db: AsyncSession, user: User) -> None:
    """Queda constancia de cada exportación (art. 5.2, responsabilidad proactiva)."""
    now = datetime.now(UTC)
    db.add(GDPRRequest(user_id=user.id, request_type="export", status="completed", completed_at=now))
    await db.commit()
