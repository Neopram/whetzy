# Whetzy — release readiness checkpoint

**Cut-off:** 2026-11-30 (UTC)  
**Repository:** `Neopram/whetzy`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489) — OPEN / DRAFT / unmerged  
**Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**Observed HEAD:** `ea5cf08784c883ba180b9162900a9f438ea80d2f`  
**Base:** `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`

This is a point-in-time audit. It supersedes earlier HEAD/count/CI snapshots for this cut-off only. It does not claim that the repository was checked out or that tests were executed locally.

## 1. Remote repository facts

Compared base to the exact observed HEAD using GitHub's compare endpoint:

| Measure | Observed |
|---|---:|
| Commits ahead | 1,456 |
| Commits behind | 0 |
| Changed paths returned by PR file listing | 430 |
| PR state | OPEN |
| Draft | Yes |
| Merged | No |

The branch exists and is reachable. No merge or deployment was performed during this audit.

## 2. CI evidence at the exact HEAD

Workflow run: [46321990862](https://github.com/Neopram/whetzy/actions/runs/46321990862)

| Job | Conclusion | Runner ID | Steps |
|---|---|---:|---|
| backend | failure | 0 | null |
| frontend | failure | 0 | null |
| e2e | failure | 0 | null |
| android | failure | 0 | null |

**Interpretation:** these jobs did not provide evidence of checkout, command execution, or test execution. This is neither a functional test failure nor a pass. Root cause (Actions policy, billing/quota, permissions, service availability, or another pre-runner cause) is not established by this response. Do not retry identical runs as a substitute for diagnosing the runner.

**Gate:** BLOCKED until a runner is assigned and steps/logs exist for the current candidate SHA.

## 3. ADR governance audit

The existing `docs/engineering/ADR_IMPLEMENTATION_MATRIX.md` is not a complete current ADR audit:

- Its declared source snapshot refers to `master 58a90c6b` and branch `build/bes-2026-11-16`, not this candidate.
- It classifies 48 ADRs.
- It explicitly says ADR-28 through ADR-86 were not classified.
- It still describes ADR-10 as a Blob-URL Worker implementation, while `docs/DECISIONS.md` contains a 2026-11-30 amendment specifying a dedicated `/js-worker.js`, per-worker CSP and MessagePort design.
- Therefore its status counts and classifications must not be presented as a complete assessment of the current branch.

**Required ADR close-out:** enumerate every ADR and amendment in `docs/DECISIONS.md`; identify supersession and conflicts; trace each active decision to current code, API/schema, migration, consumer, test and operational evidence; classify each as implemented, integrated, tested, verified, blocked, superseded, deferred or requiring Owner decision. A test file alone is not test evidence. A code reference alone is not runtime verification.

No ADR should be silently rewritten to make the implementation appear compliant. Superseding decisions must be additive and traceable.

## 4. Migration graph — static inspection only

The 15 migration files added/changed in the current PR file set form this declared ancestry:

```text
20261128_shared_controls
  -> 20261128_glossary_skill_id
  -> 20261129_cert_price_numeric
  -> 20261129_credit_ledger_lot_idx
  -> 20261129_cert_purchase_revoked
  -> 20261130_exam_question_snapshots
  -> 20261130_session_delivery_snapshots
  -> 20261130_engine_transition_snapshots
  -> 20261130_test_out_engine_ledger
  -> 20261130_bkt_parameter_provenance
  -> 20261130_learning_assistance_events
  -> 20261130_admin_action_log_context
  -> 20261130_job_claim_token
  -> 20261130_provider_event_log
  -> 20261130_admin_failure_audit
```

This is a static read of revision/down_revision declarations, not proof that Alembic loads one head or that any migration succeeds. The repository's migration inventory has varied across historical reports (89, 92, 94); do not publish one total as verified until a script counts the exact source tree at this SHA and `alembic heads/history` execute successfully.

**Gate:** disposable PostgreSQL fresh install, upgrade from each supported baseline, downgrade, re-upgrade, constraints/index/data checks, and proof that production was not touched. No production migration is authorized by this report.

## 5. Release-blocking domains

| Domain | Current evidence | Release disposition |
|---|---|---|
| GitHub Actions / test execution | Four jobs, no runner/steps | BLOCKED |
| PostgreSQL / Alembic | Static ancestry only; no fresh/upgrade/downgrade/re-upgrade run | BLOCKED |
| Authentication / authorization / security | Code and tests exist; exact-SHA adversarial runtime evidence absent | BLOCKED |
| Billing / Paddle / entitlements / payouts | Hardening and regression tests exist; provider sandbox, concurrency and reconciliation evidence absent | BLOCKED; payouts remain disabled |
| Academic engine (BKT/FSRS/Elo/IRT/CAT/EAP) | Snapshots, provenance and replay code/tests present; tests unexecuted; live calibration not demonstrated | IMPLEMENTED_UNVERIFIED |
| Privacy / export / purge / retention | Code and fixtures added; DB runtime and legal retention decisions remain | BLOCKED / OWNER DECISION |
| Track30 content | `content/release_gates.json` says `NO_GO`; independent review of 32 lessons and 420 questions remains | NO-GO |
| JS execution sandbox | Dedicated worker/CSP design and E2E tests present; browser adversarial execution absent | BLOCKED |
| Frontend / UX / accessibility | Unit/E2E additions present; no current-SHA execution or complete accessibility sign-off | BLOCKED |
| Android | CI job did not execute; signing and store gates are separate | BLOCKED |
| iOS | Requires macOS/Xcode, signing and store setup | EXTERNAL / OWNER BLOCKED |
| Backup / restore / rollback / operations | Runbooks and scripts exist; current-candidate restore/rollback drill not evidenced | BLOCKED |

## 6. Twelve-wave acceptance model

Keep the existing twelve-wave plan; do not create a parallel numbering system. For every wave, record implementation separately from integration, tests written, tests executed, security review, operational verification and Owner acceptance.

| Wave | Acceptance boundary | Current release state |
|---|---|---|
| 0. Reconciliation and truth | Exact SHA, branch/PR lineage, ADR and artifact inventory | PARTIAL — this checkpoint updates the exact remote baseline; ADR inventory remains incomplete |
| 1. Integrity and P0 trust | Authz, transactions, migrations, jobs, payments, privacy | BLOCKED — runtime validation absent |
| 2. Deep education | Engine correctness, replay, calibration, curriculum quality | PARTIAL / BLOCKED — replay implementation present; calibration and content sign-offs outstanding |
| 3. Visual system | Design tokens, responsive screens, visual regression, accessibility | BLOCKED — exact-SHA execution/sign-off absent |
| 4. Playground and projects | JS/Python/SQL sandbox boundaries, project execution and persistence | BLOCKED — browser isolation E2E absent |
| 5. Atlas and gamification | Catalog, progression, rewards and state consistency | PARTIAL — static/code evidence only |
| 6. Contextual tutor | Context, provider quotas, fallback, safety and evaluation | PARTIAL — integration tests unexecuted; quality evaluation outstanding |
| 7. Business and administration | Plans, billing, entitlements, Owner actions and audit | BLOCKED — provider sandbox and reconciliation outstanding |
| 8. Legal, privacy and IP | Licenses, notices, export/purge, retention, rights review | BLOCKED — Track30 NO-GO and retention decisions outstanding |
| 9. Architecture and operations | Deploy, observability, jobs, DB, backup/restore and rollback | BLOCKED — runner and operational drills absent |
| 10. Growth and support | Acquisition, support workflows, analytics and experiments | PARTIAL / DEFERRED for web release where not required; no unsupported production claims |
| 11. Integrated acceptance and release | All P0/P1 gates, full regression, staging smoke, rollback and Owner sign-off | BLOCKED |

A wave may be implementation-complete while remaining release-blocked. Never infer a global percentage by averaging unlike states.

## 7. Web release candidate — required gates

The first target is a **web release candidate**, not an automatic production deployment.

1. Establish an authorized runner or reproducible isolated environment; record OS, toolchain, exact SHA, commands, logs and artifacts.
2. Run migration graph checks and PostgreSQL fresh/upgrade/downgrade/re-upgrade on disposable databases.
3. Run backend focused regressions, full pytest, Ruff and mypy.
4. Run frontend unit tests, typecheck, lint and production build.
5. Run real-browser E2E for authentication, billing sandbox, quiz/duel, projects/sandbox, worker isolation, tutor, privacy and administration.
6. Run Android build/test as its own gate; do not confuse it with web acceptance.
7. Run security review, dependency/license checks, accessibility, performance and content gates.
8. Exercise backup and restore, staging deployment, health/smoke checks, observability and rollback.
9. Freeze a candidate SHA and produce an evidence-linked acceptance report.
10. Obtain the Owner's explicit approval before merging to `master`, applying production migrations, enabling payment rails/payouts, changing production flags or deploying.

## 8. Explicitly prohibited conclusions/actions

- Do not call this branch production-ready.
- Do not mark CI, tests, migration execution, browser isolation, payment sandbox or restore as PASS without exact-SHA evidence.
- Do not enable payouts, activate additional payment rails, promote BKT parameters or approve Track30 by documentation alone.
- Do not merge PR #489 or deploy to production under this audit.
- Do not use a production database for migration experiments.
- Do not overwrite or discard unrelated work to make the branch smaller.

## 9. Next executable work

1. Owner/maintainer diagnoses why Actions jobs have runner ID 0 and no steps; enable an authorized runner or approve an isolated alternative.
2. Run the exact-SHA smoke and migration graph; stop on first reproducible failure.
3. Execute PostgreSQL migration lifecycle and focused P0 regressions.
4. Reconcile all ADRs and the twelve-wave ledger against the current tree, replacing stale status snapshots with evidence-backed addenda.
5. Close the highest-severity code defects found by those runs; repeat tests on each resulting SHA.
6. Only then proceed to the full release gate.

**Final status at this cut-off: NOT RELEASE-READY.** The branch contains substantial implementation and test additions, but CI has not executed the candidate and critical external/Owner gates remain. This is an evidence-based stop, not a judgment that all untested code is defective.


## Evidence addendum — continued work, 2026-11-30

After the initial checkpoint, three additional documentation commits were added to this branch:

- `804c2f32f6fdeccb4d61fc350c5e9a6c59fc1156`: this release-readiness checkpoint.
- `a5487a469fe399a2086e6681f5da4ce3f7be3b59`: complete inventory of decision-log headings.
- `9bc3c3e3fea81292335cc1a5f1d3c926d63abf3e`: explicit historical-scope warning and link to the current ADR inventory in the implementation matrix.
- `4439998641cf4b70c8b9c0760f62778e4a7820c6`: current-branch evidence and stale-snapshot warning added to `WHETZY_SCORECARD.md`.

The decision log contains **96 decision headings**, not 100 contiguous identifiers. Numeric gaps 42, 43, 44 and 64 have no corresponding decision records. The inventory file records all 96 headings and marks implementation as unassessed; it does not claim that 96 decisions are implemented or fully reviewed.

The historical implementation matrix was amended to state clearly that its previous table is partial and uses a stale baseline. The scorecard now warns that its body is a 2026-11-02 snapshot and must not be used as a current score.

### Latest exact candidate evidence

Latest observed branch commit at this addendum: `4439998641cf4b70c8b9c0760f62778e4a7820c6`. Compare to base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`: 1,489 commits ahead, 0 behind.

Workflow runs after the documentation commits:
- `46396379161`: backend, frontend, E2E and Android all failed with `steps=null`.
- `46396534738`: backend, frontend, E2E and Android all failed with `steps=null`.

No checkout or test command is evidenced in either run. The runner issue is tracked at [#491](https://github.com/Neopram/whetzy/issues/491). A PR comment records the ADR inventory and runner blocker.

### Canonical roadmap clarification

The repository's `docs/AUTONOMOUS_STATE.md` is the canonical execution ledger and currently lists open work by numbered series (including series 55, 54, 53, 52, 51, 50, 49, 43, 42, 41, 40, 39, 37, 35, 34, 32, 31, 30, 29, 28, 27, 26, 24, 23, 22, 21, 19, 18, 17, 14 and 11). The earlier twelve-wave release view in this document is a release acceptance grouping, **not a replacement for those canonical series or their generated ledger states**. Do not mark the underlying series complete based on this summary.

**Disposition remains NOT RELEASE-READY.** Documentation reconciliation has improved; product implementation, exact-SHA execution and external/Owner acceptance gates remain open.


## Additional P0 security finding — JavaScript Worker origin storage

A direct read of `frontend/public/js-worker.js` and `frontend/e2e/sandbox.spec.ts` found a remaining boundary gap. The worker is created as a same-origin dedicated Worker. The current E2E checks deny network fetch, imported scripts and nested workers and protect the MessagePort result channel, but do not test origin storage APIs. A same-origin Worker may still access origin-scoped IndexedDB and CacheStorage; `connect-src 'none'` does not prove storage isolation.

Tracked as [issue #492](https://github.com/Neopram/whetzy/issues/492). Release disposition: **P0 BLOCKED** until an opaque-origin/equivalently reviewed isolation boundary is implemented and real-browser tests prove denial of IndexedDB and CacheStorage access, in addition to the existing network and channel tests. Do not describe the current Worker CSP as a complete sandbox boundary.


## Latest PR checkpoint — after P0 sandbox finding

- Current PR #489 HEAD: `4096d9121568567ea6a71034bb57ae025b9a1dd5`.
- PR remains OPEN / DRAFT / unmerged; base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- GitHub PR metadata at this checkpoint: 1,491 commits, 432 changed files, +39,929 / −3,218; mergeable metadata is not release acceptance.
- Latest workflow with inspected jobs: `46396534738` on the preceding documentation candidate. Backend, frontend, E2E and Android all failed with `steps=null`; no test execution is evidenced. The latest HEAD has no associated PR-triggered workflow run in the current query.
- P0 blockers tracked: [#491 Actions runner assignment](https://github.com/Neopram/whetzy/issues/491) and [#492 JavaScript Worker origin storage isolation](https://github.com/Neopram/whetzy/issues/492).

No product-code change, merge, production migration, payment activation or deployment was made during this continuation. The latest work is audit/evidence documentation and issue tracking; code remediation and runtime acceptance remain open.



## Exact-HEAD continuation — 2026-11-30 12:55 UTC

### Remote candidate refresh

The PR metadata was re-read after the previous checkpoint. The current values are:

- HEAD: `0d7a87ad168de0abd9ab11fe729b093e0afebab9`
- Base: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`
- PR #489: OPEN / DRAFT / unmerged; mergeable metadata is true but is not a release gate.
- 1,492 commits; 432 changed files; +39,940 / −3,218; 0 commits behind master.

The earlier header and prior addenda in this report are historical snapshots. This section is the latest observed remote checkpoint.

### Latest CI attempt on this exact HEAD

Workflow run [46396966743](https://github.com/Neopram/whetzy/actions/runs/46396966743) is associated with this candidate. Its four jobs (backend, frontend, E2E and Android) all completed with `failure`, but each job response has `steps=null` and no job logs URL. No checkout, build or test execution is evidenced. This is still a pre-execution infrastructure blocker, not a functional test failure and not a pass. Issue [#491](https://github.com/Neopram/whetzy/issues/491) remains the tracking item.

### Migration documentation drift — confirmed against current PR files

A fresh enumeration of all 432 PR-changed paths returns 15 changed Alembic revision files. Their directly fetched `revision` / `down_revision` declarations form this suffix:

```text
20261128_shared_controls
  -> 20261128_glossary_skill_id
  -> 20261129_cert_price_numeric
  -> 20261129_credit_ledger_lot_idx
  -> 20261129_cert_purchase_revoked
  -> 20261130_exam_question_snapshots
  -> 20261130_session_delivery_snapshots
  -> 20261130_engine_transition_snapshots
  -> 20261130_test_out_engine_ledger
  -> 20261130_bkt_parameter_provenance
  -> 20261130_learning_assistance_events
  -> 20261130_admin_action_log_context
  -> 20261130_job_claim_token
  -> 20261130_provider_event_log
  -> 20261130_admin_failure_audit
```

This confirms that the current changed-migration suffix continues **past** `20261130_job_claim_token` to `20261130_admin_failure_audit`. However, it does not prove that the entire Alembic source tree has exactly one head: the full graph still requires a runtime `ScriptDirectory`/Alembic check.

The canonical ledger's invariant currently names `20261130_job_claim_token` as its expected source tip and says 92 revisions are documented. Its later session history separately records an 89-revision audit ending at `20261130_bkt_parameter_provenance`. Those are stale relative to the 15-file changed-migration suffix now present in this PR. Do **not** hand-edit the generated ledger or promote the later revision to a verified global head. Reconcile the invariant and historical note only after counting the complete source tree and running `alembic heads`, `alembic history`, fresh upgrade, downgrade and re-upgrade against a disposable PostgreSQL database.

### Disposition

- ADR inventory: 96 headings found; implementation and operational compliance remain unassessed ADR by ADR.
- Migration lifecycle: BLOCKED; static suffix only.
- CI/test execution: BLOCKED; no steps or logs on exact HEAD.
- JS sandbox: P0 BLOCKED by issue #492 (same-origin worker storage access not covered by current tests).
- Track30: NO-GO per `content/release_gates.json`.
- PR remains draft and unmerged. No production changes, merge, deployment, payment activation or production migration were performed.

**No global completion percentage is issued.** The next valid action for CI and database validation requires an authorized runner or an explicitly approved isolated environment; the connector used for this remote audit cannot execute the repository's test suite.



## Documentation commit checkpoint — 2026-11-30

The evidence addendum above records the candidate that was audited before this report update. This commit itself advances the PR head:

- New HEAD: `b87e6339b24e8a633a52ae480b15da594b588c19`
- PR #489: OPEN / DRAFT / unmerged; 1,493 commits; 432 changed files; +39,996 / −3,218.
- The report file was re-fetched at this commit and its appended evidence section was verified.
- The workflow-run lookup for this new documentation-only HEAD returned no associated PR-triggered run at query time. Therefore the latest observed executable CI evidence remains run `46396966743` on parent HEAD `0d7a87ad168de0abd9ab11fe729b093e0afebab9`, with all four jobs lacking steps/logs.

This commit changes documentation only; it does not remediate the worker isolation issue, run tests, validate migrations, or change release disposition.



## Exact-head continuation — ADR, billing and financial regression tranche

### Remote candidate at this addendum

- PR #489 HEAD: `fa1fd9cc8830e2715046339470c5585d543f2e1a`
- Base: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`
- Compare endpoint: 1,511 commits ahead / 0 behind.
- PR: OPEN / DRAFT / unmerged; 438 changed paths; +40,518 / −3,232.
- Workflow run [46408546635](https://github.com/Neopram/whetzy/actions/runs/46408546635) is associated with this exact HEAD. Backend, frontend, E2E and Android all concluded `failure`; every job has `steps=null` and `logs_url=null`. No test/build/checkout execution is evidenced.

### Code fixes and regressions added since the previous checkpoint

1. **ADR-98 Pro Max certification:** server-side certification access now recognizes active Pro Max through `user_meets_tier(user, "pro")`; Pro and expired Pro Max remain ineligible. The UI only offers the one-time price/purchase action when access is not already granted, the paywall is on and the platform sells. Backend and frontend regressions were added; not executed.
2. **Certification refund evidence:** aligned the atomic-refund regression with the current source behavior: the original purchase row remains with `revoked_at`, preserving financial audit evidence while removing access. The old test expected deletion and was stale.
3. **Referral welcome expiry (Pg-3):** added a regression proving that when the 30-day welcome lot is extended to 90 days, its negative child ledger entry receives the same expiry.
4. **Credits and promo concurrency (Pg-4/Pg-7):** added PostgreSQL-only tests using independent sessions for concurrent FIFO spending and max-use promo redemption. They require a disposable migrated `WHETZY_PG_TEST_URL`; they have not run.
5. **Paddle subscription expiry (Pg-9):** active recurring plans now reject missing or non-future `current_billing_period.ends_at`.
6. **RevenueCat subscription expiry (Pg-9):** current recurring Pro/Pro Max grants require an integer `expiration_at_ms` in the future. A missing/invalid expiry is recorded as `manual_review` and does not grant access. Unit/integration regressions were added; not executed.

The detailed path-by-path tranche, evidence levels, Pg-1…Pg-12 reconciliation and issue map are in [ADR_TRACEABILITY_AUDIT_2026-11-30.md](engineering/ADR_TRACEABILITY_AUDIT_2026-11-30.md). The ADR heading inventory is still not a full implementation audit of all 96 headings.

### Newly tracked unresolved risks

- [#493](https://github.com/Neopram/whetzy/issues/493): define an actual mass-gifting contract; promo-code batch generation alone does not close it.
- [#494](https://github.com/Neopram/whetzy/issues/494): define whether the 40-minute study session is a goal, soft timer or hard limit before implementation.
- [#495](https://github.com/Neopram/whetzy/issues/495): concurrent first insert of instructor monthly payout can create duplicate pending rows; keep marketplace/payouts gated.
- [#496](https://github.com/Neopram/whetzy/issues/496): RevenueCat unsupported event types are acknowledged before durable event logging; review refund/event taxonomy and observability.
- [#497](https://github.com/Neopram/whetzy/issues/497): require a valid expiry for recurring provider entitlements; code hardening is present, but contract and runtime evidence remain pending.

The historical `WHETZY_OPEN_RISKS.md` is now explicitly labeled as a 2026-11-02 snapshot and links to the current traceability report. The ADR implementation matrix also links the current tranche.

**Disposition remains NOT RELEASE-READY.** No new regression has been executed, no PostgreSQL migration lifecycle has been run, and the CI runner problem persists. No production payment rail/payout, production data, migration, merge or deployment was activated by these changes.


## Exact-head continuation — RevenueCat observability and job leases

- Current PR #489 HEAD: `1838a12bae0c1eaa377f78e6267f98f4f7a5b391`.
- Base: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`; compare: 1,521 commits ahead / 0 behind.
- PR remains OPEN / DRAFT / unmerged; 439 changed files; +40,953 / −3,235.
- Workflow run [46409847806](https://github.com/Neopram/whetzy/actions/runs/46409847806) is associated with this exact HEAD. Backend, frontend, E2E and Android all failed before steps/logs; each job reports `steps=null`, `logs_url=null`. No test/build/checkout command is evidenced.

### RevenueCat event observability

Unknown signed event types with a uniquely resolvable Whetzy user are now deduplicated and persisted in `BillingProviderEvent` as `ignored_unsupported`, without raw payload retention or entitlement mutation. The lifecycle watermark only considers supported event types, so an ignored type cannot prevent an earlier valid subscription event from being applied. Tests cover durable persistence and ordering. The privacy-safe treatment of uncorrelatable events and complete provider refund taxonomy remain open in [#496](https://github.com/Neopram/whetzy/issues/496).

### Worker lease acceptance

Added `backend/tests/unit/test_job_leases_pg.py`, gated by `WHETZY_PG_TEST_URL`, to exercise two real PostgreSQL workers claiming distinct jobs, expired-lease reaping, and fencing of a stale owner from renewing or committing success. Existing mocked/unit job lease tests remain in place. These PostgreSQL tests are specifications only until executed on a disposable migrated database.

### Current disposition

Recent code changes and regression files are present, but none has an executed exact-SHA result. The newest workflow still fails before any step. PostgreSQL migration lifecycle, financial concurrency, job-lease concurrency, worker isolation, Track30 review, provider sandbox, backup/restore and Owner acceptance remain blocked or pending. **NOT RELEASE-READY.** No production queue, live rail, payout, migration, deployment or merge was performed.

## Exact-head continuation — rate-limit IP and telemetry audit

- Code candidate audited: `27dff5d685fd499d9cdd4328e5a8b00feee74abc`.
- PR #489 remains OPEN / DRAFT / unmerged; at the code cut: 1,534 commits, 440 changed files, +41,173 / −3,277; base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- Workflow run [46411735857](https://github.com/Neopram/whetzy/actions/runs/46411735857) on that exact code cut: backend/frontend/E2E/Android all `failure`; all four jobs have `steps=null` and `logs_url=null`. No checkout, build or test execution is evidenced.

### Rate-limit identity hardening

The rate-limit identity resolver now uses validated Railway `X-Real-IP`, not the previous X-Forwarded-For hop-count calculation. Malformed or absent values fall back to the immediate socket peer. Unit/integration tests were updated to model Railway's public ingress contract and cover spoofed XFF, malformed X-Real-IP and the disabled-proxy mode. `TRUSTED_PROXY_HOPS` remains only as legacy environment compatibility and is no longer used by the resolver. The operational note in `docs/RUNBOOK.md` has been updated.

Railway notes that private-network traffic bypasses its public edge and may set arbitrary headers. The code cannot infer that the sender is the public edge solely from `X-Real-IP`; the private-caller trust boundary is tracked in [#498](https://github.com/Neopram/whetzy/issues/498).

### Rate-limit telemetry privacy

The in-memory rate-limit statistics still retain raw IPs until process restart and expose the top 20 to admins through `/admin/security/rate-limit-hits`. This is not durable DB/log storage, but lacks explicit TTL/cardinality bounds and pseudonymization. Tracked as [#499](https://github.com/Neopram/whetzy/issues/499).

The exact code and regression evidence are in [ADR_TRACEABILITY_AUDIT_2026-11-30.md](engineering/ADR_TRACEABILITY_AUDIT_2026-11-30.md) §10. All relevant tests are written but **not executed**. Release disposition remains **NOT RELEASE-READY**.

## Exact-head continuation — PostgreSQL regression wiring and Pg-6 correction

- Current code candidate before this report update: `1a1ce7a56647bca870b45ea7f6ca2dccf79a1cf9`.
- PR #489: OPEN / DRAFT / unmerged; 1,542 commits ahead / 0 behind master; 441 changed paths; +41,390 / −3,277.
- Exact-head run [46414030137](https://github.com/Neopram/whetzy/actions/runs/46414030137): backend, frontend, E2E and Android all `failure`; every job has `steps=null`, `logs_url=null`. No checkout/build/test execution.

### PostgreSQL concurrency regressions now wired into CI

The backend job already provisions PostgreSQL 16, upgrades it to the candidate Alembic head, and performs downgrade/re-upgrade. `.github/workflows/ci.yml` now sets `WHETZY_PG_TEST_URL` to that same disposable migrated service. This activates the PG-only concurrency tests rather than leaving them silently skipped:
- financial ledger: concurrent 80-credit spends against 100 credits; promo code max_uses=1 race;
- background jobs: two workers claim separate jobs; expired lease reaping; stale owner cannot renew or persist success;
- instructor payout: two student sessions concurrently enroll under one instructor; exactly one monthly pending payout row and both earnings increments.

These tests are newly written and configured to execute, but **not executed** because Actions still does not assign runners. They use independent async DB sessions and clean their test data.

### Pg-6 historical finding corrected

The former issue claimed that concurrent first enrollment could create duplicate monthly payouts because there was no lock. Direct source re-read shows `InstructorService.enroll_student_in_course()` now locks the `Instructor` row with `FOR UPDATE` before the pending-payout lookup/create. This serializes all enrollments for that instructor through transaction commit and protects course counters. No uniqueness migration was added because this lock is already the correct serialization boundary and a global payout uniqueness constraint would complicate completed/failed history. Issue [#495](https://github.com/Neopram/whetzy/issues/495) remains open only until the PostgreSQL concurrency regression executes.

The exact trace and evidence correction are in [ADR_TRACEABILITY_AUDIT_2026-11-30.md](engineering/ADR_TRACEABILITY_AUDIT_2026-11-30.md) §12. CI runner assignment remains the immediate blocker; release remains **NOT READY**.

## Exact remote checkpoint — 2026-11-30 12:05 UTC (refreshed after billing/concurrency tranche)

### Candidate identity and CI

- PR #489 HEAD: `a35defb7e2a43a5b139521c184150569a0689f6c`.
- Base: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- PR: OPEN / DRAFT / unmerged; 1,546 commits ahead / 0 behind; 441 changed paths; +41,538 / −3,288.
- Exact-head workflow run [46415226347](https://github.com/Neopram/whetzy/actions/runs/46415226347): all four jobs (backend, frontend, E2E, Android) concluded failure. Raw job records show `runner_id=0`, `runner_name=""`, `steps=[]`, and completion within approximately two seconds. No checkout, build, migration or test command ran. This is a pre-runner infrastructure failure, not a functional regression result.

### Financial code review — new evidence, still unexecuted

- **Instructor payout serialization:** re-read `backend/app/services/instructor_service.py`. `enroll_student_in_course()` locks the instructor profile row with `SELECT ... FOR UPDATE` before the pending monthly payout lookup/create; the lock remains held through commit. The prior issue statement claiming there was no lock is stale. A two-independent-session PostgreSQL regression exists and is wired to the disposable PostgreSQL service through `WHETZY_PG_TEST_URL`; it asserts one monthly pending payout, both earnings increments and both enrollments. Issue #495 remains open for execution, not because the missing-lock source defect is still present.
- **RevenueCat lifecycle:** source now distinguishes voluntary `CANCELLATION/UNSUBSCRIBE` (retain paid access until expiry), `CANCELLATION/CUSTOMER_SUPPORT` (refund latest period and revoke immediately), `CANCELLATION/BILLING_ERROR` (past_due, expiry still bounds access), and `REFUND_REVERSED` (restore only when a recognized entitlement and future expiry are supplied). Integration regressions cover voluntary cancellation, refund, reversal, malformed expiry and unsupported-event deduplication; none has executed on this SHA.
- **Provider taxonomy cross-check:** RevenueCat's current event reference confirms that a refund of the latest subscription period is delivered as `CANCELLATION` with `cancel_reason=CUSTOMER_SUPPORT`; `BILLING_ISSUE` can be ignored when `CANCELLATION/BILLING_ERROR` is handled; `REFUND_REVERSED` is App Store-only; and `TRANSFER` uses `transferred_from` / `transferred_to` fields rather than the normal subscriber-identity fields. Sources: [RevenueCat event types and fields](https://www.revenuecat.com/docs/integrations/webhooks/event-types-and-fields), [sample events](https://www.revenuecat.com/docs/integrations/webhooks/sample-events).
- **Remaining RevenueCat gap:** `resolve_user_ids()` currently reads only `app_user_id`, `original_app_user_id` and `aliases`; the transfer endpoint path therefore cannot correlate a standard `TRANSFER` payload using `transferred_to`. The current non-correlatable-event path only emits a warning and returns 200, with no durable event record. Do not silently mutate entitlements from transfer data; define an explicit transfer reconciliation contract and privacy-safe event ledger first. Issue #496 remains open for this and sandbox/idempotency validation.

### Current blockers unchanged

- #491: runner assignment; all current jobs still have runner ID 0 and no steps.
- #492: P0 same-origin Worker can access origin-scoped storage; current CSP does not prove IndexedDB/CacheStorage isolation. ADR-10's signed design constraint means any architecture change requires explicit superseding Owner decision.
- #496: RevenueCat transfer correlation and privacy-safe handling of uncorrelatable events; provider taxonomy review is now grounded in current official documentation.
- #495: execute the PostgreSQL payout concurrency regression.
- PostgreSQL migration lifecycle, exact-SHA backend/frontend/E2E/Android execution, Track30 independent license/content review, provider sandbox, backup/restore, rollback, staging and Owner acceptance remain open.

### Disposition

The candidate contains meaningful source hardening and better regression coverage. The exact current CI attempt still executed no steps; therefore all newly written tests remain NOT EXECUTED. The 96-heading ADR inventory remains an inventory, not 96 completed audits. No global percentage is justified. **NOT RELEASE-READY.** No merge, production migration, production payment activation, payout execution or deployment was performed.


## Documentation-only checkpoint — 2026-11-30 13:06 UTC

- The scorecard's opening warning was refreshed at commit `cb1e007ca04b6d71b8f086afdaedee5f193819ae`: its 2026-11-02 body is explicitly historical, the current 96-heading ADR inventory is not a compliance audit, and no global percentage is valid.
- Static Git tree enumeration at the preceding exact candidate found 94 Python files under `backend/alembic/versions/`. This is only a file count; no Alembic runtime graph or migration lifecycle was executed.
- The latest workflow visible at that checkpoint was run [46425079428](https://github.com/Neopram/whetzy/actions/runs/46425079428), attached to parent candidate `4c7da05edae7e07c72a44f332cf2c9d2351575a8`. Raw job records again show all four jobs with `runner_id=0`, `steps=[]`, and completion in about two seconds. The scorecard-only HEAD `cb1e007ca04b6d71b8f086afdaedee5f193819ae` had no associated run in the query at this checkpoint.
- PR #489 remains OPEN / DRAFT / unmerged; at this metadata refresh it reports 1,549 commits ahead / 0 behind, 441 changed paths, +41,595 / −3,288.

This update is documentation only. It does not change application code, run tests, validate migrations, remediate the Worker P0, activate payments/payouts, merge or deploy. **NOT RELEASE-READY.**


## Final continuation checkpoint — 2026-11-30 13:07 UTC

- Current PR #489 HEAD before this checkpoint update: `a80e76f5146d1935e99824103d4e1328cb745e8f`; base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`; OPEN / DRAFT / unmerged; 1,551 commits ahead / 0 behind; 441 changed paths; +41,633 / −3,288.
- Added ADR traceability section 14 for ADR-39/ADR-100 HMAC signing and ADR-61 D1 shared controls. Direct source review found the method/path/query/body HMAC, timestamp/nonce checks, PostgreSQL nonce claim and fail-closed behavior present; unit and independent-pool PostgreSQL tests are written. CI environment wiring for both PG test URL variables and migration upgrade/downgrade/re-upgrade is present. None is executed on this candidate.
- Latest workflow visible at this checkpoint: [46425177211](https://github.com/Neopram/whetzy/actions/runs/46425177211), attached to parent `83cf432b86375d19cb38f63c99e1a6ec15961879`; all four jobs have `runner_id=0`, `steps=[]`, and finish in about two seconds. No workflow run for the then-current `a80e76f...` candidate was visible at query time.
- RevenueCat review now has an official provider taxonomy cross-check; #496 remains open for Transfer correlation and orphan-event evidence. #495 is explicitly a PostgreSQL execution gate after the source lock was confirmed. Worker P0 #492, rate-limit trust/privacy #498/#499, migration lifecycle, Track30, provider sandbox and operational acceptance remain open.

This checkpoint records evidence and source review only. It does not imply any test PASS, runtime verification, production readiness, merge or deployment. **NOT RELEASE-READY.**


## Worker P0 adversarial gate — 2026-11-30, commit fc38550c

- Added `frontend/e2e/sandbox.spec.ts` regression that creates unique host-origin IndexedDB and CacheStorage canaries, then attempts to read their markers from the JavaScript exercise Worker. Cleanup deletes only those unique canaries in `finally`.
- The acceptance assertion requires both stores to be inaccessible. Given the currently observed same-origin Worker construction (`new Worker('/js-worker.js')`), this is expected to expose the existing P0 when executed; it is an intentionally red security gate, **not a remediation or test pass**.
- No execution output exists. CI has no runner; the test remains WRITTEN / NOT EXECUTED.
- Remediation candidate documented in #492: opaque-origin sandboxed `srcdoc` frame (`sandbox=allow-scripts`, no `allow-same-origin`) creates a Blob Worker; student code remains only in the Worker; private transferred result/control ports; restrictive CSP. This remains a design hypothesis until Blob Worker CSP behavior and storage isolation pass Chromium, Firefox and WebKit adversarial E2E. Do not silently overwrite ADR-10 or close #492.
- Candidate HEAD at time of writing: `fc38550c36c2e78264d008008723e1b3ec53d319`; PR #489 remains OPEN / DRAFT / unmerged.

**Disposition: P0 OPEN; no security boundary claimed; NOT RELEASE-READY.**


## Evidence correction — CI runner recovered on candidate f62b7b2 (2026-11-30)

This addendum supersedes earlier statements in this file that CI was still blocked before runner assignment. Those statements remain valid for their historical runs, but they are no longer the current CI state.

Exact candidate: `f62b7b237fa923e20647ebf98fbbe463481c3a01`  
Workflow: [run 46466439476](https://github.com/Neopram/whetzy/actions/runs/46466439476), run #3475.

At the time of this addendum, jobs were still in progress. The observed step results were:

| Job | Observed result |
|---|---|
| Android | **SUCCESS** — build assets, Capacitor sync, debug APK assembly and artifact upload completed. |
| Frontend | `npm audit`, TypeScript and Oxlint passed; Vitest was still running. Build and later gates had not completed. |
| E2E | PostgreSQL setup, backend dependency installation, migration + content seed, Playwright dependency installation and browser installation completed; Playwright E2E was still running. |
| Backend | PostgreSQL fresh migration and downgrade/re-upgrade both **SUCCESS**. Dependency audit, question-bank structure and skill-catalog coverage **SUCCESS**. Documentation/ledger/source-license guards **FAILURE**; Ruff **FAILURE**; mypy **FAILURE**; pytest was still running. |

The backend failures are real executed step failures, not runner-allocation failures. Their exact causes must be taken from the completed job logs before changing code. No conclusion is made yet about the final backend job, frontend job, E2E job or global workflow result.

### Corrected release interpretation

- Runner assignment is no longer the immediate blocker for this candidate.
- PostgreSQL fresh upgrade + downgrade + re-upgrade has now executed successfully in the disposable CI service. This does not establish deployed production database state.
- Android CI has passed its debug-build job. It is not an iOS result or release-signing approval.
- The backend quality gates are currently red; the candidate is not CI-green.
- The latest wave-level disposition is maintained in [WAVE_STATUS_UPDATE_2026-11-30.md](WAVE_STATUS_UPDATE_2026-11-30.md). That document is the current 12-wave release grouping; the autonomous ledger remains authoritative for numbered series.
- Earlier run records with `runner_id=0` / no steps are preserved as historical evidence and must not be rewritten as though they ran.

**Disposition at this observation point: NOT RELEASE-READY.** No merge, production migration, production payment activation, payout execution or production deployment is authorized or implied.


## Addendum — alcance estratégico aprobado y evidencia CI posterior (2026-11-30)

### Aprobación de alcance

ADR-101 aprueba D01–D15, Whetzy Cognitive Engine (7 motores; C0–C10), las expansiones de producto y nueve dimensiones NEW_PROPOSED de assurance como dirección estratégica. El alcance y crosswalk W0–W11 están en [WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md](WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md). Esta decisión no cierra gates técnicos ni cambia el estado BLOCKED del release.

### CI exact-SHA: nuevo detalle del candidato previo

Run [46466439476](https://github.com/Neopram/whetzy/actions/runs/46466439476), SHA `f62b7b237fa923e20647ebf98fbbe463481c3a01`:
- Android job: SUCCESS.
- Frontend job: FAILURE, 1/2.308 tests failing; 2.307 passed. Falla el test de Python en `frontend/src/test/proyectos.test.tsx`: el test configuraba el detalle en Python pero mantenía el listado base en SQL; ese desajuste es una hipótesis para explicar el mensaje inesperado. Se ajustó el fixture para que lista y detalle sean ambos Python en el nuevo candidato. La ejecución CI debe confirmar si resuelve el fallo.
- Backend: fresh PostgreSQL migration y downgrade/re-upgrade SUCCESS; docs/ledger/source-license guard, Ruff y mypy FAILURE; pytest y E2E seguían en curso al último muestreo. No se declaran como PASS.
- E2E: instalación, browsers y migrate+seed SUCCESS; Playwright seguía en curso.

### Candidatos más recientes

- SHA `0b499f0ae1a64c93cdaa1b59e60fb438644d7310`: run [46473311628](https://github.com/Neopram/whetzy/actions/runs/46473311628) QUEUED.
- SHA `d58116abd0aef758d8ce103af49e4d727f110c35`: run [46475392812](https://github.com/Neopram/whetzy/actions/runs/46475392812) QUEUED al corte de esta adenda.

La PR sigue OPEN/DRAFT. No se ha fusionado, desplegado ni modificado master/producción. La actualización del fixture es una corrección de test, no una prueba de que el nuevo run pase. La aceptación requiere resultados completos en el SHA más reciente, resolver los fallos backend y cerrar los P0 de sandbox, licencias, privacidad, pagos y recuperación.


## Corte de continuidad — SHA `e20df26089e6f4bbc3e4e8250b95c06b8827eab9` (2026-11-30)

La PR #489 sigue OPEN/DRAFT/unmerged, con 447 archivos cambiados (+42.613/−3.294). El run [46475848308](https://github.com/Neopram/whetzy/actions/runs/46475848308) asociado a este SHA está QUEUED; no hay evidencia de ejecución para el candidato más reciente.

El test de proyectos Python se ajustó para configurar ambos mocks de listado y detalle como runtime Python. Se trata de una corrección de fixture basada en el fallo observado en el SHA anterior; no se afirma todavía que haya resuelto el test. La ejecución siguiente debe confirmarlo.

La auditoría documental incorporó ADR-101, el inventario de expansión completo, el crosswalk D01–D15/W-IDs y las nuevas aprobaciones de roadmap. El inventario estructural cuenta 281 rutas únicas y sus categorías suman 281; falta que `scripts/check_docs.py` lo confirme en CI.

**Release decision:** BLOCKED. No merge, deploy, cambios en master/producción ni activación comercial. La aprobación estratégica de roadmap no modifica los gates técnicos.


## Exact-HEAD release checkpoint — 2026-11-30 (after ADR-101)

- PR #489 candidate observed before this documentation checkpoint: `0d91dccad35652bf7954f2c233fce8b5597b3e94`, branch `feat/whetzy-clean-transform-2026-11-28`, base `master` at `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`. PR OPEN / DRAFT / unmerged; 1,619 commits, 447 changed files, +42,635 / −3,294 at observation time.
- Exact-SHA workflow [46476192230](https://github.com/Neopram/whetzy/actions/runs/46476192230) was QUEUED. The four jobs (backend, frontend, E2E, Android) were also QUEUED with no steps. Therefore there is no new pass/failure evidence for this SHA.
- ADR-101 has approved the strategic scope only: D01–D15, WCE, product expansions A–J and nine NEW_PROPOSED assurance dimensions, integrated into W0–W11. The detailed approval and restrictions are in `docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md`.
- Release remains **BLOCKED / NOT RELEASE-READY**. Earlier successful individual steps or jobs on older SHAs are historical evidence only and cannot be carried forward to this candidate.
- Outstanding gates remain: complete exact-SHA CI; backend quality and test suites; frontend full tests/build; Playwright E2E; PostgreSQL migration lifecycle and concurrency; approved Worker sandbox isolation; provider sandbox and billing event reconciliation; Track30 independent content/licence review; privacy/retention decisions; backup/restore and rollback drills; staging smoke; security/accessibility/performance review; Owner release sign-off.
- No merge, deployment, production migration, production payment/payout activation, pricing or entitlement changes, new provider activation, or production-data operation was performed or authorized by this checkpoint.

This is a documentation-only checkpoint. The next code change creates a new SHA and requires its own workflow evidence.


## Addendum — fast-track y exact-HEAD checkpoint (2026-11-30)

- **PR #489:** OPEN / DRAFT / unmerged. Branch `feat/whetzy-clean-transform-2026-11-28`; base master `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- **HEAD observado antes de esta adenda:** `927061ee9188386f95dcc417d3512b5605270c51`.
- **Run exact-SHA:** [46477449588](https://github.com/Neopram/whetzy/actions/runs/46477449588), run #3495, estado QUEUED al consultar. No se observaron steps ni conclusión; no hay PASS ni FAIL funcional que atribuir a este SHA.
- Los runs anteriores son evidencia histórica por SHA; no se heredan al HEAD actual.
- La prioridad operativa aprobada es CI reproducible + sandbox P0 en paralelo, auditorías read-only por lotes, y después concurrencia/DB/proveedores, privacidad/licencias y recuperación. El plan completo está en `docs/WHETZY_FAST_TRACK_EXECUTION_PLAN_2026-11-30.md`.
- Release sigue **BLOCKED / NOT RELEASE-READY**. W4 sandbox, W1 integridad/concurrencia, W8 Track30/retención/licencias, W9 restore/rollback/staging y W11 aceptación integrada permanecen gates. W0 sigue PARTIAL mientras los snapshots exact-SHA y la trazabilidad estén sincronizados.
- No se autorizan merge, deploy, producción, migraciones reales, activación de pagos/payouts/proveedores, cambios de precio/entitlement ni operaciones con datos reales.

Esta adenda documenta la prioridad y el estado del run consultado; no afirma que la ejecución haya comenzado ni que el plan se haya completado.


## Addendum — granular execution tracking (2026-11-30)

El plan de ejecución se divide en 32 tandas pequeñas agrupadas en ocho macro-oleadas para avanzar de tareas reversibles/documentales a cambios de alto riesgo y aceptación final. Véase `docs/WHETZY_EXECUTION_BATCHES_2026-11-30.md`. En el corte inicial, T01 está IN_PROGRESS; T02–T32 NOT_STARTED. PR #489 sigue OPEN/DRAFT/unmerged; HEAD `87975c5609e1fb11821f4a57970c6f63763d149e`; run exact-HEAD `46478429801` queued sin steps ni runner evidence. Release sigue BLOCKED.


## Addendum — ejecución documental T01 / inventario T02 (2026-11-30)

T01 completada con alcance explícito: se comprobaron enlaces Markdown locales de siete documentos del programa (0 rotos); los SHAs antiguos se mantienen como históricos. No se ejecutaron `scripts/check_docs.py` ni `scripts/ledger.py check` en runtime local. T02 está en progreso: inventario read-only de 5.511 entradas, 94 migraciones, 301 archivos backend/tests, 364 archivos frontend test/spec y workflow CI con cuatro jobs. El último run exact-HEAD debe consultarse en `docs/WHETZY_EXECUTION_BATCHES_2026-11-30.md`; queued no equivale a test fallido ni aprobado. Release sigue BLOCKED.


## Addendum — CI y playground P0 (2026-11-30)

La auditoría estática del workflow confirma cuatro jobs y una cobertura amplia declarada, pero el run exact-HEAD `46480126672` para `36037f6a3e941fa8ed4bb9e4f36ae98a98fc324e` permanece QUEUED con cuatro jobs queued y sin steps/logs observables. No hay PASS de suites.

El playground sigue siendo NO-GO P0: Dedicated Worker same-origin, CSP de red no impide acceso a IndexedDB/CacheStorage y la sonda E2E que espera bloqueo aún no se ejecutó. Issue #492 sigue abierto; ADR-10 necesita decisión supersedente del dueño antes de cambiar arquitectura. Véanse `docs/WHETZY_CI_STATIC_AUDIT_2026-11-30.md` y `docs/WHETZY_PLAYGROUND_THREAT_MODEL_2026-11-30.md`.


## Addendum — auth/privacy review (2026-11-30)

La revisión estática identifica controles de autorización, 2FA, rate limiting, export v4 y borrado con 30 días de gracia; las suites existen pero no se ejecutaron. La purga produce pseudonimización operativa, no anonimización irreversible. TTL de eventos activos, backups/replicas y exclusiones antifraude requieren cierre. La matriz legal multi-jurisdicción está marcada no fiable. Release permanece BLOCKED. Véase `docs/WHETZY_AUTH_PRIVACY_STATIC_AUDIT_2026-11-30.md`.


## Addendum — restore script correction / current cut (2026-11-30)

Se corrigió `scripts/db_restore.sh` para no ocultar el exit code de `pg_restore`; se añadió prueba con stubs al CI backend. El test no se ha ejecutado. HEAD `5bdbb27520bea827cffe2076cc011d1c50f470c0`; run exact-SHA `46482381309` QUEUED. No hay aprobación de release: CI, restore real, migraciones PostgreSQL, playground P0 y revisión independiente continúan abiertos.


## Addendum — Track30 content NO_GO (2026-11-30)

Se verificó `content/release_gates.json`: Track30 está en `NO_GO`; 32 lecciones y 420 preguntas dentro del alcance, 11 lecciones reescritas, 100 citas sustituidas, 8 preguntas corregidas. Falta segunda revisión independiente de originalidad/similitud, factualidad/ambigüedad y pedagogía ES/EN; sign-offs y aprobación siguen null. No cambiar el gate sin evidencia independiente. El estado se documenta también en `docs/WHETZY_EXACT_HEAD_CONTINUATION_AUDIT_2026-11-30.md` (snapshot histórico, no SHA actual).

El run exact-SHA `46482904417` para `6a2f6e42f28c69245c41dfe7a9e95c6c18479538` está QUEUED; los cuatro jobs no muestran steps. Restore script fix y test existen pero no se ejecutaron. Release continúa BLOCKED.


## Addendum — Track30 remediation and playground design (2026-11-30)

Se incorporó un guard offline para Track30 al workflow backend. El inventario estructural de 420 preguntas / 32 skills y 32 lecciones se ha revisado estáticamente; cinco módulos de preguntas (300 preguntas) recibieron correcciones de contenido y citas, y nueve lecciones únicas fueron corregidas/afinadas. El script no se ha ejecutado. Track30 permanece NO_GO y requiere revisión independiente de originalidad, factualidad/ambigüedades y pedagogía ES/EN.

El playground ahora utiliza un iframe sandbox sin `allow-same-origin` como creador de un Blob Worker; el host usa MessagePort y watchdog. La E2E ya incluye pruebas de almacenamiento, origen, red y terminación, pero no se ha ejecutado. Issue #492 sigue abierta. No se autoriza release en función de la implementación sola.

Run exact-SHA `46490265214` para `f2e60c8180844aad3130ff791e2975f7e22be9e9`: backend/frontend/e2e/android siguen QUEUED sin steps. Release BLOCKED.


## Evidence addendum — first real exact-SHA CI execution (2026-12-01)

This addendum supersedes older statements in this document that GitHub Actions still had no runner assignment. The first run with runner/step evidence is [46490643616](https://github.com/Neopram/whetzy/actions/runs/46490643616) on baseline candidate `3d5d4ce24eaad00dce0d060fc0e3b08ab4848fc3`.

- All four jobs were assigned runners and executed steps. Android debug build succeeded. Backend stopped at the Track30 structural guard (three duplicate stems), so PostgreSQL migrations and backend tests did not run. Frontend had 2 unit-test failures / 2,306 passes. E2E had 18 failures across sandbox, tutor, landing, CLS/skeleton, billing-admin and certification paths.
- Issue #491 is closed for meeting its limited operational acceptance (runner plus visible steps/logs). Earlier account-level causes of runner_id=0 have not been determined; monitor future runs.
- The duplicate Track30 stems were remediated in the PR branch. Track30 remains NO_GO pending exact-HEAD guard/content-loader/license execution and independent factual, originality, ambiguity and pedagogical review of all 32 lessons and 420 questions.
- ADR-10B remains the owner-directed architecture decision. The first browser run exposed a response-header conflict: `X-Frame-Options: SAMEORIGIN` was incompatible with the intentionally opaque sandboxed frame in the tested setup. The PR now removes XFO for that one route while retaining `frame-ancestors 'self'`, the iframe sandbox without `allow-same-origin`, CSP network denial and private MessagePort transport. Unit tests now mock only the host/frame port contract; real browser tests remain mandatory.
- These remediations require a new exact-SHA CI run. The prior failures are not retroactively converted to passes. PostgreSQL migration lifecycle remains unverified because the backend job exited before those steps.

The exact run, job IDs, remediation commits, gate dispositions and continuation sequence are tracked in [`CONTINUITY_2026-12-01_CI_AND_P0.md`](CONTINUITY_2026-12-01_CI_AND_P0.md) and [`WHETZY_EXECUTION_BATCHES_2026-11-30.md`](WHETZY_EXECUTION_BATCHES_2026-11-30.md).

**Current release disposition remains NOT RELEASE-READY.** PR #489 remains OPEN / DRAFT / unmerged. No production deployment, migration, payment activation, payout execution or merge was performed.
