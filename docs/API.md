# Whetzy — API Reference

Full interactive spec: `/api/v1/openapi.json` (dev: http://localhost:8000/docs)

## Conventions

- Base path: `/api/v1`
- Auth: `Authorization: Bearer <access_token>` on all protected routes
- Login uses **form-urlencoded** (OAuth2): `Content-Type: application/x-www-form-urlencoded`
- All other requests use JSON
- `POST /auth/register` → 201 with `{access_token, refresh_token}`
- `POST /auth/login` (form-urlencoded: `username`=email, `password`) → 200 with tokens

## Gotchas

| Endpoint | Gotcha |
|---|---|
| `POST /auth/login` | Uses form-urlencoded, not JSON |
| `POST /quiz/start` | Returns `{session_id, question: {id, ...}}` — `question_id` is at `.question.id` |
| `POST /quiz/answer` | `session_id` is in the **JSON body**, not the URL path |
| `POST /placement/start` | `session_id` is returned in the body; pass it in the body of subsequent calls, not the URL |
| `POST /duels/{id}/answer` | Requires `selected_index` + `response_time_ms` |
| `POST /duels/challenge` | Returns `questions[]` not `question_ids[]` |
| `GET /glossary/{track_id}` | `track_id` is a string (`"track01"`), not an int |

## Auth endpoints

```
POST  /auth/register              → Token (201)  — manda un solo correo, el de verificación (`/verify-email?token=…&lang=es|en`); la bienvenida no (45.2, ADR-66 E2)
POST  /auth/login                 → Token | {mfa_required, mfa_token} (200, form-urlencoded) — con 2FA activada no abre sesión: devuelve el reto (5 min) para `/auth/2fa/login`
POST  /auth/refresh               → Token (200)
GET   /auth/me                    → UserRead (200) 🔒
PATCH /auth/me                    → UserRead (200) 🔒  — update profile (language, display_name, onboarding answers,
                                     target_track_id, target_certification_id — certification tracks only, else 422 —
                                     and onboarding_completed: true, which sets onboarding_completed_at once; 43.3)
DELETE /auth/me/account           → {message} (200) 🔒
POST  /auth/logout                 → {message} (200) 🔒  — sube `jwt_version` (41.18): cualquier access/refresh emitido antes queda inválido, igual que ya hace el cambio de contraseña
PATCH /auth/me/password           → {message} (200) 🔒  — body {current_password, new_password}

POST /auth/forgot-password        → {message} (200) — no enumeration
POST /auth/reset-password         → {message} (200) — body {token, new_password}
POST /auth/verify-email           → {message} (200) — body {token}; la primera vez que verifica la cuenta manda la bienvenida, una sola vez (45.2). OAuth la manda al crear la cuenta, que ya llega verificada
POST /auth/resend-verification    → {message} (200)

GET  /auth/oauth/providers            → {providers: ["github"|"google"|"apple"]} solo los configurados (200; apple, con las cuatro APPLE_*)
GET  /auth/oauth/{provider}/start     → 302 redirect to provider (`?lang=es|en` opcional) — PKCE (S256) + cookie HttpOnly con el `state` (41.14); `lang` va en otra cookie corta y solo se usa si el callback **crea** la cuenta (45.1, ADR-66 E1; uno no válido se ignora)
GET  /auth/oauth/{provider}/callback  → sets cookie + redirect to frontend — 400 si la cookie del `state` no coincide con el de la query (41.14)
POST /auth/oauth/apple/callback      → `form_post` de Sign in with Apple (`code`, `state`; sin `code` → 302 `?oauth_error=cancelled`). Identidad del `id_token` canjeado y verificado (firma, iss, aud, exp, nonce); GET aquí → 405; exento del control de Origin (19.2, preparado sin verificar: H.2)
```

OAuth providers: `github`, `google`, `apple`. Only those with credentials appear in `/providers`: in production, `google` since 2026-10-21; `apple` is prepared but unverified (H.2); `github` has no credentials.
Sign in with Apple is mandatory before any App Store submission once another OAuth provider exists (ADR-13).

## Quiz endpoints

```
POST /quiz/start                  → {session_id, question} 🔒 — body: `mode` (study|review|exam) y, como mucho, UN alcance: `track_id` (la ruta; combinable con los demás), `skill_id`, `module_id` o `domain_id` (Hoy por dominios, 2026-10-26: «Practicar» en la fila de un módulo o de un dominio del examen; el filtro va después del desbloqueo de módulos). Dos de `skill_id`/`module_id`/`domain_id` a la vez → 422. `""` cuenta como ausente (se normaliza a `null`). El alcance se guarda en la sesión (`study_sessions.module_id`/`domain_id`, migración `20261026_quiz_scope`) y rige todas las preguntas, también la `next_question` de `/quiz/answer`
POST /quiz/answer                 → {correct, explanation_es, explanation_en, ...} 🔒 — body: session_id, question_id, response_time_ms y, según el tipo, selected_index (opciones), exec_output (fill_blank_exec, fix_bug, sql_exec, js_exec: la salida que dio el código) o answer_text (fill_blank: lo escrito; se compara recortado y sin mayúsculas) o widget_state (interactive, 40.1: el estado serializado del widget, ≤ 20.000 caracteres en JSON; el servidor lo corrige con el checker de la pregunta, `exact` o `unordered`). Sin exec_output/answer_text/widget_state la respuesta es incorrecta: el servidor no cree al cliente. `widget_target` (interactive): el objetivo, solo ya respondida, para que el cliente vuelva a corregir; null en los demás tipos. La pregunta servida trae `interactive: {widget, params, checker}`, sin `target`. `events[]` (46.1b): hitos que cruzó esa respuesta, cada uno una vez — `level_up {level_before, level}`, `badge_earned {badge_id}`, `mission_completed {mission_id}`, `combo_multiplier {multiplier: 2|3|5}` (al llegar el combo a 3, 7 o 15) `streak_milestone {days: 7|30|100}` y `streak_freeze_used {days}` (46.11: esta respuesta gastó un comodín para salvar la racha); vacío en la reentrega idempotente de un `event_id`
POST /quiz/end                    → {total_questions, correct, accuracy, max_combo, xp_earned, duration_seconds, credits_earned} 🔒 — `credits_earned`: lo que la sesión dejó ganado (módulo, racha, diagnóstico; ECONOMIA §2.2)
GET  /quiz/review-due             → {questions[], count} 🔒  — FSRS review queue
```

## Progress endpoints

```
GET  /progress/dashboard          → overall stats 🔒
GET  /progress/skills             → skill mastery list (?track_id= filter) 🔒
GET  /progress/curriculum         → module/skill tree with BKT gates (?track_id= filter); per skill `lesson_seen`
                                     (lesson opened) and `practice_unlocked` (lesson seen, passed test-out or a module
                                     with a head start in the placement test; 43.5, ADR-65 D7/H.60) 🔒
GET  /progress/predictions        → track completion estimate: skills remaining, XP pace, days (?track_id= required) 🔒
GET  /progress/risk               → churn risk score 🔒
GET  /progress/decaying           → skills whose FSRS stability is decaying (?track_id= filter, 43.4) 🔒
GET  /progress/thresholds         → canonical domain thresholds (mastery, module unlock) 🔒
GET  /progress/activity           → own activity from `responses`: {generated_at, tz_offset_min, today, week, month, daily[30]} where each period is
                                     {answers, correct, accuracy (null if no answers), answering_seconds, active_days} and `daily` is
                                     [{date, answers, correct, answering_seconds}] oldest first, zeros on idle days (?tz_offset_min= -720..840,
                                     default 0, else 422; "day" = user's calendar day; week = last 7 days, month = last 30, both incl. today).
                                     `answering_seconds` is time ANSWERING (sum of response_time_ms, capped at 300 s per answer), not total
                                     study time: lesson reading is not measured 🔒
```

## Placement endpoints

```
POST /placement/start             → {session_id, question} 🔒
POST /placement/answer            → next question or {finished: true, result} 🔒  — exactly 20 questions (43.3, ADR-65 D3):
                                     5 basic, 5 intermediate, 5 advanced, then 5 in the frontier band; on finish it seeds
                                     p_known per module (D4: ≥ 70 % of ≥ 2 → 0.6, else shrunk toward 0.1; never lowers history)
GET  /placement/result            → placement result (last completed placement) 🔒
```

## Duel endpoints

```
POST /duels/challenge                → {duel_id, questions[]} 🔒  — 409 {code: needs_lesson | opponent_needs_lesson}
                                     when either player can't practise the skill yet (43.5, D7)
GET  /duels/my                       → list of my duels 🔒
GET  /duels/{duel_id}/join           → join a duel (returns questions) 🔒
POST /duels/{duel_id}/answer         → {duel_id, answers_so_far, completed, correct, explanation, rival?} 🔒; replay of the same question+choice is idempotent, a different choice returns 409.
GET  /duels/{duel_id}/result         → {status, winner_id, scores} 🔒
```

## Moderation endpoints

Reportar es un registro para que el dueño lo revise, sin cola ni acción
automática. Bloquear es bidireccional: `duels.py` rechaza el reto (403) entre
cualquiera de las dos direcciones, y las ligas ocultan a cada bloqueado de la
liga del otro (19.11).

```
POST   /moderation/report            → {id, reported_id, reason, context, created_at} 🔒 — reason: inappropriate_name|harassment|spam|other; context: duel|league|profile|other. Avisa al dueño por correo (`OWNER_EMAIL`; sin él, solo queda en la bandeja)
POST   /moderation/block             → {user_id, username, display_name, blocked_at} 🔒 — idempotente
DELETE /moderation/block/{user_id}   → 204 🔒
GET    /moderation/blocked           → [{user_id, username, display_name, blocked_at}] 🔒
```

## Tutor endpoint

```
POST /tutor/explain               → {explanation, provider, grounded, times_missed, mode} 🔒 — body `mode`: `why` (default) | `how` | `deep`; `deep` only Pro Max or higher, else 403 `deep_requires_pro_max` before any quota is reserved (ola 2, 2026-10-21; `max_tokens` 500/500/1200); `/auth/me` exposes `tutor_deep_access`. Pro: 429 `tutor_daily_limit` after `TUTOR_DAILY_LIMIT_PLUS` explanations OR `TUTOR_DAILY_TOKEN_LIMIT_PLUS` tokens/day UTC (41.17, engineering backstop, never applies to the ADR-49-unlimited tiers); Pro Max unlimited (38.6). Quota reserved atomically before LLM call, settled to real token count after. 403 `question_reserved` for a `pool == "simulacro"` question, 403 `exam_in_progress` for one in an unsubmitted `MockExamAttempt` of the caller's (41.5). No cupo cuando un `GuardedProvider` configurado cae en el `NullProvider` por dentro (presupuesto agotado o la cadena entera falla) — sí cuando `get_provider()` ya es `NullProvider` a secas (sin API key)
  Body: {question_id, conversation_history?: [...]}
```

## Exam endpoints

Three kinds of sitting share one table and one clock. They differ in how they
are blueprinted and in what passing earns.

```
POST /exams/mock/start                      → certification mock (10.3), body {track_id}
POST /exams/mock/{attempt_id}/submit        → per-domain report; pass/fail + certificate only for a certifying sitting
GET  /exams/mock/{attempt_id}               → rereads a graded attempt
GET  /exams/mock/active?track_id=...&kind=... → restores the newest owned in-progress mock/certifying attempt, original deadline and frozen delivery
GET  /exams/track/active?kind=...&track_id=...&module_id=... → restores the newest owned in-progress track final/test-out (module_id required for test_out)
PUT  /exams/attempts/{attempt_id}/progress   → replaces saved answers + current question index; requires expected_version (409 on stale write)

GET  /exams/track/{track_id}/blueprint      → questions, minutes, pass mark (before committing)
POST /exams/track/{track_id}/start          → course final exam (17.2)
GET  /exams/module/{module_id}/test-out/blueprint → {module_id, skills, questions, duration_minutes, pass_pct, available} — available=false si alguna skill no tiene preguntas para montarla (start respondería 400); 404 si el módulo no existe
POST /exams/module/{module_id}/test-out/start → module test-out (17.2)
POST /exams/track/{attempt_id}/submit       → per-skill report + verdict + certificate

GET  /exams/certification/{track_id}/readiness → readiness score + domain gaps (domain mean over every skill, unassessed = 0; 43.4) 🔒
GET  /exams/certification/{track_id}/access    → price (USD and credits), credit balance, paywall on/off, purchased, can_start (38.7, ADR-83) 🔒
POST /exams/certification/{track_id}/unlock-with-credits → spends CERTIFICATION_PRICE_CREDITS once per track; same request_id = one charge (ADR-83) 🔒
POST /exams/certification/{track_id}/start     → certifying exam: mock blueprint + Whetzy pass mark (38.7) 🔒
GET  /exams/certificates/{code}             → PUBLIC, no auth
GET  /exams/certificates/{code}/badge      → Open Badges 3.0 JSON-LD (29.10), PUBLIC
GET  /exams/certificates/{code}/qr         → QR code PNG for verification URL (29.10), PUBLIC
```

| Endpoint | Gotcha |
|---|---|
| `POST /exams/track/{...}/submit` | The path parameter is the **attempt id**, not the track id |
| `GET /exams/mock/active`, `GET /exams/track/active` | Authenticated owner only; returns only an `in_progress` attempt and the original `expires_at`; 404 when none exists; never returns another user's attempt |
| `PUT /exams/attempts/{attempt_id}/progress` | Full replacement with optimistic `expected_version`; 404 for another owner, 409 for stale version/finished/expired attempt, 422 for undelivered question IDs or invalid position; server never accepts client-supplied question snapshots/deadlines |
| `POST /exams/track/{track_id}/start` | 400 on a certification track — use `/exams/mock/start` instead |
| `POST /exams/mock/{...}/submit` | Never a scaled score. A plain mock has no pass; a certifying sitting (`kind=certifying`) adds `passed`, `pass_pct`, `pass_note_*` and, if passed on time, `certificate` |
| `POST /exams/certification/{track_id}/start` | 402 `certification_purchase_required` only with `CERTIFICATION_PAYWALL=true` and no purchase; one purchase covers every retake (ADR-49) |
| `POST /exams/certification/{track_id}/unlock-with-credits` | 409 `insufficient_credits` (nothing charged), 409 `certification_unlock_not_required` with the paywall off, 409 `certification_not_available` without the reserved bank; already bought → 200 without charging (ADR-83) |
| Certification mock `pass_pct` | `null` — only `track_final` and `test_out` carry a pass mark |
| Late submission | Still graded but `status` becomes `expired` and earns **no** certificate |
| `GET /exams/certificates/{code}` | **Unauthenticated**: the 128-bit code is the only key |
| `GET /exams/certificates/{code}/badge` | Returns `application/ld+json`; signed with Ed25519 only when `OB_SIGNING_PRIVATE_KEY` is set |
| `GET /exams/certificates/{code}/qr` | Returns `image/png`; encodes `whetzy.com/verify/{code}` |
| Certificate uniqueness | One per (user, track); re-sitting returns the same code |

## Glossary endpoints

```
GET  /glossary/{track_id}  → [{id, track_id, skill_id, term_es, term_en, definition_es, definition_en, source, order}]
```

`track_id` is a string like `"track01"`. Unauthenticated. `skill_id` is nullable: a value links a term to one curriculum skill; `null` preserves legacy track-wide reference terms. The endpoint still returns the track's terms; the client filters skill-linked terms for the active skill.

## Public profile endpoint

```
GET  /profiles/{username}  → {username, display_name, avatar_emoji, joined_at, current_streak, mastery_avg, skills_mastered, certificates: [{code, track_name_es, track_name_en, issued_at}], projects_completed: [{slug, name_es, name_en, completed_at}]}  PUBLIC, no auth
```

404 for an unknown or inactive `username` (0.3), and always while `PUBLIC_PROFILES_ENABLED` is false (default) — no privacy opt-out column yet
(same shape as `GET /exams/certificates/{code}`, unauthenticated by the same
logic: a public identifier is enough). `mastery_avg`/`skills_mastered` come
from `UserSkillState`/`MASTERY_THRESHOLD`; `certificates` excludes revoked;
`projects_completed` only lists `ProjectSubmission.completed=true`.

## Bootcamp endpoints

```
GET  /bootcamps                    → [{id, slug, name_es, name_en, description_es, description_en, duration_weeks, daily_goal_minutes, icon, color, order}]
GET  /bootcamps/{slug}             → {…bootcamp, weeks: [{id, week_number, track_id, title_es, title_en}]}
POST /bootcamps/{slug}/enroll      → {id, bootcamp_id, started_at, current_week, completed_at} 🔒  201 | 409 already enrolled
GET  /bootcamps/{slug}/progress    → {id, bootcamp_id, started_at, current_week, completed_at} 🔒  404 if not enrolled
```

List and detail are unauthenticated; enroll and progress require login.

## Projects endpoints

```
GET  /projects                         → [{id, slug, track_id, runtime, name_es, name_en, description_es, description_en, difficulty, source_url, source_license, order}]  ?track_id=&runtime=
GET  /projects/{slug}                  → {…project, steps: [{id, step_number, title_es, title_en, instructions_es, instructions_en, starter_code, test_code}]}
POST /projects/{slug}/start            → {id, project_id, current_step, completed, started_at, completed_at} 🔒  201 | 409 already started
GET  /projects/{slug}/progress         → {id, project_id, current_step, completed, started_at, completed_at} 🔒  404 if not started
POST /projects/{slug}/submit-step      → {submission, step_passed, error, timed_out} 🔒  body: {step_number, code, passed?}
SQL: el servidor ejecuta los tests. Python/JS: guarda el código, pero ignora el resultado del navegador y devuelve error=server_verification_unavailable; no avanza el paso ni completa el proyecto sin verificación confiable.
```

List and detail are unauthenticated; start, progress and submit-step require login.

## Lessons endpoints

```
GET  /lessons/{skill_id}   → {skill_id, lesson_es, lesson_en, example_code} 🔒  — records the lesson as seen; since
                            43.5 practising (study/review) a skill requires it, a passed test-out or placement head start
```

## Badges & missions endpoints

```
GET  /badges               → user's earned badges 🔒
GET  /missions             → active missions + progress 🔒
```

## League endpoints

```
GET  /league/current       → current week's league standings 🔒 — `last_week_movement`: `promoted` | `demoted` | `stayed` | null (top 5 / bottom 5 of a league of ≥ 10 move one tier when the new week starts; 2026-10-21)
GET  /league/history       → past league results for current user 🔒
PUT  /league/participation {participate: bool} → current standings + {participating} 🔒 — ligas opcionales (35.4): fuera, `standings` vacío y nadie te ve; XP, nivel y racha siguen
```

## Reports endpoints

```
POST /reports/question                      → submit a broken-question report 🔒
GET  /reports/question/{question_id}        → get reports for a question (admin) 🔒
```

`GET /reports/question/{question_id}` returns only the caller's own reports (no admin key; scoped by `user_id`).

## Push notification endpoints

```
GET    /push/vapid-key            → {public_key} — VAPID public key for ServiceWorker
POST   /push/subscribe            → subscribe to web push 🔒
DELETE /push/subscribe            → unsubscribe 🔒
GET    /push/preferences          → {push_streak_enabled} 🔒
PATCH  /push/preferences          → {push_streak_enabled} 🔒  body: {streak_enabled}
POST   /push/streak-reminder      → trigger a streak reminder; requires a request signed with HMAC (`X-Admin-Timestamp`, `X-Admin-Nonce`, `X-Admin-Signature`; `scripts/admin_request.py`), not a plain `X-Admin-Key`; not a user session
```

## ML endpoints

```
GET  /ml/version           → {version, accuracy, deployed_at} — current model info
GET  /ml/ab-stats          → cohort stats (BKT vs DKT); since 51.6 selection is BKT for every cohort (admin)
POST /ml/rollback          → 503 `durable_ml_rollback_unavailable`; fail-closed until desired version is durable and all workers can converge/recover (Owner + 2FA)
```

Routes marked (admin) require a logged-in `owner` session with 2FA (`require_admin`), not a script key.

## Analytics endpoints

```
GET  /analytics/dashboard  → funnel + retention dashboard (admin)
GET  /analytics/funnel     → per-step funnel counts (admin)
GET  /analytics/fx ?days   → skip rate per fx tier + downgrade flag (admin, 46.6a)
GET  /analytics/conversion ?days → registrations → first answer → checkout_viewed → checkout_opened (by plan; anonymous visits, `checkout_unit: "visits"`) → subscription_started, plus first-session survey answers with n and `sample_too_small` (< 30) (admin, 46.6); also in /analytics/dashboard as `conversion_steps`
POST /analytics/client-events → 202 {accepted}; batch of 1–50 fx_emitted / fx_skipped / sound_toggled / haptic_toggled / checkout_viewed / checkout_opened (`plan`) / first_session_survey (`answer`: a_lot | somewhat | not_really, no free text), closed schema (422 otherwise), stored without user_id or IP (ADR-68), 30 batches/min per user 🔒
```

`GET /analytics/funnel`, `/dashboard`, `/conversion` and `/fx` require a request signed with HMAC (`X-Admin-Timestamp`, `X-Admin-Nonce`, `X-Admin-Signature`; `scripts/admin_request.py`), not a plain `X-Admin-Key` (key: `CONTENT_ADMIN_KEY`); `POST /analytics/client-events` does not.

## Billing endpoints

```
POST /billing/checkout     → {checkout_url} 🔒  — Stripe checkout session (accepts eu_withdrawal_waiver: bool). **Sin uso:** el dueño descartó Stripe (H.29); la web paga con Paddle en `/checkout`
GET  /billing/subscription → {is_premium, subscription_status, subscription_tier, subscription_provider, stripe_customer_id, stripe_subscription_id} 🔒 — subscription_provider: "stripe" | "revenuecat" | "paddle" | null
POST /billing/webhook      → Stripe webhook (unsigned traffic rejected by HMAC). **Sin uso** (H.29)
POST /billing/revenuecat/webhook → RevenueCat webhook (17.14, mobile IAP, sandbox) — Authorization header secret, 503 until REVENUECAT_WEBHOOK_AUTHORIZATION is set
GET  /billing/paddle/config → {enabled, environment, client_token, prices{plus,pro,certification,plus_annual,pro_annual}} — público: lo que la web necesita para abrir Paddle.js (H.29); enabled=false hasta configurar PADDLE_CLIENT_TOKEN y un precio
POST /billing/paddle/cancel → {cancel_requested, access_until} 🔒 — cancela la suscripción de Paddle al final del periodo pagado (H.29); 404 si no tiene una, 502 si Paddle no la acepta. El estado lo escribe el webhook
```

## Session & 2FA endpoints

```
GET  /auth/sessions                      → [{id, device, ip, last_seen}] 🔒
POST /auth/sessions/{session_id}/revoke  → {revoked} 🔒 — cierra esa sesión
GET  /auth/2fa/status                    → {enabled, backup_codes_left} 🔒
POST /auth/2fa/setup                     → {secret, qr_uri, qr_svg, backup_codes[10]} 🔒 — TOTP, aún sin activar; 409 `2fa_already_enabled` si ya está activa (rehacer el alta la apagaría sin código)
POST /auth/2fa/enable                    → {message} 🔒 — confirma con un código válido; 400 si no lo es
POST /auth/2fa/disable                   → {enabled: false} 🔒 — exige `{code}` (TOTP o de respaldo); 400 si no vale
POST /auth/2fa/verify                    → {verified} 🔒
POST /auth/2fa/login                     → Token — segundo paso del login: `{code, mfa_token?}`; sin `mfa_token` lo lee de la cookie HttpOnly `whetzy_mfa` (vuelta de OAuth a `/auth?mfa=1`). 400 código malo, 401 reto caducado, 429 bloqueo por intentos
```

## Economy endpoints

Créditos por lotes FIFO con caducidad; el saldo se deriva sumando el ledger, no
se guarda en ninguna columna.

```
GET  /economy/prices            → {credit_value_usd, grifos[], sumideros[], learning_monthly_cap} — público; solo lo cableado (referidos con `milestones`; diagnóstico, módulo, skill saltada, rachas de 7 y 30 días; comodín de racha e informe de dominio)
GET  /economy/balance           → {balance, currency, expires_in_days} 🔒 — días hasta que caduque el primer lote con saldo (0 = nada)
GET  /economy/referral/code     → {code, share_url} 🔒 — lo crea (y lo guarda) si no existe
POST /economy/promo/redeem      → {credits, balance, message} 🔒 — solo web (X-Platform ios/android → 403); rate limit 5/10 min por usuario
GET  /email/unsubscribe         → página HTML — público, `?token=`; baja de los correos de ofertas (el enlace del correo)
POST /email/unsubscribe         → {unsubscribed} — público, `?token=`; «One-Click» de RFC 8058 (Gmail, Yahoo)
PATCH /email/preferences        {marketing: bool} → {marketing} 🔒 — interruptor de Yo → Ajustes
POST /economy/referral/activate → {activated, referrer_id} 🔒 — registra el referido (`pending`) y le da 200 créditos; activación y abono, en `referral_program_loop` (ADR-57)
GET  /economy/streak-freeze     → {price, balance, held, max_held, purchases_this_week, max_per_week, can_buy, blocked_by} 🔒 — comodín de racha (35.3)
POST /economy/streak-freeze     {request_id: uuid} → mismo cuerpo + {replayed} 🔒 — compra con créditos; 409 `insufficient_credits` · `max_held` · `weekly_limit`; el mismo `request_id` nunca cobra dos veces
POST /mastery-reports           {request_id: uuid} → 201 {code, created_at, snapshot} 🔒 — informe de dominio (ECONOMIA §2.3): cobra 300 créditos; el mismo `request_id` devuelve el mismo informe sin cobrar; 409 `insufficient_credits`
GET  /mastery-reports           → {reports: [{code, created_at}]} 🔒 — los míos
GET  /mastery-reports/{code}    → {code, created_at, snapshot} — PÚBLICO, sin sesión, como un certificado: instantánea con fecha (nombre y usuario públicos, dominio por ruta, skills dominadas, precisión, racha máxima; sin email)
```

## Instructor marketplace endpoints

Reparto 80/20 (ADR-41; `payment_service.INSTRUCTOR_SHARE`) tras la comisión de Paddle (7,5 %) y la retención del 22 % que fija
H.29. El pago se acumula en una fila por instructor y mes, no una por matrícula.

```
POST  /instructor/courses                     → {id, …} 🔒 — publicar curso
GET   /instructor/courses                     → [{…}] 🔒
POST  /instructor/courses/{course_id}/enroll  → {enrollment_id, payout_id, desglose} 🔒 — sin body: el importe es `price_cents` del curso; 403 si no está `published` o es tu propio curso, 409 si ya inscrito, **402 siempre que `price_cents > 0`** (41.6): no existe ningún producto Paddle de curso (Paddle HUMAN-BLOCKED), así que no hay manera de confirmar el cobro — antes de esto se inscribía gratis y aun así creaba un `InstructorPayout` real
GET   /instructor/analytics                   → {total_earnings_cents, …} 🔒
GET   /instructor/payouts                     → [{period_start, earnings_cents, …}] 🔒
GET   /instructor/profile                     → {display_name, bio, avatar_url, website} 🔒 — se crea el instructor si el usuario aún no lo era (28.8: `ProfileTab` no llamaba a nada)
PATCH /instructor/profile                     → {display_name, bio, avatar_url, website} 🔒 — todos los campos opcionales, solo se actualiza lo enviado
```

## Experiment endpoints

```
GET /experiments/flags → {"nombre_del_experimento": "A" | "B"} 🔒
```

La variante sale de un hash de (experimento, usuario), no de un sorteo: el mismo
usuario cae siempre del mismo lado aunque se pierda la fila.

## Webhook endpoints

```
POST /webhooks/paddle → {received} — público; Paddle Billing: cabecera Paddle-Signature (ts=..;h1=..), HMAC-SHA256 de "ts:cuerpo" con PADDLE_WEBHOOK_SECRET, 5 s de tolerancia; 401 firma mala, 503 sin secreto, 500 si falla al procesar (Paddle reintenta)
```

Sin `PADDLE_WEBHOOK_SECRET` configurado **rechaza** con 503. Falla cerrado a propósito:
lo que no se puede verificar no se acepta.

## Content endpoints (admin)

All content routes require a request signed with HMAC (`X-Admin-Timestamp`, `X-Admin-Nonce`, `X-Admin-Signature`; `scripts/admin_request.py`), not a plain `X-Admin-Key` (key: `CONTENT_ADMIN_KEY`).

```
GET   /content/tracks                       → all tracks with stats
PATCH /content/questions/{question_id}      → versioned edit (bumps content_version)
POST  /content/generate                     → LLM author agent — generate questions
POST  /content/qa                           → run QA checks on a question
POST  /content/qa/batch                     → batch QA pass
POST  /content/duplicates                   → embedding-based duplicate detection
```


## Admin endpoints

Admin routes require a logged-in `owner` session with 2FA (`require_admin` / `require_owner`), not a script key.

**Privileged mutation replay contract (QA-23-005):** the covered commands require a live Owner token carrying `sid` plus an `Idempotency-Key` UUIDv4. Its SHA-256 fingerprint binds actor, session, HTTP method/path, resource target and canonical command fields. Same key + same fingerprint + same live session returns the stored response without re-running the transition. A key reused with another command, target, actor or session returns 409 `idempotency_key_reused`; a known failed command is retained and returns 409 `action_previously_failed`; a durable pending result returns 409 `action_outcome_unknown` and is never automatically retried. Legacy Owner tokens without `sid` receive 403 `owner_session_required`. Use the read-only status endpoint below to reconcile a key; never generate a fresh key just to retry an uncertain command.

### Instructor moderation (28.6)
```
GET   /admin/instructor/courses                      → paginated course list with instructor info 🔒 admin — ?status=draft|published|archived|rejected &page= &per_page=
PATCH /admin/instructor/courses/{course_id}/status   → approve/reject/archive a course 🔒 admin — ?new_status=published|rejected|archived|draft; requires Idempotency-Key UUIDv4; row lock + same-key replay
GET   /admin/instructor/payouts                      → paginated payout list 🔒 admin — ?status=pending|processing|completed|failed &page= &per_page=
PATCH /admin/instructor/payouts/{payout_id}/status   → change payout record status 🔒 admin — ?new_status=pending|processing|completed|failed; requires Idempotency-Key UUIDv4; row lock + replay; does not transfer money
```

### Content management
```
GET  /admin/content/gaps                 → gaps in question coverage
GET  /admin/content/parity               → parity check across languages
GET  /admin/content/studio/tree         → ficheros de content/{questions,lessons,glossary} con su nº de elementos 🔒 owner+2FA — Content Studio, solo lectura (docs/COMMAND_CENTER.md §6)
GET  /admin/content/studio/file         → los elementos de un fichero + su validación estructural + `db` (versión, Elo, respuestas) 🔒 owner+2FA — ?path=questions/…json; 404 si sale de content/
POST /admin/content/studio/validate     → validación de un borrador {path, index, fields}; no guarda nada 🔒 owner+2FA
POST /admin/content/studio/diff         → parche `git apply` del borrador {path, edits[]} + efecto al desplegar (versión, respuestas, calibración); no guarda nada 🔒 owner+2FA — 422 con `detail.code`
```

### Academic Intelligence (Slice 5)
```
GET  /admin/academic/calibration         → BKT y Elo frente a las respuestas reales: {bkt|elo: {n, users, brier, ece, auc, enough, bins[]}} 🔒 owner+2FA — `enough=false` por debajo de CALIBRATION_MIN_*; sin ids de personas
GET  /admin/academic/questions           → las 50 preguntas (≥ 30 respuestas) cuyo acierto más se aparta de `expected_p`, con el acierto por `question_version` 🔒 owner+2FA
```

### Correo (H.30)
```
GET  /admin/email/status                 → {provider, configured, from, …} 🔒 owner — si el correo sale y por dónde; nunca devuelve la clave
POST /admin/email/test                   → {sent, provider, to} 🔒 owner — sends a real test email (query `to`, default Owner); requires Idempotency-Key UUIDv4; commits `pending` before provider call; explicit Resend/SMTP rejection is durably `failed` (same-key retry: 409); ambiguous HTTP/transport outcome stays `pending` (same-key retry: 409) and is never auto-retried
```

### Economy & credits
```
GET  /admin/economy/credits              → credit summary (emitted/spent/expired, sink/source ratio, inflation alert) + ledger rows
GET  /admin/economy/k-factor             → K-factor statistics
GET  /admin/economy/referrals            → {referrals[], total, limit, offset, segment} — `?status=all` o uno o varios de pending|activated|credited|rejected|clawed_back separados por comas (422 con otro valor), `&segment&limit` (50 por defecto, ≤ 500) `&offset`; `total` cuenta el filtro entero (estado y segmento), no la página. El clawback pide `activated,credited` al servidor y pagina de 20 en 20 (44.3)
POST /admin/economy/referrals/{referral_id}/clawback → {referral_id, reason, recovered_credits, unrecovered_credits, milestone_revoked} 🔒 admin — `{reason: refund|ban|fraud}` + Idempotency-Key UUIDv4; locks referral then beneficiary before reading balance/milestone; 404 if missing, 409 if closed
GET  /admin/reports/recent               → {reports[]} ?limit&reason — reportes de alumnos con su nota (incluye `ai_explanation`)
GET  /admin/economy/scorecard            → 5 KPI metrics vs m3/m6/m12 targets (ECONOMIA.md §7) 🔒 admin — ?segment=all|es|en &days=30
POST /admin/promo/batch ?code_type&credits&count&max_uses&language&campaign_id&expires_days → {count, codes[], csv} — requires Idempotency-Key UUIDv4; same-key replay returns the exact same codes/CSV; only internal promo row IDs/count are stored in AdminActionLog, never redeemable code strings
```

### GDPR & user management
```
GET  /admin/gdpr/deletions               → pending deletion requests
GET  /admin/gdpr/exports                 → pending data export requests
POST /admin/gdpr/deletions/{user_id}/cancel → cancel pending deletion requests once; requires Idempotency-Key UUIDv4 and replays the original response
GET  /admin/users ?q&page                → {items[], page, page_size: 20, total} 🔒 owner con 2FA (403 `2fa_required` sin ella) — busca por email, usuario o prefijo de id (`q` ≥ 3 caracteres, 422 si no); cada item: id, username, `email_masked` (`fe***@gmail.com`), created_at, status (active|suspended). No queda en el registro (44.1)
GET  /admin/users/{user_id}              → {account, plan, progress, security, gdpr} 🔒 owner con 2FA — la ficha (PLAN_BACKOFFICE B3), con el email completo y sin contraseñas; abrirla escribe una fila `view` en `admin_action_log`; 404 si no existe (44.1)
POST /admin/users/{user_id}/actions/{action} → `{ok, action, data, replayed}` 🔒 Owner con 2FA y sesión autenticada con `sid`; exige header `Idempotency-Key` con UUID v4. La huella SHA-256 liga Owner, sesión, destinatario, acción y body normalizado. Repetir misma clave + misma huella desde la misma sesión devuelve el resultado original (`replayed=true`) sin volver a mutar. Reutilizar la clave con otro body/acción/destinatario/sesión devuelve 409 `idempotency_key_reused`; una clave cuyo resultado sigue `pending` devuelve 409 `action_outcome_unknown`; una acción que ya falló de forma conocida conserva su clave y los reintentos idénticos devuelven 409 `action_previously_failed`. Ningún resultado incierto se reintenta automáticamente. Tokens Owner heredados sin `sid` reciben 403 `owner_session_required`. B4 (44.2): `resend_verification` (409 si ya está verificado; 503 sin proveedor de correo en producción), `close_sessions` (`jwt_version` + refrescos revocados), `unlock` (borra sus intentos fallidos; `data.cleared`), `grant_plan` (`tier` plus|pro, `days` 1–90), `suspend` (cierra también las sesiones; 409 contra uno mismo) y `reactivate`. Body `{reason}` obligatorio (422 vacío o en blanco); cada mutación exitosa y los rechazos/replays dejan evidencia mínima en `admin_action_log`; la clave es UUIDv4 y la autenticación no reemplaza la protección CSRF de cookies; acción desconocida o usuario inexistente 404
GET  /admin/users/{user_id}/actions/{action}/status?idempotency_key → {status, data, reason, same_session} 🔒 Owner con 2FA — consulta de solo lectura para reconciliar una clave propia tras perder la respuesta; solo el actor original y el mismo target/action pueden verla. `success` y `failed` son resultados conocidos; `pending` sigue siendo outcome desconocido. Una sesión nueva puede inspeccionar, nunca repetir la mutación. 404 si la clave no pertenece a esa combinación.
GET  /admin/actions/{action}/status?idempotency_key → {status, data, reason, same_session} 🔒 Owner con 2FA — estado read-only de las mutaciones privilegiadas cubiertas por QA-23-005; no repite operaciones. Para `promo_batch`, `data` devuelve el recuento y nunca los IDs internos ni los códigos promocionales.
GET  /admin/action-log ?page              → {items[], page, page_size: 20, total} 🔒 owner con 2FA — registro de administración (pestaña «Registro», 44.3); promo_batch muestra solo `count` y oculta IDs internos; request_id correlaciona el cambio con logs operativos y se minimiza a los 90 días
GET  /admin/action-failures ?limit&offset → {items[], total, limit, offset} 🔒 owner con 2FA — evidencia mínima de errores 5xx de acciones administrativas: request_id, method, route template, status_code, error_type, created_at; nunca incluye payloads ni datos sensibles
GET  /admin/billing/provider-events → {events[], total, limit, offset} 🔒 owner con 2FA — query `event_status=manual_review|reviewed&limit&offset`; metadatos mínimos de eventos Stripe/RevenueCat; no devuelve webhook bodies, email, datos de tarjeta ni credenciales
POST /admin/billing/provider-events/{provider_event_id}/review → {id, event_id, status: reviewed} 🔒 owner con 2FA — body {reason} + Idempotency-Key UUIDv4; marks the event inspected, locks the row, no refund/cancel; 404 missing, 409 if no longer pending
GET  /admin/moderation/reports ?state=open|resolved&page → {items[], open_count, total, page, page_size: 20} 🔒 owner con 2FA — bandeja de reportes entre usuarios (App Store 1.2), del más nuevo al más viejo; `total` del estado pedido, `open_count` de abiertos; cada item: id, reason, context, created_at, resolved_at, reporter {id, username}, reported {id, username, display_name, status, open_reports}
POST /admin/moderation/reports/{report_id}/resolve → {ok, id, resolved_at} 🔒 owner con 2FA — body `{reason}` + Idempotency-Key UUIDv4; locks report row and replays exact response; 404 if missing, 409 if already resolved with a different key
```

### Metrics & analytics
```
GET  /admin/metrics/funnel               → conversion funnel metrics
GET  /admin/metrics/ttfq                 → time-to-first-question metrics
GET  /admin/metrics/users                → user engagement metrics
GET  /admin/metrics/engagement           → quiz sessions, accuracy, retention D30, duels, top skills 🔒 admin
GET  /admin/metrics/reports              → question reports summary by reason + most reported 🔒 admin
```

### Operations
```
GET  /admin/ops/database                 → database health & stats
GET  /admin/ops/deploy-info              → Alembic head, app version, Railway deployment 🔒 admin
GET  /admin/ops/errors                   → recent error logs
GET  /admin/ops/health                   → system health status
GET  /admin/ops/tutor-usage              → per-user and per-day tutor explanation counts 🔒 admin
```

### KPI Dashboard
```
GET  /admin/kpi/dashboard                → consolidated KPIs with M3/M6/M12 objectives 🔒 owner
```

### Revenue
```
GET  /admin/revenue/churn                → churn analysis
GET  /admin/revenue/conversions          → conversion funnel (trial → paid)
GET  /admin/revenue/mrr                  → monthly recurring revenue
```

### Security
```
GET  /admin/security/auth-events         → authentication event log
GET  /admin/security/ip-analysis         → IP reputation & geo analysis
GET  /admin/security/lockouts            → account lockout events
GET  /admin/security/rate-limit-hits     → rate-limit denial stats (22.1)
```
## Export endpoints

```
GET  /export/data          → GDPR data export (JSON) 🔒
```

## Privacy endpoints (21.3)

```
POST   /privacy/ccpa-opt-out      → Record CCPA "Do Not Sell/Share" opt-out 🔒
DELETE /privacy/ccpa-opt-out      → Revoke CCPA opt-out (opt back in) 🔒
GET    /privacy/ccpa-disclosure   → CCPA data-collection disclosure (§1798.100) — public
GET    /privacy/rights            → Jurisdiction-aware privacy rights summary — public
```

## Newsletter endpoints

```
POST /newsletter/subscribe      {email, language?} → 202 {status} — público; crea sin confirmar y manda el correo; misma respuesta exista ya el email o no, y si está dentro del enfriamiento de reenvío (5 min)
GET  /newsletter/confirm        → página HTML — público, `?token=&lang=`; solo muestra el botón, no confirma (así lo sigue un escáner de enlaces sin confirmar nada)
POST /newsletter/confirm        → página HTML — público, `?token=`; confirma — lo dispara el botón de la página de arriba
GET  /newsletter/unsubscribe    → página HTML — público, `?token=&lang=`; solo muestra el botón, no da de baja
POST /newsletter/unsubscribe    → página HTML — público, `?token=`; da de baja — el botón, y también «One-Click» de RFC 8058 (Gmail, Yahoo)
```

## Health endpoints

```
GET  /health/live    → {status: "ok"} — liveness probe (always 200)
GET  /health/ready   → {status: "ready"} — readiness probe (503 if DB down)
GET  /health         → {status: "healthy"}
GET  /              → {name, status, version}
```

## Rate limits

| Path prefix | Limit |
|---|---|
| `/api/v1/auth/{login,register,forgot-password,reset-password,resend-verification,verify-email,oauth,2fa}*` | 60 req/min per IP (`AUTH_RATE_LIMIT`) |
| `/api/v1/tutor/*` | 60 req/min per IP (`AUTH_RATE_LIMIT`) |
| All other routes | 120 req/min per IP |

429 responses include `Retry-After` header.

## Route count

164 paths (160 under `/api/v1/` + 4 root: `/`, `/health`, `/health/live`, `/health/ready`).
Some paths have multiple HTTP methods, giving **174 method+path endpoints** total.
Verified locally on `claude/ultracode-0-docs-sync` (base `0de27ad`):
`python -c "from app.main import app; spec=app.openapi(); print(len(spec['paths']), sum(len(v) for v in spec['paths'].values()))"`
→ `164 174`.






## Addendum — API inventory and D01–D15 — 2026-11-29

The path/method counts above are a historical snapshot from branch `claude/ultracode-0-docs-sync` at commit `0de27ad`; they are not a current route count for PR #489. Regenerate OpenAPI and compare router files on the candidate SHA before using the totals operationally. The D01–D15 catalog in `WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` does not add endpoints. Evidence snapshots, assistance events, credentials, experiments or LMS integrations require versioned API contracts, authorization, privacy/export/delete and backward-compatibility review before implementation.


## Timeout del cliente API — contrato operativo de frontend

El cliente impone deadlines de 30 s por defecto, 45 s para rutas de tutor y 60 s para exportación. El tiempo cubre recepción de respuesta y parseo del body. El timeout genera una señal local de resultado incierto (outcome unknown), no prueba que el servidor cancelara o revirtiera la operación.

Para POST de Quiz, un timeout no se encola como respuesta offline y no se reenvía automáticamente. El frontend pide actualizar/reconciliar estado antes de otro intento. Los consumidores de pagos, certificados, duelos y demás mutaciones necesitan sus propias claves de idempotencia server-side y pruebas de reconciliación.

Este contrato no reemplaza timeouts de DB/provider/worker ni confirma ejecución. Tests de fetch colgado, body colgado y refresh transitorio están escritos, no ejecutados en CI.
