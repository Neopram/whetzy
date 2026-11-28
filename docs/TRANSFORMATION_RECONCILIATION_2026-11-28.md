# Reconciliación de transformación de Whetzy — 2026-11-28

> **Tipo:** auditoría documental y de estructura del repositorio.  
> **Corte principal:** `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.  
> **Comparación:** `integration/all-prs` = `55a78b3ce163e67c3d8855b9acb693a670f8aaed`.  
> **Estado:** lectura de GitHub y revisión estática. No se ejecutó código, no se cambió la base de datos, no se ejecutaron pruebas locales ni se consultó el estado interno de Railway/Cloudflare. Este documento no certifica producción ni autoriza fusiones.

## 1. Jerarquía documental vigente

La documentación de Whetzy debe leerse con esta autoridad:

1. `docs/AUTONOMOUS_STATE.md`: fuente de estado, dependencias, bloqueos y evidencia de las tareas.
2. `docs/DECISIONS.md`: decisiones del Owner (ADR); las auditorías no pueden reinterpretarlas.
3. `docs/IMPLEMENTATION_MASTER_PLAN.md`: índice y criterios de la serie 55 (Whetzy 2036); no es por sí solo el roadmap completo del producto.
4. `docs/PLAN_CONTENIDO.md`: método, procedencia, validación y autorización del contenido educativo.
5. Código, migraciones, contratos, pruebas ejecutadas y artefactos de CI en el SHA que se esté evaluando.
6. `docs/README.md` y `docs/INVENTARIO_DOCS.md`: descubrimiento y clasificación documental.

Los informes `WHETZY_*.md` de raíz generados el 2026-11-02/06 y los documentos `docs/engineering/BUILD-08` del 2026-11-16 son cortes históricos. Sirven como evidencia y contexto, pero sus SHA, cifras, conteos de tests, ramas y recomendaciones no deben copiarse como estado actual sin volver a contrastarlos con `master`.

## 2. Estado comprobable de la serie 55

El ledger de `master` declara **0/17 tareas DONE**. El detalle que contiene es:

| Estado en el ledger | Tareas |
|---|---|
| PARCIAL | 55.1 (transiciones de cuenta; una parte se atribuye al #366), 55.13 (calidad de evaluación; calibración bloqueada por falta de cohorte) |
| BLOCKED | 55.9 (la cubre en parte la telemetría existente #398; no duplicarla), 55.10 (H.29 y dependencias), 55.15 (H.10/cohorte), 55.16 (decisiones ADR-70/G1 y versionado editorial) |
| TODO | 55.2–55.8, 55.11–55.12, 55.14, 55.17 |

Esto equivale a 2 PARCIAL, 4 BLOCKED y 11 TODO; ninguna fila alcanza DONE. No significa que todo ese código esté ausente: hay piezas existentes, pero el criterio de aceptación del ledger todavía no está acreditado.

| Capacidad | Alcance del plan | Condición de entrada |
|---|---|---|
| A · Integridad (55.1–55.4) | estados de cuenta, auditoría admin, métricas limpias y payouts | decidir regla de cuenta interna; verificar callers, transiciones y concurrencia |
| B · Operaciones (55.5–55.10) | Metric Registry, Command Center, lineage, alertas, tutor y economía | Registry depende de 55.3; economía de decisiones H.29 y datos observados |
| C · Inteligencia (55.11–55.16) | semántica, taxonomía, calidad, Evidence Profile, analítica y Content Studio | primero contratos/versionado y muestra real; no inferir causalidad |
| D · Futuro (55.17) | contratos escritos para credenciales, organizaciones y API | documentación solamente; no construir nuevos productos por anticipado |

La serie 55 es una parte del trabajo, no el 100 % del producto competitivo. La experiencia del alumno, el rigor pedagógico, el tutor, el contenido, el diseño móvil, la accesibilidad, el rendimiento y la operación de lanzamiento necesitan puertas propias y trazables.

## 3. Discrepancia crítica: PR #481 y rama `integration/all-prs`

El PR #481 está abierto, en borrador y **no es fusionable** en su estado actual.

| Dato | Evidencia |
|---|---|
| Base registrada en el PR | `147ff717cad2c29240287afa752c8d7020a54108` |
| HEAD de integración | `55a78b3ce163e67c3d8855b9acb693a670f8aaed` |
| HEAD actual de master en este corte | `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| Tamaño del PR | 47 commits; 178 archivos; +18.607 / −453 |
| Comparación contra master | divergido: 31 commits exclusivos de la rama y 28 commits de master que le faltan |
| Resultado de GitHub | `mergeable=false` |

La rama no se puede tratar como «el PR final» ni fusionar con un merge forzado. El hecho de que su descripción diga que resolvió los lotes 1–3 no sustituye una nueva comparación con el master actual.

### 3.1 La rama conserva una fotografía incompatible con el ledger actual

| Indicador | Ledger de master en este corte | Ledger de integration/all-prs |
|---|---:|---:|
| Preguntas | 14.021 | 14.411 |
| Tracks | 35 | 35 |
| Skills | 912 | 951 |
| Lecciones | 912 | 951 |
| Glosario | 1.335 | 1.374 |
| Cabeza de Alembic reportada | `20261116_skill_bkt_params` | `20261113_questions_is_active` |
| Revisiones reportadas | 79 | 78 |

Estas cifras son las que publican los respectivos ledgers; no se han regenerado con `scripts/project_snapshot.py` ni con el cargador en esta auditoría. Por tanto, **no** se deben copiar las cifras de la rama de integración a los documentos de master. Hay que regenerar catálogo y grafo de migraciones desde una copia limpia de master y luego decidir cuáles contenidos/commits válidos de las ramas pueden rebasarse e integrarse.

### 3.2 Qué ya está en master y qué sigue pendiente

La descripción de #481 incluye cambios que después llegaron a master por PRs independientes. En concreto, #413, #414 y #416 se fusionaron el 2026-11-18; #479 el 2026-11-18; #477 el 2026-11-16; y #470, #472 y #480 el 2026-11-19. No se deben reintroducir como si fueran trabajo pendiente.

Otros estados observados:

- **#478:** cerrado el 2026-11-18, pero no fusionado. No asumir que sus actualizaciones de dependencias viven en master.
- **#448:** abierto y en borrador. El piloto v2 de lecciones extensas no superó el criterio (3/10 lecciones pasan; 7/10 tienen graves confirmados). Preservar informe y arnés como evidencia de QA; no promover las lecciones generadas al catálogo.
- **#450, #453, #455, #459, #461, #462, #463, #464, #465 y #468:** abiertos en borrador, con base en la rama de integración. No son fusionables directamente contra master por su base actual.
- **#473, #474, #475 y #476:** abiertos y en borrador sobre master; GitHub no los marca fusionables en este corte. #474 declara reemplazar #464, por lo que ambos no deben integrarse juntos sin revisar el delta.
- **#476:** el propio plan de integración lo excluye por dudas de procedencia/licencia (material derivado de Wikipedia CC BY-SA 4.0 y una paráfrasis demasiado cercana). Mantener bloqueado hasta revisar fuente, atribución y permiso.
- **#485 y #486:** PRs abiertos de actualizaciones npm y Python, marcados mergeable por GitHub. Eso no es resultado de pruebas; revisar dependencias y ejecutar la matriz frontend/backend antes de integrarlos.
- **#487:** PR documental de esta actualización; abierto y mergeable al iniciar esta reconciliación.

### 3.3 CI de la rama de integración

El run #481 observado (`44083941957`) figura como failure en los cuatro jobs (backend, frontend, E2E y Android), pero cada job aparece sin pasos ejecutados y los logs no están disponibles (404). Esto **no demuestra** que la suite funcional fallara; sí demuestra que no hay un resultado verde utilizable para aceptar la rama. La causa exacta de la ausencia de pasos no quedó verificada. El endpoint de estado combinado tampoco permitió obtener un estado utilizable en esta revisión.

## 4. Calidad de contenido: la decisión no puede ignorar el piloto

El piloto v1 de lecciones largas y la repetición v2 no superaron sus criterios. El informe v2 registra:

- 3 de 10 lecciones aprobadas; 7 de 10 con fallos graves confirmados por al menos dos revisores.
- Los ejemplos de código pasaron 10/10 en Python 3.12 y 3.13, y el límite mecánico de copia se respetó.
- Los defectos fueron pedagógicos y de fidelidad a la fuente: afirmaciones no contenidas en el fragmento, hechos incorrectos, contradicción entre texto y código y preguntas que evaluaban material no enseñado.

La recomendación registrada en el propio informe es retirar las lecciones largas del calendario y conservar las cortas, salvo nueva decisión del Owner. El contenido corto existente no debe modificarse por esta conclusión. La futura puerta de contenido debe verificar, además de sintaxis/código/licencia, que cada afirmación es demostrable desde la fuente y que cada pregunta evalúa material realmente enseñado.

## 5. Inventario documental y limpieza segura

La comprobación estática de `docs/INVENTARIO_DOCS.md` encontró **8 Markdown vivos sin fila**:

1. `docs/engineering/ADR_IMPLEMENTATION_MATRIX.md`
2. `docs/engineering/BUILD_BASELINE.md`
3. `docs/engineering/BUILD_CANONICAL_SPECIFICATION.md`
4. `docs/engineering/BUILD_DOCUMENTATION_INDEX.md`
5. `docs/engineering/FINAL_BUILD_ACCEPTANCE_REPORT.md`
6. `docs/engineering/MASTER_DEVELOPMENT_BACKLOG.md`
7. `docs/engineering/PR_INTEGRATION_LEDGER.md`
8. `scripts/content_qa/piloto_lecciones_sonnet/INFORME.md`

Los siete artefactos BUILD-08 hacen referencia al corte de master `58a90c6b`/rama `build/bes-2026-11-16`; ese corte es anterior al master de este informe. Sus porcentajes, estados de PR, listas de ADR y resultados de tests son históricos, no evidencia actual de aceptación. El informe del piloto es evidencia histórica de un experimento no superado. Se conservan y se clasifican como históricos; no se borran.

La guarda de `scripts/check_docs.py` contempla expresamente las fichas generadas en `docs/auditoria-tracks/**/tracks/` y las indexa por su resumen. Los archivos bajo `docs/archive/` son historia. No hay motivo para forzar una fila por ficha generada ni para vaciar el archivo histórico.

### Higiene de árbol (revisión estática)

- El árbol de master contiene 5.372 entradas y 295 archivos Markdown rastreados.
- Se observaron 14 archivos de cero bytes; todos son `__init__.py` de paquetes Python o `.gitkeep`. No son basura.
- No se detectaron rutas o extensiones típicas de residuos temporales (`.tmp`, `.bak`, `.orig`, `.rej`, `.log`, `__pycache__`, `dist`, `build`, `coverage`) en este barrido.
- Hay 287 archivos en rutas de salida tipo `out/`, `outputs/`, `results/` o `resultados/`. Son artefactos de QA/contenido; no se eliminan por patrón. Cada lote debe clasificarse por referencia, reproducibilidad y relación con el cargador antes de decidir si se archiva o elimina.

**Resultado de limpieza:** no se borró ningún archivo en esta fase. Se detectaron y documentaron los 8 faltantes del inventario y se preservaron las pruebas históricas.

## 6. Plan de transformación por oleadas

El trabajo de Whetzy tendrá un plan único de ejecución por PR y evidencia, que amplía la serie 55 con las áreas de producto necesarias para competir. Este orden no implica que todas las capacidades ya estén definidas o autorizadas.

| Oleada | Resultado que debe alcanzar | Puertas mínimas |
|---|---|---|
| W0 · Verdad documental | ledger, decisiones, índice, inventario y PR map coherentes con el SHA actual | `check_docs.py`, `ledger.py check`, revisión de enlaces y reconciliación de discrepancias |
| W1 · Integridad de plataforma | estados de cuenta, permisos/admin, auditoría, pagos y migraciones confiables | pruebas negativas de autorización, concurrencia/idempotencia, migraciones PostgreSQL reversibles y revisión de seguridad |
| W2 · Motor académico verificable | semántica BKT/FSRS/Elo, prerrequisitos, calibración y Evidence Profile | pruebas matemáticas/property, regresión, cohortes mínimas reales antes de calibrar, trazabilidad por versión |
| W3 · Contenido pedagógico de alta confianza | cobertura completa de objetivos, preguntas justificadas y lecciones fieles a fuentes | licencia/procedencia, afirmación→fuente, pregunta→objetivo, código Python 3.12/3.13, ES/EN, revisión adversaria |
| W4 · Experiencia de aprendizaje competitiva | onboarding/placement, Hoy, repaso, plan de estudio, simulacro/examen, progreso y certificado coherentes | E2E por recorrido, accesibilidad teclado/lector, responsive móvil/escritorio y estados vacíos/error/carga |
| W5 · Tutor y diferenciación IA | tutor contextual, pedagógico, medible y limitado por el plan sin degradar Free | seguridad de prompt, privacidad, cuota/coste/latencia, evaluación de calidad y fallback; Pro Max ilimitado según decisión comercial |
| W6 · Operación y negocio | Command Center, métricas con fuentes, alertas, economía y soporte consistentes | Metric Registry, permisos y auditoría, conciliación con eventos, trazabilidad, kill switches |
| W7 · Producción y lanzamiento | web/móvil operables con observabilidad, recuperación y rendimiento | CI completa, E2E, pruebas visuales, performance budgets, backup/restore, despliegue gradual y verificación post-deploy |

La serie 55 se mapea así: W1 contiene 55.1–55.4; W6 contiene 55.5–55.10; W2 y W6 contienen 55.11–55.16 por su naturaleza académica/operativa; W0 y W7 gobiernan las puertas transversales; 55.17 permanece documental. W3–W5 completan calidad y competitividad del producto, que no se deben dar por cubiertas por el simple cierre de la serie 55.

## 7. Condiciones para crear el PR final único

La intención de un PR final de consolidación se mantiene, pero no se obtiene fusionando #481 ni cerrando los demás por lotes. Se construirá una rama nueva desde el master vigente cuando se disponga de un entorno que permita:

1. clasificar cada PR/commit como ya integrado, necesario, duplicado, reemplazado, bloqueado o rechazado, con diff concreto;
2. aplicar solo cambios necesarios sobre el master vigente, respetando dependencias de migraciones, contenido, i18n y frontend;
3. mantener fuera contenido no licenciado y resultados del piloto fallido;
4. ejecutar todas las puertas en el SHA final: docs, ledger, banco, contenido, backend rápido y lento, PostgreSQL real, Pyodide, mypy/Ruff, TypeScript, oxlint, Vitest, build, i18n, E2E, Android y regresión visual;
5. registrar logs, entorno, duración, resultado y SHA; resolver todo fallo o etiquetarlo explícitamente como bloqueo;
6. verificar el commit final, el estado de CI y la revisión independiente antes de pedir la fusión.

No se fusiona a `master` ni se despliega desde esta auditoría. En este repositorio, el push a `master` activa Railway y Cloudflare; la fusión y el despliegue requieren una puerta final verde y la decisión del Owner.

## 8. Estado al cerrar esta revisión documental

- **Hecho en este corte:** lectura comparativa de los dos SHAs, identificación de la divergencia #481, contraste de estados de los PRs enumerados, lectura del ledger 55, detección de ocho documentos sin clasificar y barrido estático de residuos.
- **Todavía no hecho:** ejecución de `check_docs.py`, `ledger.py check`, suites de backend/frontend, pruebas PostgreSQL/Pyodide, revisión completa de cada diff de PR, cambios de código, consolidación final, fusión y despliegue.
- **Criterio de 100 %:** funcionalidad implementada, pruebas ejecutadas y verdes en el SHA final, documentación coherente, controles de seguridad/operación validados y evidencia conservada. «Existe el test», «mergeable» o «el workflow está escrito» no significa que la app esté terminada.

**Siguiente oleada:** terminar W0 con la ejecución local de las guardas documentales y después iniciar la matriz commit-a-commit de integración.

## 9. Oleada W1 — endurecimiento multi-worker incorporado en rama de trabajo

**Rama:** `feat/whetzy-reconciled-transform-2026-11-28`. Esta implementación se ha escrito sobre el master auditado y conserva las correcciones documentales de W0. No está fusionada.

### 9.1 Hallazgos corregidos

| Hallazgo verificado en master | Cambio propuesto en esta rama | Protección / límite |
|---|---|---|
| `backend/app/core/admin_auth.py` guardaba nonces en `_seen_nonces` por proceso, y `backend/scripts/start.sh` arranca Gunicorn con dos workers | `backend/app/core/shared_redis.py` y reclamación de nonce mediante `SET NX EX 600` en staging/production | La misma clave solo se acepta una vez entre workers/réplicas. Si Redis falla, las rutas firmadas responden 503; no degradan a memoria local |
| `GuardedProvider` limitaba llamadas LLM con `_calls` por instancia; el comentario de configuración advertía que dos workers duplicaban el tope diario | contador atómico Redis `INCR` + `EXPIREAT` con clave común por día UTC | El límite se comparte entre instancias. Si Redis no responde, no se invoca el proveedor principal y el tutor entrega el fallback contextual |
| El proceso no cerraba explícitamente el nuevo pool compartido | `backend/app/main.py` cierra el pool durante el shutdown | No altera la persistencia ni las credenciales |

`development` y `test` mantienen los contadores en memoria para no exigir Redis externo a los tests. En `staging` y `production`, Redis es dependencia operativa de estos dos controles: debe configurarse como servicio disponible antes de desplegar esta rama. El valor por defecto de configuración apunta a localhost y no demuestra que Railway tenga Redis conectado; eso requiere verificar la variable/servicio en el entorno real.

### 9.2 Pruebas añadidas (pendientes de ejecución)

- `backend/tests/unit/test_admin_auth.py`: dos requests idénticas a través del almacén compartido simulado; solo una es aceptada y el segundo intento se rechaza; fallo del almacén produce 503 y no guarda el nonce en la memoria local.
- `backend/tests/unit/test_llm_telemetry.py`: dos instancias `GuardedProvider` consumen un único presupuesto; la segunda no llama al proveedor al alcanzar el tope; caída de Redis bloquea el proveedor principal y deja respuesta contextual.
- No se ha añadido una falsa afirmación de que estas pruebas pasaron. Tampoco se ha ejecutado Ruff, mypy, pytest, PostgreSQL, frontend, E2E ni Android en este entorno.

### 9.3 Revisión estática tras el cambio

- Se añadió `backend/app/core/shared_redis.py` y se actualizaron dos módulos de runtime, el shutdown y dos suites existentes.
- No se añadió dependencia nueva: `redis==8.1.0` ya está fijada en `backend/requirements.txt`.
- El almacén usa una pool por proceso; los datos de nonces/cuota viven en Redis y son compartidos.
- Este cambio no modifica contratos de Whetzy↔WI, precios, entitlement de alumnos, modelo BKT/FSRS/Elo, datos de estudiantes ni contenido.
- Pendiente antes de aceptar W1: ejecutar las pruebas añadidas; ejecutar el conjunto backend con Redis real; probar dos procesos Gunicorn concurrentes contra el mismo Redis; confirmar que Redis está configurado y disponible en staging; verificar las pruebas de rotación de refresh, TOTP, Paddle/PostgreSQL y rate limiting; pasar toda la suite CI y E2E en un SHA único.

**Estado:** IMPLEMENTED en la rama de trabajo; NOT TESTED; NOT ACCEPTED; NOT DEPLOYED.
