"""Background job service for async task execution.

Series 22.6: Process queued jobs (email, exports, model training, etc.)
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Select, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job

logger = logging.getLogger("whetzy")

# A running job must prove continued ownership. If the lease expires, the
# reaper marks the outcome unknown; it never requeues a possibly side-effecting job.
JOB_LEASE_SECONDS = 120
JOB_HEARTBEAT_SECONDS = 30
JOB_HEARTBEAT_TIMEOUT_SECONDS = 15
JOB_HANDLER_DEFAULT_TIMEOUT_SECONDS = 900


def _utcnow_naive() -> datetime:
    """Return UTC in the naive convention used by the existing TIMESTAMP schema."""
    return datetime.now(UTC).replace(tzinfo=None)


class JobLeaseLostError(RuntimeError):
    """The worker could no longer renew the lease for its current job."""

    code = "job_lease_lost_outcome_unknown"


class JobHandlerTimeoutError(TimeoutError):
    """The registered handler exceeded its declared execution deadline."""

    code = "job_handler_timeout_outcome_unknown"


# Registry of job handlers and their maximum wall-clock execution time.
_JOB_HANDLERS: dict[str, Callable[[Job, AsyncSession], Any]] = {}
_JOB_HANDLER_TIMEOUT_SECONDS: dict[str, int] = {}


def register_job_handler(
    job_type: str,
    *,
    timeout_seconds: int = JOB_HANDLER_DEFAULT_TIMEOUT_SECONDS,
) -> Callable[..., Any]:
    """Register a job handler with an explicit positive execution deadline."""
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or timeout_seconds <= 0
    ):
        raise ValueError("job handler timeout must be a positive integer number of seconds")

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        _JOB_HANDLERS[job_type] = func
        _JOB_HANDLER_TIMEOUT_SECONDS[job_type] = timeout_seconds
        logger.info(
            "Registered job handler: %s (timeout: %ds)",
            job_type,
            timeout_seconds,
        )
        return func
    return decorator


class DisabledJobTypeError(RuntimeError):
    """A legacy job type has no approved producer/contract and cannot run online."""

    code = "job_type_disabled"

    def __init__(self, job_type: str, reason: str) -> None:
        self.job_type = job_type
        self.reason = reason
        # The type comes from a persisted row; keep it out of exception text.
        super().__init__(self.code)


class UnknownJobTypeError(RuntimeError):
    """A queued job has no registered implementation."""

    code = "unknown_job_type"


# These names existed in the original queue model/handler examples but have no
# approved durable queue producer/contract. Email delivery uses fire-and-forget
# dispatch; CSV has no approved export schema; DKT retraining is offline-only.
# Keep them explicit so old rows fail terminally, never as successful no-ops
# and never through an automatic retry.
_DISABLED_JOB_TYPES: dict[str, str] = {
    "send_email": "use the existing transactional email service; queued delivery has no producer",
    "export_csv": "no approved CSV schema, authorization contract or producer",
    "dkt_retrain": "DKT is offline-only; model retraining is not an online worker capability",
    "reactivation_check": (
        "email dispatch is fire-and-forget and has no durable provider acknowledgement; "
        "use the periodic service until a delivery-aware job contract is implemented"
    ),
}


async def execute_job(job: Job, db: AsyncSession) -> dict[str, Any]:
    """Execute one approved job type; unsupported/unknown types fail closed."""
    reason = _DISABLED_JOB_TYPES.get(job.job_type)
    if reason is not None:
        raise DisabledJobTypeError(job.job_type, reason)

    handler = _JOB_HANDLERS.get(job.job_type)
    if handler is None:
        raise UnknownJobTypeError(UnknownJobTypeError.code)

    timeout_seconds = _JOB_HANDLER_TIMEOUT_SECONDS.get(
        job.job_type,
        JOB_HANDLER_DEFAULT_TIMEOUT_SECONDS,
    )
    deadline = asyncio.timeout(timeout_seconds)
    try:
        async with deadline:
            result = await handler(job, db)
        return result or {}
    except TimeoutError as exc:
        # Distinguish our wall-clock deadline from a provider's own TimeoutError.
        if deadline.expired():
            logger.error(
                "Job %d (%s) exceeded its execution deadline (%ds)",
                job.id,
                job.job_type,
                timeout_seconds,
            )
            raise JobHandlerTimeoutError(JobHandlerTimeoutError.code) from exc
        logger.error(
            "Job %d (%s) handler raised; outcome requires reconciliation (error_type=%s)",
            job.id,
            job.job_type,
            type(exc).__name__,
        )
        raise
    except Exception as exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
        # Provider/DB exception messages may contain credentials or personal data.
        logger.error(
            "Job %d (%s) handler raised; outcome requires reconciliation (error_type=%s)",
            job.id,
            job.job_type,
            type(exc).__name__,
        )
        raise


def claim_query(max_jobs: int = 1) -> Select[tuple[Job]]:
    """Build the single-job claim query with row-level skip-locked ownership."""
    if max_jobs != 1:
        raise ValueError("job worker leases require a single-job claim")
    return (
        select(Job)
        .where(Job.status == "queued")
        .order_by(Job.created_at, Job.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )


async def _release_unstarted_claims(
    db: AsyncSession,
    claim_tokens: dict[int, UUID],
) -> None:
    """Release only rows still carrying this exact UUID claim."""
    await db.rollback()
    for job_id, claim_token in claim_tokens.items():
        await db.execute(
            update(Job)
            .where(
                Job.id == job_id,
                Job.status == "running",
                Job.claim_token == claim_token,
            )
            .values(
                status="queued",
                started_at=None,
                claim_token=None,
                heartbeat_at=None,
                lease_expires_at=None,
                completed_at=None,
                error=None,
            )
            .execution_options(synchronize_session=False)
        )
    await db.commit()


async def claim_pending_jobs(db: AsyncSession, max_jobs: int = 1) -> list[Job]:
    """Claim one job; per-job leases intentionally forbid unheartbeated batch tails."""
    if max_jobs != 1:
        raise ValueError("job worker leases require max_jobs=1; claim one job per cycle")
    jobs = list((await db.scalars(claim_query(1))).all())
    now = _utcnow_naive()
    lease_expires_at = now + timedelta(seconds=JOB_LEASE_SECONDS)
    claim_tokens = {job.id: uuid4() for job in jobs}
    for job in jobs:
        job.status = "running"
        job.started_at = now
        job.claim_token = claim_tokens[job.id]
        job.heartbeat_at = now
        job.lease_expires_at = lease_expires_at
    try:
        await db.commit()
    except asyncio.CancelledError:
        # No handler has run yet. The random token prevents cleanup from
        # overwriting a successor worker's claim after rollback releases locks.
        try:
            await asyncio.shield(_release_unstarted_claims(db, claim_tokens))
        except Exception as exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
            await db.rollback()
            logger.error(
                "Could not release unstarted job claims during shutdown (error_type=%s)",
                type(exc).__name__,
            )
        raise
    except Exception:
        # The claim commit acknowledgement may be lost. Conditional UUID updates
        # release only rows still owned by this exact claim.
        try:
            await _release_unstarted_claims(db, claim_tokens)
        except Exception as exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
            await db.rollback()
            logger.error(
                "Could not release unstarted job claims after commit failure (error_type=%s)",
                type(exc).__name__,
            )
        raise
    return jobs



async def renew_job_lease(
    db_factory: Callable[..., Any],
    job_id: int,
    claim_token: UUID,
) -> None:
    """Extend one job lease only while its UUID claim is still authoritative."""
    now = _utcnow_naive()
    async with db_factory() as heartbeat_db:
        result = await heartbeat_db.execute(
            update(Job)
            .where(
                Job.id == job_id,
                Job.status == "running",
                Job.claim_token == claim_token,
                Job.lease_expires_at > now,
            )
            .values(
                heartbeat_at=now,
                lease_expires_at=now + timedelta(seconds=JOB_LEASE_SECONDS),
            )
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            await heartbeat_db.rollback()
            raise JobLeaseLostError(JobLeaseLostError.code)
        await heartbeat_db.commit()


async def _job_lease_heartbeat_loop(
    db_factory: Callable[..., Any],
    job_id: int,
    claim_token: UUID,
) -> None:
    """Renew a job lease on an independent DB session while its handler runs."""
    while True:
        await asyncio.sleep(JOB_HEARTBEAT_SECONDS)
        async with asyncio.timeout(JOB_HEARTBEAT_TIMEOUT_SECONDS):
            await renew_job_lease(db_factory, job_id, claim_token)


async def _execute_job_with_lease(
    job: Job,
    db: AsyncSession,
    db_factory: Callable[..., Any] | None,
    claim_token: UUID,
) -> dict[str, Any]:
    """Run a handler with a separate-session heartbeat, fencing lost owners."""
    if db_factory is None:
        return await execute_job(job, db)

    handler_task = asyncio.create_task(execute_job(job, db), name=f"job-handler-{job.id}")
    heartbeat_task = asyncio.create_task(
        _job_lease_heartbeat_loop(db_factory, job.id, claim_token),
        name=f"job-heartbeat-{job.id}",
    )
    try:
        done, _ = await asyncio.wait(
            {handler_task, heartbeat_task},
            return_when=asyncio.FIRST_COMPLETED,
        )
        if heartbeat_task in done:
            heartbeat_error = heartbeat_task.exception()
            handler_task.cancel()
            await asyncio.gather(handler_task, return_exceptions=True)
            if heartbeat_error is not None:
                raise JobLeaseLostError(JobLeaseLostError.code) from heartbeat_error
            raise JobLeaseLostError(JobLeaseLostError.code)
        return await handler_task
    except BaseException:
        if not handler_task.done():
            handler_task.cancel()
        await asyncio.gather(handler_task, return_exceptions=True)
        raise
    finally:
        if not heartbeat_task.done():
            heartbeat_task.cancel()
        await asyncio.gather(heartbeat_task, return_exceptions=True)


async def recover_expired_job_leases(
    db: AsyncSession,
    *,
    now: datetime | None = None,
) -> int:
    """Fail expired claims as unknown; never requeue work with possible side effects."""
    cutoff = now or _utcnow_naive()
    result = await db.execute(
        update(Job)
        .where(
            Job.status == "running",
            Job.claim_token.is_not(None),
            or_(
                Job.lease_expires_at.is_(None),
                Job.lease_expires_at <= cutoff,
            ),
        )
        .values(
            status="failed",
            result=None,
            error="job_lease_expired_outcome_unknown: reconcile external effects before manual retry",
            completed_at=cutoff,
            claim_token=None,
            heartbeat_at=None,
            lease_expires_at=None,
        )
        .execution_options(synchronize_session=False)
    )
    recovered = max(0, int(result.rowcount or 0))
    await db.commit()
    if recovered:
        logger.warning(
            "Marked %d expired or invalid job lease(s) failed for manual side-effect reconciliation",
            recovered,
        )
    return recovered


async def _fail_claim_missing_token(db: AsyncSession, job: Job) -> bool:
    """Fail closed if a claimed running row somehow has no ownership UUID."""
    completed_at = _utcnow_naive()
    result = await db.execute(
        update(Job)
        .where(
            Job.id == job.id,
            Job.status == "running",
            Job.claim_token.is_(None),
        )
        .values(
            status="failed",
            result=None,
            error="job_claim_token_missing: refusing to execute an unowned job claim",
            completed_at=completed_at,
            heartbeat_at=None,
            lease_expires_at=None,
        )
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        await db.rollback()
        logger.warning(
            "Job %d missing claim token but row ownership/state changed; no mutation applied",
            job.id,
        )
        return False
    await db.commit()
    job.status = "failed"
    job.result = None
    job.error = "job_claim_token_missing"
    job.completed_at = completed_at
    job.heartbeat_at = None
    job.lease_expires_at = None
    logger.error("Job %d failed closed because its claim token was absent", job.id)
    return True


async def _persist_terminal_job_state(
    db: AsyncSession,
    job: Job,
    job_id: int,
    claim_token: UUID,
    *,
    status: str,
    result: dict[str, Any] | None,
    error: str | None,
) -> bool:
    """Persist a terminal state only while this worker still owns the claim."""
    completed_at = _utcnow_naive()
    ownership_conditions = [
        Job.id == job_id,
        Job.status == "running",
        Job.claim_token == claim_token,
    ]
    if status == "done":
        # A handler that outlives its lease cannot claim success merely because
        # the reaper has not run yet. The unknown-outcome path may still fail
        # the row while the same UUID remains authoritative.
        ownership_conditions.append(
            Job.lease_expires_at > completed_at
        )
    update_result = await db.execute(
        update(Job)
        .where(*ownership_conditions)
        .values(
            status=status,
            result=result,
            error=error,
            completed_at=completed_at,
            claim_token=None,
            heartbeat_at=None,
            lease_expires_at=None,
        )
        .execution_options(synchronize_session=False)
    )
    if update_result.rowcount != 1:
        await db.rollback()
        logger.warning(
            "Job %d terminal transition skipped: claim ownership changed", job_id
        )
        return False

    await db.commit()
    # Keep the in-session object coherent for callers/tests; SQL was already
    # persisted with the claim guard above.
    job.status = status
    job.result = result
    job.error = error
    job.completed_at = completed_at
    job.claim_token = None
    job.heartbeat_at = None
    job.lease_expires_at = None
    return True


async def _record_unknown_job_outcome(
    db: AsyncSession,
    job: Job,
    job_id: int,
    claim_token: UUID,
    *,
    reason_code: str,
    detail: str,
) -> bool:
    """Roll back uncommitted DB work and record an outcome that must not retry."""
    await db.rollback()
    message = f"{reason_code}: {detail}; reconcile side effects before any manual retry"
    return await _persist_terminal_job_state(
        db,
        job,
        job_id,
        claim_token,
        status="failed",
        result=None,
        error=message,
    )


async def process_pending_jobs(
    db: AsyncSession,
    max_jobs: int = 1,
    *,
    db_factory: Callable[..., Any] | None = None,
) -> int:
    """Claim and execute approved jobs without retrying uncertain side effects."""
    jobs = await claim_pending_jobs(db, max_jobs)
    if not jobs:
        return 0

    count = 0
    for job in jobs:
        job_id = job.id
        claim_token = job.claim_token
        if claim_token is None:
            await _fail_claim_missing_token(db, job)
            count += 1
            continue

        try:
            result = await _execute_job_with_lease(job, db, db_factory, claim_token)
        except asyncio.CancelledError:
            try:
                await asyncio.shield(
                    _record_unknown_job_outcome(
                        db,
                        job,
                        job_id,
                        claim_token,
                        reason_code="job_execution_cancelled_outcome_unknown",
                        detail="worker interrupted the handler",
                    )
                )
            except Exception as persist_exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
                await db.rollback()
                logger.error(
                    "Could not persist cancelled job outcome for %d (error_type=%s)",
                    job_id,
                    type(persist_exc).__name__,
                )
            raise
        except (DisabledJobTypeError, UnknownJobTypeError) as exc:
            # These guards run before any handler, so no side effect was started.
            try:
                await _persist_terminal_job_state(
                    db,
                    job,
                    job_id,
                    claim_token,
                    status="failed",
                    result=None,
                    error=exc.code,
                )
            except Exception as persist_exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
                await db.rollback()
                logger.error(
                    "Could not persist rejected job %d (error_type=%s)",
                    job_id,
                    type(persist_exc).__name__,
                )
                raise
        except Exception as exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
            # A handler can perform an external side effect and then raise. Do
            # not label it as a safely retryable failure.
            logger.error(
                "Job %d (%s) execution outcome is uncertain (error_type=%s)",
                job_id,
                job.job_type,
                type(exc).__name__,
            )
            try:
                await _record_unknown_job_outcome(
                    db,
                    job,
                    job_id,
                    claim_token,
                    reason_code=(
                        JobLeaseLostError.code
                        if isinstance(exc, JobLeaseLostError)
                        else JobHandlerTimeoutError.code
                        if isinstance(exc, JobHandlerTimeoutError)
                        else "job_execution_outcome_unknown"
                    ),
                    detail=type(exc).__name__,
                )
            except Exception as persist_exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
                await db.rollback()
                logger.error(
                    "Could not persist unknown outcome for job %d (error_type=%s)",
                    job_id,
                    type(persist_exc).__name__,
                )
        else:
            try:
                await _persist_terminal_job_state(
                    db,
                    job,
                    job_id,
                    claim_token,
                    status="done",
                    result=result or {},
                    error=None,
                )
                if job.status == "done":
                    logger.info("Job %d completed: %s", job_id, job.job_type)
                else:
                    await _record_unknown_job_outcome(
                        db,
                        job,
                        job_id,
                        claim_token,
                        reason_code="job_terminal_lease_expired_outcome_unknown",
                        detail="terminal success was rejected after lease expiry",
                    )
            except asyncio.CancelledError:
                try:
                    await asyncio.shield(
                        _record_unknown_job_outcome(
                            db,
                            job,
                            job_id,
                            claim_token,
                            reason_code="job_terminal_commit_cancelled_outcome_unknown",
                            detail="handler returned but terminal commit was interrupted",
                        )
                    )
                except Exception as persist_exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
                    await db.rollback()
                    logger.error(
                        "Could not persist terminal-commit cancellation for job %d (error_type=%s)",
                        job_id,
                        type(persist_exc).__name__,
                    )
                raise
            except Exception as exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
                # The COMMIT may have succeeded even if its acknowledgement was
                # lost. The status='running' guard ensures we never overwrite a
                # committed 'done' state; if still running, mark it unknown.
                logger.error(
                    "Job %d terminal commit outcome is uncertain (error_type=%s)",
                    job_id,
                    type(exc).__name__,
                )
                try:
                    await _record_unknown_job_outcome(
                        db,
                        job,
                        job_id,
                        claim_token,
                        reason_code="job_terminal_commit_outcome_unknown",
                        detail=type(exc).__name__,
                    )
                except Exception as persist_exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.
                    await db.rollback()
                    logger.error(
                        "Could not reconcile terminal commit for job %d (error_type=%s)",
                        job_id,
                        type(persist_exc).__name__,
                    )
        count += 1

    return count


async def job_worker_loop(db_factory: Callable[..., Any], poll_interval: int = 5) -> None:
    """Background worker: poll for jobs and execute them.
    
    Run this in app lifespan:
        job_worker_task = asyncio.create_task(job_worker_loop(AsyncSessionLocal))
    """
    logger.info("Job worker started (poll interval: %ds)", poll_interval)
    
    while True:
        try:
            async with db_factory() as db:
                await recover_expired_job_leases(db)
                await process_pending_jobs(db, db_factory=db_factory)
            await asyncio.sleep(poll_interval)
        except asyncio.CancelledError:
            logger.info("Job worker shutting down")
            break
        except Exception as exc:  # noqa: BLE001 -- worker must contain arbitrary handler and persistence failures.  # el bucle del worker sobrevive a cualquier error
            logger.error("Job worker error (error_type=%s)", type(exc).__name__)
            await asyncio.sleep(poll_interval * 2)  # Back off on error


# Legacy callable names remain import-compatible, but are deliberately not
# registered as executable worker handlers. execute_job classifies their job
# types as disabled and the worker records a terminal failure for any legacy row.
async def handle_send_email(job: Job, db: AsyncSession) -> dict[str, Any]:
    raise DisabledJobTypeError(job.job_type, _DISABLED_JOB_TYPES["send_email"])


async def handle_export_csv(job: Job, db: AsyncSession) -> dict[str, Any]:
    raise DisabledJobTypeError(job.job_type, _DISABLED_JOB_TYPES["export_csv"])


async def handle_dkt_retrain(job: Job, db: AsyncSession) -> dict[str, Any]:
    raise DisabledJobTypeError(job.job_type, _DISABLED_JOB_TYPES["dkt_retrain"])


async def handle_reactivation_check(job: Job, db: AsyncSession) -> dict[str, Any]:
    """Legacy import shim; queue execution is disabled until delivery is acknowledged."""
    raise DisabledJobTypeError(job.job_type, _DISABLED_JOB_TYPES["reactivation_check"])


@register_job_handler("run_payouts", timeout_seconds=120)
async def handle_run_payouts(job: Job, db: AsyncSession) -> dict[str, Any]:
    """Prepare eligible payout rows on UTC day 15; never transfers funds.

    The service enforces the calendar day and minimum threshold. A later manual
    payout/transfer remains a separately authorized owner action.
    """
    from app.services.periodic import process_monthly_payouts

    today = datetime.now(UTC)
    # The service enforces the real UTC payout day (15th). Never rewrite the
    # calendar date here: a manually queued job must not bypass the schedule.
    result = await process_monthly_payouts(db, now=today)
    await db.commit()
    return {**result, "instructor_count": result["processed_count"]}
