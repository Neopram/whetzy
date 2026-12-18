# Whetzy — catálogo integral de capacidades de clase mundial

> **Corte:** 2026-11-29. **Rama:** `feat/whetzy-clean-transform-2026-11-28`. **PR:** #489.  
> **Naturaleza:** catálogo de alcance, arquitectura y criterios de aceptación; no es una declaración de implementación ni de validación.  
> **Autoridad:** `docs/DECISIONS.md` conserva decisiones del Owner; `docs/AUTONOMOUS_STATE.md` conserva estados, prioridades y bloqueos; los contratos y pruebas ejecutadas en un SHA concreto determinan qué está realmente implementado.  
> **Regla:** las capacidades de este catálogo se auditan contra el código antes de crear tareas, migraciones o servicios. No duplicar módulos existentes ni crear una serie paralela.

## 1. Propósito y límites

Este documento amplía el plan integral de Whetzy con quince dominios de capacidad que deben evaluarse para convertir la plataforma en una infraestructura educativa tecnológica: enseñar con profundidad, permitir práctica profesional, medir competencias con evidencia, ayudar a progresar hacia objetivos profesionales y mejorar la calidad del aprendizaje con investigación reproducible.

No implica que las quince capacidades estén ausentes. Algunas pueden existir parcialmente bajo otros nombres o en pantallas distintas. Cada una debe pasar por inventario de código, contratos, UX, pruebas y datos antes de etiquetarse como gap confirmado.

Whetzy no debe convertirse en un LMS genérico, una red social obligatoria, un IDE cloud de alto coste ni una plataforma que prometa aprobar certificaciones o garantizar empleo. Debe evolucionar el producto actual, preservar el modelo Free/Pro Max acordado y mantener la ejecución Python/SQL/JavaScript en los entornos browser-side previstos, salvo una decisión arquitectónica explícita y una revisión de seguridad.

## 2. Principios de diseño no negociables

1. **Evidencia antes que claims:** separar función existente, implementación parcial, diseño, test escrito, test ejecutado y aceptación.
2. **Aprendizaje antes que engagement:** optimizar retención, transferencia, autonomía y calidad, no tiempo de pantalla o rachas aisladas.
3. **No degradar Free:** el motor adaptativo completo, práctica, simulacros, examen final y certificado siguen incluidos; Pro Max conserva tutor ilimitado.
4. **No prometer resultados externos:** readiness no es garantía de aprobar, conseguir empleo o dominar un entorno real.
5. **Privacidad por diseño:** minimización, propósito, retención, exportación, borrado y controles de acceso para todo dato nuevo.
6. **Seguridad por capas:** threat model, límites de recursos, aislamiento, autorización, auditoría y pruebas adversarias.
7. **Interoperabilidad selectiva:** adoptar estándares solo cuando resuelvan un caso real y su semántica pueda sostenerse.
8. **Coste y reversibilidad:** preferir infraestructura existente y soluciones gratuitas; justificar cada proveedor, servicio, modelo y migración.
9. **No duplicar fuentes de verdad:** ledger para estados, ADR para decisiones, catálogo para alcance, plan para secuencia, código/tests para evidencia.
10. **No copiar repositorios por popularidad:** revisar licencia, mantenimiento, seguridad, compatibilidad, coste de operación y deuda de integración.

## 3. Catálogo de quince dominios

### D01 — Cognitive Digital Twin / Knowledge Intelligence

**Objetivo:** construir una representación longitudinal, probabilística y explicable de las competencias demostradas por cada alumno. No es un perfil psicológico ni una etiqueta permanente.

**Capacidades a evaluar:** estado por skill y dominio; incertidumbre; memoria/olvido; recuperación; aplicación; autonomía; dependencia de ayudas contextualizada sin penalización; transferencia; procedencia y antigüedad de evidencia; contradicciones y confianza.

**Criterios de aceptación:** cada atributo tiene definición operacional, fuente, timestamp, versión de modelo, incertidumbre y política de caducidad; se puede reconstruir el estado; el alumno puede consultar/corregir/exportar/borrar los datos aplicables; los estados inferidos no se presentan como hechos observados.

**Integración:** WCE C2/C3/C8; series 55.11, 55.14, 32.5, 32.6 y 51.4, sujeto al ledger.

### D02 — Autonomous Curriculum Intelligence

**Objetivo:** detectar cambios en tecnologías, estándares, certificaciones, herramientas y requisitos profesionales; proponer actualizaciones curriculares con trazabilidad.

**Capacidades:** monitor de fuentes oficiales; detección de versiones y cambios; comparación con mapa de skills; alertas de contenido desactualizado; propuesta de lección/pregunta; revisión editorial, licencia y exactitud; historial de decisión y rollback.

**Criterios:** ninguna fuente no autorizada entra automáticamente en contenido publicado; toda propuesta tiene procedencia, licencia, fecha, idioma, revisión técnica y editorial; no se reescriben cursos sin aprobación; cambios de certificación se verifican con fuente primaria.

**Integración:** oleadas 4, 5 y 11; series de contenido existentes. No crear un crawler de alto coste sin caso de uso y límites.

### D03 — Professional Engineering Simulator

**Objetivo:** que el alumno practique flujos de trabajo de ingeniería y no solo ejercicios aislados.

**Capacidades a evaluar:** proyectos multiarchivo; terminal controlada; Git básico; tests; depuración; APIs; SQL; CI/CD simulado; estructura de repositorio; revisión de código; observabilidad didáctica.

**Criterios:** aislamiento probado por runtime y origen; límites CPU/memoria/tiempo/red; persistencia y exportación claras; evaluación determinista y versionada; no exponer secretos ni credenciales; accesibilidad equivalente.

**Integración:** oleada 7. Monaco/Pyodide/sql.js/Worker existentes se conservan como baseline y se comparan antes de adoptar alternativas.

### D04 — Real-World Scenario Engine

**Objetivo:** evaluar razonamiento y ejecución en situaciones profesionales contextualizadas.

**Capacidades:** incidentes cloud; debugging; fallos de datos; seguridad; diseño de sistemas; análisis de logs; trade-offs; respuesta a incidentes; decisiones con información incompleta; escenarios ramificados.

**Criterios:** rúbricas explícitas; varias soluciones válidas cuando corresponda; explicación del scoring; evaluación de proceso y resultado; escenarios ES/EN equivalentes; validación por expertos; no simular entornos reales inseguros ni permitir acciones externas.

**Integración:** oleadas 4 y 7; complementa proyectos y simuladores, no sustituye el examen de certificación.

### D05 — Evidence & Competency Passport

**Objetivo:** ofrecer un expediente portable de competencias respaldadas por evidencias.

**Capacidades:** proyectos, pruebas, rúbricas, skills, fechas, versión del evaluador, nivel de confianza, credenciales y revocación; exportación verificable; privacidad de evidencias.

**Criterios:** distinguir logro interno, badge y credencial verificable; issuer y criterios públicos; integridad criptográfica cuando aplique; revocación/expiración; verificación sin revelar más datos de los necesarios; no emitir una credencial de competencia sin metodología validada.

**Estándares a evaluar:** Open Badges 3.0 y W3C Verifiable Credentials. No asumir conformidad por usar el formato.

**Integración:** oleadas 3, 5 y 11.

### D06 — Scientific Learning Intelligence

**Objetivo:** medir qué intervenciones producen aprendizaje durable y para quién, con métodos reproducibles.

**Capacidades:** cohortes y experimentos controlados; retención diferida; transferencia; autonomía; sesgo; calibración; intervalos de incertidumbre; análisis de heterogeneidad; preregistro interno; evaluación offline/shadow.

**Criterios:** hipótesis y métricas previas; asignación válida; tamaño de muestra suficiente; análisis de pérdidas y sesgo; no inferir causalidad de correlaciones; protección de grupos pequeños; reproducibilidad con dataset/versiones autorizadas; no promover modelo por una sola métrica.

**Integración:** WCE C7/C9/C10; oleadas 3 y 9; ledger 32.2, 55.13 y 55.15, respetando bloqueos.

### D07 — Social Learning & Community Intelligence

**Objetivo:** permitir aprendizaje cooperativo y feedback humano sin convertir la comunidad en requisito ni exponer datos innecesarios.

**Capacidades:** grupos opt-in; study rooms; desafíos cooperativos; peer review; mentoría; reputación contextual; moderación; denuncia y bloqueo; herramientas antiabuso.

**Criterios:** privacidad por defecto; controles de visibilidad; protección contra acoso, spam, colusión y fraude; moderación y apelación; accesibilidad; no premiar popularidad como proxy de conocimiento.

**Integración:** oleadas 6 y 8; primero validar necesidad y coste operativo.

### D08 — Career & Workforce Intelligence

**Objetivo:** relacionar skills demostradas con rutas profesionales y requisitos de mercado.

**Capacidades:** perfiles de rol; mapas de competencias; brechas; rutas de aprendizaje; comparación con descripciones laborales; portafolio; recomendaciones de proyectos y certificaciones.

**Criterios:** fuentes y fecha visibles; geografía y mercado contextualizados; separar requisito frecuente de requisito universal; no inferir empleabilidad ni salario garantizado; evitar recomendaciones discriminatorias; el usuario controla su perfil.

**Integración:** oleadas 5, 10 y 11.

### D09 — AI Governance & Model Intelligence

**Objetivo:** gobernar modelos y decisiones de IA de extremo a extremo.

**Capacidades:** inventario de modelos/proveedores; versiones y prompts; coste y latencia; evaluación por tarea/idioma; fallback; límites; registro de decisiones; rollback; monitoreo de drift; política de datos; human review.

**Criterios:** modelo y versión identificables por operación; no enviar PII/secretos sin base y controles; presupuesto y rate limits; evaluación ES/EN; fallback seguro; cambios de modelo sometidos a canary/shadow; registro de incidentes.

**Integración:** oleadas 2, 9, 10 y 12.

### D10 — Global Platform & Interoperability

**Objetivo:** soportar expansión internacional e integración con ecosistemas educativos sin fragmentar el producto.

**Capacidades:** localización ES/EN ampliable; formatos de fecha/número/moneda; zona horaria; impuestos; accesibilidad; exportación; integraciones LMS; API versionada.

**Estándares a evaluar:** LTI 1.3, xAPI, Caliper Analytics y QTI, cada uno según necesidad real y compatibilidad semántica.

**Criterios:** no confundir traducción con equivalencia pedagógica; contratos versionados; consentimiento y minimización; compatibilidad hacia atrás; pruebas por locale y timezone; no adoptar todos los estándares por anticipado.

**Integración:** oleadas 1, 6, 10 y 11.

### D11 — Business Intelligence & Unit Economics

**Objetivo:** entender sostenibilidad financiera por mercado, plan, producto y canal.

**Capacidades:** CAC, LTV, conversión, retención, churn, margen de contribución, coste IA/usuario, coste por curso, soporte, pagos, fraude, cohortes y forecasting.

**Criterios:** definiciones de métricas documentadas; fuente y frescura; conciliación con Paddle/contabilidad; privacidad y agregación; distinguir ingresos brutos, fees, impuestos y netos; no usar métricas de vanidad como rentabilidad.

**Integración:** oleada 10. Preservar el modelo Free/Pro Max acordado; ningún cambio de precio o entitlement por este catálogo.

### D12 — Reliability & Resilience Engineering

**Objetivo:** que el producto sea recuperable, observable y estable.

**Capacidades:** SLI/SLO; alertas accionables; tracing; logs estructurados; gestión de incidentes; backups; pruebas de restauración; recuperación ante desastres; degradación controlada; migraciones reversibles; capacity/cost controls.

**Criterios:** RPO/RTO definidos por servicio; restore probado; runbooks ejecutables; no registrar secretos/PII; alertas con owner y acción; tests de migración fresh/upgrade/downgrade; resiliencia probada con fallos controlados.

**Integración:** oleadas 1, 2 y 12.

### D13 — Trust, Integrity & Anti-Abuse

**Objetivo:** proteger cuentas, evaluaciones, certificados, economía interna y reputación.

**Capacidades:** abuso de XP/wallet; bots; credential stuffing; manipulación de duelos; fraude de certificados; rate limiting; detección de anomalías; integridad de submissions; auditoría y apelación.

**Criterios:** señales proporcionales y explicables; revisión humana en sanciones de impacto; falsos positivos medidos; no usar fingerprinting invasivo por defecto; controles de seguridad server-side; pruebas adversarias y protección contra enumeración.

**Integración:** oleadas 2, 8, 10 y 11.

### D14 — Universal Learning Accessibility

**Objetivo:** que los flujos principales sean utilizables por personas con distintas capacidades y preferencias.

**Objetivo de conformidad:** WCAG 2.2 AA, sujeto a auditoría por páginas y componentes.

**Capacidades:** teclado; foco visible; lector de pantalla; contraste; subtítulos/transcripciones; reducción de movimiento; alternativas a temporizadores; zoom/reflow; errores comprensibles; lenguaje claro.

**Criterios:** pruebas automatizadas más revisión manual; journeys completos; contenido y widgets accesibles; regresión por componente; documentar excepciones; no declarar conformidad con axe-core solamente.

**Integración:** oleadas 6, 7 y 12.

### D15 — Product Intelligence & Continuous Discovery

**Objetivo:** mejorar el producto con señales de uso y feedback respetando privacidad.

**Capacidades:** embudos; activación; fricción; errores UX; solicitudes; entrevistas; feedback; experimentos; análisis de abandono; segmentación responsable.

**Criterios:** eventos con propósito y minimización; no registrar texto/código sensible por defecto; consentimiento/base aplicable; retención definida; métricas de aprendizaje separadas de engagement; decisiones documentadas y experimentos reversibles.

**Integración:** oleadas 1, 6, 8, 10 y 12.

## 4. Mapa de integración en las doce oleadas existentes

| Oleada | Enfoque existente | Dominios que se deben considerar |
|---|---|---|
| 1 | Truth, integración y reconciliación | D10, D11, D12, D15; inventario y trazabilidad transversal |
| 2 | Integridad y seguridad | D09, D12, D13; privacidad y threat model |
| 3 | Motor educativo / WCE | D01, D05, D06, D09 |
| 4 | Contenido y calidad académica | D02, D04, D06 |
| 5 | Skill Graph y transferencia | D01, D05, D08 |
| 6 | Experiencia y sistema visual | D07, D10, D14, D15 |
| 7 | Playground e IDE | D03, D04, D14 |
| 8 | Atlas y gamificación | D07, D13, D15 |
| 9 | Tutor e inteligencia adaptativa | D01, D06, D09 |
| 10 | Negocio y administración | D08, D09, D11, D13, D15 |
| 11 | Legal, privacidad y crecimiento | D05, D08, D10, D13, D14, D15 |
| 12 | Aceptación y release integral | Los quince dominios: gates y evidencia, no nuevas funcionalidades por defecto |

Este mapa no añade oleadas ni modifica el orden de las doce existentes. Los dominios son transversales; se implementan solo cuando las dependencias, el ledger y la evidencia lo permiten.

## 5. Evaluación de estándares y tecnologías

Las siguientes son candidatas para investigación, no dependencias aprobadas:

| Área | Candidatos | Condición de adopción |
|---|---|---|
| Grafo y análisis | NetworkX, Kuzu, Neo4j | demostrar necesidad de grafo persistente frente a PostgreSQL |
| Ciencia/estadística | PyMC, Pyro, NumPyro | comparación reproducible y coste operativo |
| IDE y ejecución | Monaco, Pyodide, sql.js, WebContainers, JupyterLite | threat model, licencia, browser support, aislamiento y coste |
| Learning analytics | xAPI, Caliper | contrato semántico y caso de interoperabilidad |
| Credenciales | Open Badges 3.0, W3C VC | issuer, revocación, verificación y privacidad |
| LMS/assessment | LTI 1.3, QTI | integración real requerida por usuarios/clientes |
| Experimentación | GrowthBook u opción propia | privacidad, randomización, métricas y coste |
| Observabilidad | OpenTelemetry, Prometheus, Grafana | compatibilidad con stack actual y coste total |
| Calidad de datos | Great Expectations, dbt | justificar pipeline frente a scripts/SQL existentes |
| Seguridad | OWASP ASVS, OWASP Top 10, axe-core | controles trazables; no sustituyen pruebas dinámicas/manuales |

Antes de incorporar cualquier dependencia: licencia exacta y versión, actividad de mantenimiento, CVEs, compatibilidad, SBOM, coste, datos enviados, estrategia de salida y dueño operativo. La existencia de un repositorio público no acredita que sea seguro, mantenido o integrable.

## 6. Requisitos transversales de calidad

Cada dominio debe tener:
- requisito y alcance explícitos;
- estado del ledger asociado;
- ADR si cambia una decisión;
- mapa de módulos, contratos, endpoints y datos afectados;
- threat model y privacidad cuando aplique;
- pruebas unitarias, integración, contratos y E2E según el riesgo;
- pruebas de accesibilidad y UX;
- evaluación de rendimiento/coste;
- documentación de operación y recuperación;
- evidencia CI en el SHA exacto;
- revisión independiente para seguridad, contenido, legal o metodología;
- aceptación explícita del Owner para cambios de alto impacto.

### Evidencia mínima por tipo de afirmación

| Afirmación | Evidencia necesaria |
|---|---|
| Existe | código localizable y ruta ejecutable |
| Está integrado | contrato y consumidor real |
| Funciona | test ejecutado y resultado reproducible |
| Es seguro | threat model + pruebas adversarias + controles runtime |
| Es accesible | revisión automatizada y manual de journeys |
| Es pedagógicamente válido | rúbrica, revisión experta y resultados |
| Está calibrado | muestra suficiente, calibración y validación fuera de muestra |
| Está listo para release | gates completos, rollback, restore y aceptación |
| Es superior/diferencial | comparación empírica y revisión del estado del arte |

## 7. Priorización y dependencias

**P0 — fundamento antes de ampliar:** reconciliación documental, ledger, CI ejecutable, seguridad de datos, privacidad, integridad de respuestas y evidencia, baseline de modelos, licencia y calidad de contenido.

**P1 — capacidades educativas centrales:** WCE con baseline exacto, Cognitive State, Skill Graph, tutor/autonomía, proyectos verificables, simuladores y Evidence Profile.

**P2 — expansión de producto:** curriculum intelligence, career intelligence, social learning, passport interoperable y escenarios profesionales avanzados.

**P3 — escala y optimización:** BI económico avanzado, experimentación de producto, interoperabilidad LMS y expansión internacional.

La prioridad final debe resolverse contra `AUTONOMOUS_STATE.md`, no por esta lista. Los bloqueos humanos o de datos no se saltan.

## 8. Fuera de alcance automático

Este catálogo no autoriza:
- fusionar PRs ni desplegar;
- cambiar precios, planes o entitlements;
- modificar datos de alumnos o recalibrar modelos en producción;
- introducir Redis, bases de datos, colas, proveedores o servicios nuevos sin ADR;
- ejecutar código arbitrario en servidores;
- emitir credenciales externas sin criterios y revocación;
- publicar contenido generado sin licencia y revisión;
- inferir diagnósticos psicológicos, discapacidad o atributos sensibles;
- penalizar alumnos por usar el tutor;
- usar experimentos sin privacidad y análisis de sesgo;
- marcar oleadas como completadas sin pruebas reales.

## 9. Estado de este catálogo

Todos los dominios D01–D15 quedan **PROPUESTOS / PENDIENTES DE RECONCILIACIÓN INDIVIDUAL** hasta contrastarlos con módulos y tareas actuales. No se asigna porcentaje ni se afirma que falten íntegramente. La siguiente acción es mapear cada dominio a código, documentos y filas existentes, registrar duplicaciones y gaps confirmados, y solo entonces crear o reordenar trabajo.

**Criterio de finalización:** 100% significa alcance auditado, decisión tomada (implementar, conservar, diferir o descartar), implementación donde se apruebe, pruebas ejecutadas, documentación consistente y evidencia de aceptación. No significa prometer superioridad de mercado ni ausencia absoluta de defectos.


## Addendum de reconciliación D01–D15 — 2026-11-29

El mandato World-Class no convierte los quince dominios en quince funcionalidades nuevas. Se conserva el mapa de doce oleadas y se conectan sus criterios con:
- PRODUCT_INVARIANTS.md: reglas de negocio, aprendizaje, seguridad y privacidad que no se pueden romper.
- UX_ACCEPTANCE_GATES.md: journeys, accesibilidad, responsive, estados, rendimiento y validación humana.
- TECHNICAL_DEBT_REGISTER_2026-11-29.md: defectos y bloqueos con severidad, owner y prueba de cierre.

Las tecnologías del catálogo siguen siendo candidatas, no dependencias aprobadas. No introducir frameworks de grafo, experimentación, telemetry, cola o base nueva sin ADR, caso de uso, coste, licencia, privacidad, SBOM y plan de salida. Whetzy y WI siguen independientes: ningún dominio D01–D15 crea una dependencia runtime entre repositorios.

La aceptación final se basa en código integrado, pruebas ejecutadas, seguridad revisada y operación observada; no en el tamaño del catálogo.


## Aprobación de alcance — ADR-101 (2026-11-30)

El Owner aprobó D01–D15 como dominios estratégicos de roadmap, no como quince gaps confirmados ni como módulos nuevos. La aprobación sustituye el estado anterior «pendientes de aprobación de alcance del Owner»: los dominios quedan APPROVED_SCOPE / PENDING INDIVIDUAL RECONCILIATION. Cada dominio debe reconciliarse con código, contratos, consumidores, tests y ledger antes de crear trabajo. El detalle completo de componentes y el crosswalk W0–W11 están en [WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md](WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md).

La aprobación no cambia las doce oleadas ni los estados del ledger, no aprueba tecnologías candidatas como dependencias, ni autoriza nuevos proveedores/servicios, migraciones, datos, producción, merge o deploy. Se mantienen los principios de no duplicación, privacidad, derechos, seguridad, coste, reversibilidad y evidencia exact-SHA.
