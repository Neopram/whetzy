"""Per-skill BKT parameters: derivation, persistence and registry loading.

BUILD-08, gap G1. `BKTModel.set_params()` existed but nothing ever called it,
so every skill in the product used the same four constants. This module makes
the parameterisation real:

- the parameters live in the database (`skill_bkt_params`), so they survive a
  restart and can be inspected and corrected without a deploy;
- they are derived from data that is already real and already persisted — the
  skill's own questions and their calibrated item parameters — instead of from
  a guess written in the code;
- the engine reads them through `BKTModel.set_params()`, the extension point
  that was always meant to carry them.

What the prior is, and what it is not
-------------------------------------
`p_g` (guessing) and `p_s` (slipping) are properties of the *items* of a
skill: how likely someone who does not know the material is to land on the
right answer, and how likely someone who does know it is to miss it. Both can
be read off the skill's question population, so both are derived.

`p_t` (learning rate) and `p_l0` (prior knowledge) are properties of the
*learner*, not of the items. No item-level measurement can produce them, so
they keep the documented defaults until observed responses support fitting
them (`source="calibrated"`). Inventing a number for them from the question
bank would be a guess dressed as a measurement, and it is not done here.

The slip rate uses the standard 2PL correspondence. For an item with
discrimination `a` and guessing `c`, a learner sitting `MASTERY_MARGIN`
theta units above the item's difficulty answers it wrongly with probability
`(1 - c) * (1 - sigmoid(a * MASTERY_MARGIN))`. With the shipped defaults
(`a = 1`, `c = 0.25`) that is 0.089 — within rounding of the 0.10 the engine
used as a constant for every skill — which is the sanity check that the
derivation reproduces the documented behaviour on the canonical case instead
of replacing it with something new.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bkt import SkillBKTParams
from app.models.content import Question
from app.services.engine.bkt import BKTModel, SkillParams

logger = logging.getLogger("whetzy.bkt_params")


def _parameter_metadata(row: SkillBKTParams) -> dict[str, Any]:
    provenance = row.provenance
    canonical = json.dumps(provenance, sort_keys=True, separators=(",", ":"), default=str) if provenance is not None else ""
    if row.source == "calibrated":
        status = (
            "verified"
            if row.parameter_version == "bkt-calibrated-v1"
            and isinstance(provenance, dict)
            and provenance.get("status") == "verified"
            and row.calibration_sample_size is not None
            and row.calibration_user_count is not None
            and row.calibrated_at is not None
            else "unverified"
        )
    else:
        status = (
            "derived"
            if row.parameter_version == "bkt-content-prior-v1"
            and isinstance(provenance, dict)
            and provenance.get("status") == "derived"
            else "unverified"
        )
    return {
        "parameter_version": row.parameter_version,
        "source": row.source,
        "status": status,
        "provenance_sha256": hashlib.sha256(canonical.encode()).hexdigest() if canonical else None,
        "calibration_sample_size": row.calibration_sample_size,
        "calibration_user_count": row.calibration_user_count,
        "calibrated_at": row.calibrated_at.isoformat() if row.calibrated_at else None,
    }

#: Smallest guess probability a skill may have. A free-response or executable
#: item cannot really be guessed, but "exactly zero" degenerates BKT: with
#: P(G) = 0 a single correct answer already proves mastery. The floor keeps
#: the posterior well-behaved while still treating "no options to guess" as
#: "almost nothing to guess".
P_G_FLOOR = 0.05

#: Ability margin, in theta units, between "knows the skill" and "knows this
#: item". Two theta units is the conventional mastery margin used in item
#: analysis, and it is what makes the derived slip rate land next to the
#: engine's historical constant.
MASTERY_MARGIN = 2.0

#: Bounds for the derived slip rate. Below the lower bound a skill would be
#: unforgiving; above the upper bound a wrong answer would carry almost no
#: information.
P_S_BOUNDS = (0.01, 0.30)

#: Types whose answer cannot be guessed because it is not one of a fixed set
#: of options.
_FREE_RESPONSE_TYPES = frozenset(
    {"fill_blank", "fill_blank_exec", "fix_bug", "sql_exec", "js_exec"}
)


def format_guess_rate(question_type: str, n_options: int | None) -> float:
    """Probability of landing on the right answer without knowing the answer.

    This is the same rule `app.services.quiz.guess_rate` applies per item;
    it lives here so the per-item override and the per-skill prior are
    computed from one authoritative implementation.
    """
    if question_type == "true_false":
        return 0.5
    if n_options is not None and n_options >= 2:
        return 1.0 / n_options
    return 0.0


def slip_rate(guess: float, discrimination: float) -> float:
    """P(S): answering wrong although the learner knows the skill."""
    a = max(0.1, discrimination)
    exponent = max(-20.0, min(20.0, a * MASTERY_MARGIN))
    sigmoid = 1.0 / (1.0 + math.exp(-exponent))
    return (1.0 - guess) * (1.0 - sigmoid)


@dataclass
class SkillPopulation:
    """The question population a prior is computed from.

    Mutable on purpose: it is an accumulator filled while the questions of
    the skill are read.
    """

    skill_id: str
    n_questions: int = 0
    n_free_response: int = 0
    guess_sum: float = 0.0
    slip_sum: float = 0.0
    source_items: list[dict[str, object]] = field(default_factory=list)

    @property
    def mean_guess(self) -> float:
        if self.n_questions == 0:
            return 0.0
        return self.guess_sum / self.n_questions

    @property
    def mean_slip(self) -> float:
        if self.n_questions == 0:
            return 0.0
        return self.slip_sum / self.n_questions


def derive_params(population: SkillPopulation) -> SkillParams:
    """Turn a question population into the prior of its skill."""
    defaults = SkillParams()
    if population.n_questions == 0:
        # No questions: nothing to derive from. The documented defaults are the
        # honest answer, not a guess.
        return defaults

    p_g = max(population.mean_guess, P_G_FLOOR)
    p_s = min(max(population.mean_slip, P_S_BOUNDS[0]), P_S_BOUNDS[1])
    return SkillParams(
        p_l0=defaults.p_l0,
        p_t=defaults.p_t,
        p_g=p_g,
        p_s=p_s,
        p_dk_known=defaults.p_dk_known,
        p_dk_unknown=defaults.p_dk_unknown,
    )


def _options_count(options: object) -> int | None:
    if isinstance(options, list):
        return len(options)
    return None


async def collect_populations(db: AsyncSession) -> dict[str, SkillPopulation]:
    """Read active practice questions' format and item parameters, grouped by skill.

    Retired items and the reserved mock-exam pool are not part of the practice
    BKT prior. Including them would let unavailable or exam-only content alter
    the learner model used by ordinary practice.
    """
    rows = await db.execute(
        select(
            Question.id,
            Question.skill_id,
            Question.type,
            Question.options_es,
            Question.discrimination,
        ).where(
            Question.is_active.is_(True),
            Question.pool == "practica",
        ).order_by(Question.id)
    )
    populations: dict[str, SkillPopulation] = {}
    for question_id, skill_id, question_type, options, discrimination in rows.all():
        n_options = _options_count(options)
        guess = format_guess_rate(question_type, n_options)
        slip = slip_rate(guess, discrimination if discrimination is not None else 1.0)
        pop = populations.get(skill_id)
        if pop is None:
            pop = SkillPopulation(skill_id=skill_id)
            populations[skill_id] = pop
        pop.n_questions += 1
        pop.guess_sum += guess
        pop.slip_sum += slip
        pop.source_items.append({
            "question_id": str(question_id),
            "question_type": str(question_type),
            "options_count": n_options,
            "discrimination": float(discrimination if discrimination is not None else 1.0),
            "guess_rate": guess,
            "slip_rate": slip,
        })
        if question_type in _FREE_RESPONSE_TYPES:
            pop.n_free_response += 1
    return populations


def _prior_provenance(population: SkillPopulation) -> dict[str, object]:
    """Exact, versioned inputs used to derive this persisted prior."""
    return {
        "status": "derived",
        "formula_version": "bkt-content-prior-v1",
        "computed_at": datetime.now(UTC).isoformat(),
        "population": {
            "source": "active_practice_questions",
            "question_count": population.n_questions,
            "free_response_count": population.n_free_response,
            "guess_sum": population.guess_sum,
            "slip_sum": population.slip_sum,
            "items": list(population.source_items),
        },
        "derivation": {
            "p_g_floor": P_G_FLOOR,
            "mastery_margin": MASTERY_MARGIN,
            "p_s_bounds": list(P_S_BOUNDS),
            "p_g": "max(mean_guess, p_g_floor)",
            "p_s": "clamp(mean_slip, p_s_bounds)",
            "p_l0": "documented_default_not_item_derived",
            "p_t": "documented_default_not_item_derived",
        },
    }


async def refresh_skill_params(db: AsyncSession, skill_id: str) -> SkillParams:
    """Recompute and persist the prior from active practice items of one skill."""
    rows = await db.execute(
        select(
            Question.id,
            Question.type,
            Question.options_es,
            Question.discrimination,
        ).where(
            Question.skill_id == skill_id,
            Question.is_active.is_(True),
            Question.pool == "practica",
        ).order_by(Question.id)
    )
    pop = SkillPopulation(skill_id=skill_id)
    for question_id, question_type, options, discrimination in rows.all():
        n_options = _options_count(options)
        guess = format_guess_rate(question_type, n_options)
        slip = slip_rate(guess, discrimination if discrimination is not None else 1.0)
        pop.n_questions += 1
        pop.guess_sum += guess
        pop.slip_sum += slip
        pop.source_items.append({
            "question_id": str(question_id),
            "question_type": str(question_type),
            "options_count": n_options,
            "discrimination": float(discrimination if discrimination is not None else 1.0),
            "guess_rate": guess,
            "slip_rate": slip,
        })
        if question_type in _FREE_RESPONSE_TYPES:
            pop.n_free_response += 1

    params = derive_params(pop)
    row = (
        await db.execute(
            select(SkillBKTParams).where(SkillBKTParams.skill_id == skill_id)
        )
    ).scalar_one_or_none()
    if row is None:
        row = SkillBKTParams(skill_id=skill_id)
        db.add(row)
    # A calibrated row is not overwritten by a prior: the calibration used
    # responses, the prior only uses content, and the responses are stronger
    # evidence.
    if row.source != "calibrated":
        row.p_l0 = params.p_l0
        row.p_t = params.p_t
        row.p_g = params.p_g
        row.p_s = params.p_s
        row.p_dk_known = params.p_dk_known
        row.p_dk_unknown = params.p_dk_unknown
        row.source = "prior"
        row.parameter_version = "bkt-content-prior-v1"
        row.provenance = _prior_provenance(pop)
    await db.flush()
    return params


async def refresh_all_skill_params(db: AsyncSession) -> int:
    """Recompute the prior of every skill that has questions.

    One pass over the question bank, one upsert per skill. Returns the number
    of skills whose row was written.

    The bulk recompute is driven by `scripts/refresh_bkt_params.py`, not by
    the content loader: the content service must not import the engine
    service, and these parameters belong to the engine group. The engine
    derives a skill's parameters on demand anyway (`ensure_params`), so this
    is an optimisation, not a requirement.
    """
    populations = await collect_populations(db)
    if not populations:
        return 0
    existing = {
        row.skill_id: row
        for row in (
            (await db.execute(select(SkillBKTParams))).scalars().all()
        )
    }
    written = 0
    for skill_id, population in populations.items():
        params = derive_params(population)
        row = existing.get(skill_id)
        if row is None:
            row = SkillBKTParams(skill_id=skill_id)
            db.add(row)
            existing[skill_id] = row
        if row.source == "calibrated":
            continue
        row.p_l0 = params.p_l0
        row.p_t = params.p_t
        row.p_g = params.p_g
        row.p_s = params.p_s
        row.p_dk_known = params.p_dk_known
        row.p_dk_unknown = params.p_dk_unknown
        row.source = "prior"
        row.parameter_version = "bkt-content-prior-v1"
        row.provenance = _prior_provenance(population)
        written += 1
    await db.flush()
    return written


async def load_registry(db: AsyncSession, model: BKTModel) -> int:
    """Load the persisted parameters into the engine's registry.

    Called at start-up, the way the DKT registry is loaded. After this,
    `model.get_params(skill_id)` returns the skill's own parameters instead of
    the shared defaults. A skill with no persisted row keeps the shared
    defaults until `ensure_params` derives one for it.
    """
    rows = (await db.execute(select(SkillBKTParams))).scalars().all()
    for row in rows:
        if row.source == "calibrated" and (
            row.parameter_version != "bkt-calibrated-v1"
            or row.provenance is None
            or row.calibration_sample_size is None
            or row.calibration_user_count is None
            or row.calibrated_at is None
        ):
            logger.warning(
                "BKT row for skill %s is marked calibrated but lacks verified "
                "calibration provenance; retaining parameters as legacy/unverified",
                row.skill_id,
            )
        model.set_params(
            row.skill_id,
            SkillParams(
                p_l0=row.p_l0,
                p_t=row.p_t,
                p_g=row.p_g,
                p_s=row.p_s,
                p_dk_known=row.p_dk_known,
                p_dk_unknown=row.p_dk_unknown,
            ),
            metadata=_parameter_metadata(row),
        )
    if rows:
        logger.info("BKT parameters loaded: %d skills", len(rows))
    else:
        logger.info(
            "BKT parameters: none persisted yet; every skill uses the defaults "
            "until the content loader writes them"
        )
    return len(rows)


async def ensure_params(db: AsyncSession, model: BKTModel, skill_id: str) -> SkillParams:
    """Make sure the engine knows the parameters of `skill_id`.

    The registry loaded at start-up already holds most skills. A skill that is
    new — content loaded after the process started, or a skill whose row was
    never written — is derived on demand, persisted, and pushed into the
    registry, so `set_params` is genuinely used in production.
    """
    known = model.get_params(skill_id)
    if skill_id in model.skill_params:
        return known
    row = (
        await db.execute(
            select(SkillBKTParams).where(SkillBKTParams.skill_id == skill_id)
        )
    ).scalar_one_or_none()
    if row is None:
        params = await refresh_skill_params(db, skill_id)
        row = (
            await db.execute(
                select(SkillBKTParams).where(SkillBKTParams.skill_id == skill_id)
            )
        ).scalar_one_or_none()
    else:
        params = SkillParams(
            p_l0=row.p_l0,
            p_t=row.p_t,
            p_g=row.p_g,
            p_s=row.p_s,
            p_dk_known=row.p_dk_known,
            p_dk_unknown=row.p_dk_unknown,
        )
    model.set_params(
        skill_id,
        params,
        metadata=_parameter_metadata(row) if row is not None else None,
    )
    return params


__all__ = [
    "MASTERY_MARGIN",
    "P_G_FLOOR",
    "P_S_BOUNDS",
    "SkillPopulation",
    "collect_populations",
    "derive_params",
    "ensure_params",
    "format_guess_rate",
    "load_registry",
    "refresh_all_skill_params",
    "refresh_skill_params",
    "slip_rate",
]
