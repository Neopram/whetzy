# QA-21-003 — Rollback and recovery drill contract

**Status:** designed; rehearsal NOT RUN.  
**Environment:** isolated staging only after a separate, explicit Owner approval.  
**Release state:** no merge, deploy, production migration or production restore is authorized by this document.

## Purpose

Rehearse recovery from a release that fails after application code or a database migration has been applied. The objective is to prove that the team can identify the last safe application/database state, preserve data, restore a disposable copy, and choose a safe recovery path without assuming that every migration can be reversed.

## Non-negotiable safety conditions

- Never use `alembic downgrade -1` as a generic production rollback. Inspect the exact revision and its downgrade implementation, including evidence-preserving guards.
- Never restore over the active production database during this drill. Any restore target must be an isolated, newly created database with a different name from the source.
- Production credentials, production data and payment/provider services are out of scope. Use synthetic data or an Owner-approved sanitized snapshot.
- A staging drill requires a disposable database, a pre-drill backup with SHA-256 sidecar, isolated credentials, outbound side effects disabled, and a documented cleanup owner.
- Stop before any step that can modify production, change DNS/traffic, deploy code, or migrate a shared database.
- Any ambiguity about recovery-point objective (RPO), recovery-time objective (RTO), permissible data loss, or migration reversibility is a decision gate, not a value the operator may invent.

## Inputs to freeze before the drill

| Evidence | Required value |
|---|---|
| Application candidate | Full source commit SHA and deployment artifact digest |
| Last known-good application | Full source SHA and deployment/release ID |
| Database state | PostgreSQL version, database identifier, current Alembic revision |
| Migration | Exact from/to revisions, source diff, downgrade guard and data-transform description |
| Backup | Backup file path, byte size, SHA-256 sidecar, creation time and source revision |
| Data protection | Confirmation that no real PII/secrets are copied into the synthetic fixture |
| Decision authority | Named Owner/operator approval for this specific isolated staging rehearsal |

Do not begin until every input is present and the target environment is proven disposable.

## Scenario matrix

| Scenario | Expected decision | Evidence to capture |
|---|---|---|
| Application-only release fails; database unchanged | Roll back application only if the previous version is schema-compatible | Old/new SHA, deployment ID, readiness and workflow results |
| Additive migration applied; old application remains compatible | Prefer application rollback while retaining the additive schema; do not downgrade merely for symmetry | Revision pair, compatibility evidence and post-rollback workflow checks |
| Migration changes or removes data, or downgrade is guarded | Preserve current database; test isolated restore and plan a forward fix/reconciliation | Backup checksum, isolated target revision, row checksums and migration-specific invariants |
| Migration outcome unknown or partially applied | Halt the drill; freeze writes only under the Owner-approved incident plan; preserve all evidence | Alembic version table, logs, transaction status and explicit decision |
| Restore archive/checksum is invalid | Reject before restore; preserve the target unchanged | Expected/actual SHA, command status and target object count |

## Rehearsal procedure — isolated staging only

1. Record the frozen inputs above. Capture the source database revision and a baseline of row counts plus migration-specific business invariants for the affected tables.
2. Create a pre-drill custom-format backup using `scripts/db_backup.sh`; verify its `.sha256` sidecar independently and store both artifacts outside Git.
3. Capture the source application's readiness and a small set of non-mutating baseline API responses. Confirm that email, billing, webhooks, payouts, notifications and other external side effects are disabled or redirected to synthetic sinks.
4. Deploy the candidate only to the isolated staging service and apply only its explicitly approved staging migration. Record the exact deployment ID and before/after Alembic revisions.
5. Introduce the declared failure condition (for example, failed readiness or an application startup fault) using a reversible staging-only control. Do not invent a failure that changes production state.
6. Determine whether the previous application version is compatible with the new schema. If compatible, rehearse application-only rollback. If not, do not roll back blindly; move to an isolated database restore or forward-fix decision.
7. For restore rehearsal, create a new empty isolated database with a name different from the source and restore into that target using `scripts/db_restore.sh <backup> <target_db>`. Confirm that checksum verification ran and restore used a single transaction.
8. Compare all core tables and scenario-specific invariants. Row counts alone are insufficient for tables where identity, ordering, ownership, entitlements, audit trails, completion status or financial totals matter.
9. Verify health/readiness and the agreed application workflows against the isolated target. Record any differences and keep the original source database untouched.
10. Have the Owner/operator review the evidence, decide whether the proposed recovery path is acceptable, and explicitly authorize cleanup of the disposable environment.
11. Preserve the drill artifacts and evidence bundle. Record cleanup results; never append a successful row to `docs/restore_log.md` unless the corresponding exact-SHA drill actually ran and passed.

## Acceptance criteria

- The drill is executed only against a documented, disposable isolated-staging environment.
- The exact candidate SHA, last-good SHA, deployment IDs and database revisions are recorded.
- The backup checksum is verified before restore, and a checksum mismatch is rejected without querying or modifying the target.
- Restore refuses a target equal to the source database or one containing user relations, functions, types or non-default schemas.
- A failed restore exits non-zero and leaves no partial user schema because restore is transactional.
- The selected recovery path preserves the last known source state and records why application rollback, isolated restore or forward-fix was selected.
- Core row counts and migration-specific business invariants are compared; unknown differences are not waived.
- Readiness and scenario workflows succeed against the isolated recovery environment.
- A reviewer independent of the operator and the Owner provide explicit decisions. This document alone does not satisfy those gates.

## Evidence record template

| Field | Record |
|---|---|
| Drill date/time (UTC) | NOT RUN |
| Repository and exact candidate SHA | NOT RUN |
| Last-good SHA and deployment ID | NOT RUN |
| Isolated staging environment / DB ID | NOT RUN |
| PostgreSQL and Alembic revisions | NOT RUN |
| Backup and SHA-256 | NOT RUN |
| Failure scenario and recovery decision | NOT RUN |
| Row counts and business-invariant comparison | NOT RUN |
| Readiness / application workflows | NOT RUN |
| Cleanup result | NOT RUN |
| Independent reviewer | PENDING |
| Owner approval | PENDING |

**Current limitation:** no RPO/RTO targets have been supplied or approved for this drill. No backup/restore drill, staging rollback, migration rehearsal or test has been executed while this contract is being authored.
