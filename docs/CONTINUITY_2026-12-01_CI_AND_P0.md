# Whetzy — continuity: real CI run and P0 remediation

**Date:** 2026-12-01  
**Repository:** `Neopram/whetzy`  
**Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489) — remains OPEN / DRAFT / unmerged  
**Baseline candidate inspected:** `3d5d4ce24eaad00dce0d060fc0e3b08ab4848fc3`  
**Baseline workflow:** [CI run 46490643616](https://github.com/Neopram/whetzy/actions/runs/46490643616)

This note replaces the previous assumption that the runner assignment blocker was still preventing all execution. It records the first exact-SHA workflow that actually ran after the earlier `runner_id=0` failures.

## 1. Runner blocker — acceptance met, root cause not proven

Run `46490643616` assigned a real runner and exposed steps/logs for all four jobs:

| Job | Job ID | Result | What the result proves |
|---|---:|---|---|
| backend | `142101974210` | FAILURE | Runner, checkout, dependency installation and Track30 gate executed |
| frontend | `142101974083` | FAILURE | Runner, checkout, npm install, audit, typecheck, lint and Vitest executed |
| E2E | `142101973600` | FAILURE | Runner, containers, migrations/seeding, Playwright install and browser tests executed |
| Android | `142101974364` | SUCCESS | Runner built web assets, synced Capacitor and assembled/uploaded the debug APK |

Issue [#491](https://github.com/Neopram/whetzy/issues/491) was closed as completed because its stated acceptance criterion—four jobs assigned to runners with visible steps/logs—was met. This does **not** prove why earlier dispatches had `runner_id=0`, nor that the account-level issue cannot recur. Reopen if later runs again fail before runner assignment.

Android SUCCESS is only an unsigned debug-build smoke result. It is not a signed store release or a web-production approval.

## 2. Failures exposed by the real run

### Backend

The backend job stopped at the first Track30 structural gate. Three duplicate question stems were reported:

- ES and EN duplicate stem shared by `q300103_003` and `q300203_007`: “¿Qué es el Incremento en Scrum?” / “What is the Increment in Scrum?”
- EN duplicate stem shared by `q300204_012` and `q300204_015`: “What commitment does the Definition of Done represent?”

Because this gate failed early, PostgreSQL fresh migration, downgrade/re-upgrade, source-license guard, restore propagation test, dependency audit, lint, type checks and pytest were skipped in that backend job. They are NOT VERIFIED by this run.

### Frontend unit tests

Vitest reported 2 failed tests and 2,306 passed tests (2,308 total). Both failures were in `src/test/hooks.useRuntime.test.tsx`: jsdom did not load the real sandbox iframe and the host watchdog expired. The unit test now models the iframe/MessagePort handshake; browser isolation remains the responsibility of Playwright E2E and is not mocked in the security suite.

### Browser E2E

The E2E run reported 18 failed tests. The strongest categories visible in the report were:

- JS opaque-origin sandbox bootstrap/runtime tests timed out without a frame result.
- JS exercise result did not reach the quiz output assertion.
- Tutor tests could not find the expected Home “Study now” CTA.
- Mobile landing tests could not locate the expected accessible demo figure.
- “Today” and screen-skeleton layout-shift tests exceeded the strict CLS target.
- The admin billing review and certifying-exam navigation tests also failed.

These failures are not converted into passes by documentation or by changing thresholds. Each category needs its own exact-SHA regression.

## 3. Implemented corrections after the baseline run

The following changes were committed to this PR branch after inspecting the logs:

1. `content/questions/track30_agile/mod3002.json`:
   - `q300203_007` now tests when a usable Increment may be released, including before Sprint end once it meets the Definition of Done.
   - `q300204_015` now tests the shared Definition of Done when multiple Scrum Teams work on one product.
   - Both retain the official Scrum Guide 2020 primary source and have distinct ES/EN stems, options and explanations.
2. `frontend/public/_headers` and `frontend/vite.config.ts`:
   - Removed `X-Frame-Options: SAMEORIGIN` for `/js-sandbox-frame.html`, which can reject a sandboxed document whose origin is intentionally opaque.
   - Kept `frame-ancestors 'self'`, the `sandbox="allow-scripts"` attribute without `allow-same-origin`, the pinned inline bootstrap hash, `worker-src blob:` and `connect-src 'none'`.
3. `frontend/e2e/sandbox.spec.ts`:
   - Asserts the embedding policy (`frame-ancestors 'self'`) and absence of the incompatible XFO header.
   - Keeps the real Chromium tests for storage isolation, network/import denial, forged result messages, timeout and recovery.
4. `frontend/src/test/hooks.useRuntime.test.tsx`:
   - jsdom unit tests now mock only the host/frame port handshake instead of expecting jsdom to navigate a real iframe.
   - Real-origin security claims remain gated on browser E2E.
5. `docs/DECISIONS.md`:
   - ADR-10B records the XFO compatibility amendment; it does not weaken the execution-origin boundary.

Relevant implementation commits:
- `1e445779d0819cecc6ee7f9d00e953a853931866` — Track30 duplicate question remediation.
- `3aea06c0768b2fcf470be9e7ab32c521f11af320` — remove XFO on opaque sandbox frame.
- `4bea08f665e0a7cc9c9e7b4ea3be3f283d9a6348` — mirror header behavior in Vite.
- `8bb0b1ca49d3388eaf167532463fa25076d251b8` — browser security assertions.
- `f6566a023a16887cd114377c5eabadef25c82643` — jsdom runtime test harness.
- `d35bf5cc8bc1da6faab7307431f390dd23860215` — ADR-10B amendment.

## 4. Gate dispositions — do not conflate implementation with approval

| Gate | Current disposition |
|---|---|
| Runner assignment | OPERATIONALLY UNBLOCKED for run 46490643616; recurrence monitoring remains |
| Track30 structural integrity | Remediated duplicate stems in code; exact-HEAD re-execution pending |
| Track30 independent content review | PENDING — all 32 lessons and 420 questions still require independent factual, pedagogical, ES/EN and similarity review |
| JavaScript sandbox architecture | Owner-directed implementation recorded in ADR-10B |
| JavaScript sandbox Chromium isolation | PENDING exact-SHA rerun after XFO removal |
| Firefox/WebKit sandbox matrix | PENDING |
| Frontend unit suite | PENDING exact-SHA rerun after jsdom harness correction |
| E2E full suite | FAIL on baseline; subsequent categories remain open until rerun |
| PostgreSQL migration lifecycle | NOT RUN in baseline backend job due to early Track30 gate failure |
| Production release | NOT READY |

Track30 stays `NO_GO` in `content/release_gates.json`. The offline structural guard is not a substitute for editorial review, legal licensing review or independent sign-off. Do not populate `approved_at` / `approved_by` with invented reviewers.

## 5. Safety and continuity

- PR #489 remains OPEN / DRAFT. No merge, production deployment, master mutation, production migration, payment activation or payout execution is authorized by this work.
- Preserve the existing branch and unrelated work.
- The next exact-SHA CI run must evaluate the changes above. First inspect backend gate, frontend unit tests and the sandbox E2E results; then diagnose remaining independent E2E categories (tutor, landing, CLS, admin and certifying exam).
- Continue updating this file or append a new dated addendum after each material run. Keep test-written, test-executed, PASS, owner approval and independent review as separate states.


## Continuation addendum — T03/T04/T05 and documentation guard (2026-12-01)

**Code/documentation audit cut:** `edde848e08a9aa976533e390902295721d651b72`; PR #489 remains OPEN / DRAFT / unmerged.

### Ledger (T03)

A read-only reproduction of the parser logic in `scripts/ledger.py` against the current `docs/AUTONOMOUS_STATE.md` returned:
- 172 operational rows, 39 HUMAN-BLOCKED rows, 31 series, 10 invariants;
- no duplicate IDs, no UNKNOWN states and no executable task without an acceptance criterion;
- generated phase table identical line by line after natural ID ordering.

Disposition: **STATIC PASS only**. The official command `python scripts/ledger.py check` must still run on a CI runner.

### Domain reconciliation (T04)

The recursive Git tree for the audited PR head was complete (`truncated=false`, 5,115 blobs). Matrix D01–D15 now identifies existing code/migration/test paths or an explicit gap. It deliberately refuses false equivalences:
- D08 Career & Workforce: a marketing page and a background-job queue are not a career matching backend.
- D14 accessibility: an automated accessibility spec and UI kit are not a complete WCAG 2.2 AA manual/assistive-technology audit.
- D01 cognitive engines are not, by themselves, a fully integrated longitudinal Digital Twin.
- D03 sandbox implementation is not approved until adversarial real-browser checks pass.

Disposition: **RECONCILED-STATIC / VALIDATION-PENDING**. File existence does not imply tests passed.

### CI hardening (T05)

The workflow pins checkout/setup-python/setup-node/setup-java/upload-artifact to the upstream tag commit SHAs, adds workflow-level `permissions: contents: read`, and introduces per-PR concurrency with `cancel-in-progress: true`. The current workflow run must validate the syntax and actual behavior. Older queued runs created before concurrency was added may remain in queue; the latest commit should be the authoritative run.

### Documentation guard

The inventory fix added the four missing live Markdown files and reconciled the summary. Static check against the audited Git tree now returns:
- 293 inventory rows and 293 unique paths;
- no duplicate inventory paths;
- no live tracked Markdown path missing from the inventory;
- exact class totals: normativo 29, referencia 115, histórico 93, legal 39, obsoleto 6, operativo 3, auditoría 6, seguridad 1, checkpoint histórico 1 (total 293).

This supports the relevant static portion of check_docs [22], but the complete `scripts/check_docs.py` and relative-link guard still require CI execution.

### Current acceptance state

- Track30 structural audit: internal PASS; independent factual/originality/pedagogy/legal sign-off still pending; release gate stays NO_GO.
- Frontend: PASS on prior exact SHA `d01f06d0676c049e92e1963c943b8efb31f3fa49` (298 test files / 2,308 tests, no failures, audit/typecheck/build etc.). Do not transfer that PASS to the newer documentation/CI HEAD without rerun.
- PostgreSQL fresh migration and downgrade/re-upgrade: PASS on earlier run after Track30 structure gate passed; rerun remains required on current code HEAD.
- Sandbox P0: Issue #492 OPEN. No browser-origin isolation sign-off until Playwright adversarial test result on exact HEAD, then Firefox/WebKit.
- No merge, production deploy, production DB migration, payment activation or payout execution.

Next session should inspect the newest workflow run for the live PR HEAD first, then continue with actual failures. The canonical batch state is in `docs/WHETZY_EXECUTION_BATCHES_2026-11-30.md`; domain map in `docs/WHETZY_DOMAIN_RECONCILIATION_MATRIX_2026-11-30.md`; Track30 audit in `docs/WHETZY_TRACK30_INTERNAL_AUDIT_2026-12-01.md`.

## Continuation addendum — persistent session checkpoint (2026-12-01)

Implemented on the existing PR branch, without touching `master` or production:

- `scripts/session_checkpoint.py`: atomically writes a versioned JSON cursor containing branch, PR, anchor SHA, active task, exact substep, next action, pending/completed steps, changed/uncommitted paths, verification evidence and the last CI run.
- `resume` refuses a protected branch, a branch mismatch or a checkpoint anchor that is no longer an ancestor of HEAD. It reports commits after the checkpoint and uncommitted paths instead of resetting or guessing.
- `save --commit` creates a dedicated commit containing only `docs/SESSION_CHECKPOINT.json`; unrelated staged/unstaged files are not included. Dirty worktrees are rejected by default. `--allow-dirty` records the affected paths but explicitly does not preserve their contents.
- `scripts/test_session_checkpoint.py` exercises save/resume, dirty-worktree protection, branch mismatch, protected-branch refusal and malformed JSON using temporary Git repositories. Local isolated run: 5 tests passed.
- CI runs this standard-library test immediately after checkout/setup-python. Exact-SHA GitHub execution remains pending; local test PASS is not CI PASS.

The checkpoint is the session's execution cursor, not a second task ledger. `AUTONOMOUS_STATE.md` and ADRs remain authoritative for task status, acceptance criteria and owner decisions. No merge, deployment, production migration, pricing/entitlement change or financial-rail activation is authorized.


**CI sequencing clarification:** a checkpoint-only commit still updates the PR head and triggers this repository's `pull_request` workflow; `paths-ignore` is not sufficient because GitHub evaluates the changed-file set for the whole PR. The ineffective filter was removed. Do not rewrite the checkpoint just to record the CI run of its own commit; look up the run by the current PR HEAD and record its result at the next substantive checkpoint. This avoids creating another SHA that cancels the run being observed.
