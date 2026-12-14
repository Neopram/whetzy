# QA-02 — Domain state, rollback and replay properties

**Scope:** backend learner-domain state transitions and their immutable audit/replay contract.
**Case:** QA-02-004. **Fixture:** FX-USER-TENANT plus `backend/tests/fixtures/domain_state_properties.json`.
**Evidence status:** authored only; every test is `NOT_RUN`.

## Invariants covered

The deterministic synthetic matrix contains eight distinct pre-states across `practice`, `duel`, `test_out` and `placement`, including correct, incorrect and explicitly unknown outcomes; early and mature learner Elo; low and high mastery; and new/review FSRS cards.

The pure property suite checks that one transition advances attempts exactly once, increments correct/unknown/practice counters according to the source contract, keeps mastery and probabilities bounded, and preserves the rule that an explicit unknown does not update the item's Elo interaction count. Each captured transition must replay as `verified`; replaying it twice must return the same result without mutating the snapshot or the post-transition objects. Tampered BKT/Elo/FSRS/outcome fields must not verify, while unsupported source/version and invalid capture-time metadata fail closed.

The database-backed suite checks three request-level boundaries:

1. Same `event_id` replay returns the immutable first result with events suppressed and leaves one Response, one session answer, one mastery attempt and the same XP total.
2. A second learner cannot reuse another learner's `event_id`; the response is a 409 and does not reveal the correct index/explanation or mutate that learner's session, response count or XP.
3. A synthetic exception is injected after the response has been flushed and session/user/adaptive state has been mutated, but before commit. The real request-scoped DB dependency contract must roll back the transaction; a fresh session verifies the original session, user, question and skill-state values and no Response row.

Existing `backend/tests/integration/test_quiz.py` and `backend/tests/integration/test_quiz_eventos.py` remain the supporting source for the learner/session authorization and event replay contract; the new tests extend this with generated inputs and rollback evidence.

## What this does not prove

The matrix is finite deterministic property-style coverage, **not** Hypothesis fuzzing, exhaustive state-space exploration, concurrent PostgreSQL behavior, or a statistical reliability estimate. It does not prove a production backup/restore or distributed rollback. The database rollback test uses disposable test data and injects an application failure before commit. No production user, real provider, secret, or payment is used.

QA-02-004 is `EXISTING_NOT_RUN`. It must remain `NOT_RUN` until the final validation gate is explicitly opened. Do not treat authored assertions as a pass or as independent verification.
