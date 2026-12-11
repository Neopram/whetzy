# Whetzy — exact-HEAD continuation audit 02

**Cut-off:** 2026-11-30  
**Repository:** `Neopram/whetzy`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489) — OPEN / DRAFT / unmerged  
**Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**Code SHA inspected before this documentation commit:** `5d583b9ebbb0cee090d10606aad35849e711f85d`  
**Base:** `master`  
**PR snapshot:** 1,651 commits; 469 changed paths.

> This is an append-only continuation record. The report describes the code SHA above, not the documentation commits that follow it. Re-read the live PR head and exact-SHA Actions run before treating any checkpoint as current.

## 1. Exact-SHA CI

Workflow: [run 46488003148](https://github.com/Neopram/whetzy/actions/runs/46488003148)  
Head SHA: `5d583b9ebbb0cee090d10606aad35849e711f85d`

| Job | State when inspected |
|---|---|
| backend | QUEUED |
| frontend | QUEUED |
| e2e | QUEUED |
| android | QUEUED |

**Disposition: NOT VERIFIED.** The four jobs had not produced executed test steps or results when inspected. QUEUED is neither PASS nor FAIL. Earlier queued runs targeted earlier SHAs and cannot certify this candidate.

## 2. JavaScript playground — architectural remediation reviewed

The previous checkpoint identified a same-origin Worker using `new Function` as insufficient to isolate learner code from application-origin storage. The later implementation replaces that design with an opaque-origin sandbox document:

- The host creates `js-sandbox-frame.html` inside an iframe using `sandbox="allow-scripts"` and deliberately omits `allow-same-origin`.
- The sandbox document therefore runs with a unique opaque origin rather than the application origin.
- The frame creates a dedicated Blob Worker. The learner code executes in that Worker, not in the host page.
- A transferred `MessagePort` carries the result back; learner-controlled `self.postMessage` is not the host result channel.
- The Worker denies network connections through its inherited CSP, disallows nested Worker/SharedWorker construction, and has bounded input/output.
- E2E cases cover opaque origin, inaccessible host DOM, host IndexedDB and CacheStorage markers, blocked fetch/importScripts/nested workers, and forged window messaging.

**Assessment:** this is a materially stronger architecture than the same-origin Worker inspected in the previous checkpoint. The storage boundary is now based on an opaque-origin sandbox rather than an assumption that CSP alone hides origin-scoped storage.

This remains a **source review, not a browser security certification**. Browser E2E has not yet executed on this SHA. Cross-browser proof (Chromium, Firefox and WebKit), escape testing, CSP behavior, navigation restrictions and cleanup under failure remain release evidence.

### Worker termination and CSP integrity

A further implementation detail was corrected:

- The iframe now validates the requested timeout and caps it at 30 seconds.
- The iframe watchdog terminates the dedicated Worker and revokes its Blob URL when the execution limit is reached.
- The host-side watchdog is deliberately later and serves only as a fail-safe if the frame itself does not respond.
- E2E includes an infinite-loop case and requires the frame to report worker termination.
- Because the inline bootstrap changed, the SHA-256 CSP hash was recalculated and synchronized across `frontend/public/_headers` and `frontend/vite.config.ts`.
- The E2E assertion computes the digest from the actual bootstrap script returned by the browser response rather than hard-coding a value. This catches future bootstrap/CSP drift.

**Outstanding:** the watchdog and CSP test must execute in a real browser job. Static review cannot prove that browser scheduling, worker termination and cleanup behave correctly under all supported engines.

## 3. Track30 content changes do not close its release gate

The current `content/release_gates.json` still marks Track30 **NO_GO**.

The latest code SHA includes edits to seven lesson records:
- `l300201`
- `l300202`
- `l300203`
- `l300204`
- `l300501`
- `l300502`
- `l300504`

The changes update bilingual lesson content/source metadata. The gate still records 32 lessons and 420 questions in scope; 11 Wikipedia-sourced lessons independently rewritten; 100 affected question citations replaced; 8 questions corrected; and a second independent review still pending.

Required evidence remains:
1. Independent similarity/originality review of the 11 rewritten lessons and 100 affected questions.
2. Factual, answer-key and ambiguity review of all 420 questions.
3. Pedagogical ES/EN review of all 32 lessons and 420 questions.
4. Real-runner execution of source-license and content-loader tests.

**Disposition remains NO_GO.** Content updates, source replacements or additional lesson edits do not substitute for independent review and executable evidence.

## 4. Documentation provenance

The earlier `WHETZY_EXACT_HEAD_CONTINUATION_AUDIT_2026-11-30.md` remains a valid historical snapshot of its own code SHA. Its same-origin Worker finding is superseded by the newer opaque-origin iframe design described here; do not rewrite the old report to make it look as though that design existed at the earlier SHA.

Other release-readiness, wave-status and fast-track documents also contain earlier checkpoint SHAs. Preserve their historical records. Use this report and a fresh live PR/Actions query for the current candidate.

## 5. Release decision and next work

| Area | Disposition | Evidence needed |
|---|---|---|
| Exact-SHA CI | QUEUED / NOT VERIFIED | All four jobs finish on one candidate SHA with artifacts and logs |
| JavaScript isolation | Architecture improved; NOT browser-verified | Real adversarial browser tests on supported engines |
| Track30 content | NO_GO | Independent reviews plus source-license/content-loader tests |
| Migrations, billing and idempotency | NOT VERIFIED in this checkpoint | Real isolated DB/payment test matrix and rollback/restore evidence |
| Privacy, backups and recovery | NOT VERIFIED in this checkpoint | Retention decisions, backup/restore drills and recovery evidence |
| Strategic expansion D01–D15 / WCE | Roadmap scope; not release approval | Separate implementation, shadow evaluation and Owner acceptance |

Next bounded work:
1. Let the exact-SHA CI run finish; diagnose runner/queue behavior instead of repeatedly enqueuing identical candidates.
2. Execute sandbox E2E in Chromium, Firefox and WebKit, including infinite loops and adversarial storage/network/worker probes.
3. Complete Track30 independent reviews and source-license/content-loader tests.
4. Execute the DB migration/rollback, payment idempotency and restore matrix on an isolated environment.
5. Refresh the release report with the actual run outcomes.

## 6. Guardrails retained

- No merge to `master`.
- No production deployment or production configuration change.
- No live payment, customer-data or provider operation.
- Track30 remains NO_GO.
- No release approval is implied by this report.
