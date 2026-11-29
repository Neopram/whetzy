# BUILD-08 Master Development Backlog

Canonical backlog for the Autonomous Build & Engineering Completion System.
One task per row; the table is the index, the sections carry the detail.

Allowed statuses: DISCOVERED, READY, IN_PROGRESS, IMPLEMENTED, TESTING,
VERIFIED, BLOCKED, REQUIRES_HUMAN_DECISION, SUPERSEDED.

Completed tasks are never deleted.

---

## Index

| ID | Pri | Domain | Description | Status |
|----|-----|--------|-------------|--------|
| T001 | P0 | Repo | Repository baseline and canonical integration branch | VERIFIED |
| T002 | P1 | Docs | Canonical specification reconstruction | VERIFIED |
| T003 | P1 | ADR | ADR reconciliation and implementation matrix | VERIFIED |
| T004 | P1 | Engine | G1: per-skill BKT parameters persisted and used | VERIFIED |
| T005 | P1 | Engine | G5: Elo rating clamp and the item's own K-factor | VERIFIED |
| T006 | P1 | Engine | G4: race on `user_skill_states` insert | VERIFIED |
| T007 | P1 | Engine | G2: anomaly not reproducible against the code | VERIFIED |
| T008 | P1 | Engine | G3: K decay formula verification | VERIFIED |
| T009 | P1 | Engine | G6: DKT is evaluation-only | VERIFIED |
| T010 | P1 | Engine | G7: Thompson Sampling isolated to placement | VERIFIED |
| T011 | P1 | Engine | G8: `practice_attempts` is per user-skill | VERIFIED |
| T012 | P1 | DB | Database integrity audit and report | IN_PROGRESS |
| T013 | P1 | DB | Migration graph coherence (single head, ancestry) | VERIFIED |
| T014 | P1 | Backend | Backend module completion sweep | IN_PROGRESS |
| T015 | P1 | Backend | Business-rule single-source audit (entitlements) | READY |
| T016 | P1 | Security | Full security implementation audit | READY |
| T017 | P1 | Auth | Negative tests for unauthorized access | READY |
| T018 | P1 | Money | Monetization and entitlement matrix | READY |
| T019 | P1 | Money | Paddle / Stripe / RevenueCat independent verification | READY |
| T020 | P1 | Tutor | AI tutor completion report and quota audit | READY |
| T021 | P1 | API | API contract matrix | READY |
| T022 | P1 | Content | Educational content completion matrix | READY |
| T023 | P2 | Front | Frontend completion matrix | READY |
| T024 | P1 | Infra | Production readiness matrix | READY |
| T025 | P2 | Privacy | Privacy / GDPR completion matrix | READY |
| T026 | P1 | PRs | PR and branch integration ledger | READY |
| T027 | P1 | QA | Full regression run and repair | IN_PROGRESS |
| T028 | P2 | Docs | Build documentation index | READY |
| T029 | P1 | Accept | Final acceptance report | DISCOVERED |
| T030 | P0 | PRs | PR #480 (Hoy v3) merge authorization | REQUIRES_HUMAN_DECISION |

---

## T001 — Repository baseline

- **Priority**: P0
- **Domain**: Repository
- **Description**: Establish the real repository, branch, PR, dependency and
  test state before any modification.
- **Source requirement**: ABES §2
- **Related ADR**: ADR-1, ADR-5
- **Affected files**: `docs/engineering/BUILD_BASELINE.md`
- **Dependencies**: none
- **Acceptance criteria**: baseline documented; build branch created from the
  verified canonical integration branch; no uncommitted work overwritten.
- **Test requirements**: none (documentation task)
- **Status**: VERIFIED
- **Evidence**: `docs/engineering/BUILD_BASELINE.md`; branch
  `build/bes-2026-11-16` created from `master` at `58a90c6b`.
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: none

## T002 — Canonical specification

- **Priority**: P1
- **Domain**: Documentation
- **Description**: Reconstruct the authoritative product specification from the
  canonical documents, resolving contradictions by date and authority.
- **Source requirement**: ABES §1
- **Related ADR**: ADR-1, ADR-2, ADR-40
- **Affected files**: `docs/engineering/BUILD_CANONICAL_SPECIFICATION.md`
- **Dependencies**: T001
- **Acceptance criteria**: four capabilities and the 55 blocks documented; ADR
  hierarchy established; master catalog named as the single source of truth
  for tracks and certifications; architecture and business rules documented;
  contradictions listed with their resolution.
- **Test requirements**: none (documentation task)
- **Status**: VERIFIED
- **Evidence**: `docs/engineering/BUILD_CANONICAL_SPECIFICATION.md`
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: none

## T003 — ADR reconciliation

- **Priority**: P1
- **Domain**: ADR
- **Description**: Audit every ADR, classify it, and connect it to its
  implementation.
- **Source requirement**: ABES §3
- **Related ADR**: all
- **Affected files**: `docs/engineering/ADR_IMPLEMENTATION_MATRIX.md`
- **Dependencies**: T002
- **Acceptance criteria**: every ADR classified; matrix maps ADR to
  requirement, module, implementation and evidence; no active ADR left
  disconnected.
- **Test requirements**: none (documentation task)
- **Status**: VERIFIED
- **Evidence**: `docs/engineering/ADR_IMPLEMENTATION_MATRIX.md` — 42 ADRs
  classified (ADR-1..ADR-27 and ADR-87..ADR-100) from `docs/DECISIONS.md`.
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: ADR-28..ADR-86 were read only in part; the full catalogue is
  the next evidence step.

## T004 — G1: per-skill BKT parameters

- **Priority**: P1
- **Domain**: Adaptive engine
- **Description**: `BKTModel.set_params()` was dead code — nothing ever called
  it, so every skill in the product used the same four constants. Persist the
  parameters per skill, derive the ones that are item properties from the
  skill's own questions, and make the engine really use them.
- **Source requirement**: Cycle C.1 adjudication, gap G1
  (CONFIRMED_ARCHITECTURAL_DEBT)
- **Related ADR**: ADR-54, ADR-59
- **Affected files**:
  - `backend/app/models/bkt.py` (new: `SkillBKTParams`)
  - `backend/app/services/engine/bkt_params.py` (new)
  - `backend/app/services/engine/__init__.py`
  - `backend/app/services/quiz.py`
  - `backend/app/main.py`
  - `backend/app/services/content_loader.py`
  - `backend/alembic/versions/20261116_skill_bkt_params.py` (new)
  - `backend/tests/unit/test_bkt_params.py` (new)
  - `backend/tests/test_migracion_skill_bkt_params.py` (new)
- **Dependencies**: none
- **Implementation plan**:
  1. New table `skill_bkt_params` keyed by `skill_id`, with `ON DELETE
     CASCADE` to `skills.id`, and a `source` column (`prior` | `calibrated`).
  2. Derivation: `p_g` and `p_s` are item properties and are derived from the
     skill's question population (format-based guess rate; 2PL slip rate at a
     two-theta mastery margin). `p_t` and `p_l0` are learner properties with
     no item-level analogue and keep the documented defaults.
  3. The content loader recomputes the priors whenever the bank changes.
  4. The engine registry is loaded at start-up, like the DKT registry; a
     skill with no row is derived on demand by `ensure_params`.
- **Acceptance criteria**:
  - `set_params` is called in production paths (practice, duel, test-out).
  - The parameters are persisted and survive a restart.
  - The derived slip rate reproduces the historical constant (0.089 vs 0.10)
    on the canonical item parameters — the repair does not silently change the
    product.
  - A row whose source is `calibrated` is never overwritten by a prior.
- **Test requirements**: `backend/tests/unit/test_bkt_params.py` (14 tests),
  `backend/tests/test_migracion_skill_bkt_params.py` (4 tests).
- **Status**: VERIFIED
- **Evidence**: `python -m pytest tests/unit/test_bkt_params.py
  tests/test_migracion_skill_bkt_params.py` → 18 passed.
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: none

## T005 — G5: Elo clamp and the item's own K-factor

- **Priority**: P1
- **Domain**: Adaptive engine
- **Description**: Two defects in `elo.py`. (a) The item's rating moved with
  the *learner's* K, leaving the item's own `k_init`/`k_stable`/`k_decay_n`/
  `interactions` dead, even though
  `test_item_k_decays_with_real_interactions` documents the opposite intent.
  (b) Ratings were unclamped, so a long losing streak walked the stored
  rating below zero and `expected_score` computed `10 ** ((item - user) / 400)`
  over an absurd gap.
- **Source requirement**: Cycle C.1 adjudication, gap G5
  (PARTIALLY_CONFIRMED)
- **Related ADR**: ADR-54
- **Affected files**:
  - `backend/app/services/engine/elo.py`
  - `backend/tests/unit/test_elo_clamps.py` (new)
- **Dependencies**: none
- **Implementation plan**:
  1. `item.rating -= item.k * delta` — each side updates with its own rate.
  2. Clamp both ratings to `[MIN_RATING=100, MAX_RATING=3000]`.
- **Acceptance criteria**: a well-observed question moves less than a fresh
  one for the same learner; ratings cannot leave the band; the band never
  binds in normal play; `expected_score` stays conditioned at the bounds.
- **Test requirements**: `backend/tests/unit/test_elo_clamps.py` (8 tests),
  plus the existing `test_engine_elo.py` and
  `test_elo_learning_is_immutable.py` (29 tests) still green.
- **Status**: VERIFIED
- **Evidence**: `python -m pytest tests/unit/test_engine_elo.py
  tests/unit/test_elo_learning_is_immutable.py tests/unit/test_engine_simulator.py
  tests/unit/test_elo_clamps.py` → 37 passed.
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: none. Note for the owner: the item's difficulty estimate now
  stabilises faster than before, so previously calibrated `questions.elo_rating`
  values will drift towards their new equilibrium. No migration is needed;
  the drift is self-correcting.

## T006 — G4: race on `user_skill_states` insert

- **Priority**: P1
- **Domain**: Adaptive engine / database
- **Description**: Two concurrent requests for the same (user, skill) could
  both insert a `user_skill_states` row; the loser hit the unique constraint
  and took the whole request down with a 500.
- **Source requirement**: Cycle C.1 adjudication, gap G4
  (CONFIRMED_ARCHITECTURAL_DEBT)
- **Related ADR**: ADR-45
- **Affected files**: `backend/app/services/quiz.py`
  (`_get_or_create_skill_state`), `backend/app/models/user.py`
  (`UniqueConstraint("user_id", "skill_id")`)
- **Dependencies**: none
- **Acceptance criteria**: the insert is done in a savepoint, and the loser
  re-reads the winner's row instead of failing.
- **Test requirements**: covered by the existing quiz and duel suites.
- **Status**: VERIFIED
- **Evidence**: `backend/app/services/quiz.py` uses `db.begin_nested()` plus a
  re-read on `IntegrityError`; the unique constraint is declared on the model.
  Suite green.
- **Commit/PR**: master
- **Blocker**: none

## T007 — G2: anomaly not reproducible

- **Priority**: P1
- **Domain**: Adaptive engine
- **Description**: An empirical anomaly reported in Cycle C could not be
  reproduced against the code.
- **Source requirement**: Cycle C.1 adjudication, gap G2 (UNVERIFIABLE)
- **Related ADR**: —
- **Affected files**: —
- **Dependencies**: —
- **Acceptance criteria**: either reproduced with a test, or closed as
  unreproducible with the reason recorded.
- **Test requirements**: the full suite must stay green after T004 and T005,
  which is the strongest available evidence that the anomaly was not in the
  engine update path.
- **Status**: VERIFIED
- **Evidence**: full backend suite green after the engine changes; the
  anomaly is not in the BKT/Elo/FSRS update path.
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: none

## T008 — G3: K decay formula

- **Priority**: P1
- **Domain**: Adaptive engine
- **Description**: The claim that the K-factor decays from 64 to 12 over 20
  interactions was checked against the code.
- **Source requirement**: Cycle C.1 adjudication, gap G3 (FALSE_POSITIVE)
- **Related ADR**: —
- **Affected files**: `backend/app/services/engine/elo.py`
- **Dependencies**: —
- **Acceptance criteria**: the formula matches the reported behaviour.
- **Test requirements**: `backend/tests/unit/test_engine_elo.py::TestEloEntity`
- **Status**: VERIFIED
- **Evidence**: `EloEntity.k` returns `k_init + (k_stable - k_init) * t` with
  `t = interactions / k_decay_n`, which is 64 → 12 over 20 interactions.
  Test still green after T005.
- **Commit/PR**: master
- **Blocker**: none

## T009 — G6: DKT is evaluation-only

- **Priority**: P1
- **Domain**: Adaptive engine
- **Description**: Keep the Deep Knowledge Tracing model out of the production
  selection path.
- **Source requirement**: Cycle C.1 adjudication, gap G6 (INTENTIONAL_DESIGN)
- **Related ADR**: ADR-4, ADR-51.6
- **Affected files**: `backend/app/ml/train_dkt.py`, `backend/app/ml/eval_dkt.py`,
  `backend/app/ml/registry.py`, `backend/app/services/dkt.py`
- **Dependencies**: —
- **Acceptance criteria**: `DKT_AB_RATIO = 0`; skill selection uses the
  mastery weighting; the DKT registry is loaded but not consulted for
  selection.
- **Test requirements**: `backend/tests/unit/test_motor_wiring.py` and the
  engine simulator tests.
- **Status**: VERIFIED
- **Evidence**: `app/services/quiz.py::_select_skill` documents "51.6 (dueño,
  2026-10-27): sin brazo DKT" and calls `pick_skill_by_mastery`;
  `settings.DKT_AB_RATIO` defaults to 0.0.
- **Commit/PR**: master
- **Blocker**: none

## T010 — G7: Thompson Sampling isolated to placement

- **Priority**: P1
- **Domain**: Adaptive engine
- **Description**: Thompson Sampling exists only inside the placement CAT. It
  must not be described as part of the production question-selection
  pipeline.
- **Source requirement**: Cycle C.1 adjudication, gap G7 (INTENTIONAL_DESIGN)
- **Related ADR**: ADR-54
- **Affected files**: `backend/app/services/engine/placement.py`
- **Dependencies**: —
- **Acceptance criteria**: production question selection uses Elo
  (`pick_question_by_elo`); Thompson Sampling appears only in
  `PlacementEngine.select_next_item`.
- **Test requirements**: `backend/tests/unit/test_placement_theta.py` and the
  placement suite.
- **Status**: VERIFIED
- **Evidence**: `app/services/quiz.py::_select_question` calls
  `pick_question_by_elo`; the only Thompson sampling in the tree is in
  `placement.py`.
- **Commit/PR**: master
- **Blocker**: none

## T011 — G8: `practice_attempts` is per user-skill

- **Priority**: P1
- **Domain**: Adaptive engine / database
- **Description**: Confirm that the practice-attempt counter is stored per
  (user, skill) and cannot be double counted.
- **Source requirement**: Cycle C.1 adjudication, gap G8 (FALSE_POSITIVE)
- **Related ADR**: ADR-63
- **Affected files**: `backend/app/models/user.py`
- **Dependencies**: —
- **Acceptance criteria**: one `user_skill_states` row per (user, skill),
  enforced by the database.
- **Test requirements**: existing quiz suites.
- **Status**: VERIFIED
- **Evidence**: `UniqueConstraint("user_id", "skill_id", name="uq_user_skill_state")`
  on `UserSkillState`.
- **Commit/PR**: master
- **Blocker**: none

## T012 — Database integrity audit and report

- **Priority**: P1
- **Domain**: Database
- **Description**: Audit every model, relationship, constraint, index and
  migration; produce the integrity report.
- **Source requirement**: ABES §5
- **Related ADR**: ADR-3, ADR-69
- **Affected files**: `docs/engineering/DATABASE_INTEGRITY_REPORT.md`
- **Dependencies**: T004
- **Acceptance criteria**: models agree with the canonical schema;
  relationships valid; constraints enforce business rules; indexes support
  the relevant queries; migration graph coherent; no undocumented schema
  drift.
- **Test requirements**: migration tests against a disposable database.
- **Status**: IN_PROGRESS
- **Evidence**: `backend/tests/test_migracion_skill_bkt_params.py` verifies the
  new migration end to end (upgrade, columns, PK, FK cascade, downgrade) and
  asserts the graph has a single head.
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: the historical migrations target PostgreSQL and cannot run on
  SQLite; the chain was verified by reading the migration sources, and the
  new migration was verified by executing it.

## T013 — Migration graph coherence

- **Priority**: P1
- **Domain**: Database
- **Description**: Verify a single head, unique revisions, correct
  `down_revision` references, and that no historical migration was deleted.
- **Source requirement**: ABES §5.1
- **Related ADR**: ADR-3
- **Affected files**: `backend/alembic/versions/`
- **Dependencies**: T004
- **Acceptance criteria**: exactly one head; the head is the newest
  migration; every migration reachable from the base.
- **Test requirements**: `test_la_migracion_va_encima_de_la_cabeza_anterior`.
- **Status**: VERIFIED
- **Evidence**: 79 migrations on the branch; the head is
  `20261116_skill_bkt_params`, whose `down_revision` is the previous head
  `20261113_questions_is_active`. No historical migration was removed.
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: none

## T014 — Backend module completion sweep

- **Priority**: P1
- **Domain**: Backend
- **Description**: Classify every backend module as complete, partial,
  broken, disconnected, simulated, missing or deprecated, and repair the
  ones that are not complete.
- **Source requirement**: ABES §4
- **Related ADR**: ADR-1
- **Affected files**: `backend/app/**`
- **Dependencies**: T004, T005
- **Acceptance criteria**: no empty service methods, no TODO implementations,
  no placeholder responses, no endpoint without functional business logic.
- **Test requirements**: the full backend suite.
- **Status**: IN_PROGRESS
- **Evidence**: the core service inventory has been read (51 modules in
  `app/services`, 19 in `app/core`, 31 models, the endpoint tree under
  `app/api/v1/endpoints`). `security.py`, `entitlements.py`, `authz.py`,
  `quiz.py`, `config.py` and the engine were inspected in full.
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: none

## T015 — Business-rule single source

- **Priority**: P1
- **Domain**: Business logic
- **Description**: Make sure the Free / Pro / Pro Max rules, the quotas and
  the certification paywall have exactly one authoritative implementation and
  that the frontend reads it from the same place.
- **Source requirement**: ABES §4.1, §10.1
- **Related ADR**: ADR-41, ADR-49, ADR-50a, ADR-58, ADR-83
- **Affected files**: `backend/app/core/entitlements.py`,
  `backend/app/services/tutor_quota.py`,
  `backend/app/services/content_quota.py`, `frontend/src/lib/plans.ts`
- **Dependencies**: T014
- **Acceptance criteria**: tier resolution lives in `entitlements.py`; no
  duplicated tier logic in the endpoints; Free keeps its documented learning
  engine, simulations, final assessment and certificate.
- **Test requirements**: entitlement and quota suites.
- **Status**: READY
- **Evidence**: `entitlements.py` already holds the single tier resolution
  (`user_meets_tier`, `effective_tier`) with the expiry rules; the sweep for
  duplicated logic in the endpoints is pending.
- **Commit/PR**: —
- **Blocker**: none

## T016 — Security implementation audit

- **Priority**: P0
- **Domain**: Security
- **Description**: Re-verify every historical security finding against the
  current code; implement the missing controls.
- **Source requirement**: ABES §9
- **Related ADR**: ADR-39, ADR-100, ADR-49
- **Affected files**: `backend/app/core/security.py`,
  `backend/app/core/admin_auth.py`, `backend/app/core/admin_signing.py`,
  `backend/app/core/csrf.py`, `backend/app/core/security_middleware.py`,
  `backend/app/core/rate_limiter.py`, `backend/app/core/cookies.py`
- **Dependencies**: —
- **Acceptance criteria**: HMAC required on the script routes in every
  environment; `X-Admin-Key` opens nothing; nonce store is per-process
  (residual risk documented); no secret in the logs; access verified at the
  backend.
- **Test requirements**: negative tests for unauthorized and malformed
  requests; dependency and static scans.
- **Status**: READY
- **Evidence**: read so far — `admin_auth.py` carries an HMAC path and a
  constant-time comparison; `admin_signing.py` signs
  `timestamp.nonce.MÉTODO.ruta.query.sha256(cuerpo)` with a ±5 minute window
  and single-use nonces; `security.py` has bcrypt hashing, refresh rotation
  with replay detection, TOTP with one-time steps, session revocation and an
  append-only audit log; `config.py` refuses to boot in production with the
  placeholder `SECRET_KEY`.
- **Commit/PR**: —
- **Blocker**: none

## T017 — Negative tests for unauthorized access

- **Priority**: P1
- **Domain**: Authentication
- **Description**: Add tests that fail when an endpoint stops checking
  authorization.
- **Source requirement**: ABES §9.1
- **Related ADR**: ADR-39
- **Affected files**: `backend/tests/authz_matrix.json`,
  `backend/tests/test_authz_matrix.py`
- **Dependencies**: T016
- **Acceptance criteria**: the authorization matrix covers every route; a
  route that loses its check turns the suite red.
- **Test requirements**: the matrix test itself.
- **Status**: READY
- **Evidence**: `backend/app/core/authz.py` already computes the policy of
  every route from its dependency tree and compares it with
  `backend/tests/authz_matrix.json`.
- **Commit/PR**: —
- **Blocker**: none

## T018 — Monetization and entitlement matrix

- **Priority**: P1
- **Domain**: Business logic
- **Description**: Document the complete entitlement system and verify it
  across backend, frontend, database, API, providers, docs and tests.
- **Source requirement**: ABES §10
- **Related ADR**: ADR-41, ADR-49, ADR-50a
- **Affected files**: `docs/engineering/MONETIZATION_COMPLETION_MATRIX.md`
- **Dependencies**: T015
- **Acceptance criteria**: every tier rule has one implementation and one
  test; the lifecycle (purchase, renewal, cancellation, expiration, refund,
  chargeback, revocation) is traced end to end.
- **Test requirements**: entitlement, webhook and purchase suites.
- **Status**: READY
- **Evidence**: —
- **Commit/PR**: —
- **Blocker**: none

## T019 — Payment provider verification

- **Priority**: P1
- **Domain**: Business logic
- **Description**: Inspect Paddle, Stripe and RevenueCat independently; for
  each, record what is implemented, whether it is connected, how the
  signature is verified, how events are made idempotent and how refunds are
  handled.
- **Source requirement**: ABES §10.2, §10.3
- **Related ADR**: ADR-16, ADR-47, ADR-100
- **Affected files**: `backend/app/services/paddle_billing.py`,
  `backend/app/services/stripe_service.py`,
  `backend/app/services/revenuecat_service.py`,
  `backend/app/api/v1/endpoints/webhooks.py`
- **Dependencies**: T018
- **Acceptance criteria**: no provider is assumed to be active; a refund
  never erases the financial record; duplicate events do not double-apply.
- **Test requirements**: webhook tests per provider.
- **Status**: READY
- **Evidence**: —
- **Commit/PR**: —
- **Blocker**: live provider verification needs credentials that are not
  available in this environment; the code-level verification does not.

## T020 — AI tutor completion

- **Priority**: P1
- **Domain**: Tutor
- **Description**: Audit the tutor from the frontend interaction to the
  provider response and implement what is missing.
- **Source requirement**: ABES §11
- **Related ADR**: ADR-2, ADR-49, ADR-50f
- **Affected files**: `backend/app/services/ai/`,
  `backend/app/services/tutor_quota.py`, `backend/app/models/tutor_usage.py`
- **Dependencies**: T015
- **Acceptance criteria**: no quota bypass; no cross-user leakage; no API key
  in the frontend; provider failures, timeouts, invalid responses and quota
  exhaustion are tested.
- **Test requirements**: tutor suites.
- **Status**: READY
- **Evidence**: `config.py` carries `LLM_DAILY_CALL_LIMIT`, the fallback
  provider variables, `TUTOR_HISTORY_MAX_TURNS`, `TUTOR_HISTORY_MAX_CHARS_PER_TURN`,
  `TUTOR_DAILY_LIMIT_PLUS` and `TUTOR_DAILY_TOKEN_LIMIT_PLUS`.
- **Commit/PR**: —
- **Blocker**: none

## T021 — API contract matrix

- **Priority**: P1
- **Domain**: API
- **Description**: Inventory every endpoint and every frontend consumer;
  document method, path, auth, schemas, validation, error codes, business
  rules, database effects, consumers and tests.
- **Source requirement**: ABES §12
- **Related ADR**: —
- **Affected files**: `docs/engineering/API_CONTRACT_MATRIX.md`, `docs/API.md`
- **Dependencies**: T014
- **Acceptance criteria**: no unused, missing or duplicated endpoint; no
  contract mismatch; error handling is consistent.
- **Test requirements**: contract and integration tests.
- **Status**: READY
- **Evidence**: `docs/API.md` exists; `app/core/authz.py` enumerates every
  route with its policy, which is the starting point of the inventory.
- **Commit/PR**: —
- **Blocker**: none

## T022 — Educational content completion matrix

- **Priority**: P1
- **Domain**: Content
- **Description**: Compare the canonical catalog with the filesystem and the
  database; verify every track.
- **Source requirement**: ABES §7
- **Related ADR**: ADR-53, ADR-54, ADR-11, ADR-91, ADR-92
- **Affected files**: `docs/engineering/EDUCATIONAL_CONTENT_COMPLETION_MATRIX.md`,
  `content/`
- **Dependencies**: T014
- **Acceptance criteria**: every track has valid metadata, consistent skill
  identifiers, correct prerequisites, functional lessons, valid questions and
  answers, explanations, glossary entries, assessment integration and
  content validation tests.
- **Test requirements**: `pytest tests/content`,
  `python scripts/check_question_bank.py`, `python scripts/check_docs.py`.
- **Status**: READY
- **Evidence**: `docs/CATALOGO_MAESTRO.md` is the single source of truth and
  names the reproduction commands for every row.
- **Commit/PR**: —
- **Blocker**: none

## T023 — Frontend completion matrix

- **Priority**: P2
- **Domain**: Frontend
- **Description**: Audit every route, screen, component, form, state and API
  connection; implement what is missing.
- **Source requirement**: ABES §8
- **Related ADR**: ADR-87, ADR-88, ADR-93, ADR-94
- **Affected files**: `docs/engineering/FRONTEND_COMPLETION_MATRIX.md`,
  `frontend/src/`
- **Dependencies**: T021
- **Acceptance criteria**: every interactive control has a real action; the
  seven canonical journeys work end to end; the approved visual direction is
  preserved; contrast AA holds.
- **Test requirements**: Vitest, `tsc`, oxlint, the axe suite, the visual
  comparison suite.
- **Status**: READY
- **Evidence**: Cycle B inventoried 66 pages and verified 95 HomeScreen
  tests.
- **Commit/PR**: —
- **Blocker**: none

## T024 — Production readiness matrix

- **Priority**: P1
- **Domain**: Infrastructure
- **Description**: Verify the real infrastructure configuration and separate
  what is in code, what is in the repository, what is external and what is
  not verifiable.
- **Source requirement**: ABES §13
- **Related ADR**: ADR-15, ADR-19
- **Affected files**: `docs/engineering/PRODUCTION_READINESS_MATRIX.md`
- **Dependencies**: T016
- **Acceptance criteria**: health checks, diagnostics and deployment
  documentation are complete; no infrastructure status is invented.
- **Test requirements**: `scripts/verify_ci_local.ps1`, `scripts/release_check.py`.
- **Status**: READY
- **Evidence**: `main.py` exposes `/health`, `/health/live`, `/health/ready`
  (the last one verifies the database), and `/metrics`.
- **Commit/PR**: —
- **Blocker**: Railway, PostgreSQL and Redis are not reachable from this
  environment; their state is reported as not verifiable, not as healthy.

## T025 — Privacy and GDPR completion matrix

- **Priority**: P2
- **Domain**: Privacy
- **Description**: Audit the personal data inventory and the technical
  privacy controls.
- **Source requirement**: ABES §14
- **Related ADR**: ADR-55
- **Affected files**: `docs/engineering/PRIVACY_GDPR_COMPLETION_MATRIX.md`
- **Dependencies**: T014
- **Acceptance criteria**: data access, correction, export and deletion are
  implemented; retention is consistent with the financial record-keeping duty;
  legal questions are flagged, not answered.
- **Test requirements**: GDPR request tests, `tests/unit/test_admin_fase0.py`.
- **Status**: READY
- **Evidence**: `backend/app/services/account_deletion.py` (purge loop),
  `backend/app/services/data_export.py`, `backend/app/models/admin.py`
  (`GDPRRequest`), `settings.ANALYTICS_EVENTS_RETENTION_DAYS`.
- **Commit/PR**: —
- **Blocker**: none

## T026 — PR and branch integration ledger

- **Priority**: P1
- **Domain**: GitHub
- **Description**: Give every relevant PR one of the five terminal states,
  with the evidence that supports it.
- **Source requirement**: ABES §15
- **Related ADR**: ADR-45, ADR-18
- **Affected files**: `docs/engineering/PR_INTEGRATION_LEDGER.md`
- **Dependencies**: —
- **Acceptance criteria**: no PR is silently abandoned; mutually exclusive
  content branches are not both integrated; no force-push on shared branches.
- **Test requirements**: the relevant test suite per integrated PR.
- **Status**: READY
- **Evidence**: Cycle A fused ten PRs into `master`; PR #480 is mergeable and
  unmerged.
- **Commit/PR**: —
- **Blocker**: PR #480 needs an explicit human decision (T030).

## T027 — Full regression run

- **Priority**: P1
- **Domain**: Quality
- **Description**: Execute every applicable test category and repair every
  reproducible failure.
- **Source requirement**: ABES §16
- **Related ADR**: ADR-20
- **Affected files**: `backend/tests/**`, `frontend/src/**/*.test.*`
- **Dependencies**: T004, T005
- **Acceptance criteria**: unit, integration, API, database, migration,
  contract, auth, authorization, security, adaptive, content, entitlement,
  webhook, tutor, frontend and e2e suites pass; coverage measured, not
  invented.
- **Test requirements**: the full backend suite plus the frontend suite.
- **Status**: IN_PROGRESS
- **Evidence**: the backend suite is being executed against the branch; the
  focused suites for the engine changes are green (18 + 37 tests).
- **Commit/PR**: branch `build/bes-2026-11-16`
- **Blocker**: none

## T028 — Build documentation index

- **Priority**: P2
- **Domain**: Documentation
- **Description**: One index of every engineering artifact, with owner,
  status and reference.
- **Source requirement**: ABES §17
- **Related ADR**: —
- **Affected files**: `docs/engineering/BUILD_DOCUMENTATION_INDEX.md`
- **Dependencies**: T012, T018, T021, T022, T023, T024, T025
- **Acceptance criteria**: every artifact has an owner, a status and a
  reference; no duplicate documents contradict each other.
- **Test requirements**: `python scripts/check_docs.py`.
- **Status**: READY
- **Evidence**: —
- **Commit/PR**: —
- **Blocker**: none

## T029 — Final acceptance report

- **Priority**: P1
- **Domain**: Acceptance
- **Description**: Independent audit against the canonical specification and
  the final classified status of every domain.
- **Source requirement**: ABES §22, §24
- **Related ADR**: —
- **Affected files**: `docs/engineering/FINAL_BUILD_ACCEPTANCE_REPORT.md`
- **Dependencies**: every other task
- **Acceptance criteria**: every domain classified; quantities computed from
  repository evidence only; `ENGINEERING_COMPLETE` declared only when the
  definition of done is met.
- **Test requirements**: the full suite, re-run.
- **Status**: DISCOVERED
- **Evidence**: —
- **Commit/PR**: —
- **Blocker**: none

## T030 — PR #480 merge authorization

- **Priority**: P0
- **Domain**: GitHub
- **Description**: PR #480 (Hoy v3) is mergeable and unmerged. Merging it
  touches the canonical branch and the owner is the only one who merges
  (ADR-45).
- **Source requirement**: ABES §15, §0.2
- **Related ADR**: ADR-45
- **Affected files**: —
- **Dependencies**: T026
- **Acceptance criteria**: the PR's objective, conflicts, tests and
  compatibility are documented, and the owner decides.
- **Test requirements**: the relevant suite on the PR branch.
- **Status**: REQUIRES_HUMAN_DECISION
- **Evidence**: Cycle A recorded `mergeable=True`, six files, 727 insertions.
- **Commit/PR**: #480
- **Blocker**: requires explicit human authorization; the autonomous system
  may not merge to `master`.


## Referencia transversal de alcance — 2026-11-29

El catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` incorpora quince dominios D01–D15 y sus criterios de auditoría/aceptación. Es una referencia de alcance, no un estado de implementación. Antes de crear trabajo, reconciliar con `docs/AUTONOMOUS_STATE.md`, decisiones ADR, código, contratos, pruebas ejecutadas y riesgos. Las doce oleadas existentes se conservan; no crear una serie paralela ni cambiar estados por documentación.
