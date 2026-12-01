# Track30 — internal structural and editorial audit

**Date:** 2026-12-01  
**Repository:** `Neopram/whetzy`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489) — OPEN / DRAFT / unmerged  
**Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**Audit HEAD:** `8734f2021c852cb737a5d9af35e17c7d94e8cd58`  
**Disposition:** STRUCTURAL AUDIT PASS / INTERNAL LESSON CORRECTIONS APPLIED / INDEPENDENT CONTENT SIGN-OFF PENDING / NO_GO

This is an internal audit artifact. It is not the independent editorial, legal, or release approval required by `content/release_gates.json`. No reviewer identity or approval date is fabricated.

## 1. Scope inspected

- 32 bilingual lesson JSON files under `content/lessons/track30/`.
- 8 question modules under `content/questions/track30_agile/`.
- 420 question records across 32 skills.
- Central source index `content/sources/index.json` (137 entries at this audit HEAD).
- Existing question-diversity ratchet and source-index matching rules.
- Official Scrum Guide 2020, Kanban Guide 2025, Scrum.org Nexus Guide, LeSS, SAFe, Kano, Little's Law and the relevant primary academic references were checked where lesson claims depended on them.

## 2. Reproducible question-bank structural results

| Check | Result |
|---|---:|
| Total questions | 420 |
| Module distribution | 5 × 60; 3 × 40 |
| Skills represented | 32 |
| Questions per skill | 10–15 |
| Unique question IDs | 420 / 420 |
| Unique Spanish stems | 420 / 420 |
| Unique English stems | 420 / 420 |
| Required bilingual question/explanation fields blank | 0 |
| Option-array parity / duplicate options errors | 0 |
| Invalid answer indexes | 0 |
| Unknown question types | 0 |
| Executable question types missing code | 0 |
| Missing question sources | 0 |
| Question source URLs not mapped in source index | 0 |
| Placeholder stems/explanations | 0 |

All 420 records are multiple-choice items with four options in both languages. Correct-answer position counts (A/B/C/D) are **112 / 113 / 98 / 97** respectively, avoiding a dominant key position.

The measured one-word-option ratio is **0.714%**, versus the stored baseline of **1.00%**. The measured rate where the correct Spanish option is uniquely the longest is **30.48%**, versus the stored baseline of **33.33%**. These two warning indicators are below their baselines; they do not prove every distractor is pedagogically sound.

The source index now maps every Track30 question URL. Eighteen citation references absent from the previous index were added as citation-only entries; two additional lesson references (Poppendieck and official SAFe team/ART guidance) were indexed. Sources without a verified reuse license remain marked `cita` / `NOASSERTION`; this is not permission to redistribute source text.

## 3. Lesson-level corrections in this pass

The 32 lessons were read in both languages. This first-pass inspection identified and corrected the following precision and provenance issues:

| Lesson | Change |
|---|---|
| `l300104` | Added Edmondson (1999) as a primary source for team psychological safety; the Agile Manifesto remains a separate source for Agile values/principles. |
| `l300301` | Aligned WIP language with the Kanban Guide: control applies from workflow start to finish; a global or per-stage limit is an implementation choice, not a requirement that every column has its own cap. |
| `l300302` | Rewrote Little's Law explanation to distinguish WIP, throughput, average time in the measured system, cycle time and lead time; made stable-flow and same-boundary assumptions explicit; removed an unsupported direct-causality claim about WIP limits. |
| `l300303` | Identified the seven principles specifically as Lean Software Development adaptations by Poppendieck and added the bibliographic citation; separated them from a universal Lean checklist. |
| `l300304` | Replaced the generic Kanban reference with the May 2025 guide and cited Little's original paper. |
| `l300401` | Reframed acceptance criteria as a shared, testable understanding—not a legal contract—and clarified that they do not replace the team's Definition of Done. |
| `l300403` | Added Kano et al. (1984), the original primary paper, separately from a later ecotourism application and the RICE reference. |
| `l300502` | Named all four Kanban flow metrics in the May 2025 guide: WIP, throughput, Work Item Age and Cycle Time. |

The edits are intentionally narrow and preserve the lesson structure and bilingual explanations. Examples that rely on a simplified training model are still examples, not universal policy.

## 4. CI evidence and limits

Earlier exact-SHA CI on `d01f06d0676c049e92e1963c943b8efb31f3fa49` showed:

- Frontend SUCCESS: 298 test files, 2,308 tests, 0 failed; `npm audit`, TypeScript, oxlint, Vitest, build, prerender, bundle budget, third-party-origin guard, Pyodide and ES/EN parity all passed.
- Backend: Track30 release-structure gate passed; PostgreSQL fresh migration and downgrade/re-upgrade lifecycle passed. The documentation/source-license gate remained blocked by the explicit `track30.status=NO_GO` release policy. Question-bank guard 10.3, Ruff and mypy were still failing on that earlier SHA; exact failure logs and rerun on this later content-index HEAD are required before disposition.
- Android debug build had succeeded in an earlier run; this is not a signed store release.
- The exact-HEAD CI run for `8734f202...` was queued at the time this note was written. Do not copy PASS results from older SHAs onto this HEAD.

The source-license checker intentionally fails closed while `track30.status` is not `APPROVED`. It must not be bypassed or changed to report a false release approval. A normal test job can pass while the dedicated content-promotion decision remains NO_GO; those are different decisions.

## 5. Remaining mandatory sign-offs

The gate remains `NO_GO`. The following work is still required:

1. Independent similarity/originality review of the 11 rewritten lessons and 100 affected questions, including checks for derivative phrasing.
2. Factual, answer-key and ambiguity review of all 420 questions against their cited sources.
3. Pedagogical quality and native ES/EN parity review of all 32 lessons and 420 questions.
4. Execute the current-HEAD Track30 gate, content loader, source-license guard and relevant backend tests on a real CI runner.
5. Record an actual independent reviewer's identity, scope, evidence and date before setting `independent_review_completed=true` or `approved_at/by`.

Automated uniqueness, source indexing and balanced answer positions are not substitutes for these sign-offs. Do not set `APPROVED`, fill `approved_by`, or publish Track30 until the required evidence exists.

## 6. Change history for this audit

- Track30 source index reconciliation: `a409b149`.
- Psychological safety source attribution: `6a8fd185`.
- Kanban / Little's Law / Poppendieck / user-story / Kano / flow-metric lesson corrections: `a29693f1`, `2f23feb4`, `3b3d5537`, `508fa96b`, `0fc631ee`, `cee2ecda`.
- Current Kanban + Little source citation: `c272c968`.
- Source index additions for Poppendieck and SAFe team/ART reference: `aa619b39`, `8734f202`.

PR #489 remains OPEN / DRAFT. No merge, production deployment, production migration, payment activation or payout execution was performed.
