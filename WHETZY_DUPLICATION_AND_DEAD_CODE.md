> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.


> **Aviso de uso — 2026-11-28:** este inventario fue revisado el 2026-11-02 contra otro SHA. Sus candidatos de código muerto, dependencias y duplicaciones no son instrucciones de borrado vigentes. Antes de retirar algo, repetir búsqueda estática y dinámica en el SHA actual (imports directos/dinámicos, rutas, jobs, scripts, tests, configuración y carga reflejada), comprobar referencias externas y añadir pruebas de no regresión. Si la evidencia no es concluyente, conservarlo y clasificarlo como candidato.

# WHETZY — Duplicación y código muerto

**Regla de esta misión: no se borra nada.** Cada fila indica ubicación, evidencia, función, impacto, riesgo de retirada y recomendación. «Muerto» solo se afirma cuando busqué **importaciones estáticas y dinámicas, scripts, tests y configuración** (búsqueda anotada en la columna Evidencia); si no, el término es *candidato*.

## 1. Código sin consumidor confirmado

| ID | Ubicación | Evidencia (búsqueda y alcance) | Función | Impacto | Riesgo de retirar | Recomendación | Etiqueta |
|---|---|---|---|---|---|---|---|
| M-1 | `backend/app/core/admin_auth.py:116` `require_admin` (HMAC o clave) | `grep` en `backend/app`: solo `authz.py:40` (lista de nombres) y `tests/unit/test_admin_auth.py`. Ninguna ruta lo importa | Autenticación HMAC de scripts | Es la defensa que S-1 necesita y **no está conectada** | Alto si se borra (la rama `admin-hmac` lo conecta) | **No borrar**: conectar (rama H2) | **Verificado** |
| M-2 | `backend/app/core/security.py:360-463` refresh opaco (`create_opaque_refresh_token`, `refresh_token_rotation`) y tabla `refresh_tokens` | Único llamador fuera de su fichero: tests (`test_auth_hardening.py:175,207`); la purga y la exportación sí tocan la tabla | Refresh con detección de reutilización | Mecanismo mejor que el vigente (JWT refresh), sin uso | Medio | Adoptarlo (S-3) o retirarlo; decidir | **Verificado** |
| M-3 | `backend/app/services/email.py:712,729` `send_support_ticket`, `send_support_resolved` | `grep` en `backend`: ningún llamador | Correos de soporte | Nulo | Bajo | Retirar o cablear al flujo de soporte | **Verificado** |
| M-4 | `backend/app/models/campaign.py` (`Campaign`, `CampaignClick`) | Sin escritor en la app; solo `periodic.py:340-352` purga clicks; migración `t9u0v1w2x3y4` (Serie 26) la creó | Distribución masiva ES (Serie 26) | Tablas sin datos nuevos | Medio (migración existe) | Decidir con H.23 | **Verificado** (búsqueda de constructores en `backend/app`) |
| M-5 | `backend/app/services/payment_service.py:112-140,144` `calculate_subscription_revenue`, `schedule_instructor_payout` | El agente: sin llamadores; el módulo **sí** lo importa `instructor_service.py:20` | Reparto a instructores; fija 100/300 créditos por plan (número duro) | Contradice ADR de créditos si se activara | Bajo | Retirar las dos funciones o documentarlas | **Parcialmente verificado** (importador del módulo verificado; ausencia de llamadores a esas dos funciones: informe del agente) |
| M-6 | `backend/app/core/pagination.py` | `grep` en `backend scripts docs .github`: solo `tests/test_pagination.py` y docs archivados | Paginación común | Nulo | Bajo | Retirar con su test, o usarlo | **Verificado** (alcance de la búsqueda indicado) |
| M-7 | `GET /api/v1/admin/ops/errors` | Devuelve `error_count: null` siempre (`admin.py:413-428`) | Contador de errores | Pestaña con dato vacío | Bajo | Conectar a `llm_calls`/Sentry o retirar | **Verificado** (agente, citas de línea) |
| M-8 | Endpoints admin sin pantalla: `security/ip-analysis`, `security/rate-limit-hits`, `gdpr/exports`, `instructor/*`, `promo/batch`, `email/status`, `email/test` | Búsqueda en `frontend/src` sin tests | Herramientas internas | Funcionan por API; nadie las llama desde la UI | Bajo | Mantener (útiles por script) | **Parcialmente verificado** (informe del agente) |
| M-9 | `frontend/src/components/common/ResponsiveTable.tsx` | `grep` en `src package.json vite.config.ts scripts e2e`: ninguna referencia fuera del propio fichero | Tabla responsive | Nulo | Bajo | Retirar | **Verificado** |
| M-10 | `frontend/src/components/common/DistributionBanner.tsx` | Referencias: solo el test `button.listaBlanca.test.ts` | Banner de distribución | Nulo | Bajo | Retirar con la entrada de la lista blanca | **Verificado** |
| M-11 | `frontend/src/hooks/use-mobile.ts`, `useExperiment.ts` | Solo los usa `src/test/hooks.gestures.mobile.experiment.test.tsx` | Hooks | Nulo | Bajo | Retirar o usar | **Verificado** |
| M-12 | `react-router-dom` y `@tanstack/react-query` en `frontend/package.json` | Sin importaciones en `src`, `e2e`, `scripts`, `vite.config.ts` (solo `package.json`) | Dependencias | Peso del `node_modules` y superficie de avisos de seguridad | Bajo | Quitar de `package.json` en un PR aparte (el enrutado es manual) | **Verificado** |
| M-13 | `backend/backup.sql`, `backend/backup_local.sql` | Versionados, 0 bytes | Restos | Invitan a volcar datos | Nulo | Quitar del índice y `.gitignore` | **Verificado** |
| M-14 | `frontend/src/i18n/{es,en}/instructor.json` | El agente: no se importa ni está en `ROLE_NAMESPACES`; hay pantalla `InstructorScreen` | i18n de instructores | Posible texto sin usar | Bajo | Revisar | **Parcialmente verificado** |

### No son código muerto (falsos positivos que el análisis estático daba)

`backend/app/ml/{benchmark_kt,irt_calibration,exam_pass_predictor}.py` los usan tests y scripts de calibración (`backend/scripts/irt_parameter_recovery.py`, `beta_binomial_calibration.py`), no la app; `frontend/src/entry-server/landingEntry.tsx` lo carga `scripts/prerender-landing.mjs` (importación dinámica); `models/payment.py` lo importan `content_loader.py` y `models/__init__.py`. **Lección de la misión:** el análisis por nombre dio 5+5 candidatos y 4 resultaron falsos al buscar scripts y cargas dinámicas.

## 2. Duplicaciones y sistemas redundantes

| ID | Duplicación | Dónde | Por qué importa | Recomendación | Etiqueta |
|---|---|---|---|---|---|
| R-1 | **Tres raíles de pago**: Paddle (vivo), Stripe (residual, con tablas `stripe_customers`, endpoints y servicio), RevenueCat (esqueleto) + `models/payment.py` heredado (`payment_rail_config`, `payment_webhooks`, `paddle_subscriptions` **sin migración propia**, ver D-1) | `billing.py`, `webhooks.py`, `stripe_service.py`, `revenuecat_service.py`, `payment_service.py` | Tres superficies de ataque y de mantenimiento; solo una procesa dinero hoy. Stripe y RevenueCat **no tienen idempotencia** | Decidir H.29 definitivamente; retirar Stripe cuando el dueño lo confirme | **Verificado** |
| R-2 | **Tres mecanismos de autenticación de administración**: JWT dueño+2FA, `X-Admin-Key` en claro, HMAC de scripts; y **dos funciones llamadas `require_admin`** (`admin.py:66-78`, alias de `require_owner`; `admin_auth.py:116`) | `admin.py`, `admin_auth.py` | Confunde (el matriz de autorización las trata igual) y deja S-1 | Unificar (rama H2) | **Verificado** |
| R-3 | **Dos sistemas de refresh** (JWT vigente y opaco en BD) | `security.py`, `auth.py` | Ver M-2 | Elegir uno | **Verificado** |
| R-4 | **Dos registros de auditoría**: `audit_log` (seguridad) y `admin_action_log` (administración) con retenciones distintas | `models/auth.py:100`, `models/admin.py:46` | Intencional (finalidades distintas) pero con campos solapados (IP, actor) | Documentar; no unificar sin decisión de privacidad | **Verificado** (dos tablas) |
| R-5 | **Métricas en tres sitios**: `/admin/metrics/*`, `/analytics/*` (clave K) y `/admin/kpi/dashboard`; el embudo existe en `admin.py:149` y en `services/analytics.py:136` | `admin.py`, `analytics.py` | Cifras que pueden diferir (distintos filtros de «usuario real») | Registro de métricas (serie 54.5 del plan) | **Parcialmente verificado** (existencia de ambos; diferencia numérica no medida) |
| R-6 | **Dos analíticas de cliente**: `analytics_events` propia (`/analytics/client-events`) y PostHog (decisión del dueño) | `fxAnalytics.ts`, `docs/CONECTORES.md` | Duplicidad de fuente de verdad | Elegir una | **No verificado** (no revisé qué manda a PostHog) |
| R-7 | Enrutado: enrutador manual en `App.tsx` frente a `react-router-dom` declarado | ver M-12 | Confusión | Quitar la dependencia | **Verificado** |
| R-8 | **Ramas duplicadas**: `railway/code-change-LLHV1v`, `…o0cXJk`, `railway/fix-deploy-e4bdca`, `feature/frontend-overhaul-v2` (100 % igual a `master` por contenido), `claude/serie-44-*`/`45-*` (sustituidas por el Command Center #363) | ver Inventario Apéndice A | Ruido; riesgo de reutilizar trabajo ya sustituido | Conservar (no se borran) y marcar como históricas | **Verificado** (comparación de contenido) |
| R-9 | Documentación: `docs/ARCHITECTURE.md` + este conjunto; `STATUS.md` (registro histórico) frente al ledger | `docs/` | Divergencia futura | Este conjunto enlaza, no sustituye | **Verificado** |

## 3. Qué falta comprobar

No se hizo un análisis de duplicación de **lógica** línea a línea (clonado de código); se basó en nombres, lectura de subsistemas y búsquedas. Tampoco se recorrieron las 3.000+ cadenas i18n buscando incoherencias ES/EN (el repo tiene `check:i18n` de paridad de claves, que valida estructura, no calidad lingüística).
