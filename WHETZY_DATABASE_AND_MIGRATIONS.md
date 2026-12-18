> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Base de datos y migraciones

## 1. Estado (Verificado)

- Motor: PostgreSQL; ORM SQLAlchemy 2.0 async. Los modelos se importan en `backend/app/models/__init__.py`.
- **Corte histórico de este documento:** 76 migraciones lineales hasta `20261101_llm_calls` (comprobado sobre `7b145b8f`). Ese recuento no describe la rama de trabajo actual.
- **Rama #489 (actualización 2026-11-29):** inventario documental de 92 revisiones. La cadena reciente llega a `20261130_job_claim_token`, después de `20261130_admin_action_log_context`; añade `jobs.claim_token UUID NULL` para ownership de claims. El test estático del grafo espera esta punta; no se ha ejecutado. `alembic heads`, upgrade/downgrade/re-upgrade, `alembic_version` de PostgreSQL y estado desplegado siguen sin validarse.
- Regla del proyecto: nunca `create_all` en producción; toda migración con `alembic revision`. `init_db()` solo en `development` (`backend/app/main.py:41-42`).
- Credenciales de la base local de desarrollo: ver `CLAUDE.md` (no se repiten aquí).
- Ramas con migraciones pendientes de integrar (todas **sin ejecutar en producción**):

| Rama / PR | Migraciones | Encadena sobre |
|---|---|---|
| Rescate selectivo #408 (PR cerrada sin merge) | `20261129_cert_price_numeric`, `20261129_credit_ledger_lot_idx` | `20261128_glossary_skill_id` (rama #489) |
| Rescate selectivo #409 (PR cerrada sin merge) | `20261129_cert_purchase_revoked` | `20261129_credit_ledger_lot_idx` (apilada sobre el rescate #408) |

Otras ramas no añaden migraciones (H7, H8–H10, `admin-hmac`, `hoy-estado`, `salida-tiendas` no tocan el esquema).

## 2. Diagramas entidad-relación (derivados de las claves foráneas de `Base.metadata`)

Generado por script (**Verificado**): tablas con su número de columnas y relaciones por FK, agrupadas por dominio.

### Cuentas, sesiones y seguridad

```mermaid
erDiagram
    users ||--o{ user_sessions : "user_id"
    users ||--o{ admin_action_log : "actor_id"
    users ||--o{ admin_action_log : "target_user_id"
    users ||--o{ audit_log : "user_id"
    users ||--o{ gdpr_requests : "user_id"
    users ||--o{ device_fingerprints : "user_id"
    users ||--o{ refresh_tokens : "user_id"
    users ||--o{ password_reset_tokens : "user_id"
    users ||--o{ user_2fa : "user_id"
    users ||--o{ oauth_accounts : "user_id"
    users ||--o{ email_verification_tokens : "user_id"
    users ||--o{ user_reports : "reporter_id"
    users ||--o{ user_reports : "reported_id"
    users ||--o{ user_reports : "resolved_by_id"
    users ||--o{ user_blocks : "blocker_id"
    users ||--o{ user_blocks : "blocked_id"
```

### Contenido y aprendizaje

```mermaid
erDiagram
    tracks ||--o{ modules : "track_id"
    skills ||--o{ questions : "skill_id"
    skills ||--o{ user_skill_states : "skill_id"
    tracks ||--o{ mock_exam_attempts : "track_id"
    modules ||--o{ mock_exam_attempts : "module_id"
    questions ||--o{ question_reports : "question_id"
    tracks ||--o{ glossary_terms : "track_id"
    study_sessions ||--o{ responses : "session_id"
    questions ||--o{ responses : "question_id"
    tracks ||--o{ certificates : "track_id"
    mock_exam_attempts ||--o{ certificates : "attempt_id"
    tracks ||--o{ domains : "track_id"
    modules ||--o{ skills : "module_id"
    domains ||--o{ skills : "domain_id"
    skills ||--o{ lessons : "skill_id"
```

### Economía, pagos y marketplace

```mermaid
erDiagram
    users ||--o{ credit_expense_caps : "user_id"
    users ||--o{ promo_code_redemptions : "user_id"
    promo_codes ||--o{ promo_code_redemptions : "promo_code_id"
    credit_ledger ||--o{ promo_code_redemptions : "credit_ledger_id"
    tracks ||--o{ users : "target_track_id"
    tracks ||--o{ users : "target_certification_id"
    instructor_courses ||--o{ instructor_enrollments : "course_id"
    users ||--o{ instructor_enrollments : "user_id"
    users ||--o{ credit_ledger : "user_id"
    credit_ledger ||--o{ credit_ledger : "lot_id"
    users ||--o{ referral_codes : "user_id"
    users ||--o{ instructors : "user_id"
    instructors ||--o{ instructor_courses : "instructor_id"
    users ||--o{ referrals : "referrer_id"
    users ||--o{ referrals : "referred_id"
    instructors ||--o{ instructor_payouts : "instructor_id"
    users ||--o{ fraud_review_queue : "referrer_id"
    users ||--o{ tutor_usage : "user_id"
    users ||--o{ certification_purchases : "user_id"
    tracks ||--o{ certification_purchases : "track_id"
```

### Comunidad y gamificación

```mermaid
erDiagram
    users ||--o{ user_missions : "user_id"
    missions ||--o{ user_missions : "mission_id"
    bootcamps ||--o{ bootcamp_enrollments : "bootcamp_id"
    users ||--o{ bootcamp_enrollments : "user_id"
    users ||--o{ duels : "challenger_id"
    users ||--o{ duels : "opponent_id"
    users ||--o{ duels : "winner_id"
    users ||--o{ league_entries : "user_id"
    leagues ||--o{ league_entries : "league_id"
    projects ||--o{ project_steps : "project_id"
    bootcamps ||--o{ bootcamp_weeks : "bootcamp_id"
    users ||--o{ user_badges : "user_id"
    badges ||--o{ user_badges : "badge_id"
    projects ||--o{ project_submissions : "project_id"
    users ||--o{ project_submissions : "user_id"
```

## 3. Tablas (74) — columnas y dependencias

| Tabla | Nº columnas | Depende de |
|---|---|---|
| `admin_action_log` | 8 | users |
| `analytics_events` | 5 | users |
| `audit_log` | 9 | users |
| `badges` | 8 |  |
| `bootcamp_enrollments` | 6 | bootcamps, users |
| `bootcamp_weeks` | 6 | bootcamps |
| `bootcamps` | 12 |  |
| `campaign_clicks` | 7 | campaigns, users |
| `campaigns` | 12 |  |
| `certificates` | 9 | mock_exam_attempts, tracks, users |
| `certification_purchases` | 7 | tracks, users |
| `credit_expense_caps` | 9 | users |
| `credit_ledger` | 10 | credit_ledger, users |
| `device_fingerprints` | 5 | users |
| `domains` | 6 | tracks |
| `duels` | 13 | users |
| `email_verification_tokens` | 6 | users |
| `experiment_assignments` | 5 | experiments, users |
| `experiments` | 10 |  |
| `fraud_review_queue` | 7 | users |
| `gdpr_requests` | 7 | users |
| `glossary_terms` | 8 | tracks |
| `instructor_courses` | 12 | instructors |
| `instructor_enrollments` | 6 | instructor_courses, users |
| `instructor_payouts` | 9 | instructors |
| `instructors` | 11 | users |
| `jobs` | 10 | users |
| `league_entries` | 6 | leagues, users |
| `leagues` | 4 |  |
| `lesson_completions` | 3 | users |
| `lesson_views` | 3 | users |
| `lessons` | 11 | skills |
| `llm_calls` | 14 |  |
| `login_attempts` | 5 |  |
| `mastery_reports` | 6 | users |
| `missions` | 6 |  |
| `mock_exam_attempts` | 13 | modules, tracks, users |
| `modules` | 9 | tracks |
| `newsletter_subscribers` | 8 |  |
| `oauth_accounts` | 5 | users |
| `oauth_states` | 6 |  |
| `paddle_events` | 5 |  |
| `paddle_subscriptions` | 11 | users |
| `password_reset_tokens` | 6 | users |
| `payment_rail_config` | 14 |  |
| `payment_webhooks` | 8 |  |
| `project_steps` | 10 | projects |
| `project_submissions` | 9 | projects, users |
| `projects` | 13 |  |
| `promo_code_redemptions` | 5 | credit_ledger, promo_codes, users |
| `promo_codes` | 12 |  |
| `push_subscriptions` | 6 | users |
| `question_reports` | 6 | questions, users |
| `questions` | 24 | skills |
| `referral_codes` | 4 | users |
| `referrals` | 7 | users |
| `refresh_tokens` | 7 | users |
| `responses` | 17 | questions, study_sessions |
| `skills` | 6 | domains, modules |
| `stripe_customers` | 4 | users |
| `study_sessions` | 15 | users |
| `tracks` | 17 |  |
| `tutor_usage` | 4 | users |
| `user_2fa` | 7 | users |
| `user_badges` | 4 | badges, users |
| `user_blocks` | 4 | users |
| `user_missions` | 6 | missions, users |
| `user_reports` | 8 | users |
| `user_sessions` | 9 | users |
| `user_skill_states` | 13 | skills, users |
| `users` | 50 | tracks |

## 4. Lista de migraciones (orden de la cadena)

| # | Revisión | Qué hace |
|---|---|---|
| 1 | `a1b2c3d4e5f6` | initial_schema |
| 2 | `b2c3d4e5f6a7` | add_duels |
| 3 | `c3d4e5f6a7b8` | add_password_reset_tokens |
| 4 | `d4e5f6a7b8c9` | add_email_verification |
| 5 | `e5f6a7b8c9d0` | performance_indices |
| 6 | `f6a7b8c9d0e1` | Add question_reports table for defective-question reporting (P.6). |
| 7 | `g7h8i9j0k1l2` | ASVS L2 security hardening: jwt_version on users table. |
| 8 | `h8i9j0k1l2m3` | Content versioning: track which version of a question was answered. |
| 9 | `i9j0k1l2m3n4` | Analytics event log (5.4). |
| 10 | `j0k1l2m3n4o5` | Stripe subscription columns on users (7.2). |
| 11 | `k1l2m3n4o5p6` | Web Push subscription table (3.3). |
| 12 | `l2m3n4o5p6q7` | Streak reminder preferences on users (P.13). |
| 13 | `m3n4o5p6q7r8` | Certification track data model (10.1): domains, exam weights, simulacro blueprint. |
| 14 | `n4o5p6q7r8s9` | Timed certification mock exam attempts (10.3). |
| 15 | `o5p6q7r8s9t0` | Explicit "I don't know" as a first-class observation. |
| 16 | `p6q7r8s9t0u1` | Add lessons table. |
| 17 | `q7r8s9t0u1v2` | Add code_es/code_en to questions for sql_exec type. |
| 18 | `r8s9t0u1v2w3` | Track final exams, module test-out and certificates (17.2). |
| 19 | `s9t0u1v2w3x4` | Add level column to modules (17.4 — cursos por niveles). |
| 20 | `t0u1v2w3x4y5` | 19.1 — oauth_states + oauth_accounts + nullable hashed_password |
| 21 | `u1v2w3x4y5z6` | 22.1 — Admin panel: campo `role` y tabla `gdpr_requests`. |
| 22 | `w3x4y5z6a7b8` | 23.1 — Auth hardening security tables: login_attempts, refresh_tokens, user_sessions, user_2fa, audit_log |
| 23 | `x5y6z7a8b9c0` | Add background jobs table (Series 22.6). |
| 24 | `t9u0v1w2x3y4` | Add campaign tracking tables (Serie 26 — Distribución Masiva ES). |
| 25 | `u2v3w4x5y6z7` | Add instructor marketplace tables (Serie 28 - Marketplace + Payouts). |
| 26 | `v0w1x2y3z4a5` | Economia: ledger de creditos por lotes, referidos y codigos promocionales. |
| 27 | `a9b0c1d2e3f4` | Add experiments table for A/B testing. |
| 28 | `b1c2d3e4f5a6` | Guardar el alcance (track/skill) de una sesión de estudio. |
| 29 | `20260922_setup_admin` | Add is_admin column. |
| 30 | `20260924_owner_role` | Corregir la cuenta que creaba la version antigua de 20260922_setup_admin. |
| 31 | `20260924_onboarding_profile` | Respuestas de segmento del onboarding en el usuario (34.11). |
| 32 | `20260925_leagues_opt_out` | Ligas opcionales: el usuario puede salir de la clasificación (35.4). |
| 33 | `20260925_tutor_cert` | Cupo del tutor y compra de certificación (38.6 y 38.7, ADR-49). |
| 34 | `20260925_event_id` | Add event_id to responses for offline queue idempotency (33.2). |
| 35 | `20260925_age_gate` | Add age_confirmed to users for age gate (19.11). |
| 36 | `20260925_response_snap` | Add per-response calibration snapshots to responses (32.0). |
| 37 | `20260926_ref_credit` | Add credited_at column to referrals table (29.3). |
| 38 | `20260926_antifraud` | Add anti-fraud tables (29.5). |
| 39 | `20260926_bootcamps` | Add bootcamp tables (19.4). |
| 40 | `20260926_projects` | Add project tables (18.8 / 19.6). |
| 41 | `20260926_privacy_ccpa` | Add ccpa_opt_out column to users table (21.3). |
| 42 | `20260926_eu_withdrawal` | Add eu_withdrawal_waiver_at to users (21.4). |
| 43 | `20260927_lesson_views` | Lecciones abiertas por usuario y día para el cupo del plan Free (39.4, ADR-50a). |
| 44 | `20260927_lesson_completions` | Lecciones vistas alguna vez, para exigirlas antes del quiz (32.4). |
| 45 | `20260927_iap_provider` | subscription_provider on users (17.14): which rail last wrote the entitlement. |
| 46 | `20260930_question_pool` | pool on questions (37.18): reserved mock-exam bank, separate from practice. |
| 47 | `20261001_paddle_subscription_id` | paddle_subscription_id on users: Paddle Billing web subscriptions (H.29). |
| 48 | `20261001_granted_tier` | granted_tier on users: plan time won through the referral ladder (ADR-35, 29.3). |
| 49 | `20261002_email_preferences` | email preferences on users: marketing opt-out and renewal reminder bookkeeping. |
| 50 | `20261002_credit_expiry_warned` | users.credit_expiry_warned_for: one expiry warning per date (ECONOMIA §2.4). |
| 51 | `20261002_mastery_reports` | mastery_reports: the mastery report bought with credits (ECONOMIA §2.3). |
| 52 | `20261002_user_moderation` | user_reports, user_blocks: moderación mínima de UGC (19.11, App Store 1.2/1.2.1). |
| 53 | `20261002_newsletter_subscribers` | newsletter_subscribers: alta pública con doble opt-in vía Resend (26.10, H.30). |
| 54 | `20261004_tracks_is_active` | tracks.is_active: retirar un track sin borrarlo (S.12). |
| 55 | `20261004_current_question_id` | study_sessions.current_question_id: solo se puede responder la pregunta |
| 56 | `20261010_oauth_pkce` | oauth_states.code_verifier: PKCE para el login social (S.14, plan de la |
| 57 | `20261010_tutor_tokens` | tutor_usage.tokens_used: cupo por tokens del tutor, aparte del conteo de |
| 58 | `20261012_paddle_events` | paddle_events: deduplicación y orden de los webhooks de Paddle (D-10). |
| 59 | `20261012_question_elo_updates` | questions.elo_updates: cuántas respuestas reales movieron el Elo del ítem. |
| 60 | `20261012_user_beta_fields` | users: ruta elegida y origen del alta (D-20 y D-23 del dueño, 2026-10-12). |
| 61 | `20261017_onboarding_completed` | users: `onboarding_completed_at` y `target_certification_id` (43.3, ADR-65 D2). |
| 62 | `20261017_lesson_backfill` | lesson_completions: relleno con lo ya practicado (43.5, ADR-65 D7). |
| 63 | `20261017_project_progress` | project_submissions: código por paso y «verificado» (43.6, ADR-65 D8). |
| 64 | `20261017_lesson_code_runtime` | lessons.code_runtime: en qué runtime se prueba el ejemplo (43.7, ADR-65 D9). |
| 65 | `20261019_question_interactive` | questions.interactive: la especificación de una pregunta `interactive` (40.1). |
| 66 | `20261020_admin_action_log` | admin_action_log: el registro de administración del back-office (44.1). |
| 67 | `20261022_evidence_por_fuente` | user_skill_states.practice_attempts: la evidencia que cuenta para la puerta (42.9). |
| 68 | `20261022_duelo_reloj` | duels.opponent_started_at: el reloj del servidor para el desempate (42.4, H.52). |
| 69 | `20261022_track_blueprint` | tracks: código del examen, guía, URL de la guía y huella del blueprint (42.12). |
| 70 | `20261022_perfil_publico` | users.public_profile_opt_in: el perfil público es privado por defecto (24.8). |
| 71 | `20261026_quiz_scope` | study_sessions.module_id / domain_id: el alcance de «Practicar» viaja con la sesión. |
| 72 | `20261026_report_resolved` | user_reports.resolved_at / resolved_by_id: los reportes tienen estado (App Store 1.2). |
| 73 | `20261027_project_sub_unique` | project_submissions: una fila por alumno y proyecto (índice único). |
| 74 | `20261028_response_selection` | responses.selection_policy y fsrs_r_before; study_sessions.current_selection (51.5). |
| 75 | `20261101_whetzy2036_base` | Base WHETZY 2036 (P0 + P1): ciclo de vida de la cuenta y cuentas internas. |
| 76 | `20261101_llm_calls` | llm_calls: el registro de las llamadas a un LLM (54.1, ADR-95). |
| 77 | `20261106_refresh_rotation` | user_sessions: cadena de refresh token y rotación por sesión (S-3). |
| 78 | `20261113_questions_is_active` | questions.is_active: retirar preguntas sin borrar su historial de intentos/respuestas. |
| 79 | `20261116_skill_bkt_params` | skill_bkt_params: parámetros BKT persistidos por skill (BUILD-08, G1). |
| 80 | `20261128_shared_controls` | admin_request_nonces, llm_daily_budgets y shared_rate_limit_buckets: controles compartidos en PostgreSQL. |
| 81 | `20261128_glossary_skill_id` | glossary_terms.skill_id: relación opcional del término con una skill. |
| 82 | `20261129_cert_price_numeric` | certification_purchases.price_usd: conversión protegida a Numeric(10,2). |
| 83 | `20261129_credit_ledger_lot_idx` | Índice parcial concurrente sobre credit_ledger.lot_id no nulo. |
| 84 | `20261129_cert_purchase_revoked` | certification_purchases.revoked_at y unique parcial para conservar compras reembolsadas. |
| 85 | `20261130_exam_question_snapshots` | mock_exam_attempts.question_snapshots: captura inmutable de los cuatro flujos de examen cronometrado. |
| 86 | `20261130_session_delivery_snapshots` | study_sessions.current_question_snapshot; responses.question_snapshot/result_snapshot; FK responses.question_id pasa a RESTRICT. |
| 87 | `20261130_engine_transition_snapshots` | responses.engine_transition_snapshot para reconstrucción BKT/Elo/FSRS. |
| 88 | `20261130_test_out_engine_ledger` | mock_exam_attempts.engine_transition_ledger, privado y separado del informe del alumno. |
| 89 | `20261130_bkt_parameter_provenance` | Versionado y procedencia verificable de parámetros BKT. |
| 90 | `20261130_learning_assistance_events` | Evidencia server-confirmed de tutor/hint/solution y cobertura de sesión. |
| 91 | `20261130_admin_action_log_context` | admin_action_log.result y request_id, con minimización y downgrade protector. |
| 92 | `20261130_job_claim_token` | jobs.claim_token UUID nullable; ownership por worker y downgrade bloqueado con tokens presentes. |

## 5. Hallazgos de base de datos

| ID | Hallazgo | Evidencia | Estado |
|---|---|---|---|
| D-1 | **Deriva modelo/BD**: `alembic check` sobre una BD migrada muestra tablas de pago sin migración (`payment_rail_config`, `payment_webhooks`, `paddle_subscriptions`, `stripe_customers`) y FK con `ON DELETE CASCADE` reales que los modelos no declaran (`credit_ledger.user_id`, `referrals`, `referral_codes`, `promo_code_redemptions`, `credit_expense_caps`) | Salida de `alembic check` en la rama #408 (documentada en el cuerpo del PR) | **Verificado** que existe la deriva; **no verificado** su causa (¿tablas creadas por `create_all` en algún momento?) ni su efecto en producción |
| D-2 | `models/*` declara 70 `ondelete`, mientras 19 ficheros de migración contienen `CASCADE`: no hay una sola política coherente de borrado en cascada; el borrado de cuentas **no** depende de la cascada sino de `_OWNED_TABLES`/`_KEPT_TABLES` en `services/account_deletion.py:51-99` | Conteo con `grep` en esta misión; lectura de `account_deletion.py` por el agente de seguridad | **Verificado** (conteos); la interacción con la BD real, **no verificado** |
| D-3 | `certification_purchases.price_usd` era `Float` | `models/exam.py` en `master` | Rescatado en #489: modelo `Numeric(10,2)`, conversión `Decimal` y migración de protección de datos históricos; **ejecución y pruebas pendientes** |
| D-4 | `credit_ledger.lot_id` sin índice | Migraciones de `master` | Rescatado en #489; índice parcial `CREATE INDEX CONCURRENTLY` añadido, **pendiente de ejecución PostgreSQL y validación de volumen** |
| D-5 | Reembolso borraba la fila de compra de certificación | `services/certification.py` en `master` | Rescatado en #489: `revoked_at`, índice único parcial de compras vigentes, idempotencia por transaction ID y downgrade no destructivo; **implementado en rama, ejecución de migración y pruebas pendientes** |
| D-6 | Dos columnas `DateTime` sin zona horaria: `billing_cycle_start/end` en `models/payment.py:96-97` (modelo heredado); 100 columnas con `DateTime(timezone=True)` en el resto | `grep` en esta misión | **Verificado**; impacto bajo si ese modelo no se usa (ver duplicación) |
| D-7 | 5 usos de `datetime.utcnow()` (naive): `services/engine/fsrs.py:152,212` y `services/job_worker.py:73,94,99` | `grep` | **Verificado**; riesgo de comparar naive con aware en FSRS/jobs; no se probó un fallo concreto |
| D-8 | `backend/backup.sql` y `backend/backup_local.sql` están **versionados** y vacíos (0 bytes) | `git ls-files`, `ls -la` | **Verificado**; sin datos expuestos, pero invitan a volcar datos reales al repo |
| D-9 | Restauración: `scripts/db_restore.sh` usa `pg_restore … \|\| true`; una sola fila de prueba de restauración (2026-09-26) en `docs/restore_log.md` | Informe de infraestructura | **Parcialmente verificado**; no hay programación de backups en el repo; los backups de Railway **no están verificados** |

## 6. Cómo añadir una migración sin romper la cadena

1. `cd backend && alembic revision -m "..."` (nunca editar la cabeza a mano).
2. El hook `pre-push` exige que la rama contenga `origin/master` si toca migraciones (`.githooks/pre-push:168-176`).
3. Actualizar cabeza y recuento en `CLAUDE.md`, `docs/AUTONOMOUS_STATE.md` y `docs/RUNBOOK.md` (lo comprueba `scripts/check_docs.py`).
4. Probar subida/bajada en una base desechable (patrón usado en #408/#409).


## Actualización 2026-11-29 — rescate de #408/#409 en #489

Las dos PRs se cerraron sin merge por una limpieza administrativa, no porque sus mejoras estuvieran ya en master. Sus cambios se portaron selectivamente a la rama limpia #489 y las tres migraciones se reencadenaron después de `20261128_glossary_skill_id`. La secuencia de la rama llega a `20261129_cert_purchase_revoked` (84 archivos de migración), pero aún no se ha ejecutado. La verificación de una sola cabeza, upgrade/downgrade, precisión sobre datos históricos y reembolso real queda pendiente de la fase final.


## Capability data governance — 2026-11-29

Before adding storage for any D01–D15 capability, consult `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` and classify the data: purpose, sensitivity, source, owner, retention, export, deletion, access policy, indexes, migration and rollback. New learning/analytics/AI events must be incorporated into export/delete/retention tests. Prefer existing PostgreSQL structures until a measured need justifies a new store. Do not persist inferred cognitive attributes without an explicit data contract and privacy review.


## Actualización 2026-11-30 — snapshots de aprendizaje y exámenes

Se añadieron dos migraciones después del último eslabón reciente inspeccionado: 20261130_exam_question_snapshots y 20261130_session_delivery_snapshots. El inventario de la rama pasa a 86 ficheros. La punta de cadena añadida es 20261130_session_delivery_snapshots, pero no se declara HEAD único: falta recorrer el grafo completo y verificar alembic_version en PostgreSQL. Las migraciones no se han ejecutado. La segunda migración cambia responses.question_id de ON DELETE CASCADE a RESTRICT; la política de contenido sigue siendo retirar lógicamente, no borrar preguntas con respuestas.


## Actualización 2026-11-30 — snapshots de transiciones adaptativas

Se añade `responses.engine_transition_snapshot` JSON nullable mediante `20261130_engine_transition_snapshots`, encadenada a `20261130_session_delivery_snapshots`. El inventario pasa a 87 ficheros en la rama; la revisión añadida es la punta reciente observada, no una declaración de HEAD único. La migración no se ha aplicado. El downgrade rechaza eliminar snapshots existentes. La columna se incluye automáticamente en exportación por el mapeo ORM de Response y se elimina junto con Response durante la purga de cuenta; la regresión explícita de exportación/purga se incorporó en esta oleada.


## Snapshot actual de la PR #489 — 2026-11-29

**Corte histórico anterior a `20261130_job_claim_token`:** el inventario entonces contenía 91 entradas y terminaba en `20261130_admin_action_log_context`. Ese párrafo es una fotografía del corte previo, no el inventario actual. La rama #489 incorpora ahora la revisión 92 `20261130_job_claim_token`; el head fuente esperado es esa revisión, y el test del grafo/ScriptDirectory se actualizó, pero no se ha ejecutado. Ninguna de estas cifras acredita una base de datos ni el `alembic_version` desplegado. No ejecutar la cadena contra producción desde esta PR.


## Continuidad 2026-11-29 — ownership de jobs

La rama #489 extiende la cadena Alembic con `20261130_job_claim_token` (parent `20261130_admin_action_log_context`). Añade `jobs.claim_token UUID NULL`; los workers nuevos lo asignan al reclamar y lo comparan al liberar o finalizar un trabajo. El downgrade se niega a quitar la columna mientras exista cualquier token no nulo. La cabeza de código de la PR pasa a `20261130_job_claim_token`; esto no acredita el estado de ninguna base desplegada ni una migración ejecutada.
