> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — API e integraciones

Documentación de la API pública: [`docs/API.md`](docs/API.md) (se mantiene allí) y OpenAPI en `/api/v1/openapi.json`. Este documento resume **integraciones externas** y el **inventario real de rutas**.

## 1. Integraciones externas

| Integración | Para qué | Estado | Evidencia |
|---|---|---|---|
| Paddle Billing | Web: suscripciones y certificación (MoR) | **Vivo** | `webhooks.py:102`; `paddle_billing.py`; `frontend/src/lib/paddle.ts` |
| RevenueCat | Tiendas móviles | **Esqueleto** (503 sin `REVENUECAT_WEBHOOK_AUTHORIZATION`) | `billing.py:149-191` |
| Stripe | Residual | Backend vivo, sin llamador en el front; el dueño lo descartó | `billing.py:67-146`; `paddle_billing.py:1` |
| Groq | LLM del tutor y generación | Activo si hay `GROQ_API_KEY`; si no, `NullProvider` | `services/ai/provider.py:321-339` |
| GitHub, Google, Apple (OAuth) | Login social | Google configurado en producción (`/oauth/providers` → `["google"]`, observado); Apple sin verificar contra Apple (H.2) | `oauth.py`; GET de esta misión |
| Resend / SMTP | Correo | Orden Resend > SMTP > log; en producción sin proveedor, 503 en forgot/resend (`auth.py:610-621`). Cuál está configurado: **no verificado** | `email.py:570-601` |
| Web Push (VAPID) | Avisos | Suscripción y envío implementados; **sin manejador en el SW** | `push_service.py`; `sw.js` |
| Sentry | Errores | Desactivado (`SENTRY_DSN=""`); `send_default_pii=False` | `error_tracking.py:50`; `config.py:225` |
| PostHog | Analítica de producto (decisión del dueño) | Conectores documentados en `docs/CONECTORES.md`; qué eventos salen a PostHog desde el cliente: **no verificado** (el cliente envía a `/analytics/client-events`, almacenamiento propio) | `fxAnalytics.ts` |
| Cloudflare Pages / Railway / Codemagic | Alojamiento y compilación móvil | Ver Despliegue | `infra/cloudflare.tf`, `railway.toml`, `codemagic.yaml` |
| Metricool, Typefully, Mixpanel, HubSpot, etc. | Conectores de marketing del entorno de Claude | Sin código en el repo; `H.44`/`H.45` del ledger los listan como a medio conectar | `docs/CONECTORES.md` |

## 2. Webhooks entrantes

| Ruta | Verificación | Idempotencia / orden | Notas |
|---|---|---|---|
| `POST /api/v1/webhooks/paddle` | HMAC-SHA256 `ts:cuerpo`, tolerancia 5 s | `paddle_events` por `event_id`; bloqueo por alumno; watermark de eventos `processed`; grants solo con fecha válida/futura | Fallo de cancelación remota tras reembolso y fechas ambiguas → `manual_review` |
| `POST /api/v1/billing/revenuecat/webhook` | Authorization en tiempo constante; HMAC opcional con `X-RevenueCat-Webhook-Signature` si `REVENUECAT_WEBHOOK_HMAC_SECRET` está configurado (cuerpo crudo + tolerancia 300 s) | `billing_provider_events` por `provider+event_id`, entidad HMAC; solo `processed` avanza orden | `TRANSFER` y reembolsos (`CANCELLATION`/`EXPIRATION` con `CUSTOMER_SUPPORT`) → `manual_review`; `CANCELLATION` con `BILLING_ERROR` no revoca acceso y espera `EXPIRATION`; tipos desconocidos → `ignored_unsupported`. |
| `POST /api/v1/billing/webhook` | `stripe-signature` con `construct_event` | Ledger idempotente/ordenado y entidad HMAC; precio reconocido + `current_period_end` futuro para grants | Residual sin activación live; eventos ambiguos → `manual_review` |
| `POST /api/v1/auth/oauth/apple/callback` | `state` + cookie + `id_token` | `oauth_states` de un solo uso | Exento de CSRF por diseño |

## 3. Contrato frontend/backend

- Cliente único `frontend/src/services/api.ts` (2120 líneas). Existe un test de contrato CORS (`backend/tests/test_e2e_cors_contract.py`) y la matriz de autorización; **no existe** generación automática del cliente desde OpenAPI: los tipos se mantienen a mano (**Parcialmente verificado**: no encontré generador en `package.json`, pero no revisé todos los scripts).
- Divergencia conocida: `GET /content/tracks` devuelve `total_questions` numérico a cualquier autenticado en `master`; la rama #410 lo hace `int | None` (nullable para Free). Es un cambio de contrato **compatible** pero obliga a que el cliente trate `null`.

## 4. Inventario de rutas (generado del router)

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


PR #523 propone una cola de lectura de webhooks con revisión manual en `GET /api/v1/admin/billing/provider-events/review` (Owner + 2FA). Devuelve solo metadatos y referencias pseudónimas; nunca payload bruto, aliases de RevenueCat ni subscription IDs sin proteger. La resolución de `TRANSFER` y de reembolsos (`CANCELLATION`/`EXPIRATION` con `CUSTOMER_SUPPORT`) y la retención del ledger siguen requiriendo decisión del Owner; `BILLING_ERROR` no revoca acceso antes de `EXPIRATION`.
