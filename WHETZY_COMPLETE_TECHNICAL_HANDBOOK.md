> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.


> **Aviso de vigencia — 2026-11-28:** este manual es un mapa de subsistemas y una fotografía técnica redactada el 2026-11-02. No es la fuente de verdad del estado actual, de las ramas, de la CI ni del release. Antes de actuar, usa `docs/README.md` como índice, `docs/AUTONOMOUS_STATE.md` para el progreso, `docs/DECISIONS.md` para ADR y el código/tests inspeccionados sobre un SHA. La cola #488 y los PR fuente se reconcilian en `docs/TRANSFORMATION_RECONCILIATION_2026-11-28.md` §31. Los recuentos y conclusiones de 2026-11-02 no se deben repetir como estado presente.

# WHETZY — Manual técnico completo

**Punto de entrada de la documentación integral.** Una IA que reciba solo estos documentos y el repositorio debe poder entender Whetzy y continuar sin repetir auditorías ni contradecir decisiones previas. Todo lo que sigue es específico de este repositorio (`Neopram/whetzy`); no es una guía genérica.

## 1. Qué es Whetzy (Verificado en `CLAUDE.md`, `docs/CATALOGO_MAESTRO.md`)

Plataforma de estudio adaptativo ES/EN para certificaciones y rutas técnicas: práctica con modelo de dominio (BKT + FSRS + Elo), colocación adaptativa, simulacros, certificados verificables, tutor IA, gamificación (rachas, misiones, ligas, duelos), economía de créditos y referidos, y un panel de administración (Command Center). Web (`whetzy.com`) y apps Capacitor (Android/iOS, aún no publicadas). Pagos web por Paddle (MoR). Catálogo vigente: ADR-54 (32 skills × 10 preguntas por ruta, certificaciones con práctica ≥ máx(300, 3 × examen)).

## 2. Mapa de documentos

| Necesito… | Documento |
|---|---|
| Visión técnica, diagramas, arranque, entornos | [`WHETZY_ARCHITECTURE.md`](WHETZY_ARCHITECTURE.md) |
| Backend: módulos, rutas, administración | [`WHETZY_BACKEND_MAP.md`](WHETZY_BACKEND_MAP.md) |
| Frontend: pantallas, estado, i18n, diseño | [`WHETZY_FRONTEND_MAP.md`](WHETZY_FRONTEND_MAP.md) |
| Tablas, ER, migraciones, deriva | [`WHETZY_DATABASE_AND_MIGRATIONS.md`](WHETZY_DATABASE_AND_MIGRATIONS.md) |
| Integraciones, webhooks, rutas | [`WHETZY_API_AND_INTEGRATIONS.md`](WHETZY_API_AND_INTEGRATIONS.md) |
| Seguridad: hallazgos, auth, privacidad | [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md) |
| Planes, pagos, créditos, tutor, cuenta | [`WHETZY_BUSINESS_LOGIC.md`](WHETZY_BUSINESS_LOGIC.md) |
| Motor adaptativo y certificación | [`WHETZY_ACADEMIC_ENGINE.md`](WHETZY_ACADEMIC_ENGINE.md) |
| Bucles de fondo, correo, push | [`WHETZY_AUTOMATIONS_AND_JOBS.md`](WHETZY_AUTOMATIONS_AND_JOBS.md) |
| Pruebas, puertas, CI | [`WHETZY_TESTING_AND_QUALITY.md`](WHETZY_TESTING_AND_QUALITY.md) |
| Despliegue y recuperación | [`WHETZY_DEPLOYMENT_AND_RECOVERY.md`](WHETZY_DEPLOYMENT_AND_RECOVERY.md) |
| Código muerto y duplicación | [`WHETZY_DUPLICATION_AND_DEAD_CODE.md`](WHETZY_DUPLICATION_AND_DEAD_CODE.md) |
| Riesgos abiertos | [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md) |
| Inventario consolidado y cuadro v2 (129 dimensiones evaluables) | [`WHETZY_SCORECARD.md`](WHETZY_SCORECARD.md) |
| Diagnóstico técnico y operativo, evolución y prioridades | [`WHETZY_EXECUTIVE_DIAGNOSIS.md`](WHETZY_EXECUTIVE_DIAGNOSIS.md) |
| Registro de discrepancias históricas | [`WHETZY_HISTORICAL_DISCREPANCIES.md`](WHETZY_HISTORICAL_DISCREPANCIES.md) |
| Marco de evidencia (referencia del método; sin implementación) | [`WHETZY_ASSURANCE_FRAMEWORK.md`](WHETZY_ASSURANCE_FRAMEWORK.md) |
| Análisis de las dimensiones 121–160 (incorporado al cuadro v2) | [`WHETZY_ASSURANCE_DIMENSIONS_121_160.md`](WHETZY_ASSURANCE_DIMENSIONS_121_160.md) |
| Sesiones, ramas y PR | [`WHETZY_SESSION_AND_BRANCH_INVENTORY.md`](WHETZY_SESSION_AND_BRANCH_INVENTORY.md) |
| ADR y pendiente | [`WHETZY_DECISIONS_AND_PENDING_WORK.md`](WHETZY_DECISIONS_AND_PENDING_WORK.md) |
| Orden de integración en GitHub | [`WHETZY_GITHUB_DEPLOYMENT_ORDER.md`](WHETZY_GITHUB_DEPLOYMENT_ORDER.md) |
| Qué hacer ahora | [`WHETZY_NEXT_AI_HANDOFF.md`](WHETZY_NEXT_AI_HANDOFF.md) |

Documentos vivos preexistentes (no sustituidos, se enlazan): [`README.md`](README.md), [`docs/README.md`](docs/README.md) (índice), [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/RUNBOOK.md`](docs/RUNBOOK.md), [`docs/DECISIONS.md`](docs/DECISIONS.md), [`docs/AUTONOMOUS_STATE.md`](docs/AUTONOMOUS_STATE.md) (ledger; acceder con `python scripts/ledger.py`), [`docs/CATALOGO_MAESTRO.md`](docs/CATALOGO_MAESTRO.md), [`docs/PROTOCOLO_VERIFICACION.md`](docs/PROTOCOLO_VERIFICACION.md), [`docs/COMMAND_CENTER.md`](docs/COMMAND_CENTER.md), [`docs/API.md`](docs/API.md), [`docs/SESIONES.md`](docs/SESIONES.md), [`docs/CONECTORES.md`](docs/CONECTORES.md), [`docs/PLAN_CONTENIDO.md`](docs/PLAN_CONTENIDO.md), [`docs/STATUS.md`](docs/STATUS.md) (histórico, no se reescribe), [`CLAUDE.md`](CLAUDE.md).

## 3. Cómo se verificó esta documentación

- **Etiquetas:** *Verificado* (observado en esta misión), *Parcialmente verificado*, *No verificado*, *Obsoleto*, *Contradictorio*. Las tablas de hallazgos incluyen la columna de etiqueta.
- **Método:** (1) scripts que importan la aplicación y la base de metadatos (rutas, tablas, ER, migraciones, ADR, cola de bloqueos, ramas); (2) siete agentes de lectura (Haiku 5.5, solo lectura) por subsistema, con citas `fichero:línea`; (3) **mi contraste directo** de las afirmaciones críticas (refresh sin revocar, 2FA sin `jwt_version`, `static_key_matches`, `AUTH_RATE_LIMIT`, montaje de CSRF, `set_user_id`, TOTP sin comparar `last_used`, service worker sin `push`, `utcnow`, ficheros `backup.sql`, falsos positivos de código muerto), una `GET` a `/metrics` y otra a `/oauth/providers`, y la lista de ejecuciones de CI; (4) lectura del estado de PR y sesiones por API.
- **Lo que no se hizo:** no se ejecutó la suite de `master`; no se leyeron variables de Railway/Cloudflare ni `.env`; no hubo pruebas dinámicas contra producción más allá de las dos lecturas indicadas; las transcripciones de otras sesiones no son accesibles.

## 4. Estado al 2026-11-02 en una tabla

| Pregunta | Respuesta | Etiqueta |
|---|---|---|
| ¿Qué hay en producción? | `master` = `7b145b8f` (el despliegue es automático desde `master`) | Verificado (rama); lo desplegado, no verificado |
| ¿Cuántas migraciones y cabezas? | 76 lineales, una cabeza `20261101_llm_calls` | Verificado |
| ¿Qué está abierto? | 4 PR en borrador (#407–#410) → se cierran sin fusionar en esta misión; 4 ramas más sin PR; trabajo detallado en el orden de integración | Verificado |
| ¿Funciona el CI de GitHub? | No: los 25 runs más recientes fallan en segundos | Verificado (resultado) |
| ¿Hay ventas reales? | Paddle es el único raíl vivo; paywall de certificación y pool reservado, apagados por flag | Verificado (código) / No verificado (producción) |
| ¿Mayores riesgos? | CI sin verificación, `ENVIRONMENT` sin fijar, `X-Admin-Key` en claro, backups no verificados, carreras de pagos | Ver [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md) |

## 4 bis. Lectura honesta del estado

De las 120 dimensiones originales, 7 tienen una verificación registrada (2 fallan) y 1 una observación en producción; el resto es `unknown`. No hay media global y los porcentajes históricos son opinión. Detalle: [`WHETZY_EXECUTIVE_DIAGNOSIS.md`](WHETZY_EXECUTIVE_DIAGNOSIS.md).

## 5. Glosario del dominio

| Término | Significado en el código |
|---|---|
| Track / ruta | `tracks`: curso o certificación (`is_certification`) con módulos y skills |
| Skill | Unidad evaluable; 10 preguntas por skill en el catálogo vigente (ADR-54) |
| `pool` | `practica` o `simulacro` (reservado); el tutor no explica preguntas de `simulacro` |
| BKT / FSRS / Elo | P(dominio) por skill / repaso espaciado / dificultad del ítem |
| Evidencia | Cota por fuente de la maestría (`evidence_policy`), mínimo 7 respuestas |
| Simulacro | Examen cronometrado de certificación (`mock_exam_attempts`) |
| Test-out | Examen de módulo que adelanta dominio sin emitir certificado |
| Tier | `free` 0, `plus` 1 (Pro), `pro` 2 (Pro Max), `creator` 3 |
| Crédito | 1 crédito = 0,01 USD; lotes FIFO con caducidad (`credit_ledger`) |
| Ledger | `docs/AUTONOMOUS_STATE.md`: fuente de verdad del progreso (no confundir con `credit_ledger`) |
| Nivel 1 / Nivel 2 | Puerta local de push (bloquea) / puerta completa al fondo |
| §7 | Verificación adversaria de otro agente antes de marcar DONE |
| DONE / IMPLEMENTED / TESTED / MERGED / VERIFIED IN PRODUCTION | Estados que no deben confundirse |

## 6. Convenciones imprescindibles (de `CLAUDE.md`)

Rama + PR por oleada; `master` solo por el dueño (ADR-45). Nunca `--no-verify`. Contenido y UI en ES y EN nativos; documentación en español. `tracks.json` usa `name_es/name_en/order/color/icon`. Alembic: nunca `create_all`. Fuentes de contenido solo gratuitas y legales (ADR-11); CC BY-SA no se reutiliza. Tests con el código; una guarda se muta y se ve en rojo antes de fiarse. Correr un subconjunto no es correr la suite.

## 7. Dónde empezar según el rol

- **Seguridad:** [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md) → [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md).
- **Backend:** [`WHETZY_BACKEND_MAP.md`](WHETZY_BACKEND_MAP.md) → motor y negocio.
- **Frontend:** [`WHETZY_FRONTEND_MAP.md`](WHETZY_FRONTEND_MAP.md) y `docs/design/neon/README.md`.
- **Producto/negocio:** [`WHETZY_BUSINESS_LOGIC.md`](WHETZY_BUSINESS_LOGIC.md) y `docs/CATALOGO_MAESTRO.md`.
- **Operaciones:** [`WHETZY_DEPLOYMENT_AND_RECOVERY.md`](WHETZY_DEPLOYMENT_AND_RECOVERY.md) y `docs/RUNBOOK.md`.
