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
from app.models.content import Question, Skill
from app.services.engine.bkt import BKTModel, SkillParams

logger = logging.getLogger("whetzy.bkt_params")


def _is_finite_parameter(value: object) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(float(value))
    )


def _same_parameter(actual: object, expected: object) -> bool:
    if (
        isinstance(actual, bool)
        or not isinstance(actual, (int, float))
        or isinstance(expected, bool)
        or not isinstance(expected, (int, float))
    ):
        return False
    return (
        math.isfinite(float(actual))
        and math.isfinite(float(expected))
        and math.isclose(float(actual), float(expected), rel_tol=1e-9, abs_tol=1e-9)
    )


def _same_timestamp(value: object, stored: datetime | None) -> bool:
    if not isinstance(value, str) or stored is None:
        return False
    try:
        recorded = datetime.fromisoformat(value)
    except ValueError:
        return False
    if recorded.tzinfo is None:
        recorded = recorded.replace(tzinfo=UTC)
    if stored.tzinfo is None:
        stored = stored.replace(tzinfo=UTC)
    return recorded == stored



#: Smallest non-zero guess probability: exact zero makes one correct answer
#: degenerate the BKT posterior for free-response items.
P_G_FLOOR = 0.05
MASTERY_MARGIN = 2.0
P_S_BOUNDS = (0.01, 0.30)
_FREE_RESPONSE_TYPES = frozenset(
    {"fill_blank", "fill_blank_exec", "fix_bug", "sql_exec", "js_exec"}
)


def format_guess_rate(question_type: str, n_options: int | None) -> float:
    """Return item-level P(G) from the answer format."""
    if question_type == "true_false":
        return 0.5
    if n_options is not None and n_options >= 2:
        return 1.0 / n_options
    return 0.0


def slip_rate(guess: float, discrimination: float) -> float:
    """Return P(S) using the versioned 2PL mastery-margin correspondence."""
    if not _is_finite_parameter(guess) or not 0.0 <= float(guess) <= 1.0:
        raise ValueError("guess rate must be a finite probability")
    if not _is_finite_parameter(discrimination) or float(discrimination) < 0.0:
        raise ValueError("discrimination must be finite and non-negative")
    a = max(0.1, float(discrimination))
    exponent = max(-20.0, min(20.0, a * MASTERY_MARGIN))
    sigmoid = 1.0 / (1.0 + math.exp(-exponent))
    return (1.0 - float(guess)) * (1.0 - sigmoid)


@dataclass
class SkillPopulation:
    """The active-practice item population used to derive one skill's prior."""

    skill_id: str
    n_questions: int = 0
    n_free_response: int = 0
    guess_sum: float = 0.0
    slip_sum: float = 0.0
    items: list[dict[str, Any]] = field(default_factory=list)

    @property
    def question_count(self) -> int:
        return self.n_questions

    @property
    def mean_guess(self) -> float:
        return self.guess_sum / self.n_questions if self.n_questions else 0.0

    @property
    def mean_slip(self) -> float:
        return self.slip_sum / self.n_questions if self.n_questions else 0.0


def derive_params(population: SkillPopulation) -> SkillParams:
    """Turn a validated question population into its deterministic prior."""
    if (
        isinstance(population.n_questions, bool)
        or not isinstance(population.n_questions, int)
        or population.n_questions < 0
        or not isinstance(population.skill_id, str)
        or not population.skill_id
        or isinstance(population.n_free_response, bool)
        or not isinstance(population.n_free_response, int)
        or not 0 <= population.n_free_response <= population.n_questions
        or not _is_finite_parameter(population.guess_sum)
        or not _is_finite_parameter(population.slip_sum)
        or population.guess_sum < 0.0
        or population.slip_sum < 0.0
        or population.guess_sum > population.n_questions
        or population.slip_sum > population.n_questions
    ):
        raise ValueError("invalid skill question population")
    defaults = SkillParams()
    if population.n_questions == 0:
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
    return len(options) if isinstance(options, list) else None


def _content_population_matches(
    skill_id: str,
    population: object,
    derivation: object,
) -> bool:
    """Recompute all content-derived aggregates from the frozen item records."""
    if not isinstance(population, dict) or not isinstance(derivation, dict):
        return False
    count = population.get("question_count")
    items = population.get("items")
    guess_sum = population.get("guess_sum")
    slip_sum = population.get("slip_sum")
    free_count = population.get("free_response_count")
    bounds = derivation.get("p_s_bounds")
    if (
        isinstance(count, bool)
        or not isinstance(count, int)
        or count < 0
        or not isinstance(items, list)
        or len(items) != count
        or population.get("source") != "active_practice_questions"
        or population.get("skill_id") != skill_id
        or not _is_finite_parameter(guess_sum)
        or not _is_finite_parameter(slip_sum)
        or isinstance(free_count, bool)
        or not isinstance(free_count, int)
        or not 0 <= free_count <= count
        or not _same_parameter(derivation.get("p_g_floor"), P_G_FLOOR)
        or derivation.get("guess_formula")
        != "true_false=0.5; fixed_choice=1/n_options; otherwise=0"
        or derivation.get("slip_formula")
        != "(1-p_g)*(1-sigmoid(max(0.1,discrimination)*mastery_margin))"
        or not isinstance(bounds, list)
        or len(bounds) != 2
        or not _same_parameter(bounds[0], P_S_BOUNDS[0])
        or not _same_parameter(bounds[1], P_S_BOUNDS[1])
        or not _same_parameter(derivation.get("mastery_margin"), MASTERY_MARGIN)
    ):
        return False

    seen_ids: set[str] = set()
    previous_question_id: str | None = None
    observed_guess_sum = 0.0
    observed_slip_sum = 0.0
    observed_free_count = 0
    for item in items:
        if not isinstance(item, dict):
            return False
        question_id = item.get("question_id")
        question_type = item.get("question_type")
        option_count = item.get("option_count")
        discrimination = item.get("discrimination")
        if (
            not isinstance(question_id, str)
            or not question_id
            or question_id in seen_ids
            or (previous_question_id is not None and question_id <= previous_question_id)
            or item.get("skill_id") != skill_id
            or item.get("is_active") is not True
            or item.get("pool") != "practica"
            or not isinstance(question_type, str)
            or not question_type
            or (
                option_count is not None
                and (
                    isinstance(option_count, bool)
                    or not isinstance(option_count, int)
                    or option_count < 0
                )
            )
            or not _is_finite_parameter(discrimination)
            or float(discrimination) < 0.0
        ):
            return False
        seen_ids.add(question_id)
        previous_question_id = question_id
        expected_guess = format_guess_rate(question_type, option_count)
        try:
            expected_slip = slip_rate(expected_guess, float(discrimination))
        except ValueError:
            return False
        if (
            not _same_parameter(item.get("guess_rate"), expected_guess)
            or not _same_parameter(item.get("slip_rate"), expected_slip)
        ):
            return False
        observed_guess_sum += expected_guess
        observed_slip_sum += expected_slip
        if question_type in _FREE_RESPONSE_TYPES:
            observed_free_count += 1

    return (
        _same_parameter(guess_sum, observed_guess_sum)
        and _same_parameter(slip_sum, observed_slip_sum)
        and free_count == observed_free_count
    )


def _population_provenance(population: SkillPopulation) -> dict[str, Any]:
    """Freeze the exact active-practice item inputs and derivation formula."""
    items = sorted(population.items, key=lambda item: item["question_id"])
    return {
        "status": "derived",
        "formula_version": "bkt-content-prior-v1",
        "population": {
            "source": "active_practice_questions",
            "skill_id": population.skill_id,
            "question_count": population.n_questions,
            "free_response_count": population.n_free_response,
            "guess_sum": population.guess_sum,
            "slip_sum": population.slip_sum,
            "items": items,
        },
        "derivation": {
            "p_g_floor": P_G_FLOOR,
            "p_s_bounds": list(P_S_BOUNDS),
            "mastery_margin": MASTERY_MARGIN,
            "guess_formula": "true_false=0.5; fixed_choice=1/n_options; otherwise=0",
            "slip_formula": "(1-p_g)*(1-sigmoid(max(0.1,discrimination)*mastery_margin))",
        },
    }


def _parameter_metadata(row: SkillBKTParams) -> dict[str, Any]:
    provenance = row.provenance
    canonical = (
        json.dumps(provenance, sort_keys=True, separators=(",", ":"), default=str)
        if provenance is not None
        else ""
    )
    status = "unverified"
    defaults = SkillParams()

    if (
        row.source == "prior"
        and row.parameter_version == "bkt-content-prior-v1"
        and isinstance(provenance, dict)
        and provenance.get("status") == "derived"
        and provenance.get("formula_version") == "bkt-content-prior-v1"
    ):
        population = provenance.get("population")
        derivation = provenance.get("derivation")
        if _content_population_matches(row.skill_id, population, derivation):
            count = population["question_count"]
            guess_sum = float(population["guess_sum"])
            slip_sum = float(population["slip_sum"])
            floor = float(derivation["p_g_floor"])
            bounds = derivation["p_s_bounds"]
            if count == 0:
                expected_p_g, expected_p_s = defaults.p_g, defaults.p_s
            else:
                expected_p_g = max(guess_sum / count, floor)
                expected_p_s = min(max(slip_sum / count, float(bounds[0])), float(bounds[1]))
            status = (
                "derived"
                if _same_parameter(row.p_l0, defaults.p_l0)
                and _same_parameter(row.p_t, defaults.p_t)
                and _same_parameter(row.p_g, expected_p_g)
                and _same_parameter(row.p_s, expected_p_s)
                and _same_parameter(row.p_dk_known, defaults.p_dk_known)
                and _same_parameter(row.p_dk_unknown, defaults.p_dk_unknown)
                else "unverified"
            )

    elif (
        row.source == "calibrated"
        and row.parameter_version == "bkt-calibrated-v1"
        and isinstance(provenance, dict)
        and provenance.get("status") == "verified"
    ):
        fitted = provenance.get("fitted")
        preserved = provenance.get("preserved_parameters")
        validation = provenance.get("validation")
        sample_size = provenance.get("sample_size")
        user_count = provenance.get("user_count")
        digest = provenance.get("data_digest_sha256")
        status = (
            "verified"
            if isinstance(fitted, dict)
            and isinstance(preserved, dict)
            and isinstance(validation, dict)
            and provenance.get("method") == "bkt-user-holdout-grid-v1"
            and isinstance(sample_size, int) and not isinstance(sample_size, bool) and sample_size >= 200
            and isinstance(user_count, int) and not isinstance(user_count, bool) and user_count >= 30
            and isinstance(provenance.get("train_user_count"), int)
            and not isinstance(provenance.get("train_user_count"), bool)
            and provenance["train_user_count"] >= 25
            and isinstance(provenance.get("validation_user_count"), int)
            and not isinstance(provenance.get("validation_user_count"), bool)
            and provenance["validation_user_count"] >= 5
            and provenance["train_user_count"] + provenance["validation_user_count"] == user_count
            and _is_finite_parameter(validation.get("improvement_per_response"))
            and float(validation["improvement_per_response"]) >= 0.005
            and isinstance(validation.get("response_count"), int)
            and not isinstance(validation.get("response_count"), bool)
            and 15 <= validation["response_count"] <= sample_size
            and _is_finite_parameter(validation.get("baseline_log_likelihood"))
            and _is_finite_parameter(validation.get("fitted_log_likelihood"))
            and math.isclose(
                float(validation["improvement_per_response"]),
                (
                    float(validation["fitted_log_likelihood"])
                    - float(validation["baseline_log_likelihood"])
                ) / validation["response_count"],
                rel_tol=1e-9,
                abs_tol=1e-12,
            )
            and isinstance(provenance.get("sequence_count"), int)
            and not isinstance(provenance.get("sequence_count"), bool)
            and provenance["sequence_count"] == user_count
            and sample_size >= user_count * 3
            and sample_size == row.calibration_sample_size
            and user_count == row.calibration_user_count
            and row.calibrated_at is not None
            and _same_timestamp(provenance.get("calibrated_at"), row.calibrated_at)
            and _is_finite_parameter(fitted.get("p_l0"))
            and 0.02 < float(fitted["p_l0"]) < 0.60
            and _is_finite_parameter(fitted.get("p_t"))
            and 0.01 < float(fitted["p_t"]) < 0.50
            and isinstance(digest, str)
            and len(digest) == 64
            and all(char in "0123456789abcdef" for char in digest)
            and _same_parameter(row.p_l0, fitted.get("p_l0"))
            and _same_parameter(row.p_t, fitted.get("p_t"))
            and _same_parameter(row.p_g, preserved.get("p_g"))
            and _same_parameter(row.p_s, preserved.get("p_s"))
            and _same_parameter(row.p_dk_known, preserved.get("p_dk_known"))
            and _same_parameter(row.p_dk_unknown, preserved.get("p_dk_unknown"))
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


def _params_from_row(row: SkillBKTParams) -> SkillParams:
    return SkillParams(
        p_l0=row.p_l0,
        p_t=row.p_t,
        p_g=row.p_g,
        p_s=row.p_s,
        p_dk_known=row.p_dk_known,
        p_dk_unknown=row.p_dk_unknown,
    )


async def collect_populations(
    db: AsyncSession,
    *,
    skill_id: str | None = None,
) -> dict[str, SkillPopulation]:
    """Collect deterministic priors from active practice questions only.

    The exact item IDs, format, option count, discrimination and calculated
    per-item rates are retained in provenance. Simulacro and inactive items
    never contribute to a practice prior.
    """
    statement = (
        select(
            Question.id,
            Question.skill_id,
            Question.type,
            Question.options_es,
            Question.discrimination,
        )
        .where(
            Question.is_active.is_(True),
            Question.pool == "practica",
        )
        .order_by(Question.skill_id, Question.id)
        .with_for_update()
    )
    if skill_id is not None:
        statement = statement.where(Question.skill_id == skill_id)
    # This one SELECT supplies a consistent MVCC snapshot for the full item
    # population. Parent Skill locks in refresh callers serialize competing
    # refreshes without holding row locks against content-editor updates.
    rows = (await db.execute(statement)).all()
    populations: dict[str, SkillPopulation] = {}
    for question_id, item_skill_id, question_type, options, discrimination in rows:
        if not isinstance(item_skill_id, str) or not item_skill_id:
            raise ValueError("active practice question has an invalid skill_id")
        effective_discrimination = 1.0 if discrimination is None else discrimination
        if (
            not isinstance(question_type, str)
            or not question_type
            or not _is_finite_parameter(effective_discrimination)
            or float(effective_discrimination) < 0.0
        ):
            raise ValueError(f"active practice question {question_id!r} has invalid BKT inputs")
        option_count = _options_count(options)
        guess = format_guess_rate(question_type, option_count)
        slip = slip_rate(guess, float(effective_discrimination))
        pop = populations.setdefault(
            item_skill_id,
            SkillPopulation(skill_id=item_skill_id),
        )
        pop.n_questions += 1
        pop.guess_sum += guess
        pop.slip_sum += slip
        if question_type in _FREE_RESPONSE_TYPES:
            pop.n_free_response += 1
        pop.items.append(
            {
                "question_id": str(question_id),
                "skill_id": item_skill_id,
                "question_type": question_type,
                "option_count": option_count,
                "discrimination": float(effective_discrimination),
                "guess_rate": guess,
                "slip_rate": slip,
                "is_active": True,
                "pool": "practica",
            }
        )
    return populations


def _apply_content_prior(row: SkillBKTParams, population: SkillPopulation) -> SkillParams:
    """Set the persisted prior and its complete content-derived provenance."""
    params = derive_params(population)
    row.p_l0 = params.p_l0
    row.p_t = params.p_t
    row.p_g = params.p_g
    row.p_s = params.p_s
    row.p_dk_known = params.p_dk_known
    row.p_dk_unknown = params.p_dk_unknown
    row.source = "prior"
    row.parameter_version = "bkt-content-prior-v1"
    row.provenance = _population_provenance(population)
    row.calibration_sample_size = None
    row.calibration_user_count = None
    row.calibrated_at = None
    return params


async def refresh_skill_params(db: AsyncSession, skill_id: str) -> SkillParams:
    """Derive and persist one skill's prior under a per-skill parent-row lock."""
    if not isinstance(skill_id, str) or not skill_id:
        raise ValueError("skill_id must be a non-empty string")
    # Lock the parent so concurrent first-time inserts for this skill serialize
    # even when skill_bkt_params does not yet contain a row.
    skill = await db.scalar(
        select(Skill.id).where(Skill.id == skill_id).with_for_update()
    )
    if skill is None:
        return SkillParams()

    populations = await collect_populations(db, skill_id=skill_id)
    population = populations.get(skill_id)
    row = (
        await db.execute(
            select(SkillBKTParams)
            .where(SkillBKTParams.skill_id == skill_id)
            .with_for_update()
        )
    ).scalar_one_or_none()

    # With no active practice items, there is no new content evidence. Keep an
    # existing row intact; otherwise the honest result is the shared defaults.
    if population is None:
        return _params_from_row(row) if row is not None else SkillParams()

    if row is not None and row.source == "calibrated":
        return _params_from_row(row)
    if row is None:
        row = SkillBKTParams(skill_id=skill_id)
        db.add(row)

    params = _apply_content_prior(row, population)
    await db.flush()
    return params


async def refresh_all_skill_params(db: AsyncSession) -> int:
    """Refresh all active-practice skill priors without overwriting calibration."""
    # Discover the parent lock set first, then acquire locks in deterministic
    # order before reading item populations or parameter rows. Two concurrent
    # refresh operations for the same skill can no longer overwrite one another
    # with a population snapshot collected before the other transaction commits.
    candidate_skill_ids = (
        await db.execute(
            select(Question.skill_id)
            .where(
                Question.is_active.is_(True),
                Question.pool == "practica",
            )
            .distinct()
            .order_by(Question.skill_id)
        )
    ).scalars().all()
    if not candidate_skill_ids:
        return 0
    candidate_skill_ids = sorted(set(candidate_skill_ids))
    locked_skill_ids = (
        await db.execute(
            select(Skill.id)
            .where(Skill.id.in_(candidate_skill_ids))
            .order_by(Skill.id)
            .with_for_update()
        )
    ).scalars().all()
    if set(locked_skill_ids) != set(candidate_skill_ids):
        raise ValueError("active practice content references a missing skill")

    # Read the actual items only after locking all parent skills. The question
    # query is a single MVCC snapshot; we deliberately do not row-lock content,
    # so editors are not blocked for the duration of a bulk prior refresh.
    populations = await collect_populations(db)
    skill_ids = sorted(populations)
    if set(skill_ids) != set(candidate_skill_ids):
        raise ValueError("active practice skill set changed during refresh; retry")
    existing = {
        row.skill_id: row
        for row in (
            await db.execute(
                select(SkillBKTParams)
                .where(SkillBKTParams.skill_id.in_(skill_ids))
                .order_by(SkillBKTParams.skill_id)
                .with_for_update()
            )
        ).scalars().all()
    }
    written = 0
    for current_skill_id in skill_ids:
        row = existing.get(current_skill_id)
        if row is not None and row.source == "calibrated":
            continue
        if row is None:
            row = SkillBKTParams(skill_id=current_skill_id)
            db.add(row)
        _apply_content_prior(row, populations[current_skill_id])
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
        metadata = _parameter_metadata(row)
        if metadata["status"] == "unverified":
            logger.warning(
                "BKT parameters for skill %s are unverified (source=%s, version=%s); "
                "retaining numeric values for compatibility but excluding them "
                "from calibration samples",
                row.skill_id,
                row.source,
                row.parameter_version,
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
            metadata=metadata,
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
    # Do not cache a default for a skill with no active practice population.
    # Content may be activated/imported later in this process; leaving it absent
    # from the registry lets the next answer path derive the real prior then.
    if row is not None:
        model.set_params(
            skill_id,
            params,
            metadata=_parameter_metadata(row),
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
