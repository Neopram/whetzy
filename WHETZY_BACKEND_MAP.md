> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Mapa del backend

Raíz: `backend/app/`. Convenciones: `api/v1/endpoints/*` (HTTP), `services/*` (reglas), `services/engine/*` (algoritmos), `models/*` (SQLAlchemy), `schemas/*` (Pydantic), `core/*` (config, seguridad, middleware), `ml/*` (DKT y calibración), `tests/` fuera de `app/`.

## 1. Cómo se monta una petición

Entrada `backend/app/main.py` → middlewares → `api_router` (`backend/app/api/v1/router.py`, un `include_router` por módulo con su prefijo). Las dependencias de autenticación y plan viven en `core/security.py` (`get_current_user`) y `core/entitlements.py` (`require_tier`). La **matriz de autorización** (`core/authz.py` + `tests/authz_matrix.json`, 192 rutas: 90 `user`, 60 `admin`, 42 `public`) clasifica cada ruta por sus dependencias y un test la compara con el JSON (**Verificado**: lo cuenta el agente de seguridad y el JSON existe en `backend/tests/authz_matrix.json`).

## 2. Módulos HTTP (ficheros, líneas y propósito)

| `backend/app/api/v1/endpoints/admin.py` | 1708 | Admin panel endpoints (23.4): 7 panels with language segmentation for metrics, security, content, ops, GDPR, revenue, economy. |
| `backend/app/api/v1/endpoints/admin_academic.py` | 33 | Academic Intelligence, lado lectura (Slice 5, `docs/COMMAND_CENTER.md`). |
| `backend/app/api/v1/endpoints/admin_moderation.py` | 138 | Bandeja de reportes entre usuarios (App Store 1.2: «timely responses to concerns»). |
| `backend/app/api/v1/endpoints/admin_studio.py` | 113 | Content Studio (Slices 2 y 3, `docs/COMMAND_CENTER.md` §6). |
| `backend/app/api/v1/endpoints/admin_users.py` | 345 | Back-office de soporte: buscar usuarios y abrir su ficha (44.1, `docs/PLAN_BACKOFFICE.md`). |
| `backend/app/api/v1/endpoints/analytics.py` | 161 | Analytics endpoints (5.4 / 5.5). |
| `backend/app/api/v1/endpoints/auth.py` | 748 | Authentication endpoints: register, login, refresh, current user, password reset. |
| `backend/app/api/v1/endpoints/auth_hardening.py` | 299 | Auth hardening endpoints: session management, 2FA setup, audit. |
| `backend/app/api/v1/endpoints/billing.py` | 207 | Billing endpoints: Stripe checkout + webhook + subscription status (7.2, 21.4). |
| `backend/app/api/v1/endpoints/bootcamp.py` | 92 | Bootcamp endpoints: structured multi-week learning paths (19.4). |
| `backend/app/api/v1/endpoints/content.py` | 335 | Content administration endpoints (question editing, versioning, AI generation). |
| `backend/app/api/v1/endpoints/duels.py` | 532 | Async 1-v-1 duel endpoints. |
| `backend/app/api/v1/endpoints/economy.py` | 281 | Economy endpoints: credits, referrals, promo codes. |
| `backend/app/api/v1/endpoints/email_prefs.py` | 113 | Preferencias de correo: baja de los correos de marketing. |
| `backend/app/api/v1/endpoints/exams.py` | 590 | Timed certification mock exam endpoints (10.3). |
| `backend/app/api/v1/endpoints/experiments.py` | 32 | — |
| `backend/app/api/v1/endpoints/export.py` | 43 | GDPR data-export endpoint — P.7; completa desde P0-C (2026-11-01). |
| `backend/app/api/v1/endpoints/glossary.py` | 35 | Glossary endpoints: bilingual (ES/EN) domain terms per track. |
| `backend/app/api/v1/endpoints/instructor_marketplace.py` | 318 | Instructor marketplace endpoints: courses, enrollments, analytics (Serie 28). |
| `backend/app/api/v1/endpoints/lessons.py` | 53 | Lessons endpoints: instructional content per skill, public and read-only. |
| `backend/app/api/v1/endpoints/mastery_reports.py` | 73 | Informe de dominio (ECONOMIA §2.3): comprarlo con créditos, listarlos y la página pública por código. |
| `backend/app/api/v1/endpoints/ml.py` | 118 | ML management endpoints — model registry info and rollback. |
| `backend/app/api/v1/endpoints/moderation.py` | 134 | Reportar y bloquear a otro usuario (19.11, App Store 1.2/1.2.1). |
| `backend/app/api/v1/endpoints/newsletter.py` | 300 | Newsletter: alta pública con doble opt-in vía Resend (ledger 26.10, H.30). |
| `backend/app/api/v1/endpoints/oauth.py` | 531 | OAuth 2.0 social login — GitHub, Google and Apple (redirect flow, no third-party JS SDK). |
| `backend/app/api/v1/endpoints/placement.py` | 57 | Computer-adaptive placement test endpoints. |
| `backend/app/api/v1/endpoints/privacy.py` | 150 | Privacy endpoints — CCPA/CPRA opt-out and data-disclosure (21.3). |
| `backend/app/api/v1/endpoints/profiles.py` | 114 | Perfil público de un alumno por `username` (0.3). |
| `backend/app/api/v1/endpoints/progress.py` | 120 | Progress, mastery breakdown, and completion-time prediction endpoints. |
| `backend/app/api/v1/endpoints/project.py` | 182 | Project endpoints: multi-step guided projects (18.8 / 19.6). |
| `backend/app/api/v1/endpoints/push.py` | 241 | Web Push subscription management (3.3) and streak reminders (P.13). |
| `backend/app/api/v1/endpoints/quiz.py` | 78 | Adaptive study/review quiz endpoints. |
| `backend/app/api/v1/endpoints/reports.py` | 131 | Question-report endpoints — P.6 defective-question reporting. |
| `backend/app/api/v1/endpoints/social.py` | 77 | Leagues, badges, and daily missions endpoints. |
| `backend/app/api/v1/endpoints/tutor.py` | 177 | AI tutor endpoint: personalized, content-grounded explanations. |
| `backend/app/api/v1/endpoints/webhooks.py` | 279 | Paddle webhook endpoints: Paddle Billing (pago web, H.29) y pagos a instructores (28.7). |
| `backend/app/api/v1/router.py` | 85 | Aggregates every v1 endpoint router under a single `api_router`. |
| `backend/app/core/admin_auth.py` | 146 | HMAC-SHA256 admin authentication (22.15 phase 3). |
| `backend/app/core/authz.py` | 121 | Matriz de autorización: la política de cada ruta, sacada de sus dependencias (I.6, J.13). |
| `backend/app/core/config.py` | 442 | Application settings loaded from environment variables / .env file. |
| `backend/app/core/cookies.py` | 189 | HttpOnly cookie helpers for JWT auth tokens (22.15). |
| `backend/app/core/csrf.py` | 76 | CSRF: una petición que cambia estado con cookie de sesión tiene que venir de un origen de la lista (S.13). |
| `backend/app/core/db.py` | 66 | Async SQLAlchemy 2.0 engine, session factory, declarative base, and the `get_db` FastAPI dependency used across the API layer. |
| `backend/app/core/entitlements.py` | 99 | Server-side feature entitlements / tier gating (7.3). |
| `backend/app/core/error_tracking.py` | 76 | Sentry-compatible error tracking integration. |
| `backend/app/core/logging.py` | 123 | Structured JSON logging for the Whetzy backend. |
| `backend/app/core/mastery.py` | 56 | The one definition of a mastered skill (42.6, ADR-63 §3). |
| `backend/app/core/metrics.py` | 94 | Prometheus metrics middleware and /metrics endpoint. |
| `backend/app/core/pagination.py` | 44 | Pagination helpers for list endpoints. |
| `backend/app/core/prices.py` | 33 | Single source of truth for all prices (ADR-41, 38.1). |
| `backend/app/core/rate_limiter.py` | 138 | Rate limiting abstraction with in-memory and Redis backends. |
| `backend/app/core/security.py` | 838 | JWT authentication: token creation/verification, password hashing, and the `get_current_user` FastAPI dependency. Also includes auth hardening: lockou |
| `backend/app/core/security_middleware.py` | 130 | Security middleware aligned with OWASP ASVS 5.0 (targeting L2). |
| `backend/app/core/telemetry.py` | 93 | OpenTelemetry distributed tracing configuration. |
| `backend/app/main.py` | 188 | FastAPI application entry point. |
| `backend/app/ml/benchmark_kt.py` | 678 | BKT vs DKT benchmark on a PUBLIC knowledge-tracing dataset (task 11.3). |
| `backend/app/ml/engine_metrics.py` | 161 | Métricas del motor sobre la traza del simulador (51.3). |
| `backend/app/ml/eval_dkt.py` | 335 | DKT vs BKT evaluation harness (step-ahead correct-answer prediction). |
| `backend/app/ml/exam_pass_predictor.py` | 117 | Beta-binomial predictor for certification exam pass probability (14.8). |
| `backend/app/ml/irt_calibration.py` | 263 | Item-parameter calibration for the placement engine's IRT model (14.10). |
| `backend/app/ml/offline_eval.py` | 171 | Evaluación del motor fuera de línea (51.5): lo que creía frente a lo que pasó. |
| `backend/app/ml/registry.py` | 167 | DKT Model Registry — versioned checkpoint management. |
| `backend/app/ml/simulator.py` | 270 | Simulador del motor entero con alumnos sintéticos (51.2). |
| `backend/app/ml/train_dkt.py` | 358 | DKT training pipeline. |
| `backend/app/models/admin.py` | 63 | Admin panel models: GDPR requests and the admin action log (44.1). |
| `backend/app/models/analytics.py` | 39 | Analytics event log (5.4). |
| `backend/app/models/antifraud.py` | 58 | Anti-fraud models for referral and credit system (29.5). |
| `backend/app/models/auth.py` | 119 | Auth security models: login attempts, refresh tokens, sessions, 2FA, audit logging. |
| `backend/app/models/bootcamp.py` | 75 | Bootcamp models: structured learning paths with schedule and daily goals (19.4). |
| `backend/app/models/campaign.py` | 154 | Campaign tracking model (Serie 26 — Distribución Masiva ES). |
| `backend/app/models/content.py` | 250 | Content hierarchy: Track -> Module -> Skill -> Question. |
| `backend/app/models/duel.py` | 55 | Async 1-v-1 duel model. |
| `backend/app/models/economy.py` | 246 | Economy models: credit ledger, promo codes, referral tracking. |
| `backend/app/models/email_verification.py` | 28 | Email verification token (single-use, 24h TTL). |
| `backend/app/models/exam.py` | 157 | Timed exams: certification mock (10.3), track final and test-out (17.2). |
| `backend/app/models/experiment.py` | 73 | Experimentos A/B y sus asignaciones (24.14). |
| `backend/app/models/gamification.py` | 97 | Leagues, badges, and daily missions. |
| `backend/app/models/instructor.py` | 182 | Instructor marketplace models: profiles, courses, enrollments, payouts. |
| `backend/app/models/job.py` | 64 | Background job model for async task processing. |
| `backend/app/models/lesson_completion.py` | 30 | Lecciones vistas alguna vez, para exigirlas antes del quiz (32.4). |
| `backend/app/models/lesson_view.py` | 26 | Lecciones abiertas por usuario y día UTC (39.4, ADR-50a). |
| `backend/app/models/llm_call.py` | 47 | Una llamada a un LLM (54.1, ADR-95 #3 y #8): qué proveedor y modelo, cuántos tokens, cuánto tardó y cómo acabó. |
| `backend/app/models/moderation.py` | 78 | UGC moderation between users: reporting and blocking (19.11, App Store 1.2/1.2.1). |
| `backend/app/models/newsletter.py` | 47 | Newsletter subscriber (doble opt-in vía Resend, ledger 26.10 / H.30). |
| `backend/app/models/oauth.py` | 47 | OAuth state nonces and provider account links (19.1). |
| `backend/app/models/paddle_event.py` | 36 | Eventos de Paddle ya procesados (D-10, dueño, 2026-10-12). |
| `backend/app/models/password_reset.py` | 29 | Single-use password reset token. |
| `backend/app/models/payment.py` | 119 | Payment models for Whetzy (H.29: Grecia fiscal residency + Paddle MoR). |
| `backend/app/models/project.py` | 109 | Multi-step project models (18.8 / 19.6). |
| `backend/app/models/push_subscription.py` | 31 | Web Push subscription storage (3.3). |
| `backend/app/models/question_report.py` | 45 | User-submitted reports flagging defective or incorrect questions. |
| `backend/app/models/session.py` | 111 | Study sessions and individual question responses (the raw event log that all adaptive models — BKT, Elo, FSRS — are recalibrated from). |
| `backend/app/models/tutor_usage.py` | 36 | Uso diario del tutor por usuario (38.6, ADR-49). |
| `backend/app/models/user.py` | 264 | User, per-skill learning state, and earned-badge models. |
| `backend/app/schemas/bootcamp.py` | 49 | Pydantic schemas for bootcamp endpoints (19.4). |
| `backend/app/schemas/client_events.py` | 100 | 46.6a y 46.6 (ADR-68, docs/PLAN_UI_AVANZADA.md §7.2): eventos del cliente. |
| `backend/app/schemas/content.py` | 190 | — |
| `backend/app/schemas/duel.py` | 93 | Pydantic schemas for duel endpoints. |
| `backend/app/schemas/exam.py` | 242 | Schemas for the timed certification mock exam (10.3). |
| `backend/app/schemas/gamification.py` | 98 | — |
| `backend/app/schemas/moderation.py` | 50 | — |
| `backend/app/schemas/placement.py` | 60 | Schemas for the CAT-based placement test flow (see `app.services.placement` and `app.services.engine.placement`). |
| `backend/app/schemas/profile.py` | 45 | — |
| `backend/app/schemas/progress.py` | 167 | Schemas for the progress/analytics endpoints. |
| `backend/app/schemas/project.py` | 71 | Pydantic schemas for project endpoints (18.8 / 19.6). |
| `backend/app/schemas/session.py` | 182 | — |
| `backend/app/schemas/user.py` | 154 | — |
| `backend/app/services/ab_harness.py` | 35 | A/B harness: BKT vs DKT skill-selection cohort assignment (4.6). |
| `backend/app/services/academic.py` | 136 | Academic Intelligence (Slice 5 del Command Center, `docs/COMMAND_CENTER.md`): solo lectura. |
| `backend/app/services/account_deletion.py` | 334 | Borrado de cuenta con 30 días de gracia (ledger 19.12). |
| `backend/app/services/account_lifecycle.py` | 145 | Ciclo de vida de una cuenta: una sola regla para `is_active` (P0-A, 2026-11-01). |
| `backend/app/services/activity.py` | 120 | Actividad propia del usuario (GET /progress/activity), agregada desde `responses`. |
| `backend/app/services/admin_log.py` | 56 | Registro de administración: una fila por acción del dueño (PLAN_BACKOFFICE B6). |
| `backend/app/services/ai/llm_prices.py` | 151 | Precios de LLM con fuente (54.1, ADR-95 #3): el coste de una llamada solo existe si hay un precio verificable. |
| `backend/app/services/ai/provider.py` | 340 | LLM provider abstraction. |
| `backend/app/services/ai/rag.py` | 240 | RAG retrieval service — pure-Python BM25 (rank-bm25), no torch/ChromaDB. |
| `backend/app/services/ai/telemetry.py` | 178 | Registro de las llamadas a un LLM (54.1, ADR-95 #3 y #8). |
| `backend/app/services/ai/tutor.py` | 272 | AI tutor: personalized, content-grounded explanations. |
| `backend/app/services/analytics.py` | 708 | Analytics service (5.4 / 5.5). |
| `backend/app/services/antifraud.py` | 285 | Anti-fraud service for referral and credit system (29.5). |
| `backend/app/services/apple_signin.py` | 105 | Sign in with Apple, lado servidor (19.2, ADR-13). Preparado, no verificado: H.2. |
| `backend/app/services/attribution.py` | 34 | Origen de un alta (D-23 del dueño, 2026-10-12): mínimo y sin terceros. |
| `backend/app/services/blocklist.py` | 39 | Consultas de bloqueo entre usuarios para duels.py y social.py (19.11). |
| `backend/app/services/bootstrap_owner.py` | 116 | Crea o actualiza la cuenta de dueno desde `OWNER_EMAIL` / `OWNER_PASSWORD`. |
| `backend/app/services/certification.py` | 344 | Examen certificador de pago único (38.7, ADR-49). |
| `backend/app/services/churn.py` | 114 | Churn-risk scorer (task 4.5). |
| `backend/app/services/content_agent.py` | 190 | Content author agent (5.1). |
| `backend/app/services/content_loader.py` | 469 | Content loader: ingests the curriculum (tracks.json) and every question bank file under content/questions/** into the database. |
| `backend/app/services/content_qa.py` | 318 | Content QA agent (5.2). |
| `backend/app/services/content_quota.py` | 146 | Cupo diario de contenido del plan Free (39.4, ADR-50a). |
| `backend/app/services/content_studio.py` | 362 | Content Studio, lado lectura (Slice 2 del Command Center, `docs/COMMAND_CENTER.md` §6, modelo A). |
| `backend/app/services/data_export.py` | 212 | Exportación RGPD completa (art. 15 y 20; P0-C, 2026-11-01). |
| `backend/app/services/dkt.py` | 203 | Deep Knowledge Tracing (DKT) service. |
| `backend/app/services/domain_mastery.py` | 113 | One function for per-domain (exam-area) mastery (C.2, 2026-10-04). |
| `backend/app/services/domain_report.py` | 151 | Verifiable domain-mastery report: the numbers behind 14.9. |
| `backend/app/services/duplicate_detector.py` | 189 | Embedding-based duplicate detection for the question bank (5.3). |
| `backend/app/services/economy.py` | 897 | Economy services: credits, referrals, promo codes. |
| `backend/app/services/email.py` | 813 | Transactional email service for Whetzy. |
| `backend/app/services/engine/bkt.py` | 144 | Bayesian Knowledge Tracing (BKT) — HMM-based mastery estimation. |
| `backend/app/services/engine/domain_thresholds.py` | 54 | Single source of truth for the motor's domain/mastery thresholds (C.1, 2026-10-04). |
| `backend/app/services/engine/elo.py` | 86 | Elo Rating System adapted for educational item-difficulty calibration. |
| `backend/app/services/engine/evidence_policy.py` | 54 | Qué hace cada fuente de evidencia con el dominio de una skill (42.9, ADR-63 §3-4). |
| `backend/app/services/engine/fsrs.py` | 214 | FSRS-6 (Free Spaced Repetition Scheduler) — 21-parameter DSR model. |
| `backend/app/services/engine/placement.py` | 224 | Computer Adaptive Testing (CAT) for placement exams. |
| `backend/app/services/experiments.py` | 75 | Asignacion estable de variantes para los experimentos A/B (24.14). |
| `backend/app/services/gamification/service.py` | 458 | Leagues, badges, and daily missions business logic. |
| `backend/app/services/instructor_service.py` | 316 | Instructor marketplace service (Serie 28). |
| `backend/app/services/job_worker.py` | 178 | Background job service for async task execution. |
| `backend/app/services/learning_rewards.py` | 226 | Créditos por aprender (ECONOMIA §2.2): los grifos que no son referidos ni códigos. |
| `backend/app/services/lesson_gate.py` | 92 | Bloqueo del quiz hasta ver la lección del skill (32.4, decisión del dueño 2026-09-27). |
| `backend/app/services/mastery_report.py` | 105 | Informe de dominio comprado con créditos (ECONOMIA §2.3: 300, «compartible con empleadores»). |
| `backend/app/services/mock_exam.py` | 314 | Timed certification mock exam: question selection and per-domain report (10.3). |
| `backend/app/services/open_badges.py` | 254 | Open Badges 3.0 / W3C Verifiable Credentials service (29.10, ADR-37). |
| `backend/app/services/paddle_billing.py` | 323 | Paddle Billing — pago web (H.29; el dueño descartó Stripe el 2026-10-01). |
| `backend/app/services/payment_service.py` | 178 | Payment service for Whetzy (H.29: Grecia + Paddle MoR). |
| `backend/app/services/periodic.py` | 478 | Trabajos periódicos del backend: lo que tiene que pasar sin que nadie lo pida. |
| `backend/app/services/placement.py` | 499 | Computer-Adaptive Testing (CAT) placement flow. |
| `backend/app/services/progress.py` | 393 | Dashboard, per-skill mastery breakdown, and completion-time predictions. |
| `backend/app/services/push_service.py` | 130 | Web Push notification delivery (3.3). |
| `backend/app/services/quiz.py` | 1100 | Orchestrates a study/review session: question selection, answer grading, and persistence of BKT/Elo/FSRS state updates. |
| `backend/app/services/revenuecat_service.py` | 157 | RevenueCat webhook processing — mobile in-app purchases (17.14). |
| `backend/app/services/seed.py` | 114 | Seeds gamification reference data (leagues, daily-mission templates, badges). |
| `backend/app/services/sql_sandbox.py` | 189 | 43.6 (ADR-65 D8): los pasos SQL de un proyecto se validan en el servidor. |
| `backend/app/services/streak_shop.py` | 178 | Tienda de la racha: comprar comodines con créditos (ledger 35.3). |
| `backend/app/services/stripe_service.py` | 137 | Stripe checkout + webhook processing (7.2). |
| `backend/app/services/track_exam.py` | 567 | Final exams for the non-certification tracks, and module test-out (17.2). |
| `backend/app/services/tutor_quota.py` | 226 | Cupo diario del tutor (38.6, ADR-49). |
| `backend/app/services/user_lookup.py` | 39 | Búsqueda de cuentas por email sin distinguir caja (43.2, ADR-65 D10). |
| `backend/app/services/username_filter.py` | 85 | Filtro de palabras para `username`/`display_name` (19.11, App Store 1.2). |
| `backend/app/services/widgets/checkers.py` | 110 | Checkers deterministas de las preguntas `interactive` (40.1, `docs/PLAN_EXPERIENCIA.md` §1). |

## 3. Inventario de rutas (generado del propio router)

Salida de un script que importa la aplicación y lista `(método, ruta, política)`; la política sale de `core/authz.py` (**Verificado**: ejecutado en esta misión sobre `7b145b8f`).

| Método | Ruta | Política |
|---|---|---|
| GET | `/` | public |
| GET | `/api/v1/admin/academic/calibration` | admin |
| GET | `/api/v1/admin/academic/questions` | admin |
| GET | `/api/v1/admin/action-log` | admin |
| GET | `/api/v1/admin/content/gaps` | admin |
| GET | `/api/v1/admin/content/parity` | admin |
| POST | `/api/v1/admin/content/studio/diff` | admin |
| GET | `/api/v1/admin/content/studio/file` | admin |
| GET | `/api/v1/admin/content/studio/tree` | admin |
| POST | `/api/v1/admin/content/studio/validate` | admin |
| GET | `/api/v1/admin/economy/credits` | admin |
| GET | `/api/v1/admin/economy/k-factor` | admin |
| GET | `/api/v1/admin/economy/referrals` | admin |
| POST | `/api/v1/admin/economy/referrals/{referral_id}/clawback` | admin |
| GET | `/api/v1/admin/economy/scorecard` | admin |
| GET | `/api/v1/admin/email/status` | admin |
| POST | `/api/v1/admin/email/test` | admin |
| GET | `/api/v1/admin/gdpr/deletions` | admin |
| POST | `/api/v1/admin/gdpr/deletions/{user_id}/cancel` | admin |
| GET | `/api/v1/admin/gdpr/exports` | admin |
| GET | `/api/v1/admin/instructor/courses` | admin |
| PATCH | `/api/v1/admin/instructor/courses/{course_id}/status` | admin |
| GET | `/api/v1/admin/instructor/payouts` | admin |
| PATCH | `/api/v1/admin/instructor/payouts/{payout_id}/status` | admin |
| GET | `/api/v1/admin/kpi/dashboard` | admin |
| GET | `/api/v1/admin/metrics/engagement` | admin |
| GET | `/api/v1/admin/metrics/funnel` | admin |
| GET | `/api/v1/admin/metrics/reports` | admin |
| GET | `/api/v1/admin/metrics/ttfq` | admin |
| GET | `/api/v1/admin/metrics/users` | admin |
| GET | `/api/v1/admin/moderation/reports` | admin |
| POST | `/api/v1/admin/moderation/reports/{report_id}/resolve` | admin |
| GET | `/api/v1/admin/ops/database` | admin |
| GET | `/api/v1/admin/ops/deploy-info` | admin |
| GET | `/api/v1/admin/ops/errors` | admin |
| GET | `/api/v1/admin/ops/health` | admin |
| GET | `/api/v1/admin/ops/tutor-usage` | admin |
| POST | `/api/v1/admin/promo/batch` | admin |
| GET | `/api/v1/admin/reports/recent` | admin |
| GET | `/api/v1/admin/revenue/churn` | admin |
| GET | `/api/v1/admin/revenue/conversions` | admin |
| GET | `/api/v1/admin/revenue/mrr` | admin |
| GET | `/api/v1/admin/security/auth-events` | admin |
| GET | `/api/v1/admin/security/ip-analysis` | admin |
| GET | `/api/v1/admin/security/lockouts` | admin |
| GET | `/api/v1/admin/security/rate-limit-hits` | admin |
| GET | `/api/v1/admin/users` | admin |
| GET | `/api/v1/admin/users/{user_id}` | admin |
| POST | `/api/v1/admin/users/{user_id}/actions/{action}` | admin |
| POST | `/api/v1/analytics/client-events` | user |
| GET | `/api/v1/analytics/conversion` | admin |
| GET | `/api/v1/analytics/dashboard` | admin |
| GET | `/api/v1/analytics/funnel` | admin |
| GET | `/api/v1/analytics/fx` | admin |
| POST | `/api/v1/auth/2fa/disable` | user |
| POST | `/api/v1/auth/2fa/enable` | user |
| POST | `/api/v1/auth/2fa/login` | public |
| POST | `/api/v1/auth/2fa/setup` | user |
| GET | `/api/v1/auth/2fa/status` | user |
| POST | `/api/v1/auth/2fa/verify` | user |
| POST | `/api/v1/auth/forgot-password` | public |
| POST | `/api/v1/auth/login` | public |
| POST | `/api/v1/auth/logout` | user |
| GET | `/api/v1/auth/me` | user |
| PATCH | `/api/v1/auth/me` | user |
| DELETE | `/api/v1/auth/me/account` | user |
| PATCH | `/api/v1/auth/me/password` | user |
| POST | `/api/v1/auth/oauth/apple/callback` | public |
| GET | `/api/v1/auth/oauth/providers` | public |
| GET | `/api/v1/auth/oauth/{provider}/callback` | public |
| GET | `/api/v1/auth/oauth/{provider}/start` | public |
| POST | `/api/v1/auth/refresh` | public |
| POST | `/api/v1/auth/register` | public |
| POST | `/api/v1/auth/resend-verification` | public |
| POST | `/api/v1/auth/reset-password` | public |
| GET | `/api/v1/auth/sessions` | user |
| POST | `/api/v1/auth/sessions/{session_id}/revoke` | user |
| POST | `/api/v1/auth/verify-email` | public |
| GET | `/api/v1/badges` | user |
| POST | `/api/v1/billing/checkout` | user |
| POST | `/api/v1/billing/paddle/cancel` | user |
| GET | `/api/v1/billing/paddle/config` | public |
| POST | `/api/v1/billing/revenuecat/webhook` | public |
| GET | `/api/v1/billing/subscription` | user |
| POST | `/api/v1/billing/webhook` | public |
| GET | `/api/v1/bootcamps` | public |
| GET | `/api/v1/bootcamps/{slug}` | public |
| POST | `/api/v1/bootcamps/{slug}/enroll` | user |
| GET | `/api/v1/bootcamps/{slug}/progress` | user |
| POST | `/api/v1/content/duplicates` | admin |
| POST | `/api/v1/content/generate` | admin |
| POST | `/api/v1/content/qa` | admin |
| POST | `/api/v1/content/qa/batch` | admin |
| PATCH | `/api/v1/content/questions/{question_id}` | admin |
| GET | `/api/v1/content/tracks` | user |
| POST | `/api/v1/duels/challenge` | user |
| GET | `/api/v1/duels/my` | user |
| POST | `/api/v1/duels/{duel_id}/answer` | user |
| GET | `/api/v1/duels/{duel_id}/join` | user |
| GET | `/api/v1/duels/{duel_id}/result` | user |
| GET | `/api/v1/economy/balance` | user |
| GET | `/api/v1/economy/prices` | public |
| POST | `/api/v1/economy/promo/redeem` | user |
| POST | `/api/v1/economy/referral/activate` | user |
| GET | `/api/v1/economy/referral/code` | user |
| GET | `/api/v1/economy/streak-freeze` | user |
| POST | `/api/v1/economy/streak-freeze` | user |
| PATCH | `/api/v1/email/preferences` | user |
| GET | `/api/v1/email/unsubscribe` | public |
| POST | `/api/v1/email/unsubscribe` | public |
| GET | `/api/v1/exams/certificates/{code}` | public |
| GET | `/api/v1/exams/certificates/{code}/badge` | public |
| GET | `/api/v1/exams/certificates/{code}/qr` | public |
| GET | `/api/v1/exams/certification/{track_id}/access` | user |
| GET | `/api/v1/exams/certification/{track_id}/readiness` | user |
| POST | `/api/v1/exams/certification/{track_id}/start` | user |
| POST | `/api/v1/exams/certification/{track_id}/unlock-with-credits` | user |
| POST | `/api/v1/exams/mock/start` | user |
| GET | `/api/v1/exams/mock/{attempt_id}` | user |
| POST | `/api/v1/exams/mock/{attempt_id}/submit` | user |
| GET | `/api/v1/exams/module/{module_id}/test-out/blueprint` | user |
| POST | `/api/v1/exams/module/{module_id}/test-out/start` | user |
| POST | `/api/v1/exams/track/{attempt_id}/submit` | user |
| GET | `/api/v1/exams/track/{track_id}/blueprint` | user |
| POST | `/api/v1/exams/track/{track_id}/start` | user |
| GET | `/api/v1/experiments/flags` | user |
| GET | `/api/v1/export/data` | user |
| GET | `/api/v1/glossary/{track_id}` | public |
| GET | `/api/v1/instructor/analytics` | user |
| GET | `/api/v1/instructor/courses` | user |
| POST | `/api/v1/instructor/courses` | user |
| POST | `/api/v1/instructor/courses/{course_id}/enroll` | user |
| GET | `/api/v1/instructor/payouts` | user |
| GET | `/api/v1/instructor/profile` | user |
| PATCH | `/api/v1/instructor/profile` | user |
| GET | `/api/v1/league/current` | user |
| GET | `/api/v1/league/history` | user |
| PUT | `/api/v1/league/participation` | user |
| GET | `/api/v1/lessons/{skill_id}` | public |
| GET | `/api/v1/mastery-reports` | user |
| POST | `/api/v1/mastery-reports` | user |
| GET | `/api/v1/mastery-reports/{code}` | public |
| GET | `/api/v1/missions` | user |
| GET | `/api/v1/ml/ab-stats` | admin |
| POST | `/api/v1/ml/rollback` | admin |
| GET | `/api/v1/ml/version` | user |
| POST | `/api/v1/moderation/block` | user |
| DELETE | `/api/v1/moderation/block/{user_id}` | user |
| GET | `/api/v1/moderation/blocked` | user |
| POST | `/api/v1/moderation/report` | user |
| GET | `/api/v1/newsletter/confirm` | public |
| POST | `/api/v1/newsletter/confirm` | public |
| POST | `/api/v1/newsletter/subscribe` | public |
| GET | `/api/v1/newsletter/unsubscribe` | public |
| POST | `/api/v1/newsletter/unsubscribe` | public |
| POST | `/api/v1/placement/answer` | user |
| GET | `/api/v1/placement/result` | user |
| POST | `/api/v1/placement/start` | user |
| GET | `/api/v1/privacy/ccpa-disclosure` | public |
| DELETE | `/api/v1/privacy/ccpa-opt-out` | user |
| POST | `/api/v1/privacy/ccpa-opt-out` | user |
| GET | `/api/v1/privacy/rights` | public |
| GET | `/api/v1/profiles/{username}` | public |
| GET | `/api/v1/progress/activity` | user |
| GET | `/api/v1/progress/curriculum` | user |
| GET | `/api/v1/progress/dashboard` | user |
| GET | `/api/v1/progress/decaying` | user |
| GET | `/api/v1/progress/predictions` | user |
| GET | `/api/v1/progress/risk` | user |
| GET | `/api/v1/progress/skills` | user |
| GET | `/api/v1/progress/thresholds` | user |
| GET | `/api/v1/projects` | public |
| GET | `/api/v1/projects/{slug}` | public |
| GET | `/api/v1/projects/{slug}/progress` | user |
| POST | `/api/v1/projects/{slug}/start` | user |
| POST | `/api/v1/projects/{slug}/submit-step` | user |
| PATCH | `/api/v1/push/preferences` | user |
| POST | `/api/v1/push/streak-reminder` | admin |
| DELETE | `/api/v1/push/subscribe` | user |
| POST | `/api/v1/push/subscribe` | user |
| GET | `/api/v1/push/vapid-key` | public |
| POST | `/api/v1/quiz/answer` | user |
| POST | `/api/v1/quiz/end` | user |
| GET | `/api/v1/quiz/review-due` | user |
| POST | `/api/v1/quiz/start` | user |
| POST | `/api/v1/reports/question` | user |
| GET | `/api/v1/reports/question/{question_id}` | user |
| POST | `/api/v1/tutor/explain` | user |
| POST | `/api/v1/webhooks/paddle` | public |
| GET | `/health` | public |
| GET | `/health/live` | public |
| GET | `/health/ready` | public |

## 4. Administración y Command Center

```mermaid
flowchart LR
    OWN["Dueño con 2FA<br/>role=owner"] --> FE["/admin<br/>CommandCenter 7 espacios, 13 pestañas"]
    FE --> ADM["/api/v1/admin/*<br/>admin.py, admin_users, admin_moderation,<br/>admin_academic, admin_studio"]
    ADM --> GUARD{"require_owner_2fa<br/>role owner + 2FA activa"}
    GUARD -->|no| D["403 / 2fa_required"]
    GUARD -->|si| SV["services/* + consultas agregadas"]
    SV --> LOG["admin_action_log<br/>services/admin_log.record"]
    SV --> PG[("PostgreSQL")]
    SCR["Scripts / automatización"] -->|"X-Admin-Key en claro"| KR["content.py, analytics.py, push.py<br/>core/admin_auth.static_key_matches"]
    KR --> LOG
    SCR -. "HMAC firmado: existe require_admin<br/>pero ninguna ruta lo usa en master" .-> KR
```

## 1. Panel de administración

**Pantallas.** `/admin` renderiza `CommandCenter` (`frontend/src/pages/AdminScreen.tsx:10`). Hay 7 espacios de trabajo, todos `live` (`frontend/src/components/command/registry.ts:25-31`), que agrupan 13 pestañas (`frontend/src/components/admin/AdminTabs.tsx:22`): summary, growth, revenue, economy, content, ops, security, gdpr, users, reports, log, studio, academic.

**Endpoints `/api/v1/admin/*`** (prefijo de `backend/app/api/v1/router.py:69-74`):

| Método | Ruta | Qué devuelve | Auth | Ref |
|---|---|---|---|---|
| GET | /metrics/users | Usuarios activos WAU/MAU | A2 | admin.py:101 |
| GET | /metrics/funnel | Registrados, activos, D1 | A2 | admin.py:149 |
| GET | /metrics/ttfq | Tiempo hasta primera sesión | A2 | admin.py:203 |
| GET | /metrics/engagement | Sesiones, respuestas, duelos, D30, top skills | A2 | admin.py:1282 |
| GET | /metrics/reports | Reportes de preguntas por motivo | A2 | admin.py:1419 |
| GET | /reports/recent | Últimos 50 reportes de preguntas | A2 | admin.py:1392 |
| GET | /security/auth-events | Filas de `audit_log` paginadas | A2 | admin.py:244 |
| GET | /security/lockouts | Emails con fallos repetidos | A2 | admin.py:275 |
| GET | /security/ip-analysis | Conteo de intentos fallidos y correctos | A2 | admin.py:305 |
| GET | /security/rate-limit-hits | Contadores en memoria del proceso | A2 | admin.py:334 |
| GET | /content/gaps | Skills sin preguntas de práctica | A2 | admin.py:341 |
| GET | /content/parity | Preguntas con ES y con EN | A2 | admin.py:375 |
| GET | /ops/health | Ping a la BD | A2 | admin.py:395 |
| GET | /ops/errors | `error_count: null` (sin fuente en BD) | A2 | admin.py:413 |
| GET | /ops/database | Conteos de users, sesiones, respuestas | A2 | admin.py:431 |
| GET | /ops/tutor-usage | Explicaciones del tutor por día | A2 | admin.py:1066 |
| GET | /ops/deploy-info | Versión de `alembic_version` | A2 | admin.py:1464 |
| GET | /revenue/mrr | Pagadores por tier × precio configurado (estimación) | O2 | admin.py:620 |
| GET | /revenue/conversions | Registrados → pagadores | O2 | admin.py:663 |
| GET | /revenue/churn | Cancelados frente a activos | O2 | admin.py:696 |
| GET | /kpi/dashboard | KPIs con objetivo | O2 | admin.py:1196 |
| GET | /economy/credits | Emitido, gastado, caducado, ledger | A2 | admin.py:740 |
| GET | /economy/referrals | Lista paginada de referidos | A2 | admin.py:832 |
| POST | /economy/referrals/{id}/clawback | Deshace un referido | A2 | admin.py:880 |
| GET | /economy/k-factor | Abonados / usuarios totales | A2 | admin.py:915 |
| GET | /economy/scorecard | Referidos, fraude, promos | A2 | admin.py:955 |
| POST | /promo/batch | Genera un lote de códigos | O2 | admin.py:1499 |
| GET | /instructor/courses | Cursos de instructores | A2 | admin.py:1555 |
| PATCH | /instructor/courses/{id}/status | Cambia estado de curso | A2 | admin.py:1599 |
| GET | /instructor/payouts | Liquidaciones | A2 | admin.py:1631 |
| PATCH | /instructor/payouts/{id}/status | Cambia estado de liquidación | A2 | admin.py:1674 |
| GET | /gdpr/exports | Solicitudes de exportación | O2 | admin.py:454 |
| GET | /gdpr/deletions | Solicitudes de borrado | O2 | admin.py:485 |
| POST | /gdpr/deletions/{user_id}/cancel | Cancela un borrado | O2 | admin.py:516 |
| GET | /email/status | `describe_config()`, sin credenciales | O2 | admin.py:1127 |
| POST | /email/test | Envía correo de prueba y devuelve el fallo | O2 | admin.py:1141 |
| GET | /users | Búsqueda con email enmascarado | O2 | admin_users.py:70 |
| GET | /users/{id} | Ficha; escribe fila `view` | O2 | admin_users.py:110, 156 |
| POST | /users/{id}/actions/{action} | 8 acciones (suspend, grant_plan…) | O2 | admin_users.py:240 |
| GET | /action-log | Registro de administración | O2 | admin_users.py:307 |
| GET | /moderation/reports | Reportes de usuarios | O2 | admin_moderation.py:54 |
| POST | /moderation/reports/{id}/resolve | Resuelve reporte | O2 | admin_moderation.py:114 |
| GET | /academic/calibration | Agregados de calibración | O2 | admin_academic.py:21 (router: :18) |
| GET | /academic/questions | Agregados por pregunta | O2 | admin_academic.py:28 |
| GET | /content/studio/tree | Árbol de contenido | O2 | admin_studio.py:48 (router: :25) |
| GET | /content/studio/file | Lectura de fichero | O2 | admin_studio.py:62 |
| POST | /content/studio/validate | Valida borrador (sin persistir) | O2 | admin_studio.py:89 |
| POST | /content/studio/diff | Calcula parche (sin persistir) | O2 | admin_studio.py:100 |

**Fuera de `/admin` con la misma guarda:** `POST /api/v1/ml/rollback` (A2, `ml.py:86`, importa `require_admin` de `admin.py:11`).

**Sin consumidor en la UI** (búsqueda en `frontend/src` sin tests): `security/ip-analysis`, `security/rate-limit-hits`, `ops/errors`, `gdpr/exports`, `instructor/*`, `promo/batch`, `email/status`, `email/test` (`frontend/src/services/api.ts:2038-2118`).

**Otros endpoints de administración con clave K:** `GET /analytics/funnel|dashboard|conversion|fx` (`analytics.py:34,46,145,154`), `PATCH /content/questions/{id}` (`content.py:52`), `POST /content/generate` (`content.py:116`), `POST /content/qa` (`:202`), `POST /content/duplicates` (`:252`), `POST /content/qa/batch` (`:298`), `POST /push/streak-reminder` (`push.py:186`, guarda `push.py:36`).

## 2. Auditoría de acciones de administrador

**Dónde.** Tabla `admin_action_log` (`backend/app/models/admin.py:46`; columnas `actor_id`, `target_user_id`, `action`, `reason`, `data` JSON, `ip`, `created_at`). Migración `backend/alembic/versions/20261020_admin_action_log.py`. Escritor común: `services/admin_log.py:28` (`record`, no hace commit; el llamador commitea). El `ip` se pone a NULL a los 90 días (`backend/app/services/periodic.py:355-361`, `SECURITY_LOG_RETENTION_DAYS=90` en `periodic.py:57`). La tabla `audit_log` (`backend/app/models/auth.py:100`) es otro registro, de seguridad, escrito por `backend/app/core/security.py:743`.

**Mutaciones admin** (17 rutas con política `admin` en `backend/tests/authz_matrix.json:117-185`), contrastadas con las llamadas a `admin_log.record` o `AdminActionLog(`:

| Ruta mutante | Audita | Ref |
|---|---|---|
| PATCH /content/questions/{id} | Sí, `content_patch`, actor nulo | content.py:82 |
| POST /content/generate | Sí, `content_generate`, actor nulo | content.py:152 |
| POST /content/qa, /qa/batch, /duplicates | No; exentas por el test | test_admin_audit_coverage.py:26-35 |
| POST /admin/users/{id}/actions/{a} | Sí, fila directa | admin_users.py:295 |
| POST /admin/moderation/reports/{id}/resolve | Sí, `resolve_report` | admin_moderation.py:131 |
| POST /admin/gdpr/deletions/{id}/cancel | Sí | admin.py:555 |
| POST /admin/economy/referrals/{id}/clawback | Sí | admin.py:900 |
| POST /admin/email/test | Sí | admin.py:1174 |
| POST /admin/promo/batch | Sí | admin.py:1532 |
| PATCH /admin/instructor/courses/{id}/status | Sí | admin.py:1617 |
| PATCH /admin/instructor/payouts/{id}/status | Sí | admin.py:1695 |
| POST /admin/content/studio/validate y /diff | No; exentas (cálculo puro) | admin_studio.py:89,100 |
| POST /ml/rollback | Sí, `ml_rollback`, con actor | ml.py:112 |
| POST /push/streak-reminder | Sí, `push_streak`, actor nulo | push.py:234 |

Resultado: 14 de 17 auditan; las 3 restantes son POST sin escritura, exentas con motivo. Un GET también escribe: `GET /admin/users/{id}` registra `view` (`admin_users.py:156`). Las mutaciones de usuario no admin (`/analytics/client-events`, `PATCH /email/preferences`, `POST/DELETE /push/subscribe`) quedan fuera de este registro.

El test `backend/tests/test_admin_audit_coverage.py:93-99` exige que toda mutación admin audite o figure en `EXENTAS`.

## 3. Métricas y analítica

**Panel Resumen (`/admin/kpi/dashboard`, `admin.py:1196-1260`).** Usuarios reales = `role != owner` y `is_internal = false` (`admin.py:601-603`). Pagadores por `subscription_status` (`admin.py:597-598`). MRR estimado = Σ(precio de config × cuenta por tier), no cobros (`admin.py:1222-1231`, `_price_for` en `admin.py:606`). D30 = cuentas de ≥30 días con sesión en 7 días (`admin.py:1233-1250`). K-factor = `Referral` credited / usuarios (`admin.py:1252-1261`).

**Growth y funnel.** `/metrics/funnel` cuenta `User`, `StudySession` distinct y eventos `first_quiz_answer` (`admin.py:162-189`). `/metrics/users` usa `StudySession` distinct (`admin.py:111-136`). `/metrics/ttfq` cruza `User.created_at` con el primer `StudySession` (`admin.py:213-224`).

**Revenue.** `/revenue/*` agrega `User.subscription_tier/status` (`admin.py:632-730`).

**Economía.** Créditos desde `CreditLedger` agrupado por razón (`admin.py:759-796`). Scorecard desde `Referral`, `FraudReviewQueue`, `CreditLedger`, `PromoCode`, `PromoCodeRedemption` (`admin.py:966-1035`).

**Contenido.** `Skill` y `Question` con `pool == "practica"` (`admin.py:346-360`); paridad por longitud de `question_es/en` (`admin.py:383-384`).

**Ops y seguridad.** `TutorUsage` (`admin.py:1078-1098`); `alembic_version` (`admin.py:1479-1481`); `LoginAttempt` para bloqueos (`admin.py:287-293`, `310-320`); `AuditLog` (`admin.py:251`).

**Analítica de producto (`/analytics/dashboard`, `analytics.py:46-118`)** sobre `services/analytics.py`: `funnel` (`:136`, con `AnalyticsEvent` en `:151`), `curr` (`:234`), `conversion_d35` (`:318`), `engagement` (`:385`), `fx_skip_rates` (`:603`), `conversion_steps` (`:652`). Objetivos en `services/analytics.py:33-44`.

**Eventos del servidor en `analytics_events`** (`backend/app/models/analytics.py:23`, `track` en `services/analytics.py:45-55`): `user_registered` (`auth.py:158`), `first_quiz_answer` (`services/quiz.py:921`), `subscription_started` (`billing.py:143,188`; `webhooks.py:212`).

**Eventos del cliente.** `POST /analytics/client-events` (`analytics.py:119-142`): guarda sin `user_id` (`analytics.py:140`), límite 30/min por sesión. Esquema cerrado en `backend/app/schemas/client_events.py`: `FxEmitted` (:49), `FxSkipped` (:59), `Toggled` (:69), `CheckoutStep` (:79), `FirstSessionSurvey` (:86), lote ≤50 (:98).

El cliente (`frontend/src/lib/fxAnalytics.ts`): no envía con Do Not Track ni GPC (`:28-32`), ni sin sesión (`:35-38`). Lote cada 10 s o 50 eventos (`:20-21`, `:52`), `keepalive` al ocultar la página (`:108`). Un lote fallido se descarta (`:56-58`). Eventos: `fx_emitted` con nivel ≥1 (`:98-99`), `fx_skipped` solo niveles 3-4 (`:68`), `checkout_viewed/opened` (`:75`; `frontend/src/pages/CheckoutScreen.tsx:177,186`), `first_session_survey` (`:85`; `frontend/src/components/quiz/FirstSessionSurvey.tsx:48`), `sound/haptic_toggled` (`:103-104`).

Retención: `ANALYTICS_EVENTS_RETENTION_DAYS=0` conserva todo (`backend/app/core/config.py:236`, `periodic.py:366-368`).


> **Contradicción documental (Verificado):** `docs/COMMAND_CENTER.md:20` dice que cada endpoint exige dueño y 2FA. Es falso para las rutas con clave `X-Admin-Key` (analytics, content, push-streak). La rama `claude/youthful-allen-i8k7zb-admin-hmac` (sin PR) elimina la clave en claro y exige HMAC en todas; ver [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md).

## 5. Servicios principales (qué hace cada uno)

Descripciones por subsistema en los documentos específicos para no duplicar:

- Pagos, créditos, referidos → [`WHETZY_BUSINESS_LOGIC.md`](WHETZY_BUSINESS_LOGIC.md).
- Motor adaptativo (`services/quiz.py`, `placement.py`, `mock_exam.py`, `track_exam.py`, `certification.py`, `engine/*`) → [`WHETZY_ACADEMIC_ENGINE.md`](WHETZY_ACADEMIC_ENGINE.md).
- Tutor y LLM (`services/ai/*`) → [`WHETZY_BUSINESS_LOGIC.md`](WHETZY_BUSINESS_LOGIC.md#6-tutor-ia-y-uso-de-llm).
- Autenticación y cuenta (`core/security.py`, `services/account_deletion.py`, `account_lifecycle.py`) → [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md).
- Bucles de fondo (`services/periodic.py`, `job_worker.py`, `economy.py`) → [`WHETZY_AUTOMATIONS_AND_JOBS.md`](WHETZY_AUTOMATIONS_AND_JOBS.md).

---

## Addendum 2026-11-29 — mapa del motor cognitivo

La auditoría C0 de WCE parte de estos módulos:
- services/engine/bkt.py y bkt_params.py: BKT y parámetros por skill.
- services/engine/fsrs.py: FSRS-6.
- services/engine/elo.py: rating de usuario e ítem.
- services/engine/placement.py: IRT 3PL/EAP, Fisher con aproximación 2PL y Thompson Sampling en placement.
- services/quiz.py: orquestación BKT/Elo/FSRS y política por fuente de evidencia.
- models/user.py: UserSkillState.
- models/session.py: StudySession y Response.
- models/bkt.py: SkillBKTParams.
- ml/irt_calibration.py: JMLE offline.

El mapa completo, contratos objetivo, gaps y roadmap están en docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md. Este addendum no declara implementado WCE.



## Cross-cutting capability map — 2026-11-29

Use `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` as the product-wide scope reference. Backend review should explicitly cover D01/D05/D06 (evidence and learning data), D02 (content provenance), D09 (model governance), D11 (unit economics), D12 (resilience), D13 (anti-abuse), D15 (product analytics), and D10 (interoperability). This is a review checklist, not proof of missing endpoints or authorization to add tables. For every proposed data contract, check export/delete/retention, tenant/user isolation, auditability, idempotency, rate limits and migrations.
