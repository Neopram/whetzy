# Plan maestro de Whetzy

> **Normativo vivo desde el 2026-10-04.** El dueño lo aprobó esa noche y pidió llevarlo «a un detalle
> en que ningún modelo cometa un error». Es el norte del producto y **no repite el ledger**, que sigue
> siendo la fuente de verdad del progreso (ADR-40). **Un plan que no es fila del ledger no es un plan**
> (ADR-48): este documento orienta, y las filas mandan. Las cifras del banco no se copian aquí; salen de
> los scripts de §0.3.
>
> **Base:** `master` `bb1d28d`, con el código idéntico a `05b46b1`. La primera versión se escribió sobre
> `05b46b1` y desde entonces solo cambiaron docs. Las referencias usan la ruta completa desde la raíz del
> repo. **Antes de tocar nada, se vuelven a comprobar**: las líneas se mueven.
>
> **Enmienda del 2026-10-04 (noche):**
> - una verificación adversaria encontró 16 incoherencias en la primera versión;
> - el dueño detectó tres: ADR-60 inexistente, series 41–43 inexistentes y `PADDLE_ENVIRONMENT`;
> - todas están corregidas aquí. El error de fondo era presentar **valores por defecto del código como
>   estado de producción**. Ahora tiene su propia etiqueta (§0.2) y es una trampa de §7.

## Estado de lo que este plan cita y todavía no existe en `master`

Comprobado sobre `master` = `4d8b533` el 2026-10-12.

| Qué | Estado comprobado | Hasta que exista |
|---|---|---|
| **Número de ADR de las decisiones del 2026-10-04/05** (perfil público opt-in, la cuña, lecciones corta/extensa, login Google + Apple, orden; D-a … D-f, §6) | **Choca con el ADR-60 real**: `docs/DECISIONS.md` ya tiene un ADR-60 distinto (Knowledge/Retention/Readiness, 2026-10-10) [V]. Este plan las llamaba «ADR-60» | Las decisiones valen; el número lo asigna S5 (propuesto en el PR de esta enmienda) |
| **Series 41**, **42** y **43** | IDs **propuestos** («(prop.)»); **colisionaban con las series 41 («Documentación al día») y 42 («Ultracode») ya abiertas en el ledger**. Desde el 2026-10-22 (H.58, ADR-69 #13) el plan no les da número: cita A.1…A.6, B.1…B.4 y la oleada; el número real es el que les dé S5 | — |
| **Migraciones de la beta** | 58 `paddle_events`, 59 `question_elo_updates` y 60 `user_beta_fields` ya están en `master` (HEAD `20261012_user_beta_fields`, 60 migraciones) [V] | Se fusionan de una en una (SESIONES §5) |


---

## 0. Cómo se usa este documento

### 0.1 Reglas que no se rompen

1. **`master` solo lo fusiona el dueño** (ADR-45). La sesión trabaja en su rama y abre un PR. **Nunca**
   hace push a `master`.
2. **Ficheros compartidos: solo los edita S5** (`docs/SESIONES.md` §3). Son estos:
   - `docs/AUTONOMOUS_STATE.md` (ledger), `docs/STATUS.md`, `docs/CHANGELOG.md`, `docs/DECISIONS.md`;
   - `docs/archive/**`, `CLAUDE.md`, `docs/README.md`;
   - `frontend/package.json`, `frontend/package-lock.json`, `backend/requirements*.txt`, `Dockerfile`;
   - `.github/**`, `.githooks/**`;
   - `scripts/ci_local.sh`, `scripts/ledger.py`, `scripts/check_docs.py`.

   Las demás sesiones **proponen el cambio en su propio PR**: el ledger en «Delta del ledger»
   (`ID | estado nuevo | commit | comando ejecutado | salida real`) y el resto en «Fuera de alcance»,
   con el fichero exacto. S5 vuelve a ejecutar cada comando antes de aplicarlo; si no se reproduce, no
   lo aplica. El #89 sirve para avisar, no sustituye al PR.
   - **`docs/INVENTARIO_DOCS.md`** es de solo-añadir: quien crea un `.md` en `docs/` le añade una línea.
3. **Migraciones de una en una** (SESIONES §5). El PR que trae una migración actualiza las tres líneas
   del HEAD: «HEAD actual» de `CLAUDE.md`, la fila «Alembic HEAD» del ledger y «Current Alembic HEAD»
   de `docs/RUNBOOK.md`. Antes de abrirlo, se avisa en el #89.
   - **55 = `20261004_current_question_id`** (#127, S.4), ya en `master` [V].
   - 56 = `20261010_oauth_pkce`, 57 = `20261010_tutor_tokens`, 58–60 = `20261012_*` (cadena en `down_revision`).
   - Las demás van detrás, en el orden en que se fusionen.
4. **Nunca `create_all`, y nunca borrar ni renombrar tracks o skills sin un mapa de progreso.** Desde la
   54, `content_loader` retira un track con `is_active=false` en vez de borrarlo
   (`backend/app/services/content_loader.py`, retirada de tracks) [V]. Aun así, cambiar un ID deja
   huérfano el progreso que cuelga del ID viejo.
5. **Un PR solo es LISTO con estas cuatro cosas:**
   1. contiene `master`;
   2. nivel 1 en verde (`.githooks/pre-push`);
   3. **`python scripts/check_docs.py` en verde, ejecutado a mano.** El pre-push solo lo corre si el
      push toca `docs/`, `content/`, un `.md`, `ledger.py` o `check_docs.py` (`.githooks/pre-push:197`),
      y `scripts/ci_local.sh` **no lo corre nunca** [V]. Así llegó el #145 con `check_docs` en rojo:
      su push solo tocaba código;
   4. nivel 2 en VERDE (`scripts/ci_local.sh --carril <x> --sha <sha>`).
6. **Cada guarda nueva se muta**: se rompe a propósito, se ve en rojo y se restaura (CLAUDE.md,
   «Estilo»). **Un test que falla al azar no puede ser puerta**: se arregla o se saca. Hoy hay uno:
   `frontend/src/test/profileTab.test.tsx` (fila sin número, prop.).
7. **Después de cada fusión:**
   - Railway en SUCCESS (`list-deployments`);
   - `node scripts/check-deployed.mjs --sha <sha>`, ejecutado desde `frontend/`, en PASS;
   - `/health` 200;
   - una comprobación en producción de lo que cambió.
8. **Textos de interfaz en ES y EN nativos**, con la paridad de `frontend/src/test/i18n.parity.test.ts`
   en verde. Cada rol escribe en su fichero de `frontend/src/i18n/{es,en}/` (SESIONES §6).
9. **Contenido para el alumno:** lo escribe Sonnet desde un fragmento de fuente `reusar`, con revisión
   adversaria y corrector (ADR-59, `docs/PLAN_CONTENIDO.md`). Haiku nunca escribe contenido.

### 0.2 Etiquetas

- **[V]:** comprobado con una herramienta el 2026-10-04 sobre `master` o contra producción (GET
  público, sin autenticar).
- **[def]:** **valor por defecto del código** (`backend/app/core/config.py`). Su valor en producción
  (variables de Railway) **no se ha leído**. **No vale como estado de producción.**
- **[P]:** lo dice un informe o un documento que no se ha vuelto a comprobar.
- **[O]:** propuesta u opinión.

### 0.3 De dónde salen las cifras

| Cifra | Comando |
|---|---|
| Banco, tracks, skills, lecciones, términos | `python scripts/project_snapshot.py` |
| Preguntas pendientes por track | `python scripts/catalog_coverage.py` |
| Estado del backlog | `python scripts/ledger.py stats` / `blocked` / `next` |
| Coherencia entre docs y código | `python scripts/check_docs.py` |

---

## 1. Tesis y métricas norte

**Cuña** (decisión del dueño del 2026-10-04; ADR-60 prop.): preparación de **certificaciones técnicas
en ES y EN**. El marketplace de creadores y el B2B se construyen después, sobre la misma base.

**Métricas norte.** La analítica es **propia**: `backend/app/services/analytics.py` escribe en la tabla
`analytics_events`. No se instala PostHog ni Mixpanel en el navegador; PostHog solo podría entrar como
destino desde el backend, con la privacidad actualizada antes (ADR-50j) [V].
- **Ya existen** las metas D1/D7/D30 y la conversión a 35 días (`PRODUCT_METRIC_TARGETS`,
  `backend/app/services/analytics.py:32-36`; `conversion_d35`, `:312`) [V], con sus referencias de
  ADR-32 y ADR-53 §8.
- **No hay medida real** porque no hay cohorte (H.10).

| Métrica | Definición | Estado |
|---|---|---|
| Activación D0 [O] | % de altas que el mismo día UTC ven ≥ 1 lección y responden ≥ 10 preguntas | **Falta el evento**: no existen `lesson_viewed` ni `answer_submitted` en el código [V]. Se crean sobre `analytics_events` |
| Retención D1/D7/D30 | La que ya calcula `analytics.py` | Existe [V] |
| Conversión | **35 días**, la de `analytics.py` (meta ≥ 0,021, objetivo 0,03) | Existe [V]. No se inventa otra ventana |
| Preparación [O] | % que alcanza «listo para el simulacro» (#133) y aprueba un simulacro | **Falta el evento** `mock_exam_submitted` [V] |

---

## 2. Estado de los actores, flujo a flujo

### 2.1 Alumno

Comprobado sobre `master` = `4d8b533` el 2026-10-12. Las filas que dependen de un PR abierto lo dicen.

| Paso | Hoy | Hueco | Fila |
|---|---|---|---|
| Alta y verificación | `POST /api/v1/auth/verify-email` usa `VerifyEmailRequest` (`backend/app/api/v1/endpoints/auth.py:467`) y la página está en `docs/MAPA_PRODUCTO.md` (`VerifyEmailPage`) [V] | — | B.1, hecho |
| Login social | GitHub y Google con **PKCE** (`oauth.py:45`, `:139`) y `state` atado a una cookie (`set_oauth_state_cookie`, `:157`) [V]; **sin Apple** [V] | Apple antes de la App Store (ADR-13) | A.4 |
| Onboarding | 3 preguntas más la certificación si el objetivo es certificarse. `_placementTrack` usa el objetivo: certificación → su track, trabajo/carrera → `track04`, fundamentos → `track01` (`OnboardingScreen.tsx:67`) [V] | Guardar la ruta elegida en el servidor y llevar al principiante a su primera lección: **en PR** (D-20, migración 60) | B.2 |
| Especialidad activa | `selectedTrackId` solo vive en el `localStorage` del dispositivo (`useAppStore.ts`, `persist`) [V] | `users.target_track_id`: **en PR** (D-20, migración 60) | B.2 |
| Estudiar | «Estudiar» llama a `startQuiz('study', 10)` (`HomeScreen.tsx:98`); la lección es puerta real (`_LESSON_GATED_MODES`, `quiz.py:252`) [V] | Al principiante, la lección como paso 1: **en PR** (D-20) | B.3 |
| Lección | Una por skill, 150–300 palabras por idioma (`backend/tests/content/test_lessons.py`) [V] | Versión extensa a elegir | Oleada C |
| Panel | Igual para todos; la marca de «primera vez» era `whetzy_onboarded_<id>` en `localStorage` (`App.tsx:192`, `:445`) [V]; desde 43.3 es `onboarding_completed_at` en el servidor. Muestra porcentajes del modelo, que ADR-60 prohíbe hasta calibrar | Bandas con evidencia: **en PR** (D-16/D-17) | Oleada D |
| Simulacro | En todos los planes (ADR-58). Hay **219** preguntas con `pool: "simulacro"` en el banco [V]; `MOCK_EXAM_RESERVED_POOL_ENABLED=False` por defecto (`config.py:310`) [V] | 37.24: completar las reservadas (meta ADR-54) | Sin número (prop.) |
| Certificación | 39,99 $ pago único (ADR-49); Paddle cobra en producción (`/billing/paddle/config`: `enabled: true`, `environment: production`) [V]. El examen certificador solo se ofrece con el banco reservado encendido (`_certification_available`, `certification.py:59`, #180) [V]. `CERTIFICATION_PAYWALL=False` por defecto (`config.py:294`); su valor en Railway lo lee el dueño | Webhooks con deduplicación y orden: **en PR** (D-10, migración 58) | Oleada E |
| Perfil público | Apagado por defecto: `PUBLIC_PROFILES_ENABLED=False` (`config.py:371`) y `profiles.py:40` devuelve 404 [V]; el valor en Railway lo lee el dueño (D-14) | Opt-in antes de encenderlo | Sin número (prop.) |

### 2.2 Creador

| Paso | Hoy | Hueco | Fila |
|---|---|---|---|
| Plan Creador | 99,99 $ (ADR-41). `CREATOR_PLAN_REQUIRED=False` [def] (`config.py:266`). En Paddle de producción **no hay precio de Creador**, solo `plus`, `pro` y `certification` [V] | Precio en Paddle y flag | Oleada E |
| Inscripción en un curso de pago | `enroll_student` (`backend/app/api/v1/endpoints/instructor_marketplace.py:200`) responde 402 (`PaymentRequired`, `:241`) si el curso es de pago, y su docstring aún dice «Sin pasarela todavia» (`:212`). `enroll_student_in_course` (`backend/app/services/instructor_service.py:156`) lanza `PaymentRequired` antes de sumar nada [V] | Exigir compra confirmada antes de inscribir. **Urgente**: Paddle ya está en producción | A.3 |
| Payout | `process_monthly_payouts` (`backend/app/services/periodic.py:281-312`) **solo pasa a `processing`** las liquidaciones pendientes de ≥ 50 € el día 15; **el pago lo hace el dueño a mano** desde esa lista, sin mover dinero [V]. Lo llaman `periodic_jobs_loop` (cada hora) y el job `run_payouts` (`backend/app/services/job_worker.py:168-175`) [V] | Activar (H.25) | H.25 |

### 2.3 Empresa

| Paso | Hoy | Hueco |
|---|---|---|
| Página | `/es/empresas` y `/en/enterprise` muestran un aviso honesto con `noindex` (#126) [V] | NECESITO de S6: ¿publicar sin precio? |
| Producto | **No existen** organizaciones, asientos ni equipos en modelos ni endpoints; solo el enum de créditos `SPEND_COMPANY_SEAT` [P, verificador] | Oleada H |
| Precio | Hipótesis interna: 99 $ por asiento y año, mínimo 10 (ADR-47) [V] | Pilotos (H.39) |

### 2.4 Dueño / admin

- **`/admin` existe** (`frontend/src/pages/AdminScreen.tsx`) [V], con endpoints `require_admin` [P].
- **Falta:**
  - el admin **de empresa** (oleada H);
  - la moderación del marketplace. Hoy solo se puede reportar, bloquear y desbloquear usuarios
    (`backend/app/api/v1/endpoints/moderation.py`) [P].

---

## 3. Arquitectura

**Hoy:**
- **API:** FastAPI con 2 procesos gunicorn (`backend/scripts/start.sh:42`, `--workers 2`) [V], en Railway, región `iad` (Railway `list-deployments`) [V].
- **Arranque, en este orden:** `alembic upgrade head` → `content_loader` → `bootstrap_owner` → `seed` → gunicorn [V].
- **Tareas de fondo:** cada proceso arranca 6 en su lifespan (`backend/app/main.py`) [P].
  - La cola de trabajos usa `SKIP LOCKED` (#132) [V].
  - `periodic_jobs_loop` y el bucle de referidos se protegen con un advisory lock [P].
  - `account_purge_loop` corre uno por proceso y es idempotente [P].
- **Frontend:** SPA en Cloudflare Pages [V].
- **Rate limiter:** `REDIS_URL` vale por defecto `redis://localhost:6379/0` [def] (`config.py:61`). En
  producción el limitador cae a memoria, uno por proceso [P, según los logs que leyó S5]. Así, el límite
  real es el doble del configurado.
- **Cobro web:** Paddle en `production`, con token `live` y precios `plus`, `pro` y `certification`;
  sin precios anuales (`GET /api/v1/billing/paddle/config`) [V].

**Objetivo** [O]: un monolito modular. Nada de microservicios con cero usuarios.

| Orden | Cambio | Quién | Coste |
|---|---|---|---|
| 1 | **D1:** vaciar `REDIS_URL` en Railway; montar Redis de verdad cuando haya tráfico | Dueño | 0 |
| 2 | **D4:** `alembic upgrade head && python -m app.services.content_loader` como pre-deploy de Railway, y `start.sh` solo arranca gunicorn. Antes, leer la documentación de Railway sobre pre-deploy | Dueño (panel) + S5 (PR) | Menos caída por despliegue |
| 3 | **D2:** entorno `staging` en Railway, ya aprobado en ADR-50p. **Antes de cambiar nada del cobro**, que ya está en producción | Dueño (clic) + S5 (RUNBOOK) | Un entorno |
| 4 | **D3:** worker aparte | — | No hasta que haya trabajos pesados reales |
| 5 | **Copias:** `scripts/db_backup.sh`, `db_restore.sh` y `db_restore_test.sh` (`docs/RUNBOOK.md`, «DB backup / restore»), con ensayo mensual (33.1, DONE). **RPO ≤ 24 h y RTO ≤ 60 min están sin medir** (`docs/RUNBOOK.md:475-476`) [P] | S5 | Medirlos ya: el cobro está activo |

---

## 4. Oleadas

Cada punto dice qué tocar, qué reutilizar, el test (con su mutación) y cuándo está terminado. Lo
marcado **(D)** es una decisión del dueño, y no se implementa sin ella. Los puntos se citan por su
etiqueta de oleada (A.1, B.2…); el número de fila lo da S5 (ver la tabla de arriba).

### Oleada A: seguridad y dinero (S1; `backend/app/core/**` es de S5)

> **Estado a 2026-10-22 (H.58, ADR-69 #13):** hecha salvo A.6, puntos 1-2 y 4. El estado de cada
> punto lo sigue fijando el ledger; esta nota no lo sustituye.

**A.1 · `/quiz/answer` solo acepta la pregunta servida, y una sola vez.** PR #127.
- Hecho: `down_revision = "20261004_tracks_is_active"` (migración 55), las tres líneas del HEAD al
  día, `git merge origin/master` repetido tras cada ronda de revisión del dueño (el PR se queda
  atrás cada vez que fusiona algo nuevo mientras este sigue abierto). Fusionado: la migración 55 está en `master`.
- Test: responder dos veces la misma pregunta → 409; responder una pregunta que no se sirvió → 409.

**A.2 · El tutor no ayuda en un examen ni con preguntas reservadas, y no cobra cupo si no respondió la IA.**
- Dónde:
  - `backend/app/api/v1/endpoints/tutor.py:43-84` comprueba el cupo antes de llamar y lo anota en `:82`;
  - `backend/app/services/ai/tutor.py:112` (`explain_question`).
- Hechos [V]:
  - `Question.pool` vale `"practica"` por defecto (`backend/app/models/content.py:186`) y el banco
    reservado es `"simulacro"`;
  - `MockExamAttempt` está en `backend/app/models/exam.py:24`;
  - `NullProvider.name = "fallback"` (`backend/app/services/ai/provider.py:32-36`);
  - `complete_named` devuelve el nombre del proveedor (`provider.py:134`; se usa en `services/ai/tutor.py:189-191`).
  - Antes de este cambio ninguno de los dos ficheros miraba `pool` ni `MockExamAttempt`; hoy `endpoints/tutor.py:69-76` sí.
- Cambio:
  1. 403 si `question.pool == "simulacro"`.
  2. 403 si hay un `MockExamAttempt` en curso que contiene esa pregunta.
  3. No llamar a `tutor_quota.record` si respondió `"fallback"`.
- Tests en `backend/tests/integration/test_tutor.py`, cada uno mutado.

**A.3 · Un curso de pago solo se inscribe con la compra confirmada. Es la prioridad 1 de la oleada.**
- Dónde: `backend/app/api/v1/endpoints/instructor_marketplace.py:200` y `backend/app/services/instructor_service.py` (`enroll_student_in_course`).
- **Ya:** un curso con `price_cents > 0` responde **402**, sin fila de inscripción ni de payout. Un
  curso gratis sigue como hoy.
- **Después:** la inscripción la crea el webhook de Paddle, igual que `certification_purchase` en
  `backend/app/api/v1/endpoints/webhooks.py:181`. Lleva el id de transacción como referencia externa e
  idempotencia por evento. Hace falta un precio en Paddle (oleada E).
- Test: sin compra → 402 y el payout no cambia; curso gratis → 201. Mutación: quitar el 402 → rojo.

**A.4 · OAuth con PKCE y `state` atado a una cookie.**
- Cambio:
  - `code_verifier` en `/start`, en una cookie HttpOnly firmada [O] (sin migración);
  - `code_challenge` S256;
  - el callback exige que el `state` de la cookie coincida con el de la query, y manda el `code_verifier`.
- Test en `backend/tests/integration/test_oauth.py`: callback sin cookie → error; `state` cambiado → error.

**A.5 · Cupo del tutor por tokens y sin la sesión de BD abierta durante la llamada al LLM.**
- Hechos [P]:
  - `GroqProvider.complete` no lee `usage`;
  - `TutorUsage` solo cuenta explicaciones;
  - `explain()` mantiene la sesión abierta durante la llamada.
- Cambio:
  - el proveedor devuelve también los tokens;
  - columna de tokens en `TutorUsage` (**migración**, en la cola);
  - el límite va en `config.py` (S5);
  - leer, liberar la sesión, llamar al LLM, y abrir otra sesión para anotar.
- **Carrera entre la comprobación del cupo y la llamada** [V]: hoy se comprueba antes de llamar, así
  que dos peticiones a la vez pasan las dos. Arreglo: reservar el cupo antes
  (`UPDATE … WHERE explanations < límite RETURNING`) y devolverlo si el LLM falla.

**A.6 · El logout invalida de verdad.**
- Hechos [V]:
  - `logout` (`backend/app/api/v1/endpoints/auth.py:353`) sube `jwt_version` (`:371`), audita y borra cookies;
  - `/auth/refresh` (`auth.py:271`) usa un refresh JWT con `jvs`;
  - en `backend/app/core/security.py:316-410` hay refresh opacos con rotación
    (`create_opaque_refresh_token`, `verify_opaque_refresh_token`, `refresh_token_rotation`), **sin usar
    fuera de `security.py`**. Además **tienen un defecto**: `refresh_token_rotation` emite
    `create_access_token(user_id)` **sin `jwt_version`** (`security.py:404`), y `security.py:211`
    rechaza cualquier token cuyo `jvs` no coincida con el del usuario;
  - `jwt_version` sube al cerrar sesión (`auth.py:371`), al cambiar la contraseña (`:459`), al restablecerla (`:628`) y al borrar la cuenta; **no existe** un endpoint «cerrar sesión en todos» aparte.
- Cambio [O]:
  1. Corregir `refresh_token_rotation` para que pase `jwt_version`, con test.
  2. `/auth/refresh` pasa a los refresh opacos.
  3. `logout` revoca el refresh actual.
  4. Endpoint nuevo «cerrar sesión en todos», que sube `jwt_version`.
- Test: el refresh de antes del logout da 401; el de otro dispositivo sigue valiendo.

**La oleada termina cuando:** cada punto tiene su test mutado en rojo, el #127 está fusionado como 55, y
la revisión de COORD no encuentra ninguna ruta que cree dinero o acceso de pago sin cobro.

### Oleada B: flujo de estudio coherente (S1 + S3)

**B.1 · `/verify-email`.**
- Sobre el #145: entrada en `docs/MAPA_PRODUCTO.md`, `git merge origin/master`, `check_docs` en verde y nivel 2.
- Prueba en producción: el enlace del correo (`backend/app/services/email.py:483`, `/verify-email?token=`)
  verifica la cuenta.

**B.2 · Objetivo → especialidad (o ruta, si se aprueba D-a de la propuesta de los 4 puntos) → examen de nivel de esa especialidad.**
1. **Migración** (en la cola): `User.focus_track_id`, o `focus_path_id` si se aprueban las rutas.
2. **Onboarding:** pide la especialidad, la guarda y llama a `startPlacement(<ese track>)` en lugar de
   `'track01'` (`frontend/src/pages/OnboardingScreen.tsx:93`).
3. **El backend ya acepta cualquier track** (`backend/app/services/placement.py:50-58` filtra por
   `Module.track_id` y excluye `pool = "simulacro"`) [V]. Antes de ofrecer un track, se comprueba que
   tiene preguntas que se pueden responder.
4. **Cambiar de especialidad nunca borra nada:** `uq_user_skill_state` (`backend/app/models/user.py:142`) [V].
5. **Tests:**
   - e2e `frontend/e2e/onboarding.spec.ts`: elegir AZ-900 lleva al examen de nivel de AZ-900;
   - integración: cambiar la especialidad no toca `user_skill_states`.

**B.3 · La lección como paso 1 visible.** «Estudiar» (`HomeScreen.tsx:98`) abre la lección
de la skill siguiente si no está vista (`backend/app/services/lesson_gate.py`, `viewed_skill_ids`), en
vez de pasar por el `QuizError` con botón. Test e2e con un alumno nuevo.

**B.4 · Prior de BKT a partir del examen de nivel (S3, (D)).**
- `p_l0 = 0.1` (`backend/app/services/engine/bkt.py:22`) y `p_known = 0.1` (`user.py:152`) [V].
- El examen de nivel **no escribe** `UserSkillState` [P, verificador].
- S3 avisa de que con 1–2 ítems por skill el prior puede ser más ruidoso que el 0,1 fijo.

**La oleada termina cuando** el e2e «alumno nuevo elige AZ-900 → examen de nivel de AZ-900 → lección
antes de la primera pregunta» está en verde en el nivel 2.

### Oleada C: lecciones corta y extensa (COORD contenido + S1 esquema)

Decisión del dueño (ADR-60 prop.): **el alumno elige** entre la versión corta y la extensa, de 15 a 20 minutos.

1. **Esquema.**
   - Campos opcionales `body_long_es` y `body_long_en` en el JSON y en `Lesson`
     (`backend/app/models/content.py:200-224`, **migración**).
   - `_upsert_lesson` (`backend/app/services/content_loader.py:228-247`) los copia con `data.get(...)`.
   - `LessonRead` (`backend/app/schemas/content.py:150-164`) los expone.
   - **No** se crea una segunda lección por skill.
   - **Terreno:** `content_loader`, `models` y `schemas` no figuran en ninguna lista de `SESIONES.md` §4
     → **NECESITO en el #89** para asignarlos (propuesta: S1).
2. **Tests** (`backend/tests/content/test_lessons.py`, terreno de contenido, hoy COORD por ADR-59).
   - La regla de 150–300 palabras sigue para `body_*`.
   - Para `body_long_*`, regla nueva **con el rango que salga del piloto**.
   - Los dos idiomas o ninguno; fuente obligatoria.
3. **Pantalla (S1).** `frontend/src/pages/LessonScreen.tsx` ofrece «Versión corta · ~3 min» y
   «Versión extensa · 15–20 min», y recuerda la preferencia del alumno.
4. **Contenido (COORD).** Piloto de 10 (ADR-59) con la regla de parada de `PLAN_CONTENIDO.md` §4.

**La oleada termina cuando:**
- el piloto pasa (≤ 3/10 con blocker o major);
- su coste queda anotado en `PLAN_CONTENIDO.md` §7;
- el e2e permite elegir versión.

### Oleada D: panel por segmento y pistas de primera vez (S1)

- **Panel** (`frontend/src/pages/HomeScreen.tsx`).
  - La cabecera y «Siguiente paso» dependen de la especialidad y de `onboarding_goal`.
  - El resto se pliega en tarjetas compactas.
- **Pistas.**
  - 3–5 pasos la primera vez, y una ayuda en contexto la primera vez que se abre cada pantalla
    (tutor, repaso, simulacro).
  - Se guardan en el servidor (**migración**) para que no se repitan en otro dispositivo.
  - Accesibles: foco, Esc y texto para lectores de pantalla.
- **La oleada termina cuando:** un test muestra que el panel cambia según el objetivo, y un e2e que las
  pistas salen una vez y no vuelven.

### Oleada E: verificar y completar el cobro, que ya está en producción (dueño + S1/S5)

**Hecho [V]:** Paddle está en `production`, con token `live` y precios `plus`, `pro` y `certification`;
**sin** precios anuales ni de Creador. Existe la página `/checkout` (`frontend/src/App.tsx:252`).
**Hay que actualizar el ledger:** H.29 sigue diciendo «falta alta Paddle y dominio».

**Sin leer** (valores en Railway): `CERTIFICATION_PAYWALL`, `CREATOR_PLAN_REQUIRED`,
`FREE_DAILY_QUOTA_ENABLED` y `ANNUAL_PLAN_ENABLED`. Solo se conocen sus valores por defecto, todos
`False` [def] (`config.py:294`, `:266`, `:299`, `:357`). Que los precios anuales salgan `null` encaja con
`ANNUAL_PLAN_ENABLED` apagado, pero no lo prueba.

**Hay código de Stripe** (`backend/app/api/v1/endpoints/billing.py:67` checkout y `:90` webhook) [V],
pero el cobro es Paddle (H.29). No se construye nada nuevo sobre Stripe.

**Orden:**
1. **El dueño confirma** en Railway los cuatro flags y si ha habido compras reales (§5, n.º 3).
2. **A.3** (cursos de pago sin cobro) antes que nada más.
3. **Staging (D2)** para probar los cambios del cobro.
4. **Precios anuales** (40.9, H.35, **(D)**) y precio de Creador.
5. **Una compra y un reembolso reales**, verificados de punta a punta: webhook → `User.subscription_*`
   y concesión o revocación de la certificación.

**La oleada termina cuando** el punto 5 está comprobado y anotado.

### Oleada F: distribución (dueño + S6 + S1)

- **Beta:** cohorte de 30 personas (H.10).
- **Pitch (S6):** rehacerlo con las cifras de §0.3 y ADR-41/58 (y ADR-60 cuando exista).
- **Tiendas.**
  - Android: `@capacitor/android` y `frontend/android` existen [P].
  - **iOS: no hay `@capacitor/ios` ni carpeta `ios/`** [V].
  - Sign in with Apple no existe [V], y es obligatorio si hay OAuth (ADR-13; guía 4.8 de la App Store
    leída el 2026-10-04 [V]).
  - RevenueCat: hay webhook (`billing.py:149`) [V], pero no hay SDK en el cliente [P].
  - Bloqueado por H.2, H.3 y H.14.
- **La oleada termina cuando** D1/D7 estén medidos con usuarios reales.

### Oleada G: creador

- A.3 cerrado, payouts (H.25), moderación de cursos e instructores fundadores (H.40).
- **La oleada termina cuando** una venta real llega a payout.

### Oleada H: B2B

- Organizaciones, asientos y equipos, con su admin de empresa.
- Pilotos (H.39) y la página `/empresas` (NECESITO de S6).
- **La oleada termina cuando** un piloto con equipo usa el panel.

### Contenido, en paralelo (COORD)

- **Lo pendiente** lo da `catalog_coverage.py`: 4.118 el 2026-10-04, repartidas en
  2.610 + 468 + 1.040 (ver `PLAN_CONTENIDO.md` §1).
- **Orden de `PLAN_CONTENIDO.md` §5.1 y de la fila 37.10:** **MLA-C01** (práctica cumplida, faltan 127 reservadas) y **AI-901**
  (práctica cumplida, reservadas pendientes), las dos certificaciones de la cuña que siguen pendientes.
- **Web3 y la reorganización de los tracks:** decididas el 2026-10-05 (§6.1 y §6.2). Web3 va detrás de las certificaciones de la cuña.

---

## 5. Cola del dueño, ordenada por lo que desbloquea

| # | Qué | Desbloquea |
|---|---|---|
| 1 | Fusionar lo que esté LISTO, de uno en uno, y probar a mano: login → una respuesta → logout (CSRF, #131) | Todo |
| 2 | D1 (vaciar `REDIS_URL`) y D4 (pre-deploy) | Límites coherentes; despliegues más cortos |
| 3 | **Confirmar en Railway** `CERTIFICATION_PAYWALL`, `CREATOR_PLAN_REQUIRED`, `FREE_DAILY_QUOTA_ENABLED` y `ANNUAL_PLAN_ENABLED`, y decir si ha habido compras reales | Saber si hoy se cobra (oleada E) |
| 4 | D2 staging | Cambios del cobro sin riesgo |
| 5 | Precios anuales y de Creador en Paddle (H.35) | Oleada E completa |
| 6 | Beta de 30 personas (H.10) | Cualquier métrica real |
| 7 | Cuentas de Apple y Google (H.2, H.3) | Tiendas, Sign in with Apple, IAP |
| 8 | Revisión legal (H.20) | Textos legales finales |
| 9 | Payouts (H.25) e instructores (H.40) | Oleada G |
| 10 | Pilotos B2B (H.39) y página `/empresas` | Oleada H |
| 11 | Facturación de GitHub Actions (H.13) | CI en la nube |
| — | Decisiones pendientes: **B.4** (prior de BKT, S3); **C.3 del plan UI/UX** (XP único o separado, y renombrar `Module.level`; S3 recomienda separado y renombrar); **CORS para la app nativa** (sin número, prop.). D-a … D-f ya están decididas (§6) | — |

**H.12 (clave de Groq).** Decisión del dueño del 2026-10-04: **la clave se mantiene sin rotar y él
asume el riesgo**, y las ramas `railway/*` no se borran.
- El commit `ba37a0e` (`docs/STATUS.md`) está en la historia de `master`: `compare ba37a0e...master`
  da `behind_by = 0` [V]. Por eso borrar ramas no habría servido de nada.
- La única mitigación real es rotarla.

---

## 6. Los 4 puntos nuevos: decisiones del dueño (2026-10-05) y cómo se construyen

El dueño respondió D-a … D-f el 2026-10-05, en la sesión coordinadora, tras recibir la propuesta
detallada. Pasan a ADR-60 (prop.) como sus puntos 7 a 12; el texto va en el «Delta del ledger» del PR.
**El orden manda:** nada de esto empieza antes de las oleadas A y B, salvo lo que se indique.

| # | Decisión | Elegido | Consecuencia |
|---|---|---|---|
| D-a | Cómo reorganizar los 35 tracks | **Metadatos, sin tocar ningún ID** | No hace falta mapa de progreso ni migración de datos |
| D-b | Web3 | **3 tracks de habilidades**, no preparación de examen (no hay certificación Web3 de peso [P]) | Área Web3 con: Fundamentos de blockchain → Solidity/EVM (`track52`) → Solana (`track32`) |
| D-c | Solidity en el navegador | **Ejecución real desde el inicio** | El dueño aprueba **MPL-2.0 solo para la EVM en el navegador** (`@ethereumjs/vm`, usada sin modificar): excepción H.LIC a la lista de ADR-11. `solc-js` es MIT [V] |
| D-d | «Envíame un código» | **Sí**, como alternativa a la contraseña | Código de un solo uso por correo (Resend), con límite de envíos por dirección |
| D-e | Acceso | **Email primero, en una hoja desplegable**, con la enumeración mitigada | Respuesta genérica y límite de intentos |
| D-f | Google One Tap | **No**: ADR-13 sigue igual (redirección, sin SDK de terceros) | — |

### 6.1 Rutas y áreas (D-a). Va con la oleada B

1. **`content/curriculum/tracks.json`:** cada track gana `area` (enumerado de 10: Fundamentos,
   Ingeniería, IA, Datos, Seguridad, Web, Cloud, DevOps, Móvil, Web3), `level`
   (`fundamentos | intermedio | avanzado`), `prerequisites` (ids de track; recomiendan, no bloquean)
   y `area_order`.
   - Hoy un track solo tiene `id, name_es, name_en, order, icon, color, modules` [V].
   - Un test de contenido exige los cuatro campos y valores válidos, y se muta.
2. **Modelo `Track`:** columnas `area`, `level` y `area_order` (**migración**, en la cola).
   - `backend/app/services/content_loader.py` las copia.
   - `TrackRead` las expone.
3. **`content/curriculum/paths.json`** (nuevo): las «rutas profesionales» como secuencias de tracks
   existentes, con su test de que cada id existe. Primeras rutas, propuesta [O]:

   | Ruta | Secuencia |
   |---|---|
   | Cloud AWS | Python básico → Linux → Redes → CLF-C02 → SAA-C03 |
   | Cloud Azure | Linux → Redes → AZ-900 → Azure |
   | Datos | SQL → Python básico → DP-900 → Ingeniería de datos → Ciencia de datos |
   | IA | Python básico → intermedio → Fundamentos IA → AIF-C01 / AI-901 → Ingeniería IA → MLA-C01 |
   | Seguridad | Linux → Redes → Ciberseguridad → ISC2 CC → Security+ |
   | Python certificado | Python básico → PCEP → intermedio → PCAP → avanzado |
   | Desarrollo web | JS Frontend → Backend → Git → QA → Docker/K8s |
   | Web3 | Fundamentos de blockchain → Solidity/EVM → Solana |

4. **`frontend/src/pages/TracksScreen.tsx`:** hoy filtra `all | learn | cert` (`:27`) [V]. Pasa a mostrar
   secciones desplegables por área, con «solo certificaciones» como filtro encima.
5. **Onboarding (B.2):** ofrece una **ruta**, y `User.focus_path_id` sustituye a `focus_track_id` en la
   misma migración. El examen de nivel es del primer track de la ruta que no esté dominado.

### 6.2 Web3 (D-b, D-c). Contenido detrás de la cuña

**Fuentes reutilizables** (licencia leída del `LICENSE` en bruto el 2026-10-04 [V]):
- `ethereum/EIPs` (CC0);
- `OpenZeppelin/openzeppelin-contracts` (MIT);
- `solana-foundation/anchor` (Apache-2.0);
- `bitcoin-dot-org/developer.bitcoin.org` (MIT);
- `solana-developers/program-examples` (MIT);
- `ethereum/solc-js` (MIT);
- `solana-labs/solana-web3.js` y `anza-xyz/kit` (MIT);
- `ethers-io/ethers.js` (MIT).

**Solo se citan:** la documentación de Solidity y la de Solana (`solana-com`), que son GPL-3.0 [V].
La licencia del texto de ethereum.org está por confirmar.

**Tracks:**
1. **Fundamentos de blockchain** (id nuevo, el siguiente libre).
   - Temas: hashes, firmas, árboles de Merkle, UTXO frente a cuentas, consenso y gas.
   - Ejecutables en Pyodide con `hashlib`, sin dependencias nuevas.
2. **Solidity / EVM (`track52`)**, con ejecución real:
   - `solc-js` y `@ethereumjs/vm` en un Worker propio, **cargado de forma perezosa solo en este track**.
     `soljson` pesa unos 9,2 MB sin comprimir [P], y no entra en el bundle base;
   - tipo de pregunta ejecutable nuevo, con su solución de referencia en `exec_reference_solutions.json`
     (o el fichero equivalente) y su test;
   - un módulo de seguridad de contratos: reentrada, control de acceso, ERC-20 y ERC-721.
3. **Solana (`track32`)**:
   - JS con `@solana/web3.js` o `kit` en el Worker existente;
   - Rust y Anchor quedan como «escenario», como dice `CATALOGO_MAESTRO.md`.

**Antes del primer track:** corregir la fila de Web3 de `CATALOGO_MAESTRO.md`. Ya se hizo en la
enmienda del 2026-10-04.

Cada track pasa el piloto de 10 de ADR-59. **No se anuncia** en la web ni en el pitch hasta que exista.

### 6.3 Acceso: email primero, código, Google y Apple (D-d, D-e, D-f)

**Orden:**
1. **Base (A.4, oleada A):** PKCE S256, `nonce`, `state` en cookie HttpOnly, y un registro de
   proveedores en `backend/app/api/v1/endpoints/oauth.py`.
2. **Hoja de acceso** (frontend, S1), sustituye a `frontend/src/pages/AuthScreen.tsx` (361 líneas) [V]:
   - un solo «Entrar» que en móvil abre una hoja inferior y en escritorio un diálogo, accesible según
     el patrón de diálogo modal del W3C (foco dentro, Esc, el foco vuelve al botón, `aria-labelledby`);
   - **los pasos se despliegan dentro de la hoja:**
     1. email → «Continuar»;
     2. si la cuenta existe, contraseña o «envíame un código»;
     3. si no existe, crear la cuenta en el mismo panel;
     4. el 2FA en el mismo panel;
     5. los errores `oauth_error=…` también, y al terminar vuelve a `?next=`.
   - Debajo: Apple · Google · GitHub con la misma prominencia.
   - **Mitigación de la enumeración:** misma respuesta y mismo tiempo exista o no la cuenta, más un
     límite de intentos por IP y por email.
3. **Código por correo (backend):**
   - endpoints «pedir código» y «verificar código»;
   - código de un solo uso, guardado con hash y con caducidad corta;
   - límite de envíos por dirección y de intentos de verificación (tabla nueva → **migración**, en la
     cola);
   - plantilla en ES y EN, escapada como el resto de `email.py` (#140).
4. **Apple** (cuando exista H.2):
   - variables `APPLE_SERVICES_ID`, `APPLE_TEAM_ID`, `APPLE_KEY_ID` y `APPLE_PRIVATE_KEY`, que pone el
     dueño en Railway;
   - `client_secret` ES256 de vida corta con `python-jose`, que ya está en `requirements.txt` [V];
   - `POST /auth/oauth/apple/callback` (`form_post`) **exento en `backend/app/core/csrf.py` solo para
     esa ruta** (S5). Hoy `csrf.py` no tiene excepciones y bloquearía el POST de Apple [V];
   - verificación del `id_token`, identificación por `sub`, y el nombre solo la primera vez;
   - el dueño registra en Apple el dominio remitente de Resend para el correo de relevo.
5. **Móvil:** navegador del sistema más redirección HTTPS reclamada (RFC 8252). Cualquier plugin nativo
   MPL-2.0 necesita **otra** aprobación H.LIC: la de D-c solo cubre la EVM.

### 6.4 Lecciones corta y extensa

Ya está en la oleada C. El dueño la aprobó el 2026-10-04.

---

## 7. Trampas comprobadas (para no repetirlas)

- **Un valor por defecto de `config.py` no es el estado de producción.** Este mismo plan lo confundió
  con `PADDLE_ENVIRONMENT`. Hay que leer el endpoint público o pedir el valor al dueño, y marcarlo [def]
  si no se ha leído.
- **Un ID de ADR o de fila que no está en `master` no existe.** Se cita como «(prop.)».
- **`ci_local.sh` no corre `check_docs.py`**, y el pre-push solo lo corre si el push toca docs o
  contenido. Hay que ejecutarlo a mano antes del LISTO.
- **El esquema de `tracks.json` es `name_es/name_en/order/color/icon`**, nunca `title_*`: el cargador
  revienta con otra forma.
- **Una lección por skill y 150–300 palabras:** lo exigen los tests de contenido.
- **`selectedTrackId` solo vive en el `localStorage` del dispositivo**, y por defecto es `track01`.
- **El examen de nivel acepta cualquier track**, pero el onboarding solo lanza `track01`, y solo a quien
  no es principiante.
- **Los refresh opacos existen, no se usan y tienen un defecto** (no pasan `jwt_version`). El refresh
  real es un JWT con `jvs`.
- **La analítica es propia** (`analytics_events`); no hay PostHog en el navegador (ADR-50j).
- **El código de Stripe sigue en el repo**, pero el cobro es Paddle (H.29), que ya está en producción.
- **`REDIS_URL` vale por defecto `localhost`**, y en Railway no hay Redis [P].
- **No hay `@capacitor/ios` ni carpeta `ios/`.**
- **GitHub Actions no tiene runner** (H.13). Un rojo con `runner_id: 0` no es culpa del PR: se comenta
  una vez y no se relanza.
- **Los ficheros compartidos se proponen en el PR** («Delta del ledger» / «Fuera de alcance»), no en el #89.


## Anexo estratégico — catálogo integral de capacidades

La auditoría de alcance para D01–D15 se mantiene en `WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`. Este catálogo complementa el plan maestro; no sustituye las decisiones del Owner, el ledger ni los planes específicos. Cada capacidad se debe auditar antes de declararse gap, y se debe implementar solo dentro de una oleada y fila existentes cuando sea posible.


## Enmienda estratégica — expansión World-Class Whetzy (2026-11-30)

Por ADR-101, el Owner aprueba D01–D15, Whetzy Cognitive Engine, las expansiones de producto y las nueve dimensiones NEW_PROPOSED de assurance como alcance estratégico del roadmap. La aprobación se integra en las doce oleadas W0–W11; no crea oleadas ni series paralelas. El detalle normativo de alcance y límites está en [WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md](WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md). Los estados operativos siguen en AUTONOMOUS_STATE.md y las tareas/series existentes; no actualizar snapshots históricos ni inferir implementación por esta aprobación.


## Enmienda de ejecución — 2026-11-30 (ADR-101 / fast-track)

El alcance World-Class aprobado por ADR-101 se ejecuta sobre las doce oleadas existentes; no crea una segunda hoja de ruta ni sustituye el ledger. Para reducir tiempo sin bajar calidad, la secuencia operativa prioriza recuperar CI exact-SHA y resolver el aislamiento P0 del playground en paralelo, mientras se ejecutan auditorías read-only por lotes independientes. La implementación se integra mediante un único flujo de escritura/revisión y una matriz común de evidencia. Véase `docs/WHETZY_FAST_TRACK_EXECUTION_PLAN_2026-11-30.md`.

La aprobación del plan y la prioridad no equivalen a implementación, aceptación ni autorización de release. Se mantienen los invariantes de este documento: master bajo control del Owner, no duplicar IDs/series, no introducir servicios o dependencias sin ADR, y no tocar producción ni datos reales sin autorización específica. `docs/AUTONOMOUS_STATE.md` y `scripts/ledger.py` siguen siendo fuente de verdad del progreso.
