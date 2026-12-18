# Actualización del plan maestro — 2026-11-28

> **Estado de esta actualización:** documental, sobre rama revisable. No modifica código, datos, despliegues ni autoriza fusiones.
>
> **Alcance:** este archivo sigue siendo el índice de implementación de la serie 55 (Whetzy 2036); no sustituye el ledger autónomo ni representa por sí solo todo el roadmap histórico de Whetzy.

## Dirección de producto que permanece vigente

Whetzy continúa siendo una plataforma bilingüe de aprendizaje y preparación técnica basada en evidencia, no un LMS genérico ni una promesa de aprobar certificaciones. La transformación debe evolucionar el producto existente sin reescritura ni servicios nuevos por defecto.

- **Free:** motor adaptativo completo, práctica, simulacros, examen final y certificado; no degradar artificialmente el motor ni limitar el certificado a una sola emisión.
- **Pro Max:** tutor ilimitado. No redefinir el plan como acceso a “reportes avanzados” o “certificaciones completas”.
- **Evidencia:** preparación/readiness y dominio medido; nunca garantizar aprobación.
- **Ejecución:** Python, SQL y JavaScript se ejecutan en el navegador/sandbox correspondiente; no añadir ejecución arbitraria en servidor.
- **Contenido:** fuentes gratuitas y licencias permitidas, procedencia verificable, ES/EN coherentes y revisión de calidad.
- **Arquitectura:** conservar PostgreSQL y la arquitectura existente; cualquier migración/servicio nuevo requiere necesidad demostrada, análisis de impacto y aprobación correspondiente.
- **Comercial:** no presentar claims de popularidad, tracción, usuarios, retención o superioridad sin evidencia real y fechada.

El roadmap integral de experiencia, pedagogía, contenido, Whetzy Atlas, playground, negocio, confianza, accesibilidad y crecimiento está especificado en **docs/WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md**. Ese documento amplía la dirección de producto, pero **no sustituye la serie 55 ni el ledger**: los estados, IDs, dependencias y evidencias operativas siguen exclusivamente en **docs/AUTONOMOUS_STATE.md**. El mapa de 12 oleadas es una secuencia estratégica, no una declaración de que esas oleadas estén implementadas.

## Restricción de infraestructura vigente — ADR-61 D1

No introducir Redis como requisito, no aprovisionarlo en Railway y no cambiar `REDIS_URL` sin una nueva decisión explícita del Owner. ADR-61 D1 mantiene esa variable vacía; ADR-19 prioriza arquitectura preparada y coste mínimo.

La rama limpia de esta transformación utiliza **PostgreSQL existente** para compartir anti-replay HMAC y la cuota diaria LLM entre workers. No cambia el rate limiter HTTP ni crea un nuevo servicio gestionado; el rate limiter queda para una auditoría separada. Si PostgreSQL no responde, los controles de producción fallan cerrados. No se debe aceptar W1 sin migración real, concurrencia multi-pool, CI ejecutable y smoke de dos workers.

El mapa transversal de W0–W7, los PRs reconciliados y los criterios pendientes están en `docs/TRANSFORMATION_RECONCILIATION_2026-11-28.md`. Ese informe fechado no sustituye al ledger.

## Estado de referencia y fuente de verdad

El plan maestro no sustituye a `docs/AUTONOMOUS_STATE.md`: el ledger mantiene estados, dependencias, prioridades y evidencia por ítem. Las decisiones permanecen en `docs/DECISIONS.md`; el historial archivado no se trata como instrucción vigente.

En la copia de `master` inspeccionada para esta actualización, la cabecera del ledger presenta la serie 55 con **0/17 DONE** y 17 ítems abiertos. Este dato es un snapshot documental, no una medición independiente de todos los diffs ni una afirmación de que no exista trabajo parcial. Antes de iniciar cada bloque hay que reconciliar ledger, código, PRs y evidencia en el SHA concreto.

La serie 55 se mantiene organizada en cuatro capacidades:
- **A · Integrity (55.1–55.4):** cuentas, auditoría, métricas limpias y pagos coherentes.
- **B · Operations (55.5–55.10):** Metric Registry, panel, trazabilidad, alertas, tutor y economía.
- **C · Intelligence (55.11–55.16):** semántica, competencias, calidad, evidencia y Content Studio.
- **D · Future readiness (55.17):** contratos para credenciales, organizaciones y API; no implica construir esos productos.

## Secuencia de trabajo vigente

1. Leer el ledger y las decisiones aplicables en el SHA actual; comprobar dependencias, HUMAN-BLOCKED y autorizaciones.
2. Trabajar un bloque por vez, en una rama propia desde el master vigente, con PR revisable.
3. Antes de editar, inspeccionar código, migraciones, contratos, callers y pruebas relacionados; definir el test que falla antes.
4. Implementar el alcance mínimo que resuelve el problema, sin ampliar arquitectura por anticipado.
5. Ejecutar las pruebas disponibles y registrar comandos, SHA, resultados y límites de ejecución. No convertir una prueba escrita o un workflow sin runner en prueba pasada.
6. Obtener revisión independiente cuando el criterio del bloque lo exija.
7. Actualizar ledger, changelog, documentación y criterios únicamente con evidencia del resultado real.
8. Informar al Owner antes de comenzar el siguiente bloque. Solo el Owner fusiona `master`.

Los párrafos de “órdenes de cierre”, reparto de modelos y orden de fusión fechados **2026-11-01** que aparecen más abajo se conservan como registro histórico de aquella sesión. No son órdenes operativas para el 2026-11-28; PRs, ramas, hashes y estado de CI deben volver a consultarse antes de actuar.

## Relación con WI

WI es una institución separada y un multiplicador interno de investigación/operaciones, no una dependencia de runtime de Whetzy. El contrato de integración se define en el repositorio de WI. La conexión comienza read-only, con datos agregados y privacidad por diseño. Ningún agente recibe credenciales de Owner, datos personales de alumnos, secretos de producción ni permisos de despliegue por defecto. Los cambios en Whetzy siguen el proceso de PR, pruebas, revisión y aprobación del Owner.

La finalización de la serie 55 no equivale automáticamente al lanzamiento público, validación con usuarios, certificación del motor ni alineación total con WI. Esas metas requieren sus propios gates y evidencia.

---

# Plan maestro de implementación — Whetzy 2036 (serie 55)

> **Índice, no segunda fuente de verdad.** El estado, el criterio y la evidencia de cada bloque viven en el
> ledger: `python scripts/ledger.py series 54` (ADR-40). Las decisiones, en `docs/DECISIONS.md`. Aquí solo
> están el orden, las dependencias y la definición de DONE. Aprobado por el dueño el 2026-10-31 (plan y orden,
> no una implementación automática de los 17 bloques).

## Dirección
Whetzy evoluciona sobre lo que ya existe hacia una infraestructura de confianza para medir competencias
tecnológicas. Sin reescritura, sin servicios nuevos, PostgreSQL y la arquitectura actual. Primero integridad,
después operaciones y métricas, luego inteligencia y, al final, preparación para capacidades futuras. Se
organiza en cuatro capacidades, que ordenan el trabajo y no se construyen a la vez:

| Capacidad | Bloques | Para qué |
|---|---|---|
| **A · Integrity** | 55.1 a 55.4 | cuentas, auditoría, métricas sin contaminar y pagos coherentes |
| **B · Operations** | 55.5 a 55.10 | registro de métricas, panel, trazabilidad, alertas, tutor y economía |
| **C · Intelligence** | 55.11 a 55.16 | semántica de datos, competencias, calidad, evidencia, Content Studio |
| **D · Future readiness** | 55.17 | contratos escritos de credenciales, organizaciones y API |

## Dependencias que no se saltan
- 55.3 → 55.5 → 55.6: ninguna cifra administrativa con fórmulas distintas ni con cuentas internas dentro; el
  panel primero **lee del registro** y solo después se reorganiza.
- 55.2 antes de añadir cualquier acción administrativa nueva.
- 55.5 → 55.7 → 55.11 → 55.12 → 55.14: Evidence Profile no se construye sobre campos de significado dudoso.
- 55.9 → 55.10 → 55.15: sin coste medido no hay economía por usuario; sin cohorte (H.10) no hay lectura de
  aprendizaje y nunca causalidad.
- 55.16: la tabla de revisiones antes de permitir ninguna edición; una evaluación histórica conserva su versión.
- 55.17 solo después de 55.13 y 55.14; ninguna credencial nueva sin metodología validada.

## DONE (los criterios aplican cuando corresponden)
1. El problema original está resuelto, con una prueba que falló antes y pasa después.
2. Está conectado de extremo a extremo.
3. Los permisos se comprueban en el backend.
4. **Si hay una mutación administrativa**, deja auditoría.
5. **Si hay una cifra administrativa**, tiene definición y fuente en el Metric Registry (55.5).
6. Una migración solo existe si hace falta; es reversible y su relleno está justificado.
7. Suite entera, no solo el subconjunto.
8. La documentación refleja lo implementado.
9. Evidencia reproducible en el PR.
10. Revisión independiente (§7) de **otro agente** antes de escribir DONE.

Un cambio interno de metodología no se convierte en acción administrativa para cumplir el 4. No se introduce
complejidad ni migraciones sin necesidad demostrada.

## Orden de ejecución
Compactar el ledger → abrir la serie 55 → este índice → comparar el borrador de 55.1 con su alcance y resolver
su migración con un recuento de solo lectura → completar 55.1 → 55.2, 55.3, 55.4 y 55.5, **un bloque por vez**,
con informe antes del siguiente.

## Sin autorización todavía
- 55.3: no se inventa la regla de cuenta interna; primero alternativas e impacto.
- 55.8: ni Sentry en frontend ni otro tercero hasta resolver `check-no-third-party`.
- 55.16: bloqueado por ADR-70 #5 y la prueba G1 (ADR-90 a 92).
- 55.10: ni pagos ni reconciliación productiva mientras H.29 siga cerrado.
- 55.13 y 55.15: ninguna calibración ni causalidad como resultado demostrado sin los datos.

## Fuera de alcance
Microservicios, data warehouse, multi-tenancy completo, API comercial, white label, asistente IA administrativo
autónomo, marketplace, emisión ampliada de credenciales y LMS empresarial. Solo se documentan contratos (55.17).

## Reglas que no cambian
Nunca `master` ni `--no-verify`; un bloque, una rama y un PR; solo el dueño fusiona; sin avanzar sin informe;
no declarar ejecutado lo solo inspeccionado; no inventar datos históricos, métricas ni resultados.

## Órdenes de cierre y orden de fusión (2026-11-01)

El dueño delegó el cierre en la sesión coordinadora. Estas órdenes no autorizan fusionar: `master` es solo del
dueño (ADR-45). Los GitHub Actions no asignan runner desde ~17:03 UTC (H.66, `runner_id: 0`): **la única evidencia
es la puerta local** (nivel 1 y nivel 2, uno cada vez). No se vuelve a lanzar un run para «ver si ahora sí».

### Reparto de modelos (ADR-52/59)
- **Haiku 4.5:** leer salidas de nivel 2, inventariar diffs, listar conflictos, contar filas. Nada que se escriba para el alumno.
- **Sonnet 5:** autoría, revisión adversaria (§7), corrector, resolución de conflictos de código. El §7 lo hace un agente distinto del que escribió.
- **Nunca** Fable ni Opus 4.x. Ningún identificador de modelo en commits, PR ni código.

### Órdenes por sesión
1. **whetzy-3a (coordinadora):** abrir el PR de `docs/API.md` (rama `-api-md`); repetir el nivel 2 de #375 en `54ae25e6`;
   tras #366 en master, fusionar master en #397 y resolver `content.py`; tras #375, actualizar #377 (CHANGELOG, STATUS,
   ledger); rehacer #382 (ADR ≥ 96) y #385 cuando entre #394; filas 55.x de huecos solo cuando el dueño cierre C-01.
2. **funny-clarke (#366):** mantener la rama al día con master; test del bloqueo consultivo de la purga (B6, sin probar);
   repetir el nivel 2 y separar por nombre los 4 fallos de master; dejar escritas las decisiones del dueño (§3 del plan).
3. **Panel (#398, 54.1):** nivel 2 sobre la cabeza actual; ejecutar la migración contra un Postgres desechable
   (subida, bajada, subida); tras #366, re-apuntar `down_revision`, 75 → 76 y las tres líneas HEAD. `llm_prices.json` sigue
   vacío hasta tener precio con fuente y fecha. 54.2 no empieza hasta fusionar 54.1 y haber datos.
4. **dreamy-faraday (#394 y serie 53):** nivel 2 local de #394 (el e2e con backend es la única prueba de que el CLS
   desaparece); numerar sus ADR desde el 96; no tocar UI de otras sesiones.
5. **Duelos (#365):** fusionar master (va ~160 commits atrás), nivel 2 en la cabeza actual y marcar listo si sale verde;
   la carrera de `get_or_create_current_entry` (500 en `/league/current`) va en un PR aparte.
6. **Haiku Plan C (contenido):** opción B (Sonnet revisando todo lo escrito), porque ADR-52/59 exige revisión
   adversaria completa de Sonnet 5 y los pilotos de Haiku ya superaron el umbral de 3 `blocker`/`major` [Likely: no he
   leído su informe]. Si el dueño prefiere A o C, manda el dueño.
7. **Proximidad a lanzamiento:** publicar en #89 su estado y sus PRs; esta sesión no tiene datos suyos.
8. **#183 (marketplace, S1):** 763 commits atrás y sesión archivada; propuesta: cerrarlo y rehacerlo desde master si
   sigue haciendo falta. Lo decide el dueño.

### Orden de fusión propuesto
Medido el 2026-11-01 con `git merge-tree` simulando cada fusión sobre `master` `202f9293` (sin CI de GitHub):

| # | PR | Por qué ahora | Tras fusionar, quién actualiza |
|---|---|---|---|
| 1 | #392 payouts | Solo `backend/`; nivel 2 verde, 3 §7 CONFIRMADA; sin conflicto con nada | — |
| 2 | #366 ciclo de vida de cuenta | Fija la cabeza de Alembic. Sin conflicto con master. **Antes: decisiones C-03 y las del §3 del plan.** Nivel 2 rojo solo por 4 fallos que ya están en master | #398, #397, #375 |
| 3 | #394, #365 | Sin conflicto con #366 ni #392 | — |
| 4 | #390 docs serie 55 | Sin conflicto; antes de que otros toquen el ledger | #375, #377 |
| 5 | #375 PCEP | Conflicto solo en `AUTONOMOUS_STATE.md` (cifras); lo resuelve la coordinadora | #377 |
| 6 | #398 (54.1) | Tras #366: choca en `CLAUDE.md`, `AUTONOMOUS_STATE.md` y `RUNBOOK.md` (las tres líneas HEAD) | Panel |
| 7 | #397 auditoría | Tras #366: conflicto en `content.py` | coordinadora |
| 8 | #377 AZ-900 | Tras #375: conflicto en ledger, CHANGELOG y STATUS | coordinadora |

No fusionar aún: #382 y #385 (rehacer tras #394), #183 (propuesta de cierre). El conflicto en un PR lo resuelve la
sesión dueña con un merge de `master` (nunca reescribir historia); no se fusiona nada con un conflicto abierto.

---

## Extensión de arquitectura — Whetzy Cognitive Engine (2026-11-29)

La evolución cognitiva longitudinal se especifica en [WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md](WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md). Es una ampliación de la dirección técnica, no una sustitución de la serie 55 ni del ledger.

- La serie 55 conserva sus IDs, dependencias y gates.
- WCE coordina conocimiento, memoria, psicometría, Skill Graph, decisión adaptativa, experimentación y explicabilidad.
- Los algoritmos actuales son baseline y se conservan.
- C0 (auditoría de solo lectura) precede a cualquier diseño de migración o implementación.
- Shadow mode y comparación reproducible preceden a cualquier promoción.
- No se declara superioridad, causalidad ni innovación patentable sin investigación y evidencia.
- No se crean IDs de ledger en este addendum. La reconciliación de C0 con series 32, 51, 55 y Evidence determinará si hacen falta filas nuevas o si el alcance ya está representado.

La aceptación final de WCE requiere calibración, retención diferida, transferencia, autonomía, análisis ES/EN, privacidad, rendimiento, fallback y revisión independiente, además de aprobación del Owner.

## Gate previo a la evaluación WCE — integridad de medición (2026-11-29)

C0 detectó que offline_eval.bkt_prediction usa BKTModel() con defaults, sin cargar SkillBKTParams por skill ni aplicar el guessing efectivo de cada ítem. Academic Intelligence consume ese evaluador. También se confirmó que la calibración JMLE de IRT es offline y que placement deriva dificultad desde Elo, con discrimination/guessing por defecto en Question.

**Orden obligatorio:** antes de comparar WCE en shadow mode o afirmar mejoras, crear y validar una tarea de integridad del baseline que:
1. capture la predicción BKT efectiva por respuesta y la versión/procedencia de parámetros;
2. preserve métricas históricas aproximadas sin reetiquetarlas como exactas;
3. añada pruebas de equivalencia entre serving y offline evaluation;
4. valide la fuente real de parámetros IRT y separe priors de calibración empírica;
5. publique límites y suficiencia de muestra en Academic Intelligence.

Además, el modelo actual Track→Module→Skill no tiene relaciones explícitas skill-to-skill; el desbloqueo es secuencial por media BKT. El Skill Graph de WCE será una capacidad nueva, no una capa que ya exista.

No se crea un ID nuevo del ledger en este addendum. Reconciliar con las series 32, 51, 55 y Evidence antes de registrar trabajo, evitando duplicación.

## Requisito transversal WCE — ciclo de vida de datos

Antes de crear cualquier tabla/evento cognitivo, integrar su clasificación en exportación RGPD y purga de cuenta. Las nuevas tablas deben aparecer explícitamente en EXPORTED/EXCLUDED de data_export.py y en _OWNED_TABLES/_HANDLED_IN_PURGE/_DETACHED_TABLES/_KEPT_TABLES de account_deletion.py, con tests de cobertura y aislamiento por usuario. Retención y borrado forman parte del contrato de datos, no son trabajo de limpieza posterior.

## Requisito WCE — señales de autonomía y asistencia

Antes de estimar autonomía/transferencia, diseñar eventos mínimos que enlacen pregunta/sesión, tutor/pistas y respuesta. El endpoint de tutor actual no recibe session_id/response_id y Response no almacena help_level/hint_count/solution_revealed; el tiempo de respuesta es client-reported. No inferir independencia a partir de ausencia de una fila de tutor ni castigar al alumno por solicitar ayuda. La instrumentación debe incluir privacidad, exportación, borrado, retención y tests de aislamiento.

## Mapeo de WCE al ledger — sin duplicar series (2026-11-29)

Las fases C0–C10 se ejecutarán sobre las filas existentes, no mediante IDs paralelos:
- C0/C1: 55.7, 55.11, 55.12, 55.13, 55.14; además 14.10, 32.2, 32.5, 32.6 y 51.4.
- C2: 55.11 y 55.14.
- C3: 32.5, 32.6 y 51.4.
- C4: 14.10 y 55.13.
- C5: 55.12.
- C6: 51.4 y 55.11.
- C7: 32.2 y 55.15.
- C8: 55.14 y 55.17.
- C9: 55.7, 55.13 y 55.15.
- C10: 55.13, 55.14, 55.17 y release gates.

Estados al consultar el ledger el 2026-11-29: 55.11 TODO; 55.12 TODO; 55.13 PARCIAL, calibración bloqueada por H.10; 55.14 TODO; 55.15 BLOCKED por H.10; 14.10 BLOCKED por datos; 32.2 BLOCKED por H.10; 32.5 PARCIAL; 32.6 TODO; 51.4 DOING. No cambiar estados por la creación de esta arquitectura. AUTONOMOUS_STATE.md sigue siendo la única fuente de estados.



## Catálogo integral de capacidades transversales — 2026-11-29

Se incorpora `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` como referencia de alcance para quince dominios D01–D15: Cognitive Digital Twin; curriculum intelligence; simulador profesional; escenarios reales; Evidence Passport; investigación científica del aprendizaje; aprendizaje social; career/workforce intelligence; gobernanza de IA; interoperabilidad global; unit economics; resiliencia; antiabuso; accesibilidad; e inteligencia de producto.

Este catálogo no crea una serie adicional ni altera las doce oleadas. El mapa de dominios se distribuye sobre las oleadas existentes y debe reconciliarse con las series y dependencias ya presentes. Antes de abrir tareas o migraciones, se debe identificar el módulo/código existente, el contrato, el consumidor, la prueba y la fila de ledger aplicable. Si ya está resuelto, se conserva; si está parcial, se completa; si no es viable o no aporta valor, se difiere o descarta con decisión registrada.

**Prioridad de ejecución:** primero integridad de datos, baseline, seguridad, privacidad, contenido y CI ejecutable; después WCE y evidencia de competencias; luego simulación profesional y capacidades de expansión. El ledger `AUTONOMOUS_STATE.md` sigue siendo la única fuente de estados. El catálogo no cambia Free/Pro Max, precios, producción ni autoriza despliegues.


## Integración de la orden de calidad y límite Whetzy–WI — 2026-11-29

La orden World-Class se aplica como criterio de aceptación sobre las doce oleadas existentes y el backlog vigente; no sustituye el plan aprobado ni crea oleadas duplicadas. Consultar FINAL_EXECUTION_PROTOCOL.md, PRODUCT_INVARIANTS.md, UX_ACCEPTANCE_GATES.md y TECHNICAL_DEBT_REGISTER_2026-11-29.md.

El boundary contractual se mantiene: WI es institución separada de investigación/orquestación; Whetzy no importa código de WI ni depende de su runtime, base o disponibilidad. Cualquier integración comienza read-only, agregada y aprobada; cada repo conserva sus propias PR, CI, secretos, despliegue, backups y aceptación. No hay fusión cruzada automática.

La estabilidad del cliente API se asigna a la tarea existente 42.3 (PARCIAL), sin abrir una serie duplicada. No se cambia la regla comercial ni el orden de las series 55/12 oleadas. El ledger y los ADR siguen siendo las fuentes únicas de estado y decisiones.


## Aprobación de alcance World-Class y reconciliación con las oleadas — 2026-11-30

ADR-101 aprueba como dirección estratégica de Whetzy los quince dominios D01–D15, WCE (siete motores y fases C0–C10), las expansiones de producto y las nueve dimensiones NEW_PROPOSED de assurance. El registro completo, límites y crosswalk de W0–W11 están en [WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md](WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md).

**Ejecución:** no crear series paralelas. Reconciliar cada capacidad contra las series y contratos existentes, empezando por P0 de integridad, privacidad, seguridad, CI, contenido y operación; después WCE en modo offline/sombra; luego simuladores, tutor y evidencia; finalmente comunidad, carrera, BI, interoperabilidad y growth. Los IDs y estados del ledger no cambian por esta aprobación. Cualquier nueva fila requiere demostrar que no existe una equivalente y pasar por el mecanismo canónico.

La aprobación no autoriza nuevas dependencias, proveedores, bases de datos, migraciones, cambios comerciales, ejecución remota de código, datos nuevos de alumnos, producción, merge o deploy. Mantener Free/Pro Max, PostgreSQL, runtime browser-side y las restricciones de producto existentes hasta ADR específica.


## Programa de desbloqueo y ejecución acelerada — 2026-11-30

Se adopta `docs/WHETZY_FAST_TRACK_EXECUTION_PLAN_2026-11-30.md` como secuencia operativa recomendada para convertir el alcance ADR-101 en trabajo verificable. La decisión central es recuperar primero CI exact-SHA y remediar en paralelo el aislamiento P0 del playground; en paralelo pueden correr auditorías read-only independientes por dominios. La escritura e integración permanecen serializadas por un integrador para evitar conflictos y duplicaciones.

La matriz de evidencia debe enlazar ADR/ID → código → modelo/API/migración → consumidor → prueba → ejecución → SHA → resultado → gap → fila de ledger. No crear series paralelas: reutilizar las filas existentes y solicitar nuevas solo cuando la auditoría demuestre que no hay equivalente. Las pruebas focales aceleran la iteración; la aceptación de release sigue exigiendo la matriz completa según riesgo.

Corte observado: PR #489 HEAD `927061ee9188386f95dcc417d3512b5605270c51`; run exact-SHA `46477449588` QUEUED sin steps/conclusión al consultar. No se trasladan resultados de SHAs anteriores. Estados W0–W11 y release se detallan en `docs/WAVE_STATUS_UPDATE_2026-11-30.md` y `docs/RELEASE_READINESS_2026-11-30.md`. El ledger permanece como única autoridad para tareas numeradas. No se autoriza merge, deploy, producción ni cambios comerciales.


## Ejecución granular por tandas — 2026-11-30

El programa pasa a 8 macro-oleadas / 32 tandas pequeñas, ordenadas de menor a mayor complejidad y riesgo. Se conserva W0–W11 y el ledger canónico; no se crea una segunda serie de tareas. El detalle de objetivos, aceptación, paralelización, estados y registro de sesiones vive en `docs/WHETZY_EXECUTION_BATCHES_2026-11-30.md`. T01 está IN_PROGRESS y T02–T32 NOT_STARTED al corte inicial. Cada sesión debe actualizar el log con SHA, archivos, comandos, evidencia, hallazgos y siguiente tanda.
