"""Per-skill BKT parameters (BUILD-08, gap G1).

`BKTModel.set_params()` has existed since the adaptive engine was written, but
nothing ever called it: every skill used the same defaults
(`p_l0=0.1, p_t=0.2, p_g=0.25, p_s=0.1`), so the per-skill parameterisation
was dead code and `get_params()` always fell through to `default_params`.

This table persists the parameters so the engine reads them from the database
instead of from a constant in the code. `app/services/engine/bkt_params.py`
fills it:

- `source="prior"` — derived from the skill's own question population. The
  guess rate (`p_g`) and the slip rate (`p_s`) are item properties, and the
  database already holds calibrated item parameters (`questions.guessing`,
  `questions.discrimination`), so the prior is computed from real data rather
  than assumed. The learning rate (`p_t`) and the prior knowledge (`p_l0`) are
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

from sqlalchemy import DateTime, Float, ForeignKey, String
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
