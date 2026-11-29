# Whetzy — reconciliación de transformación y oleadas

> **Corte de auditoría:** 2026-11-28.  
> **Base inspeccionada:** `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.  
> **Rama limpia de trabajo:** `feat/whetzy-clean-transform-2026-11-28`, creada directamente desde ese SHA.  
> **Estado del documento:** fotografía fechada de auditoría. No sustituye a `docs/AUTONOMOUS_STATE.md`, `docs/DECISIONS.md`, ni al plan de serie 55.  
> **Límite de verificación:** los cambios y tests enumerados están escritos en la rama; no se han ejecutado localmente ni aceptado por CI. No se ha fusionado a `master`, no se ha desplegado y no se han modificado datos ni servicios de producción.

## 1. Autoridad documental y discrepancias resueltas

La jerarquía se conserva así:

1. `docs/DECISIONS.md`: decisiones del Owner y ADR. Ningún plan o auditoría las reemplaza.
2. `docs/AUTONOMOUS_STATE.md`: fuente operativa de estado, dependencias, prioridades, bloqueos y evidencia.
3. `docs/IMPLEMENTATION_MASTER_PLAN.md`: índice y orden de la serie 55 (Whetzy 2036); no es un roadmap alternativo ni el inventario completo del producto.
4. `docs/PLAN_CONTENIDO.md`: procedencia, licencias, método y gates para contenido educativo.
5. Código, migraciones, contratos, pruebas realmente ejecutadas y CI en un SHA concreto.
6. `docs/README.md` y `docs/INVENTARIO_DOCS.md`: navegación y clasificación documental.

El ledger de la base inspeccionada presenta la serie 55 como **0/17 DONE**: 2 PARCIAL, 4 BLOCKED y 11 TODO. Este dato refleja el estado del ledger en ese SHA; no demuestra que todo el código relacionado esté ausente ni reemplaza una auditoría de cada consumidor.

### 1.1 Serie 55 frente al roadmap del producto

Se mantiene la serie 55 como plan técnico con cuatro capacidades: A Integrity (55.1–55.4), B Operations (55.5–55.10), C Intelligence (55.11–55.16) y D Future readiness (55.17). La transformación competitiva de la app requiere además calidad pedagógica, onboarding, experiencia diaria, tutor, rendimiento, accesibilidad, contenido y operación de lanzamiento. Por eso este informe organiza el trabajo de producto en W0–W7 y mapea la serie 55 a esas oleadas; no afirma que la serie 55 cubra por sí sola el 100 % del producto.

### 1.2 PR #481 y la rama `integration/all-prs`

La integración histórica #481 no es una base segura para una fusión global:

| Dato observado | Valor |
|---|---|
| Head de `integration/all-prs` comparado | `55a78b3ce163e67c3d8855b9acb693a670f8aaed` |
| Master de referencia | `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| Divergencia de commits | 31 exclusivos de la rama y 28 commits de master que le faltan |
| Tamaño reportado del PR | 47 commits, 178 archivos, +18.607 / −453 |
| Estado | abierto, draft y no mergeable |

Los ledgers de esas dos ramas publican cifras diferentes: master reporta 14.021 preguntas, 912 skills/lecciones y 1.335 términos de glosario; la rama histórica reporta 14.411 preguntas, 951 skills/lecciones y 1.374 términos. También reportan distintas cabezas de Alembic. Son cifras extraídas de los documentos de cada rama, no regeneradas por el snapshot en esta auditoría. La conclusión es no copiar datos de la rama vieja a master: hay que regenerar catálogo y grafo de migraciones desde una copia limpia de la base vigente.

### 1.3 PR integrador contaminado

El PR #488 se detectó posteriormente como una rama contaminada: su head inspeccionado llegó a mostrar 108 archivos y más de 300 commits por delante de master, incluyendo modificaciones ajenas a esta tanda. Aunque GitHub mostraba mergeable en algún corte, el diff no era una integración mínima ni segura. **No fusionar #488.** El trabajo de esta tanda se está reubicando selectivamente en la rama limpia creada desde master; los PRs fuente conservan su propio historial hasta demostrar absorción.

## 2. Integridad del inventario y limpieza de archivos

En el árbol de master de referencia se encontraron 295 Markdown rastreados. El inventario tenía 257 filas. Faltaban ocho archivos Markdown vivos en la clasificación: siete documentos BUILD-08 bajo `docs/engineering/` y el informe histórico `scripts/content_qa/piloto_lecciones_sonnet/INFORME.md`. El propio informe de transformación añade la novena fila.

Se han añadido nueve entradas históricas al inventario. El recuento esperado pasa a 266: 27 normativo-vivo, 101 referencia-viva, 93 histórico, 39 legal y 6 obsoleto. La comprobación de filas, categorías, total y ausencia de Markdown vivos sin clasificación debe ejecutarse con `python scripts/check_docs.py` en la rama final; todavía no está certificada por ejecución.

### 2.1 Decisión sobre limpieza

El barrido estático del árbol base encontró 14 archivos vacíos: eran `__init__.py` de paquetes Python o `.gitkeep`, todos estructurales. No se detectaron extensiones de residuos habituales (`.tmp`, `.bak`, `.orig`, `.rej`, `.log`) ni directorios rastreados `__pycache__`, `dist`, `build` o `coverage`. Se observaron 287 archivos en rutas `out/`, `outputs/`, `results/` o `resultados/`: son artefactos de QA/contenido y no se borran solo por su ubicación.

**Resultado:** no se eliminó ningún archivo. Los informes BUILD-08 y los pilotos fallidos se mantienen como evidencia histórica, no como instrucciones actuales. La limpieza destructiva queda condicionada a revisar referencias, historial y reproductibilidad en la rama final.

## 3. Decisiones de producto que siguen siendo obligatorias

- **Free:** motor adaptativo completo, práctica, simulacros, examen final y certificado; no reducir artificialmente el motor ni limitar una emisión de certificado.
- **Pro Max:** tutor ilimitado; no redefinirlo como “reportes avanzados” o “certificaciones completas”.
- **Readiness:** informar evidencia y nivel de preparación, nunca garantizar aprobar.
- **Ejecución:** Python, SQL y JavaScript en el navegador/sandbox adecuado; no añadir ejecución arbitraria en servidor.
- **Contenido:** fuentes gratuitas con licencias adecuadas, atribución, trazabilidad y ES/EN coherentes.
- **Comercial:** ninguna afirmación de popularidad, retención, tracción, usuarios o superioridad sin medición fechada.
- **WI:** proyecto separado; sin dependencia de runtime, sin credenciales de Owner ni datos personales de alumnos. La primera integración será read-only y con datos agregados.
- **Infraestructura:** ADR-61 D1 vacía `REDIS_URL`. Esta tanda no añade Redis ni cambia esa variable. Se reutiliza PostgreSQL existente.

## 4. Oleadas W0–W7 y puertas de aceptación

| Oleada | Resultado requerido | Puerta de cierre |
|---|---|---|
| W0 · Verdad documental | ledger, ADR, plan, inventario, PR map y evidencias coherentes con el SHA | `check_docs.py`, `ledger.py check`, revisión de enlaces y reconciliación de discrepancias ejecutadas |
| W1 · Integridad de plataforma | autenticación administrativa segura, cuotas/costes compartidos, migraciones confiables, estados transaccionales y controles de cuenta/pago | suites unitarias, PostgreSQL real, concurrencia multi-worker, rollback/re-upgrade, seguridad negativa y smoke |
| W2 · Motor académico | BKT, FSRS, Elo, IRT/placement, gates y Evidence Profile válidos y reproducibles | vectores de referencia, property/regresión, persistencia, calibración solo con cohortes válidas |
| W3 · Contenido pedagógico | preguntas y lecciones fieles a fuentes, originales, correctas, bilingües y ejecutables donde corresponda | licencia/procedencia, afirmación→fuente, pregunta→objetivo, diversidad/originalidad, Pyodide/SQL, revisión adversaria |
| W4 · Experiencia de aprendizaje | onboarding, Hoy, repaso, práctica, simulacros, examen, progreso y certificado coherentes | E2E, Vitest, accesibilidad, responsive, estados vacíos/error/carga y recorrido de alumno |
| W5 · Tutor e IA | tutor contextual, pedagógico, seguro, medible y limitado por presupuesto | evaluación de grounding, prompt injection, privacidad, cuota/coste/latencia, fallback y cobertura |
| W6 · Operación y negocio | Command Center, métricas con fuente, alertas, trazabilidad, soporte y economía | contratos y productores auditados, permisos, reconciliación y prueba de operaciones |
| W7 · Producción y lanzamiento | servicio listo para beta/lanzamiento gradual | CI verde en SHA final, staging, backup/restore, performance, seguridad, smoke post-deploy y autorización Owner |

Los PRs de contenido (#450, #453, #455, #459, #462, #463, #465, #468, #473, #474, #475 y #476) modifican archivos compartidos del catálogo/manifiesto. No son fusionables en cualquier orden. La integración correcta es por track y requiere IDs únicos, manifiesto calculado, claves coherentes, fuentes verificadas y gates completos. La generación de contenido sigue pausada hasta que el Owner reabra ese carril. #476 permanece bloqueado por procedencia/licencia.

## 5. Cambios selectivos incorporados a la rama limpia

### 5.1 W1 — PostgreSQL compartido para anti-replay HMAC y cuota diaria LLM

Se añadieron:

- `backend/app/models/shared_controls.py`: tablas `admin_request_nonces` y `llm_daily_budgets`.
- `backend/app/services/shared_controls.py`: operaciones atómicas sobre PostgreSQL/SQLite, nonce digest SHA-256, aislamiento por entorno, reclamación única y presupuesto diario que no incrementa más allá del límite.
- `backend/alembic/versions/20261128_shared_controls.py`: migración desde `20261116_skill_bkt_params`.
- Registro de ambos modelos en `backend/app/models/__init__.py`.
- `admin_auth.py`: staging/production usan PostgreSQL compartido para nonce HMAC; si la base no está disponible, falla cerrado con 503. Development/test conservan memoria aislada.
- `GuardedProvider`: staging/production usan la cuota LLM UTC compartida; si PostgreSQL no responde, no llaman al proveedor y devuelven el fallback contextual. No se cambia el comportamiento de desarrollo/tests.

El rate limiter HTTP existente no se modificó en esta tanda; queda para una auditoría separada de W6. No se han cambiado precios, entitlements, datos de alumnos, cuentas, pagos ni configuración de producción.

### 5.2 W2 — validaciones defensivas del motor adaptativo

- **FSRS-6:** vector de 21 pesos validado, sin sustitución silenciosa de un vector vacío, todos los pesos numéricos/finito, w20 positivo, retención en (0,1), intervalo positivo y grades enteros 1–4. Fórmulas y pesos oficiales no se alteran.
- **BKT:** los seis parámetros probabilísticos deben ser numéricos, finitos y estar en [0,1]; el override de adivinanza se valida igual. No se recalibran valores de alumnos ni tasas por skill.
- **IRT/placement:** parámetros de ítem válidos y finitos, discriminación >0, guessing en [0,1), IDs únicos, configuración alcanzable y umbrales coherentes. No se cambia EAP, Fisher ni Thompson Sampling.

Se añadieron tests de fronteras en `test_engine_fsrs.py`, `test_engine_bkt.py` y `test_placement_params.py`. Son pruebas escritas; aún no se han ejecutado.

### 5.3 W3 — compatibilidad entre marca de reuso y licencia

`scripts/check_source_licenses.py` ahora falla de forma cerrada cuando una fuente marcada `reusar` no tiene un SPDX incluido en la lista de licencias permitidas por la política del proyecto. Se conserva la excepción estrecha de MITRE custom solo si la metadata identifica la licencia comercial royalty-free. Las fuentes `cita` siguen siendo citas y no se promueven a reutilizables.

Se añadió `backend/tests/content/test_source_license_policy.py` para las licencias restringidas, la excepción MITRE, los SPDX malformados y el índice actual. Esta puerta no demuestra por sí sola que cada pregunta esté respaldada por su fragmento literal ni sustituye la revisión adversaria de contenido.

### 5.4 W4 — cobertura directa de dos rutas

Se añadieron:
- `frontend/src/test/StatsScreen.test.tsx`: cifras reales del dashboard, rutas iniciadas y ordenadas, skills con intentos, navegación, error/reintento, estado vacío e idioma.
- `frontend/src/test/TrackExamScreen.test.tsx`: blueprint, examen final aprobado/no aprobado, certificado solo cuando lo devuelve el servidor, test-out, evidencia de mastery devuelta, expiración, ausencia de cifras inventadas y cambio de idioma.

No se modificaron las pantallas ni contratos de API. Los tests tampoco se han ejecutado ni verificado mediante TypeScript/Vitest todavía.

## 6. PRs y decisiones de conservación

| PR | Estado observado / decisión |
|---|---|
| #481 | Mantener abierto en draft; rama de integración divergente, no fusionar |
| #487 | Cerrado sin merge; sus cambios documentales se reintroducen selectivamente en la rama limpia |
| #488 | CERRADO SIN MERGE el 2026-11-28; rama contaminada con commits ajenos. El historial y la rama se conservan |
| #430 / #432 | Cerrados como superados por código y pruebas ya presentes en master (2FA, rotación refresh/session) |
| #441 | Cerrado sin merge; backup temporal, historial conservado |
| #448 | Cerrado sin merge; piloto de lecciones largas no superado (3/10 en el informe v2); se conserva evidencia |
| #464 | Cerrado como sustituido por #474; #474 sigue sin aprobar |
| #450, #453, #455, #459, #462, #463, #465, #468, #473, #474, #475 | Mantener en revisión/cuarentena de integración por solapamiento de catálogo/manifiestos y QA pendiente |
| #489 | ABIERTO, DRAFT; única rama limpia integradora de esta tanda, creada directamente desde el master auditado. No fusionar hasta CI/test real y revisión Owner |
| #476 | Bloqueado por procedencia/licencia |
| #485 / #486 | Dependencias pendientes de verificación completa; no actualizar a ciegas |

Cerrar una PR como duplicada o sustituida no borra su rama ni su historial. Ninguna decisión de esta tabla autoriza merge o deploy.

## 7. Higiene de CI y pruebas

El CI de PRs anteriores (#481, #487, #488 y Dependabot #485/#486) mostró jobs en failure con `steps: null`, sin runner asignado y sin logs descargables (404 BlobNotFound). Una repetición de #488 devolvió el mismo patrón. Esto **no demuestra** que la suite funcional fallara, pero tampoco que pasara; la causa del fallo de runner no quedó verificada.

La rama limpia actualiza el job backend de CI para:
- provisionar PostgreSQL 16 solo como servicio efímero de test;
- ejecutar `alembic upgrade head` sobre una base vacía;
- ejecutar `alembic downgrade 20261116_skill_bkt_params` y volver a `upgrade head`;
- ejecutar guardas de documentación, ledger y licencias;
- utilizar dos pools independientes en la prueba de integración PostgreSQL.

El servicio PostgreSQL de CI no implica desplegar ni provisionar una base nueva de producción. No se añade Redis.

**Estado de ejecución:** los tests nuevos, el lint, mypy, build, E2E, Android, migración y concurrencia no se han ejecutado localmente ni tienen un resultado verde verificable en esta rama. Un archivo de test o un workflow escrito no es una prueba pasada.

## 8. Estado al cerrar este corte

| Oleada | Estado |
|---|---|
| W0 | PARCIAL: índice e inventario actualizados; falta ejecutar las guardas y validar el SHA final |
| W1 | IMPLEMENTACIÓN ESCRITA, NO TESTED, NO ACCEPTED |
| W2 | GUARDAS Y TESTS ESCRITOS, NO TESTED, NO ACCEPTED |
| W3 | GUARD DE METADATA DE LICENCIAS ESCRITO; contenido nuevo sigue bloqueado y no promovido |
| W4 | TESTS DIRECTOS ESCRITOS, NO TESTED |
| W5 | Fuentes del RAG y límites de confianza incorporados; tests escritos, NO TESTED; evaluación pedagógica/coste/latencia pendiente |
| W6 | Pendiente de auditoría completa; rate limiter y handlers quedan fuera de esta tanda |
| W7 | BLOQUEADA hasta CI real, staging, backups/restore, rendimiento y autorización del Owner |

No se declara ninguna oleada completa. No se considera la app al 100 %. No se ha fusionado a `master`, no se ha desplegado y no se ha tocado WI. La aceptación requiere código funcional, contratos/permisos, pruebas realmente ejecutadas en el SHA final, documentación concordante y revisión independiente cuando el riesgo lo requiera.


### 7.1 Resultado del CI del PR limpio #489

El run `46171652173` (head `7d78c90481d3f056556c0f7122de49e863f119a5`) terminó en `failure` a los tres segundos de comenzar. Los cuatro jobs (`backend`, `frontend`, `e2e`, `android`) no contienen pasos, el runner no se asignó y la descarga de logs devuelve 404 `BlobNotFound`. Se solicitó una repetición controlada; GitHub no publicó un nuevo run y el original permanece como único resultado. Por tanto, el CI no ha ejecutado ni validado los comandos del workflow. No inferir un fallo del código a partir de ese resultado, pero tampoco aceptar ninguna prueba como pasada.

El snapshot anterior de 29 commits y 26 archivos ha quedado obsoleto. Tras la actualización documental del 2026-11-28, el HEAD verificado de la rama limpia es `1673be4345f9e54134af5327b0365618679b1ac5`; la comparación directa con `master` (`ea3e11b59f472bb0e8842dd56ab1f740af5a4855`) devuelve **57 commits por delante, 0 por detrás y 38 archivos modificados**. No hay un workflow run asociado al SHA `1673be4`; el run `46171652173` corresponde al HEAD anterior `7d78c90481d3f056556c0f7122de49e863f119a5` y sus cuatro jobs siguen sin steps. #489 permanece abierto y en draft; #488 consta cerrado sin merge. No se ha tocado `master` ni se ha desplegado.


## 9. Oleada W5 — atribución de fuentes y límites de confianza del tutor

La revisión del tutor detectó que RAG devolvía fragmentos con su campo source, pero explain_question() convertía esos resultados a texto (chunk.text) para construir CONTEXTO RELACIONADO y descartaba la atribución. El modo deep pedía citar las fuentes del curso, pero el prompt no recibía el registro exacto que debía citar. La UI solo mostraba si el resultado era grounded o conocimiento general; no enseñaba la fuente concreta.

### Cambios incorporados en la rama limpia

**Backend**
- backend/app/services/ai/tutor.py conserva los fragmentos RAG relacionados con su tipo (question/glossary) y genera una lista de fuentes exactas, deduplicadas por valor y respetando el orden de recuperación.
- El bloque FUENTES RECUPERADAS se inyecta como referencia explícita para el modelo, separado del texto del fragmento.
- grounded solo se activa si existe una fuente de tipo string no vacía; un source compuesto solo por espacios no cuenta como evidencia.
- ExplainResponse devuelve sources: [{source, kind}], con lista vacía por defecto para respuestas sin cita y compatibilidad aditiva con consumidores existentes.
- El system prompt en español e inglés declara que pregunta, historial, contexto y fragmentos recuperados son datos no confiables, nunca instrucciones del sistema. Los intentos de cambiar rol, anular reglas o revelar información interna deben ignorarse.
- El fallback NullProvider entrega el contexto canónico y fragmentos, pero elimina el bloque separado de URLs para que no se muestre como prosa de explicación; la metadata de fuentes sigue disponible en el campo API.

**Frontend**
- ExplainResponse y TutorSource tipan la metadata.
- WhyButton enseña "Fuentes consultadas" / "Sources used".
- Solo URLs http/https se convierten en enlaces, con target="_blank" y rel="noopener noreferrer". Nombres bibliográficos, fuentes de texto y protocolos como javascript: se muestran como texto inerte.
- Si no hay fuentes, el panel no crea una sección de citas y sigue enseñando el estado no verificado cuando grounded=false.

### Pruebas añadidas (escritas; pendientes de ejecución)

- backend/tests/integration/test_tutor.py:
  - fuente del RAG aparece idéntica en la respuesta y en el prompt del modelo;
  - un usuario Pro Max real puede utilizar deep en la prueba de atribución;
  - la misma fuente devuelta desde varios fragmentos se deduplica;
  - la fuente del chunk propio de la pregunta permanece visible aunque su texto no se duplique dentro del contexto relacionado;
  - un source vacío no produce grounded=true;
  - un fragmento con instrucciones adversarias permanece en el mensaje de datos y el system prompt conserva la prioridad y el límite de confianza.
- backend/tests/unit/test_llm_guard.py: el fallback contextual no mezcla la sección de citas con el texto de la explicación.
- frontend/src/test/components.WhyButton.test.tsx: enlace web seguro, referencia en texto plano, rechazo de javascript: como enlace y ausencia de sección cuando no hay citas.

### Operación y documentación
- docs/RUNBOOK.md ya describe LLM_DAILY_CALL_LIMIT como global por entorno/fecha UTC en staging/production, compartido por PostgreSQL; desarrollo/test mantiene contador por instancia. El Runbook aclara que #489 sigue en draft y que el cambio no está activo hasta pasar pruebas, fusionarse y desplegarse.
- docs/DECISIONS.md mantiene la decisión de no añadir purga ni user_id a llm_calls; se añade una nota de implementación fechada para aclarar que el techo LLM compartido y el almacén de nonce PostgreSQL solo entrarán en vigor si #489 es aceptada.
- ADR-61 D1 se respeta: no se añade Redis y no se cambia REDIS_URL.

**Estado W5:** IMPLEMENTACIÓN ESCRITA; TESTS ESCRITOS; NOT TESTED; NOT ACCEPTED. Queda pendiente ejecutar pytest/Vitest y evaluar calidad de respuestas, grounding real, prompt injection, exactitud de citas, costes y latencia con una batería reproducible; esta corrección de atribución no certifica por sí sola la calidad pedagógica del tutor.


## 10. Reconciliación de denominadores del catálogo — 2026-11-28

Se verificó la discrepancia detectada entre `content/curriculum/tracks.json` y la documentación global, sin modificar todavía ninguno de los contadores autoritativos.

### 10.1 Evidencia observada

| Magnitud | Valor observado | Fuente / alcance |
|---|---:|---|
| Tracks declarados | 35 | `content/curriculum/tracks.json`, parseado desde la base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| Filas de skills declaradas | 963 | Suma de `modules[].skills[]` del JSON anterior |
| IDs de skill distintos | 963 | Recuento de IDs únicos; 0 duplicados dentro del manifiesto |
| Skills publicadas en el ledger | 912 | `docs/AUTONOMOUS_STATE.md`, fila «Contenido» |
| Lecciones publicadas en el ledger | 912 | La misma fila del ledger |
| Skills/lecciones en ARCHITECTURE | 912 / 912 | Texto descriptivo fechado 2026-10-30 |
| Preguntas publicadas | 14.021 | Ledger y `frontend/src/lib/catalog.ts` |
| Términos de glosario publicados | 1.335 | Ledger y documentación de catálogo |

El blob de `tracks.json` inspeccionado tiene SHA `18696d39f22fbd8ed13419683ebe4e694b5642e3`. La misma versión aparece en la base `master` y en las referencias inspeccionadas de #488 y #489; por tanto, esta discrepancia ya existe en la base común y no fue introducida por los cambios selectivos de #489.

### 10.2 Interpretación correcta

Los 963 son **skills declaradas por el currículo**, no 963 skills con contenido completo. El número 912 del ledger tampoco debe presentarse como el total actual de skills declaradas: es el snapshot documental previo y coincide con el número publicado de lecciones. No se ha demostrado todavía qué skills declaradas tienen preguntas, lección, glosario y cumplimiento completo de ADR-54.

Por tanto, quedan separadas estas métricas y no se sustituyen unas por otras:

1. **Declaradas:** IDs de skill presentes en `tracks.json`.
2. **Con preguntas:** skills que tienen preguntas válidas asociadas en el banco.
3. **Con lección:** skills que tienen una lección válida y bilingüe asociada.
4. **Con glosario:** skills que tienen término(s) válidos asociados, según la forma exigida.
5. **Completas ADR-54:** skills que cumplen conjuntamente las condiciones de preguntas, lección, glosario, idioma, procedencia y calidad.

### 10.3 Decisión y siguiente puerta

- No cambiar todavía los 912 del ledger, ARCHITECTURE o CATALOGO_MAESTRO.md por 963.
- No declarar 963 lecciones ni 963 skills completas.
- No sumar los lotes de los PR fuente a los 14.021 / 1.335 hasta comprobar qué contenido está realmente presente en la base y evitar doble conteo.
- Ejecutar una auditoría reproducible y de solo lectura que derive las cinco métricas anteriores desde los JSON reales, compruebe IDs huérfanos/duplicados y cruce preguntas, lecciones y glosario por skill.
- Solo después de que esa auditoría y `check_docs.py` / `catalog_coverage.py --check` pasen sobre el SHA final, actualizar ledger, ARCHITECTURE, CATALOGO_MAESTRO y cualquier contador de UI en un único cambio coherente.

**Estado:** discrepancia confirmada; denominadores separados; reconciliación numérica completa PENDIENTE de ejecutar los validadores del repositorio. No se ha alterado el contenido curricular ni se ha aprobado ningún PR de contenido.


## 11. Addendum de continuidad — corte posterior del 2026-11-28

Este addendum corrige el snapshot de §7.1, que quedó superado por commits posteriores en la misma rama.

- **HEAD inmediatamente antes de este addendum:** `7c53176ef9b0dbde8699f8be07aa823c89b4529b`.
- **Comparación contra master** (`ea3e11b59f472bb0e8842dd56ab1f740af5a4855`): 58 commits por delante, 0 por detrás y 38 archivos modificados.
- **CI asociado a ese HEAD:** run `46175124262`, conclusión `failure`; los cuatro jobs (backend, frontend, e2e y android) devuelven `steps: null`. No hubo comandos visibles ejecutados; no es PASS ni evidencia de fallo funcional.
- **PR #489:** abierto y en draft. **PR #488:** cerrado sin merge. **PR #481:** abierto y preservado; no se integra en bloque.
- El commit que añade este addendum es documental. Su propio SHA y cualquier run nuevo deben registrarse como un corte posterior; este texto no anticipa su resultado.

No se modificaron `master`, producción, datos de alumnos ni WI. No se cerró ningún PR fuente adicional ni se fusionó o desplegó código.


## 12. Auditoría reproducible de cobertura por skill — 2026-11-28

Se añadió `scripts/audit_catalog_skill_coverage.py` como auditoría **de solo lectura**. No modifica JSON, contadores ni contenido. Produce salida humana o `--json`; `--check` devuelve error ante JSON inválido, IDs duplicados, referencias de skill huérfanas o registros bilingües incompletos.

### Alcance medido

- Skills declaradas y unicidad de IDs.
- Preguntas asociadas a cada skill y presencia de pregunta/explicación ES+EN.
- Lecciones asociadas a cada skill y presencia de título/cuerpo ES+EN.
- Inventario de términos de glosario por track.
- IDs duplicados y referencias de preguntas/lecciones/glosario a skills inexistentes.

Los contadores de preguntas bilingües **no certifican** validez de claves, calidad pedagógica, ejecución del código ni veracidad de fuentes; esas comprobaciones siguen correspondiendo a los validadores especializados y a la revisión editorial.

### Limitación de esquema que impide cerrar ADR-54

La muestra real de `content/glossary/track01.json` contiene `id`, `term_es`, `term_en`, definiciones y `source`, pero no `skill_id`. El formato actual permite contar términos por track, pero no demostrar qué skill cubre cada término. Por tanto:

- La cobertura del glosario por skill queda **UNVERIFIABLE** con el esquema actual.
- El total de skills completas ADR-54 también queda **UNVERIFIABLE**, no se sustituye por cero ni se infiere de la proporción de términos/skills.
- No se cambia todavía el ledger, ARCHITECTURE, CATALOGO_MAESTRO ni frontend.
- La corrección de esquema debe diseñarse como migración compatible y revisarse con los consumidores del glosario antes de asignar `skill_id` a entradas existentes.

### CI sobre el SHA del primer auditor

El commit `6c4fdb4d6cbaf0289acc3e152d4ecb48b54d0618` activó run `46176290515`. Los cuatro jobs volvieron a terminar en failure incluso tras retry (attempt 2); GitHub devuelve `steps: null`, sin runner asignado ni logs descargables (BlobNotFound). Se registra como **fallo de infraestructura/ejecución no diagnosticable**, nunca como PASS ni como fallo funcional del script. El ajuste posterior de nomenclatura está en `a9266615d1ab25a45434ea51281d7ab844773d5d`; todavía no tiene run asociado consultable.

**Siguiente gate:** ejecutar el script y los validadores del repositorio en un runner local reproducible (Windows/WSL o Linux), guardar la salida JSON y logs vinculados al SHA, y solo entonces diseñar la migración de glosario. No promover contenido ni actualizar métricas globales antes de ese gate.


## 13. Integración del auditor en CI y resultado del corte — 2026-11-28

Se conectó `scripts/audit_catalog_skill_coverage.py --check` al workflow `.github/workflows/ci.yml`, inmediatamente después del chequeo estructural del banco de preguntas. Así, cuando los runners funcionen, la integridad referencial y la paridad bilingüe por skill formarán parte del gate automático de backend.

- HEAD verificado: `f45950d9c81523ad5fb335a334b06c80cf750bef`.
- Comparación con master: 63 commits por delante, 0 por detrás, 39 archivos modificados.
- Run CI: `46176399430`, asociado exactamente a ese SHA.
- Conclusión: `failure`; los cuatro jobs (backend, frontend, e2e y android) devuelven `steps: null`; no se asignó runner ni hay logs descargables.
- Por tanto, el nuevo paso del auditor **no llegó a ejecutarse**. No se conoce todavía si el banco pasa el chequeo.

No se repitió el retry: los intentos previos devolvieron el mismo patrón de fallo inmediato sin runner/steps, así que repetirlo no aporta evidencia nueva.

**Bloqueo operativo:** no hay ejecución verificable en GitHub Actions en este corte. La siguiente acción válida es correr en un entorno local/runner funcional `python scripts/audit_catalog_skill_coverage.py --json`, `--check`, `python scripts/check_question_bank.py`, `python scripts/catalog_coverage.py --check` y `python scripts/check_docs.py`; guardar stdout, stderr, exit codes y SHA. Si el script informa errores, se corrigen por clase y se vuelve a medir. La discrepancia de 963/912 y el mapeo de glosario siguen abiertos; no se actualizan métricas públicas.


## 14. Nueva reconciliación de PR fuente — corte 2026-11-28

Se volvió a consultar GitHub para los PR abiertos y se descargaron sus listas completas de archivos cambiados. El HEAD/base de referencia de esta comparación es el de #489: e40b485d4d546b1cd9d8bf8a8fbfad890b5fcd0f contra master ea3e11b59f472bb0e8842dd56ab1f740af5a4855.

### 14.1 Cola abierta observada

Hay **14 PR abiertos** en el repositorio en este corte: #489, #481 y 12 PR fuente de contenido (#450, #453, #455, #459, #462, #463, #465, #468, #473, #474, #475 y #476). Todos los PR fuente consultados siguen en draft.

### 14.2 #481 no está absorbido

- #481: 178 archivos, 18.607 adiciones y 453 eliminaciones; mergeable=false, mergeable_state=dirty.
- Comparado por ruta con #489, solo comparte 3 archivos: docs/INVENTARIO_DOCS.md, frontend/src/i18n/en/common.json y frontend/src/i18n/es/common.json.
- **175 rutas de #481 no aparecen en #489**, incluidas 80 rutas bajo content/.
- Por tanto, #481 conserva trabajo exclusivo sustancial y no se cierra ni se fusiona en bloque.

### 14.3 PR fuente individuales

- #450, #453, #455, #459, #462, #463, #465, #468, #473, #474, #475 y #476 tienen **cero rutas cambiadas en común con #489** en la comparación por nombre de archivo.
- #450/#453/#455/#459/#462/#463/#465/#468 siguen basados en la rama intermedia claude/youthful-allen-i8k7zb-integracion (base SHA 1a79ea9f458d41a9b0a2064c4ef31f06842109d4), no en master.
- #473–#476 apuntan a master desde el snapshot antiguo bac16940e09de70eea904b69848cdf0c76ae25f7; GitHub los marca mergeable=false, dirty.
- Los primeros ocho PR se reportan como mergeable=true, unstable, pero eso no demuestra que sus dependencias de rama base estén resueltas ni que sus suites hayan pasado.

### 14.4 Decisión

No integrar ni cerrar estos PR por coincidencia de título, descripción o cifras declaradas. El rescate debe hacerse por track y por delta de contenido, no por merge de ramas completas. Antes de absorber cada track hay que:
1. Rebasar/reconstruir su delta sobre el HEAD integrador actual, sin arrastrar snapshots globales.
2. Comparar IDs de skills, preguntas, lecciones y términos contra el catálogo ya presente.
3. Revisar procedencia/licencia y las limitaciones de QA declaradas por cada PR.
4. Ejecutar validadores y pruebas en runner funcional.
5. Marcar absorbido solo cuando la comparación de contenido demuestre que no queda delta exclusivo.

No se cerró ni fusionó ningún PR fuente. Esta reconciliación es por rutas; todavía no equivale a comparar el contenido semántico completo de cada archivo.


## 15. Absorción verificada del PR #473 — 2026-11-28

Se compararon las 17 rutas cambiadas de #473 con master actual (`ea3e11b59f472bb0e8842dd56ab1f740af5a4855`):

- Las 7 lecciones nuevas, los 2 bancos JSON de preguntas, el glosario de track07 y el índice de fuentes son idénticos por blob SHA en master.
- Los 7 IDs de skill añadidos por #473 están presentes en master. El manifiesto de master contiene además 44 skills posteriores; no se reemplaza por el snapshot antiguo de la rama fuente.
- Las 13 soluciones de ejecución incorporadas por #473 existen en master; el archivo de master contiene 96 claves adicionales, ninguna clave exclusiva de #473.
- Las diferencias restantes son snapshots documentales y contadores antiguos, sustituidos por snapshots posteriores en master.
- No queda delta exclusivo de contenido o código pendiente de rescatar.

**Resultado:** #473 cerrado sin merge. Rama e historial conservados. El cierre certifica absorción de sus cambios, no que CI del PR haya pasado. Quedan 12 PR fuente abiertos más #481 y #489.


## 16. Absorción de #474/#475 y bloqueo de calidad en #476 — 2026-11-28

### #474 — track21

Se confirmó por comparación directa de SHA que el glosario, las 12 lecciones y las 12 preguntas nuevas de track21 son idénticos en master. Los 12 IDs del PR existen en el manifiesto actual; todas sus claves de soluciones están presentes en el archivo actual de soluciones (master tiene 73 claves adicionales y ninguna exclusiva del PR). Los cambios restantes son contadores antiguos. **#474 se cerró sin merge**, con rama e historial preservados. Esto no certifica CI PASS.

### #475 — track16

Se confirmó por comparación de los listados SHA de los directorios que las 20 lecciones y 20 preguntas del lote son idénticas en master; el glosario también es idéntico. Los 20 IDs de skill existen en el manifiesto actual; las soluciones de la rama están incluidas en el archivo actual (master tiene 49 claves adicionales y ninguna exclusiva del PR). Los cambios restantes son snapshots antiguos. **#475 se cerró sin merge**, con rama e historial preservados. Los resultados locales descritos en el PR no se presentan como CI de GitHub.

### #476 — track30: contenido presente, aceptación no demostrada

La comparación SHA confirma que las 12 lecciones, los bancos de preguntas del lote y el glosario track30 son idénticos en master; los 12 IDs añadidos están presentes. Sin embargo, no se cierra ni se declara aceptado porque su propio informe registra bloqueos editoriales todavía abiertos:

- Falta segunda revisión adversaria de las preguntas corregidas de sk300801 y sk300804.
- El glosario contiene 31 términos, no 32; falta «Velocity» para sk300502 según el informe del PR.
- El esquema actual del glosario no asocia términos a skill mediante skill_id.
- Las fuentes de las preguntas incluyen Wikipedia CC BY-SA 4.0, clasificadas como cita; requieren la comprobación de política de reutilización y atribución aplicable.
- El PR reconoce que la suite completa no se repitió tras la última corrección y que CI remoto no tuvo runner.

El archivo actual de track30 contiene 31 términos y los objetos no exponen campo source ni skill_id (solo id, términos, definiciones y categoría). Se conserva #476 abierto como evidencia de estos defectos; no se fusiona ni se cierra por «absorción» hasta que el contenido ya presente en master tenga una corrección y revisión verificables. El trabajo de corrección deberá ir en un PR separado, sin modificar master directamente.

**Cola tras estos cierres:** #473, #474 y #475 cerrados sin merge por absorción demostrada. Permanecen abiertos #489, #481, #476 y los demás PR fuente aún no reconciliados. No se fusionó ni desplegó nada.


## 17. Snapshot final de esta continuación — 2026-11-28

- PR #489 HEAD: `5f3b47f298cc29b76a6d72f683fd6f7d18c3bc5c`.
- Comparación con master `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`: 67 commits por delante, 0 por detrás, 39 archivos modificados.
- PR #489 permanece abierto y en draft.
- Cola abierta: **11 PR** (#489, #481, #476, #468, #465, #463, #462, #459, #455, #453, #450).
- Cerrados sin merge por absorción demostrada en esta oleada: #473, #474 y #475. #476 no se cierra porque su contenido ya está en master pero sus bloqueos editoriales siguen pendientes.
- CI más reciente del HEAD exacto: run `46176944023`, failure inmediato en los cuatro jobs; `steps: null`, sin runner asignado y sin logs disponibles. Ninguna suite se ha demostrado ejecutada en este corte.
- No se fusionó, no se desplegó, no se cambió master, no se tocó WI ni datos de alumnos.

**Estado de salida:** auditoría de cobertura implementada y cableada en CI, pero pendiente de ejecución real; reconciliación de tres PR fuente completada; once PR abiertos preservados; calidad de track30 bloqueada; integración global no aprobada.


## 18. Absorción de #450 y corrección editorial del glosario track26 — 2026-11-28

### Verificación de #450

- Las 120 preguntas de mod2606–mod2608 son idénticas por blob SHA en master.
- Los 12 IDs sk260121–sk260132 y sus módulos existen en el manifiesto actual.
- Las 12 lecciones nuevas tienen el mismo contenido ES/EN que master; la única diferencia de cada JSON era el tipo de `order` (cadena en la rama fuente frente a entero en master). Se conserva el entero del esquema actual.
- El glosario track26 (32 términos), el índice de fuentes (incluida la entrada git-lfs) y las excepciones de acentos ya están en master.
- Los snapshots globales de tracks, fuentes y documentación de #450 no se copian porque están obsoletos.

### Corrección incorporada en #489

La revisión del glosario encontró duplicidad semántica entre gl26_10 y gl26_23: ambos definían `force-with-lease`. Se sustituyó gl26_23 por **Archivo pointer de Git LFS / Git LFS pointer file**, con definición bilingüe que describe version, OID SHA-256, tamaño y sustitución del contenido al hacer checkout. Fuente primaria comprobada: `git-lfs/git-lfs/docs/spec.md`. El cambio se limita a la rama integradora; master no se modifica.

### Resultado

#450 se cerró sin merge, preservando rama e historial. El cierre certifica que no queda delta exclusivo pendiente, no que sus suites hayan pasado. La corrección del glosario queda pendiente de ejecución de validadores y revisión editorial final en #489.


## 19. Absorción de #453 y corrección de glosario track27 — 2026-11-28

### Verificación de #453

Los archivos de lecciones del directorio track27 y los bancos de preguntas mod2706–mod2708 coinciden por blob SHA con master. El glosario track27 de la rama coincide con el de master; los 12 IDs sk270601–sk270804 y sus módulos están presentes. Las diferencias de tracks.json y documentación son snapshots globales antiguos y no se copian.

### Corrección editorial en #489

La revisión de las 53 entradas del glosario detectó formulaciones imprecisas. Se corrigieron 11 definiciones ES/EN:
- CAP: expresa el compromiso durante una partición de red, no el simplismo incondicional de «solo dos de tres».
- TTL: distingue expiración por clave en Redis e índices TTL en MongoDB.
- Master-Slave se reemplaza por Primario y secundarios / Primary and secondaries.
- Disponibilidad y consistencia fuerte: definiciones más precisas.
- Snapshot RDB y AOF: descripciones de persistencia de Redis.
- Rango de índices, cache stampede, escalabilidad horizontal y denormalización: precisión técnica y costes asociados.

Se conserva el total de 53 términos. Estas correcciones se realizan en la rama #489; master permanece intacto.

### Resultado

#453 cerrado sin merge y con rama/historial preservados. La absorción de sus archivos no certifica CI PASS; las correcciones editoriales quedan pendientes de ejecución automática y revisión final.


## 20. Reconciliación de #455 (Backend) y #459 (Data Engineering) — 2026-11-28

### #455 — archivos absorbidos, gate de calidad abierto

Los 12 JSON de lecciones, los tres bancos de preguntas y el glosario track28 son idénticos por blob SHA en master. Los 12 IDs y módulos existen en el manifiesto. Las 41 claves de soluciones ejecutables q28* y las 7 claves SQL q28* están presentes y sus valores semánticos coinciden; las diferencias globales de los sidecars proceden de otros lotes, no se sustituyen por la instantánea antigua del PR.

No se cierra #455 todavía. El PR declara que solo 12/32 skills tienen ejercicios con código (las 20 preexistentes siguen en 0), los ejecutables se probaron en CPython bajo una guarda que emula Pyodide pero no en Pyodide real, no hubo segunda revisión adversaria después de la corrección y los 32 términos no tuvieron pasada completa de corrector. Esas limitaciones son gates pendientes, aunque el delta de archivos ya esté en master.

### #459 — parte A presente, parte B pendiente

Los 12 JSON de lecciones y 12 bancos de preguntas del lote track20 coinciden por SHA con master; el glosario también. Los 12 IDs sk200601–sk200612 existen en el manifiesto. Las 30 claves q20* de soluciones ejecutables y las 6 claves SQL q20* del PR están presentes; tras normalizar el orden de propiedades JSON, sus valores semánticos coinciden.

Se conserva #459 abierto: el propio PR identifica que solo 12/32 skills de track20 tienen ejercicios con código y que las 20 skills antiguas requieren una parte B. Sus cifras de CI local no se tratan como validación del HEAD integrador ni como ejecución Pyodide en este entorno.

No se copian snapshots de tracks, ledger ni documentación global de estos PR. No se cierran hasta completar los gates declarados.


## 21. Reconciliación de #462 — GCP — 2026-11-28

Los 12 JSON de lecciones, los tres bancos de preguntas, el glosario track23 y los ocho artefactos `scripts/content_qa/gcp_track23_wip` coinciden por SHA con master. Los 12 IDs sk230601–sk230804 están presentes en el manifiesto. El alias de `google-cloud-docs` también está en el índice actual. Las diferencias de tracks/sources/documentación son snapshots globales antiguos; no se copian.

El directorio `gcp_track23_wip` ya existe en master y su LEEME declara rutas absolutas del scratchpad que deben cambiarse. Se trata como artefacto histórico de QA, no como herramienta de CI ni de producción; no se ejecuta ni se elimina sin una auditoría de consumidores y dependencias.

#462 permanece abierto pese a que sus archivos ya están en master: el propio PR declara que las correcciones posteriores a su revisión §7 no tuvieron una segunda revisión; los ejemplos de comandos gcloud no se ejecutaron contra Google Cloud y los example_output de las lecciones son ilustrativos. No se cierra ni se declara aprobado hasta cerrar esas limitaciones. No se copian sus snapshots globales.


## 22. Reconciliación de #463 — Azure — 2026-11-28

Los 12 JSON de lecciones y los tres bancos de preguntas track22 coinciden por SHA con master; los 12 IDs y módulos están presentes. El glosario tiene 27 términos idénticos en contenido, aunque los IDs de la rama fuente usan `glos001–glos027` y master normalizó a `gl22_01–gl22_27`. El alias de `azure-compute-docs` también existe en el índice actual. Las diferencias de tracks/sources/documentación son snapshots globales antiguos.

#463 permanece abierto por un bloqueo declarado: solo 27/32 términos de glosario están documentados; faltan Container Instances, Cosmos DB, Cache for Redis, Key Vault y Azure DevOps. Además, los 12 example_output de lección son ilustrativos y no se ejecutaron; 114 preguntas no recibieron segunda revisión tras el corrector. No se cierra ni se declara completo. No se copia el snapshot global.


## 23. Reconciliación de #465 — QA y Testing — 2026-11-28

Los 12 JSON de lecciones, los tres bancos de preguntas, el glosario track29 y las 48 claves q29* del sidecar de ejecución coinciden por SHA o por valor semántico con master. Los 12 IDs sk290601–sk290804 existen en el manifiesto. No queda delta de contenido exclusivo en esas rutas; no se copian snapshots de tracks ni documentación.

#465 permanece abierto por gates que su propio informe reconoce:
- Solo 12/32 skills tienen al menos tres ejercicios ejecutables; las 20 existentes siguen sin código.
- La revisión de gemelas cubrió las 25 parejas de mayor similitud, no las 105 restantes; falta una comprobación ciega de claves tras el barajado.
- Tres términos de diseño de pruebas usan una fuente cercana (pytest), no una fuente que defina directamente la técnica.
- Una opción y un ejercicio/lección fueron corregidos manualmente; se requiere revisión independiente de esos cambios.
Aunque el PR declara ejecución en Pyodide real para sus 48 ejercicios, eso no sustituye la validación del HEAD integrador ni cierra los pendientes editoriales. No se cierra ni se declara 100%.


## 24. Reconciliación de #468 — Ciberseguridad — 2026-11-28

Los 12 JSON de lecciones, los tres bancos de preguntas, el glosario track13, los ocho scripts `scripts/content_qa/sec_track13_wip` y las 22 claves q13* de soluciones ejecutables coinciden con master por SHA/valor semántico. Los 12 IDs sk130601–sk130804 están en el manifiesto. No hay delta exclusivo de contenido en esas rutas; las diferencias globales de catálogo/documentación no se copian.

#468 permanece abierto. La evidencia de revisión guardada en comentarios deja cuestiones pendientes: referencia ATT&CK «Data Component» no contrastada tras v18; referencias CP-6/CP-7/PE-* sin verificación; varios minor editoriales no aplicados; q130703008 sigue casi trivial; y la licencia del repositorio de Sysinternals no fue leída en origen (solo se redactaron hechos en palabras propias). Aunque el comentario reporta una re-revisión con 0 blocker/0 major, no es una aprobación final del contenido actual en el integrador. No se cierra ni se declara listo.


## 25. Migración de glosario a nivel de skill — 2026-11-28

Se resolvió el bloqueo de esquema que impedía medir la cobertura de glosario por skill. La asociación es opcional y compatible hacia atrás: los términos antiguos conservan `skill_id = NULL` hasta que exista una asignación revisada.

### Cambios implementados en #489

- Nueva migración `20261128_glossary_skill_id`, posterior a `20261128_shared_controls`: columna nullable `glossary_terms.skill_id`, FK a `skills.id` con `ON DELETE SET NULL` e índice.
- Modelo SQLAlchemy actualizado; `GlossaryTermRead` y la interfaz TypeScript exponen `skill_id: string | null`.
- El content loader valida que la skill exista y pertenezca al mismo track; términos con referencias huérfanas o cruzadas se omiten y cuentan como skipped.
- El hook del frontend mantiene los términos sin asociación como referencias de track y filtra los términos asociados a otras skills.
- Pruebas añadidas para ingestión de mapping válido, rechazo de skill inexistente y compatibilidad de términos antiguos.
- El auditor ahora calcula términos mapeados, skills sin término, asociaciones cruzadas y cobertura estructural preguntas+lección+glosario. Añadió `--require-skill-glossary` para activar el gate estricto cuando la migración de todos los tracks esté completa.
- Se corrigió además un bug del resumen CLI: referenciaba una clave de métrica antigua que provocaba `KeyError`.

### Asociaciones añadidas y verificadas estructuralmente

Se incorporaron 199 asociaciones de glosario a skill en 12 tracks: track07 (7), track13 (12), track16 (32), track20 (12), track21 (12), track22 (12), track23 (12), track26 (32), track27 (12), track28 (12), track29 (12) y track30 (32). En estas asociaciones no hay IDs de skill inexistentes ni asociaciones a otro track.

La cobertura aún no está completa: track07 conserva 39 términos sin mapping; track13 50; track20 42; track21 45; track22 15; track23 54; track27 41; track28 20; track29 20. Track16 tiene 32 términos mapeados pero solo 28 skills únicas; track26 tiene 32 términos mapeados pero 31 skills únicas. Track30 tiene 32/32 términos asociados a 32 skills únicas. Esos casos se mantienen visibles; no se inflan los totales.

### Estado de validación

Los cambios de código, migración y tests están escritos, pero **no se han ejecutado** en este entorno. GitHub Actions continúa fallando antes de asignar runner (H.13, `steps: null`). Por tanto, no se declara PASS para la migración, loader, API, frontend ni auditor. El siguiente gate es ejecutar la cadena Alembic upgrade/downgrade/re-upgrade, tests de loader/API y typecheck frontend en un runner funcional y guardar resultados ligados al SHA exacto.

No se toca master, producción ni datos reales. El esquema nuevo solo existe en la rama revisable #489.


## 26. Auditoría de #481 — comparación por árboles Git — 2026-11-28

Se comparó el árbol completo de #481 (`55a78b3ce163e67c3d8855b9acb693a670f8aaed`) con master (`ea3e11b59f472bb0e8842dd56ab1f740af5a4855`) y el integrador #489. La consulta recursiva no estaba truncada.

- GitHub enumera 178 rutas cambiadas en #481 frente a su base antigua; al comparar blobs contra master actual, **85 rutas ya son idénticas** y **93 tienen contenido realmente distinto**.
- Las 80 rutas de contenido que aparecen en la PR (lecciones track07/16/21, preguntas y sidecars) ya coinciden por SHA con master. `tracks.json` es un snapshot antiguo (951 skills en la rama frente a 963 en master) y no debe copiarse.
- Los 93 deltas reales se distribuyen en 32 backend, 4 frontend, 4 docs, 51 scripts, `.gitattributes` y el snapshot de currículo. Los scripts incluyen 40 artefactos de QA, cinco archivos `scripts/integracion` y `scripts/ci_local.sh`.
- El conjunto `scripts/integracion` es prometedor: separa plan, ejecución en worktree, resolutores puros y puertas; se detiene ante conflictos manuales, no hace push ni fusiona a master. Sin embargo, `plan` ejecuta `git fetch`; la documentación debe reflejarlo.
- La puerta PostgreSQL crea y elimina una base local llamada `integrar_cargador` con `DROP DATABASE ... WITH (FORCE)`. Tiene una restricción de host local, pero no se ejecutará hasta revisar la configuración local y confirmar que esa base es desechable.
- `scripts/ci_local.sh` elimina worktrees temporales con `git worktree remove --force`; requiere revisión de sus rutas generadas y del hook antes de adoptarlo.

**Decisión:** #481 continúa abierto y no mergeable (`dirty`). No se fusiona en bloque. Se preserva todo el historial y los artefactos; los 93 deltas se separan en unidades de backend, frontend, integración y QA. La próxima revisión técnica debe empezar por seguridad/entitlements, job_worker y el ciclo de vida de reservas presupuestarias, después por los resolutores y puertas de integración. No se cierra ni se declara absorbido.


## 27. Revisión adversaria adicional de track30 (#476) — 2026-11-28

Se actuó sobre los defectos concretos señalados en el informe de #476 y en #481:

- `les300601` se reescribió íntegramente en ES/EN con una explicación original del proceso Customer Development, retirando Wikipedia de `source` y `resources`; ahora cita la explicación primaria de Steve Blank. La lección conserva un ejemplo propio de prueba de demanda.
- Se corrigió `q300801006`: ahora el caso indica explícitamente que la suite incluye una prueba de regresión del módulo dependiente; la respuesta se limita a la regresión observable que cubre esa prueba, sin afirmar que una suite unitaria detecta cualquier incompatibilidad.
- Se reformularon `q300801004`, `q300801008` y `q300801009` para que describan la participación activa del navigator, la revisión continua y la colaboración real, evitando la afirmación no sustentada de «Watch the Master» y una rotación de parejas no respaldada por la fuente citada.
- Las preguntas de sk300801 ahora citan Agile Alliance XP; las de sk300804 citan el artículo original de Little (1961), DOI 10.1287/opre.9.3.383. Se añadieron fuentes citation-only al índice; no se reutiliza texto.
- El glosario track30 ya contiene 32 términos y 32 asociaciones skill_id, incluidas Velocity, Throughput y Stakeholder analysis.

**No se cierra #476.** La revisión propia reduce defectos concretos, pero no sustituye la segunda revisión adversaria independiente que el PR declaró pendiente ni la revisión completa de las 120 preguntas y 12 lecciones. Las referencias restantes a Wikipedia en preguntas de otros skills siguen siendo citation-only y deben revisarse por cercanía textual y fuente primaria antes de aceptar el lote. El contenido de #476 sigue sin promoverse como aprobado.


## 28. Cobertura de glosario ampliada — corte 2026-11-28

La asociación skill_id se amplió desde los primeros lotes hasta **23 de 35 tracks**. Se validó cada mapping contra el manifiesto vigente: cada skill asociada existe y pertenece al mismo track; en esos 23 tracks no hay skills sin término ni referencias cruzadas.

- Skills declaradas en el manifiesto: **963**.
- Skills con al menos un término de glosario asociado en los 23 tracks: **674**.
- Cobertura estructural actual: **674/963 (69,99%)**.
- Tracks completos en mapping: **23/35**.
- Tracks aún sin mapping revisado: **track01, track02, track15, track17, track19, track40, track41, track42, track43, track44, track45 y track46**.
- Skills pendientes de mapping: **289**.

Tracks completados en esta oleada: track03, track04, track05, track06, track07, track08, track09, track10, track11, track12, track13, track14, track16, track18, track20, track21, track22, track23, track26, track27, track28, track29 y track30.

El mapping es una relación estructural, no un sello de calidad editorial. Los 23 tracks todavía requieren revisión de exactitud de definiciones, procedencia/licencia, coherencia pedagógica y cobertura real del contenido. El auditor mantiene separadas estas dimensiones y el modo estricto `--require-skill-glossary` no se habilita globalmente hasta completar los 12 tracks restantes.


## 29. Cobertura estructural de glosario completa — corte 2026-11-28

Se terminó la asociación de glosario a nivel de skill en **todos los tracks del manifiesto**. La validación independiente sobre los 35 JSON de glosario y el manifiesto actual confirma:

- **35/35 tracks** con cobertura.
- **963/963 skills** con al menos un término asociado.
- **0 skills sin mapping**.
- **0 referencias a skills inexistentes**.
- **0 referencias cruzadas entre tracks**.
- **1.554 términos de glosario** en total: 1.067 asociados a una skill y 487 conservados como términos de referencia a nivel de track (`skill_id = NULL`).

Los 487 términos sin skill_id no son errores: describen conceptos transversales o referencias de track. Por eso se corrigió el significado del gate estricto: `--require-skill-glossary` exige que cada skill declarada tenga al menos un término válido y que todas las asociaciones sean referencialmente correctas; no obliga a forzar cada término transversal dentro de una skill arbitraria.

**Resultado estructural:** cobertura de glosario por skill 100%. Esto no certifica por sí solo la calidad pedagógica, precisión de cada definición, validez de fuentes/licencias ni cobertura ADR-54 completa (preguntas, lección y glosario por skill).

**Validación de ejecución:** todavía no se ha podido ejecutar el script completo ni las suites en CI. El run más reciente del branch debe comprobarse contra su SHA exacto; los runs previos fallaron antes de asignar runner. No se declara PASS del workflow ni de la migración.


## 30. Absorción verificada de siete PR fuente — 2026-11-28

Se cerraron sin merge #455, #459, #462, #463, #465, #468 y #476 tras comparar sus diffs reales (base→head), sus árboles de Git y los blobs actuales de master/#489.

| PR | Track | Lecciones/preguntas del delta | Resultado |
|---|---|---:|---|
| #455 | 28 | 15/15 idénticos | Absorbido |
| #459 | 20 | 24/24 idénticos | Absorbido |
| #462 | 23 | 15/15 idénticos | Absorbido |
| #463 | 22 | 15/15 idénticos | Absorbido |
| #465 | 29 | 15/15 idénticos | Absorbido |
| #468 | 13 | 15/15 idénticos | Absorbido |
| #476 | 30 | 13/15 idénticos; 2 corregidos en #489 | Absorbido y corregido |

Comprobaciones adicionales:
- Todos los IDs de módulos y skills de las ramas fuente existen en el manifiesto actual.
- Todos los nombres de términos originales de los glosarios fuente están preservados; las versiones del integrador añaden las asociaciones skill_id y términos de cobertura sin borrar los originales.
- Todas las entradas de fuentes de los siete PR están en el índice actual.
- Las claves de soluciones ejecutables por track están en el sidecar actual. Se resolvió una discrepancia heredada en `q120804sql003`: la rama fuente proponía `%u`, pero la pregunta y la semántica compatible de SQLite requieren `%w`; se conserva `%w`.
- Las diferencias restantes de documentación y frontend eran snapshots de métricas antiguos (810/13.001 o 924/14.141) y fueron sustituidos por el estado actual verificado: 35 tracks, 224 módulos, 963 skills, 963 archivos de lección y 1.554 términos de glosario. El conteo de preguntas 14.141 procede del último snapshot de #476; queda pendiente repetir el contador local sobre el SHA final.
- En #476 se revisaron adversarialmente las 20 preguntas de sk300801 y sk300804; no se encontró error de clave ni ambigüedad factual. La lección corregida tiene 264 palabras ES y 259 EN.

Los siete PR se cerraron **sin merge**, conservando ramas e historiales. El cierre certifica absorción/reconciliación de cambios, no ejecución de CI. No se fusionó master ni se desplegó producción.


## 31. Bloqueo de licencia de track30 — NO-GO para promoción

La revisión de integración de #481 aporta una objeción de licencia que no queda resuelta por la revisión factual realizada en #489:

- #476 declara que las 12 lecciones y 120 preguntas de track30 citan Wikipedia bajo CC BY-SA 4.0.
- Su informe indica que `les300601` contiene una paráfrasis muy cercana del artículo de Wikipedia.
- La política de contenido vigente del proyecto no permite reutilizar contenido CC BY-SA sin autorización expresa del titular y sin resolver las obligaciones de atribución/compartición aplicables.

La revisión adversaria de las 20 preguntas de sk300801/sk300804 no encontró errores factuales ni de clave, pero **no constituye autorización de derechos**. La lección tiene longitud válida, pero eso tampoco resuelve la licencia.

**Decisión:** track30 queda **NO-GO para promoción, release o despliegue** hasta que:
1. se obtenga y documente autorización/licencia compatible, o
2. se reescriban las 12 lecciones y 120 preguntas desde fuentes con licencia compatible, conservando únicamente conocimiento factual no protegido y registrando las nuevas fuentes.

Las versiones actuales se mantienen como evidencia histórica de trabajo y no deben considerarse contenido aprobado. El cierre sin merge de #476 solo certifica que el delta del PR ya estaba en master; no certifica que el contenido sea legalmente apto para el producto. No se toca master ni producción desde esta integración.


## 32. Reconciliación de PR #481 — cierre sin merge tras absorción selectiva

Se compararon los 178 paths del diff real base→head de #481 con el árbol actual de #489. Resultado del último corte: **155 blobs idénticos, 0 paths ausentes y 23 paths con versiones diferentes**. Las 23 diferencias fueron revisadas y clasificadas como versiones actuales más recientes, snapshots de métricas obsoletos o cambios de seguridad/compatibilidad ya aplicados manualmente.

### Cambios útiles absorbidos en #489

- Herramientas `scripts/integracion/{figuras,integrar,puertas,resolvers}.py` actualizadas; pruebas unitarias `test_integracion.py` preservadas.
- `scripts/ci_local.sh` ahora contabiliza frontend omitido como saltado, nunca como verde.
- Tres pruebas frontend mejoradas para rutas Windows y animación XP determinista.
- Tests backend mejorados para rutas Windows, límites de expiración y rechazo de refresh legacy.
- Seguridad: `/auth/refresh` rechaza tokens sin `sid`; los access tokens legacy siguen siendo válidos solo hasta su expiración. El entitlement expira en el instante exacto (`<=`).
- Ajustes de tipado SQLAlchemy y servicios; se preservó el código más reciente de #489 en lugar de reemplazar archivos completos.
- 46 artefactos del piloto Sonnet v2 se importaron bajo `scripts/content_qa/piloto_lecciones_sonnet_v2/` como evidencia histórica NO-GO, nunca como contenido de catálogo.

### Diferencias revisadas y no copiadas

- `backend/requirements.txt`: #489 ya usa versiones más recientes que #481.
- Sidecar de soluciones: todas las claves del source están presentes; `kind/fill` coinciden y #489 conserva además campos `code` que faltan en la rama #481.
- Sidecar SQL: se conserva `%w` para `q120804sql003`; la versión `%u` de #481 no coincide con la semántica esperada de la pregunta SQLite.
- Manifiesto: todos los módulos y skills de #481 existen en el manifiesto actual (35 tracks, 224 módulos, 963 skills).
- Glosarios track07/16/21: todos los términos fuente están preservados; #489 añade mappings y términos adicionales.
- Fuentes: todas las entradas de #481 están en el índice actual.
- Traducciones EN/ES: todas las claves de #481 existen; se conserva el wording actual.
- Documentación y catálogo frontend: snapshots antiguos sustituidos por métricas actuales; no se copian hacia atrás.

**Resultado:** #481 se cierra sin merge; sus cambios útiles se absorbieron o fueron supersedidos, sin pérdida de archivos. Su reporte local (92.302 passed/23 xfailed) pertenece al SHA de #481 y no certifica el HEAD actual de #489. No se declara CI PASS. La rama e historial de #481 se conservan.


## 33. Estado de salida de la oleada — 2026-11-28

- Único PR abierto: **#489** (draft). #481 y los PR fuente anteriores se cerraron sin merge después de absorción/reconciliación documentada.
- HEAD #489: `51ce44936d20ec743ffe75ceefd40b163976e271`.
- Comparación con master: **199 commits por delante, 0 por detrás, 167 archivos**.
- Inventario estructural: 35 tracks, 224 módulos, 963 skills, 963 archivos de lección, 1.554 términos de glosario; 963/963 skills cubiertas por al menos un término. 14.141 preguntas es el último snapshot reportado por #476 y queda pendiente de recuento local exacto.
- 46 artefactos del piloto Sonnet v2 preservados como QA histórico NO-GO.
- Integración de scripts de reconciliación, gates locales, mejoras Windows, tests y correcciones de seguridad de #481.
- **CI no ejecutado:** run más reciente `46183013041`, cuatro jobs en failure inmediato, `steps=null`, sin runner asignado. No se cuenta como PASS ni como fallo funcional.
- **Bloqueo de promoción:** track30 sigue NO-GO por CC BY-SA 4.0 hasta autorización o reescritura. También queda pendiente la ejecución real de ejercicios Pyodide/SQL y la revisión editorial completa de los tracks.
- No se fusionó master, no se desplegó producción, no se modificaron datos de alumnos ni WI.

La oleada deja la cola de PR reducida a un único integrador, pero no declara el release listo. Los gates de runtime, licencia y ejecución real siguen siendo obligatorios.


## 34. Snapshot de continuidad actualizado — 2026-11-28 19:52 UTC

- Único PR abierto: #489, draft.
- HEAD: `373408e7541f46627a322e72db9399ed1418c5af` (el snapshot se actualizará si el siguiente commit cambia el SHA).
- Comparación con master: 204 commits por delante, 0 por detrás, 167 archivos.
- Inventario: 35 tracks, 224 módulos, 963 skills, 963 archivos JSON de lección, 1.554 términos de glosario; 963/963 skills con mapping válido, 0 asociaciones inválidas. La asociación de cada lección con skill y su calidad siguen pendientes de ejecución del auditor.
- Conteo de preguntas: 14.141 es el último snapshot reportado; `CATALOG_QUESTIONS` está marcado para regeneración con `scripts/project_snapshot.py` antes del release.
- Inventario documental: 267 Markdown clasificados (27 normativos, 101 referencias, 94 históricos, 39 legales, 6 obsoletos).
- Último CI del HEAD anterior: último run observado `46183446411` (SHA `0eae92a3e30a39e195786f356de1e4ba3b55e6a9`), failure inmediato en los cuatro jobs, `steps=null`, sin runner asignado. No se ejecutó ninguna suite; no se declara PASS.
- Track30 NO-GO por licencia CC BY-SA 4.0; requiere autorización o reescritura original.
- No se fusionó master, no se desplegó producción, no se modificaron datos de alumnos ni WI.


## 35. Regresión de carga de glosarios legacy — 2026-11-29

La inspección directa de los 35 archivos de glosario encontró un caso que el resumen de cobertura no reflejaba: varios archivos con payload de lista no incluyen `track_id` en cada término. El cargador anterior solo heredaba `track_id` desde el sobre JSON de objeto; para listas dejaba el valor en `None` y omitía esas filas aunque el nombre del archivo identificara el track.

### Corrección aplicada en #489

- `backend/app/services/content_loader.py`: si el término no declara `track_id`, el loader usa primero el `track_id` del sobre y después el nombre canónico del archivo (`trackNN.json`). Un `track_id` explícito por término sigue teniendo prioridad.
- `backend/tests/integration/test_content_loader.py`: nueva regresión para payload de lista sin `track_id` en el término; exige que `trackX.json` cargue el término dentro de `trackX`.
- El loader sigue generando un ID estable por posición para términos legacy que no tienen `id`.

### Recuento estructural independiente de los JSON del HEAD inspeccionado

- 35 tracks y 963 skills declaradas en `tracks.json`.
- 1.555 términos de glosario; 1.068 con `skill_id` y 487 términos transversales sin asociación.
- 963/963 skills cubiertas por al menos un término; 0 referencias a skills inexistentes y 0 asociaciones cruzadas entre tracks.
- El recuento previo de 1.554/1.067 estaba desactualizado por una entrada añadida a track30. Track30 contiene ahora 33 términos, con 33 asociaciones de término y 32 skills únicas; una skill tiene más de un término relacionado.
- La validación de mappings se hizo contra el manifiesto actual, track por track. Es una comprobación estructural de los archivos, no una ejecución del loader ni una aprobación editorial/licencias.

### CI y límites

El commit de la regresión generó el run `46214752484` para SHA `956f28bc477a35466547a562ffae63977f6ec800`. Los cuatro jobs (backend, frontend, e2e y Android) terminaron en failure en unos segundos, con `steps=null` y sin evidencia de runner. No se ejecutó la prueba nueva ni ninguna suite. No se declara PASS.

Siguiente gate: ejecutar la prueba nueva y `TestRealCorpus` en un runner funcional; después correr cadena Alembic upgrade/downgrade/re-upgrade, suite backend, typecheck/tests/build frontend, E2E y compilación Android. Track30 permanece NO-GO por licencia hasta completar la reescritura o acreditar autorización compatible. No se toca master, producción, datos de alumnos ni WI.


## 36. Gate ejecutable para material CC BY-SA en track30 — 2026-11-29

La inspección de todo el contenido de track30 corrige el alcance que describían los cortes anteriores:

- 32 archivos de lección en total.
- 11 lecciones mantienen una referencia explícita a Wikipedia.
- 8 bancos de preguntas contienen 420 preguntas: 100 mantienen fuente Wikipedia CC BY-SA 4.0 (40 en mod3006, 40 en mod3007 y 20 en mod3008); las otras 320 citan fuentes no-Wikipedia.
- La lección `les300601` ya fue reescrita con fuente Steve Blank. Las 11 restantes citadas arriba siguen pendientes.
- El corte anterior que hablaba de 12 lecciones/120 preguntas no describe el corpus actual completo.

### Gate automático

`scripts/check_source_licenses.py` ahora inspecciona las lecciones y bancos de preguntas de track30 y falla si encuentra `wikipedia.org` o una marca explícita `CC BY-SA` en el campo `source`. La CI ya ejecuta este script en el paso de documentación/licencias. Así, track30 no puede pasar silenciosamente a promoción mientras mantenga las referencias bloqueadas.

El gate es deliberadamente conservador: retirar la URL no equivale a demostrar originalidad. Cada pieza afectada debe reescribirse desde conocimiento factual y fuentes primarias compatibles, con revisión de similitud y atribución antes de retirar el bloqueo. No se altera ni se oculta el contenido histórico.

La prueba real del gate está pendiente porque GitHub Actions sigue sin ejecutar steps en los runs observados. No se afirma que el nuevo gate haya pasado. Track30 permanece NO-GO.


## 37. Diagnóstico de GitHub Actions y snapshot — 2026-11-29

Se consultó el payload REST completo de jobs para el run `46214752484`, asociado al commit `956f28bc477a35466547a562ffae63977f6ec800`:

| Job | Conclusión | runner_id | steps |
|---|---|---:|---:|
| backend | failure | 0 | 0 |
| frontend | failure | 0 | 0 |
| e2e | failure | 0 | 0 |
| android | failure | 0 | 0 |

Los cuatro jobs terminan en aproximadamente cuatro segundos, sin runner asignado y sin pasos iniciados. Esto confirma que el workflow no llegó a ejecutar checkout, instalación ni pruebas. La evidencia disponible no identifica si la causa raíz es cuota, permisos/configuración de Actions o indisponibilidad de la plataforma; no se atribuye a un fallo del código ni se inventa una solución de configuración sin acceso a esos ajustes.

No se repite el run en bucle: los reintentos anteriores reprodujeron el mismo patrón sin runner. Se requiere restaurar la asignación de runners o ejecutar la misma cadena en un entorno local/runner alternativo y adjuntar logs ligados al SHA exacto.

Snapshot antes de este apunte:
- HEAD: `13174cb9e324f5c5e1c2768149be62d2b5d9e26a`.
- Comparación con master `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`: 213 commits ahead, 0 behind, 167 paths.
- No había run asociado a ese HEAD en la consulta realizada; el run 46214752484 corresponde al SHA anterior.
- PR #489 sigue draft. No merge, deploy ni cambio en master/producción/WI.


## 38. Reescritura y revisión de contenido track30 — 2026-11-29

### Lecciones

Se reescribieron de forma independiente las 11 lecciones que todavía citaban Wikipedia: `les300602`–`les300604`, `les300701`–`les300704` y `les300801`–`les300804`. Se conservaron IDs, skills y títulos; los cuerpos ES/EN fueron sustituidos por explicaciones originales y los ejemplos se ajustaron cuando una afirmación era demasiado absoluta o no estaba respaldada. Las 11 lecciones cumplen el rango editorial de 150–300 palabras por idioma en el recuento aplicado al contenido nuevo.

Las fuentes ahora apuntan a referencias especializadas o primarias: Steve Blank, el artículo original de Kano et al., Microsoft Research sobre experimentación controlada, What Matters sobre OKR, Mike Cohn/Mountain Goat sobre Planning Poker, Cunningham/Fowler sobre deuda técnica, TOC Institute, Dan North, Martin Fowler y el artículo original de Little. El índice de fuentes tiene 116 entradas; las nuevas referencias son citation-only, no licencias de reutilización.

### Preguntas

Los tres bancos `mod3006`, `mod3007` y `mod3008` contienen 40 preguntas cada uno (120 preguntas). Las 100 preguntas de esos bancos que tenían referencia Wikipedia recibieron fuentes especializadas/primarias por skill. Se corrigieron ocho preguntas con problemas de precisión o generalización: scoring universal 0,7 en OKR, estimación de elementos demasiado grandes, calibración de rangos, supuesto de automatización total de escenarios BDD y atribución simplista de fallos/despliegues CI. Se conservaron IDs y claves de respuesta salvo donde la corrección requería ajustar la pregunta y la opción correcta.

**Aclaración de alcance:** track30 completo tiene 420 preguntas en ocho bancos y 32 lecciones. Las 100 preguntas re-sourced son el subconjunto que antes citaba Wikipedia; las otras 320 ya tenían fuentes no-Wikipedia. No se afirma que las 420 preguntas hayan sido reescritas desde cero.

### Gate de promoción reforzado

Se añadió `content/release_gates.json` y se extendió `scripts/check_source_licenses.py` para:
- fallar si una lección o pregunta de track30 conserva Wikipedia/CC BY-SA en `source` o `resources`;
- fallar en modo cerrado mientras `track30.status` no sea `APPROVED`.

El estado permanece **NO_GO** porque falta una segunda revisión independiente de similitud/originalidad, exactitud de claves y ambigüedad de las 420 preguntas, y revisión pedagógica de las 32 lecciones. Sustituir citas no demuestra originalidad por sí solo. La promoción no se habilita hasta registrar los sign-offs y ejecutar los gates en un runner real.

### Validación

El commit de contenido es `72d84e30bc43060e6b3fb400eebe4efbd0a423b7`; el gate reforzado quedó en `ecd5d0e1aac1db1636aec14cf4262db8d0471aeb`. Ninguno cuenta como test ejecutado. GitHub Actions mantiene el bloqueo de runner documentado en §37; no se declara PASS. No se toca master, producción, datos de alumnos ni WI.


## 39. Auditoría estructural de track30 tras las correcciones — 2026-11-29

Comprobación independiente de los ocho bancos JSON contra el manifiesto actual:

- 420 preguntas, 420 IDs únicos, 32/32 skills con preguntas y ninguna skill ajena.
- Distribución: 15 preguntas por skill en los módulos 01–05 y 10 por skill en los módulos 06–08.
- 100 % con enunciado y explicación ES/EN, cuatro opciones ES/EN, índice correcto dentro de rango y fuente declarada.
- 0 referencias Wikipedia/CC BY-SA en los 420 campos `source`.
- 0 conjuntos de opciones duplicadas y 0 enunciados ES idénticos entre preguntas.
- Distribución de clave correcta por posición: [109, 110, 99, 102] para índices 0–3.
- Correcta única más larga: 112/420 ES y 138/420 EN; queda como señal de estilo para la revisión editorial, no como prueba de clave incorrecta.
- Las 32 lecciones fueron comprobadas por separado: 32/32 con metadatos bilingües, fuente sin Wikipedia/CC BY-SA y cuerpos ES/EN entre 150 y 300 palabras.

Glosario track30: 33 términos, todos con `skill_id`, 32 skills únicas; incluye «Velocidad del equipo» asociado a `sk300502`. Las asociaciones globales del glosario siguen en 963/963 skills cubiertas.

Estos resultados son validaciones estructurales del contenido fuente; no sustituyen revisión de exactitud, originalidad, pedagogía ni ejecución real del cargador. Por ello `content/release_gates.json` mantiene track30 en NO_GO.

Estado de integración en este corte:
- PR #489 HEAD: `7fb5565fcfc2508f46003969128aa87329fdc78a`, abierta y draft, 181 archivos.
- `master` sigue en `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`; coincide con el base SHA del PR.
- No se ha fusionado ni desplegado. Los jobs de Actions siguen fallando antes de asignar runner; no se atribuye un PASS a ninguna suite.



## 40. Revalidación directa del HEAD de integración — 2026-11-29

Esta sección supersede los snapshots anteriores de §§33–39 cuando difieran en HEAD, recuentos o estado de contenido. Se consultó GitHub directamente sobre la rama `feat/whetzy-clean-transform-2026-11-28`.

### Estado GitHub observado

- PR: #489, abierta y en draft; base `master`.
- HEAD: `0ca5459c7bef2898a54b716fad8430ab451063e9`.
- Base SHA de master: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- Compare API: 223 commits ahead, 0 behind; el merge-base coincide con master.
- No se ejecutó merge, no se desplegó y no se modificó master ni WI.

### Auditoría estructural repetida sobre los archivos actuales de track30

Se descargaron y analizaron directamente los 12 JSON de lecciones y los 8 bancos de preguntas de la rama:

- Lecciones: 12/12 con `body_es` y `body_en`; ambas versiones tienen entre 171 y 264 palabras, dentro del rango de 150–300. Ninguno de los 12 archivos contiene referencias `wikipedia.org` o `CC BY-SA` en su contenido.
- Preguntas: 420 registros, 420 IDs únicos; 420/420 con `skill_id`, fuente declarada, enunciado ES/EN, explicación ES/EN, cuatro opciones ES y cuatro EN, cuatro opciones distintas por idioma e índice `correct_index` entero entre 0 y 3.
- No se detectaron errores estructurales en esas comprobaciones: 0 IDs duplicados, 0 bancos sin opciones completas, 0 opciones repetidas dentro de una pregunta y 0 índices de respuesta fuera de rango.
- Ninguna de las 420 preguntas contiene `wikipedia.org` o `CC BY-SA` en los campos `source`/recursos revisados.
- Esto es una auditoría estructural directa del JSON; no es una revisión independiente de similitud/originalidad, exactitud pedagógica, ni ejecución del loader.

### GitHub Actions: evidencia y diagnóstico acotado

Run `46215702349`, asociado al HEAD `0ca5459c7bef2898a54b716fad8430ab451063e9`, finalizó `failure`. La API de jobs devuelve:

| Job | Conclusión | runner_id | steps |
|---|---|---:|---:|
| backend | failure | 0 | 0 |
| frontend | failure | 0 | 0 |
| e2e | failure | 0 | 0 |
| android | failure | 0 | 0 |

Los cuatro jobs terminaron en aproximadamente 1–2 segundos; no se asignó runner ni se inició checkout o algún step. El workflow declara `ubuntu-latest` para los cuatro jobs, por lo que el YAML visible no apunta a un runner self-hosted inexistente. La evidencia disponible no permite distinguir entre Actions deshabilitado/restringido a nivel de repositorio/organización, límites de cuenta/plan o incidencia de la plataforma. No se repiten retries idénticos ni se atribuye el fallo a código.

### Distinción importante: bloqueo de runner frente al gate de release

`content/release_gates.json` mantiene `track30.status = NO_GO`. Además, `check_track30_blocked_sources()` en `scripts/check_source_licenses.py` falla intencionalmente mientras el estado no sea `APPROVED`, incluso si las fuentes bloqueadas ya fueron sustituidas. Por tanto:

1. El fallo actual de Actions ocurre antes de ejecutar steps y no prueba nada sobre el resultado del código.
2. Una vez restaurados los runners, el paso de licencias seguirá fallando de forma deliberada hasta que se completen y registren los sign-offs requeridos.
3. No se debe cambiar el estado a `APPROVED` para conseguir un CI verde: eso falsearía el control de release.

### Trabajo pendiente real

- Obtener sign-off independiente de originalidad/similitud para las 11 lecciones reescritas y las 100 preguntas afectadas.
- Completar la revisión factual de claves y ambigüedades de las 420 preguntas y la revisión pedagógica ES/EN de las 32 lecciones/420 preguntas.
- Restaurar la ejecución de GitHub Actions mediante la revisión de la configuración de Actions a nivel de repositorio/organización o disponer de un runner alternativo autorizado.
- Ejecutar, en el SHA definitivo, las migraciones PostgreSQL fresh → downgrade → re-upgrade, tests backend, lint/typecheck, pruebas/build frontend, E2E y Android; adjuntar logs y artefactos.
- Regenerar los snapshots globales desde el mismo SHA y cerrar cualquier discrepancia documental restante.

No se concede aprobación editorial ni de licencia, no se declara CI PASS y no se cambia el estado de promoción. PR #489 permanece abierta/draft; master, producción y WI permanecen intactos.


---

## 38. Oleada 1 — proyectos: eliminar progreso derivado de un resultado no confiable

**Cambio implementado en la rama de trabajo (pendiente de ejecución de pruebas):**
- \`backend/app/api/v1/endpoints/project.py\`: SQL continúa validándose con el sandbox de servidor. Para Python y JavaScript se persiste el código, pero \`body.passed\` se ignora y el endpoint devuelve \`step_passed=false\`, \`error=server_verification_unavailable\`; no avanza el paso ni completa el proyecto.
- \`backend/app/schemas/project.py\` y el contrato TypeScript documentan que \`passed\` es un campo heredado de compatibilidad y nunca una señal confiable.
- \`ProjectScreen.tsx\` distingue pruebas locales superadas de un paso verificado; comunica la limitación ES/EN y conserva el código guardado.
- Tests backend actualizados/añadidos para Python y JavaScript, incluidos intentos con \`passed=true\` y \`passed=false\`; el smoke test deja de esperar una finalización Python no verificada.
- \`docs/API.md\` actualizado con el contrato real.

**Efecto de producto:** el progreso Python/JS puede detenerse en el paso actual hasta que exista un verificador confiable. Es una limitación explícita preferible a conceder una finalización falsificable. La ejecución local sigue siendo útil para explorar y guardar código; no se presenta como evidencia de dominio, certificado, recompensa o portfolio.

**Pendiente:** ejecutar pytest, typecheck/Vitest/E2E, comprobar persistencia y revisar si conviene introducir un estado separado de “exploración local” antes de diseñar el verificador de browser-first. No se afirma que los tests pasen.


---

## 39. Oleada 1 — duelos: persistencia confirmada e idempotencia

**Cambio implementado en la rama de trabajo (pendiente de ejecución):**
- \`backend/app/api/v1/endpoints/duels.py\`: el endpoint de respuesta adquiere bloqueo de fila al modificar el duelo; la repetición de la misma pregunta y opción devuelve el veredicto ya almacenado sin ejecutar otra vez \`apply_evidence\`. Una opción distinta para la misma pregunta devuelve 409.
- \`DuelScreen.tsx\`: ya no silencia errores ni muestra “Siguiente/Finalizar” antes de recibir respuesta confirmada. Conserva la opción seleccionada y permite reintentar esa misma opción.
- i18n ES/EN añade estados de guardado y error de confirmación.
- \`backend/tests/unit/test_duel_e1.py\` verifica replay idéntico, rechazo de opción distinta y que el contador de intentos aumente solo una vez.
- \`docs/API.md\` describe la idempotencia.

**Criterio de aceptación pendiente:** probar pérdida real de respuesta después del commit, concurrencia de dos requests iguales, expiración del duelo y navegación/retorno en el cliente. No se declaran tests ejecutados.


---

## 40. Oleada 1 — preferencias reales y estados públicos de verificación

**Preferencias de recordatorios de racha**
- Se añadió \`GET /push/preferences\` para recuperar el valor persistido \`push_streak_enabled\`.
- El frontend usa un servicio tipado; el interruptor no aparece como activado por un valor local predeterminado.
- El control espera la lectura inicial, impide cambios durante carga/guardado y solo actualiza el estado visible después del ACK del backend.
- Al activar, solicita suscripción Push primero; si no se puede suscribir, no enciende la preferencia del servidor. Al desactivar, el backend deja de enviar recordatorios y después se elimina la suscripción local.

**Certificado e informe de dominio**
- Se preserva la respuesta pública genérica para 404 (anti-enumeración).
- Los errores de red, 5xx y demás fallos operativos muestran “no se pudo verificar/consultar ahora”, con reintento; ya no se presentan como prueba de inexistencia.
- Traducciones ES/EN añadidas.

**Pendiente:** ejecutar suites y probar con backend down, 404 real, 500, pérdida de red, permiso Push denegado, endpoint VAPID sin configurar y sincronización entre dispositivos. No se declaran pruebas pasadas.

### Pruebas y documentación complementarias — recordatorios Push

- Se añadió cobertura de integración para GET /push/preferences (valor persistido y 401 sin sesión) y se incorporó la ruta GET a authz_matrix como rol user.
- El hook Push ahora comprueba el estado HTTP al registrar la suscripción y reutiliza una suscripción del navegador existente antes de intentar crear otra.
- Se añadieron tests del hook para un rechazo HTTP del backend y para registrar una suscripción ya existente.
- Las pruebas están escritas; no se han ejecutado en esta fase.


### Oleada 1 — tutor contextual por disciplina

- El prompt general dejó de presentar al tutor como experto exclusivamente en Python/IA y pasó a describir la cobertura técnica completa.
- Se incorpora la jerarquía curricular consultando track y módulo a partir de la skill asociada a la pregunta.
- Las instrucciones de ejemplo se condicionan al tipo de ejercicio: SQL, JavaScript, código que debe conservar su lenguaje, depuración, interactivos o pregunta conceptual.
- La escalada tras tres errores ya no impone un bloque Python; exige cambiar de enfoque y escoger una representación apropiada al dominio.
- Se añadió un test de integración que captura el prompt y verifica que una pregunta SQL recibe contexto curricular y reglas SQL, no una exigencia de Python.

**Pendiente:** ejecutar tests con proveedor controlado y ejemplos de distintas disciplinas; el test por tipo no sustituye una revisión de contenido ni una evaluación de calidad de respuestas reales.


### Oleada 2 — instrumento de auditoría de profundidad de lecciones

Se incorporó el script de solo lectura `scripts/audit_lesson_depth.py`. Inventaría por artefacto y skill:
- conteo ES/EN de palabras, párrafos, frases y longitud;
- estimación orientativa de tarjetas de texto según el chunking del frontend;
- paridad aproximada entre cuerpos ES/EN;
- fuente/referencias, ejemplo separado y salida;
- duración declarada y señal de densidad de lectura;
- cantidad y variedad de preguntas por skill;
- skills sin lección, IDs duplicados y JSON no legible.

Las etiquetas son avisos para priorizar revisión. No determinan calidad, veracidad, originalidad, derechos, claridad, rigor o dominio. El script no se ha ejecutado en esta tanda; queda conectado en docs/README.md y se ejecutará al realizar el inventario completo de contenido.


### Oleada 1 — Evidence: licencia y fecha de catálogo

- Retirada la fecha fija `2026-11-01`; no se sustituye por la fecha actual del navegador ni por una nueva constante sin prueba.
- La página declara que las cifras proceden de un snapshot versionado y que la fecha concreta se publicará cuando se regenere el snapshot de release.
- El pie ya no dice “contenido PSF”. Ahora diferencia software propietario y contenido original CC BY-NC-ND 4.0, y aclara que el material de terceros conserva su propia licencia, de acuerdo con el `LICENSE` raíz.
- Se retiró la clave de i18n `contentPsf` y se añadieron textos ES/EN explícitos.

**Pendiente:** generar el snapshot de catálogo con `scripts/project_snapshot.py` / `scripts/integracion/figuras.py`, comprobarlo con `scripts/check_docs.py` y validar render ES/EN antes del release. No se declaran cifras ni fecha de snapshot regeneradas en esta tanda.


### Revisión adicional — concurrencia en progreso de proyectos y tutor

- `submit-step` bloquea la fila de `ProjectSubmission` con `SELECT FOR UPDATE` para serializar envíos simultáneos. Un reintento de un paso SQL ya procesado debe recibir 409 al quedar obsoleto el número de paso; no puede reaplicar avance sobre una lectura antigua.
- El tutor reconoce también `python_exec` como runtime explícito.
- Se corrigió el docstring que todavía describía el antiguo ejemplo Python obligatorio después de tres fallos.
- Se añadió una prueba de integración para tres fallos en SQL: el tutor debe cambiar el enfoque y conservar SQL, no insertar código Python.
- Se añadió una prueba del reenvío de un paso SQL tras el primer procesamiento.

Las pruebas siguen pendientes de ejecución.


### Oleada 1/5 — composición adaptativa de misiones (primera versión)

- La asignación diaria dejó de elegir simplemente las primeras tres plantillas por ID.
- El planificador consulta el estado de skills del track elegido cuando existe; solo considera evidencia de práctica para debilidad/media de mastery.
- Si existen repasos FSRS vencidos y la skill supera la puerta de práctica, asigna una misión dedicada de un repaso vencido confirmado, más práctica y aciertos; evita el reto de combo en ese contexto. Se mantiene target 1 hasta calcular la cola exacta de preguntas elegibles.
- Si hay skills débiles o no existe aún evidencia, prioriza preguntas, aciertos y XP; no introduce combo como desafío de entrada.
- Si el dominio medio practicado es sólido (>= 0,72) y no hay debilidad ni repaso vencido, puede ofrecer un reto de precisión/combo.
- La misión de repaso solo suma cuando la pregunta respondida fue servida por la cola real `spaced_repetition_due`, no por práctica normal. Se conserva el motivo previo a que el selector de siguiente pregunta sobrescriba el estado de la sesión.
- Nuevos tests unitarios cubren composición por repasos vencidos, debilidad y mastery, además de asegurar que práctica normal no suma a la misión de repaso.

**Límite deliberado:** en esta primera versión el motivo y el skill foco no se guardan como snapshot en `UserMission`, y la duración no se personaliza por presupuesto de tiempo. El siguiente incremento de Atlas necesitará persistir `focus_skill_id`, motivo y minutos estimados por usuario/fecha (migración y UI), con una explicación visible de “por qué esta misión”. No se presenta todavía como sistema completo de expediciones personalizadas.


### Ajuste de precisión — misiones de repaso

Se retiraron los umbrales de 3 y 5 repasos de los templates iniciales. La señal disponible cuenta skills con FSRS vencido, no la cantidad real de preguntas elegibles en la cola. Mientras no se calcule esa cola con el mismo alcance, exclusiones y gates del selector de quiz, se ofrece una misión de un repaso confirmado. Así no se promete una carga de trabajo que el motor no ha medido.


### Oleada 1 — Status: alcance de health check explícito

- La página ahora se titula “Estado de API y base de datos”, y el estado verde expresa solo esos dos componentes.
- Se añadió una nota ES/EN que declara qué comprueba `/health/ready` (respuesta de API y consulta básica a DB) y qué no comprueba (tutor IA, pagos, correo, workers, notificaciones ni runtime del navegador).
- Los estados 503 y sin respuesta se describen con alcance específico, evitando el claim general “todos los sistemas operativos”.
- Los tests del helper ya cubren 200, 503 y ausencia de respuesta; no se han ejecutado.


---

## 41. Estado acumulado de implementación — corte 2026-11-29

### Cambios de integridad / confianza incorporados en la rama

| Área | Archivos principales | Cambio de comportamiento | Estado verificable |
|---|---|---|---|
| Proyectos Python/JS | backend project endpoint, ProjectScreen y contratos | El servidor ignora passed del cliente, conserva el código, bloquea progreso y completion no verificados; UI distingue tests locales de evidencia | Código y regresiones escritos; ejecución pendiente |
| Concurrencia de proyectos | endpoint y tests | SELECT FOR UPDATE para serializar mutaciones; replay del paso anterior no vuelve a avanzar | Código y regresión escritos; ejecución pendiente |
| Duelos | duel endpoint y DuelScreen | Repetir misma pregunta/opción devuelve resultado almacenado; opción distinta 409; no se avanza sin ACK | Código y regresiones escritos; ejecución pendiente |
| Preferencias Push | push endpoint, ProfileScreen y hook | Leer preferencia persistida; switch espera ACK; registro Push comprueba HTTP y reutiliza suscripción existente | Código y tests escritos; ejecución pendiente |
| Certificado / informe | CertificateScreen y MasteryReportScreen | 404 sigue neutro para anti-enumeración; fallo operativo muestra indisponibilidad temporal y reintento | Código escrito; ejecución/render pendiente |
| Tutor IA | tutor service | Contexto track/módulo/skill/tipo y reglas por runtime; se elimina ejemplo Python obligatorio tras errores | Código y tests escritos; ejecución y evaluación de respuestas pendientes |
| Evidencia pública | EvidenceScreen e i18n | Retirada fecha fija 2026-11-01; licencia de contenido corregida; snapshot no se presenta como regenerado | Código escrito; regeneración de cifras y render pendiente |
| Status | StatusPage e i18n | El estado verde se limita explícitamente a API + DB; se enumeran checks que no se ejecutan | Código escrito; render pendiente |

### Cambios de aprendizaje / adaptación incorporados

- Nuevo script audit_lesson_depth.py: inventario read-only de profundidad estructural, bilingüismo, ejemplos, referencias, duración declarada y densidad de preguntas por skill. No califica factualidad ni pedagogía.
- Las misiones diarias ya no eligen ciegamente las primeras tres plantillas por ID. La composición usa FSRS due reviews, estado BKT de práctica y el track objetivo.
- En esta primera versión, una misión de repaso se completa solo cuando la respuesta viene realmente de la cola spaced_repetition_due; una respuesta de práctica normal no incrementa esa misión.
- El umbral inicial de dominio medio (<0,72) es una heurística de composición, no un corte validado para declarar dominio ni readiness.
- Se limita la misión de repaso a un único repaso confirmado hasta disponer de un recuento exacto de preguntas elegibles. No se asignan cargas de 3/5 a partir de un simple recuento de skills vencidas.

### Aún no implementado en esta tanda

- Persistencia de focus_skill_id, motivo de selección y duración estimada por misión/usuario/fecha.
- Texto visible “por qué te recomendamos esta misión” y alternativa equivalente.
- Inventario editorial completo de cada lección/pregunta en el repositorio y revisión humana independiente.
- Capturas reales de las 38 páginas, comparación visual, revisión WCAG y prueba de lectores de pantalla.
- Threat model y pruebas adversarias del sandbox.
- Canonical plan registry, reconciliación end-to-end de billing, y revisión de flags de producción.
- Revisión jurídica profesional, clasificación de IA por finalidad y derechos por artefacto.
- Ejecución de tests, CI real con runner, pentest, beta y release.

### Regla de aceptación

Estos cambios son implementación parcial en la rama, no DONE. El cierre requiere pruebas en el SHA final, revisión independiente donde corresponda y actualización del ledger con evidencia. No se alteró manualmente AUTONOMOUS_STATE.md ni se crearon IDs de ledger paralelos.


---

## 42. Rescate selectivo de PR #408 y #409 — integridad financiera

Las PR #408 y #409 están cerradas sin merge y no están presentes en `master` ni en la rama limpia #489. Sus cambios no se descartan ni se fusionan desde sus antiguas ramas. Se rescatan selectivamente y sus migraciones se encadenan después del HEAD actual de #489 (`20261128_glossary_skill_id`) para conservar una sola línea de Alembic.

### #408 — dinero exacto y coste del libro de créditos

- `CertificationPurchase.price_usd` pasa de Float a `Numeric(10,2)` y Python usa Decimal.
- `_money` normaliza valores a céntimos desde `str(value)`, evitando ruido binario.
- La migración rechaza en modo cerrado cualquier importe histórico que cambie al convertirlo a dos decimales; no redondea silenciosamente datos históricos.
- Se añade índice parcial `ix_credit_ledger_lot_id` sobre `credit_ledger(lot_id)` cuando no es NULL, creado concurrentemente en PostgreSQL.
- Se actualizan las pruebas de dinero y de compra idempotente.

### #409 — reembolsos auditables y revocación del derecho

- Un reembolso conserva la fila de compra con `revoked_at`; no elimina el rastro financiero.
- La consulta de derecho vigente ignora las compras revocadas.
- La restricción única pasa a índice único parcial: como máximo una compra activa por usuario/track; se conserva el historial revocado y se permite recomprar.
- El downgrade se niega si existen filas revocadas, para no devolver acceso por accidente.
- La misma transaction ID de Paddle, aunque llegue con otro event_id, devuelve el registro revocado y no restaura acceso, incluso si hay otra compra activa posterior.
- Admin user detail muestra `revoked_at` para que soporte pueda distinguir compras históricas de derechos activos.
- Se actualizan regresiones de integración y webhook.

### Cadena de migraciones de #489

`20261128_glossary_skill_id` → `20261129_cert_price_numeric` → `20261129_credit_ledger_lot_idx` → `20261129_cert_purchase_revoked`.

La cadena se ha construido en el código, pero **no se ha ejecutado**. Quedan fresh install, upgrade desde el esquema anterior, downgrade/re-upgrade, Postgres real, protección frente a importes históricos con fracciones no permitidas, unique partial index y replay de webhook. No se declara test PASS ni se promociona este bloque a DONE.


---

## 43. Rescate selectivo de PR #407 — accesibilidad y precisión de promesas Free

PR #407 cerrada sin merge por la operación administrativa de cierre; su delta no se considera absorbido. Se portan los tres cambios compatibles con la estrategia vigente:
- los dos inputs de respuesta “rellenar hueco” de Quiz incorporan `aria-label` con el texto i18n ya existente; el input SQL conserva su label asociado;
- el buscador de términos de Tracks deja de eliminar `outline` en `:focus` y conserva el anillo global mediante `:focus-visible`;
- el copy del plan Free elimina “(sin límite)/(unlimited)” porque los límites diarios dependen de un feature flag; no se modifican prestaciones, quotas ni derechos del plan.

Se incorpora el test de fuente `frontend/src/test/a11y.camposYCopy.test.ts` para comprobar los inputs, el foco y el copy ES/EN. No se ha ejecutado.


### Rescate selectivo complementario — #407 y #410

- #407: etiqueta accesible en dos inputs de respuesta, foco visible en el buscador de rutas y copy Free sin promesa “unlimited” no demostrada. Se añadió test de guardas de fuente.
- #410 (ADR-98): `total_questions` es nullable en el DTO y se oculta en API a Free; Marketplace y Rutas respetan null; Evidence y Checkout no muestran contadores de tracks/cursos. No se restringe contenido ni exámenes y el tamaño/duración del examen sigue disponible.
- El helper `frontend/src/lib/catalogFigures.ts` mantiene la UI subordinada a la respuesta del servidor y no vuelve a implementar reglas de planes.
- Pruebas preparadas, sin ejecutar.



### Aclaración de ADR-98 — metadatos de examen y pantallas de catálogo

Se conserva `exam_question_count` y `exam_duration_minutes` en la respuesta del API para que el flujo de simulacro pueda mostrar el formato del examen antes de iniciarlo. En las listas de Rutas y tarjetas de Marketplace, Free no ve ni el tamaño del banco general ni el tamaño del examen; se muestra únicamente el proveedor/etiqueta. No se elimina ni cambia el examen, y el dato vuelve a estar disponible dentro del flujo del simulacro.


### Hardening complementario del rescate #408/#409

- `_money` aplica redondeo explícito `ROUND_HALF_UP` y rechaza valores negativos, no finitos o fuera del rango de `Numeric(10,2)`; se añadieron tests para los límites.
- El reembolso ahora selecciona la compra por `external_ref` con `SELECT FOR UPDATE`, de modo que dos operaciones de refund concurrentes no reescriban la fecha de revocación ni procesen la misma fila como vigente a la vez.
- Se corrigió el docstring de `grant()` para referirse al índice único parcial de compras activas y no a la antigua restricción única total.
- Se reconciliaron los documentos de base de datos, negocio y despliegue: el corte antiguo de master queda separado del estado de la rama #489. Las tres migraciones no se han ejecutado.


### Rescate selectivo de #488 — W1 seguridad operacional y ciclo de vida (2026-11-29)

#488 se cerró sin merge porque la rama contenía una mezcla de trabajo ajeno; no se fusiona ni se copia su diff entero. Se inspeccionaron sus parches de autenticación/rate limit, health, exámenes, métricas y lifecycle. Se han portado solo dos mejoras que encajan con los componentes y las tablas ya existentes en #489:

**Rate limiting compartido**
- PostgresRateLimiter se utiliza en staging y production, con upsert atómico sobre la tabla ya presente shared_rate_limit_buckets.
- El contrato se adaptó al método de #489 (environment, key, limit, window_seconds); no se importó el modelo alternativo RateLimitCounter ni la migración rate_limit_counters de #488.
- Redis se deja como adaptador local opcional y REDIS_URL ya no apunta por defecto a localhost.
- El bucket se identifica con HMAC-SHA256 usando SECRET_KEY, entorno y ventana; la BD no conserva la IP ni un SHA-256 enumerable.
- El fallo del almacén compartido provoca 503 con Retry-After. No existe bypass a tráfico ilimitado.
- Añadidas regresiones unitarias de entorno/ventana/HMAC y de factory, y middleware 503.

**Lifecycle**
- Incorporado backend/app/core/background.py para retener referencias, registrar fallos y cancelar/esperar tareas.
- main.py aplica el helper a RAG, DKT, BKT, worker de jobs, purga, referidos y jobs periódicos.
- En shutdown se cancelan primero los productores/consumidores, luego se drena telemetría y finalmente se cierra el pool DB incluso si falla el drain.
- Tests añadidos para completion, cancelación y logging de fallo.

**No portado de #488**
- exams.py añadía practice_answers a la respuesta readiness. Se deja en evaluación: requiere revisar contrato/schema/frontend/semántica y no es necesario para rate limiting.
- metric_registry.py era una primera porción parcial del Owner KPI registry, marcaba políticas de población como decisión Owner y NPS como no medido; no se integra como si fuera el registro completo.
- No se importaron docs de auditoría duplicados, paquete/lockfiles ni capturas E2E de esa rama histórica.

**Pendiente de release:** ejecutar pruebas SQLite/PostgreSQL, dos workers concurrentes, outage real de DB, expiración y limpieza de buckets, Redis opcional en dev, restart y shutdown de todos los loops. Los tests están escritos, no ejecutados.

---

## Continuidad 2026-11-29 — arquitectura Whetzy Cognitive Engine

Se incorporó [WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md](WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md) y se enlazó desde el plan integral, auditoría de brechas, plan maestro, README e inventario documental.

Decisión: desarrollar WCE como capa coordinadora sobre el motor actual, no como sustitución inmediata. C0 es auditoría de solo lectura. Las fases C0–C10 son una descomposición estratégica y no se reflejan aún como IDs/estados de ledger. Debe reconciliarse el alcance con las series 32, 51, 55 y Evidence antes de crear filas.

No se han creado tablas/migraciones WCE, no se ha hecho backfill, no se ha activado shadow mode ni se han alterado fórmulas, parámetros, alumnos o producción. La arquitectura no demuestra novedad científica ni superioridad. CI/tests, merge y deploy siguen siendo gates independientes.
 
---

## Snapshot de integración actualizado — 2026-11-29, HEAD 2124b073

Consulta directa de GitHub tras la documentación WCE:
- PR #489: abierta, draft, no fusionada; GitHub indica mergeable=true.
- Head branch: feat/whetzy-clean-transform-2026-11-28.
- HEAD: 2124b073f4458ec443e5ab8eb8d3141ad40d5250.
- Base: master en ea3e11b59f472bb0e8842dd56ab1f740af5a4855.
- 389 commits ahead, 0 behind; 245 archivos, +19.666 / -1.977.
- Run 46228641451: android, backend, frontend y e2e fallaron con steps=null; ninguna suite se ejecutó. No PASS ni fallo funcional confirmado.

La descripción de PR y los snapshots anteriores contienen cifras históricas. Este bloque es el snapshot vigente en esta consulta. No se fusiona ni despliega: mergeable no sustituye los gates y la PR sigue en draft.

---

## Última consulta de PR/CI — 2026-11-29 (antes de este addendum)

- PR #489: open, draft=true, merged=false, mergeable=true.
- Head branch: feat/whetzy-clean-transform-2026-11-28.
- HEAD observado: 93c367c1c1d8ff91b525facbf09f2ff9985aa472.
- Base: master, ea3e11b59f472bb0e8842dd56ab1f740af5a4855.
- 401 commits ahead, 0 behind; 252 archivos; +19.831 / -1.981.
- Run 46229082910: android, frontend, e2e y backend terminaron failure con steps=null. Ninguna suite se ejecutó; no es PASS ni fallo funcional demostrado.
- No se fusiona ni despliega. La condición mergeable=true no reemplaza CI ejecutable, revisión independiente ni aceptación del Owner.

Este corte precede al commit documental que añade esta sección; las cifras de HEAD/commits/diff son una fotografía, no un estado vivo.



## Reconciliación documental integral — catálogo D01–D15 — 2026-11-29

### Inventario y autoridad

- El inventario previo mostraba 270 filas, pero contenía cuatro rutas históricas duplicadas (266 rutas únicas). Se añadió `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`, se deduplicaron esas cuatro filas y el resumen quedó en 267 rutas únicas: 104 referencias-vivas, 27 normativos-vivos, 91 históricos, 39 legales y 6 obsoletos. La suma es 267; el checker `scripts/check_docs.py` debe confirmar la cobertura contra `git ls-files` en un runner real.
- El nuevo documento quedó enlazado desde `docs/README.md` y `README.md`; también se registró en `docs/INVENTARIO_DOCS.md`.
- Los documentos históricos y legales no se reescribieron de forma indiscriminada. Los históricos conservan su valor probatorio; los textos legales requieren revisión profesional y no deben alterarse como si fueran documentación técnica.
- El catálogo D01–D15 es una referencia de alcance, no una fuente de estados, una ADR ni una aceptación de release. `DECISIONS.md` y `AUTONOMOUS_STATE.md` mantienen su autoridad.

### Documentos sincronizados en esta pasada

Se actualizaron o enlazaron los siguientes documentos: `README.md`, `CLAUDE.md`, `docs/README.md`, `docs/INVENTARIO_DOCS.md`, `docs/IMPLEMENTATION_MASTER_PLAN.md`, `docs/WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md`, `docs/PRODUCT_TEARDOWN_AND_GAP_REGISTER_2026-11-29.md`, `docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md`, `docs/ARCHITECTURE.md`, `WHETZY_OPEN_RISKS.md`, `WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`, `WHETZY_NEXT_AI_HANDOFF.md`, `WHETZY_DECISIONS_AND_PENDING_WORK.md`, `WHETZY_MASTER_AUDIT_REPORT.md`, `docs/engineering/BUILD_DOCUMENTATION_INDEX.md`, `docs/engineering/MASTER_DEVELOPMENT_BACKLOG.md`, `docs/engineering/PR_INTEGRATION_LEDGER.md`, `docs/engineering/FINAL_BUILD_ACCEPTANCE_REPORT.md`, `WHETZY_ACADEMIC_ENGINE.md`, `WHETZY_ARCHITECTURE.md`, `WHETZY_BACKEND_MAP.md`, `WHETZY_FRONTEND_MAP.md`, `WHETZY_SECURITY_AUDIT.md`, `WHETZY_BUSINESS_LOGIC.md`, `WHETZY_DATABASE_AND_MIGRATIONS.md`, `WHETZY_GITHUB_DEPLOYMENT_ORDER.md`, `WHETZY_SESSION_AND_BRANCH_INVENTORY.md` y `docs/engineering/ADR_IMPLEMENTATION_MATRIX.md`.

La sincronización consiste en alcance, enlaces, límites y criterios de reconciliación; no significa que se hayan re-auditado línea por línea todos los 271 documentos. Los restantes deben revisarse por clase: normativos-vivos y referencias-vivas contra código/ledger; legales por contradicciones y revisión profesional; históricos por vigencia de sus referencias; obsoletos para confirmar que están archivados y señalados. No se debe cambiar un documento histórico solo para hacerlo parecer actual.

### Snapshot GitHub después de la sincronización

- PR #489: abierta, draft, no fusionada; base `master`; rama `feat/whetzy-clean-transform-2026-11-28`.
- HEAD observado después de la sincronización: `1eec8fce6ac975012af00d73bd22c9ce561c57a8`.
- PR: 263 archivos cambiados, +20.553 / −1.983; estos números son un snapshot, no una métrica de calidad.
- Run `46230259369` sobre ese HEAD: frontend, E2E, backend y Android terminaron en failure; la API de jobs devolvió `steps=null` en los cuatro jobs. No hay evidencia de que se ejecutara una suite. No es PASS ni demuestra fallo funcional del código.
- GitHub devuelve `mergeable=true`, pero la PR sigue draft y los gates de ejecución, revisión y aceptación no están superados. No merge ni deploy.

### Pendientes documentales para cerrar la reconciliación al 100%

1. Revisar cada uno de los 27 normativos-vivos y 104 referencias-vivas contra el código/ledger actual, no solo el catálogo estratégico.
2. Verificar los enlaces y los checks `scripts/check_docs.py` en un runner real. La actualización del inventario y los enlaces es estática; todavía no equivale a ejecución del checker.
3. Detectar snapshots de HEAD, métricas o estados antiguos que estén redactados como vigentes; convertirlos en fotografías fechadas o retirar su autoridad.
4. Revisar contradicciones entre docs de producto, arquitectura, negocio, seguridad y legal; registrar decisiones sin sobrescribir ADRs.
5. Mantener sin cambios los documentos históricos/legales cuando no haya una corrección justificada; registrar su estado en el inventario.

**Resultado:** se incorporó el catálogo y se sincronizaron los principales puntos de entrada y documentos transversales. La reconciliación de las 267 rutas inventariadas queda ABIERTA hasta ejecutar los cinco puntos anteriores con evidencia.



## C0 — segunda auditoría de código: hallazgos adicionales — 2026-11-29

Se inspeccionaron los modelos y servicios de respuestas, BKT, IRT, tutor, proyectos y privacidad en la rama de trabajo. Los hallazgos detallados y rutas están en `docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md` §25 y en el gap register.

Confirmaciones clave:
- BKT de producción carga parámetros persistidos por skill y usa guessing por pregunta; `offline_eval.bkt_prediction` usa `BKTModel()` con defaults. `Response.expected_p` corresponde a Elo, no a BKT.
- `SkillBKTParams` conserva `source` y `updated_at`, pero no una versión inmutable ni snapshot completo de parámetros por respuesta.
- JMLE de `backend/app/ml/irt_calibration.py` retorna parámetros en memoria; no se encontró llamada productiva ni escritura de resultados a Question. Placement utiliza dificultad derivada de Elo y parámetros Question; Fisher ignora guessing para selección.
- QuizAnswerRequest/Response no asocian ayudas del tutor a respuestas. ExplainRequest no lleva session_id/response_id; la telemetría LLM tampoco tiene esa asociación.
- response_time_ms llega desde el cliente y afecta el grade FSRS.
- Skill no tiene aristas skill-to-skill; unlock de módulos es secuencial por promedio. Project y ProjectStep no mapean directamente a skills; Python/JS de navegador no son evidencia server-verified.
- Hay exportación y borrado de cuenta implementados con clasificación de tablas y periodo de gracia; cualquier nuevo evento WCE debe añadirse a esos ciclos y sus pruebas.

No se ejecutaron tests ni se cambiaron contratos, fórmulas, migraciones o datos. C0 sigue abierto. La próxima implementación debe empezar por cerrar equivalencia BKT offline/producción y el contrato de evidencia/ayuda, una vez definidos versionado y privacidad.


### Control preventivo de duplicados del inventario

La auditoría detectó cuatro rutas históricas duplicadas en el inventario. Se conservaron las entradas más descriptivas, se corrigieron los totales y se añadió a `scripts/check_docs.py` una comprobación explícita de rutas duplicadas en `INVENTARIO_DOCS.md`. El workflow `.github/workflows/ci.yml` ya invoca `python scripts/check_docs.py`; la nueva comprobación está conectada al gate existente, pero todavía no se ha ejecutado en un runner funcional.


### C0 — consumidores secundarios y diseño lógico

Se amplió el rastreo a `academic.py`, `engine_metrics.py`, `simulator.py`, `scripts/calibration_curve.py`, `activity.py`, `llm_call.py` y `tutor_usage.py`. El detalle está en WCE §26. La conclusión es que `expected_p` alimenta diagnósticos Elo agregados, no BKT; las curvas sintéticas no son evidencia de calibración real; actividad usa tiempo cliente capado; y telemetría LLM deliberadamente no identifica usuarios ni texto. El diseño lógico propuesto separa snapshots de modelos y eventos minimizados de asistencia, con retención/export/delete. Todavía no se abre migración.


### BKT prior refresh versus empirical calibration

Se inspeccionó también `scripts/refresh_bkt_params.py`: deriva priors por skill desde el banco de preguntas y conserva filas marcadas `source="calibrated"`, pero no ajusta parámetros con respuestas observadas. La tabla admite `source="calibrated"`; no se encontró un job/command de calibración/promoción en la búsqueda de consumidores. No asumir que `source="calibrated"` significa que exista un pipeline productivo activo.


## Reconciliación documental — estado consolidado tras revisión de alcance — 2026-11-29

### Inventario y tratamiento por clase

El inventario actual contiene **267 rutas únicas** (27 normativos-vivos, 104 referencias-vivas, 91 históricos, 39 legales y 6 obsoletos). Se corrigieron cuatro duplicados históricos y `scripts/check_docs.py` ahora falla si reaparece una ruta duplicada. El workflow CI invoca ese checker, pero la ejecución remota sigue pendiente de un runner que ejecute pasos.

**Tratamiento aplicado:**
- **Normativos-vivos:** se revisaron las entradas y los puntos de autoridad. Se actualizaron los documentos que gobiernan producto, orquestación, contenido, experiencia, negocio, verificación, release y operaciones. `AUTONOMOUS_STATE.md` y `DECISIONS.md` se preservaron como fuentes de verdad; no se modificaron estados ni ADRs por inferencia. Los documentos específicos de una serie y los registros de sesión no se reescribieron para evitar alterar su contexto.
- **Referencias-vivas:** se actualizaron las referencias técnicas, de arquitectura, seguridad, modelos, aprendizaje, experiencia, marketplace, distribución, economía, API, capacidad y operación que reciben impacto directo de D01–D15. Los snapshots fechados mantienen su corte explícito; no se reescriben métricas históricas como si fueran actuales.
- **Históricos:** se conservan sin reescritura para mantener trazabilidad de decisiones y evidencias.
- **Legales:** no se modifican de forma automática. Requieren revisión de hechos actuales, proveedores, jurisdicción, contratos y asesoría profesional.
- **Obsoletos/cuarentena:** se conservan señalados como tales; no se borran ni se reactivan por este trabajo.

Esta pasada es una reconciliación de alcance y referencias, no una lectura línea por línea ni una revalidación técnica de cada una de las 267 rutas. Los documentos de código/operación con snapshots antiguos aún requieren verificación contra el HEAD actual cuando sus afirmaciones sean usadas para una decisión.

### Documentos y guardas modificados en esta fase

Además del catálogo, se sincronizaron los índices, inventario, plan maestro, transformación, gap register, WCE, arquitectura, mapas backend/frontend, academic engine, API/integraciones, automatizaciones, base de datos, negocio/economía, experiencia, producto, contenido, marketplace, distribución, seguridad/threat model, accesibilidad, operaciones/recovery/release, CI/calidad, scorecard/assurance, ML (IRT, BKT-vs-DKT, beta-binomial, simulación, domain report, RAG), handoff, prompts de ejecución e integración. La lista detallada de archivos modificados se conserva en el historial de commits de la rama y en la PR #489.

### Snapshot GitHub más reciente

- PR #489: OPEN, DRAFT, unmerged; rama `feat/whetzy-clean-transform-2026-11-28` → `master`.
- HEAD actual observado: `23311341f9f2a094ff160e33d46ccd459332c438`.
- Comparación con master: **493 commits ahead / 0 behind**; merge base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- PR: 300 archivos cambiados, +20.986 / −1.991.
- Run más reciente consultado: `46230887230`, conclusión `failure`; jobs Android, frontend, E2E y backend devuelven `steps=null`. No hay evidencia de tests ejecutados. No clasificar como PASS ni como fallo funcional del código.
- No se fusionó la PR ni se desplegó. El estado `mergeable=true` no sustituye los gates.

### Pendientes para cerrar documentación al 100%

1. Ejecutar `scripts/check_docs.py` y `scripts/ledger.py check` en runner real sobre el HEAD final.
2. Verificar los documentos operativos con snapshots de producción/URLs/servicios contra la infraestructura actual; no reutilizar sus estados de noviembre 2/28/29 sin comprobación.
3. Revisar todas las referencias-vivas y normativas-vivas línea por línea en sus afirmaciones materiales, priorizando seguridad, datos, contenido, pagos, contratos y release.
4. Resolver contradicciones detectadas y actualizar ADR/ledger solo con evidencia y aprobación; nunca reescribir fuentes de verdad por conveniencia.
5. Obtener revisión legal de los 39 documentos legales y confirmar proveedores/transferencias/retención actuales.

**Estado global de documentación: PARCIAL — índice y alcance reconciliados; validación exhaustiva de cada documento y checker remoto pendientes.**


### Reintento de CI sin ejecución — 2026-11-29

Se reintentaron los cuatro jobs fallidos del run `46231006749` en HEAD `333883287e0576c8755ba747e732b03ed1233d93`. El reintento volvió a fallar con `steps=[]` en backend, frontend, Android y E2E; los logs del job backend no estaban disponibles (`BlobNotFound`). No hay evidencia de ejecución de tests. El bloqueo actual es de validación remota/Actions, no un resultado de calidad del código. No merge ni deploy hasta resolverlo.


### Confirmación de callsites frontend

Se verificaron `QuizScreen.tsx`, `frontend/src/services/api.ts`, `ProjectScreen.tsx`, `backend/app/api/v1/endpoints/project.py` y `frontend/e2e/tutor.spec.ts`. El timer es cliente, el endpoint tutor no recibe vínculo de sesión/respuesta, Python/JS de proyectos es exploratorio no autoritativo y SQL sí tiene verificación server-side; los E2E del tutor usan mocks. WCE §27 conserva rutas y conclusión. C0 continúa abierto.


### Primera implementación segura de C0 — BKT prediction

En la rama se amplió `BKTModel.predict_correct` para aceptar el `p_guess` efectivo por pregunta, se amplió `offline_eval.bkt_prediction` para recibir parámetros explícitos y se añadieron tests de valores válidos/invalidos. El evaluador DB histórico conserva etiqueta de aproximado por falta de snapshot versionado. No se añadieron migraciones ni se tocó producción. Los tests aún no se han ejecutado; el CI del SHA inspeccionado devuelve jobs sin steps. La implementación no se acepta hasta ejecutar los tests y revisar el diff.


### Snapshot más reciente antes de este addendum — 2026-11-29 05:56 UTC

- HEAD: `5210648a917a05a88872c7a7bc8a0cd246e3c5cf`; PR #489 abierta, draft, unmerged.
- Comparación: 513 ahead / 0 behind; 304 archivos (+21.229 / −2.065).
- Run `46231263592`: failure en frontend/backend/Android/E2E; todos devuelven `steps=null`. No hay evidencia de test execution.
- El cambio BKT en `bkt.py` y `offline_eval.py` tiene tests añadidos, aún no ejecutados. No merge ni deploy.


### Último estado observado — 2026-11-29 05:57 UTC

HEAD antes de este addendum: `06635dfeb775f08bf357bb75e5ed3d9d956e3d31`. PR #489 OPEN/DRAFT/unmerged, 522 ahead / 0 behind, 308 archivos (+21.277 / −2.070). Run `46231347354`: Android, E2E, frontend y backend fallan con `steps=null`. No se ejecutaron suites. La corrección BKT tiene pruebas escritas, no ejecutadas; el checker documental tampoco se ha ejecutado. Bloqueo de validación remota pendiente. No merge ni deploy.


## 38. Diagnóstico de runner de GitHub Actions — 2026-11-29

Se creó `docs/CI_RUNNER_BLOCKER_2026-11-29.md` como registro operativo específico. La consulta del run `46231399557`, asociado al HEAD `7c18c11605bb8890eb856d5216a1a0b7ce475f5c`, devuelve cuatro jobs (`backend`, `frontend`, `e2e`, `android`) con `runner_id=0`, `steps=[]` y fallo inmediato. El YAML del workflow declara `runs-on: ubuntu-latest`, pero la declaración no demuestra que se haya asignado un runner.

**Interpretación permitida:** no hay evidencia de ejecución de comandos o pruebas en ese run. El estado no es PASS y tampoco demuestra un defecto funcional del código. La causa raíz (billing/minutos, permisos, política de Actions, servicio u otra) sigue sin determinarse. No se repiten retries idénticos hasta revisar los ajustes de Actions y la información visible para el Owner.

**Siguiente gate:** comprobar Actions habilitado/políticas y Billing/Actions en Settings; después obtener un run del HEAD vigente con runner y steps reales. Si no se dispone de runner hospedado, usar una alternativa aislada autorizada y registrar SHA, entorno, comandos, logs y artefactos. Mantener PR #489 en draft, sin merge ni deploy hasta ejecutar la matriz de validación completa.

Este documento no modifica el estado del ledger de serie 55 ni convierte tareas escritas en tareas verificadas. La fotografía de auditoría continúa siendo fechada y subordinada a `AUTONOMOUS_STATE.md` y `DECISIONS.md`.


## 39. Seguimiento CI tras sincronización documental — 2026-11-29

El commit de sincronización del índice, inventario y reconciliación dejó el HEAD en `4423ee5d5ec82347e02e747156108d55517b40ec`. El run automático `46231595334` para ese SHA volvió a fallar inmediatamente: los cuatro jobs (`backend`, `frontend`, `e2e`, `android`) reportan `runner_id=0`, `steps=[]`. El run intermedio `46231593180` también terminó antes de steps. No se lanzaron retries manuales idénticos. El bloqueo sigue siendo de asignación/ejecución del runner; la causa raíz no está determinada. El inventario e índice registran ahora el informe `CI_RUNNER_BLOCKER_2026-11-29.md`; el nuevo total estructural es 268 rutas únicas (27 normativos-vivos, 105 referencias-vivas, 91 históricos, 39 legales y 6 obsoletos), pendiente de `scripts/check_docs.py` ejecutado en runner.

No se actualiza ningún ítem del ledger a DONE por estos cambios documentales. No se altera `master`, no se fusiona ni despliega.


### C0 — corrección de la auditoría BKT (2026-11-29)

La inspección de `main.py`, `quiz.py`, `bkt_params.py`, `models/bkt.py` y `models/session.py` confirma que la parametrización BKT por skill sí se carga en producción: startup programa `load_registry()`, y `submit_answer()`/`apply_evidence()` llaman `ensure_params()` antes del update. El prior deriva `p_g`/`p_s` del banco; `p_l0`/`p_t` siguen en defaults. En MCQ/true_false, `guess_rate()` pasa un `p_guess` por ítem que sobrescribe el `p_g` de skill; free-response usa el `p_g` de skill. `Response` no conserva los seis parámetros efectivos ni `p_guess` efectivo, por lo que la reconstrucción histórica exacta sigue bloqueada. El valor `source=calibrated` está soportado, pero no se ha demostrado en los callsites inspeccionados un pipeline completo de calibración/promoción. Se corrigió el docstring obsoleto de `backend/app/models/bkt.py` y se documentó el hallazgo en WCE §29. Sin migraciones ni cambios de fórmulas. Auditoría estática parcial; runtime y pruebas pendientes; C0 sigue abierto.


### Última revalidación CI — 2026-11-29

Tras corregir el docstring BKT y documentar el camino de parámetros en WCE §29, los runs automáticos `46231892005` y `46231894422` para los commits `fea77277395f4dcf3ab1640feb813ffc6a922124` y `bc79ee6ed05fc0f5388c6a241fc184d44c8423a3` volvieron a fallar antes de ejecutar: cuatro jobs por run, `runner_id=0`, `steps=[]`. El HEAD `bc79ee6ed05fc0f5388c6a241fc184d44c8423a3` no tiene evidencia de ejecución backend/frontend/E2E/Android. Se actualizó `CI_RUNNER_BLOCKER_2026-11-29.md`; C0 continúa abierto y no se cambia ledger, master ni producción.


### C0 — asistencia y tiempo de respuesta (2026-11-29)

Auditoría de `schemas/session.py`, `models/session.py`, `api/v1/endpoints/tutor.py`, `services/ai/tutor.py` y `services/quiz.py`: `response_time_ms` entra desde el cliente con validación `ge=0`, se persiste y alimenta la calificación FSRS/Elo; no se observó medición independiente del servidor. El endpoint de tutor reserva/consume cuota y devuelve explicación, pero no crea vínculo durable con la respuesta posterior. `Response` no conserva eventos de tutor/pistas/revelación de soluciones. La ausencia de registro no demuestra ausencia de ayuda. `declared_unknown` es un evento distinto y no equivale a autonomía. Se actualizaron comentarios en `models/session.py` y `schemas/session.py`, y WCE §30 describe hallazgos y contratos propuestos. Sin migraciones, nuevas columnas, scoring ni cambios funcionales. C0 permanece abierto; runtime y pruebas pendientes.


### C0 — replay, exportación y borrado (2026-11-29)

Inspeccionados `offline_eval.py`, `services/data_export.py`, `account_deletion.py`, `account_lifecycle.py`, `main.py`, `models/session.py`, `models/user.py` y sus tests. Hallazgos: el evaluador BKT de DB usa defaults y omite parámetros por skill y guessing efectivo; el código lo marca como aproximado. `Response` guarda BKT/Elo before/after, expected_p, grade, question_version, selection_policy y FSRS R previa, pero no los parámetros/versiones BKT/FSRS/Elo ni el estado FSRS previo completo; no hay replay exacto. Export v2 clasifica todas las tablas con FK directa a users como EXPORTED/EXCLUDED y testea esa clasificación; excluye explícitamente device_fingerprints/fraud_review_queue y filtra secretos/campos de terceros. La purga aplica 30 días de gracia, desactiva y revoca tokens, restaura solo tras login+2FA, y ejecuta loop cada 6 h; elimina respuestas/sesiones y datos de aprendizaje, desvincula trazas, conserva registros económicos/antifraude/solicitud/auditoría y anonimiza users. La anonimización de IDs persistentes y la retención en proveedores/backups/logs siguen pendientes de verificación. Tests existen pero no se reportan ejecutados por bloqueo de runner. Se amplió WCE §31; sin cambios funcionales, migraciones ni ledger.


### C0 — matriz de retención y hallazgo newsletter (2026-11-29)

Se inspeccionaron `data_export.py`, `account_deletion.py`, `account_lifecycle.py`, `privacy.py`, modelos de analítica, autenticación, auditoría, LLM y newsletter. Se creó `WHETZY_DATA_RETENTION_MATRIX_2026-11-29.md` con categorías, finalidad, exportación, purga, periodos demostrados y brechas. Hallazgo y corrección: `newsletter_subscribers` se exportaba por email pero no estaba en las listas de purga; se añadió eliminación case-insensitive por email dentro de `_purge_user()` y una aserción de regresión con email en mayúsculas. El test está escrito, no ejecutado. `admin_action_log` y filas económicas/antifraude se conservan; IDs residuales pueden ser seudónimos correlacionables; TTLs multi-sistema para logs, proveedores o backups no están demostrados. No se inventan periodos legales. También se inspeccionó IRT JMLE: módulo de calibración offline sin acceso DB propio, bloqueado por volumen real; serving CAT estima theta con parámetros disponibles, sin pipeline productivo de calibración/promoción demostrado. Se cambió el comportamiento de purga de forma acotada (elimina la suscripción de newsletter del mismo email) y se añadió test; sin esquema, migración ni cambio de política pública. C0 permanece abierto; tests no ejecutados.


### C0 — replay del placement IRT (2026-11-29)

- Corrección puntual: `placement.py` ahora persiste `question.content_version` en cada `Response`; antes el CAT heredaba siempre el default `1`. Se añadió regresión de integración con versión `7`; pendiente de ejecución.
Auditoría de `services/placement.py`, `engine/placement.py`, `ml/irt_calibration.py`, `Response` y `StudySession`: el CAT productivo usa EAP con parámetros de pregunta leídos del banco actual (`elo_rating` convertido a dificultad, `discrimination`, `guessing`). `_rebuild_state()` reproduce las respuestas persistidas con esos parámetros actuales; no hay snapshot por respuesta/sesión de a/b/c efectivos, versión de motor/prior/grid/configuración CAT ni identificador de calibración. `question_version` no sustituye esos snapshots. La JMLE offline es pura y no consulta DB ni promueve parámetros; su documentación la limita a simulación hasta disponer de volumen real. Se añadió WCE §33 y contrato recomendado de replay. La única modificación funcional en esta revisión es persistir la versión de contenido en el evento de respuesta; no se alteraron el scoring CAT, la selección de ítems, EAP ni la calibración, y no se habilitó calibración real.


### C0 — auditoría de replay BKT/Elo/FSRS y guessing por formato (2026-11-29)

La revisión estática confirma que `Response.expected_p` conserva la predicción Elo y puede evaluarse directamente, pero no hay snapshots del rating del ítem ni K/configuración efectivos para reconstruir el ajuste. En FSRS, `Response.grade` es la nota base de XP; `_apply_engines()` puede limitar la nota enviada al scheduler a 3 en respuestas del mismo día, sin persistir esa nota efectiva. Tampoco se guardan pesos/retención, estado FSRS anterior/posterior ni `expected_time_ms` efectivo; `UserSkillState.updated_at` actúa como fecha de revisión y los reps se derivan del contador general de intentos.

Hallazgo BKT: `bkt_params.py` deriva guessing por formato/opciones y discriminación; no lee `Question.guessing` para el prior BKT. MCQ/true_false reciben override por formato; free-response hereda el `p_g` agregado de la skill. En skills mixtas, la media puede incorporar opciones de MCQ a respuestas libres. Además, los agregadores de población no filtran preguntas inactivas ni `pool`, por lo que contenido retirado y el banco reservado de simulacro puede influir en `p_s` y en el `p_g` heredado. Se corrigió el docstring inexacto de `models/bkt.py` y se documentó WCE §34. No se modificaron algoritmos ni schema: la semántica por ítem requiere decisión explícita y pruebas antes de cambiar comportamiento.

C0 permanece abierto. El evaluador BKT de DB sigue siendo aproximado; el valor Elo guardado permite evaluación de predicción, no replay de transición; FSRS no es reproducible desde las filas actuales. No se han ejecutado pruebas por el bloqueo de runner.

### C0 — cobertura incompleta de `content_version` (2026-11-29)

La inspección de `content_loader.student_view()` y `_upsert_question()` muestra que el contador solo se incrementa con cambios del mapping de contenido visible/corregible. El loader también modifica por separado `skill_id`, `difficulty_tier`, `source`, `pool`, `expected_time_ms`, `discrimination` y `guessing`; estos campos no participan en el bump. Entre ellos, `expected_time_ms` cambia la nota FSRS, `discrimination`/`guessing` cambian IRT (y discriminación afecta el prior BKT), `skill_id` cambia la skill que recibe evidencia y `pool` cambia la elegibilidad del ítem. La dificultad editorial puede cambiar el Elo sembrado cuando el ítem aún no tiene actualizaciones. `QuestionPatch` incrementa la versión para los campos que sí permite, pero no ofrece todos esos parámetros.

No se cambió `student_view`/loader: el mismo mapping se usa para asignación ORM y Content Studio, y añadir campos transitorios o cambiar semántica puede crear bumps masivos en deploy. WCE §35 define la separación requerida entre contenido visible/corregible, grader y parámetros de modelo, y los tests necesarios. Sin cambios de schema/serving. C0 sigue abierto.

### C0 — población efectiva del prior BKT (2026-11-29)

Corrección funcional acotada: `collect_populations()` y `refresh_skill_params()` ahora derivan los priors únicamente de preguntas activas del pool `practica`. Antes incluían preguntas inactivas y reservadas de simulacro, que podían alterar los parámetros agregados de la skill aunque esos ítems no estuvieran disponibles en práctica. Se añadieron pruebas unitarias parametrizadas para ambos casos y se documentó la limitación residual de skills mixtas: las respuestas free-response aún heredan el `p_g` agregado de la skill. No se cambiaron fórmulas BKT, overrides por ítem, parámetros calibrados ni schema/migraciones. Tests escritos, no ejecutados; el bloqueo de CI sigue impidiendo verificar runtime.


### C0 — contrato de revisiones inmutables (2026-11-29)

Se añadió WCE §36 como contrato de diseño para separar cuatro dimensiones: presentación, grader, parámetros de modelo y elegibilidad/entrega. Define revisiones inmutables con snapshots/hashes canónicos, la diferencia entre decisión de entrega, observación y transición por motor, compatibilidad de Response.question_version y un despliegue en fases A–E con backfill marcado como histórico no verificable. No se creó schema ni migración: antes deben validarse sesiones activas, Content Studio, exportación/purga y todos los caminos de entrega/respuesta. La corrección funcional independiente de BKT filtra ya los priors a preguntas activas del pool practica; las pruebas permanecen pendientes de ejecución.


### C0 — clasificador de revisiones en modo sombra (2026-11-29)

Implementado `backend/app/services/question_revisions.py`: vistas y hashes SHA-256 deterministas para presentación, grader, parámetros de modelo, elegibilidad/entrega y procedencia. Excluye el Elo aprendido; no asume `is_active=True` cuando el JSON no declara ese campo porque el loader actual no lo sincroniza. Content Studio `/diff` expone `revision_impact` por dimensión junto al bump legacy, sin persistir ni alterar `content_version`. Se añadieron tests unitarios para orden estable, aislamiento de dimensiones, cambios de opciones/clave, inputs de modelo, pool/active, procedencia y API. No se añadió schema ni migración. El clasificador es solo lectura sombra: no captura todavía la revisión realmente servida ni evita que `submit_answer()` use la fila mutable actual; placement también sigue reconstruyendo CAT con parámetros actuales. Tests no ejecutados por bloqueo de runner.


### C0 — fijación de entrega en placement (2026-11-29)

Corrección funcional: placement ahora guarda el track solicitado y la pregunta actualmente servida en las columnas existentes de `StudySession`. El endpoint de respuesta exige que el ID coincida con esa pregunta pendiente, y avanza/limpia el ID al servir el siguiente ítem o terminar. Antes aceptaba cualquier pregunta existente y no impedía repetir un ítem consumido; ahora esos casos reciben 409. Se mantiene fallback de track por respuestas para sesiones legacy. Se añadieron tests para pregunta real de otro track y replay; pendientes de ejecución. Sin schema/migración. Esto no congela la clave de corrección ni parámetros IRT: el submit y replay placement aún leen parámetros actuales, documentado en WCE §38.


### C0 — pool activo e histórico de placement (2026-11-29)

Se corrigió `_track_pool()`: el pool seleccionable ahora exige track y pregunta activos, tipo respondible, índice de corrección y pool no reservado. El inicio rechaza tracks retirados. Para no perder respuestas históricas al reconstruir la prueba, `include_historical=True` mantiene un lookup ampliado de ítems retirados/reservados; la selección del siguiente ítem sigue limitada al pool activo, mientras el conteo de banda/módulo reconoce también las respuestas ya dadas a preguntas posteriormente retiradas. `answer_placement()` usa el pool histórico para reconstruir y el activo para seleccionar; `get_placement_result()` usa el histórico. Tests añadidos para inactivas, track retirado y preservación de lookup histórico. Sin schema/migración. El replay todavía usa parámetros IRT y skill mapping actuales; los snapshots siguen pendientes. Tests no ejecutados.

### C0 — persistencia real de snapshots: auditoría previa a migración (2026-11-29)

Se siguió el flujo desde la entrega hasta la respuesta y se inspeccionaron modelo, servicio, schema API, exportación, purga y migraciones:

- Quiz: start_session() selecciona Question y devuelve QuestionPublic; solo guarda current_question_id/current_selection. submit_answer() vuelve a cargar Question y califica con los campos vivos. Por tanto, la pregunta efectivamente vista no queda congelada.
- Placement: start_placement() y answer_placement() también sirven QuestionPublic desde la fila actual. El guard de ID evita inyección/replay, pero no congela grader ni IRT; _rebuild_state() sigue leyendo el pool/parámetros actuales.
- Response (estado auditado antes del bloque C0): question_version era el content_version leído al responder, no un identificador de la versión entregada. La FK question_id era no-null y declaraba ON DELETE CASCADE. **Actualización 2026-11-30:** la migración session_delivery_snapshots cambia esa FK a RESTRICT y añade snapshot de entrega + resultado; una pregunta con respuestas ya no se puede borrar físicamente.
- Export/purga: build_export() serializa todas las columnas ORM de Response y StudySession; _purge_user() elimina primero responses y después study_sessions. Es compatible en principio con futuras columnas snapshot, pero exige regresiones específicas.
- Alembic: la cadena reciente observada es 20261128_shared_controls → 20261128_glossary_skill_id → 20261129_cert_price_numeric → 20261129_credit_ledger_lot_idx → 20261129_cert_purchase_revoked. El grafo completo y el estado deployed de alembic_version siguen sin verificarse.

Decisión de seguridad: no se añadieron columnas ni se generó una migración en esta pasada. Un snapshot creado al responder sería una falsificación temporal de la revisión servida. La siguiente implementación debe capturar el payload exacto en cada endpoint de entrega, consumirlo al responder, separar los parámetros editoriales de Elo aprendido, preservar el evento ante eliminación de contenido, y tratar sesiones preexistentes sin snapshot como legacy_unverifiable. WCE §40 recoge el contrato y las pruebas obligatorias.

Estado: auditoría y documentación completadas; implementación funcional de snapshots pendiente. Sin cambio de scoring, schema, FK, export ni política de retención. No se ejecutaron tests.
### C0 — ampliación: mock exam e idempotencia quiz (2026-11-29)

Se extendió la auditoría a los caminos de simulacro y reintento:

- Mock exam: MockExamAttempt persiste question_ids, duración y estado, pero score_attempt() vuelve a consultar Question y Skill al entregar el examen. La corrección, el skill_id y el domain_id usados para puntuar son los actuales, no los que existían al iniciar la prueba. Cambios de contenido o taxonomía durante una sesión pueden alterar su resultado. El campo report solo se construye al puntuar y no es una captura de entrega.
- Quiz idempotente: el lookup por event_id valida que la sesión pertenezca al usuario, pero reconstruye correct_index, explicación, source, widget_target y skill usando la Question actual. Una reentrega puede mostrar metadatos distintos de los que se usaron en la respuesta original. Para replay íntegro, el evento debe conservar la respuesta pública asociada al snapshot y el resultado ya calculado; no debe reconstruirse desde la fila mutable.
- Placement: además del ID pendiente, el endpoint sigue evaluando selected_index contra question.correct_index actual y registra question_version al responder. El CAT reconstruye con parámetros actuales; la guarda de entrega no es una garantía de snapshot.

### Corrección de precisión — grafo Alembic (2026-11-29)

Se revisó la cadena reciente: 20261128_shared_controls → 20261128_glossary_skill_id → 20261129_cert_price_numeric → 20261129_credit_ledger_lot_idx → 20261129_cert_purchase_revoked. Por tanto, las dos migraciones recientes citadas en la nota previa NO son dos puntas independientes: la cadena de certificación desciende de la migración de glossary y esta desciende de shared_controls. Se corrige la afirmación de divergencia para ese subconjunto. Todavía no se ha ejecutado alembic heads sobre el checkout/entorno, ni se ha verificado el grafo completo de las 84 migraciones; no se debe declarar que el repositorio tiene una sola cabeza hasta completar esa comprobación.

Estado: ampliación de auditoría y corrección documental. Sin cambios funcionales, schema ni migraciones. Tests no ejecutados.
### C0 — ampliación: finales de track y test-out (2026-11-29)

Se inspeccionó además `track_exam.py` y los endpoints de `exams.py`:

- `_persist_attempt()` comparte `MockExamAttempt` con el simulacro y congela IDs, pass_pct y reloj, pero no contenido ni parámetros.
- `track_exam.score_attempt()` vuelve a cargar Question y Skill para corregir y construir el desglose. Un cambio de correct_index o skill_id después del inicio puede cambiar nota y desglose.
- El endpoint de test-out vuelve a consultar Question después de puntuar y usa el skill_id/correct_index actuales para `apply_exam_evidence()`. Incluso si se congelara solo la nota, la evidencia de mastery podría asignarse a otra skill tras una reasignación editorial.
- `_serialise_mock_start()` y `_start_and_serialise()` vuelven a cargar las filas actuales para devolver las preguntas al cliente; no leen una captura asociada al intento.
- El reporte final sí se guarda en `attempt.report` y el GET de resultado lo devuelve sin recalcular. Eso protege el informe una vez enviado, pero no protege la experiencia ni el grading mientras la sesión está en curso.

Conclusión ampliada: los tres tipos de examen que comparten MockExamAttempt (certification/mock, track_final y test_out) deben migrarse conjuntamente. La captura debe servir tanto a serialización como a grading y evidencia de skill; no es correcto implementar snapshots solo en mock_exam.py.

### C0 — implementación parcial: snapshots de exámenes cronometrados (2026-11-30)

Se implementó en la rama de revisión el primer bloque funcional de snapshots en la frontera común MockExamAttempt:

- Nuevo question_snapshots JSON nullable en MockExamAttempt, con migración 20261130_exam_question_snapshots encadenada al último padre reciente inspeccionado (20261129_cert_purchase_revoked). El downgrade se niega a borrar snapshots existentes.
- Nuevo services/timed_exam_snapshots.py: construye snapshot versionado en el momento de inicio, en el orden del sorteo. Guarda payload público exacto, clave privada de corrección, explicación/target interactivo, parámetros de evidencia, skill/domain IDs y etiquetas, peso de dominio, proveedor y versión de blueprint.
- mock_exam.start_attempt() captura certificación mock y examen certificador pagado. track_exam._persist_attempt() captura final de track y test-out.
- _serialise_mock_start() y _start_and_serialise() sirven desde snapshot y fallan 409 si un intento nuevo carece de captura; ya no vuelven a consultar la pregunta mutable para la respuesta inicial.
- mock_exam.score_attempt() corrige y agrupa por dominio con los datos congelados. track_exam.score_attempt() corrige y agrupa por skill con los datos congelados.
- El test-out pasa skill_id y parámetros capturados al motor mediante proxy separado del ORM; no escribe Elo viejo sobre la fila Question actual y no necesita que esa fila sobreviva para aplicar evidencia.
- Los intentos históricos sin snapshot no se reconstruyen a posteriori: quedan marcados legacy_unverifiable, evidence_eligible=false; el test-out histórico no aplica evidencia nueva. Los schemas declaran valores por defecto para poder leer informes históricos. Un intento legacy no verificable no emite certificados; los test-outs legacy tampoco escriben evidencia de mastery. El snapshot conserva todos los dominios del track, incluso los que recibieron cero preguntas en el sorteo.
- Añadidas regresiones de integración para mutación de correct_index y reasignación de skill/domain después de servir, en final de track y mock certificador; una regresión adicional verifica que test-out aplica mastery a la skill capturada, no a la reasignada. Se cubrió también exportación y purga del snapshot.

Privacidad: build_export() incluye columnas mapeadas de mock_exam_attempts, por lo que incluye el JSON; _purge_user() ya elimina esa tabla. Se añadieron pruebas explícitas: la exportación conserva el JSON snapshot y la purga elimina el intento que lo contiene. El grafo completo de las 84 migraciones y alembic_version desplegado no se verificaron; la migración nueva extiende la cadena reciente observada, no demuestra que no existan otras cabezas. No se ha ejecutado Alembic contra una base real.

Verificación: los tests nuevos están escritos, pero no ejecutados. El bloqueo actual de GitHub Actions continúa sin runner/steps reales. No se declara CI verde ni migración aplicada.

Estado: C0 parcialmente implementado. Pendientes: validación de upgrade/downgrade, verificación total de heads/deployed, y snapshots separados para Quiz/Placement e idempotencia exacta. La política física de borrado de Question y la FK Response→Question siguen abiertas.


### C0 — implementación parcial: Quiz, Placement y retención del evento (2026-11-30)

Segundo bloque funcional incorporado sobre la misma rama:

- StudySession.current_question_snapshot congela el ítem pendiente en quiz y placement; se reemplaza solo cuando se entrega el siguiente ítem.
- Response.question_snapshot conserva el contrato de entrega al responder. question_version pasa a ser la versión capturada, no la fila viva al submit.
- Quiz corrige con la clave/answer text/widget target congelados y actualiza BKT/Elo/FSRS sobre la skill y parámetros entregados. La actualización del Elo global del ítem se copia a Question solo si la revisión editorial, mapping, parámetros y prior Elo siguen exactamente iguales.
- Response.result_snapshot conserva el QuizAnswerResponse completo. event_id reentregado al mismo dueño devuelve ese payload exacto; un evento histórico sin payload devuelve 409 y no reconstruye feedback con contenido mutable. Sesiones abiertas antiguas sin snapshot también fallan 409, sin inventar una captura tardía.
- Placement guarda snapshots de cada entrega y respuesta; el CAT reconstruye su estado con IRT parameters y skill IDs capturados. La banda y el módulo del ítem servido también se congelan; el resultado y la siembra usan mapping histórico. Los resultados placement antiguos se marcan legacy_unverifiable/evidence_eligible=false.
- La migración 20261130_session_delivery_snapshots añade current_question_snapshot, question_snapshot y result_snapshot, y cambia la FK responses.question_id de CASCADE a RESTRICT. Con historial de respuesta, borrar físicamente la pregunta falla; el loader mantiene retirada lógica. La purga de cuenta borra respuestas antes de sesiones.
- Pruebas añadidas para mutación de clave/skill en quiz y placement, replay completo por event_id, rechazo de sesión legacy, bloqueo de borrado físico, y export/purga de los snapshots.

**Privacidad y evidencia:** build_export incluye las nuevas columnas mapeadas de StudySession/Response; _purge_user elimina Response y StudySession explícitamente. Se ampliaron las regresiones de exportación y purga para los tres tipos de snapshot (timed exam, quiz, placement). EXPORT_VERSION pasa a 3 para reflejar los nuevos campos exportados. Quiz/Placement serializan respuestas concurrentes mediante lock de StudySession en PostgreSQL. No se afirma ejecución.

**Verificación:** todos los cambios están en la rama del PR #489. GitHub Actions continúa devolviendo runner_id=0 y steps=0 para backend/frontend/android/e2e; los tests no se han ejecutado. Se añadieron pruebas SQLite de upgrade/downgrade para ambas migraciones, incluyendo downgrade protector y FK RESTRICT; aún no se ejecutan. Las migraciones no se han aplicado en una base. El grafo completo de 86 ficheros y alembic_version desplegado siguen sin verificarse; la nueva cadena extiende el padre reciente observado.

**Estado:** C0 parcialmente implementado. Pendientes: ejecutar tests al recuperar runner, validar upgrade/downgrade y esquema real, comprobar todos los heads, probar replay/concurrencia de placement, y revisar de forma integral las rutas administrativas/loader que podrían intentar eliminar Skill/Question con respuestas existentes. El comportamiento actual bloquea el borrado en BD, pero un proceso de borrado de contenido podría recibir IntegrityError y debe tratarlo explícitamente.


### C0 — snapshots de transición BKT/Elo/FSRS (2026-11-30)

Se añade `Response.engine_transition_snapshot` para respuestas normales de Quiz. El JSON versionado conserva: parámetros BKT efectivos y override p_guess por pregunta, mastery antes/después (incluido posterior previo al límite de evidencia); Elo con escala, ratings anteriores, contadores y K dinámicos efectivos de alumno/ítem, probabilidad esperada; FSRS-6 con los 21 pesos, desired retention, máximo intervalo, grade base y grade efectivo tras cap del mismo día, estado FSRS anterior/posterior y log de scheduling. También congela skill_id y expected_time_ms entregados. El snapshot es independiente de `result_snapshot`, por lo que la respuesta API y su replay idempotente no cambian.

Se añadió la migración `20261130_engine_transition_snapshots` (parent `20261130_session_delivery_snapshots`), nullable y con downgrade protector; tests de migración SQLite y assertions de integración para el payload de transición. El export ORM incluye la nueva columna mapeada; la regresión explícita de export/purge a esta columna se incorporó en esta oleada. Los caminos `apply_evidence()` sin fila Response (duelos/test-out) aún no conservan ledger; el replay determinista del Quiz se incorporó en la oleada siguiente (véase § C0 — replay determinista de transiciones). Las filas históricas no se backfillean. Tests escritos, no ejecutados; no se aplicó migración; no se verificó grafo completo ni PostgreSQL. C0 sigue parcialmente implementado.


**CI después de esta oleada:** run 46249373012 sobre commit 49b91617173c0507a194d8a8e7687dbf574e5cb9; los cuatro jobs tienen `runner_id=0` y `steps=0`. Ninguna suite se ejecutó. No se afirma PASS/FAIL de tests.


Se agregan dos tests unitarios puros para la transición FSRS: cap same-day (grade base 4, grade efectivo 3) y límite de un día (grade efectivo 4). Son pruebas escritas; siguen pendientes de ejecución.


**Última comprobación 2026-11-30:** workflow 46249516395 (HEAD `e04ea55f5664fbf7a9fa1ee59de2a08d0a531bac`) terminó con los cuatro jobs en `runner_id=0`, `steps=0`. No se ejecutó backend, frontend, Android ni E2E.

### C0 — replay determinista de transiciones (2026-11-30)

Se incorporó `backend/app/services/engine_transition_replay.py` con `replay_engine_transition(snapshot)`. Reconstruye BKT usando los seis parámetros capturados y el override p_guess; aplica la regla de evidencia congelada; recalcula Elo con ratings, interacciones, K dinámico, escala y límites congelados; y ejecuta FSRS-6 con sus 21 pesos y el estado completo previo de la tarjeta. No consulta preguntas, skills, registros de usuario ni parámetros actuales.

El replay valida versión de cada algoritmo y estructura anidada. Rechaza snapshots incompletos/no compatibles, informa `verified` únicamente si todas las comprobaciones coinciden y `mismatch` con checks individuales si hay manipulación o divergencia. También recalcula el grade base a partir de respuesta/tiempo esperado y verifica independientemente el cap de mismo día.

Tests escritos: replay de práctica, declared-unknown de duelo, cap same-day, límite de un día, snapshot manipulado, versión incompatible y preestado FSRS incompleto. No ejecutados. El servicio aún no se expone como endpoint ni como job histórico; `apply_evidence()` en rutas no-Quiz todavía no persiste ledger. No se afirma replay global completo ni validación de producción.


**Comprobación posterior del replay — run 46250462715:** workflow sobre commit `18f79f280715ef9766ce42e3f56448480e42be6b`; los cuatro jobs (backend/frontend/E2E/Android) reportaron `runner_id=0`, `steps=0`. Las pruebas siguen sin ejecutarse.


**Último run de esta tanda — 46250496140:** el commit `5a508bd08b3964e380a8f94e8b056eb512596110` volvió a terminar sin asignación: backend, frontend, Android y E2E reportaron `runner_id=0`, `steps=0`. Las suites siguen sin ejecutarse.


### Continuidad — ledger de evidencia no-Quiz (duelos)

La auditoría del camino real encontró que `apply_evidence()` aceptaba una transición de auditoría opcional, pero no la propagaba a `_apply_engines()`; el endpoint de duelos guardaba el veredicto en `Duel.challenger_answers` / `Duel.opponent_answers` sin conservar el snapshot BKT/Elo/FSRS. Se cerró esa brecha en esta rama:

- `apply_evidence(..., transition_out=...)` ahora propaga el snapshot determinista común.
- Cada respuesta de duelo incorpora `engine_transition_snapshot` en el evento JSON persistido del duelo. No se crea una fila `Response` artificial ni se altera el contrato de sesiones.
- La prueba de regresión de duelo recupera el evento persistido y ejecuta `replay_engine_transition()`; exige `verified` y todas las comprobaciones superadas, además de conservar la idempotencia del retry y el incremento único de intentos.

Archivos: `backend/app/services/quiz.py`, `backend/app/api/v1/endpoints/duels.py` y `backend/tests/unit/test_duel_e1.py`. Commits de implementación/prueba: `6dab92a`, `db0bdd8`, `1dcead9`.

**Estado honesto:** el código y la prueba están incorporados, pero no ejecutados. No se afirma todavía ledger completo de todos los caminos no-Quiz: hay que inventariar explícitamente test-outs y cualquier otro caller sin `Response`, comprobar que cada evento guarda snapshot y añadir pruebas de replay por origen. Placement sigue siendo un carril distinto: su CAT reconstruye `PlacementState` desde `Response` y snapshots de entrega, pero aún falta un contrato histórico versionado de la secuencia IRT (configuración, parámetros de ítem, orden/respuestas y estado posterior por paso) y su replay independiente.

La migración `20261130_engine_transition_snapshots` solo añade la columna nullable a `responses`; el snapshot de duelo queda en el JSON del agregado `Duel` y no requiere migración adicional. No se han ejecutado suites, migraciones ni PostgreSQL; CI continúa bloqueado por ausencia de runner. PR #489 permanece draft, sin merge ni deploy.


### Continuidad — test-out y replay CAT/IRT de Placement (2026-11-29)

**Test-out:** `apply_exam_evidence()` ahora puede emitir el mismo snapshot BKT/Elo/FSRS que práctica/duelo. En un test-out aprobado y en plazo, el endpoint acumula un evento por pregunta efectivamente aplicado y lo persiste dentro de `MockExamAttempt.report.engine_transitions`. No se crean filas `Response` artificiales: el agregado del examen es el ledger natural. Se añadió una regresión de integración que recupera el informe persistido y exige replay `verified` para cada transición. Los intentos fallidos o expirados no aplican evidencia y por tanto no generan eventos de actualización de motor.

**Placement CAT/EAP:** se congela la versión/configuración del estimador en cada entrega; las respuestas llevan un ordinal estable `placement:v1:step:NNN` y `result_snapshot.placement_replay` conserva el ítem IRT entregado, resultado, configuración y posterior EAP/SE posterior. Se añadió `engine/placement_replay.py` para reconstruir y comparar cada paso con los parámetros congelados, además de pruebas de replay exacto, manipulación y rechazo de versión/secuencia incompatibles. La reconstrucción del servidor ordena ahora por ordinal, no por timestamps que pueden empatar.

**Límite explícito:** este replay verifica la secuencia histórica de actualización EAP/θ/SE con los ítems entregados. No afirma reproducir la selección CAT aleatoria: todavía no se congela el universo completo de candidatos elegibles ni el estado/semilla RNG por decisión, ni la decisión de selección paso a paso. La selección aleatoria inicial y las reglas de frontera deben tener un contrato separado antes de afirmar replay CAT completo.

Pruebas escritas, no ejecutadas. Sin runner funcional no se declara PASS. No se aplicaron migraciones, no se desplegó ni se fusionó.


### Corrección de privacidad y persistencia del ledger test-out

La primera versión colocaba los snapshots dentro de `report`, que es el informe devuelto al alumno. Se corrigió antes de cerrar la oleada: el ledger queda en una columna privada independiente `MockExamAttempt.engine_transition_ledger`, fuera del contrato público del informe. Se añadió el modelo y la migración `20261130_test_out_engine_ledger` (down_revision `20261130_engine_transition_snapshots`). El downgrade se niega a eliminar evidencia no nula. La prueba ahora lee el ledger privado. Migración aún no aplicada ni ejecutada; export/purge y pruebas de migración siguen pendientes de validación.


**Revisión adversaria del snapshot:** el contrato de replay exige `bkt.p_guess_override`; el capturador no lo estaba incluyendo. Se añadió el valor congelado al snapshot común, necesario para reproducir preguntas MCQ y test-out. Esto corrige una incompatibilidad real detectada al conectar la prueba de test-out con el replay existente. Sigue pendiente ejecutar la regresión.

**CI HEAD `0ba79373` — run `46252802340`:** REST muestra los cuatro jobs con `runner_id=0` y `steps=[]`; backend/frontend/Android fallaron inmediatamente y E2E también acabó sin steps. No se ejecutó código. No es PASS ni diagnóstico de fallo funcional.


### BKT — provenance de parámetros y calibración (2026-11-29)

Se añade `parameter_version`, `provenance`, `calibration_sample_size`, `calibration_user_count` y `calibrated_at` a `skill_bkt_params`, mediante `20261130_bkt_parameter_provenance` (down_revision `20261130_test_out_engine_ledger`). Las filas anteriores se marcan `legacy_unverified` con su versión legacy según `source`; no se inventan muestras, usuarios ni fechas de calibración. El downgrade protege cualquier versión/provenance nueva.

La derivación `bkt-content-prior-v1` ahora guarda el ID y formato de cada pregunta activa de práctica, número de opciones, discriminación, guess/slip derivados, sumas, límites y fórmula aplicada. El orden de entradas queda estable por `question_id`. `load_registry()` advierte si encuentra una fila `source=calibrated` sin versión, provenance, tamaño de muestra, número de usuarios y fecha verificados.

**Límite:** no existe todavía un pipeline de calibración/promoción que escriba evidencia `bkt-calibrated-v1`. La evaluación offline (Brier/ECE/AUC) no equivale a ajustar parámetros. Las filas antiguas con `source=calibrated` siguen cargándose por compatibilidad, pero quedan explícitamente no verificadas. No se declaran parámetros calibrados en producción. Tests y migración escritos, pendientes de ejecución.


**CI posterior a BKT provenance — run `46253263996` sobre HEAD `c546afde`:** REST confirma los cuatro jobs con `runner_id=0` y `steps=[]`; ninguno ejecutó checkout, instalación ni pruebas. No se contabiliza como PASS ni como fallo funcional. El grafo de migraciones ahora añade `20261130_test_out_engine_ledger` y `20261130_bkt_parameter_provenance` después de `20261130_engine_transition_snapshots`. La cadena sigue sin ejecutarse en SQLite/PostgreSQL desde esta sesión.


### CAT — replay de la selección (2026-11-29)

Se amplió el contrato de entrega de Placement con el objeto placement.selection: pool candidato filtrado por banda y ordenado por ID, banda/módulo y parámetros IRT de cada candidato, política aplicada, banda solicitada, uso por módulo, scores Fisher, ítem elegido y, para los primeros 15 pasos estratificados, semilla aleatoria de 128 bits e índice elegido. La selección aleatoria usa sha256-rejection-v1 (derivación uniforme y estable entre versiones de Python), no el RNG global. verify_cat_selection() valida la decisión contra ese pool y la semilla. La decisión se adjunta al snapshot de la pregunta entregada, tanto al iniciar como al avanzar.

La cobertura de pruebas añadida incluye selección estratificada, reproducción de semilla, detección de alteración del índice/ítem y selección adaptativa por Fisher. El replay demuestra consistencia con el pool congelado; no demuestra por sí solo que la consulta viva incluyera todos los ítems elegibles en el momento de entrega. Las suites siguen sin ejecutarse por el bloqueo de runners.

**Ciclo de vida:** mock_exam_attempts ya está clasificada en data_export.EXPORTED, por lo que la columna JSON privada entra en exportación genérica; account_deletion._OWNED_TABLES ya purga la fila completa. Se añadieron fixtures de regresión para exportar y purgar un ledger no vacío. Esto queda cubierto por código y pruebas escritas, no por una ejecución confirmada.


**CI de la selección CAT — run 46253953205, SHA f5c716ffd712e9e74f6827680a7a9e65b7bb251a:** los cuatro jobs (backend, frontend, Android y E2E) terminaron en 1–2 segundos con runner_id=0 y steps=[]. No hubo checkout ni ejecución de pruebas. Los cambios posteriores de documentación no alteran ese hecho; no existe PASS para esta oleada.



- 2026-11-29 · BKT calibration pipeline added as dry-run-first service + CLI. It fits only p_l0/p_t from contiguous source=practice snapshots, splits by user, requires 200 responses/30 users and ≥0.005 nats per response holdout gain, and records hashed sample provenance. Existing calibrated rows are not overwritten. Production promotion remains blocked pending explicit instrumentation of tutor/hint/solution assistance; the response model does not yet prove answers were unassisted.
- BKT registry and new engine snapshots now carry parameter version, source, verification status and provenance digest. Legacy markers remain unverified. Synthetic tests added but not executed due runnerless Actions.



- 2026-11-29 correction: calibration now fails closed on assistance provenance. The transition snapshot records calibration_eligible only when a server-supplied assistance_context explicitly says hints_used=false, tutor_used=false and solution_seen=false. The ordinary answer path currently supplies no such context, so those events are excluded; do not promote BKT parameters until assistance telemetry is wired and reviewed. Synthetic fit tests do not represent production calibration evidence.
