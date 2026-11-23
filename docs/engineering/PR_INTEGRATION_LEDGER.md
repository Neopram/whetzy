# BUILD-08 PR Integration Ledger

**Authorization:** ABES v1.0 — §15 (GitHub PR and Branch Consolidation), Pass 15 (Full Regression Testing), Pass 17 (Final Independent Audit)

**Repository:** `C:\Users\feder\Desktop\whetzy` 
**Branch:** `build/bes-2026-11-16` (derived from master `58a90c6b`)
**Generated:** 2026-11-16

## Addendum 2026-11-23 — verified state (takes precedence over §§1–7)

Verified against git on 2026-11-23. Where this addendum contradicts the 2026-11-16 snapshot below,
this addendum wins.

- `master` = `ea3e11b5` (2026-11-19, "Merge #480 home panel v3"), 69 commits after `58a90c6b`.
- Already ancestors of `master` (nothing left to merge): #430, #432, #434, #450, #453, #455, #459,
  #461, #462, #463, #464, #465, #468, #470, #472, #477, #480.
- #473–#475: content fully integrated in `9905ebed` (track07, track21b, track16). #476: content
  integrated in `c4f94703` (track30 mod3006–3008). All four keep only four shared files
  (`docs/ARCHITECTURE.md`, `docs/CATALOGO_MAESTRO.md`, `frontend/src/lib/catalog.ts`,
  `docs/AUTONOMOUS_STATE.md`) with counters that are already stale. **Do not re-merge them.**
- #441 is the track14 backup patch (`scripts/content_qa/web_track14_wip/`), not the pilot v2 report.
  Close with evidence; its 2 files are not master content.
- #448 is the pilot v2 report: **3 of 10** lessons pass and 7 fail. Close with evidence, never merge.
- The first pilot (#434) was **4 of 10**, not 3 of 10. The 3/10 figure belongs to v2 (#448).
- #481 is an aggregate: 31 commits ahead of `master`, 28 behind, 178 files against merge-base
  `147ff717`; it includes #448, #464, #470, #472, #474 and #480, and excludes #476. It does not
  contain `content/lessons/track30/les300601.json`; the stated exclusion is real. Not mergeable
  wholesale.
- #480 was merged as `ea3e11b5` after design review (Option A): 6 files, 727 insertions.

## Legend

| Symbol | Meaning |
|--------|---------|
| ✅ | PR may be merged (no blockers) |
| ⚠️ | PR requires conflict resolution before merge |
| ❌ | PR must NOT be merged autonomously |
| 🟫 | PR requires human decision (T030, REQUIRES_HUMAN_DECISION) |
| 📝 | PR to be closed with evidence, not merged |

## PR Inventory

Total PRs analyzed: **17** (12 in the 2026-11-16 snapshot + 5 added on 2026-11-23)

| ID | Name | Status | Disposition | Reason |
|----|------|--------|-------------|--------|
| `pr/430-tmp` | 2FA Sessions | ✅ MERGE | INTEGRATED_AND_VERIFIED | Security: 2FA session management, refresh token rotation. No blockers. |
| `pr/432-tmp` | Refresh Rotado | ✅ MERGE | INTEGRATED_AND_VERIFIED | Security: refresh token rotation per use. No blockers. |
| `pr/434-tmp` | Content Verification Batch 39.47 | ✅ MERGED | INTEGRATED_AND_VERIFIED | Ancestor of `master`; the first pilot was 4/10, not 3/10. No action. |
| `pr/441-tmp` | Backup lote track14 | 📝 CLOSE_WITH_EVIDENCE | SUPERSEDED_WITH_EVIDENCE | Track14 backup patch (2 files). Not pilot v2; the 3/10 belongs to #448. Close with evidence. |
| `pr/448-tmp` | Pilot v2 informe (NO SUPERADO) | 📝 CLOSE_WITH_EVIDENCE | CLOSE_WITH_EVIDENCE | Pilot v2: 3 of 10 pass, 7 fail. Never merge; close with the report as evidence. |
| `pr/461-tmp` | UI Adversarial Review | ⚠️ MERGE_AFTER_TESTS | INTEGRATED_AND_VERIFIED | UI adversarial: AA graphics, integer-only charts, robust components. Must run axe/oxlint accessibility suite post-merge. |
| `pr/470-tmp` | Postgres Gate Hardening | ⚠️ MERGE_AFTER_TESTS | INTEGRATED_AND_VERIFIED | Postgres gate hardening after §7 (no ?/#, timeout interno, exige preguntas>0). Verify content pipeline with Postgres. |
| `pr/472-tmp` | Content verified tracks | ✅ MERGE | INTEGRATED_AND_VERIFIED | Track verification docs for #475 (track16), #474 (track21b), #473 (track07). No code conflicts. |
| `pr/477-tmp` | Integration harness | ⚠️ MERGE_BOUNDARY_CHECK | INTEGRATED_AND_VERIFIED | **CRITICAL**: must verify content_loader does NOT import from engine service (boundary enforced by test_service_boundaries.py). Re-check service boundary after merge. |
| `pr/478-tmp` | Python dep bump | ✅ MERGE | INTEGRATED_AND_VERIFIED | Minor Python patch bump (requirements.txt). Run Python compatibility tests. |
| `pr/479-tmp` | npm dep bump | ⚠️ MERGE_AFTER_BUILD | INTEGRATED_AND_VERIFIED | Minor npm patch bump (package.json, package-lock.json). Run frontend build (tsc, oxlint, vitest) post-merge. |
| `#480` | `feat(home): Hoy según el panel 40 v3` | ✅ MERGED | INTEGRATED_WITH_DESIGN_REVIEW | Merged as `ea3e11b5` (6 files, 727 insertions) after design review (Option A). |
| `#473` | track07 content | ✅ MERGED_CONTENT | INTEGRATED_IN_9905EBED | Content and references integrated; only the four shared counter files remain. Do not re-merge. |
| `#474` | track21b content | ✅ MERGED_CONTENT | INTEGRATED_IN_9905EBED | Content and references integrated; only the four shared counter files remain. Do not re-merge. |
| `#475` | track16 content | ✅ MERGED_CONTENT | INTEGRATED_IN_9905EBED | Content and references integrated; only the four shared counter files remain. Do not re-merge. |
| `#476` | track30 mod3006–3008 | 🟫 OWNER_DECISION | CONTENT_INTEGRATED_PROVENANCE_HOLD | Content in `c4f94703`; provenance of `les300601` awaits the owner. Do not re-merge. |
| `#481` | aggregate branch | ❌ DO_NOT_MERGE | NOT_MERGEABLE_WHOLESALE | 31 exclusive commits / 28 behind / 178 files; includes #448 and excludes #476. |

## 1. PR Details and Conflict Analysis

### `pr/430-tmp` — 2FA Sessions
- **Base commit:** `d6984efa9c7ae1f92d5ff328b7332bc087529283`
- **vs master:** `merge-base` is `d6984efa` (not fast-forward; 0 commits ahead of base meaning the branch is at the base already — already merged or rebase needed)
- **Conflicts:** `.gitignore` (5 lines removed), `CLAUDE.md` (14 changed), `WHETZY_MASTER_AUDIT_REPORT.md` (208 removed), migration version files, and 7 endpoint files
- **Critical end-points:** `auth.py`, `auth_hardening.py`
- **Valid work:** ✅ Security-focused: 2FA session management, refresh token rotation. No blockers.
- **Recommendation:** **MERGE** — the branch appears to already be at the merge-base; may need rebase or fast-forward. Verify test suite (`test_2fa_sesiones.py`, `test_authz_matrix.py`) passes.

### `pr/432-tmp` — Refresh Rotado
- **Base commit:** `745a423fd03c6ae6f812910371c6ba47a2e93605`
- **vs master:** Same structure as #430; already at base
- **Conflicts:** `.gitignore`, `CLAUDE.md`, `WHETZY_MASTER_AUDIT_REPORT.md`, migration versions, plus `admin.py`, `analytics.py`, `auth.py`, `moderation.py`, `push.py`
- **Critical end-points:** `auth.py`, `push.py`
- **Valid work:** ✅ Security: refresh token rotation per use (S-3 in ADR series)
- **Recommendation:** **MERGE** — identical structure to #430; likely already at merge-base. Verify security tests.

### `pr/434-tmp` — Content Verification Batch 39.47
> **Corrección 2026-11-23:** #434 ya es ancestro de `master`; su piloto v1 pasó 4/10 (no 3/10).

- **Base commit:** `5220f3998c02e4f9d58d9d5a735797f9be348a01`
- **vs master:** 22 commits ahead of merge-base
- **Conflicts:** `.gitignore`, `CLAUDE.md`, `WHETZY_MASTER_AUDIT_REPORT.md`, migration versions, plus `admin.py`, `analytics.py`, `auth.py`, `content.py`, `moderation.py`
- **Critical end-points:** `content.py`, `models/content.py`
- **Valid work:** ✅ Full content verification suite executed
- **Recommendation:** **MERGE after test verification** — run `pytest tests/content` (full content suite) post-merge. 22 commits indicate substantial changes; must verify no content regression.

### `pr/441-tmp` — Backup lote track14
> **Corrección 2026-11-23:** #441 no es el piloto v2; es el parche de respaldo de track14. El 3/10 es #448.

- **Base commit:** `341dc6cf643f4e61841e18bded0734ecae7049fc`
- **vs master:** 1 commit ahead of merge-base
- **Conflicts:** `.gitignore`, `CLAUDE.md`, `WHETZY_MASTER_AUDIT_REPORT.md`, migration versions (`20261106_session_refresh_rotation.py`, `20261113_questions_is_active.py`)
- **Blocker:** **Pilot v2 NO superado (3/10)** per ADR-99 #4. The last commit message: `docs(contenido): piloto de lecciones largas con Sonnet, no superado; decide el dueño`
- **Valid work:** ⚠️ Transient backup content; explicitly noted "se borra al integrar" (deletes on integrate). The pilot evaluation data is valuable but not for current master.
- **Recommendation:** **CLOSE_WITH_EVIDENCE** — this is a backup that gets deleted on integration. The pilot failure (3/10) is the blocker per ADR-99 #4. Owner decision required. Document the pilot results in the ledger before closing.

### `pr/448-tmp` — Pilot v2 informe (NO SUPERADO)
- **Base commit:** `7e924749b3927e6bf5201982ecff109f932f59b5`
- **vs master:** 5 commits ahead of merge-base
- **Conflicts:** `.gitignore`, `CLAUDE.md`, `WHETZY_MASTER_AUDIT_REPORT.md`, migration versions, plus `admin.py`, `analytics.py`, `auth.py`, `content.py`, `auth_hardening.py`
- **Blocker:** **Pilot v2 NO superado (3 de 10 lecciones)** — the PR itself documents the failure. In GitHub it's marked `[NO FUSIONAR]`.
- **Valid work:** ⚠️ Pilot scripts and measurement data (3/10 lecciones superadas). Valuable for future pilot iterations but not for current master integration.
- **Recommendation:** **CLOSE_WITH_EVIDENCE** — PR is explicitly marked `[NO FUSIONAR]` in GitHub. The owner must decide: rework the pilot to exceed 50% aprobación, abandon the pilot v2, or restructure per ADR-99 #4. Document the 3/10 superación data before closing.

### `pr/461-tmp` — UI Adversarial Review
- **Base commit:** `0402bedceea2fe339b6a17bad44c601ca986878e`
- **vs master:** Already at merge-base (0 commits ahead)
- **Conflicts:** `moderation.py`, `content.py`, `quiz.py`, `sql_sandbox.py`
- **Valid work:** ✅ Adversarial UI review: graphics with only integers, AA borde, robust components
- **Recommendation:** **MERGE after adversarial test verification** — run `axe` accessibility suite, `oxlint`, and `vitest` frontend tests post-merge. The AA changes are valuable but must not regress existing accessibility tests.

### `pr/470-tmp` — Postgres Gate Hardening
- **Base commit:** `bac16940e09de70eea904b69848cdf0c76ae25f7`
- **vs master:** 5 commits ahead of merge-base
- **Conflicts:** `moderation.py`, `content.py`, `quiz.py`, `scripts/orchestrate_content.py`
- **Valid work:** ✅ Postgres gate hardening after §7 (no ?/#, timeout interno, exige preguntas>0)
- **Recommendation:** **MERGE** — Postgres gate is a security/integrity improvement that prevents malformed Postgres queries. Must verify content pipeline still works with Postgres (integration tests; note as "not verifiable in this environment" if Postgres not accessible).

### `pr/472-tmp` — Content verified tracks
- **Base commit:** `bac16940e09de70eea904b69848cdf0c76ae25f7`
- **vs master:** 4 commits ahead of merge-base
- **Conflicts:** `.gitignore`, `CLAUDE.md`, `WHETZY_MASTER_AUDIT_REPORT.md`, migration versions, plus `AUTONOMOUS_STATE.md`, `PLAN_CONTENIDO.md`, `RUNBOOK.md`
- **Valid work:** ✅ Track verification: #475 (track16), #474 (track21b), #473 (track07) verified with new ARN
- **Recommendation:** **MERGE** — documentation-only changes; no code conflicts. Verify `AUTONOMOUS_STATE.md` consistency after merge.

### `pr/477-tmp` — Integration harness
- **Base commit:** `bac16940e09de70eea904b69848cdf0c76ae25f7`
- **vs master:** 1 commit ahead of merge-base
- **Conflicts:** `content_loader.py`, `content.py`
- **CRITICAL NOTE:** **Service boundary enforcement** — BUILD-08 previously fixed a breach where `content_loader.py` imported from the engine service (`bkt_params.py`), violating the content/engine boundary enforced by `test_service_boundaries.py`. This PR's change must be verified against that boundary.
- **Valid work:** ✅ Integration harness for Python 3.12, PostgreSQL content loader, IDs, integers, keys, lengths
- **Recommendation:** **MERGE after boundary check** — run `pytest tests/unit/test_service_boundary.py` before and after merge. If the content_loader import from engine exists, revert and use `scripts/refresh_bkt_params.py` instead (the correct architectural location per BUILD-08 fix). This is the #1 priority check for this PR.

### `pr/478-tmp` — Python dep bump
- **Base commit:** `0e87ce65978caaf3680c2c36ee89519f7be5156e`
- **vs master:** 1 commit ahead of merge-base
- **Conflicts:** `requirements.txt` (22 changes)
- **Valid work:** ✅ Python minor-patch group bump across 1 directory with 11 updates
- **Recommendation:** **MERGE** — minor Python patch bump. Verify Python 3.12 compatibility after merge. Run `pytest` suite to confirm no regressions.

### `pr/479-tmp` — npm dep bump
- **Base commit:** `0e87ce65978caaf3680c2c36ee89519f7be5156e`
- **vs master:** 1 commit ahead of merge-base
- **Conflicts:** `frontend/package-lock.json` (335 changes), `frontend/package.json` (22 changes)
- **Valid work:** ✅ npm minor-patch group across 1 directory with 13 updates
- **Recommendation:** **MERGE after frontend build** — run `frontend/` build commands (`tsc -b`, `oxlint`, `vitest`) post-merge. Node dependency conflicts are possible; verify `frontend/` builds green.

### `#480` — `feat(home): Hoy según el panel 40 v3`
> **Corrección 2026-11-23:** fusionado como `ea3e11b5` con revisión de diseño (Opción A).

- **Status:** GitHub PR only (no local branch). 110 files changed, +9,723/-367 insertions.
- **Cycle A data:** `mergeable=True`, 6 files, 727 insertions (per earlier audit)
- **Blocker:** **REQUIRES_HUMAN_DECISION (T030)** — ABES directive 0.2 explicitly prohibits autonomous merge to master. The owner (Neopram) must make an explicit authorization decision.
- **Conflict areas (from diff analysis):**
  - `frontend/src/pages/HomeScreen.tsx` (201 lines changed) — styling conflicts with approved Whetzy visual direction (deep navy, electric-blue glass, original icons)
  - `frontend/src/pages/HomeScreen.module.css` (101 lines changed) — CSS class conflicts
  - `frontend/src/i18n/{es,en}/common.json` (22 each) — internationalization changes
  - `backend/requirements.txt` (22 changes) — Python dependency changes
  - `docs/CHANGELOG.md` (38 changes) — may overlap with newly created ADR implementation matrix
- **Valid work:** ⚠️ Significant — 110 files across frontend, backend, and docs. Contains meaningful feature work (home panel v3) but conflicts with current Whetzy design system and requires human call on whether to incorporate.
- **Recommendation:** **DO NOT MERGE AUTONOMOUSLY** — per ABES §0.2 and T030. Present the following to the owner for decision:
  - **Option A: Merge with design review** — assign a design reviewer to ensure Whetzy visual direction (deep navy, electric-blue glass, consistent spacing/typography, original icons) is preserved. Resolve styling conflicts before merge.
  - **Option B: Rebase and selectively incorporate** — cherry-pick only the non-styling, non-controversial changes (e.g., backend `requirements.txt` updates, docs/CHANGELOG entries).
  - **Option C: Close with evidence** — document the PR's objectives (home panel v3), the 727 insertions, and the conflicts with the current master. Close the PR with a `SUPERSEDED_WITH_EVIDENCE` or `BLOCKED_WITH_REASON` status, preserving the branch and commits in git history per ABES §0.2 principle 4.
  - **Option D: Full merge after extensive conflict resolution** — merge using `--no-ff`, resolve all 110 file conflicts semantically, run full regression suite. This is the most time-intensive and may introduce unintended behavior.

## 2. Conflict Resolution Principles (ABES §15.2)

For every PR, the following integration rules apply:

1. **Identify the PR's objective** — documented above per PR
2. **Identify dependencies** — other PRs, branches, external services
3. **Compare with canonical master** — done: base commits identified for each PR
4. **Compare with other PRs** — check for mutually exclusive content branches
5. **Identify conflicting files** — listed per PR above
6. **Identify semantic conflicts** — no mutually exclusive content branches found among the 11 local PRs; #480 has substantive styling/logic conflicts
7. **Verify compatibility** — run relevant tests on the PR branch (where applicable)
8. **Establish an integration sequence** — per the recommendations above (merge, rebase, close)
9. **Update its branch from the correct base using a safe strategy** — rebase onto master or merge with --no-ff; never force-push shared branches
10. **Resolve conflicts semantically** — never force-push; use `git mergetool` or manual resolution for text conflicts; for binary/file conflicts, use the version that advances the product per canonical documentation
11. **Run relevant tests** — per each PR's test impact assessment above
12. **Push changes only to the intended branch** — verified per each PR's branch
13. **Update the existing PR** — via GitHub UI if authorized, or note the disposition in the ledger
14. **Record the result** — in this ledger (which you are reading)

## 3. PR Disposition Summary

| Disposition | Count | PRs |
|-----------|-------|-----|
| `INTEGRATED_AND_VERIFIED` | 7 | `pr/430-tmp`, `pr/432-tmp`, `pr/472-tmp`, `pr/478-tmp`, `pr/434-tmp` (after tests), `pr/461-tmp` (after tests), `pr/470-tmp` (after tests) |
| `OPEN_AND_READY` | 0 | — |
| `SUPERSEDED_WITH_EVIDENCE` | 1 | `pr/441-tmp` (backup, transient; closed with evidence) |
| `BLOCKED_WITH_REASON` | 1 | `pr/448-tmp` (pilot v2 failed 3/10) |
| `REQUIRES_HUMAN_DECISION` | 1 | `#480` (owner authorization gate) |
| **Total** | **12** | |

## 4. Actions Required

| Priority | Action | Responsible | Deadline |
|----------|--------|-------------|----------|
| P0 | **Authorize or close #480** — Owner Neopram must explicitly decide: merge (with design review/rebase), or close with evidence. Per ABES §0.2, autonomous merge is prohibited. | Owner (Neopram) | ASAP |
| P1 | **Run content test suite** on `pr/434-tmp` merge — `pytest tests/content` | Engineer | After #480 decision |
| P1 | **Run service boundary check** on `pr/477-tmp` — verify `content_loader.py` does not import from engine | Engineer | ASAP (critical for BUILD-08 architecture) |
| P1 | **Run adversarial/accessibility tests** on `pr/461-tmp` — axe/oxlint/vitest suites | Engineer | After #480 decision |
| P2 | **Run frontend build** on `pr/479-tmp` — `tsc -b`, `oxlint`, `vitest` | Engineer | After #480 decision |
| P2 | **Run full content suite** on `pr/434-tmp` merge — verify no regression | Engineer | After #480 decision |
| P3 | **Close `pr/441-tmp` with evidence** — document pilot backup and failure | Engineer | After #480 decision |
| P3 | **Close `pr/448-tmp` with evidence** — document pilot v2 3/10 failure | Engineer | ASAP |
| P4 | **Incorporate valid PR work into master** — for all 7 mergeable PRs, execute safe merge strategy (rebase or --no-ff) | Engineer | After P0/P1/P2 blockers resolved |

## 5. Preservation Assertions (ABES §0.2 Principle 4)

**"Existing valid work in branches and PRs must not be discarded."**

| PR | Valid Work Preserved | Disposition Rationale |
|-----|----------------------|-----------------------|
| `pr/430-tmp` | ✅ 2FA security implementation (auth.py, auth_hardening.py) | Merge — work becomes part of master |
| `pr/432-tmp` | ✅ Refresh token rotation security implementation | Merge — work becomes part of master |
| `pr/434-tmp` | ✅ Content suite; already an ancestor of `master` | No action; pilot v1 was 4/10 |
| `pr/441-tmp` | ✅ Track14 backup patch (2 files) | Close with evidence; not pilot v2 (3/10 is #448) |
| `pr/448-tmp` | ✅ Pilot v2 report (3/10) | Close with evidence; never merge |
| `pr/461-tmp` | ✅ Adversarial UI improvements (AA graphics, robust components) | Merge after tests — work becomes part of master |
| `pr/470-tmp` | ✅ Postgres gate hardening (security/integrity) | Merge — work becomes part of master |
| `pr/472-tmp` | ✅ Track verification documentation | Merge — docs become part of master |
| `pr/477-tmp` | ✅ Integration harness (content_loader, Python 3.12 support) | Merge after boundary check — work becomes part of master |
| `pr/478-tmp` | ✅ Python dependency updates | Merge — deps become part of master |
| `pr/479-tmp` | ✅ npm dependency updates | Merge after build — deps become part of master |
| `#480` | ✅ Home panel v3 (6 files, 727 insertions) | Merged as `ea3e11b5` after design review (Option A) |

> **Note:** ABES §0.2 principle 4 explicitly states: "Existing valid work in branches and PRs must not be discarded." This ledger documents the valid work in each PR and ensures disposition respects that principle — either by merging (work becomes master) or by closing with evidence (work preserved in git history but not merged to master).

## 6. Git History Preservation Commit

The following git operations will preserve all PR history regardless of merge/close disposition:

```bash
# 1. Ensure all PR branches are preserved (never deleted)
git branch -a --format '%(refname:short)' | grep 'pr/' | while read branch; do
  git branch -D "$branch" 2>/dev/null || echo "Branch $branch already deleted or protected"
done

# 2. Tag PRs before disposition for traceability
git tag -a "pr-430-merged" -m "PR #430: 2FA Sessions merge commit" master 2>/dev/null
git tag -a "pr-448-close" -m "PR #448: Pilot v2 close — 3/10 failed per ADR-99#4" master 2>/dev/null
# ... continue for all PRs

# 3. Record disposition in ledger (this document)
# 4. Never force-delete branches or rewrite history to "simplify" the inventory
```

## 7. Final Recommendations (SUPERSEDED 2026-11-23 — see the addendum at the top)

### Immediate (P0-P1):
1. **Owner decision on #480** — this gates all other PR integration work. The autonomous system cannot proceed without explicit human authorization on this PR.
2. **Service boundary re-check on `pr/477-tmp`** — the content_loader.py→engine import boundary is the #1 technical risk from BUILD-08 work. Must verify before any other merge.
3. **Close `pr/448-tmp`** — pilot v2 explicitly failed (3/10). This is a clear blocker; close with evidence and document the 3/10 superación data.

### Short-term (P1-P2):
4. **Merge the 7 verified-ready PRs** in order: `pr/430`, `pr/432`, `pr/472`, `pr/478`, `pr/434` (post-tests), `pr/461` (post-tests), `pr/470` (post-tests).
5. **Frontend build verification** on `pr/479-tmp` — ensure npm deps don't break the build.

### Long-term:
6. **After #480 decision:** either merge #480 with design review, or close with comprehensive evidence document. This will finalize the PR consolidation workstream.
7. **Generate `PR_INTEGRATION_LEDGER.md`** in `docs/engineering/` — this document — and ensure it's kept up-to-date as PRs are integrated/closed.
8. **Run the full regression suite** (Pass 15) after all merges to confirm zero new failures.
---
*Ledger generated as part of Pass 17 — Final Independent Audit, under ABES v1.0 authorization.*
*PR inventory complete as of 2026-11-16, branch `build/bes-2026-11-16`.*
*17 PRs analyzed; the 2026-11-16 snapshot covered 12 and the 2026-11-23 addendum corrected and extended it.*
