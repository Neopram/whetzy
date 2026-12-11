> **Advertencia de vigencia — 2026-11-30:** Este informe es una auditoría histórica de solo lectura del master `aa551c80` del 2026-11-06. Sus hallazgos Pg-1…Pg-12 y estados no deben copiarse al candidato actual sin revalidación; varias rutas financieras y de webhook han cambiado. La reconciliación actual por código está en [ADR_TRACEABILITY_AUDIT_2026-11-30.md](docs/engineering/ADR_TRACEABILITY_AUDIT_2026-11-30.md), y los gates de release en [RELEASE_READINESS_2026-11-30.md](docs/RELEASE_READINESS_2026-11-30.md). Este documento queda como evidencia histórica, no como registro vivo.

**Modelo en uso:** `claude-sonnet-5-5` (Sonnet 5.5; `get_session`: `session_context.model` y `last_served_model`) · **master:** `aa551c80a1f67bcc59ba17bf8462aabaa897b5ff` (`git ls-remote origin refs/heads/master`) · **Fecha:** 2026-11-06

# WHETZY — Informe maestro de auditoría (v3)

Alcance: auditoría técnica de solo lectura sobre `aa551c80`, más la integración pendiente de `6c0e2f6e` (rama `claude/youthful-allen-i8k7zb-handbook`). Etiquetas: **[V]** verificado en esta ejecución · **[L]** inferencia o informe creíble sin contrastar · **[G]** estimación débil · **[N]** no medido (`unknown`, nunca 0 ni 50). Estados de «hecho»: IMPLEMENTED → TESTED → MERGED (solo el dueño, ADR-45) → VERIFIED IN PRODUCTION. Ninguna cosa de este informe está por encima de IMPLEMENTED salvo que se diga lo contrario.

**El bucle se detuvo por una condición `fail_when`** (ver §1, punto 9). Se completaron los ciclos 1, 2 y 3 y la parte verificable del 4; las partes del ciclo 4 que dependen del dueño figuran como cola, no como resultado.

## 1. Resumen ejecutivo

1. S-1 sigue abierto en master: 10 rutas aceptan la clave en claro `X-Admin-Key` en cualquier entorno (`admin_auth.py:44-62`). El arreglo existe solo en la rama `admin-hmac`, sin PR, sin nivel 2 y sin §7. [V]
2. `/metrics` no tiene autenticación en código (`main.py:184`, `metrics.py`) y `METRICS_ENABLED` vale `True` por defecto (`config.py:224`). [V en código; no repetí el GET a producción]
3. De los 12 hallazgos de pago/dinero Pg-1…Pg-12, los Pg-1…Pg-7 y Pg-9 **existen por lectura de código**; ninguno está reproducido porque no hay Postgres ni Docker en este entorno. Pg-8 es parcial. [V lectura / N reproducción]
4. El CI remoto de GitHub no verifica nada: 23 de 23 runs del workflow `CI` están en `failure` (3–14 s); los 4 jobs de `aa551c80` fallan en 1–2 s. Causa: [N]. La puerta local es la única evidencia posible.
5. Master tiene una sola cabeza de Alembic, `20261101_llm_calls` (76 ficheros, 76 revisiones; cálculo estático). La cabeza en producción es [N].
6. `pip-audit` sobre las 34 dependencias fijadas: sin vulnerabilidades conocidas, y ninguno de los 9 PYSEC ignorados en `ci.yml` aparece ya. No cubre transitivas. `npm audit`: 6 moderadas, 0 altas. [V con límite]
7. Las 8 ramas se fusionan limpias con master; entre ellas solo `docs/CHANGELOG.md` entra en conflicto, en cualquier orden probado. `reembolso-revocado` contiene a `db-integridad`. [V, verificador independiente]
8. Catálogo: práctica de certificaciones pendiente 0; reservadas pendientes 821 (sin contar AZ-900, AI-901 y DP-900, sin tamaño de examen publicado). [V]
9. **Parada:** `docs/AUTONOMOUS_STATE.md` pesa 61.385 bytes frente a un tope de 61.440 (`scripts/check_docs.py:317`): 55 bytes de margen. Esta auditoría no lo toca. Su compactación se registra como bloqueo del dueño (Q-18). [V]
10. La puerta de lanzamiento **no se cumple** (§2). No se declara ninguna tarea completada.

## 2. Puerta de lanzamiento

Se cumple solo si TODOS los criterios cumplen. Sin media ni índice.

| # | Criterio | Estado | Evidencia |
|---|---|---|---|
| 1 | Cero S-* de severidad ≥ media abiertos; `X-Admin-Key` en claro eliminada e integrada | **NO CUMPLE** | S-1 (media-alta) abierto en master; S-6 (media) abierto; S-7 UNKNOWN. Arreglo de S-1 solo en rama `admin-hmac` (`9733e3f`), sin PR. EV-0004, EV-0005 |
| 2 | Cero Pg-* sin reproducir; reproducidos, corregidos e integrados | **NO CUMPLE** | 0 de 9 reproducidos. EV-0010 |
| 3a | Una cabeza de Alembic en master | **CUMPLE** | `20261101_llm_calls`. EV-0011 |
| 3b | Una cabeza en producción; deriva D-1 explicada | **UNKNOWN** | Sin lectura de producción. D-07 pendiente |
| 3c | Backup + restauración ensayados en los últimos 30 días | **UNKNOWN** | `scripts/db_backup.sh` existe; ensayo no consta. EV-0003 (previa) = fail |
| 4 | CI remoto verde, o declaración oficial de la puerta local como única con nivel 2 en master | **NO CUMPLE** | 23/23 en `failure`. `CLAUDE.md` dice «La puerta local es la que vale», pero no hay registro de nivel 2 sobre `aa551c80`. EV-0012 |
| 5a | `ENVIRONMENT=production` observado | **UNKNOWN** | Declaración del dueño (S-7); no observable sin ejecutar nada |
| 5b | `/metrics` protegido | **NO CUMPLE** | Sin autenticación en código. EV-0006 |
| 5c | Alertas activas (Sentry u otra) | **UNKNOWN** | No consultado (Sentry exige autenticación MCP) |
| 6 | Suite completa verde registrada; capturas visuales regeneradas; e2e en la puerta | **UNKNOWN** | 0 ejecuciones de suite (sin base ni Docker) |
| 7a | Catálogo: práctica 100 % | **CUMPLE (certificaciones)** | `catalog_coverage.py`: práctica de certificación pendiente 0. En tracks construidos quedan 2.610 preguntas pendientes (la meta de ADR-54) |
| 7b | Reservadas 100 % en las certificaciones del piloto | **NO CUMPLE** | 821 pendientes. Las certificaciones del piloto no están definidas en lo leído [N] |
| 8 | Tiendas: compilaciones firmadas, `release_check.py` verde, Sign in with Apple verificado | **NO CUMPLE** | `release_check.py` no ejecutado; S-12 no verificado contra Apple; cuentas H.2/H.3/H.5/H.14 en la cola |
| 9 | Documentos vivos sin discrepancias pendientes | **NO CUMPLE** | 4 de las pendientes reconfirmadas vigentes en `aa551c80` (§7) |

## 3. Cola del dueño

Recontada: el ledger muestra **43 filas `HUMAN-BLOCKED (cola §3)` + 9 `HUMAN-BLOCKED`** (`ledger.py stats`), no 17. Varias figuran como DECIDIDA o CERRADA dentro de ese recuento y no las he clasificado una a una [N]. Abajo, las que el prompt exigía cubrir. «Fecha límite» es una **propuesta del agente**, no una decisión.

| ID | Bloqueo | Qué desbloquea | Consecuencia si no se resuelve | Alternativa que el agente puede ejecutar mientras | Fecha límite propuesta | Estado |
|---|---|---|---|---|---|---|
| Q-1 | `ENVIRONMENT=production` en Railway (S-7, H1/H3) | S-7; cierra proveedor OAuth `test`, `init_db`, CORS localhost, `force_question_id` | Con otro valor: 16 diferencias de comportamiento (S-7) | Redactar la comprobación de solo lectura; no puede hacerla sin autorización | 2026-11-13 | [N] sin observar |
| Q-2 | Llamadores externos de `X-Admin-Key` | Integrar `admin-hmac` sin romper scripts | Si hay llamadores, integrar la rama los rompe | Ninguno en `scripts/`, `.github`, `frontend/src`, `backend/scripts` (grep). `scripts/admin_request.py` solo en la rama | 2026-11-13 | [V] en repo / [N] fuera |
| Q-3 | CI remoto (H.13 «CERRADA» frente a 23/23 `failure`; H.66) | Verificación remota; dimensión de CI | Sin CI remoto, nada se verifica fuera de la máquina del dueño | Declarar oficial la puerta local y registrar su salida por commit | 2026-11-20 | [V] fallo / [N] causa |
| Q-4 | Backups y ensayo de restauración | Criterio 3c | Sin copia restaurable probada, una pérdida de datos no es recuperable | Preparar el procedimiento; no ejecuta nada contra producción | 2026-11-20 | [N] |
| Q-5 | Rotación de la clave de Groq (H.12) | Cierra riesgo de clave expuesta | La clave sigue válida si estuvo comprometida | Ninguna | 2026-11-09 | [N] si ya se rotó |
| Q-6 | Cuentas Apple/Google, keystore, SDK (H.2, H.3, H.5, H.14) | Criterio 8 | Sin tiendas | `release_check.py` solo con la rama `salida-tiendas` | por decisión | [V] en ledger |
| Q-7 | Decisión del Plan C (D-11: plan de 20.170 líneas no está en el repo) | Plan de contenido | Se trabaja sin ese plan | Ninguna | por decisión | [N] |
| Q-8 | Fuente de precios LLM | Coste de IA con precio verificable | Costes de IA sin fuente | Nada sin la fuente | por decisión | [N] |
| Q-9 | Pre-deploy de Railway | Migraciones antes del arranque | Ventana de 502/503 en cada despliegue | Describir el cambio | por decisión | [N] |
| Q-10 | `REDIS_URL` | Límite de tasa compartido (S-6, S-15) | Por defecto apunta a localhost (`config.py:61`); sin Redis el límite es por proceso | Ninguna | 2026-11-20 | [N] en producción |
| Q-11 | `PADDLE_ENVIRONMENT` y precios | Cobros reales | Por defecto `sandbox` (`config.py:379`); si no se cambia, no hay cobro real | Ninguna | antes de cobrar | [N] en producción |
| Q-12 | `/metrics` en el borde | S-2 | Rutas y tráfico visibles a cualquiera | Redactar la regla; no la aplica | 2026-11-20 | [V] código |
| Q-13 | Opción C literal de ADR-98 (D-08) | Coherencia decisión/implementación | La API sigue enviando el tamaño del examen | Ninguna | por decisión | [V] |
| Q-14 | Destino de Stripe, RevenueCat y Creator (Pg-8, Pg-10) | Cierra raíles sin uso | H.29 decide web = Paddle, tiendas = RevenueCat, sin Stripe | Documentar | por decisión | [V] ledger |
| Q-15 | Puerta de plan en simulacros (`/mock/start`, `/track/*/start`, `/module/*/test-out/*`) | Monetización de simulacros | Cualquier cuenta autenticada puede iniciarlos | Redactar el test que fija el comportamiento actual | por decisión | [V] ausencia |
| Q-16 | Thompson: conectar o retirar | Código muerto | `select_next_item` sin llamadores fuera de tests; «Thompson» solo en `engine/placement.py` | Ninguna | por decisión | [V] |
| Q-17 | URL de staging | Pruebas fuera de producción | Sin entorno de pruebas | Ninguna | por decisión | [N] |
| Q-18 | **Compactación del ledger** (61.385/61.440 bytes) | Que cualquier sesión pueda escribir en `AUTONOMOUS_STATE.md` | Cualquier adición > 55 bytes rompe `check_docs.py` | Proponer qué filas compactar (como la serie 54); no lo toca | 2026-11-09 | [V] |
| Q-19 | S-6: bloqueo por (email, IP) frente a por cuenta | Credential stuffing distribuido | Rotar IP evita el bloqueo; el diseño actual evita que un tercero deje fuera al dueño | Ninguna | por decisión | [V] |
| Q-20 | Los 9 `--ignore-vuln` de `ci.yml` | Higiene de dependencias | Hoy no aparecen en `pip-audit`; podrían aplicar a transitivas | Auditar con el árbol resuelto | 2026-11-20 | [V] límite |
| Q-21 | Integración de ramas (solo el dueño fusiona, ADR-45) | S-1, H4–H10 y documentación | Master conserva los defectos | Orden recomendado en §6 | 2026-11-13 | [V] |
| Q-22 | Proteger `master` con PR obligatorio (H.16) | Evita pushes directos | — | — | por decisión | [N] |

## 4. Hallazgos S-*

Estado: abierto = en master sin corregir; en rama = corregido sin integrar; integrado.

| ID | Estado | Severidad (juicio del auditor) | Evidencia | Prueba existente | Falta para TESTED |
|---|---|---|---|---|---|
| S-1 | Abierto; en rama `admin-hmac` | Media-alta | `admin_auth.py:44-62` sin `ENVIRONMENT`; solo `require_admin:136` lo mira. 10 rutas: `content.py:55,120,206,256,302`, `analytics.py:34,46,145,154`, `push.py:190`. Verificador: CONFIRMADA | `test_admin_auth.py` (en la rama) | Nivel 2 sobre la rama + §7 + integración |
| S-2 | Abierto | Baja | `main.py:184`, `metrics.py:88-95`, `config.py:224` | Ninguna | Decisión (Q-12) + test |
| S-3 | Abierto | Media-baja | `/auth/refresh` no revoca el refresh JWT anterior (`auth.py:~335-400`) | Solo refresh opaco (`test_auth_hardening.py:175,207`); `test_auth.py:205` refresca una vez | Test de reutilización + corrección |
| S-4 | Abierto | Baja | Comentario `auth.py:350` dice que 2FA sube `jwt_version`; `enable_2fa` (`security.py:668-693`) no | `test_enable_2fa` (`test_auth_hardening.py:300`) no lo comprueba | Test + corrección |
| S-5 | Abierto | Baja-media | `last_used` se escribe (`security.py:722,732`) y no se lee | Ninguna sobre `last_used` | Test + corrección |
| S-6 | Abierto; es una decisión de diseño | Media | Bloqueo por (email, IP), `security.py:303-357` | Dos tests **fijan** ese diseño: `test_auth_hardening.py:139-154`, `test_p0b_auth_hardening.py:144-151`. Ninguno cubre el riesgo de IP rotando | Decisión del dueño (Q-19) |
| S-7 | UNKNOWN | Media-alta si es cierta | Dueño declara `ENVIRONMENT` sin fijar | `test_oauth.py` | Observación de producción |
| S-8…S-16 | No re-auditados | — | Estado del documento `WHETZY_SECURITY_AUDIT.md`; no los reabrí | — | — |

**Nuevos de este ciclo:**
- Cabeceras de producción (un GET a `/health/live`): HSTS `max-age=63072000; includeSubDomains; preload`, CSP `default-src 'none'; frame-ancestors 'none'; base-uri 'none'`, `x-frame-options: DENY`, `nosniff`. [V]
- Propiedad por objeto: `exams.py:54` (404 si `attempt.user_id != user.id`), `duels.py:164`, `security.py:551-555`, `moderation.py:104-110` filtran por usuario. `project.py` y `bootcamp.py` también. Sin candidato de IDOR. Sin leer los cuerpos de las rutas `track_id`/`module_id`, ni comprobar una a una las dependencias de las rutas admin. [V parcial]
- `/metrics` etiqueta con `request.url.path` completo; con UUID o slug podría subir la cardinalidad. [L, no medido]

## 5. Hallazgos Pg-*

Ninguno reproducido. «Reproducible por» describe el test exacto a ejecutar; **no se ejecutó**: la suite usa SQLite en memoria (`conftest.py:15,52`), no hay Postgres en el puerto 5433 ni daemon de Docker. Patrón a reutilizar: `tests/unit/test_streak_shop_race_pg.py`, con `WHETZY_PG_TEST_URL` apuntando a un Postgres **desechable**.

| ID | Defecto (existe por lectura) | Reproducible por | Rama que lo corrige |
|---|---|---|---|
| Pg-1 | Reembolso con commit intermedio: `webhooks.py:139-146` y `_apply_refund` hacen commit; un fallo posterior devuelve 500 y el reintento de Paddle lo descarta como duplicado | **Fixture:** usuario con compra de certificación y suscripción pagada. **Acción:** entregar `adjustment.created` (reembolso total) con `monkeypatch` de `revoke_refunded_subscription` para que lance tras el primer commit; luego entregar el **mismo** `event_id`. **Aserción:** tras el reintento el plan debe estar retirado. Hoy debe fallar | ninguna |
| Pg-2 | `_is_stale` lee `max(occurred_at)` y después inserta, sin bloqueo por entidad | **Fixture:** dos eventos `subscription.*` de la misma suscripción con `occurred_at` distintos. **Acción:** dos peticiones concurrentes, con un `sleep` inyectado entre `_is_stale` y el `flush`. **Aserción:** el estado final es el del evento más reciente | ninguna |
| Pg-3 | `_extend_welcome` (`economy.py:451-468`) alarga el lote positivo, pero los gastos heredan la caducidad vieja (`:228`); `get_balance` suma por `expires_at > now` (`:107-108`) | **Fixture:** lote de bienvenida de 30 días y un gasto FIFO. **Acción:** `_extend_welcome`, luego avanzar el reloj 31 días con `monkeypatch` de `datetime` en `economy`. **Aserción:** saldo = lote − gasto. Corre en SQLite. Indicio parcial: el vector exacto no se ejecutó | ninguna |
| Pg-4 | `redeem_code` sin `FOR UPDATE` (`economy.py:841-896`) | **Fixture:** `PromoCode(max_uses=1)` y dos usuarios. **Acción:** dos sesiones concurrentes, con `sleep` entre el check de `max_uses` y el `commit`. **Aserción:** una sola `PromoCodeRedemption` y `current_uses <= max_uses`. Hoy debe sobrepasar | ninguna |
| Pg-5 | `grant_credits` y `register_referral` comprueban por SELECT y luego insertan, sin savepoint; el segundo `flush` lanza `IntegrityError` sin capturar | **Acción:** dos llamadas concurrentes con la misma `idempotency_key` y el mismo `referred_id`. **Aserción:** una ejecución y la otra idempotente, sin 500 | ninguna |
| Pg-6 | `instructor_service.py:183-198` crea `InstructorPayout` sin `UniqueConstraint` | **Acción:** dos inscripciones concurrentes al mismo curso en el mismo mes. **Aserción:** una única fila `pending` por (instructor, `period_start`). Hoy hay dos. Solo con marketplace encendido | ninguna |
| Pg-7 | `spend_fifo` (`economy.py:~160-250`) sin bloqueo; los `with_for_update` del fichero están en `:484,534,626` | **Fixture:** saldo 100. **Acción:** dos `spend_fifo(80)` concurrentes con `ref_id` distintos y `sleep` tras el check. **Aserción:** solo uno devuelve `True` y el saldo ≥ 0 | ninguna |
| Pg-8 | Stripe sin dedupe ni orden (`billing.py:113-146`, sin id de evento en `grep`); RevenueCat sin `REFUND` entre sus eventos y devuelve `True` ante tipo desconocido | **Acción:** entregar dos veces el mismo `checkout.session.completed`; entregar `customer.subscription.deleted` viejo después de uno nuevo; entregar un `REFUND` de RevenueCat. **Aserción:** un solo efecto, sin regresión de estado, plan retirado. [L parcial: el verificador no abrió el código] | ninguna |
| Pg-9 | `effective_tier` (`entitlements.py:74-83`): con `subscription_expires_at = NULL` el acceso no caduca | **Fixture:** `subscription_tier="pro"`, `subscription_expires_at=None`. **Aserción de diseño:** cada rama de `apply_subscription_event` fija una caducidad no nula. Depende de que Stripe deje `NULL` | ninguna |
| Pg-T | **No aparece definido** en `WHETZY_OPEN_RISKS.md` ni en ningún `WHETZY_*.md` (grep `Pg-` solo da Pg-1…Pg-12) | No puedo redactarlo [N]; pido su definición | — |
| Pg-11, Pg-12 | Reembolso de certificación borra la fila; `price_usd` en `Float` | ver ramas | `reembolso-revocado` (Pg-11), `db-integridad` (Pg-12) |

**Paddle:** toda la deduplicación vive dentro de `if event_id:` (`webhooks.py:132`). Sin `event_id`, el evento se aplica y no se registra. `verify_webhook` (`paddle_billing.py:72-106`) no exige `event_id`; falsificarlo requiere el secreto de firma, y Paddle siempre lo envía (`paddle_billing.py:13`). Fallo de robustez, no explotable en la práctica. [V]

**Otros del motor y el dinero:**
- Puerta de plan en `/exams/mock/start`, `/track/{id}/start` y `/module/{id}/test-out/*`: ausente en `exams.py`, `mock_exam.py` y `track_exam.py`. **DECISIÓN DEL DUEÑO**, no defecto. No abrí `certification_service`; `/certification/{id}/start` y `unlock-with-credits` sí tienen cadena propia.
- `select_next_item` (`engine/placement.py:105`): solo lo llaman `test_placement_params.py:116,131`. `services/placement.py` usa `_next_item` (`:148-164`) con `fisher_information`, `update_ability` (`:190`) y `get_placement_result` (`:464`). Código muerto en producción.
- `min_mastery_to_unlock`: default 0.7 (`models/content.py:80`). En `content/curriculum/tracks.json`, 15 módulos a `0.0` y 8 a `0.7`.
- `redeem_code`: además de la carrera, un doble clic del mismo usuario puede acabar en 500 en vez de 400 (`endpoints/economy.py:152-157`).
- Cobertura: práctica de certificación pendiente 0; reservadas pendientes 821; AZ-900, AI-901 y DP-900 sin tamaño de examen. 24 de 45 tracks construidos. 3.431 preguntas pendientes en total.

## 6. Ramas y orden de integración

Todas las ramas parten de `718bdb81`, 10 commits detrás de master. Ninguna tiene nivel 2 ni §7. Solo el dueño integra (ADR-45).

| Rama | Cabeza | Commits | PR | Ficheros / migraciones |
|---|---|---|---|---|
| `handbook` | `6c0e2f6` | 1 | #411 fusionado **sin** este commit | 7 `WHETZY_*.md` · 0 migraciones |
| `fix-fecha-precios` | `6ffd721` | 1 | sin PR (en los 30 más recientes) | `test_llm_prices.py` |
| `a11y-copy` | `f265f5e` | 1 | #407 cerrado, sin fusionar | `QuizScreen.tsx`, i18n, CSS, test |
| `db-integridad` | `3e11caa` | 2 | #408 cerrado, sin fusionar | 2 migraciones, `economy.py`, `exam.py`, `certification.py`, `CLAUDE.md` |
| `reembolso-revocado` | `a3ef7a5` | 3 (incluye las 2 de `db-integridad`) | #409 cerrado, sin fusionar | 3 migraciones |
| `cifras-free` | `c75fca7` | 1 | #410 cerrado, sin fusionar | `content.py`, `schemas/content.py`, front |
| `hoy-estado` | `130a298` | 3 (uno duplica `6ffd721`) | sin PR | front + `test_llm_prices.py` |
| `salida-tiendas` | `c9b4a74` | 2 | sin PR | `release_check.py`, fichas, `build.gradle`, `pbxproj` |
| `admin-hmac` | `9733e3f` | 1 | sin PR | `admin_auth.py`, `admin_signing.py`, 3 endpoints, ~12 tests, `DECISIONS.md` (ADR nº 99) |
| `sin-cifras` | `80cb9f9` | 0 | #406 fusionado | ya en master |

- **Conflictos:** contra master, las 8 limpias. Entre ellas, solo `docs/CHANGELOG.md` (7 ramas lo tocan; `fix-fecha-precios` no). `i18n/*/common.json`, `services/api.ts` y `content.py` se fusionan limpios. 28 parejas y 3 órdenes secuenciales probados por un agente distinto. Limitación: el CHANGELOG no se resolvió realmente.
- **Migraciones:** cadena lineal `llm_calls` → `cert_price_numeric` → `credit_ledger_lot_idx` → `cert_purchase_revoked`. Integrar `reembolso-revocado` basta. Las demás no tocan `alembic/`. Tras integrar, la cabeza documentada en `CLAUDE.md` pasa de 76 a 79 migraciones.
- **ADR nº 99:** no existe en master (el mayor es el 98). Solo `admin-hmac` lo añade; ninguna otra rama añade ADR nº 99 ni ADR nº 100. [V]
- **Orden recomendado:** (1) `reembolso-revocado` (incluye `db-integridad`); (2) `admin-hmac`, tras resolver Q-2; (3) `cifras-free`, tras resolver Q-13; (4) `a11y-copy`; (5) `fix-fecha-precios` o `hoy-estado`, no ambas por separado: el cambio es el mismo; (6) `salida-tiendas`; (7) `handbook`. El CHANGELOG se resuelve a mano en cada paso.
- **Impacto de integrar `6c0e2f6`:** solo documentación. Sustituye la versión anterior del handbook, cambiando el cuadro de «porcentajes realistas» por la EIAE con estados `CAPPED_*`, #124 como riesgo transversal y prioridades por impacto. `EIAE` y `CAPPED_` aparecen 0 veces en master y 19 y 90 en la rama. **Impacto de no integrarlo:** master conserva el cuadro sin estados.
- **Riesgo si se altera el orden:** ninguno de conflicto adicional medido. El riesgo real es integrar `db-integridad` y `reembolso-revocado` por separado y en orden inverso: no probado.

## 7. Discrepancias documentales

Reconfirmadas pendientes en `aa551c80`: D-02 (`RUNBOOK.md:209` afirma `alembic stamp head`), D-03 (`COMMAND_CENTER.md:20` «cada endpoint exige dueño y 2FA»), D-04 (`COMMAND_CENTER.md:72-81` ubica la comparación constante en `content.py` y `push.py`), D-05 (`auth.py:350` frente a `enable_2fa`), D-01 (ledger H.13 «CERRADA» frente al CI en `failure`). D-12 (ADR nº 99) verificada: pendiente de integración. El resto de las 14 pendientes del registro no las reabrí.

## 8. Evidencias

Campos comunes a todas: **entorno** local salvo indicación · **fecha** 2026-11-06 · **commit del checkout** `aa551c80` · **versión desplegada** unknown. Las tres previas (EV-0001 `/health`, EV-0002 `alembic heads`, EV-0003 `backup*.sql` = fail) conservan sus limitaciones y no se reinterpretan.

| EV | Criterio | Procedimiento | Esperado → obtenido | Resultado | Verificador independiente | Limitaciones / riesgo residual |
|---|---|---|---|---|---|---|
| EV-0004 | S-1: `static_key_matches` ignora `ENVIRONMENT` | `grep -n ENVIRONMENT backend/app/core/admin_auth.py`; lectura `:44-65` | Sin mención dentro de la función → solo líneas 15-16 (docstring) y 136 | pass | **Sí** (agente distinto) | Solo `aa551c80` |
| EV-0005 | S-1: 10 rutas con clave en claro | `grep -c "Depends(_require_admin_key)"` en `content.py`/`analytics.py`; `push.py:190` | 10 → 5+4+1 | pass | **Sí**, con grep global | Rutas fuera de `backend/app` no buscadas |
| EV-0006 | S-2: `/metrics` sin autenticación | Lectura `main.py:184`, `metrics.py:88-95`, `config.py:224` | Sin guardas → sin guardas | pass (código) | **Sí** | No repetí el GET a producción; no se observa el despliegue |
| EV-0007 | Cabeceras de producción | **producción**, `curl -D -` a `https://api.whetzy.com/health/live` (una vez) | HSTS, CSP | pass | no | Solo esta ruta; despliegue desconocido |
| EV-0008 | `pip-audit` | `python3.13 -m venv`; `pip-audit -r backend/requirements.txt --no-deps --disable-pip` | Ninguna conocida → «No known vulnerabilities found» | pass | no | Sin transitivas; fuente OSV/PyPI en la fecha |
| EV-0009 | `npm audit` | `npm audit --package-lock-only` en `frontend/` | — → 6 moderadas, 0 altas/críticas | pass | no | Solo lockfile |
| EV-0010 | Pg-1…Pg-9 existen | Lectura de los ficheros citados | Defecto presente → presente en 8 de 9 | pass (lectura) | **Sí** (Pg-8 NO CONCLUYENTE para el verificador) | **Ninguno reproducido** |
| EV-0011 | Una cabeza de Alembic | Script que resta `down_revision` de `revision` sobre 76 ficheros | 1 → `20261101_llm_calls` | pass | no | Cálculo estático, no `alembic heads` (choque de nombre con el directorio) |
| EV-0012 | CI remoto | `actions_list list_workflow_runs` (25) y `list_workflow_jobs` (run 42213723937) | Verde → 23/23 `failure`, 3–14 s; 4 jobs en 1–2 s | **fail** | no | Causa [N]; sin pasos visibles |
| EV-0013 | Ramas: conflictos y apilado | `git merge-tree --write-tree`; `git merge-base`; `git cherry`; `git patch-id` | — → ver §6 | pass | **Sí** (C1…C6) | CHANGELOG no resuelto de verdad |
| EV-0014 | Ledger cerca del tope | `wc -c docs/AUTONOMOUS_STATE.md`; `grep _MAX_LEDGER scripts/check_docs.py` | < 59.440 → 61.385 / 61.440 | **fail** | **Sí** (el segundo contraste del dueño) | — |
| EV-0015 | Cobertura | `python3 scripts/catalog_coverage.py` | — → práctica 0, reservadas 821 | pass | no | Proxy de objetivos por skill |

## 9. Qué sigue [N] y por qué

- Estado real de producción: `ENVIRONMENT`, `REDIS_URL`, `PADDLE_ENVIRONMENT`, cabeza de Alembic, backups, alertas. No se leyeron variables ni se hicieron más peticiones que las permitidas.
- Reproducción de Pg-1…Pg-9: sin Postgres ni Docker.
- Suite completa, `mypy --strict`, frontend, e2e: no ejecutados.
- Transitivas con CVE; cardinalidad real de `/metrics`.
- Cuerpos de las rutas `track_id`/`module_id` y dependencias de las rutas admin.
- Causa del fallo del CI remoto.
- Pg-T: no definido en lo leído.
- Q-8, Q-9, Q-17: sin información en lo leído.
- S-8…S-16: no reabiertos.
- Nada más: `check_docs.py` sí se ejecutó (sección 12).

## 10. Prioridades por impacto, riesgo y evidencia

1. **S-1 (integrar `admin-hmac`)**: impacto alto, evidencia verificada. Depende de Q-2.
2. **Q-1 (`ENVIRONMENT`) y Q-5 (clave de Groq)**: no tienen evidencia local; coste mínimo para el dueño.
3. **Reproducir Pg-4, Pg-7 y Pg-1** en un Postgres desechable: dinero, evidencia solo de lectura.
4. **Q-3 (CI remoto)**: sin él, todo lo demás se verifica solo a mano.
5. **Q-4 (backups)**: sin ensayo, el riesgo no es medible.
6. **Q-18 (ledger)**: bloquea a cualquier sesión que quiera escribir en él.
7. S-3, S-4, S-5: correcciones pequeñas con tests, severidad baja o media-baja.
8. Integración de ramas en el orden de §6.

## 11. Qué haría a continuación un agente de implementación (sin iniciarlo)

Una rama por bloque, cada una con su PR en borrador, su nivel 2 y su §7:
- `audit/pg-repro-postgres`: tests de §5 con `WHETZY_PG_TEST_URL`; solo tests, sin arreglos.
- `audit/s4-s5-tests`: tests rojos para S-4 y S-5, después sus correcciones.
- `audit/redeem-lock`: Pg-4 con `UPDATE … WHERE current_uses < max_uses` atómico, tras reproducirlo.
- `audit/metrics-edge`: S-2, según Q-12.
- `audit/ledger-compact`: compactación del ledger (Q-18), por el procedimiento de la serie 54.
- `audit/docs-d02-d05`: corregir RUNBOOK, COMMAND_CENTER y el comentario de `auth.py:350`.

## 12. Desviaciones del procedimiento, declaradas

- `git fetch` de 10 ramas (escribe solo en `.git`). No estaba en la lista de git de solo lectura. Avisé al dueño y este pidió continuar, pero no lo autorizó con palabras explícitas: queda como desviación no autorizada de forma expresa.
- Rama de escritura: `claude/eager-keller-q8pvyy` (límite de la sesión), no `claude/<sesion>-audit-v3`; autorizada por el dueño el 2026-11-06.
- `pip-audit` y `npm audit` instalados/ejecutados en un venv del scratchpad, sin tocar el repo.
- 3 subagentes Sonnet de solo lectura (de 12 permitidos); 0 de 2 ejecuciones de suite completa.
- Un hallazgo propio corregido tras el §7: el que decía que S-6 no tenía test (§4).
- Llamadas a GitHub MCP (lista de PR y de runs) de solo lectura.
- `python scripts/check_docs.py` con Python 3.12.3 (venv del scratchpad con `backend/requirements.txt`, `PYTHONPATH=backend`): **All checks PASSED**, rc=0, sobre el árbol con este informe y su fila de inventario. La primera ejecución falló por dos errores míos (resumen del inventario sin actualizar y mención «ADR nº 99» que solo existe en una rama); se corrigieron y se repitió. La salida de la guardia no se adjunta; se puede reproducir.


---

## Actualización de rescate — 2026-11-29

La recomendación de integración histórica de este informe ya no se debe aplicar literalmente sobre las ramas antiguas. #407–#410 fueron cerradas sin merge durante una operación de limpieza; sus cambios relevantes se portaron selectivamente a la rama #489. El rescate actual incluye accesibilidad/copy Free (#407), dinero e índice del ledger (#408), revocación auditable (#409) y ocultación de cifras del catálogo a Free/anónimos (#410).

La cadena antigua de #408/#409 se reencadenó al final de las migraciones existentes en #489:

`20261128_glossary_skill_id` → `20261129_cert_price_numeric` → `20261129_credit_ledger_lot_idx` → `20261129_cert_purchase_revoked`.

La secuencia contiene 84 ficheros Alembic en la rama. No se ha ejecutado. #489 está abierta y en draft; master no se ha modificado. No fusionar ni desplegar las antiguas ramas #408/#409 por separado, ya que introduciría una cadena divergente. La recomendación correcta es completar la validación del árbol integrado en #489 y decidir su merge al final.


## Referencia transversal de alcance — 2026-11-29

El catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` incorpora quince dominios D01–D15 y sus criterios de auditoría/aceptación. Es una referencia de alcance, no un estado de implementación. Antes de crear trabajo, reconciliar con `docs/AUTONOMOUS_STATE.md`, decisiones ADR, código, contratos, pruebas ejecutadas y riesgos. Las doce oleadas existentes se conservan; no crear una serie paralela ni cambiar estados por documentación.
