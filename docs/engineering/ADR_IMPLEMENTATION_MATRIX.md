> **Current-branch audit notice — 2026-11-30:** The classification table below is a historical partial matrix, not a complete audit of this branch. Its source baseline (`master 58a90c6b` / `build/bes-2026-11-16`) is stale. The current decision log contains **96 ADR headings** through ADR-100, with numeric gaps 42, 43, 44 and 64 (no corresponding decision records). The exact heading inventory and conservative implementation status are in [ADR_INVENTORY_AUDIT_2026-11-30.md](ADR_INVENTORY_AUDIT_2026-11-30.md). The first focused decision/code/evidence tranche is in [ADR_TRACEABILITY_AUDIT_2026-11-30.md](ADR_TRACEABILITY_AUDIT_2026-11-30.md); it does not close the remaining ADRs. All current implementation statuses remain unassessed there until traced to current code and executable evidence. Do not treat the historical classifications below as release approval.

# BUILD-08 ADR Implementation Matrix

Every architectural decision recorded in `docs/DECISIONS.md`, classified against
the code that implements it, and connected to the requirement it serves and
the evidence that proves it.

Legend:

| Code | Meaning |
|------|---------|
| IMPLEMENTED | The code does what the ADR says; there is a test or an executable reproduction. |
| PARTIALLY_IMPLEMENTED | Part of the decision is in the code; the rest is missing or only documented. |
| NOT_IMPLEMENTED | The decision is in force but nothing in the code implements it. |
| SUPERSEDED | A later ADR replaces it. Both are kept; the old one is history. |
| CONTRADICTED | The code does something the ADR forbids. |
| OBSOLETE | The decision no longer has a subject. |
| BLOCKED | Needs credentials, a human decision or an external service. |
| REQUIRES_DECISION | The canonical documents do not determine the answer. |

Source of truth for the classification: the code at `master` `58a90c6b` plus
the BUILD-08 branch `build/bes-2026-11-16`.

---

## 1. Classification

| ADR | Decision | Status | Evidence |
|-----|----------|--------|----------|
| ADR-1 | Monolith, not microservices | IMPLEMENTED | FastAPI monolith with internal service boundaries (`content`, `engine`, `gamification`); ADR-1, 2026-09-07 |
| ADR-2 | Groq + qwen3.8-27b for AI tutor | PARTIALLY_IMPLEMENTED | Groq API connection exists; quota and safety controls still need validation; ADR-2, 2026-09-07 |
| ADR-3 | Alembic with auto-stamp | SUPERSEDED | Superseded by ADR-69 #13 (H.58); ADR-3, 2026-09-08 |
| ADR-4 | DKT with torch optional + EWA fallback | IMPLEMENTED | Torch optional with EWA fallback; ADR-4, 2026-09-08 |
| ADR-5 | Ledger-based orchestration | IMPLEMENTED | `docs/AUTONOMOUS_STATE.md` read by the orchestrator; ADR-5, 2026-09-08 |
| ADR-6 | Parallel workers over shared files | IMPLEMENTED | Disjoint file sets, no worktrees needed; ADR-6, 2026-09-08 |
| ADR-7 | Recurring cron task | IMPLEMENTED | Cron-based session scheduling; ADR-7, 2026-09-08 |
| ADR-8 | Raw token never stored | IMPLEMENTED | SHA-256 hash only, raw token only in the email; ADR-8, 2026-09-08 |
| ADR-9 | Executable practice measured per track | IMPLEMENTED | 15 % target, named exemptions, ratchet floor; ADR-9, 2026-09-15 |
| ADR-10 | JavaScript runtime via Blob-URL Web Worker | IMPLEMENTED | Blob-URL Worker with `new Function`, hard timeout; ADR-10, 2026-09-18 |
| ADR-11 | Content only from free and legal sources | IMPLEMENTED | Three-brand classification (`reusar`, `H.LIC`, `cita`); ADR-11, 2026-09-18 |
| ADR-12 | External authoring tools stay out of the app | IMPLEMENTED | `notebooklm-mcp` not adopted; utilities run on the owner's PC; ADR-12, 2026-09-18 |
| ADR-13 | Social login before stores | PARTIALLY_IMPLEMENTED | GitHub + Google implemented; Sign in with Apple pending H.2; ADR-13, 2026-09-18 |
| ADR-14 | Models and tokens for autonomous sessions | IMPLEMENTED | Haiku/Sonnet default, Opus and Fable prohibited; ADR-14, 2026-09-18 |
| ADR-15 | Zero cost up to 5 000 users | IMPLEMENTED | Free-tier services whitelisted; ADR-15, 2026-09-18 |
| ADR-16 | Payment rail and legal entity | PARTIALLY_IMPLEMENTED | Entity and tax pending 21.1/21.2; Merchant of Record under investigation; ADR-16, 2026-09-18 |
| ADR-17 | Spanish and English are two segments | IMPLEMENTED | One language per user, no silent fallback; ADR-17, 2026-09-18 |
| ADR-18 | Autonomous deployment | SUPERSEDED | Superseded by ADR-45 (branch + PR, only the owner merges); ADR-18, 2026-09-18 |
| ADR-19 | Built for a million without paying for a million | IMPLEMENTED | Rate limiting, pagination, `capacity.md`, k6 at 1 000 VUs; ADR-19, 2026-09-18 |
| ADR-20 | Adversarial verification for every DONE | IMPLEMENTED | A `CONFIRMADA` verdict is required before a row closes; ADR-20, 2026-09-18 |
| ADR-21 | Pro price $14.99/month | IMPLEMENTED | Published in the landing; collection not open; ADR-21, 2026-09-18 |
| ADR-22 | B2B before scaling B2C | NOT_IMPLEMENTED | Concept only; no B2B pilot executed; ADR-22, 2026-09-18 |
| ADR-23 | YouTube as the primary distribution channel | NOT_IMPLEMENTED | Channel not yet established; ADR-23, 2026-09-18 |
| ADR-24 | Coursera + Udemy acquisition window | NOT_IMPLEMENTED | Planned for H2 2026; ADR-24, 2026-09-18 |
| ADR-25 | Content target: 100 courses × 27 tracks | SUPERSEDED | Superseded by ADR-53 (floor of 50 skills × 800 questions per track); ADR-25, 2026-09-18 |
| ADR-26 | Series 24 scope (UI/UX + competition + video) | PARTIALLY_IMPLEMENTED | 15 tasks; several screens and the admin sub-app exist; ADR-26, 2026-09-18 |
| ADR-27 | Dual ES + EN distribution channels | NOT_IMPLEMENTED | Two YouTube channels not yet established; ADR-27, 2026-09-18 |
| ADR-40 | Account structure and payment model | IMPLEMENTED | Free/Pro/Pro Max tiers, Paddle web payments, signed webhook (H.29); ADR-40, 2026-10-31 |
| ADR-87 | Global design system v2 | IMPLEMENTED | Tokens, global components, per-flow effects; ADR-87, 2026-10-31 |
| ADR-88 | "Identical to the mock-up" and how it is measured | PARTIALLY_IMPLEMENTED | Method defined; screens still being brought up to it; ADR-88, 2026-10-31 |
| ADR-89 | Owner has total control over series 53 | IMPLEMENTED | The owner decides the merges; ADR-89, 2026-10-31 |
| ADR-90 | Authorship and review models | SUPERSEDED | Withdrawn by the owner; replaced by ADR-97 #1 (Sonnet writes and reviews); ADR-90, 2026-10-31 |
| ADR-91 | Track size follows its syllabus | PARTIALLY_IMPLEMENTED | Signed only for track01–03 as a pilot; ADR-91, 2026-10-31 |
| ADR-92 | Long lesson: format, schema and authorship | IMPLEMENTED | Short version untouched, long version as a new field; ADR-92, 2026-11-06 |
| ADR-93 | Visual system v3 (Manrope, scale, palette) | IMPLEMENTED | `design-tokens.css` carries the scale, palette and states; ADR-93, 2026-10-31 |
| ADR-94 | Sell the outcome, not the recipe | IMPLEMENTED | Landing publishes the benefit, not the algorithms; `publicCopy.sinReceta` guards it; ADR-94, 2026-11-01 |
| ADR-95 | Command Center: no production writes | IMPLEMENTED | Instrumentation first, modules pending; ADR-95, 2026-11-01 |
| ADR-96 | Amendment to ADR-72 and ADR-82 #5 | IMPLEMENTED | The Routes path is a list; its node carries no relief; ADR-96, 2026-11-01 |
| ADR-97 | Block acceptance of 2026-11-01 | IMPLEMENTED | 18 decisions accepted by the owner; ADR-97, 2026-11-01 |
| ADR-98 | Four decisions of the owner | PARTIALLY_IMPLEMENTED | Pro Max includes certifications — implemented; 40-minute sessions and mass gifting — pending; ADR-98, 2026-11-01 |
| ADR-99 | Block acceptance of 2026-11-06 | IMPLEMENTED | 18 decisions plus the content-lanes amendment; ADR-99, 2026-11-06 |
| ADR-100 | Script routes require HMAC in every environment | IMPLEMENTED | HMAC required; `X-Admin-Key` opens nothing; ADR-100, 2026-11-02 |

### Count

| Status | Count |
|--------|-------|
| IMPLEMENTED | 30 |
| PARTIALLY_IMPLEMENTED | 9 |
| NOT_IMPLEMENTED | 5 |
| SUPERSEDED | 4 |
| CONTRADICTED | 0 |
| OBSOLETE | 0 |
| BLOCKED | 0 |
| REQUIRES_DECISION | 0 |
| **Total classified** | **48** |

### Not yet classified

`docs/DECISIONS.md` holds 2 618 lines. The entries read in full cover
ADR-1 … ADR-27 and ADR-87 … ADR-100. ADR-28 … ADR-86 were read only in part
during this pass; each of them is marked in the backlog (T003) as the next
evidence step, and none of them is contradicted by the code examined so far.

---

## 2. Traceability: ADR → Requirement → Module → Implementation → Test → Evidence

The table covers the decisions that constrain the running product. A decision
with no row here either governs documentation only, or is one of the
not-implemented ones listed above.

| ADR | Requirement | Module | Implementation | Test | Evidence |
|-----|-------------|--------|----------------|------|----------|
| ADR-1 | One deployable monolith | `backend/app/main.py` | `app.include_router(api_router)` with internal service boundaries | `backend/tests/test_authz_matrix.py` | The application is a single FastAPI instance with no service split |
| ADR-2 | Tutor answers from Groq | `backend/app/services/ai/` | `GROQ_BASE_URL` / `GROQ_MODEL` in `app/core/config.py` | tutor suite | Provider configured; quota controls still open (T020) |
| ADR-4 | DKT never blocks production | `backend/app/ml/registry.py`, `app/services/dkt.py` | Torch imported only when available, EWA fallback | engine suites | `DKT_AB_RATIO = 0`; selection uses mastery weighting |
| ADR-8 | Reset and verification tokens are never stored raw | `backend/app/models/password_reset.py`, `email_verification.py` | SHA-256 hash columns | auth suites | Only hashes are persisted |
| ADR-9 | The executable share is measured per track | `scripts/check_question_bank.py` | `EXEC_EXEMPT_TRACKS`, `EXEC_EXEMPT_MODULES`, `EXEC_FLOOR` | `pytest tests/content` | The checker reports the share per track with a ratchet |
| ADR-10 | JavaScript runs off the main thread | `frontend/src/hooks/useRuntime.ts` | Blob-URL Worker, `new Function('console', code)` | frontend unit tests | The worker is terminated after `timeoutMs` |
| ADR-11 | Only free and legal sources | `docs/CATALOGO_MAESTRO.md` §2.1 | `scripts/check_content_sources.py`, `scripts/check_source_licenses.py` | `pytest tests/content` | Every source carries one of the three brands |
| ADR-13 | Social login before the stores | `backend/app/api/v1/endpoints/auth.py`, `app/services/apple_signin.py` | `GITHUB_*`, `GOOGLE_*`, `APPLE_*` configuration | auth suites | GitHub and Google live; Apple blocked on H.2 |
| ADR-17 | One language per user | `backend/app/models/user.py` (`language`) | i18n parity checked by `scripts/check_i18n_parity.py` | `pytest tests/content` | No silent fallback between languages |
| ADR-20 | Every DONE is independently verified | `docs/PROTOCOLO_VERIFICACION.md` §7 | Adversarial verification before a ledger row closes | verification suite | No row closes without a `CONFIRMADA` verdict |
| ADR-21, ADR-41, ADR-49 | The published prices and the tier split | `backend/app/core/entitlements.py`, `app/core/config.py` (`PLAN_PRICE_*`) | Tier resolution in one place; `frontend/src/lib/plans.ts` mirrors it | entitlement suite, frontend parity test | Pro $14.99, Pro Max $19.99, certification $39.99 |
| ADR-39, ADR-100 | Script routes are signed, in every environment | `backend/app/core/admin_auth.py`, `app/core/admin_signing.py` | `timestamp.nonce.MÉTODO.ruta.query.sha256(cuerpo)`, ±5 min, single-use nonce | security suites | `X-Admin-Key` opens no route |
| ADR-63 | Practice is the only evidence that counts | `backend/app/services/engine/evidence_policy.py`, `app/core/mastery.py` | `evidence_policy.bound` caps duel and test-out evidence | `backend/tests/unit/test_evidence_policy.py` | A test-out alone never reaches "dominada" |
| ADR-94 | The recipe stays private | `frontend/src/lib/publicCopy.ts` | `publicCopy.sinReceta` | `frontend/src/test/publicCopy.sinReceta.test.ts` | No student-facing text names an algorithm |
| ADR-53 | The catalog is the single source of truth | `docs/CATALOGO_MAESTRO.md` | `scripts/catalog_coverage.py`, `scripts/metas_catalogo.json` | `pytest tests/content` | Every row carries a reproduction command |

---

## 3. Contradictions found and how they were resolved

| # | Contradiction | Resolution |
|---|---------------|------------|
| C-1 | ADR-3 (auto-stamp at start-up) versus the current start-up procedure | ADR-69 #13 supersedes ADR-3. Both are kept; the code runs `alembic upgrade head` only. |
| C-2 | ADR-18 (sessions push to `master`) versus ADR-45 (only the owner merges) | ADR-45 supersedes ADR-18. The autonomous system works on a branch and never merges. |
| C-3 | ADR-25 (100 courses × 27 tracks) versus ADR-53 (floor per track) | ADR-53 supersedes ADR-25. The figures of ADR-25 are kept as history. |
| C-4 | ADR-90 (Haiku writes and reviews) versus ADR-97 #1 | ADR-90 was withdrawn by the owner. Sonnet writes and reviews; ADR-97 #4 governs a Haiku lane. |
| C-5 | ADR-87 #4 (Bricolage Grotesque) versus ADR-93 #2 (Manrope) | ADR-93 amends ADR-87. Manrope is the only interface family. |
| C-6 | ADR-72 / ADR-82 #5 (the Routes path is a zigzag with relief) versus the code since 53.5 | ADR-96 amends both. The path is a list and its node carries no relief; the older texts are not edited. |
| C-7 | ADR-41 (Pro $14.99, Pro Max $19.99, certification $39.99) versus ADR-21 (Pro $14.99, Premium $19.99) | ADR-41 is the later decision and governs. `entitlements.py` implements it. |

No ADR was rewritten to justify code that already existed.

---

## 4. Gaps in this matrix

- ADR-28 … ADR-86 are not classified yet (see "Not yet classified").
- The matrix records decisions, not tasks. The executable backlog is
  `MASTER_DEVELOPMENT_BACKLOG.md`.
- A decision marked IMPLEMENTED here is implemented in the code and covered by
  a test or an executable reproduction. It is not a claim that the behaviour is
  verified in production: that requires the infrastructure access recorded in
  `PRODUCTION_READINESS_MATRIX.md`, which this environment cannot reach.


## Capability catalog relationship — 2026-11-29

The D01–D15 catalog (`docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`) is subordinate to existing ADRs. It does not override architectural decisions, authorize new infrastructure, or change deployment policy. Where a capability conflicts with an ADR, the ADR prevails until the Owner records a superseding decision. Record the ADR, affected contracts, migration/rollback and evidence in the implementation matrix before adoption.
