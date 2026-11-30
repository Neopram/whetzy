# BUILD-08 Documentation Index

Every engineering artifact in the Whetzy repository, with owner, status, and reference.

## 1. Core Specification Documents

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| 01 | `BUILD_CANONICAL_SPECIFICATION.md` | VERIFIED | Autonomous Engineer | §1, §2 |
| 02 | `BUILD_BASELINE.md` | VERIFIED | Autonomous Engineer | §2 |
| 03 | `ADR_IMPLEMENTATION_MATRIX.md` | VERIFIED | Autonomous Engineer | §3 |
| 04 | `MASTER_DEVELOPMENT_BACKLOG.md` | VERIFIED | Autonomous Engineer | §20 |
| 05 | `DATABASE_INTEGRITY_REPORT.md` | VERIFIED | Autonomous Engineer | §5 |
| 06 | `ADAPTIVE_ENGINE_VERIFICATION.md` | READY | Autonomous Engineer | §6 |
| 07 | `EDUCATIONAL_CONTENT_COMPLETION_MATRIX.md` | READY | Autonomous Engineer | §7 |
| 08 | `FRONTEND_COMPLETION_MATRIX.md` | READY | Autonomous Engineer | §8 |
| 09 | `SECURITY_COMPLETION_REPORT.md` | READY | Autonomous Engineer | §9 |
| 10 | `MONETIZATION_COMPLETION_MATRIX.md` | READY | Autonomous Engineer | §10 |
| 11 | `AI_TUTOR_COMPLETION_REPORT.md` | READY | Autonomous Engineer | §11 |
| 12 | `API_CONTRACT_MATRIX.md` | READY | Autonomous Engineer | §12 |
| 13 | `PRODUCTION_READINESS_MATRIX.md` | READY | Autonomous Engineer | §13 |
| 14 | `PRIVACY_GDPR_COMPLETION_MATRIX.md` | READY | Autonomous Engineer | §14 |
| 15 | `PR_INTEGRATION_LEDGER.md` | READY | Autonomous Engineer | §15 |
| 16 | `BUILD_DOCUMENTATION_INDEX.md` | VERIFIED | Autonomous Engineer | §17 |
| 17 | `FINAL_BUILD_ACCEPTANCE_REPORT.md` | DISCOVERED | Autonomous Engineer | §22-24 |

## 2. Engine & Adaptive Learning

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| E1 | BKT parameter persistence report | IMPLEMENTED | Autonomous Engineer | G1 |
| E2 | Elo rating system with clamp | IMPLEMENTED | Autonomous Engineer | G5 |
| E3 | FSRS review scheduler | VERIFIED | — | §6.1 |
| E4 | Skill selection via mastery weighting | VERIFIED | — | §6 |
| E5 | Test-out evidence policy | VERIFIED | — | G4 |

## 3. Database & Migration

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| D1 | Migration graph coherence | VERIFIED | Autonomous Engineer | T013 |
| D2 | Model integrity audit | VERIFIED | Autonomous Engineer | §5 |
| D3 | Migration test suite | VERIFIED | Autonomous Engineer | §5.1 |

## 4. Business & Monetization

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| B1 | Entitlement system audit | IMPLEMENTED | Autonomous Engineer | G5, T015 |
| B2 | Payment provider verification | READY | Autonomous Engineer | T019 |
| B3 | Refund accounting logic | READY | Autonomous Engineer | §10.3 |

## 5. Security & Authentication

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| S1 | Security implementation audit | READY | Autonomous Engineer | §9 |
| S2 | Negative authorization tests | READY | Autonomous Engineer | §9.1 |
| S3 | HMAC and admin key protection | VERIFIED | — | §9.1 |

## 6. Content & Educational

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| C1 | Track catalog completion | READY | Autonomous Engineer | §7 |
| C2 | Question bank integrity | READY | Autonomous Engineer | §7.2 |
| C3 | Lesson and assessment coverage | READY | Autonomous Engineer | §7.1 |

## 6. Infrastructure & Operations

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| I1 | Production readiness matrix | READY | Autonomous Engineer | §13 |
| I2 | Health check endpoints | VERIFIED | — | §13 |
| I3 | Monitoring and metrics | VERIFIED | — | §13 |

## 7. Git & PR Integration

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| G1 | PR integration ledger | READY | Autonomous Engineer | §15 |
| G2 | Branch consolidation status | READY | Autonomous Engineer | T026 |
| G3 | PR #480 authorization | REQUIRES_HUMAN_DECISION | Owner | T030 |

## 8. Quality & Testing

| ID | Document | Status | Owner | Reference |
|----|----------|--------|-------|-----------|
| Q1 | Full regression run | IN_PROGRESS | Autonomous Engineer | §16 |
| Q2 | Coverage metrics | PARTIALLY_COMPLETE | Autonomous Engineer | §16.4 |
| Q3 | CI validation | VERIFIED | — | §16.3 |

## Usage

This index is the authoritative index for the BUILD-08 autonomous completion system. 
Every important engineering artifact must have an entry here with an owner, status, 
and reference. Update this document whenever a new artifact is created or a status 
changes. No document may be created without an entry in this index.

---
Generated from `docs/engineering/BUILD_DOCUMENTATION_INDEX.md` on 2026-11-16
as part of Pass 17 — Final Independent Audit.

## 2026-11-30 exact-HEAD continuation checkpoint

- [Whetzy exact-HEAD continuation audit](../WHETZY_EXACT_HEAD_CONTINUATION_AUDIT_2026-11-30.md) — live PR #489 pre-documentation code SHA `df05bb16aee820dcb4438683f67c6c0d06db2a3e`, exact-SHA CI queue state, same-origin JavaScript Worker storage-isolation contradiction, Track30 NO_GO and release-blocking evidence. This checkpoint is not a test pass or release approval.
- [Whetzy exact-HEAD continuation audit 02](../WHETZY_EXACT_HEAD_CONTINUATION_AUDIT_2026-11-30_02.md) — code SHA `5d583b9ebbb0cee090d10606aad35849e711f85d`, opaque-origin iframe/Worker sandbox review, frame watchdog and dynamic CSP hash E2E, seven updated Track30 lessons, exact-SHA CI queue state and continuing Track30 NO_GO. Not a browser-security certification or release approval.

## Product-wide capability scope

See [WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md](../WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md) for the D01–D15 scope, cross-wave mapping, candidate standards, risk controls and acceptance evidence. The catalog is not a BUILD acceptance report and must not be used to mark implementation complete.
