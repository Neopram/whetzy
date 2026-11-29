"""Study sessions and individual question responses.

Responses are an event log used by adaptive models and offline analysis.
New rows can carry immutable question, result and engine-transition snapshots,
including exact BKT/Elo/FSRS inputs and outputs. Response time remains
client-reported, and tutor/hint/solution assistance is not yet fully captured;
calibration must therefore use only explicitly eligible, contiguous practice
sequences and must not interpret assisted answers as unassisted evidence.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.db import Base


class StudySession(Base):
    __tablename__ = "study_sessions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    questions_answered: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    xp_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_combo: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    mode: Mapped[str] = mapped_column(String(20), default="study", nullable=False)

    # Alcance con el que se abrió la sesión. La siguiente pregunta se elige
    # dentro de él; sin guardarlo aquí, la primera respetaba el track y las
    # demás salían de cualquier sitio.
    track_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    skill_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Hoy por dominios (2026-10-26): «Practicar» en un módulo o en un dominio del
    # examen. Sin guardarlos aquí pasaba lo mismo que con track_id: la primera
    # pregunta respetaba el alcance y `submit_answer` lo perdía desde la segunda.
    # Sin FK, como las dos columnas de arriba: es el alcance pedido, no una relación.
    module_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    domain_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # La pregunta que quiz o placement acaba de servir — la única que sus
    # endpoints de respuesta deben aceptar. None cuando no queda ninguna por
    # responder. Se actualiza al siguiente ítem tras cada respuesta, así que
    # una pregunta consumida deja de coincidir sin un contador aparte.
    # 1 means the server-side assistance surfaces are audited for this session.
    # NULL keeps legacy sessions out of unassisted calibration cohorts.
    assistance_audit_version: Mapped[int | None] = mapped_column(Integer, nullable=True)

    current_question_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # 51.5: por qué se sirvió esa pregunta («review/mastery_weighting»,
    # «forced»…); pasa a `Response.selection_policy` al responderla.
    current_selection: Mapped[str | None] = mapped_column(String(48), nullable=True)
    # Exact learner-facing + private grading contract for the pending item.
    # NULL is legacy/unverifiable; never create this at submit time.
    current_question_snapshot: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)

    responses: Mapped[list[Response]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="Response.created_at"
    )

    @property
    def is_active(self) -> bool:
        return self.ended_at is None


class Response(Base):
    __tablename__ = "responses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[str] = mapped_column(
        ForeignKey("questions.id", ondelete="RESTRICT", name="responses_question_id_fkey"), nullable=False, index=True
    )
    correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    grade: Mapped[int] = mapped_column(Integer, nullable=False)  # FSRS grade 1-4
    # Client-reported duration from the quiz request; not independently timed
    # or integrity-verified by the server. Do not treat as trusted telemetry.
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Which content_version of the question was active when this response was
    # recorded. Lets analytics distinguish answers to v1 from answers to v2.
    question_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    # Exact delivery snapshot copied from StudySession when the answer is accepted.
    question_snapshot: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    # Complete API result for exact event_id retries; NULL on legacy responses.
    result_snapshot: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    # Exact BKT/Elo/FSRS parameters and pre/post transition for reproducible audit.
    engine_transition_snapshot: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)

    # True when the learner pressed "I don't know" instead of answering. Kept
    # apart from `correct=False` so accuracy can be reported honestly and so
    # the BKT posterior can use the unambiguous likelihood (see bkt.update_unknown).
    declared_unknown: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, server_default="false"
    )

    event_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True, unique=True, index=True
    )

    # Per-response snapshots for calibration audit (32.0).
    p_known_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    p_known_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    elo_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    elo_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    expected_p: Mapped[float | None] = mapped_column(Float, nullable=True)
    # 51.5: lo que hará falta el día que haya datos para evaluar el motor
    # fuera de línea: la política que eligió la pregunta y la R de FSRS de la
    # skill justo antes de responder (None si aún no tenía repaso).
    selection_policy: Mapped[str | None] = mapped_column(String(48), nullable=True)
    fsrs_r_before: Mapped[float | None] = mapped_column(Float, nullable=True)

    session: Mapped[StudySession] = relationship(back_populates="responses")
