# Whetzy — mandatory agent entry point

This repository is evidence-governed. A coding session must reconstruct the project state from this repository and its remote checks; chat history is optional context, never the source of truth.

## Mandatory start

1. Read `docs/PROMPT_CONTROL_TOTAL.md` completely. It is the canonical, model-agnostic session prompt.
2. Run `python scripts/session_start.py` from the repository root.
3. Follow the returned status:
   - `READY`: continue with the active workstream and ledger.
   - `WAITING_CI`: read-only work only. Inspect the active exact-HEAD run; do not commit or push while it is running.
   - `RECONCILIATION_REQUIRED`: inspect every commit after the checkpoint commit, reconcile code/docs/evidence/ledger, then save a new checkpoint. Do not edit the active workstream until reconciliation is explicit.
   - `REMOTE_UNVERIFIED`: verify PR head and exact-SHA CI through an available GitHub connection. Without remote verification, do not claim remote status or push.
   - `VALIDATION_DEFERRED`: explicit test-authoring mode recorded in the checkpoint and acceptance matrix. It permits bounded edits/commits/pushes on the approved PR branch only; skipped checks remain pending, and this state never authorizes merge or deploy. Switch to `final` only after all implementation, contracts, fixtures and tests exist.
   - `STOP`: do not mutate files, branches, commits or remote resources. Explain the blocker and recover safely.
4. Only after the preflight is understood, follow `docs/ORCHESTRATOR.md`, `CLAUDE.md` when using Claude Code, the relevant ADRs, and `python scripts/ledger.py next`.
5. For bounded multi-role engineering work, read `docs/AGENT_OS/README.md`, validate its task contract, and render only the relevant prompt modules.

## Non-negotiable rules

- The ledger `docs/AUTONOMOUS_STATE.md` is authoritative for task status, priorities, acceptance criteria and human blockers.
- ADRs / owner-approved decisions are authoritative for product and governance decisions. The checkpoint is only an execution cursor; it cannot mark a ledger task DONE or approve a release.
- Evidence must identify the exact command, result, commit SHA and CI run where applicable. Distinguish implemented, locally tested, CI-verified, independently reviewed, owner-approved and released.
- Never infer success from a green partial check, a build artifact, static inspection or an old SHA.
- Never rewrite history, force-push, resets destructivos, merge PRs, modify `master`, deploy production, run production migrations, activate payment rails, change pricing/entitlements, or weaken security, privacy, licensing or release gates.
- Do not overwrite or summarize historical audit evidence destructively. Preserve the existing branch and unrelated work.
- Do not start a duplicate workflow while an exact-HEAD CI run is queued or in progress.
- At each meaningful session boundary, update the checkpoint only after code commits and evidence are reconciled. Push only to the same approved PR branch; if rejected, fetch and inspect rather than forcing.
- Do not read the entire autonomous ledger. Use its CLI: `python scripts/ledger.py next`, `show <ID>`, `blocked`, and `stats`.
- Never claim the system can force arbitrary external models to read repository instructions. This file is the standard entry point for compatible coding agents; use the canonical prompt explicitly where an environment does not auto-load repository instructions.
- The Agent Operating System is a prompt compiler and governance contract, not an unrestricted autonomous runtime. Its role registry grants no permissions; host permissions, branch protections and owner approvals remain authoritative.
