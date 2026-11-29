"""Read-only replay of persisted Placement sessions and pending CAT delivery."""

from __future__ import annotations

import math
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import Response, StudySession
from app.services.engine.placement_replay import (
    PlacementReplayError,
    replay_placement_sitting,
    verify_cat_selection,
)


class PlacementAuditError(ValueError):
    """Raised when a requested session cannot be audited as Placement."""


def _unreplayable(reason: str, response_id: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"replay_status": "unreplayable", "reason": reason}
    if response_id is not None:
        result["response_id"] = response_id
    return result


def _pending_selection_check(
    selection: dict[str, Any],
    answered_events: list[dict[str, Any]],
    current_question_id: str,
) -> dict[str, Any]:
    verified = verify_cat_selection(selection)
    if verified.get("replay_status") != "verified":
        raise PlacementReplayError("pending CAT selection does not replay")
    step = len(answered_events) + 1
    if selection.get("step") != step or selection.get("selected_item_id") != current_question_id:
        raise PlacementReplayError("pending CAT selection does not match the delivered question")

    prior_ids = [
        event["posterior"]["item"]["item_id"]
        for event in answered_events
    ]
    if selection.get("administered_ids") != sorted(prior_ids):
        raise PlacementReplayError("pending CAT administered history does not match responses")

    module_usage: dict[str, int] = {}
    frontier: list[dict[str, Any]] = []
    for event in answered_events:
        prior_selection = event["selection"]
        prior_posterior = event["posterior"]
        prior_item_id = prior_posterior["item"]["item_id"]
        selected_pool_item = next(
            (
                item for item in prior_selection["available"]
                if item.get("item_id") == prior_item_id
            ),
            None,
        )
        if not isinstance(selected_pool_item, dict) or not isinstance(
            selected_pool_item.get("module_id"), str
        ):
            raise PlacementReplayError("pending CAT cannot reconstruct prior module usage")
        module_id = selected_pool_item["module_id"]
        module_usage[module_id] = module_usage.get(module_id, 0) + 1
        if len(frontier) < 15:
            frontier.append({
                "question_id": prior_item_id,
                "band": selected_pool_item.get("band"),
                "correct": prior_posterior.get("correct"),
            })
    if selection.get("module_usage") != dict(sorted(module_usage.items())):
        raise PlacementReplayError("pending CAT module usage differs from prior responses")
    if selection.get("frontier_evidence") != frontier:
        raise PlacementReplayError("pending CAT frontier differs from prior responses")

    expected_ability: Any = 0.0
    if answered_events:
        expected = answered_events[-1]["posterior"].get("expected")
        if not isinstance(expected, dict):
            raise PlacementReplayError("last EAP posterior is missing")
        expected_ability = expected.get("ability_estimate_after")
    actual_ability = selection.get("ability_estimate_before")
    if (
        isinstance(actual_ability, bool)
        or not isinstance(actual_ability, (int, float))
        or not math.isfinite(actual_ability)
        or isinstance(expected_ability, bool)
        or not isinstance(expected_ability, (int, float))
        or not math.isfinite(expected_ability)
        or not math.isclose(actual_ability, expected_ability, rel_tol=1e-12, abs_tol=1e-12)
    ):
        raise PlacementReplayError("pending CAT ability differs from preceding EAP posterior")

    return {
        "replay_status": "verified",
        "step": step,
        "selected_item_id": current_question_id,
    }


async def replay_placement_session(
    db: AsyncSession,
    session_id: UUID,
) -> dict[str, Any]:
    """Replay all answered CAT/EAP steps and verify any currently pending delivery.

    This function is read-only. It never writes reconstructed state back to the
    session or to learner records.
    """
    session = await db.get(StudySession, session_id)
    if session is None:
        raise PlacementAuditError("placement session not found")
    if session.mode != "placement":
        raise PlacementAuditError("session is not a Placement session")

    rows = (
        await db.execute(
            select(Response)
            .where(Response.session_id == session_id)
            .order_by(Response.selection_policy, Response.created_at, Response.id)
        )
    ).scalars().all()
    if session.questions_answered != len(rows):
        return {
            "replay_status": "mismatch",
            "reason": "session answer count differs from persisted response ledger",
            "session_answer_count": session.questions_answered,
            "response_count": len(rows),
        }

    events: list[dict[str, Any]] = []
    for index, response in enumerate(rows, start=1):
        question_snapshot = response.question_snapshot
        result_snapshot = response.result_snapshot
        if not isinstance(question_snapshot, dict) or not isinstance(result_snapshot, dict):
            return _unreplayable("response is missing frozen question/result snapshots", str(response.id))
        placement = question_snapshot.get("placement")
        if not isinstance(placement, dict):
            return _unreplayable("response is missing Placement delivery evidence", str(response.id))
        selection = placement.get("selection")
        posterior = result_snapshot.get("placement_replay")
        if not isinstance(selection, dict) or not isinstance(posterior, dict):
            return _unreplayable("response is missing CAT selection or EAP posterior", str(response.id))
        if question_snapshot.get("id") != response.question_id:
            return _unreplayable("frozen question identity differs from persisted response", str(response.id))
        candidate_pool = selection.get("available")
        if not isinstance(candidate_pool, list):
            return _unreplayable("CAT candidate pool is missing", str(response.id))
        selected_pool_item = next(
            (
                item for item in candidate_pool
                if isinstance(item, dict) and item.get("item_id") == response.question_id
            ),
            None,
        )
        if (
            not isinstance(selected_pool_item, dict)
            or placement.get("band") != selected_pool_item.get("band")
            or placement.get("module_id") != selected_pool_item.get("module_id")
        ):
            return _unreplayable("frozen Placement band/module differs from CAT candidate evidence", str(response.id))
        expected_policy = f"placement:v1:step:{index:03d}"
        if response.selection_policy != expected_policy:
            return _unreplayable("response selection ordinal is missing or out of order", str(response.id))
        if response.question_id != selection.get("selected_item_id"):
            return _unreplayable("CAT-selected question differs from persisted response", str(response.id))
        if posterior.get("correct") is not response.correct:
            return _unreplayable("EAP outcome differs from persisted response grade", str(response.id))
        events.append({"selection": selection, "posterior": posterior})

    if events:
        try:
            answered_replay = replay_placement_sitting(events)
        except PlacementReplayError as exc:
            return {
                "replay_status": "mismatch",
                "reason": str(exc),
                "response_count": len(events),
            }
        if answered_replay["replay_status"] != "verified":
            return {
                "replay_status": "mismatch",
                "response_count": len(events),
                "answered_replay": answered_replay,
            }
    else:
        answered_replay = {
            "replay_status": "empty",
            "passed_checks": 0,
            "total_checks": 0,
        }

    pending_replay: dict[str, Any] | None = None
    if session.current_question_id is not None:
        snapshot = session.current_question_snapshot
        if not isinstance(snapshot, dict):
            return _unreplayable("pending delivery has no frozen question snapshot")
        placement = snapshot.get("placement")
        if not isinstance(placement, dict):
            return _unreplayable("pending delivery has no Placement evidence")
        selection = placement.get("selection")
        if not isinstance(selection, dict):
            return _unreplayable("pending delivery has no frozen CAT selection")
        candidate_pool = selection.get("available")
        if not isinstance(candidate_pool, list):
            return _unreplayable("pending CAT candidate pool is missing")
        selected_pool_item = next(
            (
                item for item in candidate_pool
                if isinstance(item, dict) and item.get("item_id") == session.current_question_id
            ),
            None,
        )
        if (
            not isinstance(selected_pool_item, dict)
            or snapshot.get("id") != session.current_question_id
            or placement.get("band") != selected_pool_item.get("band")
            or placement.get("module_id") != selected_pool_item.get("module_id")
        ):
            return _unreplayable("pending question differs from frozen CAT delivery evidence")
        try:
            pending_replay = _pending_selection_check(
                selection, events, session.current_question_id
            )
        except PlacementReplayError as exc:
            return {
                "replay_status": "mismatch",
                "reason": str(exc),
                "response_count": len(events),
                "answered_replay": answered_replay,
            }

    complete = session.current_question_id is None and session.ended_at is not None
    return {
        "replay_status": "verified" if complete else "partial_verified",
        "session_id": str(session_id),
        "response_count": len(events),
        "session_complete": complete,
        "answered_replay": answered_replay,
        "pending_selection": pending_replay,
    }
