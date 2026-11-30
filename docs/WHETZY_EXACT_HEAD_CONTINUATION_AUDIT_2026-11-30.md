# Whetzy — exact-HEAD continuation audit

**Cut-off:** 2026-11-30  
**Repository:** `Neopram/whetzy`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489) — OPEN / DRAFT / unmerged  
**Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**Code HEAD inspected before this documentation commit:** `df05bb16aee820dcb4438683f67c6c0d06db2a3e`  
**Base:** `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`  
**PR snapshot:** 1,634 commits; 454 changed paths.

> This report is an append-only checkpoint for the code SHA above. Creating this report and adding its index entry advances the PR branch with documentation-only commits. Always re-read the live PR head and exact-SHA workflow before using this report as the newest candidate state. Historical checkpoints are not retroactively updated.

## 1. Exact-SHA CI evidence

Workflow run: [46482043309](https://github.com/Neopram/whetzy/actions/runs/46482043309)

| Job | State when inspected | Steps/results |
|---|---|---|
| backend | QUEUED | no executed steps visible |
| frontend | QUEUED | no executed steps visible |
| e2e | QUEUED | no executed steps visible |
| android | QUEUED | no executed steps visible |

**Disposition: NOT VERIFIED.** No job had a result from which to infer test pass/fail. The previous run [46480126672](https://github.com/Neopram/whetzy/actions/runs/46480126672) targeted the earlier SHA `36037f6a3e941fa8ed4bb9e4f36ae98a98fc324e`; it is not evidence for `df05bb1…`.

Do not treat QUEUED as a test failure, a pass, or a release approval. A candidate is not verified until each required job has a runner, steps, logs, artifacts and a result tied to that exact SHA.

## 2. Documentation drift that must remain visible

The following documents do not describe the inspected HEAD:

| Document | SHA/checkpoint still stated | Disposition |
|---|---|---|
| [RELEASE_READINESS_2026-11-30.md](RELEASE_READINESS_2026-11-30.md) | `ea5cf08784c883ba180b9162900a9f438ea80d2f` in its header; an addendum also references `36037f6…` | Historical snapshots; do not use as current SHA metadata |
| [WAVE_STATUS_UPDATE_2026-11-30.md](WAVE_STATUS_UPDATE_2026-11-30.md) | `f62b7b237fa923e20647ebf98fbbe463481c3a01` | Historical snapshot |
| [WHETZY_FAST_TRACK_EXECUTION_PLAN_2026-11-30.md](WHETZY_FAST_TRACK_EXECUTION_PLAN_2026-11-30.md) | `927061ee9188386f95dcc417d3512b5605270c51` | Historical planning cut |

Preserve these records for provenance. Use this audit and a fresh live PR/Actions query for the current candidate. Do not silently overwrite old SHA values, run IDs, or conclusions.

## 3. P0 — JavaScript playground isolation

Files inspected:
- `frontend/public/js-worker.js`
- `frontend/public/_headers`
- `frontend/e2e/sandbox.spec.ts`

Observed implementation:
- The app constructs the worker using the same-origin path `new Worker('/js-worker.js')`.
- The worker evaluates submitted JavaScript with `new Function(...)` in its Worker global scope.
- The worker-specific CSP denies outbound connections, child workers, object embedding and normal script sources, while permitting `unsafe-eval` for the exercise code.
- The E2E suite creates host-origin IndexedDB and CacheStorage markers, then attempts to read them from the worker. It expects both reads to be blocked.

**Unresolved security contradiction:** a same-origin Worker is not an isolated origin. APIs such as `indexedDB` and `caches` are origin-scoped storage APIs; the observed `connect-src 'none'` / `worker-src 'none'` policy does not itself revoke those APIs. The inspected worker code does not establish a separate origin or opaque origin for learner code. Therefore the E2E expectation is not supported by the implementation inspected.

This is a source-level finding, not a claim that the E2E has run or that a live data read was executed. The exact-HEAD E2E job is still queued.

**Release disposition: P0 / BLOCKED.** Do not remove or weaken the storage-isolation E2E. Do not mark the playground safe based on CSP headers alone. Resolve through an explicitly reviewed isolation design (for example, a genuinely separate execution origin or an opaque-origin sandbox) and test storage isolation, parent/app access, network access, worker creation, termination/timeout and escape cases in supported browsers. Architecture selection remains subject to the applicable ADR/Owner decision.

## 4. Content gate — Track30 remains NO_GO

Current `content/release_gates.json` reports:
- 32 lessons in scope;
- 420 questions in scope;
- 11 Wikipedia-sourced lessons independently rewritten;
- 100 affected question source citations replaced;
- 8 questions corrected;
- a second independent similarity/originality, factual and pedagogical review remains pending;
- approval fields are null.

Required sign-offs still include review of all 32 lessons and 420 questions and execution of source-license/content-loader tests on a real runner.

**Disposition: NO_GO.** Rewriting content or replacing references is not proof of originality, factual correctness, ambiguity control or pedagogical quality. Do not change the gate to GO without recorded independent evidence.

## 5. Release decision

| Area | Current disposition | Evidence required to close |
|---|---|---|
| Exact-SHA CI | BLOCKED / QUEUED | Four jobs execute and finish on one candidate SHA |
| JavaScript playground isolation | P0 / BLOCKED | Reviewed isolation design plus adversarial browser evidence |
| Track30 content | NO_GO | Independent review and source/license/content-loader results |
| DB and payment integrity | NOT VERIFIED in this checkpoint | Real migration/concurrency/idempotency and sandbox reconciliation runs |
| Privacy, backups and recovery | NOT VERIFIED in this checkpoint | Retention/legal decision records, backup/restore and recovery evidence |
| Strategic expansion D01–D15 / WCE | Scope retained; not a release gate closure | Separate implementation, shadow evaluation and Owner-approved acceptance |

## 6. Next bounded work

1. Diagnose why the four Whetzy jobs remain queued; do not repeatedly enqueue identical workflows without understanding runner assignment.
2. Resolve the playground execution-origin architecture, then keep the storage probe as a mandatory negative test.
3. Complete Track30 independent reviews and source-license/content-loader tests.
4. Execute database migration, payment/idempotency and recovery suites on a real isolated environment.
5. Refresh exact HEAD, base, run and result in a new append-only checkpoint after the next candidate changes.

## 7. Safety and provenance

- No merge to `master`.
- No production deployment or production configuration change.
- No live payment, customer-data or provider operation.
- No change to the Track30 NO_GO decision.
- This checkpoint is documentation and source review only; it is not a test execution report.
