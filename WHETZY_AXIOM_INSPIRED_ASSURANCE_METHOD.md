> **Estado: PLAN DOCUMENTAL AUTORIZADO PARA PREPARAR LA AUDITORÍA FINAL FUTURA; PENDIENTE DE REVISIÓN Y FUSIÓN.** La metodología queda incorporada como criterio de planificación de esa auditoría, pero su ejecución sigue diferida hasta superar la puerta de entrada de la sección 16. No se ha iniciado una auditoría AXIOM completa ni se certifica el estado actual del producto.
>
> Este documento conserva y adapta el método de auditoría AXIOM de WI como referencia para una eventual auditoría de Whetzy. Su creación no autoriza a iniciar esa auditoría, ejecutar pruebas, cambiar el ledger, modificar el scorecard, tocar producción, crear herramientas, alterar arquitectura, abrir servicios externos, fusionar ni desplegar. Cualquier aplicación operativa requiere una orden y un alcance aprobados por el dueño.
>
> **Snapshot usado para preparar este documento:** repositorio Neopram/whetzy, rama master, commit ea3e11b59f472bb0e8842dd56ab1f740af5a4855, consultado el 2026-12-04. El contenido describe un método y una propuesta de transferencia; no es una auditoría nueva ni certifica el estado actual de Whetzy.
>
> **Relación con el sistema existente:** se preservan como autoridades las instrucciones de CLAUDE.md, ADR-45, docs/AUTONOMOUS_STATE.md, docs/DECISIONS.md, docs/PROTOCOLO_VERIFICACION.md y los demás documentos vivos aplicables. Este documento no las sustituye.

# WHETZY — Método de aseguramiento integral inspirado en AXIOM

## 0. Resumen ejecutivo

AXIOM se clasifica como una metodología de **auditoría forense y aseguramiento integral de sistemas de software** (*Integrated Software Systems Assurance*), con especial profundidad en realidad del código, trazabilidad arquitectónica, gobernanza técnica, seguridad, integridad de datos, verificación adversarial y preparación operativa.

No es una auditoría contable. No es únicamente una revisión de código. No es únicamente un pentest. No es una certificación ISO 27001, SOC 2, PCI DSS ni una auditoría legal independiente. Tampoco es una inspección literal línea por línea de todos los archivos.

Su rasgo diferencial es que intenta reconstruir y demostrar una cadena completa:

**objetivo y requisito → autoridad documental → código y configuración → interfaces y permisos → datos y eventos → consumidor/productor → pruebas → ejecución exact-SHA → operación → recuperación → aceptación.**

Una capacidad no se considera completa por estar descrita, por tener una clase, por estar conectada nominalmente o por tener un test escrito. Cada etapa necesita su propia evidencia.

Este documento propone trasladar esa disciplina a Whetzy, respetando la arquitectura y el sistema de gobernanza que Whetzy ya tiene. No se propone copiar la arquitectura de WI ni crear un segundo sistema de seguimiento.

## 1. Qué aporta AXIOM y qué debe conservar Whetzy

### 1.1 Aportes que justifican la transferencia

AXIOM establece una disciplina repetible para:

1. fijar repositorio, rama y SHA exactos;
2. reconstruir qué documentos tienen autoridad, cuáles son históricos y cuáles se contradicen;
3. inventariar archivos, módulos, símbolos, rutas, esquemas, pruebas y configuraciones;
4. reconstruir dependencias y puntos de composición;
5. relacionar requisitos con código, interfaz, permisos, datos y pruebas;
6. descubrir contratos rotos y capacidades que existen pero no están conectadas;
7. diferenciar código presente, integración real, test escrito, test ejecutado y operación observada;
8. documentar hallazgos con ubicación, severidad, reproducción y estado;
9. corregir con cambios mínimos y regresiones dirigidas;
10. comprobar concurrencia, idempotencia, revocación, rollback, recuperación y degradación;
11. conservar evidencia reproducible para otra sesión o verificador;
12. cerrar cada tramo con una matriz de aceptación explícita, no con una impresión global.

### 1.2 Activos metodológicos que Whetzy ya tiene

Whetzy no parte de cero. En master ya existen, entre otros, estos documentos:

| Activo existente | Función que debe conservar |
|---|---|
| CLAUDE.md | Invariantes del proyecto, reglas de ramas, autoridad de master, herramientas y restricciones. |
| docs/AUTONOMOUS_STATE.md | Fuente de verdad del progreso y de las tareas ejecutables. |
| docs/PROTOCOLO_VERIFICACION.md | Verificación código ↔ documentación ↔ producción, prueba adversaria y reglas de cierre. |
| WHETZY_ASSURANCE_FRAMEWORK.md | Modelo de dimensiones, criterios, evidencias, capas I/V/O, confianza y riesgo residual. |
| WHETZY_SCORECARD.md | Inventario histórico de dimensiones; no debe convertirse de nuevo en una puntuación subjetiva. |
| WHETZY_ASSURANCE_DIMENSIONS_121_160.md | Análisis de propuestas y ampliaciones; sus disposiciones deben reconciliarse antes de usarse como alcance vigente. |
| WHETZY_MASTER_AUDIT_REPORT.md | Hallazgos técnicos y prioridades de una auditoría previa. |
| WHETZY_SECURITY_AUDIT.md | Reconstrucción de autenticación, autorización, privacidad y riesgos de seguridad. |
| WHETZY_TESTING_AND_QUALITY.md | Inventario de pruebas, CI, calidad y brechas de cobertura. |
| WHETZY_DATABASE_AND_MIGRATIONS.md | Esquema, relaciones, Alembic y migraciones. |
| WHETZY_DEPLOYMENT_AND_RECOVERY.md y docs/RUNBOOK.md | Despliegue, backup, recuperación y operación. |
| WHETZY_SESSION_AND_BRANCH_INVENTORY.md | Historial de ramas, PR y sesiones. |
| WHETZY_HISTORICAL_DISCREPANCIES.md | Registro de contradicciones y afirmaciones retiradas. |
| WHETZY_NEXT_AI_HANDOFF.md | Reglas de continuidad y recuperación de contexto. |

**Regla de integración:** AXIOM debe complementar estos activos, no duplicarlos ni reemplazarlos. El ledger sigue siendo la fuente de verdad del progreso; el protocolo vigente sigue gobernando cómo se verifica cada tarea; el marco de aseguramiento existente sigue definiendo sus dimensiones y evidencias hasta que el dueño decida otra cosa.

### 1.3 Diferencia entre el modelo de Whetzy y el de AXIOM

El marco existente de Whetzy utiliza tres capas:

- **I — Implementación:** el artefacto y su comportamiento implementado.
- **V — Verificación:** evidencia reproducible de que cumple el criterio.
- **O — Operación:** comportamiento observado en el entorno requerido, normalmente producción o un staging expresamente aceptado como equivalente.

AXIOM describe estados más granulares: PROPOSED, DOCUMENTED, FOUND, IMPLEMENTED, INTEGRATED, TEST_AUTHORED, TEST_EXECUTED, TEST_PASSED, OPERATIONAL, RESILIENT y BLOCKED.

La transferencia recomendada es mantener el modelo I/V/O de Whetzy y utilizar los estados detallados de AXIOM como **subestados explicativos**, sin crear otro porcentaje ni otro ledger.

Ejemplo:
- Una clase encontrada puede estar FOUND, pero no necesariamente IMPLEMENTED para el requisito completo.
- Una función implementada no necesariamente está INTEGRATED.
- Un test escrito está TEST_AUTHORED, no TEST_PASSED.
- Un test local aprobado aporta evidencia V, pero no prueba O en producción.
- Una restauración local aislada no demuestra por sí sola recuperación ante desastre en el entorno real.

## 2. Clasificación profesional y límites

### 2.1 Nombre recomendado

**Auditoría integral forense y de aseguramiento de sistemas de software, basada en evidencias y con revisión adversarial.**

En inglés: *Evidence-Based Integrated Software Systems Assurance and Forensic Engineering Audit*.

### 2.2 Disciplinas que combina

- Auditoría de realidad del código y de la documentación.
- Ingeniería inversa de arquitectura y dependencias.
- Trazabilidad de requisitos y contratos.
- Auditoría de seguridad y de fronteras de confianza.
- Auditoría de integridad, persistencia y recuperación de datos.
- Auditoría de integraciones y proveedores.
- Aseguramiento de calidad y verificación exact-SHA.
- Pruebas adversariales y de resiliencia.
- Evaluación de preparación operativa y de release.
- Gobernanza técnica y continuidad del conocimiento.

### 2.3 Qué no puede afirmar

AXIOM es un método de ingeniería interno. No se ha presentado como norma certificadora acreditada ni como sustituto de auditores externos especializados. Por sí solo no otorga conformidad legal, certificación ISO, SOC 2, PCI, auditoría financiera, prueba de penetración independiente ni aprobación de tiendas.

Cuando Whetzy necesite una de esas certificaciones, el método puede preparar evidencia y descubrir brechas, pero debe incorporarse el estándar aplicable y el profesional o entidad competente.

## 3. Las 30 líneas de auditoría propuestas para Whetzy

Las 30 líneas siguientes forman un catálogo de cobertura. No significan que todas sean aplicables en todos los ciclos. Cada una debe clasificarse como APPLICABLE, NOT_APPLICABLE_YET, BLOCKED o OUT_OF_SCOPE, con motivo y disparador de revisión. Una línea no aplicable no se cuenta como completada.

### Grupo A — Autoridad, alcance y realidad del repositorio

| ID | Línea | Qué se debe demostrar |
|---|---|---|
| AXW-01 | Mandato, alcance y límites | Qué se audita, qué se excluye, qué entornos pueden consultarse y qué acciones necesitan autorización humana. |
| AXW-02 | Baseline y procedencia Git | Repositorio, rama, SHA, estado del árbol, ancestros, ramas candidatas, PR, commits, merges y divergencias. |
| AXW-03 | Autoridad documental y supersession | Qué documento manda para cada pregunta, qué fuentes son históricas, qué decisiones siguen vigentes y qué afirmaciones se contradicen. |
| AXW-04 | Requisitos, IDs y denominadores | Reconciliar requisitos, dimensiones, criterios, series y crosswalks; detectar IDs duplicados, ausentes, huérfanos y poblaciones mezcladas. |
| AXW-05 | Inventario de archivos y artefactos | Inventario exacto de código, tests, configuración, migraciones, documentación, scripts, assets y artefactos generados. |

### Grupo B — Arquitectura, contratos y recorridos funcionales

| ID | Línea | Qué se debe demostrar |
|---|---|---|
| AXW-06 | Símbolos y estructura del código | Módulos, clases, funciones, importaciones, rutas, consumidores y productores, con límites explícitos del análisis estático. |
| AXW-07 | Arquitectura y dependencias | Capas, hubs, dependencias circulares, composición de servicios, adaptadores, factories, inyección y acoplamientos. |
| AXW-08 | Ciclo de vida y composición runtime | Qué arranca, qué se construye pero permanece inactivo, orden de inicialización, shutdown, workers y dependencias opcionales. |
| AXW-09 | Contratos API/UI | Endpoints, métodos, payloads, errores, permisos, listeners, estados de interfaz y correspondencia bidireccional frontend ↔ backend. |
| AXW-10 | Trazabilidad end-to-end | Recorridos verticales completos: acción del usuario → ruta → autorización → servicio → datos/eventos → respuesta → estado visible. |

### Grupo C — Identidad, seguridad y fronteras de confianza

| ID | Línea | Qué se debe demostrar |
|---|---|---|
| AXW-11 | Identidad, autenticación y sesiones | Login, OAuth, cookies, tokens, refresh, expiración, revocación, rotación, dispositivos y sesiones concurrentes. |
| AXW-12 | Autorización y aislamiento | RBAC/ABAC, ownership por objeto, aislamiento multiusuario, planes/entitlements, acciones admin y rutas sensibles. |
| AXW-13 | Seguridad adversarial | Amenazas, abuso, rate limits, validación de entradas, CSRF, SSRF, XSS, inyección, replay, enumeración y fallos fail-open. |
| AXW-14 | Privacidad y cumplimiento de datos | Inventario de PII, base jurídica documentada, retención, exportación, borrado, minimización, subencargados y derechos. |

### Grupo D — Persistencia, configuración e integridad

| ID | Línea | Qué se debe demostrar |
|---|---|---|
| AXW-15 | Persistencia y dominios de datos | Bases, esquemas, tablas, ownership, stores, índices, claves foráneas, datos derivados y fuentes canónicas. |
| AXW-16 | Migraciones y compatibilidad | Cadena Alembic, una sola cabeza, upgrades desde estados soportados, compatibilidad de versiones, rollback y datos reales de prueba. |
| AXW-17 | Transacciones, concurrencia e idempotencia | Atomicidad, carreras, deduplicación, reintentos, locks, fencing, límites de cuota y consistencia ante fallos parciales. |
| AXW-18 | EventLedger y trazabilidad de cambios | Eventos append-only cuando corresponda, actor, correlación, integridad, outbox/inbox, proyecciones y reconciliación. |
| AXW-19 | Backup, restore y recuperación | Cobertura de todas las bases y artefactos, consistencia, cifrado, permisos, retención, restore aislado y simulacro de recuperación. |
| AXW-20 | Configuración, secretos y feature flags | Concordancia entre código, defaults, schemas, entorno, launchers, CI, proveedores y documentación; secretos sin exposición. |

### Grupo E — Ejecución, IA, integraciones y pruebas

| ID | Línea | Qué se debe demostrar |
|---|---|---|
| AXW-21 | Workers, scheduler y automatizaciones | Productores/consumidores de jobs, leases, retries, DLQ, cancelación, drenaje, reanudación, duplicados y supervisión. |
| AXW-22 | Integraciones externas y proveedores | Contratos, credenciales, scopes, quotas, términos, timeouts, redirects, errores, fallback, sandbox y reconciliación. |
| AXW-23 | IA, tutor, RAG y modelos | Versiones, fuentes, grounding, calidad, evaluación, prompt injection, aislamiento de datos, coste, límites y fallback. |
| AXW-24 | Catálogo de pruebas y cobertura | Inventario de tests; relación requisito-test; casos positivos, negativos, límites, regresión, mutación y huecos no cubiertos. |
| AXW-25 | CI, E2E, navegador, móvil y builds | Runner real, pasos ejecutados, artefactos, suites completas, browser tests, responsive, Android/iOS, empaquetado y firma. |

### Grupo F — Operación, producto, continuidad y certificación

| ID | Línea | Qué se debe demostrar |
|---|---|---|
| AXW-26 | Despliegue y control de release | Build reproducible, migraciones, secrets, environment parity, previews, release gates, rollback y verificación post-deploy. |
| AXW-27 | Observabilidad, SLO e incidentes | Logs, métricas, trazas, alertas, coste, detección, diagnóstico, propietario, resolución y aprendizaje posterior. |
| AXW-28 | Rendimiento, carga y escalabilidad | Latencia, throughput, concurrencia, saturación, límites de capacidad, degradación y coste bajo carga representativa. |
| AXW-29 | Corrección académica y experiencia de Whetzy | Fuentes/licencias de contenido, calidad de preguntas, ejecución de ejercicios, progresión, mastery, certificaciones, tutor, accesibilidad y experiencia real. |
| AXW-30 | Continuidad, revisión independiente y certificación | Handoffs, registro de hallazgos, evidencia durable, revisor adversarial, riesgo residual, criterios de cierre y certificado exact-SHA. |

### 3.1 Cobertura transversal de las líneas

Las líneas no son 30 módulos nuevos ni necesariamente 30 sesiones. Se solapan deliberadamente por trazabilidad. Por ejemplo, un flujo de compra toca contratos API, identidad, persistencia, proveedor de pagos, idempotencia, observabilidad y experiencia de usuario. Debe conservarse un único requisito y enlazarlo con todas las líneas relevantes, sin contarlo varias veces.

### 3.2 Áreas específicas de Whetzy que merecen pruebas propias

Además de la estructura técnica, el producto necesita validaciones de dominio que no pueden sustituirse por tests genéricos:

1. Banco de preguntas: integridad de IDs, opciones, respuesta correcta, explicaciones, idioma, duplicación y correspondencia con objetivos.
2. Licencias y procedencia: la fuente declarada, su versión, licencia y uso permitido deben coincidir con el contenido publicado.
3. Ejecución de código: aislamiento, límites de CPU/memoria/tiempo, salida, filesystem, red, iframe/worker y terminación.
4. Tutor IA: factualidad, grounding, citas, rechazo de incertidumbre, fuga de respuestas, consistencia y seguridad ante contenido adversarial.
5. Motor adaptativo: coherencia de BKT/FSRS/Elo/bandit, actualización de estado, sesgo, calibración y límites de inferencia.
6. Evaluación y certificaciones: reglas de aprobación, intentos, preguntas reservadas, simulacros, certificados, revocación y prevención de trampas.
7. Pagos y suscripciones: webhooks, firmas, replay, doble entrega, upgrade/downgrade, renovaciones, cancelaciones, reembolsos, créditos y entitlements.
8. Identidad y privacidad: aislamiento por usuario, OAuth, email, exportación, borrado, retención y datos enviados a proveedores.
9. Distribución: web, Android, iOS, tiendas, deep links, push, offline, versiones antiguas y upgrades.
10. Experiencia: recorridos completos reales en ES/EN, accesibilidad y compatibilidad física, no solo capturas o renderizados.

Estos diez dominios son ejemplos de especialización de AXW-29 y de las líneas técnicas relacionadas; no son una nueva lista de dimensiones ni alteran el catálogo aceptado.

## 4. Leyes operativas para aplicar el método

### Ley 1 — Identidad exacta de la evidencia

Toda afirmación debe fijar repositorio, rama, SHA, entorno, fecha y herramienta. Un resultado de otro SHA no certifica el SHA actual.

### Ley 2 — Ninguna afirmación sin ancla

Cada hallazgo debe señalar archivo, símbolo, endpoint, esquema, migración, test, run, log o artefacto. Las inferencias se etiquetan como hipótesis.

### Ley 3 — Inventario no es funcionamiento

Un archivo, una clase, una ruta o una declaración de test demuestra existencia, no comportamiento. La integración y la operación se demuestran aparte.

### Ley 4 — Trazabilidad de extremo a extremo

Los requisitos importantes se relacionan con consumidores, productores, permisos, configuración, datos, eventos, tests y observación de runtime. Toda ruptura se registra.

### Ley 5 — Una fuente canónica por dato

Si hay dos ledgers, catálogos, configuraciones o matrices que pretenden ser fuente de verdad del mismo objeto, se debe establecer cuál manda y cómo se reconcilian. No se promedian denominadores.

### Ley 6 — Diferenciar ausencia, desconexión y fallo

Como mínimo: MISSING_ARTIFACT, MISSING_SYMBOL, PARTIAL_IMPLEMENTATION, UNWIRED, CONTRACT_DRIFT, CONFIG_DRIFT, AUTHORIZATION_GAP, PERSISTENCE_GAP, TEST_MISSING, TEST_NOT_EXECUTED, TEST_FAILED, INTEGRATION_CONFLICT, OPERATIONAL_GAP y BLOCKED_EXTERNAL.

### Ley 7 — No inflar resultados

- Test escrito ≠ test ejecutado.
- Test ejecutado ≠ test aprobado.
- Suite parcial ≠ suite completa.
- CI en rojo sin runner ≠ fallo de una aserción.
- Código local ≠ código desplegado.
- Preview ≠ producción.
- Health 200 ≠ funcionamiento integral.
- Backup creado ≠ restore probado.
- E2E sintético ≠ uso con usuarios reales.
- IMPLEMENTED ≠ OPERATIONAL.

### Ley 8 — Cambios mínimos y preserve-first

Primero se reutiliza y corrige. No se crean archivos, servicios, tablas, rutas, dashboards ni sistemas paralelos por preferencia estética. Antes se traza quién importa, llama, configura, documenta, prueba y despliega.

### Ley 9 — Separación de autoridad y entornos

Leer, analizar, cambiar una rama, ejecutar pruebas, consultar staging y tocar producción son permisos diferentes. Un permiso no implica los demás. Producción, datos de usuarios, pagos live, secretos, tiendas, DNS y acciones irreversibles se mantienen bajo las autorizaciones vigentes del dueño.

### Ley 10 — Revisión adversarial y continuidad

Quien implementa no certifica por sí solo. Cada sesión registra lo hecho, lo no hecho, las pruebas exactas, el SHA, las decisiones, los riesgos y el siguiente paso. No se cierra una sesión incompleta como completada.

## 5. Estados, evidencia y hallazgos

### 5.1 Estados de madurez

Usar los estados de AXIOM como lenguaje diagnóstico, no como una segunda fuente de progreso:

| Estado | Significado |
|---|---|
| PROPOSED | Idea no aceptada como requisito. |
| DOCUMENTED | Descrita en una fuente identificada. |
| FOUND | Artefacto localizado en el SHA auditado. |
| IMPLEMENTED | Implementación encontrada que cubre el requisito examinado. |
| INTEGRATED | Productor, consumidor y contrato están conectados y trazados. |
| TEST_AUTHORED | Hay un test pertinente. |
| TEST_EXECUTED | El test se ejecutó y quedó evidencia exact-SHA. |
| TEST_PASSED | La ejecución terminó en PASS y se conserva la salida. |
| OPERATIONAL | Se observó el comportamiento en el entorno autorizado requerido. |
| RESILIENT | Fallos, recuperación, backup/restore o rollback pertinentes se probaron. |
| BLOCKED | No se puede avanzar por falta de evidencia, dependencia, entorno o autorización. |

Estos estados no deben escribirse como porcentaje. Se traducen a la capa I/V/O de Whetzy y a sus criterios/evidencias.

### 5.2 Registro de hallazgos

Cada hallazgo debe contener:

- ID estable y título.
- Línea AXW afectada.
- Requisito y fuente autoritativa.
- Severidad P0–P3 y justificación.
- Tipo de defecto de la Ley 6.
- Repositorio, rama, SHA, fecha y entorno.
- Ruta, símbolo, endpoint, esquema o test.
- Evidencia observada y procedimiento para reproducir.
- Resultado esperado y resultado real.
- Impacto en usuarios, datos, dinero, seguridad u operación.
- Dependencias y consumidores afectados.
- Cambio mínimo propuesto, cuando esté autorizado.
- Test de regresión requerido y su estado.
- Riesgo residual, bloqueo y responsable de decisión.
- Evidencia de cierre, SHA correctivo y revisor.
- Relación con un hallazgo anterior mediante supersedes; nunca borrar la historia.

### 5.3 Severidad sugerida

| Nivel | Criterio |
|---|---|
| P0 | Exposición o corrupción crítica de datos, acceso no autorizado grave, pérdida de dinero/datos, fallo de integridad con impacto inmediato o acción externa irreversible. |
| P1 | Capacidad esencial rota, frontera de seguridad importante, pagos/derechos/identidad incorrectos o bloqueo de lanzamiento. |
| P2 | Integración parcial, contrato inconsistente, cobertura insuficiente o degradación importante con mitigación. |
| P3 | Higiene, mantenibilidad, ergonomía o mejora que no bloquea la operación dentro del alcance aprobado. |

La severidad se determina por impacto y evidencia, no por el número de líneas modificadas.

### 5.4 Evidencia primaria y secundaria

Priorizar:
1. salida reproducible de comando o test;
2. run CI y sus logs;
3. artefacto generado con SHA y entorno;
4. observación directa autorizada;
5. inspección estática con ruta y símbolo;
6. documento histórico o resumen como evidencia secundaria.

La ficha de evidencia de Whetzy ya define procedimiento, prerrequisitos, esperado, observado, resultado, entorno, fecha, commit, versión del sistema, verificador, entorno del verificador, riesgo residual y supersession. Se debe reutilizar ese modelo; no crear uno paralelo sin decisión.

### 5.5 Vigencia

Una evidencia puede dejar de ser válida si:
- cambia el SHA;
- cambia un archivo del que depende;
- vence el plazo de frescura del criterio;
- cambia el proveedor, la configuración, el esquema o el entorno;
- cambia el contrato o la decisión aplicable.

La evidencia invalidada vuelve a UNKNOWN hasta repetirse o justificarse. No se conserva un PASS antiguo como si fuera actual.

## 6. Pruebas que debe incluir una auditoría de esta categoría

No todas las líneas necesitan todos los tipos de prueba. La selección se justifica por riesgo y contrato.

| Familia | Ejemplos |
|---|---|
| Positivas | El usuario autorizado puede ejecutar el flujo previsto. |
| Negativas | El usuario sin permiso, token revocado o payload inválido es rechazado. |
| Límites | Tamaños máximos, TTL, cuota, paginación, límites de concurrencia y valores extremos. |
| Adversariales | Replay, tampering, IDOR, escalada, inyección, abuso de rate-limit y datos malformados. |
| Concurrencia | Solicitudes simultáneas, doble webhook, doble submit, dos workers y dos sesiones. |
| Atomicidad | Fallo entre escritura de dominio y evento; rollback completo o outbox explícito. |
| Idempotencia | Repetir una solicitud no duplica cobros, respuestas, certificados ni tareas. |
| Crash/restart | Terminación durante una operación y recuperación sin pérdida ni repetición indebida. |
| Persistencia | Reinicio, migración, compatibilidad y lectura posterior de los datos. |
| Backup/restore | Snapshot consistente, integridad, restauración aislada y verificación de relaciones. |
| Degradación | Timeout, proveedor caído, cuota agotada, DB lenta y ausencia de credenciales. |
| UI/E2E | Interacción real, estado de error, recuperación, teclado, lector de pantalla y dispositivos. |
| Rendimiento | Carga representativa, saturación y latencia bajo objetivos definidos. |

No se deben realizar pruebas destructivas o de producción sin autorización y entorno de prueba adecuado.

## 7. Secuencia propuesta para una futura auditoría AXIOM-Whetzy

Esta secuencia es una propuesta de orden, no una autorización para iniciar las fases.

### Fase 0 — Mandato y preflight

- Aprobación del dueño del alcance y de los entornos.
- Confirmar que no hay otra sesión escribiendo en la misma copia.
- Leer CLAUDE.md y las instrucciones vigentes.
- Comprobar la rama master, SHA, árbol limpio, ramas y PR actuales.
- Identificar las reglas de protección, hooks y consecuencias de un merge.
- Fijar qué acciones son solo lectura y cuáles requieren aprobación separada.

**Criterio de salida:** alcance, permisos, baseline y exclusiones documentados.

### Fase 1 — Reconciliación documental y de autoridad

- Inventariar el corpus de documentos y su hash.
- Clasificar cada documento como normativo vivo, referencia, propuesta, histórico, archivado, contradictorio o pendiente.
- Reconciliar scorecards, dimensiones, planes, decisiones, ledgers y handoffs.
- Verificar los documentos frente a sus SHAs de origen.
- Identificar afirmaciones antiguas que ya no pueden tratarse como actuales.

**Criterio de salida:** mapa de autoridad y supersession con huecos semánticos explícitos.

### Fase 2 — Baseline forense del repositorio

- Inventario de rutas, archivos, módulos, tests, configs, migraciones y artefactos.
- Identidad de blobs y referencias de Git.
- Inventario de ramas, PR, commits y workflows.
- Identificación de archivos compartidos y conflictos de integración.

**Criterio de salida:** manifiesto reproducible del árbol auditado.

### Fase 3 — Arquitectura y dependencias

- Mapa de capas y composición.
- Grafo estático de imports.
- Registro de dependencias dinámicas, factories, adapters y dependency injection.
- Identificación de hubs, ciclos y fronteras entre módulos.
- Relación entre entrypoints, servicios y procesos.
- Diferenciar servicio construido, conectado, iniciado y observable.

**Criterio de salida:** atlas arquitectónico con límites del análisis declarados.

### Fase 4 — Contratos y recorridos verticales

- Ruta ↔ listener UI ↔ esquema de request/response.
- Autorización por endpoint y por objeto.
- Servicio ↔ transacción ↔ tabla/evento.
- Errores HTTP ↔ mensajes de interfaz.
- Recorridos críticos de alumno, administrador, pagos, tutor, certificación y contenido.
- Relación requisito → módulo → test.

**Criterio de salida:** matriz de contratos y flujos completos, con rupturas identificadas.

### Fase 5 — Datos, configuración y seguridad

- Inventario de almacenes y propietarios.
- Migraciones, constraints y compatibilidad.
- Atomicidad, idempotencia y carreras.
- Logs/audit events y consistencia.
- Backup/restore.
- Configuración, variables, defaults, schemas y feature flags.
- Secretos, privacidad, autenticación y autorización.
- Threat model y pruebas negativas.

**Criterio de salida:** mapas de persistencia, configuración y fronteras de seguridad.

### Fase 6 — Gap analysis y reparación autorizada

La auditoría y la implementación deben ser trabajos separables.

- Crear el registro de brechas con ubicación exacta.
- Priorizar P0–P3.
- Identificar qué se corrige, qué se acepta como riesgo y qué está bloqueado.
- Proponer un cambio mínimo con dependencias y rollback.
- Crear tests antes o junto con la corrección.
- Trabajar únicamente en la rama y superficie autorizadas.

**Criterio de salida:** brechas reproducibles, plan de corrección y aprobación del alcance de cambios.

### Fase 7 — Verificación exact-SHA

- Ejecutar la suite completa definida por el protocolo vigente.
- Registrar comando, intérprete, sistema, dependencias, SHA, fecha y salida.
- Separar test de unidad, integración, E2E, visual, móvil, migraciones y seguridad.
- Ejecutar los casos adversariales pertinentes.
- Adjuntar artifacts/logs de CI y resultado del verificador local.
- Distinguir runner no asignado, job no iniciado y test realmente fallido.

**Criterio de salida:** matriz PASS/FAIL/ERROR/BLOCKED/NOT_RUN exact-SHA.

### Fase 8 — Operación, resiliencia y recuperación

Solo con autorización y entorno explícito:

- Arranque limpio.
- Health y readiness.
- Dependencias degradadas.
- Observabilidad y alertas.
- Backup y restore.
- Reinicio, rollback y recuperación.
- Flujos reales de navegador/dispositivo.
- Prueba de aceptación en staging o producción según el criterio.

**Criterio de salida:** evidencias O y de resiliencia, no inferidas desde tests locales.

### Fase 9 — Revisión independiente y certificación por alcance

- Revisor distinto intenta refutar los cierres.
- Verifica hallazgos, fixes y evidencias.
- Reabre falsos cierres, tests no reproducibles y requisitos sin cobertura.
- Registra riesgos aceptados por el dueño.
- Emite un informe de certificación con alcance, SHA, entorno, criterios cumplidos, límites y elementos no certificados.

**Criterio de salida:** no una declaración genérica de «Whetzy está al 100%», sino una certificación delimitada por versión y alcance.

## 8. Entregables que produciría una aplicación completa

Los siguientes son artefactos posibles del programa de auditoría. No se deben crear todos de antemano ni duplicar documentos existentes; primero se determina qué ya existe y qué está actualizado.

1. Audit Charter: objetivo, alcance, exclusiones y autorizaciones.
2. Baseline Manifest: árbol exacto, archivos y SHA.
3. Document Authority Ledger: documentos vivos, históricos y superseded.
4. Branch/PR Provenance Register: ramas, PR, commits, conflictos y reconciliación.
5. Requirements & Acceptance Reconciliation: IDs, denominadores y criterios.
6. Source Symbol Index: módulos, clases, funciones, rutas y pruebas.
7. Architecture & Dependency Atlas: dependencias, composition roots y lifecycle.
8. UI/API Contract Matrix: rutas, payloads, permisos y consumers.
9. End-to-End Execution Graph: flujos verticales.
10. Data/Persistence Map: bases, tablas, propietarios, eventos y ficheros.
11. Migration & Compatibility Matrix: upgrades, rollback y versiones.
12. Configuration Synchronization Matrix: schemas, defaults, ENV y consumers.
13. Security & Trust-Boundary Register: identidades, permisos, amenazas y evidencia.
14. External Integration Register: proveedor, scopes, términos, quotas y fallback.
15. Test Inventory & Coverage Crosswalk: requisito ↔ test ↔ ejecución.
16. Runtime/CI/Build Evidence Matrix: SHA, ambiente, runs y resultados.
17. Backup/Restore & Resilience Report.
18. Master Findings Register.
19. Gap Ledger.
20. Remediation & Dependency Plan.
21. Independent Adversarial Review Record.
22. Final Scope Certification & Continuation Handoff.

Cada entregable debe tener propietario, autoridad, baseline y estado. Un artefacto no se considera vigente simplemente porque exista.

## 9. Reglas de continuidad entre sesiones y modelos

Cada sesión de auditoría debe cerrar con un registro autosuficiente:

- ID de sesión y objetivo.
- Repositorio, rama, SHA inicial y SHA final.
- Read-set exacto: archivos, PR, commits, workflows y logs consultados.
- Método y comandos utilizados.
- Hallazgos nuevos y hallazgos refutados.
- Archivos modificados y motivo.
- Pruebas ejecutadas, no ejecutadas y resultados.
- Aprobaciones o decisiones pendientes.
- Riesgos residuales.
- Pendientes ordenados y dependencias.
- Siguiente paso concreto y criterio de cierre.

El siguiente modelo no debe inferir el progreso a partir de la fecha o de la última conversación. Debe leer el checkpoint y contrastarlo con el estado real de Git.

### 9.1 Regla contra trabajo duplicado

Antes de reabrir una línea:

1. comprobar si ya existe un artefacto equivalente;
2. comprobar su SHA de origen;
3. determinar si fue superseded;
4. revisar el hallazgo y la evidencia original;
5. repetir únicamente la parte cuya evidencia caducó o cuyo código cambió.

No repetir una auditoría completa por no haber leído su handoff. No aceptar un handoff sin contrastar el repositorio.

## 10. Cómo medir el resultado sin volver a los porcentajes subjetivos

No debe publicarse un porcentaje global nuevo por el mero hecho de tener 30 líneas de auditoría.

El informe debe mostrar:

- líneas aplicables, diferidas, bloqueadas y excluidas;
- requisitos identificados y reconciliados;
- criterios con evidencia vigente y criterios desconocidos;
- tests escritos, ejecutados, aprobados y fallidos;
- hallazgos P0/P1 abiertos, corregidos y verificados;
- capacidades operativas observadas;
- pruebas de resiliencia completadas;
- riesgos aceptados;
- dependencias externas y decisiones del dueño pendientes.

Si se utiliza el sistema I/V/O existente, sus indicadores se calculan desde evidencias vigentes y criterios aprobados. Se mantiene UNKNOWN cuando falte la fuente; no se sustituye por cero ni por estimaciones.

Una auditoría puede estar documentalmente completa y encontrar que el producto no está listo. Eso no es un fracaso del método: es precisamente una conclusión útil.

## 11. Salvaguardas específicas para Whetzy

La aplicación futura debe respetar, como mínimo:

1. master no se modifica directamente; el trabajo se hace en rama y PR según ADR-45.
2. El dueño conserva la autoridad de merge y de acciones irreversibles.
3. Ningún test usa datos reales de usuarios si no existe autorización y necesidad demostrada.
4. No se utilizan credenciales reales, pagos live, compras, tiendas, DNS, producción o proveedores de pago para pruebas improvisadas.
5. No se toca el corpus externo ignorando ADR-46 y la política de licencias.
6. No se añaden dimensiones ni se renumeran criterios sin reconciliación y decisión autorizada.
7. No se implementa el marco de dashboard, endpoint, schema o herramienta de assurance descrito en diseños anteriores sin un nuevo encargo.
8. Un defecto de producto encontrado durante una auditoría se registra y se asigna a una tarea independiente; no se arregla silenciosamente dentro del informe.
9. Las pruebas deben ejecutarse con las herramientas y entornos que exige el proyecto; no se declara CI verde si no hubo runner.
10. Todo resultado de producción se limita a consultas autorizadas y no destructivas, salvo aprobación separada.

## 12. Fuentes que deben leerse al comenzar una futura aplicación

### En Whetzy

- CLAUDE.md — reglas e invariantes.
- docs/PROTOCOLO_VERIFICACION.md — método de verificación.
- docs/AUTONOMOUS_STATE.md — fuente de verdad del progreso, leído por secciones y mediante scripts/ledger.py.
- docs/DECISIONS.md — decisiones y autoridad.
- docs/README.md — índice de documentos vivos.
- WHETZY_ASSURANCE_FRAMEWORK.md — propuesta de modelo de evidencia I/V/O.
- WHETZY_ASSURANCE_DIMENSIONS_121_160.md — ampliaciones y disposiciones históricas a reconciliar.
- WHETZY_MASTER_AUDIT_REPORT.md — informe previo a rebasar.
- WHETZY_SECURITY_AUDIT.md — seguridad y fronteras.
- WHETZY_TESTING_AND_QUALITY.md — pruebas y cobertura.
- WHETZY_DATABASE_AND_MIGRATIONS.md — datos y migraciones.
- WHETZY_DEPLOYMENT_AND_RECOVERY.md y docs/RUNBOOK.md — operación y recuperación.
- WHETZY_SESSION_AND_BRANCH_INVENTORY.md — linaje de ramas y PR.
- WHETZY_HISTORICAL_DISCREPANCIES.md — discrepancias previas.

### En WI / AXIOM como referencia metodológica

- [Método AXIOM v1.0](https://github.com/Neopram/whetzy-intelligence/blob/audit/axiom-wi-2026-12-01/docs/WI_AXIOM_METHOD_2026-12-01.md)
- [Índice de sesiones AXIOM 001–029](https://github.com/Neopram/whetzy-intelligence/tree/audit/axiom-wi-2026-12-01/docs/axiom/sessions)
- [Índice de documentación del repositorio WI](https://github.com/Neopram/whetzy-intelligence/blob/audit/axiom-wi-2026-12-01/docs/INDEX.md)
- [AXIOM-029 — cierre de la línea mailbox/SQLite con certificación bloqueada](https://github.com/Neopram/whetzy-intelligence/blob/audit/axiom-wi-2026-12-01/docs/axiom/sessions/AXIOM-029-2026-12-03.md)
- [Índice consolidado de módulos y símbolos](https://github.com/Neopram/whetzy-intelligence/blob/audit/axiom-wi-2026-12-01/docs/axiom/AXIOM_CONSOLIDATED_SOURCE_INDEX_2026-12-01.json)
- [Mapa de dependencias de arquitectura](https://github.com/Neopram/whetzy-intelligence/blob/audit/axiom-wi-2026-12-01/docs/axiom/AXIOM_ARCHITECTURE_DEPENDENCY_REVIEW_2026-12-01.md)
- [Mapa de persistencia](https://github.com/Neopram/whetzy-intelligence/blob/audit/axiom-wi-2026-12-01/docs/axiom/AXIOM_DATA_PERSISTENCE_MAP_2026-12-02.json)
- [Mapa de configuración](https://github.com/Neopram/whetzy-intelligence/blob/audit/axiom-wi-2026-12-01/docs/axiom/AXIOM_CONFIGURATION_SYNC_MAP_2026-12-02.json)
- [Reconciliación de acceptance registries](https://github.com/Neopram/whetzy-intelligence/blob/audit/axiom-wi-2026-12-01/docs/axiom/AXIOM_ACCEPTANCE_REGISTRY_RECONCILIATION_2026-12-01.json)

## 13. Limitaciones y advertencias sobre el material de referencia

1. AXIOM es un método de ingeniería interno, no una certificación externa.
2. La rama de auditoría de WI es una rama separada; la metodología y sus informes no se deben presentar como si hubieran sido fusionados en main.
3. El registro remoto revisado contiene 29 sesiones AXIOM, hasta AXIOM-029. Referencias a sesiones posteriores o resultados locales no se consideran publicadas ni verificadas hasta comprobar su commit y evidencia.
4. AXIOM-029 registra que la ejecución exact-SHA del verificador global y la certificación de la línea mailbox/SQLite estaban bloqueadas en ese checkpoint.
5. El índice de 147 módulos y 42.134 líneas es una medición estática del baseline declarado; no representa líneas auditadas manualmente una por una ni prueba de ejecución.
6. Los inventarios Whetzy examinados para preparar este documento incluyen informes anclados a snapshots de noviembre y principios de noviembre. Deben rebasarse contra el SHA vigente antes de reutilizar sus estados, cifras o hallazgos.
7. La cifra histórica de 129 dimensiones evaluables y las propuestas 121–160 no se toman como denominador actual hasta reconciliarlas con el scorecard, el ledger, las decisiones y el código de la fecha de aplicación.
8. Los informes antiguos pueden incluir hechos que cambiaron, riesgos ya corregidos o falsos positivos retirados. La auditoría futura debe preservar la procedencia y verificar cada afirmación.

## 14. Criterio de aceptación de este documento

Este documento cumple su propósito de referencia cuando permite que otra sesión:

- entienda qué clase de auditoría se pretende transferir;
- conozca las 30 líneas de cobertura;
- distinga el método de AXIOM del sistema de seguimiento de Whetzy;
- preserve las reglas vigentes de Whetzy;
- sepa qué documentación debe reconciliar antes de iniciar;
- no confunda inventario estático, pruebas escritas, pruebas ejecutadas y operación;
- pueda planificar una aplicación futura por fases y con evidencia exact-SHA.

**No certifica que Whetzy haya sido sometido a AXIOM. No inicia las 30 líneas. No implementa un framework nuevo.**

## 15. Historial

| Fecha | Versión | Cambio |
|---|---|---|
| 2026-12-04 | v1.0 | Transferencia metodológica de AXIOM a Whetzy; 30 líneas propuestas; compatibilidad con el assurance framework, ledger y protocolo de verificación existentes. |


---

## 16. Puerta de entrada: cuándo puede comenzar la auditoría final

La auditoría final AXIOM-Whetzy se realizará **cuando el código del alcance aprobado haya alcanzado el 100 % de implementación**, pero ese 100 % debe ser demostrable y no una declaración narrativa.

### 16.1 Qué significa «100 % de código completo»

El denominador no será el número de archivos, líneas de código, commits, tickets cerrados ni dimensiones históricas. Se construirá y aprobará un **Scope & Acceptance Manifest** con una fila única por capacidad/requisito obligatorio.

Cada fila debe incluir, como mínimo:

- ID estable de capacidad y requisito de origen.
- Fuente normativa vigente y decisión aplicable.
- Criterios obligatorios de implementación (I), verificación (V) y operación (O).
- Módulos, símbolos, rutas, pantallas, servicios, esquemas y datos afectados, cuando correspondan.
- Tests previstos y tipo de evidencia necesario.
- Dependencias, propietario y prioridad.
- Estado, evidencia exacta y motivo de cualquier exclusión o aplazamiento.

El registro de alcance se reconciliará contra docs/AUTONOMOUS_STATE.md, docs/CATALOGO_MAESTRO.md, docs/DECISIONS.md, los documentos vivos indexados, los contratos API/UI, migraciones y código real. Se comprobará que no existan requisitos huérfanos, IDs duplicados, criterios sin propietario ni capacidades importantes escondidas en ramas o PR pendientes.

**Gate I — IMPLEMENTATION COMPLETE** solo se alcanza cuando:

1. Todos los criterios de implementación obligatorios del alcance aprobado están satisfechos (n/n), con evidencia primaria anclada a la versión candidata.
2. No quedan criterios I en UNKNOWN, PARTIAL, MISSING, UNWIRED o BLOCKED dentro del alcance que se declara completo.
3. Cada requisito está trazado a su implementación real; no basta con que exista un archivo, clase, endpoint, pantalla o descripción.
4. Los contratos entre productores y consumidores están identificados, y las integraciones requeridas están conectadas en el candidato.
5. Cada cambio esperado está incorporado al candidato congelable; las ramas y PR que contienen trabajo requerido se han reconciliado y no se presumen integrados por existir.
6. Las exclusiones y aplazamientos están identificados, justificados y aprobados por el dueño; no se reducen silenciosamente para mejorar el denominador.
7. El dueño acepta formalmente el manifiesto de alcance y el resultado n/n de implementación.

NOT_APPLICABLE_YET puede quedar fuera del denominador de la versión auditada solo si tiene justificación, propietario y disparador de revisión. OUT_OF_SCOPE exige decisión expresa del dueño. Un elemento BLOCKED no cuenta como completado. Los riesgos aceptados se muestran como excepciones, nunca como PASS.

**Importante:** el número histórico de 129 dimensiones evaluables y los IDs 121–160 no constituyen automáticamente el alcance definitivo. Antes de fijar el denominador se debe reconciliar su vigencia con el catálogo, el ledger, las decisiones y las capacidades reales del producto en ese momento.

### 16.2 Qué no significa ese 100 %

El 100 % de implementación acredita únicamente que el código del alcance aprobado está implementado. **No acredita** que:

- todos los tests pasen;
- no existan vulnerabilidades;
- los flujos funcionen en producción;
- los pagos sean seguros bajo concurrencia;
- las migraciones y restauraciones estén probadas;
- el rendimiento soporte la carga prevista;
- los proveedores externos estén correctamente configurados;
- la experiencia sea accesible en todos los dispositivos;
- el producto esté listo para lanzamiento.

Esas afirmaciones pertenecen a V, O y resiliencia, y se tienen que demostrar por separado. No se producirá una media que mezcle implementación, verificación y operación.

### 16.3 Precondiciones de congelación

Antes de iniciar la auditoría final:

1. Fijar una rama/candidato y un SHA exacto. Registrar repositorio, fecha, entorno, versión y estado del árbol.
2. Reconciliar todos los PR y ramas que aporten código previsto. Ningún cambio obligatorio puede quedar únicamente en una rama olvidada.
3. Exigir árbol limpio, dependencias fijadas y herramientas/versions reproducibles.
4. Congelar el alcance funcional durante la auditoría. Los cambios necesarios para corregir hallazgos se hacen en otra rama/commit y fuerzan la repetición de las pruebas afectadas.
5. Confirmar que no hay sesiones concurrentes escribiendo en la misma copia.
6. Verificar de nuevo branch protection, required checks, CI, hooks y procedimiento de merge; no asumir que la configuración histórica sigue vigente.
7. Obtener autorización explícita para cada comprobación que requiera staging, producción, cuentas externas, gasto, datos personales o credenciales.
8. Designar al responsable de implementación y al revisor adversarial. El autor del código o del cierre no puede ser el único validador.

La puerta de entrada requiere un informe de readiness firmado por el dueño. Si cualquiera de estas precondiciones falla, el estado será NOT_READY o BLOCKED; no se inicia una certificación final por calendario o entusiasmo.

## 17. Programa de auditoría final después del Gate I

Superado el Gate I, la auditoría comprobará la realidad del candidato sin asumir que la declaración de completitud es correcta.

| Etapa | Trabajo | Resultado exigido |
|---|---|---|
| F0 — Mandato y baseline | Alcance, permisos, SHA, ramas, PR, entorno, criterios de exclusión y riesgos aceptados | Carta de auditoría y baseline reproducible |
| F1 — Autoridad documental | Reconciliar documentos vivos, ADR, ledger, catálogo, handoffs, scorecard y documentación histórica | Authority & Supersession Ledger actualizado |
| F2 — Inventario forense | Archivos, hashes, símbolos, tests, configuración, migraciones, assets y artefactos | Baseline Manifest completo |
| F3 — Arquitectura y dependencias | Imports, composition roots, dependencias dinámicas, ciclos, servicios y lifecycle | Architecture & Dependency Atlas |
| F4 — Recorridos verticales | Requisito → UI → API → autorización → servicio → datos/eventos → respuesta → test | Matriz UI/API y End-to-End Execution Graph |
| F5 — Datos y transacciones | Modelos, FK, migraciones, atomicidad, carreras, idempotencia, ledger y retención | Data/Persistence & Transaction Assurance |
| F6 — Seguridad y privacidad | Identidad, sesiones, autorización por objeto, secretos, exposición, privacidad, licencias y threat model | Security & Trust-Boundary Register |
| F7 — Producto y contenido | Práctica, aprendizaje adaptativo, tutor, RAG, evaluaciones, certificaciones, contenido y evidencia académica | Product Correctness & Content Assurance |
| F8 — Integraciones y economía | Paddle/otros procesadores aplicables, webhooks, créditos, cuotas, correo, push, LLM y dependencias externas | External Integration & Financial Assurance |
| F9 — Verificación exact-SHA | Unit, integration, contract, security, content, frontend, visual, E2E, mobile y build, según aplique | Test/CI/Build Evidence Matrix |
| F10 — Operación y resiliencia | Staging/producción autorizados, readiness, observabilidad, backup/restore, migración, rollback y degradación | Operational & Recovery Assurance |
| F11 — Revisión adversarial | Revisor independiente intenta refutar cierres, resultados, permisos, denominadores y supuestos | Independent Adversarial Review |
| F12 — Cierre y certificación | Hallazgos, excepciones, límites, riesgos y evidencias finales | Informe de certificación por alcance y handoff |

La auditoría final debe aplicar las 30 líneas AXW-01–AXW-30 de la sección 3, asignando a cada una un resultado explícito: PASS, FAIL, PARTIAL, BLOCKED, NOT_RUN, NOT_APPLICABLE_YET o OUT_OF_SCOPE. Los resultados no aplicables y excluidos necesitan justificación y no se presentan como aprobados.

### 17.1 Flujos verticales mínimos a seleccionar

La selección exacta se obtiene del alcance vigente; como mínimo se revisan los recorridos que existan y sean aplicables:

- Registro, verificación de cuenta, login, refresh, logout, revocación y recuperación.
- Onboarding, selección de track, prerrequisitos, lección, práctica y progreso.
- Ejecución de código en sandbox (Python, SQL y JavaScript, según el producto).
- Tutor IA: contexto, recuperación/RAG, grounding, fallback, límites, privacidad y coste.
- Exámenes, simulacros, certificaciones, intentos, puntuación y revocación.
- Suscripciones, entitlements, checkout, webhooks, reembolsos, créditos y economía.
- Administración, moderación, auditoría de acciones y controles por rol.
- Exportación, eliminación, retención y derechos de privacidad.
- PWA, accesibilidad, internacionalización y builds móviles, cuando estén en el alcance.
- Despliegue, migraciones, health/readiness, monitorización, backup y recuperación.

No se ejecuta un flujo con compras reales, usuarios reales o efectos externos solo para completar una tabla. Se usarán fixtures, proveedores simulados, sandbox y staging autorizado; cualquier excepción requerirá aprobación independiente.

## 18. Niveles de resultado: implementación, verificación, operación y resiliencia

El informe final emitirá estados separados. No habrá una única nota que oculte una capa débil.

| Nivel | Condición mínima | Qué permite afirmar |
|---|---|---|
| I_COMPLETE | Gate I aprobado: criterios de implementación obligatorios n/n, trazados al candidato | El código del alcance aprobado está implementado |
| V_VERIFIED | Criterios de verificación obligatorios aprobados con ejecuciones reproducibles sobre el SHA auditado | El comportamiento cubierto ha superado las pruebas declaradas |
| O_OPERATIONAL | Criterios operativos observados en el entorno requerido, con fecha, versión y permisos registrados | Las capacidades observadas funcionan en ese entorno |
| RESILIENCE_VERIFIED | Recuperación, rollback, backup/restore, degradación y concurrencia pertinentes probados | Los escenarios de resiliencia cubiertos han sido demostrados |
| SCOPE_CERTIFIED | Revisión adversarial independiente, trazabilidad completa y tratamiento explícito de todos los hallazgos y excepciones | El alcance y la versión indicados han sido evaluados y certificados internamente bajo este método |

Reglas para el veredicto:

- PASS: todos los criterios obligatorios aplicables de la capa evaluada tienen evidencia vigente y pasan.
- PASS_WITH_EXCEPTIONS: solo si el dueño acepta por escrito las excepciones; el informe identifica impacto, alcance, fecha y responsable. No se etiqueta como 100 % sin reservas.
- FAIL: al menos un criterio obligatorio ha fallado.
- BLOCKED: falta autorización, entorno, credencial, dato o dependencia necesaria.
- NOT_RUN: no se ejecutó el procedimiento.
- NOT_APPLICABLE_YET / OUT_OF_SCOPE: se conserva el motivo y el disparador/decisión del dueño.

**No se declarará “Whetzy 100 %” sin calificadores.** La afirmación permitida, si la evidencia lo respalda, tendrá forma delimitada: “Whetzy, versión X, commit SHA Y, alcance Z, I_COMPLETE / V_VERIFIED / O_OPERATIONAL / RESILIENCE_VERIFIED, con las excepciones enumeradas”. La certificación interna no sustituye una auditoría externa ni una certificación legal.

### 18.1 Criterios de cierre críticos

Como mínimo:

- Cero P0 abiertos sin mitigación demostrada.
- Cero P1 abiertos sin resolución o excepción formal aprobada y visible.
- Ningún test obligatorio en NOT_RUN presentado como aprobado.
- Ningún requisito obligatorio sin dueño, criterio, implementación y evidencia.
- Ninguna ruta sensible sin clasificación y decisión de autorización.
- Ninguna operación financiera, personal o externa validada únicamente mediante mocks cuando el criterio requiere sandbox u operación real.
- Ningún backup declarado válido sin restauración y comprobación de integridad apropiadas al alcance.
- Todos los riesgos residuales y exclusiones comunicados al dueño.

Una excepción aceptada no convierte un defecto en PASS. Si existe una excepción crítica, el resultado será condicionado y la limitación encabezará el informe.

## 19. Plantilla del informe de auditoría final

El informe final se generará a partir del manifiesto y del ledger de evidencias; no se redactará desde memoria ni desde una conversación.

1. **Identidad:** audit ID, repositorio, rama, SHA, versión, fecha, auditores y entorno.
2. **Mandato:** objetivo, alcance incluido, exclusiones, entornos autorizados y criterios de aceptación.
3. **Gate I:** manifiesto de alcance, denominador aprobado, resultado n/n y autorización del dueño.
4. **Resumen ejecutivo:** veredicto por capa I/V/O/resiliencia; sin media global.
5. **Mapa de autoridad:** documentos vigentes, históricos, contradicciones y supersession.
6. **Baseline forense:** inventario y hashes de archivos, símbolos, rutas, tests, configuración y migraciones.
7. **Arquitectura y contratos:** dependencias, composición, recorridos verticales, APIs/UI y lifecycle.
8. **Datos y seguridad:** persistencia, transacciones, privacidad, identidades, permisos, amenazas y licencias.
9. **Pruebas:** comando exacto, SHA, ambiente, toolchain, run ID, duración, resultado y logs/artefactos.
10. **Hallazgos:** ID, severidad, evidencia, reproducción, impacto, corrección, regresión y retest.
11. **Operación y resiliencia:** despliegue, observabilidad, restore, rollback, degradación y límites de la observación.
12. **Excepciones:** bloqueos, N/A, OOS, riesgos aceptados, propietario y fecha de revisión.
13. **Revisión independiente:** intentos de refutación, falsos cierres reabiertos y desacuerdos.
14. **Veredicto:** niveles alcanzados, niveles no alcanzados y afirmación exacta autorizada.
15. **Handoff:** pendientes, dependencias, cambios que invalidan evidencias y siguiente revisión.

Cada PASS debe enlazar a la evidencia primaria. El resumen no sustituye los registros detallados.

## 20. Vigencia, reauditoría e invalidación

La certificación aplica solo al SHA, versión, alcance y entorno indicados. Se requiere una revisión de impacto y la repetición de pruebas afectadas cuando cambien:

- código, imports, contratos, rutas, UI o dependencias;
- autorización, identidad, sesiones, secretos o fronteras de datos;
- modelos, tablas, constraints, eventos, migraciones o retención;
- configuración, feature flags, variables o proveedores;
- workflows, toolchain, build, empaquetado o infraestructura;
- criterios de aceptación, ADR o alcance aprobado.

Un cambio no invalida automáticamente todas las pruebas; la invalidación se determina por dependencia de evidencia documentada. Los cambios de alto riesgo (seguridad, autenticación, pagos, datos, migraciones o privacidad) requieren reauditoría adversarial de sus recorridos afectados antes del siguiente release.

La evidencia operativa tiene además una caducidad definida por criterio y entorno. Un despliegue nuevo, cambio de proveedor o cambio de configuración puede hacer que una observación anterior deje de representar el sistema actual.

## 21. Estado de esta mejora documental y límites de ejecución

Por instrucción del dueño, este método se amplía para dejar preparada la auditoría final condicionada al cierre de implementación. Esta modificación:

- formaliza el Gate I y la definición verificable de “100 % de código completo”;
- evita confundir finalización de código con verificación, operación o resiliencia;
- especifica el programa de auditoría, sus entregables y sus niveles de certificación;
- conserva las 30 líneas AXW y el modelo I/V/O existente;
- no cambia el código funcional ni introduce herramientas, tablas, endpoints, migraciones o dashboards;
- no ejecuta ahora las pruebas de la auditoría final;
- no consulta ni modifica recursos de producción;
- no fusiona esta propuesta en master ni autoriza despliegues.

La PR que contiene esta documentación debe permanecer en Draft hasta la revisión correspondiente. La ejecución de la auditoría final será un trabajo separado, posterior al Gate I, con baseline y autorización propios.

---

## 22. Historial

| Fecha | Versión | Cambio |
|---|---|---|
| 2026-12-04 | v1.0 | Transferencia metodológica de AXIOM a Whetzy; 30 líneas propuestas; compatibilidad con el assurance framework, ledger y protocolo de verificación existentes. |
| 2026-12-04 | v1.1 | Añade Gate I para 100 % demostrable de implementación, programa de auditoría final, niveles I/V/O/resiliencia, plantilla de certificación e invalidación de evidencias. |
