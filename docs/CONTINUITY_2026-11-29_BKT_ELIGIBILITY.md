# Whetzy continuity — BKT calibration eligibility and migration graph (2026-11-29)

**PR:** #489 — OPEN / DRAFT  
**Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**Scope:** read-only inspection plus two narrowly scoped BKT evaluator/test changes.  
**Production/master:** untouched.

## BKT evidence selection correction

The response snapshot writer in `backend/app/services/quiz.py` records `calibration_eligible`. The offline evaluator previously validated frozen parameters and outcomes but did not enforce that eligibility marker. That could allow assisted or non-practice observations into the calibration metrics.

The evaluator now requires both:
- `source == "practice"`
- `calibration_eligible is True`

It continues to require snapshot version 1, non-unknown response, exact persisted outcome and pre-answer state, supported BKT version, complete frozen parameter set, and valid per-item guess override. Legacy, assisted, non-practice, malformed, or inconsistent rows are excluded. This is intentionally conservative: fewer valid observations are preferable to biased metrics.

The `bkt_prediction()` docstring was also corrected; it no longer claims the DB evaluator lacks snapshots or is approximate.

Tests added/extended in `backend/tests/unit/test_offline_eval.py`:
- eligible practice snapshot with frozen params and per-item guess override;
- missing params;
- outcome mismatch;
- state mismatch;
- invalid guess override;
- legacy snapshot;
- assisted/ineligible snapshot;
- non-practice source.

Commits:
- `9ffe7386dabcfff7d54da25cc17809fd89b74d0c` — evaluator eligibility gate and docstring.
- `937b7f347abb647b891f2cc4ecd7571aca5706cd` — regression cases.

**Validation status:** tests written, not executed. No local checkout/test runner was available in this GitHub-only workflow. Do not mark as PASS.

## Alembic graph inspection

Read all 13 migration files in the latest migration segment and verified the explicit parent links form one linear continuation from `20261116_skill_bkt_params`:

`20261128_shared_controls`
→ `20261128_glossary_skill_id`
→ `20261129_cert_price_numeric`
→ `20261129_credit_ledger_lot_idx`
→ `20261129_cert_purchase_revoked`
→ `20261130_exam_question_snapshots`
→ `20261130_session_delivery_snapshots`
→ `20261130_engine_transition_snapshots`
→ `20261130_test_out_engine_ledger`
→ `20261130_bkt_parameter_provenance`
→ `20261130_learning_assistance_events`
→ `20261130_admin_action_log_context`
→ `20261130_job_claim_token`

No branchpoint or missing parent was found in this inspected segment. This is a static parent-link inspection only; it is not an Alembic runtime upgrade/downgrade/re-upgrade, nor proof that earlier migrations contain no divergent head.

## CI / release guard

The current CI workflow declares GitHub-hosted `ubuntu-latest` runners and has a PostgreSQL 16 fresh-upgrade plus downgrade/re-upgrade step. The most recent observed run for the previous HEAD had four failed jobs with no step data; logs were unavailable. The new commits need their own run with actual steps/logs before any validation claim.

No retry of the same no-step run was issued. No migration was applied to any live database. No production deploy, PR merge, master update, or feature-flag change was performed.

## Acceptance still required

1. A workflow run tied to the final PR HEAD with actual backend/frontend/Android/E2E steps and logs.
2. Execute the full backend suite, Ruff and mypy.
3. Execute frontend Vitest, TypeScript, lint, build and E2E.
4. Execute PostgreSQL upgrade/downgrade/re-upgrade on an ephemeral database.
5. Exercise SQLite migration compatibility explicitly if SQLite remains a supported deployment/test backend.
6. Verify multi-worker PostgreSQL claim/heartbeat/lease-expiry behavior and side-effect reconciliation.
7. Validate RGPD export/purge and full product journeys.

The PR remains OPEN / DRAFT. Merge and production release are not authorized by this checkpoint.


## Workflow result for the recorded HEAD

GitHub created run `46292544710` for the exact final commit `24f25b55666b298713d5fcfd3b41b6797df50fe9` (event: `pull_request`, workflow: `.github/workflows/ci.yml`).

All four jobs were created and completed in approximately 1–2 seconds:
- backend — `runner_id=0`, empty steps;
- frontend — `runner_id=0`, empty steps;
- E2E — `runner_id=0`, empty steps;
- Android — `runner_id=0`, empty steps.

The GitHub Jobs API confirms `steps=[]` and no runner name for every job. All four job-log downloads return `BlobNotFound`. Therefore the workflow failed before a runner executed a step. No checkout, dependency installation, test, lint, typecheck, build, migration, or E2E command ran.

This is an infrastructure/account/workflow-dispatch blocker, not evidence of a source-level test failure. Do not retry the same run without a changed runner/account condition. The repository Owner must inspect Actions availability/billing/usage and any organization/repository runner restrictions in GitHub Settings. If the account is unable to provide GitHub-hosted runners, configure a controlled ephemeral runner with least privilege and no production secrets.

Run: https://github.com/Neopram/whetzy/actions/runs/46292544710


## Calibration metric input validation — 2026-11-29

A second defensive gap was found in the same offline-evaluation module: ECE and the reliability table accepted a caller-supplied bucket count without validating it. Zero caused division/index errors; negative and non-integer values failed inconsistently. Added a shared guard requiring a positive integer (explicitly rejecting booleans) before bucket allocation. Added parametrized regression coverage for zero, negative, fractional and boolean values against both ECE and reliability-table APIs.

Changed:
- `backend/app/ml/offline_eval.py` — `_check_bins()`, called by `ece()` and `reliability_table()`.
- `backend/tests/unit/test_offline_eval.py` — invalid-bin regression cases.

Validation status: tests remain **not executed** because the repository's latest Actions jobs were not allocated a runner. This is a source change plus test coverage, not a PASS claim.
