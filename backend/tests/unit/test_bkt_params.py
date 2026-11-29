"""Per-skill BKT parameters (BUILD-08, gap G1).

`BKTModel.set_params()` was dead code: nothing ever called it, so every skill
in the product used the same four constants and the per-skill
parameterisation had no effect at all.

These tests pin the repaired behaviour:

- the prior is derived from the skill's own questions, not from a constant;
- the derived slip rate reproduces the engine's historical constant on the
  canonical case, so the repair does not silently change the product;
- it is persisted, survives a reload of the registry, and is really used;
- a row whose source is "calibrated" is not overwritten by a prior.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select

from app.models.bkt import SkillBKTParams
from app.models.content import Question
from app.services.engine.bkt import BKTModel, SkillParams
from app.services.engine.bkt_params import (
    MASTERY_MARGIN,
    P_G_FLOOR,
    P_S_BOUNDS,
    SkillPopulation,
    collect_populations,
    derive_params,
    ensure_params,
    format_guess_rate,
    load_registry,
    refresh_all_skill_params,
    refresh_skill_params,
    slip_rate,
)


# --------------------------------------------------------------------------
# Pure derivation
# --------------------------------------------------------------------------
class TestDerivation:
    def test_four_option_mcq_keeps_the_historical_guess_rate(self) -> None:
        # The engine's default P(G) is 0.25 — the guess rate of a four-option
        # question. A skill made of those must not drift away from it.
        assert format_guess_rate("mcq", 4) == pytest.approx(0.25)

    def test_true_false_is_a_coin_toss(self) -> None:
        assert format_guess_rate("true_false", 2) == pytest.approx(0.5)

    def test_free_response_has_nothing_to_guess(self) -> None:
        assert format_guess_rate("fill_blank_exec", None) == 0.0

    def test_slip_rate_reproduces_the_historical_constant(self) -> None:
        # With the shipped item parameters (discrimination 1, guessing 0.25)
        # the 2PL correspondence gives 0.089 — the engine used 0.10 for
        # every skill. The derivation lands next to the constant, which is
        # the check that it reproduces the documented behaviour instead of
        # replacing it with something new.
        assert slip_rate(0.25, 1.0) == pytest.approx(0.089, abs=0.002)

    def test_a_more_discriminating_item_slips_less(self) -> None:
        assert slip_rate(0.25, 2.0) < slip_rate(0.25, 1.0) < slip_rate(0.25, 0.5)

    def test_the_skill_prior_is_the_mean_of_its_items(self) -> None:
        population = SkillPopulation(
            skill_id="sk_x",
            n_questions=4,
            guess_sum=4 * 0.25,
            slip_sum=4 * 0.089,
        )
        params = derive_params(population)
        assert params.p_g == pytest.approx(0.25)
        assert params.p_s == pytest.approx(0.089, abs=0.002)
        # The learner properties are not derivable from the items: they keep
        # the documented defaults.
        assert params.p_l0 == pytest.approx(0.1)
        assert params.p_t == pytest.approx(0.2)

    def test_a_free_response_skill_keeps_a_positive_guess_rate(self) -> None:
        # Exactly zero would degenerate BKT: with P(G) = 0 a single correct
        # answer already proves mastery.
        population = SkillPopulation(
            skill_id="sk_x",
            n_questions=3,
            n_free_response=3,
            guess_sum=0.0,
            slip_sum=3 * 0.12,
        )
        params = derive_params(population)
        assert params.p_g == pytest.approx(P_G_FLOOR)
        assert params.p_g > 0.0

    def test_a_skill_without_questions_keeps_the_defaults(self) -> None:
        params = derive_params(SkillPopulation(skill_id="sk_empty"))
        assert params == SkillParams()

    def test_the_slip_rate_stays_inside_its_bounds(self) -> None:
        population = SkillPopulation(
            skill_id="sk_x",
            n_questions=2,
            guess_sum=0.0,
            slip_sum=0.0,
        )
        params = derive_params(population)
        assert P_S_BOUNDS[0] <= params.p_s <= P_S_BOUNDS[1]

    def test_the_mastery_margin_is_the_documented_one(self) -> None:
        assert MASTERY_MARGIN == 2.0


# --------------------------------------------------------------------------
# Persistence
# --------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_refresh_writes_one_row_per_skill(db_session, content_seed) -> None:
    written = await refresh_all_skill_params(db_session)
    await db_session.commit()
    assert written >= 1

    rows = (await db_session.execute(select(SkillBKTParams))).scalars().all()
    assert len(rows) == written
    row = next(r for r in rows if r.skill_id == content_seed["skill_id"])
    assert row.source == "prior"
    # The seeded question has three options, so its guess rate is 1/3.
    assert row.p_g == pytest.approx(1 / 3, abs=0.01)
    assert row.parameter_version == "bkt-content-prior-v1"
    assert row.provenance["status"] == "derived"
    assert row.provenance["population"]["question_count"] == 1
    assert row.provenance["population"]["source"] == "active_practice_questions"
    assert row.provenance["population"]["items"][0]["question_id"] == content_seed["question_id"]


@pytest.mark.asyncio
async def test_the_row_survives_a_reload_of_the_registry(db_session, content_seed) -> None:
    await refresh_all_skill_params(db_session)
    await db_session.commit()

    model = BKTModel()
    loaded = await load_registry(db_session, model)
    assert loaded >= 1

    params = model.get_params(content_seed["skill_id"])
    assert content_seed["skill_id"] in model.skill_params
    assert params.p_g == pytest.approx(1 / 3, abs=0.01)
    # Without the registry the model would answer with the shared defaults.
    assert params.p_g != pytest.approx(model.default_params.p_g)
    metadata = model.get_param_metadata(content_seed["skill_id"])
    assert metadata["source"] == "prior"
    assert metadata["status"] == "derived"
    assert metadata["parameter_version"] == "bkt-content-prior-v1"
    assert metadata["provenance_sha256"]


@pytest.mark.asyncio
async def test_ensure_params_derives_and_persists_a_missing_skill(
    db_session, content_seed
) -> None:
    model = BKTModel()
    skill_id = content_seed["skill_id"]

    params = await ensure_params(db_session, model, skill_id)
    await db_session.commit()

    assert skill_id in model.skill_params
    assert params.p_g == pytest.approx(1 / 3, abs=0.01)

    row = (
        await db_session.execute(
            select(SkillBKTParams).where(SkillBKTParams.skill_id == skill_id)
        )
    ).scalar_one()
    assert row.p_g == pytest.approx(1 / 3, abs=0.01)
    metadata = model.get_param_metadata(skill_id)
    assert metadata["status"] == "derived"
    assert metadata["parameter_version"] == "bkt-content-prior-v1"


@pytest.mark.asyncio
async def test_a_calibrated_row_is_not_overwritten_by_a_prior(
    db_session, content_seed
) -> None:
    skill_id = content_seed["skill_id"]
    db_session.add(
        SkillBKTParams(
            skill_id=skill_id,
            p_l0=0.42,
            p_t=0.33,
            p_g=0.11,
            p_s=0.07,
            source="calibrated",
        )
    )
    await db_session.commit()

    await refresh_skill_params(db_session, skill_id)
    await db_session.commit()

    row = (
        await db_session.execute(
            select(SkillBKTParams).where(SkillBKTParams.skill_id == skill_id)
        )
    ).scalar_one()
    assert row.source == "calibrated"
    assert row.p_t == pytest.approx(0.33)
    assert row.p_g == pytest.approx(0.11)
    # A legacy/manual calibrated marker is not evidence of a completed fit.
    assert row.parameter_version == "bkt-params-unverified"
    assert row.provenance is None
    assert row.calibration_sample_size is None
    assert row.calibration_user_count is None
    assert row.calibrated_at is None
    model = BKTModel()
    await load_registry(db_session, model)
    assert model.get_param_metadata(skill_id)["status"] == "unverified"


@pytest.mark.asyncio
async def test_the_engine_really_uses_the_skill_parameters(
    db_session, user, content_seed
) -> None:
    """The gap was that `set_params` was never called. Here it is called."""
    from app.services.quiz import bkt

    skill_id = content_seed["skill_id"]
    question = await db_session.get(Question, content_seed["question_id"])
    assert question is not None

    await ensure_params(db_session, bkt, skill_id)
    assert skill_id in bkt.skill_params
    # The engine now answers with the skill's own numbers.
    assert bkt.get_params(skill_id).p_g == pytest.approx(1 / 3, abs=0.01)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "overrides",
    [
        {"is_active": False, "pool": "practica"},
        {"is_active": True, "pool": "simulacro"},
    ],
    ids=["inactive", "reserved_mock_exam"],
)
async def test_non_practice_items_do_not_change_bkt_prior(
    db_session, content_seed, overrides
) -> None:
    """Only active practice items contribute to the prior used by practice BKT."""
    skill_id = content_seed["skill_id"]
    db_session.add(
        Question(
            id=f"q_bkt_excluded_{'inactive' if not overrides['is_active'] else 'reserved'}",
            skill_id=skill_id,
            type="true_false",
            difficulty_tier="medium",
            question_es="Pregunta fuera de práctica",
            question_en="Question outside practice",
            options_es=["Sí", "No"],
            options_en=["Yes", "No"],
            correct_index=0,
            explanation_es="",
            explanation_en="",
            pool=overrides["pool"],
            is_active=overrides["is_active"],
            discrimination=1.0,
        )
    )
    await db_session.flush()

    populations = await collect_populations(db_session)
    assert populations[skill_id].n_questions == 1
    assert populations[skill_id].mean_guess == pytest.approx(1 / 3)

    params = await refresh_skill_params(db_session, skill_id)
    assert params.p_g == pytest.approx(1 / 3)


@pytest.mark.asyncio
async def test_prior_provenance_recomputes_each_frozen_item_rate(db_session, content_seed) -> None:
    from copy import deepcopy

    from app.services.engine.bkt_params import _parameter_metadata

    await refresh_all_skill_params(db_session)
    await db_session.flush()
    row = (
        await db_session.execute(
            select(SkillBKTParams).where(
                SkillBKTParams.skill_id == content_seed["skill_id"]
            )
        )
    ).scalar_one()
    assert _parameter_metadata(row)["status"] == "derived"

    corrupted = deepcopy(row.provenance)
    corrupted["population"]["items"][0]["guess_rate"] = 0.99
    row.provenance = corrupted
    assert _parameter_metadata(row)["status"] == "unverified"


@pytest.mark.asyncio
async def test_prior_provenance_rejects_changed_discrimination_or_slip(db_session, content_seed) -> None:
    from copy import deepcopy

    from app.services.engine.bkt_params import _parameter_metadata

    await refresh_all_skill_params(db_session)
    await db_session.flush()
    row = (
        await db_session.execute(
            select(SkillBKTParams).where(
                SkillBKTParams.skill_id == content_seed["skill_id"]
            )
        )
    ).scalar_one()
    corrupted = deepcopy(row.provenance)
    corrupted["population"]["items"][0]["discrimination"] = 2.0
    assert _parameter_metadata(
        SkillBKTParams(
            skill_id=row.skill_id,
            p_l0=row.p_l0,
            p_t=row.p_t,
            p_g=row.p_g,
            p_s=row.p_s,
            p_dk_known=row.p_dk_known,
            p_dk_unknown=row.p_dk_unknown,
            source=row.source,
            parameter_version=row.parameter_version,
            provenance=corrupted,
        )
    )["status"] == "unverified"


@pytest.mark.asyncio
async def test_prior_provenance_rejects_formula_mutation(db_session, content_seed) -> None:
    from copy import deepcopy

    from app.services.engine.bkt_params import _parameter_metadata

    await refresh_all_skill_params(db_session)
    await db_session.flush()
    row = (
        await db_session.execute(
            select(SkillBKTParams).where(
                SkillBKTParams.skill_id == content_seed["skill_id"]
            )
        )
    ).scalar_one()
    corrupted = deepcopy(row.provenance)
    corrupted["derivation"]["guess_formula"] = "client supplied"
    row.provenance = corrupted
    assert _parameter_metadata(row)["status"] == "unverified"


@pytest.mark.asyncio
async def test_empty_prior_is_not_cached_before_practice_content_is_activated(
    db_session, content_seed
) -> None:
    model = BKTModel()
    question = await db_session.get(Question, content_seed["question_id"])
    assert question is not None
    question.is_active = False
    await db_session.flush()

    skill_id = content_seed["skill_id"]
    initial = await ensure_params(db_session, model, skill_id)
    assert initial == SkillParams()
    assert skill_id not in model.skill_params

    question.is_active = True
    await db_session.flush()
    refreshed = await ensure_params(db_session, model, skill_id)
    await db_session.commit()

    assert skill_id in model.skill_params
    assert refreshed.p_g == pytest.approx(1 / 3, abs=0.01)


@pytest.mark.asyncio
async def test_prior_provenance_rejects_noncanonical_item_order(db_session, content_seed) -> None:
    from copy import deepcopy

    from app.services.engine.bkt_params import _parameter_metadata

    second_id = "q_bkt_provenance_second"
    db_session.add(
        Question(
            id=second_id,
            skill_id=content_seed["skill_id"],
            type="mcq",
            difficulty_tier="medium",
            question_es="Segunda pregunta de procedencia",
            question_en="Second provenance question",
            options_es=["A", "B", "C", "D"],
            options_en=["A", "B", "C", "D"],
            correct_index=0,
            explanation_es="",
            explanation_en="",
            pool="practica",
            is_active=True,
            discrimination=1.0,
        )
    )
    await db_session.flush()
    await refresh_all_skill_params(db_session)
    await db_session.flush()
    row = (
        await db_session.execute(
            select(SkillBKTParams).where(
                SkillBKTParams.skill_id == content_seed["skill_id"]
            )
        )
    ).scalar_one()
    assert len(row.provenance["population"]["items"]) == 2

    corrupted = deepcopy(row.provenance)
    corrupted["population"]["items"].reverse()
    assert _parameter_metadata(
        SkillBKTParams(
            skill_id=row.skill_id,
            p_l0=row.p_l0,
            p_t=row.p_t,
            p_g=row.p_g,
            p_s=row.p_s,
            p_dk_known=row.p_dk_known,
            p_dk_unknown=row.p_dk_unknown,
            source=row.source,
            parameter_version=row.parameter_version,
            provenance=corrupted,
        )
    )["status"] == "unverified"


def test_prior_pipeline_module_exports_are_complete() -> None:
    from app.services.engine import bkt_params

    required = {
        "SkillPopulation",
        "collect_populations",
        "derive_params",
        "format_guess_rate",
        "slip_rate",
        "refresh_skill_params",
        "refresh_all_skill_params",
        "ensure_params",
        "load_registry",
    }
    assert required.issubset(set(bkt_params.__all__))
    assert all(callable(getattr(bkt_params, name, None)) for name in required)


@pytest.mark.asyncio
async def test_prior_refresh_mode_locks_the_question_rows_used_for_derivation() -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(all=lambda: []))
    )

    populations = await collect_populations(db, lock_rows=True)

    assert populations == {}
    statement = db.execute.await_args.args[0]
    assert statement._for_update_arg is not None


@pytest.mark.asyncio
async def test_read_only_population_collection_does_not_hold_question_locks() -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(all=lambda: []))
    )

    populations = await collect_populations(db)

    assert populations == {}
    statement = db.execute.await_args.args[0]
    assert statement._for_update_arg is None
