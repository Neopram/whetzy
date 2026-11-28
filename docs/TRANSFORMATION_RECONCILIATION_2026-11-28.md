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

El run #481 observado (`44083941957`) figura como failure en los cuatro jobs sin pasos ejecutados. En los runs #2093 (`46137122140`), #2104 (`46137968947`) y #2109 (`46138240599`) de #488, los cuatro jobs (backend, frontend, E2E y Android) terminaron en 1–2 segundos con `runner_id=0`, `runner_name` vacío y `steps=[]`. La API no muestra ejecución en runner; estos estados `failure` no son resultados de pytest/Vitest/E2E. La causa de provisión de runners no está identificada. Por tanto no existe un veredicto remoto válido: las pruebas no se pueden clasificar ni como pasadas ni como fallidas.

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

**Resultado de limpieza en la rama #488:** los ocho Markdown detectados en el corte de `master` fueron añadidos al inventario como históricos; la comparación posterior del árbol de la rama no encuentra Markdown vivos sin índice. No se borró ningún archivo y se preservó el histórico de QA.


## 5.1 Auditoría estática del árbol de la rama #488

Revisión de árbol Git recursivo sobre el HEAD de #488 `9be48cf08fdfaedda5c8b79e3397a503cb038c7e` (antes de esta actualización del informe; no sobre un checkout local):

- 5.381 entradas en el árbol, de las que 4.975 son archivos.
- 296 archivos Markdown; 266 están clasificados en `INVENTARIO_DOCS.md`: 27 normativo-vivo, 101 referencia-viva, 93 histórico, 39 legal y 6 obsoleto. La suma de clases cuadra exactamente con las 266 filas.
- Comparación estática de rutas: no aparecieron Markdown vivos de `docs/` sin indexar ni Markdown sujetos a fila de inventario sin clasificación. Es una réplica estática de los criterios de `check_docs.py`, no una ejecución del script.
- 14 archivos de cero bytes: 13 `__init__.py` (paquetes Python) y un `.gitkeep` que conserva una carpeta de resultados. No se clasifican como basura.
- No se detectaron en el árbol rastreado archivos temporales típicos (`.tmp`, `.bak`, `.orig`, `.rej`, `.log`, `.swp`, `.pyc`, `.DS_Store`), cachés, `node_modules`, `dist` ni dumps.
- 287 rutas viven bajo carpetas `out/outputs/results/resultados`; son artefactos de QA/detección y se conservan hasta revisar retención y referencias. El nombre de carpeta por sí solo no prueba que sean basura.

**Límite:** este análisis cubre archivos rastreados por Git en el SHA de la rama; no ve cambios sin commit del PC del Owner, caches locales ignoradas o archivos externos. No se borró ningún archivo. La limpieza destructiva exige revisión de referencias/imports/workflows y una decisión separada.

## 6. Plan de transformación por oleadas

El trabajo de Whetzy tendrá un plan único de ejecución por PR y evidencia, que amplía la serie 55 con las áreas de producto necesarias para competir. Este orden no implica que todas las capacidades ya estén definidas o autorizadas.

| Oleada | Resultado que debe alcanzar | Puertas mínimas |
|---|---|---|
| W0 · Verdad documental | ledger, decisiones, índice, inventario, mapa de PRs y dependencias coherentes con el SHA actual | `check_docs.py`, `ledger.py check`, enlaces, inventario reproducible y reconciliación de discrepancias |
| W1 · Integridad de plataforma | estados de cuenta, permisos/admin, auditoría, pagos y migraciones confiables | pruebas negativas de autorización, concurrencia/idempotencia, migraciones PostgreSQL reversibles y revisión de seguridad |
| W2 · Base operativa de datos | Metric Registry, definición de KPI, lectura del panel desde el registro y lineage/versionado de metodología | cada métrica con fórmula, fuente, ventana, límites y owner; no duplicar señales existentes ni inferir causalidad |
| W3 · Motor académico verificable | BKT/FSRS/Elo, prerrequisitos, colocación IRT/EAP, calibración y Evidence Profile | pruebas matemáticas/property, regresión, trazabilidad por versión y cohortes reales suficientes antes de calibrar |
| W4 · Contenido pedagógico y Content Studio | cobertura de objetivos, preguntas justificadas, lecciones fieles a fuentes y flujo editorial versionado | licencia/procedencia, afirmación→fuente, pregunta→objetivo, código Python 3.12/3.13, ES/EN y revisión adversaria; 55.16 sigue condicionado por ADR-70/G1 |
| W5 · Experiencia de aprendizaje competitiva | onboarding/placement, Hoy, repaso, plan de estudio, práctica, simulacro/examen, progreso y certificado coherentes | E2E por recorrido, accesibilidad teclado/lector, responsive móvil/escritorio y estados vacíos/error/carga |
| W6 · Tutor, operaciones y negocio | tutor contextual, presupuesto global, ejecución de jobs, auditoría, payouts, alertas, soporte y economía operables | calidad/grounding, privacidad, coste/latencia, fallback, métricas con fuente, ledger conciliado, permisos, auditoría y kill switches; Free conserva el motor completo y Pro Max el tutor ilimitado |
| W7 · Producción y futuro controlado | web/móvil operables, recuperación y rendimiento; contratos futuros sin anticipar productos no aprobados | CI completa, E2E, regresión visual, performance budgets, backup/restore, despliegue gradual, smoke post-deploy y autorización Owner |

**Mapa de dependencias de la serie 55:** W1 agrupa 55.1–55.4; W2 agrupa 55.5–55.7; W3 agrupa 55.11–55.14 y no puede aceptarse antes de W2 porque 55.11 depende de 55.7; W4 incluye 55.16, sujeto además a ADR-70/G1; W6 contiene 55.8–55.10 y 55.15. Dentro de W6, 55.10 depende de 55.3, 55.5 y 55.9; 55.15 depende de 55.9 y 55.14. El punto 55.9 debe contrastarse con la telemetría existente en 54.1 antes de duplicar trabajo. W7 documenta 55.17 solo después de 55.13 y 55.14. W0 y W7 contienen puertas transversales. W4–W6 completan calidad pedagógica, experiencia, tutor y operación competitiva que no quedan cubiertas por cerrar la serie 55.

## 7. Condiciones para crear el PR final único

La intención de un PR final de consolidación se mantiene, pero no se obtiene fusionando #481 ni cerrando los demás por lotes. Se construirá una rama nueva desde el master vigente cuando se disponga de un entorno que permita:

1. clasificar cada PR/commit como ya integrado, necesario, duplicado, reemplazado, bloqueado o rechazado, con diff concreto;
2. aplicar solo cambios necesarios sobre el master vigente, respetando dependencias de migraciones, contenido, i18n y frontend;
3. mantener fuera contenido no licenciado y resultados del piloto fallido;
4. ejecutar todas las puertas en el SHA final: docs, ledger, banco, contenido, backend rápido y lento, PostgreSQL real, Pyodide, mypy/Ruff, TypeScript, oxlint, Vitest, build, i18n, E2E, Android y regresión visual;
5. registrar logs, entorno, duración, resultado y SHA; resolver todo fallo o etiquetarlo explícitamente como bloqueo;
6. verificar el commit final, el estado de CI y la revisión independiente antes de pedir la fusión.

No se fusiona a `master` ni se despliega desde esta auditoría. En este repositorio, el push a `master` activa Railway y Cloudflare; la fusión y el despliegue requieren una puerta final verde y la decisión del Owner.

## 8. Snapshot de la revisión documental inicial (antes de añadir W1–W3)

Este apartado congela el resultado de la primera lectura estática. Las secciones 9–15 registran el trabajo incorporado después a la rama #488 y actualizan ese estado; por tanto, la frase «cambios de código no hechos» de este snapshot no describe el estado posterior de la rama.

- **Hecho en este corte:** lectura comparativa de los dos SHAs, identificación de la divergencia #481, contraste de estados de los PRs enumerados, lectura del ledger 55, detección de ocho documentos sin clasificar y barrido estático de residuos.
- **Todavía no hecho:** ejecución de `check_docs.py`, `ledger.py check`, suites de backend/frontend, pruebas PostgreSQL/Pyodide, revisión completa de cada diff de PR, cambios de código, consolidación final, fusión y despliegue.
- **Criterio de 100 %:** funcionalidad implementada, pruebas ejecutadas y verdes en el SHA final, documentación coherente, controles de seguridad/operación validados y evidencia conservada. «Existe el test», «mergeable» o «el workflow está escrito» no significa que la app esté terminada.

**Siguiente oleada en ese corte:** terminar W0 con la ejecución local de las guardas documentales; W1 todavía no se había iniciado cuando se escribió esta sección.

## 9. Oleada W1 — endurecimiento multi-worker (estado vigente en la rama #488)

**Rama:** `feat/whetzy-reconciled-transform-2026-11-28`. Esta implementación reemplaza la propuesta Redis original de su primer borrador; la discrepancia y decisión del Owner quedan conservadas en §19 y la implementación vigente se detalla en §20.

### 9.1 Diseño vigente compatible con D1

- PostgreSQL es el único almacén obligatorio para los controles compartidos de producción.
- Nonces HMAC: SHA-256 del nonce + clave primaria compuesta (entorno, hash), inserción atómica y caducidad; fallo cerrado con 503.
- Cuota diaria LLM: upsert condicional por entorno y fecha UTC; no aumenta después del límite; falla al fallback contextual si DB no disponible.
- Rate-limit: contador por ventana con upsert condicional y clave HMAC de IP+cubo; no se persiste IP en claro; 429 al exceder el límite y 503 si PostgreSQL no está disponible.
- Redis no es requisito de staging/production y no forma parte del readiness/lifecycle. Se conserva solo como adaptador opcional si se configura explícitamente en desarrollo local.
- `/health/ready` verifica PostgreSQL; `/health/live` indica que el proceso vive.

### 9.2 Pruebas y gates escritos, no ejecutados

- Tests unitarios SQLite: nonce único/caducidad, presupuesto diario, separación entorno/fecha, rate-limit por ventana, pseudonimización y limpieza.
- Tests HMAC: firma método/path/query/body, timestamp, nonce, rechazo de clave en claro, fallos de almacenamiento; test estructural de las 10 rutas script-admin.
- Tests de 2FA: incrementar `jwt_version`, revocar sesiones previas al activar, consumir cada paso TOTP una sola vez.
- Integración PostgreSQL con dos pools independientes: anti-replay, presupuesto global y rate-limit concurrente.
- CI provisiona PostgreSQL 16, ejecuta `alembic upgrade head`, habilita `TEST_SHARED_CONTROLS_DATABASE_URL` y `WHETZY_TEST_POSTGRES_URL` para las suites de controles y workers. Estos steps no se han observado ejecutándose porque el runner no empieza los jobs.
- La prueba de cola usa `FOR UPDATE SKIP LOCKED` para reclamar en concurrencia; el test PostgreSQL de dos workers está habilitado por la variable ya cableada.

### 9.3 Condiciones de aceptación aún abiertas

Migración en DB de prueba real, backend rápido/lento, Ruff, mypy, pruebas concurrentes multi-pool, smoke de dos procesos Gunicorn, E2E, performance/latencia de upserts y revisión independiente deben pasar en el mismo SHA final. Los tests escritos no son evidencia de que pasen. No se toca la variable real de Railway, ni se fusiona ni despliega desde esta rama.

**Estado:** PARCIAL — implementación PostgreSQL escrita; NOT TESTED; NOT ACCEPTED; NOT DEPLOYED. La serie 55.1–55.4 completa sigue abierta en el ledger.

## 10. Disposición de PRs — reconciliación de cola al 2026-11-28

Las decisiones siguientes son de trazabilidad. Cerrar una PR como duplicada o sustituida no borra su rama ni su historial. Ninguna de estas acciones equivale a fusionar o desplegar.

| PR | Estado/decisión | Evidencia y motivo |
|---|---|---|
| #487 | CERRADO, no fusionado; supersedido por #488 | Su nota de plan, inventario/índice y reconciliación se incorporaron al PR integrador; se dejó comentario de cierre |
| #430 | CERRADO, no fusionado; superado por master | auth_hardening.py, security.py, pruebas 2FA/login/sesiones y puente iOS están ya presentes en master |
| #432 | CERRADO, no fusionado; superado por master | rotación S-3, migración 20261106_session_refresh_rotation.py, campos de sesión, OAuth y test_refresh_rotado.py ya están en master |
| #441 | CERRADO, no fusionado; backup temporal | Conservada la rama como histórico; no reintroducir contenido temporal sin nueva revisión |
| #448 | CERRADO, no fusionado; piloto no superado | El informe del piloto v2 registra 3/10; scripts y resultados se conservan, las lecciones no se promueven |
| #464 | CERRADO, no fusionado; sustituido por #474 | #474 se titula v2 y declara expresamente reemplazar #464; #474 sigue abierto y en borrador |
| #481 | ABIERTO, DRAFT, NO FUSIONAR | Rama integration/all-prs diverge del master del corte: 31 commits exclusivos y 28 que le faltan; ledgers tienen cifras y cabeza de migraciones distintas |
| #450, #453, #455, #459, #462, #463, #465, #468 | ABIERTOS; lotes de contenido en cuarentena de integración | Comparten tracks.json, AUTONOMOUS_STATE.md, CATALOGO_MAESTRO.md, ARCHITECTURE.md y/o frontend/src/lib/catalog.ts; varios usan una base obsoleta. Requieren integración de catálogo por lote y pruebas de procedencia, IDs, carga y ejecución |
| #461 | ABIERTO; UI pendiente de revisión | Componentes comunes, accesibilidad y tests nuevos; base antigua y checks no verificables. No asumir que está integrado ni rebasarlo sin revisar colisiones |
| #473, #475 | ABIERTOS, DRAFT, no fusionables en este corte | Cambios de contenido sobre master con conflictos compartidos de catálogo/docs; requieren rebase/reconciliación y QA por skill |
| #474 | ABIERTO, DRAFT, no fusionable | Reemplaza #464; conserva sus 12 skills de Data Science, pero debe resolver conflictos, verificar licencias/fuentes y pasar QA |
| #476 | ABIERTO, DRAFT, BLOQUEADO por procedencia/licencia | No integrar material con procedencia dudosa o paráfrasis demasiado próxima; exigir atribución/licencia válida y reescritura original antes de volver a evaluar |
| #485, #486 | ABIERTOS; dependencias en espera | Paquetes npm y Python actualizados; los runs asociados también figuran como failure sin steps/logs, así que no existe prueba verificable de compatibilidad. No actualizar lockfiles/requirements a ciegas |

### 10.1 Paquetes de contenido

Los PRs de contenido no son ocho PRs independientes que puedan fusionarse en cualquier orden. Muchos tocan los mismos archivos de catálogo y manifiestos. La integración correcta es:
1. revisar cada diff y las fuentes de cada track;
2. validar IDs únicos y enlaces track/module/skill/lesson/question/glossary;
3. confirmar que cada skill tiene su conjunto requerido y que la carga no sobrescribe otra entrada;
4. ejecutar validadores de lecciones, claves, explicaciones, idioma, datos personales, originalidad y ejecución Pyodide/SQL;
5. reescribir el manifiesto consolidado desde una única base master y actualizar AUTONOMOUS_STATE.md una sola vez con evidencia.

No se integraron automáticamente los lotes. La cantidad de líneas o skills declarada por una PR no prueba su calidad pedagógica. La PR #476 sigue bloqueada por procedencia/licencia; la decisión de no fusionar el piloto #448 permanece.

### 10.2 CI sin evidencia ejecutable

Los runs #2093, #2104 y #2109 de #488 muestran los cuatro jobs como failure, pero cada job tiene `runner_id=0`, nombre de runner vacío y `steps=[]`; finalizaron en 1–2 segundos. No hay evidencia de que se ejecutara un comando de build o test. Esto no demuestra que pytest/Vitest/E2E hayan fallado y tampoco demuestra que hayan pasado. No se ha identificado la causa de la no asignación de runner; el bloqueo de CI sigue abierto.


## 11. Estado consolidado de oleadas

| Oleada | Estado al corte | Lo que falta para aceptarla |
|---|---|---|
| W0 · Verdad documental | PARCIAL — roadmap, índice e inventario reconciliados en #488; las puertas se añadieron a CI/local pero no se ejecutaron | ejecutar `check_docs.py`, `ledger.py check`, política de licencias y enlaces en un runner real; cerrar discrepancias y registrar SHA |
| W1 · Integridad de plataforma | PARCIAL — nonce HMAC, cuota LLM y rate limit compartidos por PostgreSQL; Redis eliminado de readiness/lifecycle; tests/migración escritos, NOT RUN. No equivale a cerrar 55.1–55.4 | ejecutar pytest y migración PostgreSQL real; probar dos procesos Gunicorn, rotación de refresh, TOTP, Paddle y rate limit; medir latencia/concurrencia; respetar D1 sin Redis de producción |
| W2 · Base operativa de datos | PARCIAL — primera slice de Metric Registry tipado para 7 KPIs | 55.5–55.7, lectura completa del panel desde el registro, lineage/versionado y validación de fuentes; verificar que 55.9 no duplica 54.1 |
| W3 · Motor académico | PARCIAL — validaciones defensivas BKT/FSRS/IRT y tests escritos en #488; NOT RUN / NOT ACCEPTED | ejecutar suites matemáticas/property y regresión; verificar parámetros persistidos, prerrequisitos, calibración real y Evidence Profile |
| W4 · Contenido pedagógico | PARCIAL — guarda SPDX versionada, `azure-compute-docs` normalizado a `CC-BY-4.0`, alias genérico `CC-BY` rechazado y test añadido; NOT RUN / NOT ACCEPTED; no se integraron lotes | ejecutar guarda/tests; revisar cada track, procedencia, afirmación→fuente, pregunta→objetivo, ES/EN, Pyodide/SQL y QA adversaria |
| W5 · Experiencia de aprendizaje | PARCIAL — tests directos de StatsScreen y TrackExamScreen escritos; NOT RUN / NOT ACCEPTED | ejecutar Vitest/E2E reales; completar onboarding, Hoy, repaso, práctica, simulacro, examen, progreso, certificado, a11y y responsive |
| W6 · Tutor, operaciones y negocio | PARCIAL — presupuesto LLM en PostgreSQL; CI cablea el test multi-worker de cola al servicio Postgres y migra DB fresca; handlers permanecen fail-closed | completar 55.8–55.10 y 55.15 según dependencias; contratos de jobs, permisos, idempotencia, retención/artefactos, recuperación, economía y validación CI real |
| W7 · Producción y futuro controlado | BLOQUEADA | CI ejecutable y verde en SHA final; staging, backups/restore medidos; performance, seguridad, smoke post-deploy, contratos 55.17 y autorización Owner |

**No se ha declarado ninguna oleada completa.** W0 está pendiente de ejecutar sus guardas; los tests añadidos en W1, W3, W4 y W5 siguen sin ejecución verificable. W1 ya respeta D1 mediante controles PostgreSQL, pero necesita pruebas reales, migración, smoke multiworker y mediciones. Los últimos runs de #488 siguen sin asignar runner. No se ha fusionado a master ni se ha desplegado. El PR #488 sigue como rama integradora documental/técnica; los demás PRs solo se incorporarán tras clasificación, resolución de conflictos y pruebas.


## 12. Oleada W3 — validación defensiva del scheduler FSRS-6

La revisión de W3 encontró una brecha acotada en backend/app/services/engine/fsrs.py:

- El constructor usaba params or DEFAULTS, por lo que un vector vacío se sustituía silenciosamente por los pesos oficiales en vez de fallar.
- Se aceptaban pesos no finitos y un w20 de decaimiento no positivo, que podía invalidar las fórmulas.
- desired_retention no se validaba dentro de (0, 1), ni maximum_interval como entero positivo.
- Los métodos aceptaban grados fuera de 1–4; especialmente grade=0 accedía a w[-1], usando el peso equivocado en vez de rechazar el dato.

### Cambio de comportamiento defensivo

- El vector de pesos solo usa DEFAULTS cuando params is None; un vector vacío ahora devuelve ValueError.
- Los 21 pesos deben ser finitos y w20 debe ser positivo.
- desired_retention debe ser finito y estrictamente estar entre 0 y 1.
- maximum_interval debe ser un entero positivo (los booleanos no se aceptan como enteros).
- Todos los métodos que consumen grado y la operación principal review() rechazan grados que no sean enteros del 1 al 4; los booleanos también se rechazan.
- Los valores FSRS-6 oficiales no cambian. Las secuencias de referencia py-fsrs existentes permanecen intactas.

### Pruebas añadidas

En backend/tests/unit/test_engine_fsrs.py:
- 5 valores inválidos de grado en review().
- 5 valores inválidos de grado en los cálculos públicos de grado.
- vector vacío;
- peso NaN;
- decaimiento w20 igual a cero;
- 5 valores de retención inválidos (incluido NaN);
- 4 valores de intervalo inválidos (cero, negativo, float y bool).

Estas pruebas complementan, no sustituyen, los vectores oficiales FSRS-6 ya existentes para secuencias de repaso, olvidos, repaso el mismo día, estabilidad y retención.

### Estado de W3

El resto de la auditoría confirma cobertura ya existente para:
- BKT: posterior correcto/incorrecto, adivinanza específica del tipo de pregunta, declaración explícita de ignorancia, límites, convergencia, parámetros por skill y persistencia.
- FSRS: 21 pesos, vectores py-fsrs 6.3.2, repaso el mismo día y estados sin estabilidad.
- Elo: K por alumno e ítem, límites y persistencia del Elo aprendido al sincronizar contenido.
- IRT/placement: probabilidad, Fisher, EAP acotado, calibración JMLE y recuperación de parámetros; el Thompson sampling queda limitado al placement.
- Readiness: sin datos se presenta como sin evidencia, no como dominio con 0.1 de mastery; el simulacro requiere todos los dominios listos.

**Estado:** validación implementada y tests escritos en #488; NOT TESTED; NOT ACCEPTED. La suite y los vectores oficiales deben ejecutarse en el SHA final antes de cerrar W3.


## 13. Oleada W3 — validación de parámetros y observaciones BKT

La tabla skill_bkt_params no define restricciones SQL CHECK para sus seis probabilidades. El motor derivaba los valores por contenido con límites razonables, pero al cargar una fila manual, corrupta o importada, SkillParams aceptaba cualquier float y el BKT podía calcular con valores fuera del dominio probabilístico.

### Cambios en backend/app/services/engine/bkt.py

- SkillParams valida los seis valores en construcción: numéricos (no bool), finitos y dentro de [0,1].
- BKTModel.update valida también el override p_guess usado para la probabilidad de acierto por tipo de pregunta.
- Los valores inválidos producen ValueError explícito y no se convierten silenciosamente en mastery.
- No se cambia la fórmula posterior, las tasas por defecto, el cálculo de p_g/p_s ni el umbral de mastery.

### Pruebas añadidas en backend/tests/unit/test_engine_bkt.py

- Para cada uno de los seis campos: valores negativos, mayores que uno, NaN, +inf, -inf y bool.
- Override p_guess: negativo, mayor que uno, NaN, infinito y bool.

La revisión confirmó que la suite existente ya cubre respuestas correctas/incorrectas, guess-rate por tipo, "no lo sé", límites, convergencia, parámetros por skill, persistencia y lectura del registro.

**Estado:** validación implementada y tests escritos en #488; NOT TESTED; NOT ACCEPTED. Falta ejecutar el conjunto del motor y validar los valores reales persistidos antes de cerrar W3.


## 14. Oleada W3 — validación de parámetros IRT y del pool de placement

La revisión de backend/app/services/engine/placement.py confirma que el motor ya acota el exponente del 3PL/Fisher, usa EAP sobre la rejilla [-4, 4], limita la exposición por ítem y reserva Thompson Sampling al proceso de selección de placement. Se mantiene la fórmula de probabilidad, la información de Fisher y la selección.

Se encontró que IRTItem no validaba sus parámetros al construirse y que PlacementEngine construía su diccionario de ítems con sobrescritura silenciosa si había IDs duplicados. Eso podía hacer que item_list incluyera una pregunta que items[item_id] ya representaba con otra instancia; además, valores de discriminación no positivos podían romper la gamma de Thompson, y parámetros fuera de dominio podían invalidar las probabilidades.

### Guardas incorporadas

- item_id debe ser string no vacío.
- difficulty, discrimination y guessing deben ser números finitos (no booleanos).
- discrimination > 0; guessing debe estar en [0,1).
- exposure_count y max_exposure deben ser enteros no negativos (bool excluido).
- skill_ids debe ser lista de strings no vacíos.
- El pool no admite IDs duplicados.
- min_questions debe ser entero positivo; max_questions entero y no menor que el mínimo.
- se_threshold debe ser finito y positivo.
- skip_threshold debe estar en (0,1].
- skip_min_questions debe ser entero positivo y no puede superar max_questions.

### Pruebas añadidas en backend/tests/unit/test_placement_params.py

- Parámetros de ítem: NaN/Inf, discriminación cero o negativa, guessing fuera de rango, bool, exposición negativa/no entera.
- Pool duplicado.
- Límites inválidos de min_questions, max_questions, se_threshold, skip_threshold, skip_min_questions.
- Imposibilidad lógica de exigir más respuestas por módulo que preguntas máximas de todo el placement.

La selección adaptativa y la estrategia de 20 preguntas de la API de placement no se han modificado. Siguen siendo necesarias las pruebas existentes de theta, fisher, selección, exposición, calibración offline y los E2E.

**Estado:** validación implementada y tests escritos en #488; NOT TESTED; NOT ACCEPTED.


## 15. Oleada W4 — integridad de licencias de fuentes para contenido

La revisión del pipeline detectó una brecha en scripts/check_source_licenses.py: se validaba que mark fuera uno de los valores permitidos (reusar, H.LIC o cita), pero no se validaba que el SPDX asociado a una fuente marcada reusar fuera compatible con la política de reutilización comercial descrita en docs/PLAN_CONTENIDO.md §3.

### Cambio implementado

- La marca `reusar` requiere un SPDX explícito de la lista permitida: MIT, Apache-2.0, BSD-3-Clause, CC-BY-3.0, CC-BY-4.0, CC0-1.0, LicenseRef-Public-Domain, PSF-2.0 o PostgreSQL. Se elimina el alias no versionado `CC-BY`.
- Se preserva una excepción cerrada para attack-stix-data: SPDX NOASSERTION solo se acepta cuando el nombre, la licencia MITRE custom, el carácter royalty-free y el permiso explícito de uso comercial concuerdan.
- Fuentes marcadas cita no se promueven a reutilizables; siguen siendo referencias que requieren redacción original y la revisión definida en PLAN_CONTENIDO.md.
- El lector ahora informa entradas que no son objetos JSON en vez de lanzar AttributeError; los SPDX malformados también fallan cerrados.

### Cobertura añadida

backend/tests/content/test_source_license_policy.py cubre:
- Las 43 fuentes actuales marcadas `reusar`; la entrada `azure-compute-docs` se normalizó de `CC-BY` a `CC-BY-4.0` porque su nota de verificación identifica Attribution 4.0. El test rechaza el alias genérico sin versión.
- Referencia de identificadores oficiales: https://spdx.org/licenses/.
- Rechazo de CC BY-SA, CC BY-NC, CC BY-NC-SA, CC BY-ND, BSL, All Rights Reserved y licencia no confirmada si se marcan reusar.
- Aceptación de fuentes cita con licencias restrictivas sin tratarlas como reusables.
- Excepción explícita de MITRE custom comercial y rechazo de NOASSERTION desconocido o malformado.

### Límite deliberado

Esta guarda es sobre el registro de licencias, no una prueba automática de que cada pregunta fue redactada independientemente de un fragmento fuente. Esa verificación sigue necesitando corpus accesible, comprobación literal/inversa según la marca, revisión adversaria de blocker/major/minor y aprobación del lote. No se toca scripts/content_qa/*, cuyo README prohíbe modificar esas herramientas.

**Estado:** guard implementado y test escrito en #488; NOT TESTED; NOT ACCEPTED. La actualización del banco de preguntas permanece bloqueada hasta integrar los tracks con el proceso seguro descrito en scripts/integracion/README.md.


## 16. Oleada W5 — cobertura de pantallas Stats y TrackExam

El inventario estático del frontend encontró 38 páginas, 291 ficheros de pruebas Vitest y 65 specs Playwright E2E en el corte consultado. El cotejo de nombres no es una prueba de cobertura semántica, pero identificó dos pantallas sin suite directa: StatsScreen y TrackExamScreen. Había pruebas relacionadas en componentes de mastery/readiness y MockExam, pero no de esas dos rutas.

### Prueba directa de StatsScreen

Nuevo archivo: frontend/src/test/statsScreen.test.tsx

- resumen de XP, preguntas y habilidades practicadas;
- solo aparecen tracks iniciados; orden por dominio/mastery;
- solo aparecen skills con intentos, ordenadas por evidencia;
- acción de navegación a la ruta correcta;
- estados vacíos separados de estado de error;
- reintento de la consulta del dashboard.

### Prueba directa de TrackExamScreen

Nuevo archivo: frontend/src/test/trackExamScreen.test.tsx

- cifras de blueprint explícitas y llamada al endpoint correcto para iniciar el examen final;
- fetch del blueprint cuando la pantalla no recibe cifras, con la ruta test-out;
- entrega de respuestas mediante el endpoint de submit;
- resultado aprobado con certificado del examen final;
- test-out fallido con progreso sin cambio y sin certificado;
- resultado marcado fuera de plazo.

Los tests mockean los límites HTTP y el hook de reloj porque son pruebas de presentación/contrato de la pantalla; no pretenden probar temporizador, persistencia, emisión real de certificado, seguridad del backend ni integración extremo a extremo. Esas puertas ya corresponden a suites de backend y Playwright.

**Estado:** tests directos escritos en #488; NOT RUN; NOT ACCEPTED. La cobertura no sustituye un recorrido real con datos, navegador y backend integrados.


## 17. Oleada W6 — tutor, presupuesto y cola de jobs

### W6 · Tutor e IA

El árbol de master ya contiene pruebas específicas para los siguientes contratos: tutor exige autenticación; los exámenes/placement no deben acceder al tutor; el historial no puede inyectar un mensaje system; se cubren modos why/how/deep, personalización por fallos, grounding/RAG, respuesta contextual sin clave, límites por plan, cuota diaria, telemetría y precios. Estas suites no se repitieron de forma redundante.

La revisión distingue dos límites distintos:
- cuota de tutor por usuario/plan (servicio de tutoría y registro de uso en DB);
- presupuesto global de llamadas al proveedor LLM por entorno (GuardedProvider), ahora compartido mediante PostgreSQL en la rama #488.

El segundo impide que dos workers multipliquen el presupuesto global, pero no sustituye la cuota individual. La calidad pedagógica no se puede certificar solo con tests deterministas: faltan una evaluación curada de respuestas, medición real de latencia/tokens/costes y una cohorte con consentimiento y privacidad apropiada. La instrumentación `llm_calls` ya existe (#398); no se inventan costes históricos.

**Estado W6 (tutor):** PARCIAL; el presupuesto global está implementado en la rama sobre PostgreSQL y es NOT TESTED; la calidad de producción sigue sin aceptación.

### W6 · Cola de jobs y operación

La auditoría de `backend/app/services/job_worker.py` confirma:
- `claim_pending_jobs` bloquea filas con `FOR UPDATE SKIP LOCKED` y marca todo el lote running en una transacción.
- Hay prueba de compilación Postgres, prueba de lote no reclamable dos veces y test concurrente que solo se ejecuta con `WHETZY_TEST_POSTGRES_URL`.
- `run_payouts` llama al proceso de liquidación mensual, pero las liquidaciones siguen sujetas al estado/decisión del Owner y no se habilitan con este PR.
- `reactivation_check` usa el servicio periódico existente.
- `send_email`, `export_csv` y `dkt_retrain` son handlers registrados pero intencionalmente lanzan NotImplementedError. No se declaran terminados.

Existen servicios de correo, exportación RGPD JSON y entrenamiento DKT por CLI; eso no define automáticamente el contrato de un job genérico de email, CSV o reentrenamiento. Especialmente, ejecutar DKT dentro de un worker web podría consumir memoria/CPU no disponible, y exportar CSV necesita definir permisos, formato, almacenamiento/descarga y expiración. Por eso se preserva el fail-closed.

`backend/tests/unit/test_job_worker_claim.py` ya existía en `master` y conserva un caso parametrizado para los tres handlers no disponibles. El test comprueba que `process_pending_jobs` los marca `failed`, deja `result=None`, guarda error explícito y `completed_at`; se revisó estáticamente, pero no se ejecutó en este SHA ni fue añadido por #488.

**Estado W6 (operaciones):** PARCIAL; la cobertura ya existente del worker no se ha vuelto a ejecutar en este SHA. `send_email`, `export_csv` y `dkt_retrain` siguen sin handler funcional. Las tareas 55.8–55.10 y 55.15, alertas, auditoría operativa y economía no están completadas. Metric Registry y lectura del Command Center desde el registro pertenecen a W2 (55.5–55.7). Las decisiones Owner de la serie A permanecen en W1.


### W1 · Readiness y cierre de recursos

- `/health/ready` comprueba `SELECT 1` en PostgreSQL; no ejecuta `PING` a Redis. Si PostgreSQL no está disponible, devuelve 503 y no anuncia readiness; `/health/live` sigue representando únicamente que el proceso vive.
- #488 añade `backend/tests/unit/test_health_ready.py`: readiness no depende de Redis y falla cerrado cuando PostgreSQL no está disponible. No se ha ejecutado.
- El shutdown drena telemetría y cierra la DB; los controles compartidos no abren ni cierran pool Redis.
- **Riesgo residual:** `RateLimitStats` permanece por proceso solo para observabilidad de bloqueos; enforcement en staging/production usa PostgreSQL compartido. La nueva capa añade una escritura por request limitado y requiere medir p95/p99 y throughput antes de aceptación.
- La cobertura de rate limit global se define en el middleware vigente; faltan carga con tráfico concurrente y prueba de dos procesos Gunicorn.


## 18. Única secuencia canónica de oleadas (reconciliada)

La secuencia ejecutiva válida para esta transformación queda fijada así. Las secciones 12–17 documentan avances por oleada; cualquier denominación anterior desplazada se considera histórica dentro del mismo informe.

| Oleada | Dominio | Incluye | Estado actual |
|---|---|---|---|
| W0 | Verdad documental | jerarquía, ledger, inventario, decisiones, ramas y PRs | Parcial; falta ejecutar guardas en runner real |
| W1 | Integridad de plataforma | auth, HMAC, refresh/2FA, pagos, DB, controles compartidos PostgreSQL, rate limit, auditoría, migraciones y readiness | Parcial; código y tests escritos, migración/CI/concurrencia pendientes de ejecución |
| W2 | Base operativa de datos | 55.5–55.7, Metric Registry, KPIs, panel y lineage/versionado | Parcial; primera slice del registro KPI presente; lineage/versionado y contrato 55.3 pendientes |
| W3 | Motor académico verificable | BKT, FSRS, Elo, IRT/placement, prerequisites, readiness y Evidence Profile | Parcial; guardas nuevas escritas, tests pendientes |
| W4 | Contenido pedagógico y Content Studio | catálogo, procedencia/licencias, calidad, lesson/question mapping, Python/SQL, ES/EN y QA adversaria; 55.16 | Parcial; SPDX fail-closed y validación robusta de índice con tests escritos; lotes en cuarentena y Content Studio sujeto a ADR-70/G1 |
| W5 | Experiencia de aprendizaje | onboarding, Hoy, repaso, práctica, simulacro, examen, estadísticas, progreso, certificado, accesibilidad y responsive | Parcial; Stats y TrackExam tienen pruebas directas nuevas, suites pendientes |
| W6 | Tutor, operaciones y negocio | tutor/RAG, presupuesto LLM, Metric Registry, Command Center, jobs, payouts, auditoría, soporte, alertas y economía | Parcial; cuota Postgres + test multiworker de cola ahora cableado en CI; handlers genéricos siguen bloqueados por contrato/idempotencia/artefactos |
| W7 | Producción y futuro controlado | staging, CI, E2E, performance, seguridad, backups/restore, despliegue, smoke y contratos 55.17 | Bloqueada por CI ejecutable, staging, backups/restore, pruebas de seguridad/performance y aprobación Owner; Redis no es requisito según D1 |

**Mapeo de la serie 55:** 55.1–55.4 pertenecen a W1; 55.5–55.7 a W2 (Metric Registry, panel y lineage); 55.11–55.14 a W3 (semántica, competencias, calidad y Evidence Profile); 55.16 a W4 (Content Studio), condicionado por ADR-70/G1; 55.8–55.10 y 55.15 a W6 (observabilidad, tutor, economía y analítica descriptiva); 55.17 es un contrato documental bajo W7. Este mapeo es un índice de dependencias, no una aceptación de tareas. El ledger `docs/AUTONOMOUS_STATE.md` continúa siendo la fuente de estado de las 17 tareas.

**Regla de cierre:** una oleada solo cambia a ACCEPTED cuando su lista completa de capacidades está implementada, probada en el SHA final, documentada y aprobada; un test escrito, un PR mergeable o un workflow declarado no equivalen a ejecución.


## 19. Reconciliación vinculante de D1 y corrección de W1 — 2026-11-28

Esta enmienda prevalece sobre cualquier propuesta técnica anterior de este informe que la contradiga.

### Decisiones que mandan

- **ADR-61, punto 17 (confirmado por el Owner el 2026-10-22):** vaciar `REDIS_URL` en Railway.
- **ADR-19:** preparar escala mediante interfaces y abstracciones; Redis queda detrás de configuración y no se contrata infraestructura compartida antes de que exista la necesidad operativa.
- **docs/PLAN_MAESTRO.md §3, D1:** montar Redis real cuando exista tráfico. No hay autorización en esta sesión para modificar variables, contratar Redis ni sustituir D1.
- Estas decisiones prevalecen frente al código o descripción de #488. El valor real de `REDIS_URL` en Railway no ha sido leído en esta revisión; no se afirma que esté vacío ni que el despliegue actual esté sano.

### Corrección necesaria en la implementación #488

La variante W1 actualmente escrita en #488 usa Redis obligatorio en `staging`/`production` para anti-replay HMAC y cuotas LLM, y hace que `/health/ready` devuelva 503 cuando Redis no responde. Aunque el patrón `SET NX EX` y Lua es atómico cuando Redis está disponible, esa dependencia **no está autorizada por D1** y no se debe fusionar ni desplegar tal cual.

Hasta que una enmienda del Owner cambie D1:

1. No provisionar Redis ni configurar `REDIS_URL` en Railway.
2. No aceptar una readiness que convierta Redis en requisito de producción.
3. No degradar en producción la protección HMAC ni el límite de gasto a una memoria distinta por worker.
4. Rediseñar los controles globales usando PostgreSQL, que ya es una dependencia obligatoria: reclamación de nonce mediante clave única/operación atómica y cuota diaria mediante upsert condicional transaccional. No guardar nonces en claro; mantener una política de caducidad/limpieza; fallar de forma segura ante caída de PostgreSQL.
5. Añadir migraciones posteriores a la cabeza Alembic real de la rama y pruebas concurrentes sobre PostgreSQL real. SQLite puede cubrir contratos unitarios, pero no sustituye la prueba de concurrencia PostgreSQL.
6. Retirar Redis del readiness, del ciclo de vida y del job CI únicamente cuando el código haya dejado de depender de él. No borrar la abstracción genérica de rate limit/caché si sigue teniendo un uso opcional documentado.

La estrategia PostgreSQL es una **dirección técnica por validar**, no un cambio ya implementado ni una autorización para alterar datos de producción. Si la revisión de carga, latencia, seguridad o esquema muestra que no es aceptable, se mantiene W1 bloqueada y se presenta la decisión al Owner, sin reactivar Redis unilateralmente.

### Estado corregido de las oleadas

| Oleada | Estado documental a este corte | Evidencia y condición pendiente |
|---|---|---|
| W0 | DOCUMENTACIÓN RECONCILIADA (estática), gates NO EJECUTADOS | Jerarquía, ocho entradas faltantes del inventario y discrepancias de PR identificadas en #488. Falta ejecutar `check_docs.py`, `ledger.py check` y la política de licencias en un runner real. |
| W1 | PARCIAL, NO ACEPTADA; propuesta Redis original sustituida por PostgreSQL | Nonce HMAC, cuota LLM y rate limit usan tablas/upserts PostgreSQL en la rama; migración y pruebas de concurrencia escritas, sin ejecución verificable. |
| W2 | PARCIAL — primera slice de Metric Registry | Siete KPIs tipados; lineage/versionado, catálogo completo y ADR-55.3 siguen pendientes. |
| W3 | PARCIAL, NO ACEPTADA | Validaciones defensivas escritas para FSRS/BKT/IRT; sin resultado de ejecución sobre SHA final. |
| W4 | PARCIAL, NO ACEPTADA | Guarda de licencias escrita; lotes de contenido en cuarentena; #476 bloqueado por procedencia; Content Studio sujeto a ADR-70/G1. |
| W5 | PARCIAL, NO ACEPTADA | Tests directos Stats/TrackExam escritos; aún sin Vitest/E2E ejecutados. |
| W6 | PARCIAL, NO ACEPTADA | Cuota LLM en PostgreSQL y test de concurrencia de jobs cableado a PostgreSQL CI; handlers `send_email`, `export_csv`, `dkt_retrain` siguen intencionalmente desactivados hasta contratos idempotentes, artefactos protegidos y modelo operacional DKT. |
| W7 | BLOQUEADA | CI ejecutable, staging, backup/restore medidos, seguridad, performance, smoke test y aprobación del Owner pendientes. |

### Qué prueba realmente la CI disponible

En el SHA de #488 consultado, los cuatro jobs de CI aparecen como `failure`, pero el API devuelve `steps=[]`, `runner_id=0` y `runner_name` vacío; los logs no están disponibles (404 `BlobNotFound`). Esto acredita que el run no ofrece evidencia de ejecución, no que la suite funcional haya fallado ni que haya pasado. No se asignará PASS/FAIL a esas suites hasta tener comandos y logs de un runner real.

**Regla de cierre:** ningún estado de la tabla anterior cambia a ACCEPTED por crear tests, escribir un workflow o conseguir `mergeable=true`. La aceptación exige pruebas efectivamente ejecutadas en el SHA final, revisión independiente y documentación coincidente. No se ha modificado `master`, Railway, Cloudflare ni ningún repositorio de WI.

## 20. Estado de W1 tras eliminar Redis como dependencia de controles — 2026-11-28

Esta sección supersede la propuesta técnica de §19 donde decía que el diseño PostgreSQL aún no estaba implementado. §19 se conserva como registro de la decisión y del criterio de diseño.

### Implementación escrita en la rama #488

- `backend/app/models/shared_controls.py`: tres tablas de coordinación: `admin_request_nonces`, `llm_daily_budgets` y `rate_limit_counters`.
- `backend/app/services/shared_controls.py`: operaciones atómicas dialect-aware PostgreSQL/SQLite. El nonce solo se persiste como SHA-256; el límite LLM usa upsert condicional por entorno/día UTC; los buckets HTTP usan upsert condicional por ventana y HMAC de la clave IP+categoría.
- `backend/alembic/versions/20261128_shared_controls.py`: migración enlazada a `20261116_skill_bkt_params`, con índices, PK y checks. Debe confirmarse en PostgreSQL mediante la tarea E2E/migraciones.
- HMAC admin, presupuesto LLM y rate limit de staging/production usan PostgreSQL compartido. Los límites de producción fallan cerrados ante indisponibilidad de DB: HMAC responde 503, el rate limiter responde 503 y el proveedor LLM no invoca el primario.
- `/health/ready` verifica PostgreSQL; el lifecycle ya no abre/cierra un pool Redis para estos controles.
- `REDIS_URL` tiene default vacío. El adaptador Redis queda opcional para desarrollo local; no es una dependencia de Railway ni del runtime de producción.
- El backend CI provisiona PostgreSQL 16 para las pruebas multi-pool; no provisiona Redis.

### Pruebas añadidas o actualizadas (aún no ejecutadas)

- Pruebas unitarias SQLite para anti-replay, caducidad del nonce, límites diarios LLM, separación por entorno/fecha, ventanas del rate limit, pseudonimización HMAC y limpieza.
- Contratos HMAC y tutor actualizados para PostgreSQL y fallo seguro; readiness ya no exige Redis.
- Tests para selección de `PostgresRateLimiter` en producción, excepción por DB no disponible y respuesta HTTP 503.
- Integración PostgreSQL con dos motores/pools independientes: concurrencia de nonce (una aceptación), presupuesto LLM con límite exacto y rate limit de 20 peticiones concurrentes con tope exacto. El test no sustituye un smoke con Gunicorn real de dos procesos.
- La migración completa se ejecutará también en el job E2E de CI al hacer `alembic upgrade head`, pero el run disponible no llegó a ejecutarse.

### Validación observada al corte

El workflow CI del commit consultado (`8567f3565dea89e2b5046c8dd063827d9332e061`, run `46142145144`) muestra los cuatro jobs `backend`, `frontend`, `e2e` y `android` como `failure`, pero todos devuelven `steps=[]`: no hay comandos ejecutados ni resultados funcionales. No se asigna PASS/FAIL a suites, migraciones, build o E2E. El conector tampoco pudo recuperar los check-runs directamente (403); la inspección de la colección workflow jobs sí confirma cero pasos.

### Estado actualizado de las oleadas

| Oleada | Estado |
|---|---|
| W0 | DOCUMENTACIÓN RECONCILIADA ESTÁTICAMENTE; gates aún sin ejecución verificable. |
| W1 | IMPLEMENTACIÓN PARCIAL ESCRITA SOBRE POSTGRESQL; tests unitarios y concurrentes escritos; NOT TESTED / NOT ACCEPTED / NOT DEPLOYED. Pendiente runner real, ejecución completa, migración Postgres, dos procesos Gunicorn, auditoría de seguridad y medición de latencia/impacto de los upserts. |
| W2 | PARCIAL — primera slice de Metric Registry | `metric_registry.py` define siete KPIs actuales; `admin.py` consume las fórmulas registradas y precio canónico; `test_metric_registry.py` cubre contrato, campos y decisiones Owner pendientes. Falta lineage/versionado, migrar el resto de métricas/panel, validar fórmulas con datos reales anonimizados y resolver ADR-55.3. |
| W3 | PARCIAL; validaciones defensivas FSRS/BKT/IRT y tests escritos, no ejecutados. |
| W4 | PARCIAL; licencia SPDX fail-closed; índice malformado se rechaza con error accionable y tests nuevos; lotes en cuarentena y Content Studio bloqueado por decisiones existentes. |
| W5 | PARCIAL; tests directos Stats/TrackExam escritos, Vitest/E2E aún sin ejecución verificable. |
| W6 | PARCIAL; presupuesto global PostgreSQL; CI enlaza el test de dos workers mediante `WHETZY_TEST_POSTGRES_URL` y migra DB fresca; handlers permanecen bloqueados por idempotencia/retención/entrenamiento seguro; observabilidad/alertas/economía pendientes. |
| W7 | BLOQUEADA; CI ejecutable, staging, backup/restore medidos, performance, seguridad, smoke y autorización de release pendientes. |


### W2 — Primera slice del registro de métricas

La rama ya incluye `backend/app/services/metric_registry.py` y `backend/tests/unit/test_metric_registry.py` como primera slice del registro de KPIs del panel Owner. El registro es inmutable, tipa fuente, unidad, fórmula, ventana, población, semántica de `null`, limitaciones y decisiones Owner necesarias. El endpoint del panel reutiliza sus fórmulas y el cálculo de MRR consulta `core.prices.PRICES` en lugar de duplicar importes legacy.

La cobertura nueva verifica el contrato actual de siete KPIs, la inmutabilidad conceptual del registro vía dataclass/mapa, la declaración explícita de las poblaciones pendientes y el mapeo legacy de niveles a precios canónicos. No demuestra todavía que cada fórmula coincide con un libro contable ni que la población esté aprobada. Retención D30 y referidos conservan la marca `owner_decision_required=True`; NPS permanece `null` porque no hay encuesta/modelo. No se debe mostrar ningún KPI como métrica de negocio validada hasta conciliar ADR-55.3 y contrastar las consultas con fuentes de datos.

**Estado W2:** PARCIAL / NOT TESTED. Faltan lineage/versionado, catálogo completo, definición del Metric Registry para todos los endpoints, lectura del Command Center, auditoría de cambios y pruebas de integración sobre datos sintéticos/anónimos y casos límite.

**No se ha fusionado a `master`, desplegado ni alterado infraestructura.** El estado del valor real de `REDIS_URL` en Railway no se ha consultado. El PR se mantiene en draft. Ninguna oleada está ACCEPTED.

### Guardas de autenticación administrativa y 2FA (W1)

- Las 5 rutas protegidas de `content.py`, 4 de `analytics.py` y 1 de `push.py` usan el wrapper HMAC de administración. La firma incluye método, ruta, query y SHA-256 del cuerpo; el helper `scripts/admin_request.py` firma los mismos componentes. El servidor rechaza `X-Admin-Key` en claro.
- Se añadió `backend/tests/unit/test_admin_hmac_route_coverage.py`, que comprueba estructuralmente que las diez rutas conserven sus dependencias HMAC. Los tests unitarios HMAC siguen cubriendo alteración de query/body, nonce repetido, timestamp caducado y rechazo de clave en claro. No están ejecutados en un runner.
- 2FA: `enable_2fa(..., cut_other_sessions=True)` incrementa `jwt_version`, revoca sesiones previas y el endpoint entrega una sesión nueva; nuevo test de regresión verifica versión y revocación. `verify_2fa` consume el paso TOTP con un UPDATE condicional; nuevo test de repetición intenta usar dos veces el mismo paso.
- Las mejoras de HMAC admin y 2FA descritas arriba están en la rama #488 y no equivalen a cambio ya desplegado. Deben ejecutarse los tests y revisar rutas admin futuras antes de cerrar S-1/S-4/S-5. Para S-6, el código de `security.py` en el `master` de referencia ya agrega fallos de cuenta entre IPs desde el último acceso correcto, con umbral 20, backoff exponencial y excepción deliberada para IPs exitosas en los últimos 30 días; el hallazgo de «evadible rotando IP» era una descripción obsoleta. La rama #488 añade cobertura específica para esa lógica, aún no ejecutada (véase §25).

## 21. Registro de consolidación de PRs — 2026-11-28

La consulta inicial encontró 17 PRs abiertos. Se mantiene una sola rama integradora (#488) como vehículo de trabajo para W0/W1 y las slices W2/W3/W4/W5 identificadas. No se cierra ni fusiona ningún PR original de forma automática.

| PR | Contenido | Evaluación en este corte | Decisión |
|---|---|---|---|
| #488 | Integrador Whetzy, documentación, controles compartidos y pruebas | Rama basada en master `ea3e11b`; 51 archivos al corte previo a este registro; draft, mergeable, no fusionado. CI no tiene evidencia funcional. | Mantener como único integrador activo; completar oleadas y pruebas antes de salir de draft. |
| #486 | 7 actualizaciones Python (FastAPI, SQLAlchemy, Pydantic, PyJWT, multipart, pyotp, redis, Sentry) | Base `ea3e11b`; 1 archivo; mergeable. Existe comentario de preview Pages exitoso, que no valida backend ni suite. | No importar hasta ejecutar auditoría de deps, backend suite y smoke de auth/ORM. |
| #485 | 10 actualizaciones npm/Capacitor/Monaco/sql.js/Playwright/testing/oxlint | Base `ea3e11b`; 2 archivos; mergeable. | No importar hasta `npm ci`, audit, typecheck, lint, Vitest, build y pruebas Capacitor Android/iOS. |
| #481 | Integración histórica de lotes 1–3, 178 archivos | Base SHA `147ff717…`, distinto del master actual; GitHub lo marca no mergeable. | No fusionar en bloque. Extraer cambios útiles mediante diff y revalidación individual solo si no están ya en #488. |
| #476 | Contenido Track30 Agile | Base antigua `bac16940…`; no mergeable; licencias/procedencia por resolver. | BLOQUEADO; corregir fuente y similitud, no importar. |
| #475, #473, #474 | Algoritmos, Ingeniería IA, Ciencia de Datos | Base `bac16940…`, bases antiguas; revisar contenido, IDs, licencia y ejecución. | Mantener separados hasta QA individual y rebase validado. |
| #463, #468, #465, #462, #459, #453, #455, #450 | Azure, Cybersecurity, QA, GCP, Data Engineering, NoSQL, Backend, Git | Bases `1a79ea9…` antiguas aunque algunas figuren mergeable. | No volcarlos en bloque; validar procedencia/SPDX, identidad de skills/questions, paridad ES/EN, sandbox y calidad pedagógica. |
| #461 | Componentes UI y gráficos para `/_ui` | Base `1a79ea9…` antigua; mergeable. | Evaluar como slice visual independiente: accesibilidad, responsive, contrato visual y snapshots/tests antes de importar. |

**Resultado:** a la fecha de este registro, #488 es el único PR que consolida los cambios enumerados en su cuerpo; los otros 16 siguen abiertos y no están incluidos en su diff. El objetivo “un solo PR” se conserva como destino final, no como permiso para mezclar dependencias, contenido de licencias inciertas o cambios sobre bases divergentes sin pruebas. Cuando cada slice pase revisión y pruebas, se transferirá a #488 o se cerrará por estar duplicada/supersedida; el Owner aprueba cualquier cierre o fusión final.

## 22. Corte de verificación del CI — 2026-11-28, head `00149745`

> **Nota de vigencia:** este corte describe un SHA anterior. El inventario actualizado de PRs, head y CI se registra en §23; si hay diferencias, prevalece §23.

En el corte realizado sobre el head `001497453658126672369268c9ddeee5c9bdccab`, el workflow asociado es el run `46144650642` ([GitHub Actions](https://github.com/Neopram/whetzy/actions/runs/46144650642)).

El API devuelve cuatro jobs completados con conclusión `failure`: `backend`, `frontend`, `e2e` y `android`. Cada job devuelve `steps=[]`, sin pasos ni evidencia de que se haya asignado runner. Esto no es un resultado funcional rojo y tampoco es un PASS: los comandos no se ejecutaron. No existe base para asignar resultado a Alembic, Ruff, mypy, pytest, Vitest, build, Playwright/E2E ni Android.

El job backend incluía PostgreSQL 16, variables `TEST_SHARED_CONTROLS_DATABASE_URL` y `WHETZY_TEST_POSTGRES_URL`, el gate `alembic upgrade head` y las puertas W0 de documentación/ledger/licencias antes de la suite. Estaban configuradas, pero ninguna quedó ejecutada en el run observado. La prueba concurrente de rate-limit ahora captura un timestamp común para eliminar la condición de carrera del propio test al cruzar el límite de minuto; este ajuste también está escrito, no ejecutado.

**Interpretación:** bloqueo pre-ejecución de CI. Causa exacta de asignación de runner no determinada; no hay evidencia funcional para clasificar el código. PR #488 permanece OPEN + DRAFT, no fusionado ni desplegado. `master` no cambió. No se han leído ni modificado variables de Railway/Cloudflare, no se ha aplicado migración en producción y no se ha tocado WI.


## 23. Snapshot actualizado de integración y CI — 2026-11-28, 14:53 (Europe/Athens)

> **Este apartado supersede la fotografía de cola de §21 y el corte de CI de §22 para el estado actual.** Los apartados anteriores se conservan como historia de decisiones y auditoría; no deben usarse como lista actual de PRs.

### SHA de referencia

| Elemento | Valor comprobado |
|---|---|
| Base de integración | `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| PR integrador | [#488](https://github.com/Neopram/whetzy/pull/488), rama `feat/whetzy-reconciled-transform-2026-11-28` |
| HEAD del PR integrador | `ef7c0020e38d5327d96842846eeaba04fb6191ba` |
| Comparación contra master | 165 commits por delante, 0 por detrás |
| Diff del PR #488 | 56 archivos; +3.088 / −192 |
| Estado | OPEN, DRAFT, mergeable en Git; no fusionado ni desplegado |

La condición `mergeable=true` solo indica que GitHub no detecta un conflicto de merge en ese instante. No certifica pruebas, licencia, seguridad, corrección funcional ni readiness de producción.

### Cola actual observada

Se observaron 17 PRs abiertos. Los 16 que no están integrados en el diff de #488 quedan clasificados así:

| PR | Destino actual | Archivos / cambios observados | Evaluación y disposición |
|---|---|---:|---|
| #488 | `master` | 56; +3.088 / −192 | Único vehículo integrador. Mantener draft hasta que todas las puertas reales estén verdes. |
| #486 | `master` | 1; +7 / −7 | Dependencias Python. Retener hasta pip-audit, backend completo, migraciones y smoke de auth/ORM. |
| #485 | `master` | 2; +138 / −131 | Dependencias npm/Capacitor. Retener hasta npm audit, typecheck, lint, Vitest, build y pruebas Android/iOS. |
| #481 | `master` | 178; +18.607 / −453 | Integración histórica divergida y no mergeable. Incluye cambios repetidos de tracks 07/16/21 y numerosos artefactos de QA. No importar en bloque. |
| #476 | `master` | 21; +3.360 / −14 | Track30. Sigue no mergeable y bloqueado por procedencia/licencia y revisión de similitud documentadas en §4. |
| #475 | `master` | 47; +6.397 / −10 | Track16. No mergeable; se solapa con el lote histórico de #481. Revisar una sola versión del catálogo y conservar IDs solo tras QA. |
| #473 | `master` | 17; +1.840 / −15 | Track07. No mergeable; solapamiento con #481 y con los mismos registros compartidos del catálogo. |
| #474 | `master` | 31; +3.824 / −10 | Track21 v2. No mergeable; reemplaza la variante anterior de #464. Comparar contra la copia de Track21 incluida en #481 y preferir una sola fuente después de validar. |
| #463 | `claude/youthful-allen-i8k7zb-integracion` | 22; +3.371 / −15 | Track22 Azure. GitHub lo marca mergeable respecto a esa rama intermedia, no respecto al `master` final. |
| #468 | `claude/youthful-allen-i8k7zb-integracion` | 30; +3.627 / −15 | Track13 Cybersecurity. Misma rama intermedia; contiene scripts WIP de QA que requieren inspección antes de incluirlos. |
| #465 | `claude/youthful-allen-i8k7zb-integracion` | 22; +3.147 / −14 | Track29 QA. Depende de la rama intermedia; verificar contenido y referencias. |
| #462 | `claude/youthful-allen-i8k7zb-integracion` | 30; +3.544 / −15 | Track23 GCP. Contiene scripts WIP de QA; revisar secretos, procedencia y necesidad antes de incluir. |
| #459 | `claude/youthful-allen-i8k7zb-integracion` | 32; +3.841 / −11 | Track20 Data Engineering. Depende de la rama intermedia; revisar ejecución SQL y fixtures. |
| #453 | `claude/youthful-allen-i8k7zb-integracion` | 21; +3.111 / −15 | Track27 NoSQL. Depende de la rama intermedia y toca registros compartidos del catálogo. |
| #455 | `claude/youthful-allen-i8k7zb-integracion` | 23; +3.154 / −14 | Track28 Backend. Depende de la rama intermedia; revisar ejemplos ejecutables y fixtures. |
| #450 | `claude/youthful-allen-i8k7zb-integracion` | 23; +3.354 / −14 | Track26 Git. Depende de la rama intermedia y modifica catálogo, glosario, lecciones y preguntas. |
| #461 | `claude/youthful-allen-i8k7zb-integracion` | 24; +1.816 / −1 | Componentes UI y gráficos. Mergeable respecto a la rama intermedia, no aceptado en master; exige revisión de accesibilidad, responsive y regresión visual. |

**Lectura de mergeabilidad:** #485 y #486 apuntan directamente a master y GitHub los marca mergeable; #481, #473, #474, #475 y #476 apuntan a master pero no son mergeables; #450/#453/#455/#459/#461/#462/#463/#465/#468 apuntan a la rama intermedia. El estado mergeable de estos últimos no permite fusionarlos a master ni trasladarlos sin reconciliar su ancestro.

### Solapamientos y residuos mezclados con cambios de producto

1. **Catálogo común:** los PR de contenido modifican `content/curriculum/tracks.json`, `frontend/src/lib/catalog.ts`, glosario, lecciones, preguntas y, en varios casos, `docs/ARCHITECTURE.md`, `docs/AUTONOMOUS_STATE.md` y `docs/CATALOGO_MAESTRO.md`. No se deben fusionar como ramas completas; hay que producir un único delta ordenado para cada archivo compartido.
2. **Tracks duplicados:** #481 contiene versiones de Track07, Track16 y Track21 que también aparecen en #473, #475 y #474. Para Track21, #474 declara reemplazar #464; la variante de #481 no debe prevalecer automáticamente.
3. **Artefactos de QA:** #481 contiene resultados `out/*.json` del piloto de lecciones; #462 y #468 contienen carpetas `*_wip`. Deben inspeccionarse y clasificarse como evidencia histórica, harness reproducible o basura; no deben copiarse a runtime por patrón ni eliminarse antes de preservar evidencia relevante.
4. **UI:** #461 es un paquete visual distinto. No se incorpora junto al contenido hasta verificar que no rompe tokens, accesibilidad, responsive ni el diseño ya aceptado.
5. **Dependencias:** #485 y #486 se revisan como un bloque de supply chain, con instalación limpia y suites completas. El éxito de una vista previa de Pages no valida el backend ni las dependencias.

### CI sobre el head vigente de #488

El workflow asociado al SHA `ef7c0020e38d5327d96842846eeaba04fb6191ba` es el run [46144725276](https://github.com/Neopram/whetzy/actions/runs/46144725276). GitHub informa cuatro jobs completados con conclusión `failure` (`backend`, `frontend`, `e2e`, `android`), pero el detalle de jobs devuelve `steps=null` y no ofrece logs de comandos. Por tanto:

- no hay evidencia de que pytest, Vitest, TypeScript, lint, build, E2E, Android ni migraciones hayan comenzado;
- no se debe registrar PASS ni fallo funcional de esas suites;
- el estado se clasifica como **CI sin evidencia ejecutable / bloqueo pre-runner**, con causa raíz de asignación aún no determinada.

No se puede validar W0/W1–W6 sobre ese run. El nuevo push deberá generar un run utilizable o se deberá resolver el acceso/disponibilidad del runner antes de continuar con la aceptación.

## 24. Mapa maestro: series históricas → oleadas W0–W7

Las series e IDs históricos se conservan. Esta tabla solo agrupa sus dependencias en un orden ejecutable; **no cambia estados del ledger, no crea DONE y no reemplaza ADRs ni decisiones del Owner**.

| Oleada | Series/ítems existentes que ordena | Resultado para Whetzy |
|---|---|---|
| **W0 · Verdad y consolidación** | Serie 41 (documentación); guards `check_docs.py` y `ledger.py check`; inventario, PR map y discrepancias de los planes | Un solo mapa de ejecución, índices coherentes, estados derivados del ledger y una cola de integración sin referencias obsoletas. |
| **W1 · Integridad y seguridad de plataforma** | 55.1–55.4; 42.13; bloqueos de auth, sesiones y admin relacionados con 30/39; 50.3 cuando afecte permisos/visibilidad de proyectos | Estados de cuenta, sesiones/2FA, acciones admin auditadas, pagos con idempotencia, controles multi-worker y autorización consistente. |
| **W2 · Motor académico y evidencia** | 42.1, 42.7, 42.8; 43.6; 49.4 cuando dependa del estado del alumno; 51.4; 52.6; 55.11–55.14 | BKT/FSRS/Elo/placement verificables, calibración solo con muestras válidas, prerrequisitos, progreso persistente y perfil de evidencia que distingue observación de estimación. |
| **W3 · Contenido y evaluación** | Serie 37.6; 40.10; 55.12–55.13 y 55.16; PRs de tracks de §23 | Catálogo coherente, contenido fiel a fuentes y licencias permitidas, ejercicios ejecutables cuando corresponda, ES/EN completos y evaluación pedagógica adversaria. |
| **W4 · Experiencia integral del alumno** | 40.2–40.4; 49.4; 50.2, 50.3, 50.5, 50.6; 52.2, 52.4–52.7; 53.9–53.18 | Landing, onboarding, Hoy, rutas, lección, quiz, simulacro/examen, progreso, perfil, catálogo, social y diseño adaptativo accesible en móvil/escritorio. |
| **W5 · Tutor y ayuda contextual** | 40.5–40.6; 50.4; partes pedagógicas de 55.9/55.15 | Tutor con contexto verificable, acciones dentro de esquema, privacidad, cuota/coste/latencia medibles y experiencia ES/EN; Pro Max conserva tutor ilimitado según la decisión comercial. |
| **W6 · Operación, métricas y economía** | 54.1–54.6; 55.5–55.10; 40.7–40.9; partes de 50.6 | Command Center alimentado por métricas definidas y eventos, alertas, coste tutor, referidos/economía y comunidad/grupos solo con evidencia y decisiones pendientes resueltas. |
| **W7 · Release, rendimiento y expansión controlada** | 42.3, 42.10; 40.11–40.13; 55.17; gates de seguridad, accesibilidad, performance, backup/restore y post-deploy | Release reproducible, runtime browser-only, Android/iOS probados, medición frente a competidores con datos demostrables y contratos futuros sin construir productos no autorizados. |

### Interpretación y límites del mapa

- Los ítems pueden cruzar oleadas cuando una función depende de otra; la aceptación de una oleada no implica que todos sus ítems queden DONE.
- 40.13 es la puerta de comparación competitiva: cualquier «mejor que» requiere evidencia ejecutable o fuente pública fechada, nunca copy de marketing no probado.
- 54.3–54.6 están HUMAN-BLOCKED en el ledger por falta de fuentes/decisiones; esta tabla no las desbloquea.
- 55.3, 55.8, 55.10, 55.13, 55.15 y 55.16 mantienen sus dependencias y decisiones Owner; no se sustituyen por implementación técnica unilateral.
- El cierre de W7 exige CI ejecutada en SHA final, revisión independiente, staging y pruebas de recuperación; mergeable, previews y tests escritos no son release gates.
- Los estados actuales siguen viviendo en `docs/AUTONOMOUS_STATE.md`; el detalle histórico en `docs/STATUS.md` no se reescribe hacia atrás.

**Siguiente orden:** cerrar W0 con ejecución real de guards y revisar el runner; después avanzar por W1/W2/W3 en bloques pequeños sobre #488, sin arrastrar PRs de contenido ni dependencias hasta su validación.


## 25. Corrección del diagnóstico S-6 y cobertura de bloqueo por cuenta — 2026-11-28

La inspección comparativa del archivo `backend/app/core/security.py` encontró que el blob SHA en `master` y en la rama #488 es idéntico: `b09b70b6572e6399b194a9c7e36468d63b5c0226`. Por ello, no se debe atribuir esta lógica como una implementación nueva de #488 ni mantener el diagnóstico anterior de que el bloqueo solo existe por pareja email/IP.

### Comportamiento real del código de referencia

- Conserva el umbral por pareja correo+IP: 5 fallos en 15 minutos, con backoff exponencial.
- Además, `_account_locked` cuenta fallos de la cuenta en conjunto desde su último acceso correcto, incluso si se distribuyen entre IPs diferentes.
- El umbral agregado es 20 fallos; el backoff crece exponencialmente con tope de 60 segundos.
- Una IP con acceso correcto dentro de los últimos 30 días queda exenta del bloqueo agregado, para reducir el riesgo de que un tercero bloquee a una víctima desde una red conocida/compartida. El bloqueo por pareja correo+IP sigue aplicando.
- Es un mecanismo de ralentización progresiva, no un bloqueo permanente ni una defensa completa contra todo abuso. No se debe presentar como protección absoluta.

### Cobertura de regresión añadida a la rama #488

En `backend/tests/test_auth_hardening.py` se añadieron tres pruebas:
1. 19 fallos desde IP distintas no activan el umbral agregado; el vigésimo sí activa el backoff.
2. Un login correcto desde otra IP reinicia la ventana agregada.
3. Una IP que tuvo un login correcto reciente queda exenta del bloqueo agregado, según el contrato deliberado.

**Estado:** tests escritos en el HEAD de la rama; no ejecutados de forma verificable. La CI no ha proporcionado aún pasos/logs reales. No se cambia el estado S-6 del ledger ni se declara cerrado hasta que las pruebas pasen en un runner y se revise el riesgo residual de concurrencia y abuso distribuido.


## 26. Estado del HEAD después de corregir S-6 — 2026-11-28

| Elemento | Valor |
|---|---|
| HEAD de referencia antes de añadir este corte | `3a4001ac510b15fc4efd10d6ed5d2517f4f3a4da` (el HEAD posterior queda registrado en los metadatos de #488) |
| Base `master` | `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| Comparación en ese corte | 174 commits por delante, 0 por detrás |
| Diff en ese corte | 56 archivos; +3.275 / −192 |
| Cambios recientes | §23–§26 de esta reconciliación, avisos de vigencia en índices/planes, 3 pruebas nuevas de bloqueo de cuenta y corrección de S-6 |
| Estado | OPEN, DRAFT, mergeable en Git; no fusionado ni desplegado |

El run asociado al HEAD de referencia de esta sección es `46147711356`, sobre `0d948d038a4f450e49f6a5819105756018914ca6`. Los cuatro jobs (`backend`, `frontend`, `android`, `e2e`) terminan con `failure` y `steps=null`; no hubo comandos ejecutados ni logs funcionales recuperables. En este corte, el HEAD siguiente aún no tiene resultado CI verificable.

**Consecuencia:** la nueva cobertura S-6 está escrita pero no ejecutada; W0 y W1 siguen sin aceptación. El diff continúa limpio respecto de `master` (0 commits detrás), pero la ausencia de CI funcional impide solicitar fusión, desplegar o cerrar cualquier oleada.


## 27. Higiene del árbol Git — resultado del corte 2026-11-28

La inspección recursiva del árbol del HEAD de referencia `544431391d08c56fa8e493a6666b8e2b00d52273` devolvió 5.386 entradas (4.980 blobs, 406 directorios) sin truncamiento. No encontró patrones de cachés/builds/logs/temporales comunes. Los 14 blobs de cero bytes son marcadores de paquete Python y `.gitkeep`. Los archivos grandes (especificación Command Center y vídeos entregados de marketing) tienen uso documentado.

Se conservaron los directorios WIP y salidas `out/` de QA, incluyendo el piloto Sonnet que no superó su criterio y el lote G1 de 1.168.789 bytes. Se conservó `scripts/placeholder_known.json` porque el checker del banco lo consume para hacer cumplir la política decreciente de preguntas de relleno. No se identificó basura que fuera seguro borrar.

`frontend/.env.production` contiene solo `VITE_API_URL` y `VITE_FEEDBACK_EMAIL`; el `.env.example` se inspeccionó como plantilla. Algunos scripts WIP revisados no mostraron patrones obvios de secretos. **Esto no es un escaneo integral de secretos**: antes del release hacen falta secret scanning, análisis de dependencias/licencias y revisión de binarios/archivos no inspeccionados en un runner real. No se borraron archivos.


## 28. Corrección de evidencia por dominio — ADR-63 / ADR-81 — 2026-11-28

La inspección cruzada encontró que las bandas de preparación agregadas contaban `answers` (todas las fuentes) para el umbral de siete respuestas, mientras ADR-81 #8 determina que solo práctica desbloquea la banda; las marcas pueden seguir sumando duelos y otras fuentes (H.65). La lógica por skill ya cumplía esa regla (`practice_attempts`); el contrato de readiness por dominio no exponía el contador separado.

En #488 se actualizó:
- `backend/app/schemas/exam.py`: `DomainReadiness.practice_answers`.
- `backend/app/api/v1/endpoints/exams.py`: agrega `UserSkillState.practice_attempts` sin alterar los totales `answers/correct`.
- `frontend/src/services/api.ts`: contrato explícito.
- `frontend/src/lib/evidenceBand.ts`: banda de dominio exige `practice_answers >= 7`; si falta el campo, falla cerrado.
- `ReadinessScreen.tsx` y `ExamMap.tsx`: anillo/relleno usan práctica, las marcas visibles conservan el total.
- ES/EN de `common.json`: copy distingue respuestas de práctica.
- `HomeScreen.tsx` comparte el helper actualizado, así no da banda por actividad no práctica.

Pruebas nuevas/actualizadas:
- Backend: contrato API con 9 respuestas totales, 6 correctas y solo 2 de práctica.
- Frontend: bandas para 0/6/7 prácticas, actividad total de 20 respuestas no prácticas, banda insuficiente y mapa sin relleno por duelos/placement.
- Se preservan las marcas de todas las fuentes.

La propiedad B.11 `ready_for_simulacro` y `DomainReadiness.ready` no se modifican: expresan el umbral BKT de preparación, no la puerta de evidencia de práctica; no se cambia su semántica sin autorización explícita. Los nuevos tests están escritos, no ejecutados; el CI aún presenta jobs pre-runner sin pasos.


## 29. Estado consolidado de la rama integradora — 2026-11-28, 15:10 (Europe/Athens)

| Elemento | Valor |
|---|---|
| Base master | ea3e11b59f472bb0e8842dd56ab1f740af5a4855 |
| HEAD previo a este corte | 39eebe10e23b55a78d5a859f2eb8025aa05aa9f8 |
| PR vehículo | #488, OPEN + DRAFT, mergeable en Git, no fusionado/no desplegado |
| Comparación contra master antes de este corte | 224 commits por delante, 0 por detrás |
| Diff antes de este corte | 82 archivos; +3.633 / −252 |
| Cola | 16 PRs abiertos siguen fuera del diff, pendientes de validación individual y curación de contenido |

### Trabajo agregado a esta rama desde el corte anterior

- W0: plan total reconciliado con W0–W7; planes de octubre marcados históricos; índice documental y mapa de PR actualizados; benchmark oficial competitivo con fecha; limpieza del árbol y retención de artefactos WIP/QA documentadas.
- W1: regresiones de lockout agregado entre IPs; GuardedProvider rechaza daily_limit < 0 para evitar que un error de configuración interprete un negativo como sin techo; prueba de guard añadida.
- W2: readiness por dominio separa answers/correct de practice_answers; bandas, anillo, mapa, Hoy y marcas accesibles exigen las siete respuestas de práctica según ADR-81; actividad de duelos/placement sigue visible pero no desbloquea evidencia. B.11 ready_for_simulacro no se cambia.
- Tests: se añadieron/ajustaron pruebas backend y frontend de los comportamientos anteriores, mocks de landing/UI Kit y fixtures tipadas.

### CI sobre el HEAD observado

Run [46150008032](https://github.com/Neopram/whetzy/actions/runs/46150008032), asociado a 39eebe10e23b55a78d5a859f2eb8025aa05aa9f8, terminó en failure en cuatro jobs: backend, frontend, android, e2e. El API devuelve steps=null en los cuatro; la duración total fue aproximadamente tres segundos. En cortes anteriores el detalle expuso runner_id=0 y nombre de runner vacío. Esto apunta a un fallo previo a ejecutar comandos, no acredita fallo funcional de pytest/Vitest/build. No hay PASS verificable.

### Puertas que siguen bloqueando aceptación

1. Recuperar una ejecución de GitHub Actions con runner real y logs/steps.
2. Correr guards de docs/ledger/licencias, pip-audit/npm audit, Alembic fresh DB, Ruff/mypy/pytest (incluido slow), tsc/oxlint/Vitest/build/prerender/bundle/no-third-party/Pyodide/i18n, Playwright/E2E y build Android.
3. Resolver los fallos funcionales que revele la primera ejecución real; reejecutar sobre un HEAD final y registrar resultados con SHA.
4. Curar e integrar contenido/UI/deps de los 16 PR restantes tras revisar fuentes/licencias, duplicados, contratos y dependencias de rama intermedia.
5. Completar auditoría integral de secretos/licencias, staging, backup/restore, performance/accesibilidad y revisión independiente antes de release.

**Estado de olas:** W0 documental completada en la rama pero pendiente de sus guards ejecutados; W1 y W2 tienen cambios parciales con tests no ejecutados; W3–W6 parciales o por iniciar según su ledger; W7 release bloqueada. Ningún estado del ledger se fuerza a DONE. No se fusiona ni despliega.


### Nota de cierre del corte §29

El run 46150008032 devolvió los cuatro jobs con conclusión failure y steps=null; no se ejecutó ninguna suite. El problema de asignación de runner sigue sin resolverse. La PR sigue abierta como draft; se mantiene bloqueada la fusión y cualquier despliegue. Los números de la tabla son el snapshot anterior al propio commit de este apartado.


## 30. Diagnóstico de pre-ejecución y HEAD documental final de este corte — 2026-11-28

| Elemento | Valor |
|---|---|
| HEAD actual de la rama #488 | 34b6c8fc45635648f46c6facbda164c043dfb217 |
| Comparación contra master | 225 commits por delante, 0 por detrás |
| Diff | 82 archivos; +3.638 / −252 |
| Repo | Privado (confirmado por metadatos de GitHub) |
| Último run con jobs consultables | 46150008032, sobre el HEAD anterior 39eebe10e23b55a78d5a859f2eb8025aa05aa9f8 |
| Logs de los cuatro jobs | GitHub devuelve 404 BlobNotFound; no hay artefacto de log |
| CI para HEAD 34b6c8f | No se devolvió un run asociado verificable al consultar su SHA |

### Interpretación

La API devuelve cuatro jobs ya concluidos como failure con steps=null; las ejecuciones anteriores registraron runner_id=0, runner_name vacío y duración de aproximadamente 2–3 segundos. Los logs de backend, frontend, Android y E2E responden BlobNotFound. Esto confirma que no se ejecutaron pasos observables del workflow; no prueba un fallo de código.

GitHub Community reporta casos comparables de jobs privados que se rechazan antes de asignar runner. Entre las causas que deben verificarse están minutos de Actions/cuota y spending budget, políticas de Actions del repositorio/organización, restricciones de hosted runners y anotaciones del check. **No se ha podido obtener el texto de anotación ni inspeccionar la facturación/configuración de Actions**, así que la causa raíz queda UNKNOWN; no se debe concluir que la cuota está agotada ni que GitHub tiene una incidencia general. Procedimiento del Owner: abrir el run, revisar annotations/check summary; comprobar Settings → Actions → General y Settings → Billing and licensing → Usage/Budgets; si no aparece el motivo, escalar a GitHub Support con run 46150008032, los cuatro job IDs y el timestamp UTC.

### Estado de aceptación

La rama #488 sigue abierta y draft, mergeable en Git, sin fusión ni despliegue. Los tests añadidos en W1/W2 son código de prueba escrito, no evidencia ejecutada. No hay PASS/FAIL funcional atribuible a las suites. La primera acción de la siguiente sesión debe ser resolver el bloqueo de Actions y ejecutar todo sobre un SHA único; mientras no exista runner, no avanzar a release ni cambiar estados del ledger a DONE.


## 31. Corte de reconciliación de cola y evidencia — 2026-11-28, revisión actual

> Este apartado supersede los snapshots numéricos de §§21–23, 26, 29 y 30 para el estado de GitHub observado en esta revisión. Esos apartados permanecen como historial del proceso. No se modifican retrospectivamente.

### 31.1 HEAD y estado real de #488

| Elemento | Valor observado |
|---|---|
| PR integrador | #488 — `feat/whetzy-reconciled-transform-2026-11-28` → `master` |
| Estado | OPEN + DRAFT; `mergeable=true`; no fusionado ni desplegado |
| Base SHA | `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| HEAD SHA | `467b061ce497e13e8e6a99f4472415596a4cbc0a` |
| Comparación | 244 commits por delante, 0 por detrás de `master` |
| Diff | 89 archivos; +3.846 / −274 |
| PRs adicionales | 16 PRs abiertos fuera del diff de #488 |

La descripción anterior de #488 y varios snapshots anteriores conservaban HEAD `57d2911e…`, 82 archivos y cifras anteriores. Esos datos quedan obsoletos para este corte. La rama sigue siendo la única integradora; no se cambia la base ni se toca `master`.

### 31.2 Estado de los 16 PRs aún no integrados

| PR | Rama/base observada | Diff | Mergeabilidad observada | Disposición en este corte |
|---|---|---:|---|---|
| #486 | dependabot Python → master | 1 archivo; +7/−7 | Sí | Retener hasta instalación limpia, pip-audit, suites backend y smoke auth/ORM. |
| #485 | dependabot npm → master | 2 archivos; +138/−131 | Sí | Retener hasta npm ci, audit, typecheck, lint, Vitest, build y pruebas Capacitor. |
| #481 | integration/all-prs → master; base antigua `147ff717…` | 178; +18.607/−453 | No | Rama divergida; 31 commits ahead y 272 behind respecto a #488. No importar en bloque. |
| #476 | claude/nube-track30 → master; base `bac16940…` | 21; +3.360/−14 | No | Bloqueado por procedencia/licencia CC BY-SA y similitud señaladas en el PR. No importar. |
| #475 | claude/python-track16 → master; base `bac16940…` | 47; +6.397/−10 | No | Duplicado parcial de Track16 en #481; elegir una sola versión tras QA. |
| #473 | claude/web-track07 → master; base `bac16940…` | 17; +1.840/−15 | No | Duplicado parcial de Track07 en #481; reconciliar una sola versión. |
| #474 | claude/python-track21b → master; base `bac16940…` | 31; +3.824/−10 | No | Variante v2 que reemplaza #464; comparar con Track21 de #481 y mantener una sola. |
| #463 | claude/nube-track22 → rama intermedia | 22; +3.371/−15 | Sí, respecto a rama intermedia | No es mergeable contra master. QA de fuente, IDs y Azure. |
| #468 | claude/cert-track13 → rama intermedia | 30; +3.627/−15 | Sí, respecto a rama intermedia | No es mergeable contra master. WIP QA fuera de runtime; revisar scripts/fuentes. |
| #465 | claude/web-track29 → rama intermedia | 22; +3.147/−14 | Sí, respecto a rama intermedia | No es mergeable contra master. QA de contenido y contratos. |
| #461 | claude/practical-gates-2ojclq → rama intermedia | 24; +1.816/−1 | Sí, respecto a rama intermedia | No es mergeable contra master. UI por separado, con accesibilidad/responsive/regresión visual. |
| #462 | claude/cert-track23 → rama intermedia | 30; +3.544/−15 | Sí, respecto a rama intermedia | No es mergeable contra master. WIP QA fuera de runtime; revisar scripts/fuentes. |
| #459 | claude/python-track20 → rama intermedia | 32; +3.841/−11 | Sí, respecto a rama intermedia | No es mergeable contra master. Revisar ejecución, referencias y fixtures. |
| #453 | claude/web-track27 → rama intermedia | 21; +3.111/−15 | Sí, respecto a rama intermedia | No es mergeable contra master. QA NoSQL, fuentes y catálogo. |
| #455 | claude/web-track28 → rama intermedia | 23; +3.154/−14 | Sí, respecto a rama intermedia | No es mergeable contra master. QA Backend, SQL y fixtures. |
| #450 | claude/web-track26 → rama intermedia | 23; +3.354/−14 | Sí, respecto a rama intermedia | No es mergeable contra master. QA Git, glosario y excepciones de acentos. |

La etiqueta `mergeable=true` de los PR dirigidos a la rama intermedia solo describe el estado respecto a esa base. No significa que estén listos para integrarse a `master` o a #488.

### 31.3 Solapamientos concretos y estrategia de importación

La comparación de rutas de los 16 PRs muestra solapamientos, no una colección de deltas independientes:

- `content/curriculum/tracks.json` aparece en #481 y en 12 PRs de contenido adicionales.
- `frontend/src/lib/catalog.ts`, `docs/ARCHITECTURE.md`, `docs/AUTONOMOUS_STATE.md` y `docs/CATALOGO_MAESTRO.md` se repiten en la mayoría de los PRs de contenido.
- `backend/tests/content/exec_reference_solutions.json` se modifica en #481 y en siete PRs más; `sql_exec_reference_fills.json` se modifica en #481, #459 y #455.
- Track07 se repite entre #481 y #473; Track16 entre #481 y #475; Track21 entre #481 y #474. No se admiten ambas variantes simultáneamente sin comparación semántica y de IDs.
- De las 178 rutas de #481, 10 también están en #488 y 168 no. Que haya 168 rutas distintas no implica que deban copiarse: la rama completa está 272 commits por detrás de #488.
- #481 incluye 40 salidas `scripts/content_qa/piloto_lecciones_sonnet_v2/out/*.json`. #462 y #468 incluyen carpetas `*_wip` con scripts de QA. Se conservan como evidencia/harness hasta documentar su propósito, reproducibilidad y política de retención; no se incorporan al runtime por defecto ni se borran por nombre.
- #476 continúa excluido: su propia revisión de integración identifica fuentes Wikipedia CC BY-SA y una paráfrasis muy cercana. Debe reemplazarse por material con licencia permitida antes de considerarlo para Whetzy.

El cuerpo de #481 informa una ejecución local previa de suites y conteos de tests. Ese informe es una declaración de su autor para otra cabeza de código; no se considera evidencia ejecutada en el SHA de #488 ni sustituye la CI actual. Ningún test local se ha ejecutado desde esta sesión porque no hay checkout ejecutable del repositorio en este entorno.

**Método de consolidación:** extraer deltas por track/feature, no fusionar ramas antiguas completas; reconstruir una sola versión de los archivos compartidos; validar procedencia, SPDX, IDs, ES/EN, lecciones, glosario, preguntas y sandbox; ejecutar toda la puerta sobre el SHA resultante. Solo entonces retirar la duplicidad de los PR fuente con trazabilidad y autorización del Owner.

### 31.4 CI actual y límite de verificación

El run asociado al HEAD `467b061ce497e13e8e6a99f4472415596a4cbc0a` es [46151194629](https://github.com/Neopram/whetzy/actions/runs/46151194629). Los jobs `backend`, `frontend`, `e2e` y `android` terminaron con conclusión `failure`; cada uno devuelve `steps=[]` en la consulta de jobs. No hay evidencia de comandos ejecutados.

Por tanto, el estado no es ni PASS ni un fallo funcional de pytest/Vitest/build/E2E. Es **fallo de CI pre-ejecución, causa raíz aún desconocida**. El último corte verificable del código sigue sin:
- ejecución de guards de docs, ledger y licencias;
- instalación/auditoría de dependencias;
- migración Alembic fresh DB y pruebas PostgreSQL multi-pool;
- pytest/Ruff/mypy y Vitest/TypeScript/lint/build;
- Playwright/E2E, Android/iOS, rendimiento, accesibilidad y restauración.

El siguiente requisito externo es que el Owner revise las anotaciones del run y Settings → Actions / Billing & licensing; esta conexión no permite leer esos detalles ni la facturación. No atribuir el problema a cuota agotada ni modificar la configuración de Actions sin conocer la causa.

### 31.5 Estado por oleada al cierre de este corte

| Oleada | Estado honesto | Bloqueo para aceptación |
|---|---|---|
| W0 · Verdad documental y consolidación | Documentación reconciliada en rama; guards no ejecutados | Ejecutar check_docs, ledger y checker de licencias sobre SHA final; actualizar el registro de PRs tras cada slice. |
| W1 · Integridad y seguridad | Parcial; migración, controles compartidos y pruebas escritas | CI con runner, Postgres real, dos pools/workers, pruebas anti-replay/rate-limit y smoke auth. |
| W2 · Motor y evidencia | Parcial; correcciones defensivas y práctica separada de actividad total | Suite, contratos API/UI y pruebas de regresión; calibración solo con datos válidos. |
| W3 · Contenido y evaluación | En curación; PRs abiertos no importados | Fuente/licencia, IDs, unicidad, completitud bilingüe, sandbox y revisión adversaria por track. |
| W4 · Experiencia integral | Parcial; cambios de evidencia/readiness incorporados | Vitest, typecheck, build, accesibilidad, responsive y E2E. #461 se evalúa como slice aparte. |
| W5 · Tutor | Parcial/pendiente de validación operacional | Límites y telemetría por usuario, coste/latencia, privacidad y regresiones. |
| W6 · Operación, métricas y economía | Parcial; Metric Registry inicial y cola de jobs incompleta | Linaje, tests de integración y resolución explícita de handlers/decisiones Owner. |
| W7 · Release | BLOQUEADA | CI real en SHA final, staging, backup/restore, seguridad, performance, smoke post-deploy y autorización Owner. |

**No se ha declarado DONE para ninguna oleada por esta actualización.** La cuenta del ledger de serie 55 (0/17 DONE en el snapshot de ledger consultado) sigue siendo una cuenta de esa serie, no el porcentaje de W0–W7 ni de toda la aplicación.

### 31.6 Próxima secuencia ejecutable

1. Corregir metadatos/índices obsoletos y conservar las fotografías antiguas como historia.
2. Inspección focal de W1/W2: shared controls, migración, rate limiter, admin auth y readiness; añadir pruebas de los casos que no estén cubiertos.
3. Separar PR #481 en slices: primero cambios de seguridad/backend sin catálogo; después tracks 07/16/21 deduplicados; a continuación los tracks sin duplicados y la UI; por último dependencias.
4. Cada slice se incorpora a #488 solo con diff revisado, gates reales y resultado reproducible en SHA.
5. W7 no empieza como despliegue hasta cerrar CI, staging y controles de recuperación. No se cambia `master`, producción, Railway, Cloudflare ni WI.

Este corte no modifica datos de alumnos, secretos, infraestructura, `master` ni el repositorio de WI. Tampoco cierra PRs fuente ni declara una fusión.



## 32. Corte actualizado de preservación, PRs y árbol — 2026-11-28

> **Este apartado supersede los valores numéricos de §§31.1, 31.3, 31.4 y 31.5 para el snapshot consultado a las 14:35:42 UTC.** Las secciones anteriores se mantienen como registro de auditoría. El corte describe el HEAD anterior a este commit documental; no es una declaración sobre el HEAD que resulte después de guardarlo.

### 32.1 Estado comprobado de #488 antes de este corte documental

| Elemento | Valor |
|---|---|
| PR integrador | #488 — `feat/whetzy-reconciled-transform-2026-11-28` → `master` |
| Estado | OPEN + DRAFT; `mergeable=true`; no fusionado ni desplegado |
| Base SHA | `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| HEAD SHA | `80fc9dabca9cecd8727a47a14b47882f507f5f93` |
| Comparación contra master | **280 commits por delante, 0 por detrás** |
| Diff | **105 archivos; +4.416 / −457** |
| PRs adicionales | **16 PRs abiertos fuera del diff de #488** |

El cuerpo del PR y los cortes 31.1/31.3 aún mostraban el estado anterior (HEAD `467b061c…`, 244 commits ahead y 89 archivos). Esos valores quedan históricos. No se toca `master`, no se cambia la base del PR y no se cierra ningún PR fuente.

### 32.2 Estado real de CI para ese HEAD

Run [46155292316](https://github.com/Neopram/whetzy/actions/runs/46155292316), CI run **#2262**, asociado exactamente al HEAD `80fc9dabca9cecd8727a47a14b47882f507f5f93`.

| Job | Conclusión | Runner | Pasos |
|---|---|---:|---:|
| backend | failure pre-ejecución | `runner_id=0`, sin nombre | 0 |
| frontend | failure pre-ejecución | `runner_id=0`, sin nombre | 0 |
| e2e | failure pre-ejecución | `runner_id=0`, sin nombre | 0 |
| android | failure pre-ejecución | `runner_id=0`, sin nombre | 0 |

Los cuatro jobs comenzaron y terminaron en aproximadamente 1–2 segundos y devuelven `steps=[]`. Esto no demuestra un fallo de pytest, Vitest, TypeScript, Playwright, build ni Android: los comandos no llegaron a ejecutarse. Tampoco es PASS. La causa raíz de asignación de runner sigue UNKNOWN; esta conexión no permite inspeccionar billing/spending budget ni las anotaciones administrativas necesarias para atribuirla.

### 32.3 Reconciliación actual de la rama #481

La comparación directa entre el HEAD de #488 (`80fc9dab…`) y #481 (`55a78b3c…`) devuelve:

- #481: 178 archivos, +18.607 / −453; 47 commits desde su base registrada.
- Comparación #488 → #481: **31 commits exclusivos de #481 y 308 commits de #488 que faltan en #481**; estado divergido.
- GitHub mantiene `mergeable=false` para #481.
- **22 rutas** aparecen en ambos diffs; las otras 156 rutas de #481 no figuran en el diff de 105 archivos de #488.

La intersección de rutas no demuestra que las modificaciones sean equivalentes: los hunks y su contexto pueden divergir. Tampoco los 156 paths exclusivos son automáticamente importables. #481 sigue siendo material fuente para extraer por slices, no una rama que deba fusionarse completa.

### 32.4 Estado de los 16 PR fuente

La consulta actual confirma los mismos 16 PR abiertos fuera de #488:

| Grupo | PRs | Estado y tratamiento |
|---|---|---|
| Dependencias desde master | #485 npm; #486 Python | Ambos abiertos y mergeable respecto a master. No validados: mantener separados hasta instalación limpia, auditoría de supply chain y suites frontend/backend. |
| Integración antigua | #481 | Abierto, draft, no mergeable; extraer cambios selectivos, nunca mergear en bloque. |
| Contenido sobre base antigua `bac16940…` | #473 Track07; #474 Track21 v2; #475 Track16; #476 Track30 | No mergeables en su estado actual. #473/#475/#474 se solapan con tracks presentes en #481; elegir una versión por track mediante comparación semántica y de IDs. #474 reemplaza #464. #476 permanece bloqueado por la alerta de procedencia/licencia registrada en el PR y §31; no importar hasta resolverla. |
| Contenido/UI sobre rama intermedia `claude/youthful-allen-i8k7zb-integracion` | #450, #453, #455, #459, #461, #462, #463, #465, #468 | Su mergeabilidad positiva se refiere a esa rama intermedia, no a master ni a #488. Extraer por archivos funcionales; recalcular cifras y metadatos compartidos desde la rama integradora. #461 es un slice UI con puertas de accesibilidad y regresión visual. #462/#468 contienen herramientas WIP de QA que deben mantenerse fuera del runtime. |

La inspección de los patches confirma que varios PR editan `content/curriculum/tracks.json`, `frontend/src/lib/catalog.ts`, `docs/ARCHITECTURE.md`, `docs/AUTONOMOUS_STATE.md`, `docs/CATALOGO_MAESTRO.md` y fixtures compartidas. #450, #453, #455, #459, #462, #463, #465, #468, #473, #474, #475 y #476 no se incorporan por simple merge de rama. Los archivos compartidos se regeneran una sola vez tras elegir y validar cada slice. No se considera que «aparecer en el inventario de PR» equivalga a estar incluido en #488.

### 32.5 Auditoría estática del árbol actual de #488

Lectura recursiva del árbol Git del SHA `80fc9dab…` (`truncated=false`):

| Comprobación | Resultado |
|---|---:|
| Entradas del árbol | 5.388 |
| Archivos rastreados | 4.982 |
| Markdown en todo el repo | 296 |
| Markdown bajo `docs/` | 246 |
| Markdown vivo elegible para índice, según la regla de `check_docs.py` | 155 |
| Markdown vivo elegible no indexado en README o inventario | **0** |
| Archivos de cero bytes | 14 |
| Residuos por patrón temporal/cache (`.tmp`, `.bak`, `.orig`, `.rej`, `.log`, `.swp`, `.pyc`, `__pycache__`, `node_modules`, `dist`, `coverage`) | **0 detectados** |
| Archivos en rutas `out/`, `outputs/`, `results/`, `resultados/` | 287 |

Los 14 archivos vacíos son 13 `__init__.py` de paquetes Python y un `.gitkeep` que conserva una carpeta. Ninguno se elimina. Las 287 salidas son datos/resultados de QA y contenido; se preservan hasta comprobar referencias, reproducibilidad y política de retención. La búsqueda por patrones no prueba que cada resultado sea necesario, pero el nombre de una carpeta tampoco prueba que sea basura.

**Límites:** la lectura cubre objetos rastreados por Git en ese SHA; no ve cambios sin commit del PC del Owner, ficheros ignorados, cachés locales, artefactos externos ni referencias fuera del repositorio. La ausencia de Markdown sin índice se calculó replicando la regla de descubrimiento; no equivale a haber ejecutado `python scripts/check_docs.py`. No se eliminó ningún archivo.

### 32.6 Estado de las oleadas tras este corte

| Oleada | Estado honesto | Próxima puerta pendiente |
|---|---|---|
| W0 · Verdad documental | Reconciliación estática e índices alineados para los archivos inspeccionados; **guards aún no ejecutados** | Ejecutar `check_docs.py`, `ledger.py check`, guards de licencias/enlaces y regenerar snapshot contra el SHA final. |
| W1 · Integridad y seguridad | Código, migración y tests añadidos en #488; **sin ejecución verificable** | Runner real; Postgres fresh DB; migración up/down/up; pruebas anti-replay, multi-pool, cuotas, rate-limit y auth. |
| W2 · Motor y evidencia | Cambios parciales y pruebas añadidas; **sin suite ejecutada ni calibración** | Suite backend/frontend completa, contratos API/UI y pruebas de regresión; calibración solo con cohorte válida. |
| W3 · Contenido | PRs fuente en cuarentena de curación | Procedencia/licencia, unicidad de IDs, duplicados, ES/EN, cobertura objetivo-pregunta-lección, pruebas de código y revisión adversaria por track. |
| W4 · Experiencia integral | Mejoras de readiness en #488; UI #461 aún separada | Typecheck, lint, Vitest, build, accesibilidad, responsive, Playwright y comparación visual. |
| W5 · Tutor | Pendiente de validación operacional integral | Privacidad, límites por usuario, cuota/coste, latencia, fallback y pruebas de regresión. |
| W6 · Operación, métricas y economía | Registry inicial y cambios parciales; handlers/lineage no aceptados | Integración de jobs, idempotencia, trazabilidad, métricas con definición y pruebas; resolver bloqueos/decisiones Owner. |
| W7 · Release | **BLOQUEADA** | CI real sobre SHA definitivo, staging, backup/restore, seguridad, performance, smoke post-deploy y autorización explícita. |

La serie 55 mantiene su propio ledger y sus 17 criterios. Su recuento no sustituye W0–W7 ni mide por sí solo el producto completo. Ninguna oleada se marca DONE en este corte.

### 32.7 Orden de continuación sin pérdida de trabajo

1. Recuperar la asignación de runners o ejecutar el protocolo local completo en un checkout limpio del SHA integrador.
2. Cerrar W0 con los guards ejecutados y un snapshot regenerado; mantener `AUTONOMOUS_STATE.md` sin transiciones DONE no demostradas.
3. Inspeccionar W1/W2 contra código, migraciones, callers y tests; añadir únicamente pruebas de huecos concretos.
4. Extraer de #481 y los PR de contenido/UI slices independientes, preservando branches, resultados y documentos fuente. Una sola variante aceptada por track; ninguna ruta compartida se sobrescribe sin reconciliar el contenido.
5. Actualizar #488 como único PR de integración tras cada slice validado. Los PR fuente no se cierran ni se borran hasta verificar equivalencia del delta y registrar su destino.
6. No fusionar a master ni desplegar a Railway/Cloudflare mientras el CI no ejecute pruebas reales y no exista aprobación del Owner.

Este corte no modifica datos de alumnos, secretos, infraestructura, producción, master ni el repositorio de WI.


## 33. Extracción comprobada de la UI de #461 y actualización de gates — 2026-11-28

### 33.1 PR #461 — delta íntegramente absorbido, sin merge de rama

Se compararon los **24 archivos** modificados por #461 (`claude/practical-gates-2ojclq`, HEAD `0402bedceea2fe339b6a17bad44c601ca986878e`) contra los mismos paths en el HEAD integrador #488 `a25aceff1cf3e602a13ebb559ad59a52d43c5e3c`:

| Resultado | Archivos |
|---|---:|
| Contenido byte a byte idéntico | 21 |
| Contenido en #488 más reciente/superset | 3 |
| Paths de #461 ausentes en #488 | **0** |
| Cambios exclusivos de #461 pendientes | **0** |

Los tres paths que no son idénticos no representan trabajo perdido:
- `frontend/src/i18n/en/common.json` y `frontend/src/i18n/es/common.json`: #488 incluye 22 claves adicionales de seguimiento/progreso de Home y mejora los textos de «respuestas de práctica» frente a la versión anterior de #461.
- `frontend/src/pages/UiKitScreen.tsx`: #488 añade `practice_answers` a los cuatro dominios del ejemplo de readiness; la prueba de UI kit y los 7 tests asociados están idénticos.

Los otros 21 archivos —componentes `AvatarGroup`, `BarChart`, `DonutChart`, `LineChart`, `Pagination`, `Select`, `StatusChip`, estilos, `chartData` y sus suites— coinciden por SHA blob. No se realizó merge de la rama intermedia ni copia de archivos.

**Disposición:** #461 se considera **ABSORBIDO/SUSTITUIDO por #488**; su PR se cierra sin merge, con comentario de evidencia. Se conserva la rama y el historial de origen. Cerrar el PR fuente no elimina commits, ficheros ni revisiones, y no significa que la suite UI haya pasado: la ejecución sigue bloqueada por la asignación de runner.

### 33.2 Ajustes de pruebas W1 en el integrador

Sobre la revisión de §32 se añadieron:
- En `backend/tests/unit/test_shared_controls.py`, aserciones explícitas de que el bucket de rate limit expirado no queda almacenado y que solo queda el bucket vigente.
- En `.github/workflows/ci.yml`, un round-trip de Alembic sobre el PostgreSQL efímero de CI: `upgrade head → downgrade 20261116_skill_bkt_params → upgrade head`.
- En `backend/tests/integration/test_shared_controls_postgres.py`, cálculo del hash del bucket antes de las inserciones para que el bloque `finally` pueda limpiar datos incluso si falla una aserción a mitad de la prueba.

Estos cambios amplían las comprobaciones; **no tienen PASS ejecutado** en el HEAD que se describe debajo.

### 33.3 Snapshot tras las ampliaciones de tests

| Elemento | Valor |
|---|---|
| PR integrador | #488, OPEN + DRAFT, mergeable; no fusionado ni desplegado |
| HEAD | `a25aceff1cf3e602a13ebb559ad59a52d43c5e3c` |
| Comparación contra master | 284 commits ahead, 0 behind |
| Diff | 105 archivos, +4.529 / −457 |
| PRs fuente abiertos antes de resolver #461 | 16 |
| PR fuente absorbido y cerrado sin merge | #461 |
| PRs fuente abiertos restantes | 15 |

Run #2266 `46162764096` correspondía a ese HEAD. Los cuatro jobs terminan en failure con `runner_id=0`, runner sin nombre y `steps=[]` en 1–2 segundos. No hay evidencia de comandos ejecutados, y no es ni PASS ni fallo funcional de las suites.

### 33.4 Cola de PR fuente pendiente tras #461

Se mantienen abiertos, sin pérdida de historial:
- **Dependencias:** #485, #486.
- **Integración divergida:** #481.
- **Contenido en ramas antiguas:** #473, #474, #475, #476.
- **Contenido/UI sobre rama intermedia:** #450, #453, #455, #459, #462, #463, #465, #468.

#462 requiere además normalizar la declaración SPDX de `azure-compute-docs`: su delta propone `CC-BY` sin versión bajo marca `reusar`, mientras el guard actual exige el SPDX explícito `CC-BY-4.0` confirmado por la nota de licencia. No se modifica la rama fuente ni se importa esa entrada. #476 sigue bloqueado por la evidencia de procedencia/licencia de §31–§32.

La aprobación de contenido sigue dependiendo de `PLAN_CONTENIDO.md` §3: fuente/fragmento, licencia, redacción original, revisión adversaria, tests de contenido y recalcular cifras con `project_snapshot.py`. Los cambios de contadores globales de los PR fuente no se copian.

### 33.5 Oleadas actualizadas

- **W0:** snapshot, mapa de PR y punteros documentales reconciliados; guards aún no ejecutados en un runner.
- **W1:** ampliación de tests y round-trip PostgreSQL escritos; NOT TESTED.
- **W2:** UI #461 absorbida por equivalencia, con mejoras de strings y ejemplos en #488; tests existentes, NOT TESTED.
- **W3:** ningún lote de contenido promovido. #462 con SPDX genérico bloqueado; #476 bloqueado por procedencia; resto pendiente de QA por track.
- **W4:** slice visual de #461 ya está en #488; falta ejecutar Vitest/typecheck/build/accesibilidad/E2E.
- **W5–W6:** quedan pendientes los controles operativos y tutor descritos en §32; no declarar completados los handlers/job workflows sin rastrear callers y probarlos.
- **W7:** bloqueada por CI pre-runner, staging, backup/restore, performance, seguridad y aprobación del Owner.

No se borra ni modifica ningún archivo de contenido del piloto, ningún resultado QA, ni se fusiona/cierra otro PR fuente en este corte.


## 34. W6 — integridad transaccional del worker y límites de los handlers — 2026-11-28

### 34.1 Corrección incorporada

En el HEAD anterior a esta sección (`1fd5d0b31304df66c6a1315198f05ac7a96fb2d7`) se corrigió `backend/app/services/job_worker.py`:

Antes, ante una excepción del handler, el worker asignaba `status="failed"` y confirmaba la sesión sin revertir las escrituras previas del handler. Si este había hecho `flush()` o modificado entidades y después fallaba, el commit del job podía confirmar también esos efectos parciales.

Ahora, el camino de error:
1. conserva el ID del job reclamado;
2. ejecuta `await db.rollback()` para revertir los efectos no confirmados del handler;
3. vuelve a cargar la fila previamente reclamada;
4. la marca `failed`, registra el error y confirma únicamente ese estado.

Si la fila desapareció durante el tratamiento del error, se registra el evento y se continúa. No se convierte un fallo en un éxito.

### 34.2 Prueba de regresión añadida

En `backend/tests/unit/test_job_worker_claim.py` se añadió `test_failed_handler_rolls_back_partial_database_side_effects`: un handler modifica y hace flush del nombre de un usuario, después lanza una excepción; la prueba exige que el nombre original siga en la base y que el job figure `failed` con el error original.

La misma suite ya cubría que `send_email`, `export_csv` y `dkt_retrain` fallen honestamente como no implementados y **nunca se marquen `done`**. No se duplicó ese test ni se rellenaron stubs con respuestas ficticias.

### 34.3 Por qué no se activan aún los tres handlers

El árbol contiene servicios relacionados, pero no una integración de cola aprobada:

| Handler placeholder | Código real ya existente | Por qué no se cablea todavía |
|---|---|---|
| `send_email` | `backend/app/services/email.py`: plantillas ES/EN, Resend/SMTP/log y envío síncrono despachado a hilo | No existe productor interno de jobs ni contrato versionado de destinatario/plantilla/consentimiento/dedupe/reintento. Los endpoints y bucles actuales llaman a las funciones de servicio directamente. No crear un remitente masivo genérico. |
| `export_csv` | `backend/app/services/data_export.py` y `GET /api/v1/export/data`: exportación JSON RGPD, clasificación de tablas, exclusión de secretos y registro de solicitud | No hay contrato CSV, almacenamiento duradero, URL firmada, política de expiración ni limpieza de ficheros. La respuesta JSON actual no se reemplaza ni se simula con una ruta local efímera. |
| `dkt_retrain` | `backend/app/ml/train_dkt.py`: CLI de entrenamiento, Torch opcional y checkpoints versionados; `registry.load()` carga modelo o fallback | No existe storage persistente compartido para checkpoints, presupuesto/aislamiento de cómputo, evaluación mínima para promover modelo, lineage ni aprobación del cambio de modelo. DKT sigue siendo offline; no entrenar automáticamente con datos reales de alumnos. |

El barrido del código y el documento histórico `WHETZY_AUTOMATIONS_AND_JOBS.md` no identifican un productor interno de filas para `jobs`; el worker consume una cola que puede estar vacía. Los disparadores periódicos reales viven en `periodic_jobs_loop`, `referral_program_loop` y servicios directos. Por tanto, los placeholders quedan explícitos y fail-closed; la ausencia de jobs encolados no es una razón para inventar integraciones.

**Puerta futura W6:** definir un contrato de job por tipo, productor explícito y autorizado, idempotency key, outbox, política de retries/dead-letter, límites de carga, auditoría y storage/lineage cuando corresponda; luego implementar y probar cada tipo por separado. Los payouts y operaciones financieras siguen requiriendo decisión Owner.

### 34.4 Resultado de CI en el HEAD de esta oleada

| Elemento | Valor |
|---|---|
| PR integrador antes de esta sección | #488, OPEN + DRAFT, mergeable; no fusionado ni desplegado |
| HEAD | `1fd5d0b31304df66c6a1315198f05ac7a96fb2d7` |
| Comparación contra master | 286 ahead, 0 behind |
| Diff | 106 archivos; +4.642 / −457 |
| PR #461 | cerrado sin merge tras verificar 24/24 paths absorbidos |
| PR fuente abiertos restantes | 15 |
| CI run | [46163449356, run #2268](https://github.com/Neopram/whetzy/actions/runs/46163449356) |

Los cuatro jobs (`backend`, `frontend`, `e2e`, `android`) terminaron con `failure`, pero todos muestran `runner_id=0`, `runner_name=""` y `steps=[]`, con duración de unos dos segundos. **Ningún comando se ejecutó.** No es PASS ni demuestra fallo funcional de pytest/Vitest/build/E2E/Android. Causa raíz de provisión del runner: UNKNOWN desde la evidencia accesible.

### 34.5 Disposición de los lotes de contenido después del inventario de patches

Se preservan como PR fuente, no como una sola operación de merge:
- #450 Track26 Git/Git LFS; su nuevo registro git-lfs declara MIT.
- #453 Track27 NoSQL/MongoDB.
- #455 Track28 backend/cache/resiliencia y cambios a fixtures de referencias de ejecución.
- #459 Track20 data engineering/Airflow/ingesta.
- #462 Track23 Google Cloud; sus scripts bajo `scripts/content_qa/gcp_track23_wip/` son WIP. Su delta de `content/sources/index.json` propone `CC-BY` sin versión explícita y queda bloqueado hasta normalizar/probar procedencia, SPDX y atribución.
- #463 Track22 Azure; el registro propuesto identifica MicrosoftDocs Azure Compute con CC-BY 4.0, pero el track completo aún requiere QA pedagógico.
- #465 Track29 testing/QA.
- #468 Track13 cybersecurity; sus scripts `scripts/content_qa/sec_track13_wip/` son herramientas WIP, no runtime.
- #473 Track07 AI Engineering; los registros añadidos para Transformers/PEFT declaran Apache-2.0 y enlaces, sujetos a validación de fragmentos y preguntas.
- #474 Track21 Data Science v2; sustituye #464, no integrar ambos por separado.
- #475 Track16 Algorithms.
- #476 Track30 Product Discovery/Agile: permanece bloqueado por la preocupación de proximidad a una fuente CC BY-SA señalada en §§31–33.
- #485 npm y #486 Python: cambios de lock/dependencias pendientes de instalación limpia, auditoría de supply chain y suites.
- #481: rama integradora antigua divergida; conservar para extraer deltas por archivo/feature, nunca mergear en bloque.

Los cambios de métricas globales (`tracks.json`, `catalog.ts`, contadores en docs) se regeneran desde el catálogo consolidado después de aceptar tracks; no se copian desde ramas fuente. Los resultados del piloto y scripts WIP se mantienen como evidencia/QA, pero no se incorporan al runtime.

### 34.6 Oleadas

- **W0:** reconciliación e índices actualizados; guards sin ejecución real.
- **W1:** controles compartidos y pruebas ampliadas escritas; NOT TESTED.
- **W2:** readiness y UI #461 absorbida; NOT TESTED.
- **W3:** auditoría de procedencia/PR iniciada; cero tracks de estos PR promovidos.
- **W4:** UI toolkit y pruebas presentes en el integrador; NOT TESTED visual/E2E.
- **W5:** tutor y límites de coste/privacidad aún sin validación de extremo a extremo.
- **W6:** rollback de efectos parciales del worker implementado + prueba añadida; NOT TESTED. Handlers placeholder siguen deliberadamente fail-closed.
- **W7:** bloqueada por CI pre-runner, staging, backup/restore, performance, seguridad y aprobación del Owner.


## 35. Dependencias #485/#486 — absorción exacta comprobada — 2026-11-28

Se contrastaron todos los paths de ambos PR fuente contra el HEAD integrador consultado antes de esta sección (`22a1f4243f199b765154c2ed3146aca7c1a210dd`):

| PR | Path | SHA blob en fuente | SHA blob en #488 | Resultado |
|---|---|---|---|---|
| #485 npm | `frontend/package.json` | `616c23f16e32f5585bbeb1206b5f245cd219c2f9` | `616c23f16e32f5585bbeb1206b5f245cd219c2f9` | IDÉNTICO |
| #485 npm | `frontend/package-lock.json` | `3f464fa87c1471315d8606ceadb5c9a4b967583a` | `3f464fa87c1471315d8606ceadb5c9a4b967583a` | IDÉNTICO |
| #486 Python | `backend/requirements.txt` | `b821e267ff581dea0f9d384921f059315b4a4669` | `b821e267ff581dea0f9d384921f059315b4a4669` | IDÉNTICO |

El inventario de patches confirma que esos son los 3 paths modificados por los dos PR (dos de npm y uno de Python). No se copiaron ni regeneraron lockfiles. Las versiones quedan descritas en §34/PR #488; la absorción no equivale a instalación limpia, auditoría de supply chain o PASS de pruebas.

**Disposición:** #485 y #486 se cierran **sin merge** como ABSORBIDOS/SUSTITUIDOS por #488, una vez añadida evidencia y comentario en cada PR. Sus ramas e historiales se conservan; no se eliminan commits.

### Conteo actualizado de PR fuente

- #461 cerrado sin merge tras equivalencia de 24/24 paths (véase §33).
- #485 y #486 cerrados sin merge tras equivalencia de 3/3 paths (esta sección).
- **13 PR fuente abiertos** fuera del integrador: #481, #450, #453, #455, #459, #462, #463, #465, #468, #473, #474, #475 y #476.
- PR #488 continúa siendo el único integrador abierto; no está fusionado ni desplegado.

Las dependencias siguen siendo una puerta W1/W4 por ejecutar en entorno limpio: frontend `npm ci`, comprobación del lockfile, typecheck, oxlint, Vitest, build y suites E2E; backend instalación limpia de `requirements.txt`, Ruff/mypy, suite completa y PostgreSQL. Hasta disponer de ese resultado, el código queda integrado solo en la rama propuesta y no se autoriza release.


## 36. Seguridad de las puertas locales de integración — base PostgreSQL aislada — 2026-11-28

### 36.1 Hallazgo y cambio

La puerta `_cargador_postgres` de `scripts/integracion/puertas.py` usaba un nombre fijo (`integrar_cargador`) y ejecutaba `DROP DATABASE IF EXISTS ... WITH (FORCE)` antes de crearla. Aunque el guard rechazaba hosts remotos, podía borrar una base de desarrollo local preexistente con ese nombre.

Se corrigió en el HEAD `8a7801841a2f14a2681d7963a3cf96ea430270f2`:
- nombre con prefijo `integrar_cargador`, PID y sufijo aleatorio de 12 hex;
- validación del nombre con una expresión cerrada antes de interpolarlo en SQL;
- creación sin borrar ninguna base anterior;
- `alembic upgrade head` y `content_loader` usan exclusivamente la URL de esa base nueva;
- limpieza de esa base concreta en `finally`, también cuando fallan migración o carga;
- error explícito si la limpieza no termina; ese resultado no es VERDE.

### 36.2 Test añadido

En `backend/tests/unit/test_integracion.py` se amplía la prueba de límites PostgreSQL para generar 20 nombres y exigir 20 únicos, con caracteres alfanuméricos y guion bajo solamente. Las comprobaciones existentes mantienen el rechazo de URLs remotas, hosts no locales, query strings y fragmentos.

### 36.3 Estado

El cambio y el test están escritos en la rama #488; **NOT TESTED**. El guard no se ha ejecutado localmente ni en GitHub Actions. La base efímera se crea solo al ejecutar la puerta con `INTEGRAR_PG_URL` configurada; no se ha accedido ni borrado ninguna base del Owner durante esta revisión.

Este hallazgo pertenece a W0/W1 (seguridad del tooling de integración), no es una función de producto y no se marca como oleada terminada.


## 37. Integridad del resolvedor JSON — conflicto borrado contra modificación — 2026-11-28

### 37.1 Hallazgo

La fusión a tres bandas de objetos JSON ya detenía el caso en que `theirs` borraba una clave modificada por `ours`. El caso inverso no era simétrico: si `ours` borraba una clave que existía en la base y `theirs` cambiaba su valor, el resolvedor podía elegir silenciosamente el borrado.

### 37.2 Corrección y regresión

En `scripts/integracion/resolvers.py` el resolvedor ahora detecta también las claves que:
- existían en la base;
- no están en `ours`;
- siguen en `theirs`, con un valor distinto del valor de base.

Ese caso lanza `Divergencia` y exige revisión humana. Si `theirs` conserva el valor original sin modificarlo, se mantiene el comportamiento previo: se respeta el borrado de `ours`. La regla queda simétrica.

Se amplió `backend/tests/unit/test_integracion.py` con `test_borrado_de_ours_choca_si_theirs_modifico_la_clave`, que reproduce base `{"a":1}`, ours `{}` y theirs `{"a":2}`, y exige una `Divergencia`.

HEAD donde se añadió: `4a6d97b1e480ea1cf2133b404a12e81135032107`. **NOT TESTED**: el test está escrito, pero no se ha ejecutado. Este guard previene pérdida silenciosa en la herramienta de integración; no cambia el runtime de Whetzy.

### 37.3 Prioridad y efecto sobre la cola

El resolvedor sigue permitiendo solo auto-unión de documentos explícitamente clasificados, JSON plano en formato canónico y fuentes por URL. Un conflicto semántico no se auto-resuelve. Los conflictos en código, tests, SQL, i18n y demás rutas manuales siguen parando la herramienta. No se usa este guard como permiso para fusionar en bloque #481 ni PRs de contenido.


## 38. Corte de continuidad verificado — 2026-11-28 19:06 EET

Este corte sustituye las cifras de HEAD/CI anteriores de §§32–37 para el estado actual de #488. Los cortes previos se conservan como historia, no se reescriben.

### 38.1 Estado del integrador

Consulta de GitHub sobre PR #488:

| Campo | Valor observado |
|---|---|
| Estado | OPEN + DRAFT; no fusionado |
| Base | `master`, SHA `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| HEAD | `b1a4573ed870ebce7511efe51f7701638bffee6e` |
| Comparación | 296 commits ahead, 0 behind |
| Diff | 106 archivos; +4.873 / −472 |
| Mergeability | GitHub informa `mergeable=true`; no equivale a aprobación |
| PR fuente abiertos fuera de #488 | 13: #481, #450, #453, #455, #459, #462, #463, #465, #468, #473, #474, #475, #476 |

#461, #485 y #486 permanecen cerrados sin merge según los cortes de absorción de §§33 y 35. No se cierra ni elimina ninguna otra rama fuente en este corte.

### 38.2 CI: no hay evidencia de ejecución de tests

Run consultado: [46164400724, CI #2278](https://github.com/Neopram/whetzy/actions/runs/46164400724), asociado al HEAD indicado arriba. Conclusión del workflow: `failure`. Los jobs `android`, `e2e`, `frontend` y `backend` terminan en failure; la consulta individual de pasos devuelve una lista vacía para los cuatro jobs.

Interpretación: este run **no acredita PASS ni fallo funcional** de pytest, TypeScript, Vitest, build, Playwright o Android. No hay comandos visibles ejecutados. Se solicitó una repetición de los cuatro jobs; el segundo intento volvió a terminar en failure con las cuatro listas de pasos vacías. La repetición tampoco ejecutó comandos. La causa raíz de la interrupción/provisión del runner no queda demostrada por esta respuesta y se mantiene UNKNOWN. No se contabiliza como prueba ejecutada.

### 38.3 Preview de frontend, no producción

El comentario automático de Cloudflare Pages en #488 confirma un deploy exitoso del preview para el commit `b1a4573`:
- Preview de commit: https://b265d83a.whetzy.pages.dev
- Preview de rama: https://feat-whetzy-reconciled-trans.whetzy.pages.dev

Esto es un **preview de Cloudflare Pages**, no un despliegue de producción. No acredita que Railway/backend, migraciones, autenticación, pagos ni integraciones estén operativos. No se modificó `master`, Railway, secretos ni datos de producción.

### 38.4 Documentación e higiene

Se corrigen los punteros del índice para que el corte vigente sea §38. Se mantienen separadas las fuentes con distinta autoridad: ledger para estados, ADR para decisiones, plan de serie 55 para su alcance y este documento para reconciliación transversal/snapshots.

El barrido de higiene documentado en §37 se refiere al árbol del commit que allí se identifica; no debe interpretarse como una certificación de ausencia de basura, secretos o archivos ignorados en todos los entornos. La revisión de archivos debe repetirse sobre el HEAD final y distinguir runtime, fixtures, artefactos QA, material de marketing y archivos vacíos estructurales. No se autoriza borrar artefactos por extensión o tamaño sin verificar referencias y procedencia.

### 38.5 Estado de oleadas

| Oleada | Estado honesto en este corte | Puerta pendiente principal |
|---|---|---|
| W0 · Verdad documental | PARCIAL | Ejecutar ledger/docs/links/licencias y reconciliar fuentes de autoridad en SHA final |
| W1 · Integridad | IMPLEMENTACIÓN PRESENTE, NO TESTED | Instalación limpia, migración reversible, concurrencia multi-pool PostgreSQL, HMAC/replay, rate limits, cuota y smoke multi-worker |
| W2 · Motor y evidencia | IMPLEMENTACIÓN PRESENTE, NO TESTED | Suite backend/API/UI; calibración separada con datos válidos y revisión metodológica |
| W3 · Contenido | BLOQUEADA / SIN PROMOCIONES | Procedencia, licencias SPDX, atribución, originalidad, IDs, ES/EN, cobertura y QA por track |
| W4 · Experiencia integral | IMPLEMENTACIÓN PRESENTE, NO TESTED | typecheck, lint, Vitest, build, accesibilidad, responsive y E2E |
| W5 · Tutor | PENDIENTE DE VALIDACIÓN | Grounding, privacidad, cuota/coste, latencia, fallback y E2E |
| W6 · Operaciones | PARCIAL, NO TESTED | Ejecutar rollback del worker y guards; contratos y productores seguros para handlers pendientes |
| W7 · Release | BLOQUEADA | CI ejecutable, revisión independiente, staging, backup/restore, seguridad, performance, smoke y autorización Owner |

No se marca ninguna oleada DONE. Un preview exitoso no reemplaza estos gates. No se declara “app terminada” hasta que las capacidades acordadas estén implementadas, conectadas, probadas sobre el SHA final y documentadas.

### 38.6 Próxima secuencia sin pérdida

1. Reconciliar cada PR fuente por commits y paths; extraer cambios selectivos, nunca mergear en bloque ramas divergentes.
2. Priorizar discrepancias de infraestructura/seguridad y dependencias antes de contenido y UI.
3. Promover contenido únicamente tras gates de procedencia, licencia, calidad y paridad ES/EN.
4. Ejecutar localmente las suites completas en un entorno reproducible si el runner remoto sigue sin asignarse; registrar comandos, versiones, logs y SHA.
5. Actualizar ledger e índices solo con evidencia observada. Preservar ramas fuente, resultados QA e historial hasta que cada absorción sea demostrable.
6. Consolidar el trabajo aceptado en el PR #488. La fusión a `master` y cualquier release de producción siguen reservados al Owner.


## 39. Preflight estático de los PR de contenido — 2026-11-28

Se analizaron los patches de los 12 PR fuente de contenido (#450, #453, #455, #459, #462, #463, #465, #468, #473, #474, #475 y #476), sin copiarlos aún al integrador.

### 39.1 Conteo de material propuesto

| Métrica | Total estático en patches |
|---|---:|
| Preguntas nuevas | 1.470 |
| Lecciones nuevas | 147 |
| Preguntas Python ejecutables (`fill_blank_exec` / `fix_bug`) | 231 |
| Preguntas SQL ejecutables | 13 |

Los totales proceden de JSON añadidos en los patches; no son métricas del catálogo publicado ni de `master`.

### 39.2 Comprobaciones estáticas realizadas

- Los JSON completos de preguntas/lecciones añadidos se pudieron parsear.
- No se detectaron IDs de pregunta repetidos dentro de cada PR.
- En las preguntas analizadas estaban presentes ES/EN, explicación y campo de fuente.
- Los MCQ analizados tenían opciones ES/EN no repetidas y `correct_index` dentro del rango.
- Las lecciones añadidas tenían título y cuerpo ES/EN; las 147 caían entre 150 y 300 palabras por idioma.
- No saltaron las heurísticas de opciones EN con español, coletillas de relleno ni firmas simples de rotación de respuestas usadas por los guards existentes.
- Las 231 preguntas Python ejecutables y las 13 SQL ejecutables tenían claves correspondientes en los sidecars de solución/relleno de su rama fuente.

**Límite:** estas comprobaciones analizan patches y estructura; no ejecutan ejemplos, respuestas, SQL, Pyodide ni el cargador. Tampoco sustituyen la revisión adversaria contra el fragmento exacto de cada fuente exigida por ADR-59 §3, ni la revisión pedagógica de distractores y exactitud técnica. Por tanto, el resultado es PRECHECK ESTÁTICO, no aprobación del contenido.

### 39.3 Colisiones y procedencia

- Los patches de contenido de #481 para track07, track16 y track21 coinciden en los archivos de contenido con los patches de #473, #475 y #474 respectivamente (10/11, 25/26 y 41/42 patches de contenido comparados idénticos); el fixture agregado de #481 es más amplio. Debe seleccionarse una sola versión por track y consolidar el sidecar una vez, sin duplicar registros.
- Los PR fuente repiten rutas globales de catálogo, documentación y fixtures. No se aceptan sus copias de `tracks.json`, `catalog.ts`, contadores ni documentos globales; se regeneran desde el catálogo consolidado.
- #463 trae una variante antigua de `content/sources/index.json` con SPDX genérico `CC-BY`; el índice actual de #488 ya contiene `CC-BY-4.0` para esa entrada. Se conserva la versión verificada del integrador, no la entrada antigua del PR.
- La indexación de URL y SPDX no prueba por sí sola que cada pregunta esté respaldada por el fragmento exacto ni que el contenido derivado respete la política de cita/reuso.

### 39.4 Decisión de promoción

Ninguno de los 12 PR se cierra ni se promociona por este preflight. La siguiente puerta es revisar procedencia/fragmentos y ejecutar los guards del repositorio sobre el conjunto combinado; después, ejecutar las soluciones y las suites completas en un runner disponible. La integración se hará por track, manteniendo originales, ramas y artefactos hasta demostrar absorción completa.
