"""Per-skill BKT parameters (BUILD-08, gap G1).

The table persists the parameter set used by the BKT engine. At application
startup, `main.py` schedules `load_registry()` to populate the process-wide
`BKTModel`; quiz/evidence paths also call `ensure_params()` before applying an
update, so a skill absent from the startup snapshot is loaded or derived on
demand.

`source="prior"` derives `p_g` and `p_s` from the skill's question population;
`p_l0` and `p_t` remain documented defaults because content metadata cannot
estimate learner-level parameters. `source="calibrated"` is supported by the
schema and protected from prior refreshes. The new dry-run-first calibration
pipeline fits p_l0 and p_t from explicitly assistance-free contiguous practice
sequences, uses a user-level holdout, and promotes only after a measurable
holdout gain. New study/review sessions set `assistance_audit_version=1`.
The answer path reads server-owned `LearningAssistanceEvent` records for the
learner/question up to the answer-request receipt time and freezes the result
in `Response.engine_transition_snapshot`. Tutor deliveries are recorded only
after a real, non-degraded explanation is returned. The current UI has no
separate hint/solution delivery routes; any future such surface must write its
own server event before it can be used in a session claiming complete
assistance coverage. Only explicitly captured all-false assistance context is
eligible. Legacy calibrated markers remain unverified until their provenance
fields are present.

For fixed-choice questions, `quiz.guess_rate()` supplies item-specific
probability (true/false: 0.5; multiple choice: 1 / option count), overriding
the skill-level `p_g`. Free-response items use the skill-level value. New
`Response.engine_transition_snapshot` records the effective BKT parameters,
parameter provenance, and per-item guess override needed for replay; legacy
responses without those snapshots remain unreplayable for exact BKT calibration.

- `source="prior"` — derived from the skill's own question population. The
  guess rate (`p_g`) and the slip rate (`p_s`) are item properties, and the
  current implementation computes guessing from question format/options and
  uses `questions.discrimination` to derive slip. It does not read
  `questions.guessing` for BKT derivation (that field is used by IRT placement).
  Fixed-choice answers override skill-level `p_g`; free-response answers use
  the skill-level aggregate. In mixed-format skills, a free-response item can
  therefore inherit a non-zero guessing prior influenced by MCQ items. See
  WCE §34 before changing this policy. The learning rate (`p_t`) and the prior knowledge (`p_l0`) are
  learner properties with no item-level analogue: they stay at the documented
  defaults until response data supports fitting them.
- `source="calibrated"` — fitted from observed responses, once there is
  enough of them (`CALIBRATION_MIN_RESPONSES` / `CALIBRATION_MIN_USERS`).

No row is deleted when a skill disappears: the parameters of a retired skill
are harmless, and keeping them preserves the history of the mastery values
already stored in `user_skill_states`.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.db import Base


class SkillBKTParams(Base):
    """The four BKT probabilities of one skill, plus the two used by the
    explicit "I don't know" observation.

    The `skill_id` is the primary key: one row per skill, no surrogate id,
    so the row cannot outlive its skill (`ON DELETE CASCADE`).
    """

    __tablename__ = "skill_bkt_params"

    skill_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("skills.id", ondelete="CASCADE"),
        primary_key=True,
    )

    # P(L0): prior probability that the learner knows the skill.
    p_l0: Mapped[float] = mapped_column(Float, default=0.1, nullable=False)
    # P(T): probability of learning the skill after one opportunity.
    p_t: Mapped[float] = mapped_column(Float, default=0.2, nullable=False)
    # P(G): probability of guessing correctly without knowing.
    p_g: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    # P(S): probability of slipping (answering wrong despite knowing).
    p_s: Mapped[float] = mapped_column(Float, default=0.1, nullable=False)

    # Used only by the explicit "I don't know" observation, which is a
    # different event from a wrong answer: no guessing took place.
    p_dk_known: Mapped[float] = mapped_column(Float, default=0.05, nullable=False)
    p_dk_unknown: Mapped[float] = mapped_column(Float, default=0.80, nullable=False)

    # "prior" | "calibrated" — where the numbers came from. A row whose
    # source is "prior" is a deterministic function of the content; a row
    # whose source is "calibrated" was fitted from observed answers.
    source: Mapped[str] = mapped_column(String(16), default="prior", nullable=False)

    # Version and provenance for the exact prior/calibration inputs. Legacy
    # rows are explicitly marked unverified by the migration; no history is invented.
    parameter_version: Mapped[str] = mapped_column(
        String(40), default="bkt-params-unverified", nullable=False
    )
    provenance: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    calibration_sample_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    calibration_user_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    calibrated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<SkillBKTParams skill={self.skill_id} p_t={self.p_t:.3f} "
            f"p_g={self.p_g:.3f} p_s={self.p_s:.3f} source={self.source}>"
        )


__all__ = ["SkillBKTParams"]
