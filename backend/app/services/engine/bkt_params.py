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
        if isinstance(population, dict) and isinstance(derivation, dict):
            count = population.get("question_count")
            guess_sum = population.get("guess_sum")
            slip_sum = population.get("slip_sum")
            source_items = population.get("items")
            floor = derivation.get("p_g_floor")
            bounds = derivation.get("p_s_bounds")
            if (
                isinstance(count, int) and not isinstance(count, bool) and count >= 0
                and isinstance(source_items, list) and len(source_items) == count
                and population.get("source") == "active_practice_questions"
                and _is_finite_parameter(guess_sum)
                and _is_finite_parameter(slip_sum)
                and _is_finite_parameter(floor)
                and isinstance(bounds, list) and len(bounds) == 2
                and _is_finite_parameter(bounds[0])
                and _is_finite_parameter(bounds[1])
            ):
                if count == 0:
                    expected_p_g, expected_p_s = defaults.p_g, defaults.p_s
                else:
                    expected_p_g = max(float(guess_sum) / count, float(floor))
                    expected_p_s = min(
                        max(float(slip_sum) / count, float(bounds[0])),
                        float(bounds[1]),
                    )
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
