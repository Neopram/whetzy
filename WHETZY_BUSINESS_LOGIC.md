> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Lógica de negocio

Planes, precios, créditos, referidos, reembolsos, ciclo de vida de la cuenta y tutor IA. Regla del proyecto: **no se cambian precios, límites ni prestaciones sin autorización del dueño** (ADR-41/49/58). Todas las cifras de abajo son las del código, no promesas de la web.

## 1. Diagrama 7 — Ciclo de vida de la cuenta

```mermaid
stateDiagram-v2
    [*] --> Registrada: POST /auth/register o OAuth
    Registrada --> Activa: sesión inmediata, email_verified=false
    Activa --> Verificada: POST /auth/verify-email
    Activa --> Suspendida: acción de administración suspend
    Verificada --> Suspendida: acción de administración suspend
    Suspendida --> Activa: acción reactivar
    Activa --> BorradoPendiente: DELETE /auth/me/account, gracia 30 días
    Verificada --> BorradoPendiente: DELETE /auth/me/account
    BorradoPendiente --> Activa: login en gracia con 2FA si la hay
    BorradoPendiente --> Purgada: purga cada 6 h cuando vence
    Purgada --> [*]: fila anonimizada
```

Fuente (**Verificado** por el agente y contrastado en `account_deletion.py:129-262`): la purga borra `_OWNED_TABLES`, desvincula analítica y auditoría, **conserva** registros de pago, economía, `duels`, `gdpr_requests` y `admin_action_log`, y anonimiza `users` (email `deleted-…@deleted.invalid`). El login **no exige** email verificado; la verificación condiciona economía y antifraude (`economy.py:440`).

## 2. Diagrama 8 — Suscripción, pago, créditos y reembolso (Paddle, vía viva)

```mermaid
sequenceDiagram
    participant U as Usuario
    participant FE as Checkout web
    participant P as Paddle MoR
    participant W as POST /webhooks/paddle
    participant PB as paddle_billing.py
    participant DB as PostgreSQL
    U->>FE: elige plan, pago
    FE->>P: Paddle.js abre checkout
    P->>W: subscription.created firmado ts+h1
    W->>PB: verify_webhook HMAC, tolerancia 5 s
    W->>DB: INSERT paddle_events, flush
    alt duplicado o más viejo
        W-->>P: 200 descartado
    else nuevo
        W->>PB: apply_subscription_event
        PB->>DB: is_premium, tier, expires=ends_at
        W->>DB: commit
        W-->>P: 200
    end
    P->>W: adjustment refund aprobado
    alt compra de certificación
        W->>DB: revoke_purchase_by_external_ref borra la fila en master
    else suscripción full
        W->>DB: revoke_refunded_subscription y commit
        W->>P: cancel_subscription immediately
    end
```

Nota (**Verificado**): en `master` el reembolso de certificación **borra** la fila; #409 la sustituye por `revoked_at` (sin integrar). Los fallos y carreras confirmados por lectura están en §6 y en [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md).

## 3. Diagrama 9 — Créditos y referidos

```mermaid
flowchart TD
    REG["Alta con código /r/codigo"] --> ACT["POST /economy/referral/activate<br/>antifraude: desechable, autorreferido, dispositivo"]
    ACT --> PEND["Referido pendiente<br/>200 créditos caducan a 30 días"]
    PEND --> DIAG["Completa diagnóstico<br/>caducidad pasa a 90 días"]
    DIAG --> LOOP["Bucle cada 6 h<br/>advisory lock 290303"]
    LOOP --> REQ{"email verificado, diagnóstico,<br/>primer módulo, racha >= 3?"}
    REQ -->|no| PEND
    REQ -->|si| REV{"referente con 5 activaciones en 7 días?"}
    REV -->|si| FQ["Cola de revisión de fraude"]
    REV -->|no| PAY["7 días después: 300 créditos al referente<br/>tope 10 por mes"]
    PAY --> LAD["Escalera: 3 abonados plus 30 d,<br/>10 pro 183 d, 25 insignia"]
    PAY --> CB["Clawback administrativo<br/>admin.py:880"]
```

Unidad: 1 crédito = 0,01 USD (ver tabla de planes). Los créditos **no** compran simulacros ni cursos (ADR-58); desbloquear una certificación con créditos solo existe con el paywall encendido (apagado hoy).

## 4. Planes, precios y raíles de venta (lectura de subsistema)

Base: copia `wdocs` (origin/master), solo lectura. Rutas relativas a la raíz del repo.

## 1. Planes y precios

| Plan (nombre público, tier interno) | Precio | Dónde se define | Qué cobra de verdad |
|---|---|---|---|
| Pro, `plus` | 14,99 $/mes | `backend/app/core/config.py:287`; `backend/app/core/prices.py:16,28`; `frontend/src/lib/plans.ts:10` | id Paddle `PADDLE_PRICE_PLUS`, `config.py:384` |
| Pro Max, `pro` | 19,99 $/mes | `config.py:288`; `prices.py:17,29` (clave `pro_max`); `plans.ts:11` | id Paddle `PADDLE_PRICE_PRO`, `config.py:385` |
| Creador, `creator` | 99,99 $/mes | `config.py:289`; `prices.py:18,30` | solo id Stripe `STRIPE_PRICE_CREATOR`, `config.py:279` |
| Pro / Pro Max anual | 149,99 $ / 199,99 $ | `prices.py:24-25` (no entran en `PRICES`); ids `config.py:391-392` | apagado: `ANNUAL_PLAN_ENABLED`, `config.py:390` |
| Examen certificador | 39,99 $ único, o 3.000 créditos | `config.py:322,328`; `prices.py:20`; `plans.ts:14` | id Paddle `PADDLE_PRICE_CERTIFICATION`, `config.py:386` |
| Tutor | Pro: 20/día (`config.py:301`); Pro Max: sin cupo (`models/user.py:130-133`) | | |
| Free (cuotas) | 30 preguntas y 5 lecciones/día | `config.py:332-334` | apagado |

**Fuente de verdad.** `core/prices.py:7-9` declara ser la única. En la práctica el número está repetido en `config.py:287-289` y en `plans.ts`, y `backend/tests/test_constantes_planes.py:32,46` obliga a que coincidan. Lo que cobra Paddle son los ids de precio, cuyo importe está en el panel de Paddle y no en el repo (NO VERIFICADO).

**Colisión de nombres.** `prices.py:28` llama `"pro"` a Pro (14,99). `core/entitlements.py:6-7,33-39` llama `"pro"` a Pro Max.

## 2. Quién vende dónde

| Raíl | Estado | Evidencia |
|---|---|---|
| Web, Paddle Billing (MoR) | **Vivo** | Front: `frontend/src/App.tsx:268` (`/checkout` solo si `canSell()`), `lib/billing/index.ts:24-26`, `pages/CheckoutScreen.tsx:151-184`, `lib/paddle.ts:96-120`. Back: `backend/app/api/v1/endpoints/billing.py:41-64`, `endpoints/webhooks.py:102`. |
| Tiendas, RevenueCat | **Esqueleto** | `billing.py:149-191` responde 503 sin `REVENUECAT_WEBHOOK_AUTHORIZATION` (`config.py:366`, `billing.py:167-168`). En la app nativa no hay venta: `lib/billing/index.ts:6-8,29-31`. |
| Stripe | **Residual** | Back vivo pero sin llamador en el front: `billing.py:67-87` (`/billing/checkout`), `billing.py:90-146` (`/billing/webhook`), `services/stripe_service.py`. `frontend/src/services/api.ts:1809-1812` define `billing.checkout` y no tiene usos. Sin clave, 503 (`billing.py:79-80`, `stripe_service.py:51-52`). El dueño lo descartó (`services/paddle_billing.py:1`). |
| Creador sin compra | **Sin ruta viva** | `paddle_billing.py:129-141` no mapea ningún precio Paddle a `creator`. `lib/paddle.ts:21` no incluye `creator` en `PaddlePlan`. |

## 3. Ciclo de compra y reembolso (Paddle, vía vigente)

**Suscripción**
1. Entrada: `POST /api/v1/webhooks/paddle`, `webhooks.py:102-103`.
2. Firma, `paddle_billing.verify_webhook` (`paddle_billing.py:72-106`): sin secreto, `RuntimeError` y 503 (`webhooks.py:118-120`). Cabecera `ts=…;h1=…` (`:58-70`). Tolerancia 5 s (`:90`, `config.py:394`). HMAC-SHA256 de `ts:cuerpo` (`:92-96`), `compare_digest` contra cada `h1` (`:98-99`). Fallo, `ValueError` y 401 (`webhooks.py:121-123`).
3. Idempotencia: `db.get(PaddleEvent, event_id)` (`webhooks.py:132-135`). Inserta la fila y hace `flush` (`:139-148`). Un `IntegrityError` hace rollback y se trata como duplicado (`:149-153`). `_is_stale` (`:181-195`) descarta un `subscription.*` más viejo que el último aplicado a esa entidad (`:154-160`).
4. Efecto, `_apply_subscription` (`webhooks.py:198-213`) → `apply_subscription_event` (`paddle_billing.py:167-236`):
   - Precio sin tier: se ignora (`:173-174`).
   - Cancelación o pausa solo si es la suscripción activa (`:181-198`).
   - `active`/`trialing`/`past_due`: `is_premium=True`, tier, `expires=ends_at` (`:217-225`).
   - `scheduled_change.action=="cancel"`: status `canceled`, acceso hasta `ends_at` (`:222-227`).
   - `canceled`: `is_premium=False` (`:204-209`). `paused`: `:211-215`.
   - Aceptación de desistimiento: `record_withdrawal_waiver` (`:239-250`), solo la primera vez.
   - Analítica `subscription_started` solo en la transición (`webhooks.py:209-212`).
5. Commit en `webhooks.py:213` y `:177`. Excepción: rollback y 500 para que Paddle reintente (`webhooks.py:171-174`). La fila de evento se deshace con el efecto.

**Compra de certificación**: `_apply_transaction` (`webhooks.py:216-227`) → `certification.grant_paddle` (`services/certification.py:219-258`). Toma el bloqueo de usuario (`:231`, `_lock_user` `:166-174`). Es idempotente por `external_ref == txn_id` (`:237-238`). Si el derecho se había pagado con créditos, los devuelve (`:239-253`).

**Reembolso**: `adjustment.created|updated` → `_apply_refund` (`webhooks.py:230-278`). Solo actúa con `action=="refund"` y `status=="approved"` (`:249-250`).
- Certificación: `revoke_purchase_by_external_ref` borra la fila por txn (`certification.py:285-308`), commit en `webhooks.py:256-257`.
- Suscripción: solo si `type=="full"` (`webhooks.py:261`). `revoke_refunded_subscription` (`paddle_billing.py:154-164`), commit (`webhooks.py:266`), después `cancel_subscription(immediately=True)` (`webhooks.py:274`, `paddle_billing.py:268-294`). Si Paddle rechaza, solo se registra (`webhooks.py:274-278`) y se responde 200.
- Reembolso parcial: no toca el plan (`webhooks.py:244-247`, `:261`).
- Crédito o contracargo: ignorado (`webhooks.py:240-242`).

**RevenueCat**: `verify_webhook` exige Authorization comparado con `compare_digest`; admite HMAC-SHA256 opcional por `X-RevenueCat-Webhook-Signature` sobre el cuerpo HTTP crudo cuando se configura `REVENUECAT_WEBHOOK_HMAC_SECRET` (tolerancia por defecto 300 s). En PR #523, `billing_provider_events` deduplica por `provider+event_id`, guarda solo referencias HMAC y usa watermark de eventos `processed`. Los grants recurrentes requieren `expiration_at_ms` entero, válido y futuro. `TRANSFER` y reembolsos (`CANCELLATION`/`EXPIRATION` con `CUSTOMER_SUPPORT`) quedan en `manual_review`; `BILLING_ERROR` no cambia el acceso hasta `EXPIRATION`; las expiraciones de otra transacción no revocan el entitlement activo. Tipos desconocidos quedan `ignored_unsupported`. Sin Authorization, el endpoint sigue en 503.

**Stripe (residual, sin activación live)**: PR #523 propone ledger idempotente/ordenado, entidad HMAC y guardas por ID de suscripción. `active/trialing` requiere precio reconocido y `current_period_end` válido/futuro; sin evidencia → `manual_review`. La configuración de Stripe sigue descartada por H.29 y no se activan claves live.

## 4. Créditos

Unidad: 1 crédito = 0,01 $ (`endpoints/economy.py:231`; `config.py:323-324`).

**Se ganan**
- Aprendizaje (`services/learning_rewards.py:48-56`, `award_learning_credits` `:140-208`): diagnóstico 50 (una vez); módulo 100 (por módulo); skill saltada 50 (máx. 500/mes); racha 7 → 70 (por semana ISO); racha 30 → 300 (por mes). Tope 1.500/mes (`:55`). Lote de 90 días (`:56`). Disparan `quiz.py:66` (fin de sesión), `exams.py:421` y el job horario `award_recently_active` (`learning_rewards.py:211-225`, `periodic.py:411-414`) para quien estudió en las últimas 26 h. Escribe filas directamente (`learning_rewards.py:191`).
- Referido, bienvenida 200 (`economy.py:25`) al registrarse con código (`:370-388`). Caduca a 30 días (`:26,386`). Pasa a 90 cuando hay diagnóstico (`:492-493`, `_extend_welcome` `:451-468`).
- Referido, referente 300 (`:27`) a los 7 días de activación (`:28`, `credit_matured_referrals` `:510-584`). Tope de 10/mes (`:29,555-556`).
- Activación (`activate_ready_referrals`, `:471-505`): cuatro condiciones (`activation_missing` `:437-448`: email verificado, diagnóstico, primer módulo, racha ≥ 3). Más de 5 en 7 días va a cola de revisión (`:496-500`, `antifraud.py:198-244`).
- Escalera (`economy.py:37-46`, `_apply_milestone` `:587-605`): hito 3 → 30 días de plus. Hito 10 → 183 días de pro. Hito 25 → insignia.
- Promo (`PromoCodeService.redeem_code` `economy.py:841-896`). Solo web (`endpoints/economy.py:124-130`), email verificado y no desechable (`:132-142`), 5 intentos por 10 min (`:144-150`).
- Llamadores de `grant_credits`: `economy.py:379,566,875` y `certification.py:240`.

**Se gastan**: `spend_fifo` (`economy.py:150-242`) consume primero los lotes que caducan antes (`:206-209`).
- Comodín de racha: 150, máx. 3 guardados, 2 por semana (`streak_shop.py:50-52`, compra `:164-171`, bloqueo `:152-155`).
- Informe de dominio: 300 (`mastery_report.py:74` por docstring; cobro `:89-92`, bloqueo `:77-80`).
- Examen con créditos: 3.000 (`config.py:328`; `certification.py:177-216`). Sin paywall o sin banco reservado no cobra (`:190-193`).

**Caducidad**: `expire_old_credits` (`economy.py:279-307`) escribe `reason=expire` por lo que queda del lote, con clave `expire:<lot.id>`. Job horario `credits_expired` (`periodic.py:441,258-261`, bucle `:432-476`). Aviso a 7 días con ≥ 200 créditos (`periodic.py:52,264-`).

**Saldo**: `get_balance` suma filas sin caducar (`economy.py:101-113`). `days_to_next_expiry` (`:116-147`).

**Libro `credit_ledger`** (`models/economy.py:67-104`): `amount != 0` (`:101`), `idempotency_key` único (`:92`), `lot_id` apunta al lote (`:88-90`). Lo que queda en un lote es monto más gastos (`lots_with_remaining` `economy.py:245-276`). Gastos y expiraciones heredan `expires_at` del lote (`economy.py:228`, `:302`). El docstring dice «inmutable» (`models/economy.py:68`), pero `_extend_welcome` cambia `lot.expires_at` (`economy.py:468`).

**Clawback** (`economy.py:610-664`): recupera hasta 300 con un gasto `clawback`. Revoca el hito (`:667-695`).

**Pausa** (`economy.py:720-735`): `REFERRALS_PAUSED` o fraude > 5 % dos semanas seguidas (`:32`). Bucle cada 6 h con advisory lock (`:774-799`, `:761-771`, `main.py:76`).

**Antifraude** (`services/antifraud.py`): email desechable (`:29-85,117-119`), auto-referido (`:122-155`), dispositivo o IP en 30 días (`:158-179`), registro (`:182-195`). Se llama desde `endpoints/economy.py:194-201`, antes de `register_referral` (`:208`). Cola: `models/antifraud.py:38-57`.

## 5. Flags y estados apagados (default · ruta:línea)

| Flag | Default | Efecto apagado |
|---|---|---|
| `PADDLE_WEBHOOK_SECRET` | `""` (`config.py:374`) | webhook 503 (`webhooks.py:118-120`) |
| `PADDLE_CLIENT_TOKEN` | `""` (`config.py:381`) | `enabled=False` (`paddle_billing.py:308`) |
| `PADDLE_API_KEY` | `""` (`config.py:373`) | cancelación omitida (`paddle_billing.py:274-276`) |
| `PADDLE_ENVIRONMENT` | `"sandbox"` (`config.py:379`) | `sandbox-api` (`paddle_billing.py:52-55`) |
| `ANNUAL_PLAN_ENABLED` | `False` (`config.py:390`) | precios anuales fuera (`paddle_billing.py:319-320`) |
| `CERTIFICATION_PAYWALL` | `False` (`config.py:321`) | examen gratis (`certification.py:113,190`) |
| `MOCK_EXAM_RESERVED_POOL_ENABLED` | `False` (`config.py:343`) | certificación no disponible (`certification.py:78-82`) |
| `FREE_DAILY_QUOTA_ENABLED` | `False` (`config.py:332`) | sin cuotas Free |
| `CREATOR_PLAN_REQUIRED` | `False` (`config.py:293`) | sin exigir Creador (`instructor_marketplace.py:168-173`) |
| `REFERRALS_PAUSED` | `False` (`config.py:297`) | activa y abona (`economy.py:722-723`) |
| `INSTRUCTOR_MARKETPLACE_ENABLED` | `False` (`config.py:400`) | inscripción 501 (`instructor_marketplace.py:231-235`) |
| `REVENUECAT_WEBHOOK_AUTHORIZATION` | `""` | siempre requerido; webhook 503 si falta |
| `REVENUECAT_WEBHOOK_HMAC_SECRET` | `""` | HMAC opcional; al configurarlo, firma obligatoria en todas las entregas |
| `REVENUECAT_WEBHOOK_HMAC_TOLERANCE_SECONDS` | `300` | tolerancia de marca temporal de firma |
| `REVENUECAT_ENTITLEMENT_PLUS/PRO` | `""` | mapeo de entitlements a tiers
| `STRIPE_SECRET_KEY` / `_WEBHOOK_SECRET` | `""` (`config.py:275-276`) | 503 (`billing.py:79-80,107-108`) |
| `PADDLE_WEBHOOK_TOLERANCE_SECONDS` | `5` (`config.py:394`) | ventana de firma |
| `PAYOUT_DAY` / `PAYOUT_MIN_CENTS` | `15` / `5000` (`periodic.py:61-62`) | solo el día 15, mínimo 50 € |
| `ANTIFRAUD_SALT` | fallback literal `"whetzy-antifraud-default-salt"` (`antifraud.py:27`) | |

## 6. Tablas y relaciones

- `users` (`models/user.py`): `is_premium` (`:47`), `stripe_*` (`:81-82`), `subscription_status/tier/expires_at/provider` (`:83-89`), `paddle_subscription_id` (`:92`), `eu_withdrawal_waiver_at` (`:93`), `granted_tier(_expires_at)` (`:97-98`), `is_internal` (`:148`).
- `paddle_events` (`models/paddle_event.py:26-35`): PK `event_id`, índice en `entity_id`, sin FK. Migración `alembic/versions/20261012_paddle_events.py`.
- `credit_ledger` (`models/economy.py:67-104`): FK a `users`; `lot_id` FK a sí misma.
- `referral_codes` (`:107-119`): `user_id` único → `users`.
- `referrals` (`:122-145`): `referrer_id`, `referred_id` (único) → `users`; `uq_referrer_referred`.
- `promo_codes` (`:148-171`); `promo_code_redemptions` (`:174-196`): FK a `promo_codes`, `users` y `credit_ledger`; `uq_user_promo`.
- `credit_expense_caps` (`:199-222`): solo modelo, sin uso (residual).
- `mastery_reports` (`:225-245`): `request_id` único.
- `certification_purchases` (`models/exam.py:130-156`): `uq_certification_purchases_user_track`; FK a `users` (CASCADE) y `tracks`.
- Marketplace (`models/instructor.py`): `instructors` (1:1 con user, `:23-64`); `instructor_courses` (FK instructor, `:67-109`); `instructor_enrollments` (`uq_instructor_course_user`, `:112-143`); `instructor_payouts` (FK instructor, sin único, `:146-180`).
- Residual sin uso fuera de exportaciones: `payment_rail_config`, `stripe_customers`, `paddle_subscriptions`, `payment_webhooks` (`models/payment.py:39-118`). Solo `PaymentService.get_config` (`payment_service.py:35-54`) los toca, y no tiene llamadores.

## 7. Tests

- Paddle, firma y estado: `backend/tests/unit/test_paddle_billing.py` (53). Incluye dedupe (`:547`), cancelación tardía (`:566`), reembolso total (`:627`) y parcial (`:673`, `:691`), certificación (`:607`, `:740`) y créditos (`:786-925`).
- Paddle, pagos a instructores: `tests/services/test_payout_scheduling.py` (5), `test_payout_completed_by_id.py` (7).
- Stripe: `tests/integration/test_billing.py` (12).
- RevenueCat: `tests/integration/test_revenuecat_webhook.py` cubre Authorization/HMAC (firma válida, ausente, alterada, expirada y cuerpo crudo distinto), compra/renovación/cancelación/expiración, reembolso CUSTOMER_SUPPORT, BILLING_ERROR, expiración de otra transacción y revisión manual.
- Entitlements: `tests/unit/test_entitlements.py` (14). Precios: `tests/test_constantes_planes.py` (7).
- Referidos: `tests/unit/test_referral_program.py` (26), `test_antifraud.py` (15), `test_economy_endpoints.py` (4).
- Créditos: `tests/unit/test_economy_services.py` (26), `tests/integration/test_promo_codes.py` (9), `tests/unit/test_periodic_jobs.py` (19), `test_streak_shop.py` y `test_streak_shop_race_pg.py`, `test_mastery_report.py` (3).
- Certificación: `tests/integration/test_certification_credits.py` (12), `tests/unit/test_certification_grant_race.py` (1).
- Marketplace: `tests/integration/test_instructor_enrollment.py` (6), `tests/services/test_payment_split.py` (11).
- Front: `frontend/src/test/paddle.checkout.test.tsx`, `billing.appNativa.test.tsx`, `checkout.eleccion.test.ts`, `checkout.rediseno.test.tsx`, `walletScreen.*.test.tsx`.

## 8. Fallos y condiciones de carrera confirmados en el código

1. **Reembolso de suscripción con commit intermedio.** Mitigado en la rama #523: certificación y plan se revocan en una única transacción; `tests/unit/test_paddle_refund_atomico.py` cubre rollback/reintento. Si Paddle no acepta la cancelación externa tras revocar localmente, el evento queda `manual_review`; CI pendiente.
2. **Orden de `subscription.*` no atómico.** Mitigado en la rama #523: bloqueo del alumno, watermark por suscripción y cuenta, y solo eventos `processed` avanzan la marca; `tests/unit/test_paddle_orden_race_pg.py` cubre concurrencia PostgreSQL. CI pendiente.
3. **Saldo sobrestimado tras extender el lote de bienvenida.** `economy.py:228` copia el `expires_at` del lote al gasto en el momento del gasto. `:451-468` alarga solo el lote. `get_balance` (`:107-108`) cuenta el lote y no el gasto. Si el gasto ocurrió antes de la extensión, el saldo cuenta de más tras el vencimiento original.
4. **Promo con `max_uses` sin bloqueo.** `economy.py:858-859` comprueba, `:893` incrementa, sin `FOR UPDATE`. La carrera en el alta por usuario (`:863-872`) choca con `uq_user_promo` (`models/economy.py:195`) y `flush` (`economy.py:895`) no captura el error.
5. **Unicidad sin captura.** `grant_credits` comprueba (`economy.py:78-85`) e inserta (`:96-97`) sin savepoint. `register_referral` comprueba (`:364-368`) e inserta (`:375-376`). Chocan con `models/economy.py:92` y `:131`.
6. **Pagos de instructor duplicados por periodo.** `instructor_service.py:183-198` busca y crea sin bloqueo. `models/instructor.py:146-180` no tiene único por (instructor, periodo). Solo con `INSTRUCTOR_MARKETPLACE_ENABLED`.
7. **`spend_fifo` sin bloqueo propio.** `economy.py:175-176` comprueba el saldo y `:190-210` lee los lotes sin bloquear. `clawback` bloquea el `Referral` (`:626`) pero no al referente (`:644-650`). Los demás llamadores sí bloquean al usuario (`streak_shop.py:152-155`, `mastery_report.py:77-80`, `certification.py:194`).
8. **Idempotencia/orden entre proveedores.** Mitigación en validación en #523: Stripe y RevenueCat comparten ledger `billing_provider_events`; Paddle serializa por alumno. RevenueCat `TRANSFER` y reembolsos CUSTOMER_SUPPORT quedan en revisión manual; BILLING_ERROR no revoca acceso antes de EXPIRATION. CI exact-SHA y decisión del Owner sobre resolución/retención siguen pendientes.
9. **Caducidad de grants recurrentes.** Mitigación propuesta en #523: los tres proveedores requieren precio reconocido y expiración válida/futura antes de conceder `active/trialing`; sin evidencia se registra `manual_review` y no se concede el plan. CI pendiente; cuentas manuales/grandfathered siguen teniendo política separada.
10. **Creador sin camino de compra vivo.** `paddle_billing.py:129-141` (sin `creator`) y `lib/paddle.ts:21`.
11. **RevenueCat refund lifecycle.** Mitigación en validación en #523: RevenueCat comunica el reembolso de suscripción como `CANCELLATION` con `cancel_reason=CUSTOMER_SUPPORT` (y puede aparecer razón CUSTOMER_SUPPORT en EXPIRATION); ambos van a revisión manual sin cambiar acceso. El Owner debe definir la resolución/retención.
12. **Código residual sin llamadores.** `payment_service.py:144` (`schedule_instructor_payout`) y `:112-140` (`calculate_subscription_revenue`, que fija 100 y 300 créditos por plan).

## NO VERIFICADO

- Importes reales en el panel de Paddle (ids `pri_…`) y si los flags están encendidos en producción. Requiere variables de entorno, que no se leyeron.
- `backend/backup.sql` y `backup_local.sql`: volcados, no leídos.
- Contenido de las migraciones: solo nombres de archivo. Índices y únicos se toman de los modelos.
- Implementación de `InMemoryRateLimiter` (`economy.py:32`), con lo que el límite de promo sería por proceso.
- Comportamiento de la librería Stripe (tolerancia de firma).
- `exams.py` (unlock y access), `tutor_quota`, `analytics.track`, `job_worker.py` y el detalle de `account_deletion.py`.
- `send_renewal_reminders` y `send_reactivation_offers` (`periodic.py:94-135,185-`).
- `WalletScreen.tsx`: manejador de compra del informe. `CheckoutScreen.tsx` tras la línea 200. `lib/paddle.ts` tras la línea 120.
- Admin de ingresos (`admin.py:566-660`), solo la cabecera.
- Contenido de los tests: solo nombres de función.


## 5. Referidos y atribución (lectura de subsistema)

## 6. Referidos y atribución

**Captura del origen.**
1. `captureAttribution` guarda `utm_source/medium/campaign` solo en el primer contacto (`frontend/src/lib/attribution.ts:5,15-28`; llamada en `frontend/src/main.tsx:21`).
2. `/r/<código>` guarda `whetzy_ref` y redirige a `/register` (`frontend/src/App.tsx:283-290`).
3. Al terminar el onboarding se envía `signup_attribution` con `referred` (`attribution.ts:31-38`; `frontend/src/pages/OnboardingScreen.tsx:93-94`) y se activa el referido (`:98-101`).
4. `PATCH /auth/me` clasifica solo si `signup_source` está vacío (`backend/app/api/v1/endpoints/auth.py:506-512`; esquema `:61-67`).
5. `services/attribution.py:14-33`: referral > paid (mediums en `:11`) > utm > direct. Se guarda en `users.signup_source/signup_campaign` (`models/user.py:175-176`).

**Código y registro.**
- Código y enlace `https://whetzy.com/r/{code}`: `GET /economy/referral/code` (`economy.py:101-113`).
- Registro: `POST /economy/referral/activate` (`economy.py:166`). Antes, `validate_registration` (`services/antifraud.py:247-290`): email desechable, autorreferido, límite por dispositivo. Lee `X-Device-Fingerprint` y obtiene la IP con `client_ip()` desde el encabezado validado por el edge (`economy.py`).
- `register_referral` (`services/economy.py:349-391`): referido `pending` y 200 créditos que caducan a 30 días (`:25-26`). Pasan a 90 cuando completa el diagnóstico (`:451-469`).

**Activación** (bucle cada 6 h, `economy.py:33,774-799`; arranque `main.py:76`). Requisitos en `economy.py:437-449`: email verificado, diagnóstico, primer módulo y racha ≥3 (`:30`). Revisión si el referente tiene 5 activaciones en 7 días (`economy.py:496-500`, `antifraud.py:198-217`, `:31`). Pausa con `REFERRALS_PAUSED` (`config.py:297`) o fraude >5 % dos semanas seguidas (`economy.py:32`, `:720-736`).

**Abono y límites.**
- 300 créditos al referente 7 días después de la activación (`economy.py:27-28`, `:510-586`).
- Tope de 10 abonos por referente y mes natural (`economy.py:29`, `:555`).
- Escalera: 3 abonados → plus 30 días; 10 → pro 183 días; 25 → insignia (`economy.py:37-46`, `:587-609`).
- Bloqueo por concurrencia: `pg_try_advisory_xact_lock` (`economy.py:758-772`) y `FOR UPDATE SKIP LOCKED` (`:484`, `:534`).

**Revocación.** `ReferralService.clawback` (`economy.py:610-666`), expuesta a administración en `admin.py:880`.


## 6. Tutor IA y uso de LLM

### Diagrama 10 — Petición al tutor y consumo de cuota

```mermaid
sequenceDiagram
    participant FE as Pantalla
    participant T as POST /tutor/explain
    participant Q as tutor_quota
    participant S as services/ai/tutor
    participant G as GuardedProvider
    participant L as Groq
    participant DB as PostgreSQL
    FE->>T: question_id, modo, historial
    T->>T: require_tier plus, modo deep exige pro
    T->>T: 403 si pool simulacro o examen en curso
    T->>Q: reserve atómico antes de llamar
    Q->>DB: reserva intentos y tokens
    alt sin hueco
        T-->>FE: 429 tutor_daily_limit con cabeceras
    end
    T->>DB: commit antes de la llamada externa
    T->>S: explain_question RAG, skills débiles, historial saneado
    S->>G: complete_named
    G->>G: presupuesto diario por proceso
    G->>L: primario, luego respaldo, luego NullProvider
    G->>DB: llm_calls sin user_id ni prompt
    alt degradado
        T->>Q: release
    else ok
        T->>Q: settle con tokens reales
    end
    T-->>FE: explicación, provider, grounded
```

Rutas relativas a la raíz del repo (copia `wdocs`, origin/master). Solo lectura: no se ejecutaron tests ni se leyeron ficheros de entorno.

## 1. Mapa de módulos

- `backend/app/api/v1/endpoints/tutor.py`: `POST /tutor/explain`, control de plan, cupo y reserva, respuesta (`:60-176`).
- `backend/app/services/tutor_quota.py`: cupo diario y por tokens, reserva atómica, `settle`/`release` (`:37-225`).
- `backend/app/services/ai/tutor.py`: prompt, modos, memoria, RAG, llamada al proveedor (`:33-271`).
- `backend/app/services/ai/provider.py`: `NullProvider`, `GroqProvider`, `GuardedProvider`, `get_provider` (`:71-339`).
- `backend/app/services/ai/telemetry.py`: registro en `llm_calls`, fire-and-forget, `purpose()` (`:37-177`).
- `backend/app/services/ai/llm_prices.py`: validación y cálculo de coste (`:33-150`).
- `backend/app/services/ai/rag.py`: índice BM25 en memoria sobre preguntas y glosario (`:98-`, `build_bg` `:216`).
- `backend/app/services/content_agent.py`: generación de preguntas con LLM (`:113-189`).
- `backend/app/services/content_qa.py`: revisión LLM de preguntas (`_llm_check` `:192-226`).
- `backend/app/services/duplicate_detector.py`: embeddings sentence-transformers, sin LLM (`:42`, `:65-84`).
- `backend/app/models/llm_call.py`: tabla `llm_calls` (`:24-46`).
- `backend/app/models/tutor_usage.py`: tabla `tutor_usage`, una fila por usuario y día (`:18-35`).
- `backend/app/data/llm_prices.json`: tabla de precios, vacía (`:3`).
- `backend/alembic/versions/20261101_llm_calls.py`: migración de `llm_calls` (`:17-39`).
- `backend/app/core/config.py`: variables de configuración LLM y tutor (`:175-186`, `:301-317`).
- `frontend/src/components/quiz/WhyButton.tsx`: botón «¿Por qué?» con modos y upsell (`:31-235`).
- `frontend/src/services/api.ts`: cliente `tutor.explain` (`:961-968`).
- `frontend/src/lib/plans.ts`: `TUTOR_DAILY_LIMIT_PRO = 20` (`:7`).
- `frontend/src/pages/QuizScreen.tsx`: monta `WhyButton` (`:729`).

## 2. Flujo de una petición al tutor (`POST /api/v1/tutor/explain`)

1. Ruta: `api_router.include_router(tutor.router, prefix="/tutor")` (`backend/app/api/v1/router.py:57`). El middleware limita `/api/v1/tutor` con el presupuesto de auth por IP (`backend/app/core/security_middleware.py:116-118`; `AUTH_RATE_LIMIT`, `backend/app/core/config.py:85`; `backend/app/main.py:126-128`).
2. Auth y plan mínimo: `get_current_user` y `require_tier("plus")` (`tutor.py:63-65`). Free recibe 403 (`backend/app/core/entitlements.py:84-94`).
3. Modo «A fondo»: si `mode == "deep"` y el usuario no llega a `pro`, 403 `deep_requires_pro_max` antes de reservar (`tutor.py:68-69`).
4. Pregunta: si `pool == "simulacro"` → 403 `question_reserved` (`tutor.py:76-81`). Si está en un examen en curso → 403 `exam_in_progress` (`tutor.py:82-92`).
5. Límites: `daily_limit` (`tutor_quota.py:48-52`) y `daily_token_limit` (`tutor_quota.py:55-65`) (`tutor.py:98-101`).
6. Reserva atómica antes de llamar al LLM: `tutor_quota.reserve` (`tutor.py:108-115`; `tutor_quota.py:125-195`). Se hace `commit` (`tutor.py:116`). Si no hay hueco → 429 `tutor_daily_limit` con cabeceras `X-Tutor-Daily-Limit` y `X-Tutor-Resets-At` (`tutor.py:117-125`).
7. Servicio: `tutor_service.explain_question` (`tutor.py:128-134`; `services/ai/tutor.py:149-271`):
   - Si la pregunta no existe, devuelve explicación vacía sin llamar al LLM (`services/ai/tutor.py:156-167`).
   - Veces fallada (`_times_missed`, `:87-97`) y nota de reintento (`:179-193`).
   - Skills débiles con `p_known < 0.4`, máx. 3 (`:100-116`, `:196-205`).
   - RAG: `retrieve(..., n=3)`, `grounded` si algún trozo tiene `source`, y «relacionado» sin la propia pregunta, máx. 2 (`:212-218`).
   - Historial saneado (`_sanitize_history`, `:119-146`; `:231`).
   - `db.commit()` antes de la llamada externa (`:242`).
   - `telemetry.purpose("tutor")` (`:244`) y llamada `complete_named` (`:245-248`).
8. Proveedor: `get_provider()` (`provider.py:321-339`) devuelve `GuardedProvider` si hay `GROQ_API_KEY`, o `NullProvider` si no. `GuardedProvider.complete_named` (`provider.py:223-304`):
   - Presupuesto diario por proceso (`:212-221`, `:233-243`).
   - Cadena primario → respaldo → `NullProvider` (`:244-304`).
   - `GroqProvider.complete_detailed`: POST a `{base}/chat/completions`, timeout 30 s, temperature 0.4 (`provider.py:140-178`, `:156-164`).
   - Errores: 4xx se propaga (`:279-280`); 5xx, 429 y timeouts pasan al siguiente (`:266-281`).
9. Registro: cada intento llama a `telemetry.note` (`provider.py:235`, `:268`, `:278`, `:285`, `:288`, `:291-299`) → `build` (`telemetry.py:99-133`) → `record` → `_insert` (`telemetry.py:65-83`).
10. Respuesta: si no fue `degraded_fallback`, `settle` con los tokens reales (`tutor.py:168-172`). Si lo fue, `release` (`tutor.py:173-174`). `commit` y `ExplainResponse` con `explanation, provider, grounded, times_missed, mode` (`tutor.py:175-176`, `:52-57`).
11. Fallos: `HTTPStatusError` → `release` + 503 `tutor_unavailable` (`tutor.py:135-147`). `HTTPException` → `release` + relanza (`:148-152`). Otra excepción → `release` + 503 (`:153-163`).

## 3. Proveedor y modelo por defecto (solo nombres de variables)

- Proveedor: Groq, API compatible con OpenAI. Clave `GROQ_API_KEY` (`backend/app/core/config.py:176`).
- Modelo: `GROQ_MODEL`, por defecto `qwen/qwen3.8-27b` (`config.py:177`).
- URL base: `GROQ_BASE_URL`, por defecto `https://api.groq.com/openai/v1` (`config.py:178`).
- Sin `GROQ_API_KEY` → `NullProvider` (`provider.py:337-338`).
- Respaldo opcional: `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY`, `LLM_FALLBACK_MODEL`, todas vacías por defecto (`config.py:184-186`). Solo se activa si están las tres (`provider.py:327`).
- Techo diario: `LLM_DAILY_CALL_LIMIT`, por defecto 2000; 0 = sin techo (`config.py:182`; `provider.py:218`).
- El mismo proveedor atiende tutor, `content_agent` (`content_agent.py:127`) y `content_qa` (`content_qa.py:198`).
- Discrepancia de comentario: `provider.py:3` dice «Llama 3.3»; el valor efectivo es el de `config.py:177`. El comentario de `config.py:74-75` dice «12/min», pero `AUTH_RATE_LIMIT` vale 60 (`config.py:85`).

## 4. Cuotas

| Población | Explicaciones/día | Tokens/día | Dónde |
|---|---|---|---|
| Free | Sin acceso (403) | — | `tutor.py:65`, `entitlements.py:84-94` |
| Plus (`plus`, «Pro» en la UI) | 20 (`TUTOR_DAILY_LIMIT_PLUS`) | 150.000 (`TUTOR_DAILY_TOKEN_LIMIT_PLUS`) | `config.py:301`, `config.py:317`; `tutor_quota.py:48-52`, `:55-65` |
| Pro Max (`pro`), Creador, dueño, admin | Sin cupo | Sin cupo | `tutor_quota.py:50`, `:63` |

- El tope de Plus se aplica en un `UPDATE` condicional (`tutor_quota.py:151-165`). Un 429 no llama al proveedor (`tutor.py:117-125`).
- Reserva de tokens: `TOKEN_RESERVE_ESTIMATE = 12000` por petición (`tutor_quota.py:37`). Después se corrige con los tokens reales (`settle`, `tutor_quota.py:198-210`).
- Si Groq no devuelve `usage`, el total es 0 (`provider.py:136-138`, `:254`), y la reserva de 12.000 se deshace entera.
- El cupo se reserva también para las llamadas que no tienen nada que cobrar (`tutor.py:108-116`), y un fallo lo devuelve (`tutor_quota.py:213-225`).
- Historial enviado por el cliente: máx. 20 turnos y 2000 caracteres por turno (`config.py:307-308`; `services/ai/tutor.py:140-145`).
- `max_tokens` del tutor: 500 en `why`/`how`, 1200 en `deep` (`services/ai/tutor.py:84`). `content_agent`: 4000 (`content_agent.py:147`). `content_qa`: 500 (`content_qa.py:217`).
- Techo global por proceso y por día UTC: 2000 llamadas, compartido por tutor, generación y QA (`provider.py:212-243`).
- Freno por minuto por IP: `AUTH_RATE_LIMIT` (60) para `/tutor` (`security_middleware.py:116-118`; `main.py:128`).
- Frontend: el 429 `tutor_daily_limit` muestra el aviso de límite, sin «Reintentar» (`WhyButton.tsx:72-73`). El límite de 20 se repite en `frontend/src/lib/plans.ts:7`. `backend/tests/test_constantes_planes.py:22-23` exige que coincida con `TUTOR_DAILY_LIMIT_PLUS`.

## 5. Registro de llamadas (`llm_calls`)

Guarda (`backend/app/models/llm_call.py:28-46`; `telemetry.py:46-59`): `id`, `created_at`, `purpose` (`tutor` | `content_agent` | `content_qa` | `unknown`), `provider`, `model`, `outcome` (`ok` | `error` | `budget_exhausted`), `error_kind` (`timeout`, `transport`, `http_429`, `http_5xx`, `http_4xx`, `http_other`, `cancelled`, `other`), `http_status`, tokens de entrada, salida y total, `latency_ms`, `cost_usd`, `price_ref`.

No guarda (`llm_call.py:4-5`; `telemetry.py:4-5`): ni `user_id`, ni el texto del prompt, ni el de la respuesta. Un test lo fija (`backend/tests/unit/test_llm_telemetry.py:246`, `:251`).

- Los tokens desconocidos quedan en `NULL`, nunca 0 (`provider.py:23-40`; `llm_call.py:7`).
- Escritura no bloqueante: `note` nunca lanza (`telemetry.py:157-163`). Hay un tope de 200 en vuelo (`telemetry.py:88`), y un `drain` de 5 s al apagar (`telemetry.py:89`, `:172-177`; `backend/app/main.py:88`).
- Uso por usuario: `tutor_usage` (`tutor_usage.py:18-35`). Entra en exportación (`backend/app/services/data_export.py:68`) y en borrado de cuenta (`backend/app/services/account_deletion.py:65`). `llm_calls` no aparece en esas dos listas.
- Privacidad declarada: `backend/app/api/v1/endpoints/privacy.py:101` dice «Question context (no PII) — with Groq». Lo que se envía al proveedor incluye también el historial que manda el cliente (`services/ai/tutor.py:231`, `provider.py:151-154`).
- No encontré ningún job de borrado ni endpoint de lectura de `llm_calls` en `backend/app` (búsqueda por nombre de tabla y de modelo).

## 6. Precios y coste (`llm_prices`)

- Fuente: `backend/app/data/llm_prices.json`, con `"prices": []` (`:3`). No hay precio verificado en el repo.
- Una entrada solo vale si tiene proveedor, modelo, precio de entrada y de salida finitos y no negativos, `source_url` https, `verified_on` ISO no futura y `valid_from` (`llm_prices.py:67-96`). Lo que no cumple se descarta con aviso.
- Cálculo: `cost_for` exige tokens de entrada y de salida conocidos (`llm_prices.py:131-132`) y una entrada vigente del mismo proveedor y modelo (`:134-138`). Gana la de `valid_from` más reciente (`:139`).
- Sin precio verificable, el coste es `NULL` (`llm_prices.py:137-138`).
- El coste solo se calcula para `outcome == "ok"` (`telemetry.py:113-119`). No se recalcula hacia atrás (`llm_prices.py:9`).
- `price_ref` = `source_url@verified_on` (`llm_prices.py:45`).
- Límite de columna `Numeric(12,8)`: un coste ≥ 10.000 se descarta (`llm_prices.py:30`, `:144-145`).
- Caché por día (`llm_prices.py:99-105`).
- Hoy ningún proveedor ni modelo tiene coste.

## 7. Otros usos de IA

- Generación de preguntas: `POST /api/v1/content/generate`, con clave admin (`endpoints/content.py:116-120`, `:27-29`). Llama a `content_agent.generate_questions` (`content_agent.py:113-189`), que usa `source_text[:12000]` (`:139`). Sin LLM → 503 (`content.py:146-151`).
- Revisión LLM de calidad: `qa_question` → `_llm_check` (`content_qa.py:271-292`, `:192-226`). Expuesta en `POST /content/qa` (`content.py:202-206`) y `POST /content/qa/batch` (`content.py:298-302`). `llm_checked` vale True aunque sea `NullProvider` (`content_qa.py:280-282`).
- Duplicados: embeddings `all-MiniLM-L6-v2` (`duplicate_detector.py:42`), sin LLM. Si el modelo no carga, usa vectores aleatorios (`duplicate_detector.py:68-72`). Expuesto en `POST /content/duplicates` (`content.py:252-256`).
- Modelo DKT (LSTM, torch) en `backend/app/services/dkt.py:73-`. Solo lo importa `backend/app/ml/registry.py:125`.
- Voz: sin resultados en `backend/app` ni en `frontend/src` (patrones `whisper|tts|speech|voice|SpeechRecognition|getUserMedia`).

## 8. Tests

- Tutor, endpoint: `backend/tests/integration/test_tutor.py` (sin clave, historial, reservada, examen, fallback sin gastar cupo).
- Tutor, modos: `backend/tests/integration/test_tutor_modes.py` (`deep` 403 sin gastar cupo).
- Tutor, cupo: `backend/tests/integration/test_tutor_quota.py` (corte Plus, Pro Max sin cupo, día, 503 sin gastar, tokens).
- Reserva y liquidación: `backend/tests/unit/test_tutor_quota_record.py`.
- Memoria y personalización: `backend/tests/integration/test_tutor_memory.py`, `test_tutor_personalization.py`.
- Saneado de historial: `backend/tests/unit/test_tutor_history_sanitization.py`.
- Guardia de presupuesto y fallback: `backend/tests/unit/test_llm_guard.py`.
- Telemetría: `backend/tests/unit/test_llm_telemetry.py`; cableado por propósito: `backend/tests/integration/test_llm_wiring.py`.
- Precios: `backend/tests/unit/test_llm_prices.py`.
- Migración: `backend/tests/test_migracion_llm_calls.py`.
- Generación: `backend/tests/unit/test_content_agent.py`, `backend/tests/integration/test_content_generate.py` (503 sin LLM).
- QA: `backend/tests/unit/test_content_qa.py`.
- RAG: `backend/tests/unit/test_rag.py`, `backend/tests/integration/test_rag_self_retrieval.py`.
- Constantes Plus/frontend: `backend/tests/test_constantes_planes.py`.
- Frontend: `frontend/src/test/components.WhyButton.test.tsx`, `frontend/src/test/whyButton.modos.test.tsx`.
- Informe de IA: `backend/tests/unit/test_reports_ai_and_admin.py`.

## 9. Estados apagados o degradados

- Sin `GROQ_API_KEY` → `NullProvider` (`provider.py:337-338`). Devuelve el contexto de la pregunta (`provider.py:85-87`) y no registra llamada (`backend/tests/unit/test_llm_telemetry.py:174`). Como ese `NullProvider` no tiene `complete_named`, `degraded_fallback` vale False y la explicación sí gasta cupo (`services/ai/tutor.py:262`; `tutor.py:168-172`).
- Presupuesto agotado → `NullProvider` y registro `budget_exhausted` (`provider.py:233-243`). Ahí sí se devuelve el cupo (`tutor.py:173-174`).
- Cadena entera fallida → `NullProvider` (`provider.py:301-304`), sin cupo gastado.
- Sin respaldo configurado → la cadena es solo el primario (`provider.py:244`).
- RAG sin construir o fallido → `retrieve` devuelve [] y `grounded` es False (`rag.py:27-29`; `build_bg` `rag.py:216-227`).
- Content QA y generación sin LLM: sin revisión ni generación (`content_qa.py:198-200`; `content_agent.py:127-130`).
- Ajuste de usuario «¿Por qué?» desactivado: no se muestra el botón (`QuizScreen.tsx:729`). Valor por defecto `true` (`useAppStore.ts:431`), persistido solo en el dispositivo (`useAppStore.ts:177-178`).
- Free: el botón muestra upsell sin llamar al servidor (`WhyButton.tsx:90-92`).
- Modo «A fondo» sin Pro Max: upsell sin llamar al servidor (`WhyButton.tsx:78-84`).
- Admin sin clave configurada: `static_key_matches` no abre nada (`backend/app/core/admin_auth.py:44-50`).
- Ningún flag apaga el tutor completo. `CREATOR_PLAN_REQUIRED`, `REFERRALS_PAUSED` y similares no tocan este flujo (no los revisé uno a uno).

## NO VERIFICADO

- Comportamiento real de Groq, precios y límites del proveedor: no consultado fuera del repo.
- Si el servidor cancela el handler al cerrarse la conexión. Según el código, un `CancelledError` no pasa por los `except Exception` de `tutor.py:153`, así que no se devuelve la reserva. No comprobado en ejecución.
- Valores reales de las variables de entorno en producción: no se leyeron, por regla.
- Retención de `llm_calls`: no se encontró política ni job de borrado en `backend/app`. No se revisaron `backend/scripts/` ni `scripts/` completos.
- Uso de LLM en `scripts/` y `backend/scripts/` (solo se buscó `llm_calls`).
- Contenido de los tests (solo nombres), salvo los citados. No se ejecutó ninguno.
- Frontend: `QuizScreen`, `ProfileScreen` y el resto de pantallas no se leyeron completas. No revisé la página de privacidad del frontend.
- `services/dkt.py` y `ml/*`: no revisados en detalle; no se confirmó si sirven predicciones en producción.
- Migración de `tutor_usage` y el endpoint admin `/admin/ops/tutor-usage` solo parcialmente leídos (`admin.py:1066-1085`).
- Otros archivos que coincidían con el patrón amplio (`open_badges.py`, `apple_signin.py`, `data_export.py`, `account_deletion.py`, `schemas/user.py`, `core/security_middleware.py`) no se revisaron como usos de LLM. Solo se leyeron los fragmentos citados.


## 7. Cuentas internas y métricas de negocio

Las cifras del Command Center (MRR, pagadores, K-factor) son **estimaciones**: MRR = Σ(precio configurado × cuenta por tier), no cobros reales (`admin.py:1222-1231`). Cuentas internas (`is_internal`) y `role=owner` se excluyen de «usuarios reales» (`admin.py:601-603`). **No verificado:** que los precios configurados coincidan con los de Paddle en producción.
