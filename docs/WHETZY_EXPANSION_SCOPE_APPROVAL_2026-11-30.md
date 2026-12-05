# Whetzy — aprobación estratégica y reconciliación integral de expansiones

**Fecha de decisión:** 2026-11-30  
**Repositorio:** `Neopram/whetzy`  
**Rama:** `feat/whetzy-clean-transform-2026-11-28`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489), OPEN / DRAFT / unmerged  
**SHA base de esta actualización:** `0b499f0ae1a64c93cdaa1b59e60fb438644d7310`  
**Tipo:** aprobación de alcance estratégico y roadmap; no aprobación automática de implementación, gasto, proveedor, migración, cambio comercial, producción, merge o release.

> Este documento incorpora a Whetzy el inventario de expansión aportado por el Owner. WI/Whetzy Intelligence queda expresamente fuera de alcance. Ningún concepto de WI-AOS, WI 3.0, JARVIS, GDI, divisiones institucionales o Quant Labs se traslada a Whetzy.

## 1. Decisión y límites de aprobación

Se aprueba conservar y desarrollar como **roadmap estratégico de Whetzy** los quince dominios D01–D15, Whetzy Cognitive Engine (WCE), las expansiones de producto descritas en §4 y las nueve dimensiones NEW_PROPOSED del análisis de assurance, sujetas a estas reglas:

1. La aprobación significa que el alcance se incorpora al plan maestro y a las oleadas; no significa que la capacidad ya exista ni que se ordene implementarla toda inmediatamente.
2. Antes de crear código, migraciones, tablas, endpoints, servicios o nuevas filas del ledger, se inspeccionan los módulos existentes, contratos, consumidores, tests y decisiones aplicables.
3. El estado se expresa por capacidad: DOCUMENTED, APPROVED_SCOPE, DESIGNED, IMPLEMENTED, INTEGRATED, TESTED, VERIFIED, OPERATIONAL, DEFERRED o REJECTED. No saltar estados.
4. El ledger `docs/AUTONOMOUS_STATE.md` y `scripts/ledger.py` siguen siendo la autoridad de estados. Este documento no modifica estados de series ni inventa progreso.
5. Se conservan las doce oleadas W0–W11. Los dominios son transversales; no se crean quince oleadas nuevas.
6. WCE es una dirección arquitectónica aprobada para investigación y evolución incremental, no una afirmación de superioridad científica, novedad mundial o implementación completa.
7. Se preservan Free y Pro Max, la ejecución local/browser-side acordada para Python/JavaScript/SQL, PostgreSQL y la arquitectura existente salvo ADR específica.
8. No se autoriza ejecución arbitraria en servidor, nuevos proveedores/servicios, cambios de precio/entitlements, activación de rails, credenciales externas, comunicaciones autónomas, uso de datos personales adicional ni despliegue por el mero hecho de figurar en este plan.
9. Seguridad, privacidad, derechos de contenido, accesibilidad, coste, reversibilidad y evidencia forman parte de la aceptación desde el diseño.
10. No declarar un test pasado sin ejecución real en el SHA exacto y entorno identificable. Un test escrito, un documento o un commit no es verificación.

## 2. Catálogo oficial de expansión D01–D15

Los quince dominios siguientes quedan aprobados como alcance de roadmap. Sus componentes son objetivos de capacidad que deben contrastarse con el código antes de crear trabajo nuevo.

### D01 — Cognitive Digital Twin / Knowledge Intelligence

Representación longitudinal, probabilística, explicable y corregible de competencias demostradas; no es un perfil psicológico.

- Estado cognitivo por skill y dominio; incertidumbre de las estimaciones.
- Memoria, olvido y capacidad de recuperación.
- Aplicación práctica, autonomía y dependencia contextual de pistas/ayudas.
- Transferencia a problemas nuevos.
- Procedencia, antigüedad y vigencia de cada evidencia.
- Detección de contradicciones y confianza de las inferencias.
- Reconstrucción histórica del estado.
- Consulta, corrección, exportación y borrado por el alumno.

### D02 — Autonomous Curriculum Intelligence

Inteligencia curricular asistida, con revisión humana y trazabilidad.

- Monitorizar fuentes oficiales, versiones tecnológicas, estándares, certificaciones, herramientas profesionales y requisitos laborales.
- Comparar cambios con skills, módulos, preguntas y lecciones existentes.
- Detectar obsolescencia y proponer alertas, lecciones y preguntas.
- Revisar fuentes, licencias, exactitud técnica y calidad editorial.
- Mantener historial de decisiones y rollback curricular.
- Ningún contenido se publica automáticamente sin revisión y aprobación aplicables.

### D03 — Professional Engineering Simulator

Evolución segura del playground hacia prácticas de ingeniería.

- Proyectos multiarchivo, terminal controlada y operaciones Git.
- Ejecución de tests, debugging, APIs y SQL.
- Simulación CI/CD y estructuras reales de repositorio.
- Revisión de código y observabilidad didáctica.
- Límites de CPU, memoria, tiempo y red.
- Persistencia del workspace y exportación.
- Evaluación determinista, versionada y reproducible.
- El runtime debe preservar aislamiento; no ampliar privilegios para conseguir paridad de IDE.

### D04 — Real-World Scenario Engine

Escenarios profesionales de razonamiento y decisión.

- Incidentes cloud, debugging, fallos de datos y seguridad.
- Diseño de sistemas, análisis de logs y trade-offs.
- Respuesta a incidentes y decisiones con información incompleta.
- Escenarios ramificados con múltiples soluciones válidas cuando proceda.
- Rúbricas de razonamiento y evaluación de proceso y resultado.
- Equivalencia ES/EN y validación por expertos.

### D05 — Evidence & Competency Passport

Pasaporte de evidencias verificables, con control del alumno.

- Historial de proyectos, pruebas y rúbricas.
- Skills demostradas, fechas, versión del evaluador y confianza.
- Credenciales, revocación y expiración cuando corresponda.
- Exportación verificable y verificación externa.
- Privacidad de las evidencias e integridad criptográfica cuando aporte valor.
- Evaluar Open Badges 3.0 y W3C Verifiable Credentials; no afirmar conformidad antes de superar sus requisitos.

### D06 — Scientific Learning Intelligence

Investigación reproducible de efectividad educativa.

- Cohortes, experimentos controlados y retención diferida.
- Transferencia, autonomía y efecto de pistas.
- Análisis de sesgos, calibración e intervalos de incertidumbre.
- Diferencias entre grupos y protocolos preregistrados.
- Evaluación offline y shadow evaluation.
- Análisis reproducible de intervenciones educativas.
- No hacer claims causales sin diseño, tamaño de muestra y análisis adecuados.

### D07 — Social Learning & Community Intelligence

Aprendizaje cooperativo opcional, seguro y moderable.

- Grupos de estudio, study rooms y desafíos cooperativos.
- Peer review, mentorías y reputación contextual.
- Moderación, denuncias, bloqueos y apelaciones.
- Protección contra acoso, spam, colusión y fraude.
- Controles de privacidad, visibilidad y participación voluntaria.

### D08 — Career & Workforce Intelligence

Conectar competencias con perfiles profesionales sin prometer empleo.

- Perfiles de puestos y mapas de competencias.
- Análisis de brechas y rutas profesionales.
- Comparación con ofertas laborales y fuentes verificables.
- Portfolio y recomendaciones de proyectos/certificaciones.
- Contextualización geográfica y seguimiento de demanda/requisitos.
- Revisión de licencias, actualidad y sesgo de las fuentes laborales.

### D09 — AI Governance & Model Intelligence

Gobierno de tutor y modelos IA.

- Inventario de modelos/proveedores y versiones de modelos/prompts.
- Coste, latencia, calidad por tarea e idioma.
- Fallbacks, cuotas, límites y rollback.
- Registro de decisiones de IA y detección de drift.
- Políticas de utilización de datos, revisión humana e incidentes.
- Ningún modelo nuevo se activa sin evaluación, presupuesto, fallback y rollback.

### D10 — Global Platform & Interoperability

Preparación internacional e integración selectiva.

- Localización más allá de ES/EN; fechas, números, monedas y zonas horarias.
- Consideraciones fiscales regionales, accesibilidad y exportación de datos.
- API versionada e integraciones LMS.
- Evaluar LTI 1.3, xAPI, Caliper Analytics y QTI por casos reales.
- Pruebas de interoperabilidad y compatibilidad.
- No implementar estándares por catálogo sin consumidor y contrato de conformidad.

### D11 — Business Intelligence & Unit Economics

Inteligencia económica y conciliación.

- CAC, LTV, conversión, retención y churn.
- Margen de contribución y coste IA por usuario/curso.
- Coste de soporte y pagos, fraude y cohortes comerciales.
- Forecasting y conciliación Paddle/contabilidad.
- Rentabilidad por mercado, plan, producto y canal.
- Métricas derivadas de fuentes verificables; valores sin fuente se muestran como desconocidos.

### D12 — Reliability & Resilience Engineering

Fiabilidad y recuperación medibles.

- SLI, SLO, alertas accionables, tracing y logs estructurados.
- Gestión de incidentes y postmortems.
- Backups, restauraciones y disaster recovery.
- Degradación controlada y migraciones reversibles.
- Límites de capacidad y control de costes.
- RPO/RTO por servicio y pruebas de resiliencia.
- No declarar RPO/RTO logrados sin ejercicios cronometrados.

### D13 — Trust, Integrity & Anti-Abuse

Protección de cuentas, evaluaciones, economía y reputación.

- Abuso de XP/wallet, bots y credential stuffing.
- Manipulación de duelos y fraude de certificados.
- Rate limiting y detección de anomalías.
- Integridad server-side de entregas y auditoría.
- Apelaciones y revisión humana de sanciones.
- Medición de falsos positivos y pruebas adversarias.
- No automatizar sanciones irreversibles sin controles de apelación.

### D14 — Universal Learning Accessibility

Accesibilidad educativa integral.

- Teclado, foco visible, lectores de pantalla y contraste.
- Subtítulos, transcripciones y reducción de movimiento.
- Alternativas a temporizadores, zoom y reflow.
- Errores comprensibles y lenguaje claro.
- Accesibilidad de widgets y contenido.
- Pruebas automatizadas y auditorías manuales por recorrido.
- axe-core no sustituye evaluación humana ni conformidad WCAG integral.

### D15 — Product Intelligence & Continuous Discovery

Descubrimiento y mejora continua del producto.

- Embudos, activación y detección de fricción.
- Errores UX, solicitudes, entrevistas y feedback contextual.
- Experimentos y análisis de abandono.
- Segmentación responsable y minimización de datos de eventos.
- Separar retención de producto y resultados de aprendizaje.
- Decisiones documentadas y experimentos reversibles.

## 2.1 Reconciliación con los inventarios anteriores

El catálogo anterior de diez dominios World-Class era una agrupación abreviada, no diez capacidades adicionales que deban sumarse a D01–D15. Se distribuye así: Cognitive Twin→D01; Curriculum Intelligence→D02; Professional Scenario Simulator→D03/D04; Evidence Passport→D05; Learning Science→D06; Social Learning→D07; AI Governance→D09; Global Interoperability→D10; Unit Economics→D11; Trust/Anti-Abuse→D13. Los dominios que ahora quedan explícitos y separados son Career & Workforce (D08), Reliability & Resilience (D12), Universal Accessibility (D14) y Product Intelligence (D15); Professional Simulator y Scenario Engine también quedan diferenciados (D03/D04).

Las 27 capacidades del inventario anterior W-CURR/W-LAB/W-CERT/W-MKT/W-CAREER/W-ANALYTICS/W-PWA/W-MOBILE/W-ACCESS/W-OPS se conservan como identificadores de trazabilidad. No se suman a D01–D15 ni se renombran como gaps nuevos. Su crosswalk estratégico es:

| ID | Capacidad | Dominio(s) D01–D15 |
|---|---|---|
| W-CURR-01 | Versionado curricular | D02, D10 |
| W-CURR-02 | Compatibilidad curricular | D02, D10 |
| W-CURR-03 | Grafo de prerrequisitos | D01, D02 |
| W-CURR-04 | Detección de obsolescencia | D02 |
| W-CURR-05 | Competencias equivalentes | D01, D08 |
| W-LAB-01 | Portfolio de proyectos | D03, D05, D08 |
| W-LAB-02 | Versionado de proyectos | D03 |
| W-LAB-03 | Evaluación por rúbricas | D04, D05, D06 |
| W-LAB-04 | Verificación independiente | D05, D13 |
| W-CERT-01 | Revocación de credenciales | D05, D13 |
| W-CERT-02 | Verificación por terceros | D05, D10 |
| W-CERT-03 | Historial de credenciales | D05, D01 |
| W-MKT-01 | Reputación de instructores | D07, D13 |
| W-MKT-02 | Disputas y reembolsos | D07, D11, D13 |
| W-MKT-03 | Derechos de contenido | D02, D05, D08 |
| W-CAREER-01 | Taxonomía ocupacional | D08 |
| W-CAREER-02 | Demanda laboral | D08 |
| W-CAREER-03 | Brechas de skills | D01, D08 |
| W-ANALYTICS-01 | Experimentación controlada | D06, D15 |
| W-ANALYTICS-02 | Retención | D06, D11, D15 |
| W-ANALYTICS-03 | Medición de aprendizaje | D01, D06 |
| W-PWA-01 | Sincronización offline | D10, D12 |
| W-PWA-02 | Continuidad multidispositivo | D01, D10, D12 |
| W-MOBILE-01 | Aplicación iOS | D10, D14 |
| W-ACCESS-01 | WCAG 2.2 AA | D14 |
| W-OPS-01 | Recuperación | D12 |
| W-OPS-02 | Observabilidad | D09, D11, D12 |

El estado individual de cada uno de los 27 IDs sigue siendo el que resulte de la evidencia de código y pruebas. Este crosswalk no convierte una capacidad parcial en inexistente, ni autoriza a duplicar su trabajo en el backlog.

## 3. Whetzy Cognitive Engine (WCE)

Se ratifica WCE como dirección de arquitectura para evolucionar el motor adaptativo, manteniendo BKT, FSRS, Elo e IRT como baselines hasta que la evidencia justifique cambios. No se sustituyen fórmulas, pesos, parámetros ni recomendaciones de producción por esta aprobación.

### 3.1 Siete motores conceptuales

1. **Cognitive State Engine:** estado cognitivo probabilístico y multidimensional por alumno/skill.
2. **Memory & Forgetting Engine:** adquisición, consolidación, memoria, olvido y recuperación.
3. **Psychometric Intelligence Engine:** psicometría, dificultad, discriminación, calibración e IRT.
4. **Skill Graph & Transfer Engine:** prerrequisitos, relaciones entre skills y transferencia.
5. **Adaptive Decision Intelligence:** selección de la siguiente intervención educativa, no solo de la siguiente pregunta.
6. **Learning Experimentation Engine:** protocolos, cohortes, evaluación causal y experimentación.
7. **Explainability & Readiness Engine:** razones, incertidumbre, suficiencia de evidencia y readiness.

### 3.2 Entidades conceptuales futuras

`CognitiveModelVersion`, `LearningObservation`, `SkillStateEstimate`, `ItemCalibration`, `SkillRelation`, `InterventionDecision`, `LearningExperiment` y `ReadinessEvidence`.

Son conceptos de dominio, no tablas aprobadas ni evidencia de que existan en la base de datos. Antes de persistirlos, comprobar si pueden representarse mediante modelos/ledger existentes y diseñar exportación, purga, retención y aislamiento por usuario.

### 3.3 Once fases WCE

| Fase | Objetivo | Gate |
|---|---|---|
| C0 | Auditoría del motor y contratos | Baseline y consumidores identificados |
| C1 | Especificación matemática y de datos | Definiciones, supuestos, privacidad y tests |
| C2 | Cognitive State Model offline | Reproducción offline sin alterar serving |
| C3 | Integración BKT + FSRS | Equivalencia y retención medida |
| C4 | IRT/Elo y calibración | Datos suficientes, holdout y calibración |
| C5 | Skill Graph y diagnósticos | Grafo validado, sin prerrequisitos falsos |
| C6 | Decision Engine determinista | Decisiones explicables y reproducibles |
| C7 | Experimentation Engine | Preregistro, control de sesgo y análisis |
| C8 | Explainability/Readiness | Evidencia suficiente y comunicación honesta |
| C9 | Shadow evaluation | Comparación con baseline sin afectar alumnos |
| C10 | Piloto y promoción | Aprobación humana, resultados y rollback |

El mapeo inicial a las series existentes se conserva en `docs/IMPLEMENTATION_MASTER_PLAN.md`; no crear series paralelas hasta reconciliar el ledger.

## 4. Expansiones complementarias de producto

Estas líneas se incorporan al alcance sin crear proyectos duplicados:

### A. Sistema educativo profundo
- Contrato pedagógico individual por skill.
- Lecciones conceptuales, procedimentales, de programación/herramientas y de certificación/arquitectura.
- Taxonomía de preguntas: Recall, Interpret, Apply, Debug, Analyze, Evaluate y Create/Transfer.
- Detección de redundancia semántica y de pistas por longitud/formulación.
- Feedback explicativo, contraejemplos, reparación de brechas y ejemplos resueltos.
- Transferencia a problemas nuevos, duración real y equivalencia ES/EN.

### B. Skill Graph 2.0 y misiones adaptativas
- Grafo de skills, prerrequisitos, relaciones, proyectos y objetivos de certificación.
- Visualización de dependencias y explicación de bloqueos/recomendaciones.
- Misiones principales y alternativas, sin penalización por escoger otra ruta.
- Recomendaciones basadas en BKT, FSRS, Elo, objetivos, errores y proyectos.
- No confundir el desbloqueo secuencial existente con un grafo arbitrario completo.

### C. Whetzy Atlas — Gamification 3.0
- Seis territorios: Code Foundry, Cloud Frontier, Data Observatory, Security Operations, AI Nexus y Quality Forge.
- Doce expediciones: Skill Echo, Bug Archaeology, Production Incident, Architecture Decision, Build Quest, Explain the System, Transfer Rift, Source Detective, Pair Expedition, Boss Mission, Recovery Mission y Certification Route.
- Ciclos narrativos, briefings, ayudas graduadas, artefactos, reflexiones y raids cooperativas de 3–5 personas.
- Gremios opcionales, temporadas voluntarias, cosméticos, constelaciones de skills y talleres por proyectos.
- Portfolio cards y ligas basadas en progreso demostrado, no engagement vacío.

### D. Tutor IA avanzado
- Modos: Pista, Socrático, Explícame, Depura conmigo, Revisión profesional, Preparación de examen y Repaso rápido.
- Escalera de cinco niveles de ayuda.
- Fuentes utilizadas e insuficiencia de fuentes explícita.
- Protección frente a prompt injection.
- Evaluación sistemática de utilidad pedagógica.
- Feedback sobre código, tests, logs y errores.
- Control de revelación de soluciones.

### E. IDE y laboratorios profesionales
- Workspace multiarchivo, terminal controlada, Git, tests y consola.
- Debugging guiado, datasets, APIs, SQL y CI/CD simulado.
- Repositorios, revisión de código, observabilidad, persistencia y exportación.
- Límites de ejecución y aislamiento por defecto.

### F. Proyectos, readiness y portfolio
- Proyectos por track, rúbricas, tests de aceptación y runtime versionado.
- Artefactos exportables y evidencia por proyecto.
- Readiness medido, portfolio compartible e historial verificable.
- Conexión entre proyectos y certificaciones.

### G. Diseño y experiencia visual
- Sistema visual unificado para las cuatro zonas, responsive, claro/oscuro.
- Microinteracciones, motion y estados vacíos/loading/error/offline.
- Auditoría de las 38 entradas/pantallas indicadas en el plan fuente.
- Capturas comparativas por viewport, idioma y tema.
- Accesibilidad en todos los flujos.

### H. Operaciones, negocio y administración
- Plan Registry, precios/entitlements, billing/webhooks, cancelaciones y reembolsos.
- Créditos/saldo, marketplace/instructores y payout registry.
- Action log, dashboard, métricas administrativas, reportes y soporte.
- Conciliación financiera verificable.

### I. Crecimiento y relación con alumnos
- Centro de ayuda ES/EN y búsqueda de documentación.
- Reportes de errores desde lecciones, preguntas, proyectos y pagos.
- Seguimiento de tickets e incidencias.
- FAQ sobre certificados, readiness, créditos, suscripciones y privacidad.
- Feedback contextual, landings por intención/idioma y SEO por skill.
- Blog técnico revisado, demo sin cuenta y casos autorizados.
- Retención saludable, recordatorios configurables, reentrada y resúmenes semanales.

### J. Inteligencia de producto e investigación
- North Star basada en dominio retenido y transferencia.
- Activation, time-to-value, learning gain, retention, transfer y project proof.
- Calibration, tutor helpfulness, content quality, accessibility, reliability, economics y trust.
- Experimentos preregistrados, investigación cualitativa, comparación ES/EN y análisis de efectos adversos.

## 5. Assurance: nueve dimensiones NEW_PROPOSED

Se aprueba incorporar al roadmap de aseguramiento las nueve propuestas nuevas del análisis 121–160. No se reescribe el historial de las 120 dimensiones originales y no se cuentan dimensiones transversales dos veces.

| ID | Dimensión aprobada | Oleadas | Regla anti-duplicación / evidencia |
|---|---|---|---|
| 122 | Gestión de incidentes | W9, W11 | Runbook, incidentes, responsables, tiempos y postmortems |
| 124 | Idempotencia transversal | W1, W7, W9 | Propiedad transversal derivada de pruebas de pagos/jobs/progreso; no puntuación independiente |
| 126 | Inventario de procesos | W0, W9 | Propietario, función, dependencias, riesgo y runbook |
| 127 | Automatización de operaciones | W9 | Exige historial de ejecución verificable; no equivale a CI |
| 133 | Coste por usuario/funcionalidad | W7, W9, W10 | Atribución con fuente, periodo y reglas de privacidad |
| 144 | Prompt injection | W1, W6 | Threat model, corpus adversarial y pruebas de aislamiento |
| 148 | Gestión de proveedores | W8, W9 | Contratos, subencargados, derechos, SLA y revisiones |
| 151 | Rendimiento percibido | W3, W9 | Core Web Vitals y API bajo pruebas reproducibles; no inferirlo de /health |
| 153 | Compatibilidad real | W3, W4, W11 | Matriz soportada y recorridos en navegadores/dispositivos reales |

Los criterios 121, 123, 125, 128, 129, 132, 135, 136, 138, 139, 141, 142, 143, 145, 146, 147, 149, 150, 152, 154, 155, 158 y 160 amplían dimensiones existentes. Los IDs 134→133 y 157→156 siguen fusionados. Los IDs 130, 131, 137, 140, 156 y 159 siguen diferidos con sus disparadores. Los IDs 124 y 158 no deben inflar un score por duplicación.

## 6. Tecnologías candidatas — no aprobadas como dependencias

| Área | Candidatos | Condición para adopción |
|---|---|---|
| Grafos | NetworkX, Kuzu, Neo4j | PostgreSQL y modelo relacional no bastan para un caso probado |
| Ciencia/estadística | PyMC, Pyro, NumPyro | Comparación reproducible y coste operativo |
| IDE/runtime | Monaco, Pyodide, sql.js, WebContainers, JupyterLite | Threat model, licencia, compatibilidad, aislamiento y coste |
| Learning analytics | xAPI, Caliper | Caso de interoperabilidad y semántica acordada |
| Credenciales | Open Badges 3.0, W3C VC | Issuer, privacidad, revocación y conformidad |
| LMS/assessment | LTI 1.3, QTI | Integración requerida por usuarios/clientes |
| Experimentación | GrowthBook o solución propia | Randomización, privacidad, métricas y coste |
| Observabilidad | OpenTelemetry, Prometheus, Grafana | Compatibilidad con stack actual y coste total |
| Calidad de datos | Great Expectations, dbt | Ventaja demostrada frente a scripts/SQL existentes |
| Seguridad | OWASP ASVS, OWASP Top 10, axe-core | Controles trazables; no sustituyen pruebas dinámicas/manuales |

Cada adopción exige versión exacta, licencia, mantenimiento, CVEs, compatibilidad, SBOM, coste, datos enviados, estrategia de salida y dueño operativo. No se añade dependencia solo por aparecer en esta tabla.

## 7. Crosswalk de dominios a las doce oleadas W0–W11

| Oleada | Dominios principales | Alcance que absorbe |
|---|---|---|
| W0 — Reconciliación y verdad | D15, D12 | Inventario, trazabilidad, descubrimiento, procesos y métricas de evidencia |
| W1 — Integridad y confianza P0 | D12, D13, D09, D05 | Auth, idempotencia, integridad, privacidad, antiabuso, prompt injection y supply chain |
| W2 — Educación profunda | D01, D02, D06 | WCE, estado cognitivo, currículo, psicometría, calibración y ciencia del aprendizaje |
| W3 — Sistema visual | D14, D10, D15 | UX, accesibilidad, localización, compatibilidad y feedback de producto |
| W4 — Playground y proyectos | D03, D04, D05, D13 | Simulador, escenarios, proyectos verificables, runtime y portfolio evidence |
| W5 — Atlas y gamificación | D07, D01, D13 | Expediciones, cooperación, progreso, reputación y protección antiabuso |
| W6 — Tutor contextual | D09, D01, D06, D14 | Tutor avanzado, governance, fuentes, evaluación y accesibilidad |
| W7 — Negocio y administración | D08, D11, D15, D05 | Career, marketplace, billing, unit economics y soporte |
| W8 — Legal, privacidad e IP | D05, D07, D08, D10, D13 | Licencias, derechos, datos, credenciales, estándares y proveedores |
| W9 — Arquitectura y operaciones | D12, D09, D10, D11 | SLO, recuperación, observabilidad, coste, proveedores y procesos |
| W10 — Growth y soporte | D08, D11, D15, D07 | Descubrimiento, adquisición, feedback, carrera y comunidad |
| W11 — Aceptación y release | D01–D15 | Gates integrados, evidencia, pruebas, sign-offs y promoción controlada |

Este crosswalk asigna dominios a oleadas existentes; no cambia automáticamente sus estados operativos.

## 8. Priorización de ejecución

- **P0 — Verdad, seguridad y operación:** W0/W1/W8/W9/W11; runner/CI, migraciones, privacidad, seguridad, integridad de evidencias, licencias, backup/restore y sandbox.
- **P1 — Núcleo educativo diferencial:** W2/W4/W6; WCE en modo offline/sombra, Skill Graph, tutor evaluado, proyectos y escenarios profesionales.
- **P2 — Experiencia y comunidad:** W3/W5; Atlas, accesibilidad, colaboración opcional, UX y compatibilidad.
- **P3 — Expansión comercial/global:** W7/W8/W10; career intelligence, unit economics, interoperabilidad, proveedores, crecimiento y marketplace.
- **Continuo:** D12/D13/D14/D15 son controles transversales, no una fase final que se pueda posponer si el riesgo ya existe.

La secuencia puede paralelizar auditorías y diseño documental, pero no saltar gates de seguridad, derechos, datos o validación. Los bloqueos de cohortes reales, revisión experta o sign-off humano se mantienen explícitos.

## 9. Crosswalk de evidencia existente y límites

Este plan no convierte inventarios previos en certificaciones de implementación:

- BKT, FSRS, Elo, IRT/EAP, tutor BM25, proveedor LLM, Monaco, Pyodide, SQL sandbox, proyectos, marketplace, credenciales, gamificación, administración y web/móvil tienen bases en el repositorio; la amplitud y calidad de cada capacidad deben probarse por contrato/consumidor.
- El desbloqueo secuencial de módulos no equivale a Skill Graph arbitrario.
- SQL server-side no equivale a verificación independiente de Python/JavaScript.
- Verificación pública básica de certificado no equivale a Open Badges 3.0/W3C VC.
- Offline queue y Service Worker no equivalen a sincronización multidispositivo sin conflictos.
- Flags A/B no equivalen a experimentación estadística.
- Telemetría y health checks no equivalen a observabilidad completa ni SLO.
- Un catálogo de cursos no equivale a marketplace comercial de instructores con disputas y payouts.
- Una landing de carrera no equivale a Career & Workforce Intelligence.
- Un Worker same-origin no se considera sandbox seguro mientras persista el riesgo de acceso a almacenamiento del origen.
- WCE no es una arquitectura ya desplegada: requiere baseline integrity, modo sombra, evaluación y aprobación de promoción.

## 10. Criterios de aceptación para cualquier nueva capacidad

Cada iniciativa derivada del catálogo debe registrar:

1. ID estable y descripción operacional.
2. Código existente, archivos, modelos, endpoints, contratos y consumidores.
3. Fila de ledger existente o justificación de nueva fila; no duplicar.
4. ADR aplicable o nueva decisión cuando cambie una regla.
5. Dependencias, datos, permisos, amenazas y privacidad.
6. Pruebas unitarias, integración, contratos, E2E y adversariales según riesgo.
7. Revisión de accesibilidad y equivalencia ES/EN.
8. Coste, rendimiento, mantenimiento y estrategia de rollback.
9. Evidencia CI en SHA exacto y entorno identificable.
10. Revisión independiente para seguridad, contenido, legal, pedagogía o ciencia cuando aplique.
11. Criterios de operación, alertas, soporte y recuperación.
12. Aprobación humana explícita para promoción de alto impacto.

## 11. Decisiones diferidas y prohibiciones

No se aprueban automáticamente: nuevas dependencias, servicios de grafo, proveedores IA, ejecución remota de código, almacenamiento cognitivo adicional, nuevos tratamientos de datos, integraciones LMS, credenciales externas, comunidad pública, payouts, nuevas monedas, precios, cambios Free/Pro Max, fine-tuning, experimentación con usuarios, comunicaciones externas ni cambios en producción.

No se autoriza fusionar PR #489, marcarla ready, mergear, desplegar, modificar master, tocar datos reales o ejecutar pruebas contra producción. La aprobación de roadmap no reemplaza los gates ni la autorización operativa específica.

## 12. Documentos relacionados y precedencia

- `docs/PLAN_MAESTRO.md`: norte de producto; se añade referencia a esta aprobación sin reescribir snapshots históricos.
- `docs/IMPLEMENTATION_MASTER_PLAN.md`: índice de implementación y crosswalk de WCE.
- `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`: catálogo detallado D01–D15.
- `docs/WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md`: plan integral de producto.
- `docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md`: arquitectura objetivo WCE.
- `WHETZY_ASSURANCE_DIMENSIONS_121_160.md`: propuestas de assurance.
- `docs/WAVE_STATUS_UPDATE_2026-11-30.md`: estados de aceptación W0–W11.
- `docs/RELEASE_READINESS_2026-11-30.md`: gates y evidencia de release.
- `docs/AUTONOMOUS_STATE.md` + `scripts/ledger.py`: autoridad de estado del trabajo.

**Conclusión:** Whetzy aprueba estratégicamente D01–D15, WCE, las expansiones de producto y las nueve dimensiones nuevas de assurance como alcance de evolución. El trabajo se integra en W0–W11 y en el ledger existente. No se declara implementado, probado, operativo ni listo para release por esta aprobación.
