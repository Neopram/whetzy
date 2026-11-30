# Whetzy Cognitive Engine — arquitectura objetivo y plan de evolución

> **Fecha:** 2026-11-29  
> **Rama de trabajo:** feat/whetzy-clean-transform-2026-11-28  
> **PR de integración:** #489  
> **Estado:** propuesta arquitectónica aceptada como dirección de diseño; implementación, validación científica y superioridad todavía NO demostradas.  
> **Autoridad:** amplía el plan integral; no sustituye DECISIONS.md, AUTONOMOUS_STATE.md, ledgers ni contratos actuales.  
> **Restricciones:** no modificar master, fusionar, desplegar, recalibrar alumnos ni alterar producción en esta fase.

## 1. Decisión ejecutiva

Se adopta **Whetzy Cognitive Engine (WCE)** como arquitectura objetivo para evolucionar el motor adaptativo hacia un sistema longitudinal, probabilístico, multidimensional, explicable y evaluable científicamente.

La meta no es acumular algoritmos ni reemplazar BKT, FSRS, Elo o IRT. Es construir una capa de estado cognitivo y decisión que coordine componentes especializados, conserve incertidumbre y distinga entre conocimiento conceptual, recuperación y retención, rendimiento observado, autonomía y dependencia de ayudas, transferencia a problemas nuevos, y evidencia disponible.

Una respuesta correcta, una predicción del modelo y una competencia demostrada son hechos diferentes.

**No se afirma que WCE esté implementado, que sea científicamente superior, que sea una invención mundial ni que la combinación de algoritmos sea novedosa.** Es una hipótesis de arquitectura que requiere revisión del estado del arte, evaluación técnica y comparación empírica.

## 2. Principios no negociables

1. Compatibilidad primero: los motores existentes siguen siendo la línea base.
2. Modo sombra: las primeras versiones calculan en paralelo sin cambiar recomendaciones, puntuaciones, certificados ni experiencia.
3. Estado versionado: cada estimación registra esquema, modelo, parámetros, observaciones y timestamp.
4. Incertidumbre explícita: ausencia de evidencia no equivale a dominio bajo ni alto.
5. No doble contabilización: BKT, FSRS, IRT y Elo no se promedian ni se tratan como señales independientes sin justificación.
6. Separación de hechos y estimaciones: respuestas, pistas, ejecuciones y evaluaciones son observaciones; el estado cognitivo es inferencia.
7. Autonomía demostrada: respuesta tras pista, solución copiada y recuperación independiente no tienen el mismo peso.
8. Transferencia medida: se evalúa con tareas nuevas y criterios explícitos.
9. Privacidad y minimización: solo se capturan señales necesarias, con retención y controles definidos.
10. Fallback seguro: si un componente no está disponible o la confianza cae, se conserva la política estable.
11. Sin claims prematuros: superioridad requiere resultados reproducibles y revisión independiente.
12. Se preservan las decisiones comerciales: Free conserva el motor adaptativo completo; Pro Max conserva tutor ilimitado; readiness nunca garantiza aprobar.

## 3. Arquitectura lógica: siete motores y un estado compartido

### 3.1 Cognitive State Engine

Mantiene por alumno y habilidad un estado probabilístico multidimensional, no una única puntuación: dominio conceptual, recuperación autónoma, retención estimada, aplicación procedimental, transferencia, dependencia de ayudas, velocidad de adquisición solo cuando haya datos comparables, incertidumbre y suficiencia de evidencia.

El contrato debe permitir valores desconocidos, intervalos o distribuciones posteriores, cantidad y antigüedad de observaciones y procedencia. No presentar una probabilidad como “porcentaje real de conocimiento”.

### 3.2 Memory & Forgetting Engine

FSRS sigue siendo el componente especializado para scheduling/estabilidad de memoria. WCE distingue adquisición inicial, consolidación, probabilidad de recuperación, recuperación observada tras intervalo y aplicación posterior.

No duplicar scheduling dentro del Cognitive State Engine. El estado de memoria informa al modelo cognitivo; no reescribe parámetros FSRS sin experimento y gate.

### 3.3 Psychometric Intelligence Engine

IRT es el marco principal para calibración de dificultad/discriminación cuando haya muestras suficientes. Elo permanece como señal operacional/comparador donde su semántica actual sea válida.

Requisitos: calibración por versión de ítem y, cuando proceda, idioma; detección de DIF ES/EN; intervalos de incertidumbre; exposición y tamaño de muestra; detección de ítems ambiguos o defectuosos; reglas de exclusión y recalibración reproducibles.

No calibrar parámetros con muestras pequeñas como si fueran definitivos. No inferir discriminación o guessing a partir de intuiciones editoriales.

### 3.4 Skill Graph & Transfer Engine

Grafo versionado con nodos de skills/conceptos y relaciones tipadas: prerequisite, enables, related, contrasts_with, part_of y transfer_to.

Cada arista incluye fuente, justificación, autor/revisor, versión y estado de validación. Evitar ciclos de prerrequisitos y dependencias inventadas. Una dificultad SQL que pudiera depender de lógica booleana debe confirmarse con una actividad diagnóstica, no asumirse.

### 3.5 Adaptive Decision Intelligence

Selecciona la siguiente intervención, no solo la siguiente pregunta: enseñar, mostrar ejemplo resuelto, practicar con ayuda, recuperar sin ayuda, repasar, elevar dificultad, cambiar modalidad, evaluar transferencia o recomendar espaciamiento/descanso.

Primera versión: reglas deterministas explicables y testeables. Thompson Sampling/bandits solo después, con acciones permitidas, límites de exploración, elegibilidad, guardrails, control de exposición, fallback y auditoría.

La función objetivo prioriza retención y transferencia duraderas, no engagement ni respuestas correctas de sesión.

### 3.6 Learning Experimentation Engine

Infraestructura de evaluación: hipótesis y protocolo predefinidos, unidad de aleatorización, criterios de inclusión, cohortes, tamaño de muestra, métricas, ventana de retención/transferencia, análisis de abandono/datos faltantes, intervalos de confianza, reglas de parada y revisión de privacidad.

Los datos observacionales generan hipótesis; no demuestran causalidad. No ejecutar experimentos que degraden deliberadamente la enseñanza esencial.

### 3.7 Explainability & Readiness Engine

Cada recomendación explica observaciones, habilidad y versión del modelo, motivo de la intervención, incertidumbre, evidencia faltante y cómo demostrar progreso.

Readiness separa cobertura, dominio estimado, retención, autonomía y transferencia. Certificación requiere criterios y evidencia explícitos; una predicción no concede ni revoca por sí sola una certificación.

## 4. Contratos y separación matemática

| Componente | Pregunta que responde | No debe afirmar |
|---|---|---|
| BKT / Bayesian tracing | ¿Cómo evoluciona la probabilidad de dominio de una skill? | Que el alumno recuerda o transfiere automáticamente |
| FSRS | ¿Cuándo programar una recuperación y cuál es la memoria estimada? | Dominio conceptual global |
| IRT | ¿Cómo se relaciona la habilidad latente con dificultad/discriminación? | Que un ítem aislado prueba competencia laboral |
| Elo | ¿Cómo evoluciona el rendimiento relativo bajo el contrato actual? | Una medida intercambiable con IRT/BKT |
| Skill Graph | ¿Qué dependencias justificadas existen? | Que una arista no validada es verdad pedagógica |
| Decision Engine | ¿Qué intervención elegir bajo restricciones? | Causalidad sin experimento |
| Experimentation | ¿Qué efecto se observa bajo un diseño válido? | Generalización más allá de población/protocolo |
| Readiness | ¿Qué evidencia satisface un estándar definido? | Garantía de aprobar certificación externa |

No calcular un promedio simple de BKT + FSRS + Elo + IRT. La fusión de señales requiere modelo explícito, supuestos, análisis de dependencia, validación y calibración. Conservar outputs originales para diagnóstico y comparación.

## 5. Modelo de datos y trazabilidad propuestos

Entidades conceptuales (no tablas ya creadas):
- CognitiveModelVersion: versión, parámetros, fecha, estado, changelog y hash.
- LearningObservation: evento inmutable normalizado (respuesta, pista, intento, intervalo, ejecución, proyecto, evaluación).
- SkillStateEstimate: estimación por usuario/skill/versión/tiempo con dimensiones, incertidumbre y evidencia.
- ItemCalibration: parámetros por ítem/versión/idioma, muestra, método, incertidumbre y gate.
- SkillRelation: arista del grafo con tipo, fuente, versión y revisión.
- InterventionDecision: acción elegida, alternativas, razones, restricciones y modelo.
- LearningExperiment: protocolo, asignación, cohortes, outcomes y análisis.
- ReadinessEvidence: evidencia verificable asociada a estándar versionado.

Antes de migrar datos, inspeccionar modelos existentes, event logs, privacidad, retención, volumen, índices, consumidores y compatibilidad. Reutilizar estructuras actuales si satisfacen el contrato. Cada estimación debe poder reconstruirse a partir de observaciones elegibles dentro de los límites de privacidad. No guardar datos personales innecesarios ni hacer inferencias sensibles.

## 6. Métricas y criterios de evaluación

Métricas mínimas: Brier score, log loss y reliability curves; ajuste psicométrico; predicción de recuperación por horizonte; retención diferida; transferencia a tareas no vistas; resolución autónoma y efecto de pistas; cobertura y suficiencia de evidencia; calidad de recomendación y fallback; diferencias ES/EN y DIF; latencia, coste, disponibilidad y errores; impacto por segmentos y análisis de equidad.

No establecer umbrales arbitrarios antes de fijar datasets, baseline y protocolo. Los thresholds se pre-registran y no se ajustan después para forzar un PASS.

## 7. Seguridad, privacidad, legalidad y gobernanza

- Separación estricta entre alumnos, entornos y futuros tenants.
- Autorización server-side para observaciones y resultados autoritativos.
- Protección contra replay, duplicación y manipulación de eventos.
- Minimización, retención, acceso/exportación/borrado y trazabilidad.
- Revisión específica antes de usar datos de menores o sensibles.
- Evaluar AI Act por finalidad real; no etiquetar automáticamente todo WCE como alto riesgo.
- Evaluar RGPD, transparencia, base jurídica, proveedores, transferencias, DPIA si procede y contratos.
- El alumno puede ver y cuestionar explicaciones/estimaciones sin acceder a secretos del modelo ni datos ajenos.
- Revisión humana para decisiones de consecuencias significativas, certificados y disputas.

## 8. Estrategia de rollout y compatibilidad

1. Baseline & audit: inventariar implementación real, parámetros, tablas, endpoints, consumidores y tests.
2. Contracts: formalizar eventos, versiones, estado, incertidumbre y semántica de ayudas.
3. Offline replay: reconstruir snapshots con datos anonimizados/sintéticos.
4. Shadow mode: calcular sin cambiar experiencia ni decisiones.
5. Evaluation: calibración, retención, transferencia, sesgo ES/EN, latencia y coste.
6. Limited opt-in pilot: piloto con consentimiento/criterios aprobados, sin decisiones de certificación automatizadas.
7. Guarded promotion: feature flag, kill switch, rollback y monitoreo.
8. Retirement: retirar baseline solo con evidencia reproducible y aprobación del Owner.

No hacer backfill masivo ni migración destructiva durante diseño. Mantener compatibilidad histórica y reconstrucción.

## 9. Roadmap específico WCE

| Fase | Entregable | Gate |
|---|---|---|
| C0 | Auditoría del motor actual y mapa de contratos/callers | Inventario reconciliado |
| C1 | Especificación matemática y de datos | Revisión independiente y amenazas/privacidad |
| C2 | Cognitive State Model offline | Vectores, propiedades, incertidumbre y reproducibilidad |
| C3 | Integración BKT + FSRS | No doble contabilización; baseline comparativo |
| C4 | IRT/Elo y calibración | Muestra suficiente, ajuste y DIF ES/EN |
| C5 | Skill Graph y diagnósticos | Integridad y revisión pedagógica |
| C6 | Decision Engine determinista | Explicaciones, restricciones y fallback |
| C7 | Experimentation Engine | Protocolo, cohortes, potencia y métricas |
| C8 | Explainability/Readiness | Evidencia verificable y límites visibles |
| C9 | Shadow evaluation | Comparación independiente |
| C10 | Piloto y promoción | Evidencia suficiente, privacidad y aprobación Owner |

Estas fases son una descomposición estratégica nueva, no IDs del ledger ni estados operativos. Deben mapearse a series/IDs existentes tras revisar AUTONOMOUS_STATE.md, DECISIONS.md y dependencias. No se inventan porcentajes ni se marcan fases DONE por haber redactado este documento.

## 10. Primer trabajo de ingeniería: C0

La siguiente tarea es auditoría de solo lectura sobre la rama integradora:
- localizar implementaciones y parámetros BKT, FSRS, Elo, IRT/EAP, Thompson Sampling y DKT;
- identificar contratos, tablas, migraciones, endpoints, servicios, hooks y consumidores;
- documentar fuente de verdad y posibles duplicaciones;
- mapear observaciones disponibles (respuestas, pistas, tiempos, proyectos, evaluaciones) y su calidad;
- comprobar qué señales pueden usarse legalmente;
- inventariar tests de referencia y vectores existentes;
- proponer matriz de compatibilidad y plan de shadow mode.

C0 no altera fórmulas, parámetros, datos, migraciones, feature flags ni decisiones productivas. Tras C0, diseñar C1 y obtener revisión antes de implementar el primer modelo.

## 11. Relación con el plan integral y documentación vigente

Especificación técnica detallada de WCE. Debe enlazarse desde:
- WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md;
- PRODUCT_TEARDOWN_AND_GAP_REGISTER_2026-11-29.md;
- IMPLEMENTATION_MASTER_PLAN.md;
- README.md;
- INVENTARIO_DOCS.md.

AUTONOMOUS_STATE.md conserva la autoridad de estados. Si C0/C1 requieren nuevas filas, se crearán mediante el procedimiento del ledger, tras reconciliar si las series 32, 51, 55 y otras existentes ya cubren parte del alcance. No duplicar tareas ni editar manualmente tablas generadas.

## 12. Estado de validación

- Arquitectura especificada: sí, documental.
- Código WCE nuevo: no acreditado.
- Migraciones WCE: ninguna autorizada/creada por esta especificación.
- Shadow mode: no implementado ni activo.
- Experimentos causales: no realizados.
- Superioridad frente al motor actual: no demostrada.
- Revisión de estado del arte/patentes: pendiente.
- Revisión legal/privacidad: pendiente.
- CI/tests: esta especificación no constituye ejecución de pruebas.
- Merge/deploy: no realizados.

**Criterio de éxito:** WCE solo se considerará una mejora real cuando supere evaluación reproducible frente a la línea base, mejore métricas relevantes de aprendizaje duradero sin regresiones materiales, respete privacidad y equidad, y mantenga explicaciones honestas de la incertidumbre.
 
## 13. C0 — primera inspección estática del baseline (2026-11-29)

Inspección de solo lectura de los siguientes módulos en la rama integradora:
- backend/app/services/engine/bkt.py
- backend/app/services/engine/bkt_params.py
- backend/app/services/engine/fsrs.py
- backend/app/services/engine/elo.py
- backend/app/services/engine/placement.py
- backend/app/services/quiz.py
- backend/app/models/user.py
- backend/app/models/session.py
- backend/app/models/bkt.py
- backend/app/ml/irt_calibration.py
- docs/ARCHITECTURE.md
- docs/ml/irt_calibration_14_10.md

### Hallazgos confirmados por código

1. **BKT:** el estado persistido por skill contiene P(known), intentos y aciertos; BKTModel tiene parámetros por skill. Existe tabla SkillBKTParams. p_g y p_s se derivan de la población de preguntas/formatos y discriminación de ítems; p_l0 y p_t mantienen defaults hasta que exista calibración basada en respuestas. El modelo tiene una observación explícita declared_unknown con likelihood separado. No confundir un prior derivado del banco con una calibración empírica del alumno.
2. **FSRS-6:** el estado persistido contiene stability, difficulty y due por skill. La orquestación limita la nota FSRS a Good como máximo para revisiones repetidas el mismo día, para evitar inflar estabilidad por respuestas rápidas consecutivas. Esto es scheduler de memoria, no una dimensión completa de dominio.
3. **Elo:** se actualizan rating del usuario por skill y rating del ítem por pregunta, con K propio por lado y clamps [100, 3000]. Es una señal de rendimiento/dificultad; no es intercambiable con posterior BKT o theta IRT.
4. **Placement/IRT:** el código de placement implementa probabilidad de respuesta 3PL (incluye guessing), EAP sobre rejilla theta [-4,4] y selección por información con Thompson Sampling. El método fisher_information declara que usa una aproximación 2PL que ignora guessing para selección. Esta diferencia de modelo debe quedar explícita y evaluarse antes de cambios.
5. **Calibración IRT:** existe calibración JMLE offline; la documentación asociada indica que la validación es con datos simulados y que todavía no equivale a calibración con datos reales. El mínimo técnico de respuestas por ítem no es por sí solo evidencia suficiente para promocionar parámetros.
6. **Observaciones:** Response conserva correct, grade, response_time_ms, question_version, declared_unknown, event_id, snapshots p_known/Elo, expected_p, selection_policy y fsrs_r_before. StudySession conserva alcance y política de selección. Son buenos cimientos para replay y evaluación.
7. **Política de evidencia:** practice, duel, test_out y placement tienen reglas diferentes para mover dominio y contar para el gate. Esta distinción debe preservarse en WCE.
8. **Señales todavía no acreditadas en el event log inspeccionado:** número/tipo de pistas, asistencia del tutor, uso de solución, nivel de ayuda, rúbrica de transferencia y resultado de proyecto como evidencia cognitiva normalizada. No afirmar que no existan en toda la plataforma; requieren rastreo adicional de callers/eventos.

### Gaps C0 que pasan a investigación

- Definir autonomía y asistencia con eventos verificables, sin inferirlas de response_time_ms.
- Definir una tarea de transferencia y su rúbrica antes de calcular un score.
- Distinguir parámetros BKT derivados de contenido de parámetros calibrados por respuestas.
- Resolver semántica 3PL de probability_correct frente a información 2PL usada por Fisher.
- Verificar cobertura real de versionado/replay de parámetros FSRS/BKT/IRT/Elo y el historial de cambios.
- Mapear todos los consumidores de user_skill_states y responses, incluidos placement, duels, test-out, exams y progress.
- Comprobar qué datos se conservan, exportan y eliminan por las políticas de cuenta y RGPD.

Esta es una primera pasada estática de módulos críticos, no la finalización de C0. No se ejecutaron tests ni consultas a una base real.

## 14. Estado vivo de integración al registrar C0

GitHub reportó PR #489 abierta, draft, no fusionada, mergeable=true, base master, head branch feat/whetzy-clean-transform-2026-11-28, HEAD 2124b073f4458ec443e5ab8eb8d3141ad40d5250, 389 commits, 245 archivos, +19.666 / -1.977. La comparación de rama confirma 389 commits ahead y 0 behind.

Run 46228641451 está asociado a ese HEAD. Los cuatro jobs (android, backend, frontend, e2e) terminaron failure con steps=null; no se ejecutaron suites. No se cuenta como PASS ni como fallo funcional del código. No se repite el mismo retry sin corregir la causa del runner.

La PR mergeable=true no es autorización de merge: permanece draft y faltan gates de CI ejecutable, revisión y aceptación. Master y producción no se han modificado por esta tarea.

## 15. C0 — consumidores y dependencias downstream (segunda pasada)

Se rastrearon referencias de UserSkillState/Response y usos de p_known en estos módulos:

| Consumidor | Uso observado | Implicación para WCE |
|---|---|---|
| services/progress.py | dashboard, detalle de skill, media por módulo/track, desbloqueo de currículo y repasos FSRS vencidos | El contrato actual expone un score escalar; cambios deben preservar API y separar “sin datos” de 0 |
| core/mastery.py | umbral BKT + mínimo de respuestas de práctica para dominio | La elegibilidad no puede depender de una nueva probabilidad aislada |
| services/placement.py | replay de respuestas CAT y siembra de p_known; placement no cuenta como práctica | Mantener fuente y regla de evidencia en cada observación |
| services/domain_mastery.py | promedios p_known por dominio de certificación | Readiness multidimensional requiere contrato versionado y no debe cambiar gates sin revisión |
| services/ai/tutor.py | inyecta skills débiles por p_known | El tutor debe recibir contexto de incertidumbre, objetivos y señales válidas, no etiquetas absolutas |
| ml/offline_eval.py | evalúa BKT con p_known_before y respuestas no declaradas unknown | Confirmar que replay/evaluación usa parámetros correctos por skill y versiones históricas |
| services/academic.py | agrega expected_p, tiempos y respuestas por versión de pregunta; excluye placement | Base para calibración por versión, pero no mide transferencia ni asistencia |
| services/analytics.py | promedios p_known por skill y métricas longitudinales derivadas de respuestas | Separar promedios descriptivos de medición de aprendizaje; p_known no es outcome observado |
| services/domain_report.py | reporta N/M skills con p_known, explícitamente como estimación | Conservar el lenguaje de estimación y reforzar evidencia/intervalos |
| services/lesson_gate.py | gate basado en intentos/estado de skill | No romper desbloqueos ni asumir que placement equivale a práctica |

### Riesgos de compatibilidad que requieren pruebas dedicadas

- Los promedios actuales de p_known se usan en dashboards, currículo, dominios y tutor; una nueva dimensión no puede sustituirlos silenciosamente.
- Placement escribe estado de BKT, pero no cuenta para el mínimo de práctica. Esta regla debe sobrevivir a replay y shadow mode.
- Offline evaluation debe comprobar que usa la versión de parámetros BKT correcta y no una instancia con defaults genéricos cuando existen parámetros por skill.
- La selección del tutor se basa hoy en skills débiles según p_known; la política futura debe explicar incertidumbre y evitar recomendaciones por una estimación poco observada.
- La analítica contiene métricas descriptivas y estimaciones; no deben presentarse como causalidad ni como dominio demostrado.

Esta pasada amplía C0, pero no lo cierra: falta rastrear todos los consumidores en API/frontend, los eventos de proyectos/playground, la retención/exportación/borrado y la reconstrucción exacta de estados históricos.

## 16. Semántica matemática pendiente de resolución

La implementación de placement declara 2PL en el docstring de clase, pero probability_correct usa el término guessing de 3PL. fisher_information calcula información 2PL e ignora guessing. Es una aproximación intencional en la selección, pero debe evaluarse si introduce sesgo en CAT y en el error estándar. No corregirlo por intuición: crear casos de referencia, simulación y comparación antes de modificarlo.

BKTModel.predict_correct usa los parámetros de la skill cuando están cargados en el registry. El evaluador offline debe demostrar que reconstruye ese registry con el mismo snapshot de SkillBKTParams y la misma versión de contenido. Esta comprobación queda abierta.

## 17. Estado de validación C0

- Módulos críticos de motor, persistencia, orquestación, placement y consumidores principales inspeccionados estáticamente: parcial, con paths enumerados en §§13–15.
- Lectura exhaustiva de todos los callers/API/frontend: pendiente.
- Replay de datos reales o sintéticos: no ejecutado.
- Tests: no ejecutados en esta sesión.
- CI de PR #489: run 46228641451, cuatro jobs con steps=null; ninguna suite ejecutada.
- Fórmulas, parámetros, migraciones y datos de alumnos: sin cambios.

## 18. C0 — proyectos y evidencias de aplicación (2026-11-29)

Inspección de Project, ProjectStep, ProjectSubmission, schemas, endpoint y frontend ProjectScreen:

- Project está asociado a track_id y runtime; no se observa skill_id directo ni una rúbrica de competencias por proyecto/paso.
- ProjectStep almacena instrucciones bilingües, starter_code, test_code y solution_code.
- ProjectSubmission almacena current_step, completed, step_code y verified.
- El backend ejecuta y valida SQL mediante sql_sandbox. Python/JS pueden ejecutarse en navegador para exploración, pero el servidor no confía en el passed enviado por cliente, no avanza el paso ni produce evidencia verificada.
- El frontend muestra explícitamente los resultados locales de Python/JS como no verificados. El progreso se conserva para retomar el trabajo.
- LearningRewards documenta que la recompensa por proyecto con tests verdes permanece desconectada hasta que el backend verifique los tests.

### Consecuencia para WCE

Los proyectos son una fuente potencial de evidencia de aplicación y transferencia, pero hoy no constituyen una señal cognitiva normalizada y comparable entre runtimes. Antes de utilizarlos:
1. definir mapping proyecto/paso → skill(s) y objetivos de aprendizaje;
2. definir rúbricas que separen resultado, proceso, autonomía, explicación y reutilización;
3. mantener ejecución local como exploración y distinguirla de verificación confiable;
4. ampliar verificación de Python/JS solo después de threat model, sandbox y criterios de coste/seguridad;
5. registrar versión del proyecto, tests, runtime, grader, resultado y evidencia sin almacenar secretos ni datos innecesarios;
6. no inferir transferencia a partir de “completed=true”; se necesita tarea nueva y rúbrica explícita.

No se cambia el modelo de proyectos ni se crean migraciones en esta fase. El estado actual de verificación SQL/Python/JS se conserva.

## 19. C0 — integridad de la calibración del baseline (hallazgo prioritario)

La lectura de BKT y de offline_eval identifica un problema que debe resolverse antes de usar las métricas actuales como baseline de comparación:

- quiz.py carga parámetros por skill mediante ensure_params y aplica p_guess por pregunta cuando el formato lo permite.
- offline_eval.bkt_prediction instancia BKTModel() vacío y llama predict_correct con p_known_before; no carga SkillBKTParams, no aplica el p_guess efectivo del ítem y bkt_pairs_from_db no incorpora Question.type/options ni snapshot de parámetros.
- academic.calibration publica esas métricas BKT a partir de offline_eval. Por tanto, su BKT prediction no reproduce necesariamente el predictor que se usó en la respuesta real cuando hay parámetros por skill o guessing específico del ítem.
- Los tests actuales prueban que hay filas y que se excluyen declared_unknown/placement, pero no prueban equivalencia con los parámetros de producción por skill/ítem.

**Clasificación:** hallazgo de integridad de medición; no demuestra que los datos de aprendizaje estén dañados, pero sí que la calibración BKT expuesta puede no representar fielmente el modelo servido. Bloquea usar esa métrica como criterio de superioridad o promoción WCE hasta corregirla y validar la reconstrucción.

Diseño de remediación a evaluar:
1. Guardar en cada Response un snapshot inmutable de la probabilidad BKT esperada en el momento de la respuesta, calculada con parámetros y guessing efectivo que realmente usó el motor.
2. Versionar parámetros por skill y conservar la procedencia; updated_at/source no bastan para reconstrucción exacta si los parámetros se sobrescriben.
3. Separar métricas históricas aproximadas de métricas exactas post-fix; no reetiquetar datos antiguos como equivalentes.
4. Añadir tests de contrato que comparen el predictor offline con el predictor productivo en casos de parámetros por skill, MCQ, true/false y respuesta libre.
5. Revisar thresholds CALIBRATION_MIN_RESPONSES/MIN_USERS: una muestra suficiente no corrige una señal matemáticamente equivocada.

### IRT/placement: precisión del alcance real

PlacementEngine usa una probabilidad 3PL con guessing, EAP y selección basada en Fisher/Thompson. Sin embargo:
- placement.py convierte Question.elo_rating a dificultad theta/logit; no consume un parámetro b calibrado por JMLE.
- Question.discrimination y Question.guessing tienen defaults 1.0 y 0.2.
- irt_calibration.py es una herramienta offline que devuelve parámetros; no persiste ni activa esos parámetros en la base de datos.
- fisher_information calcula la aproximación 2PL que ignora guessing.

Por tanto, el sistema tiene una implementación CAT con forma de 3PL, pero no debe describirse como un banco con parámetros IRT empíricamente calibrados en producción. La calibración offline por simulación no demuestra calibración real de ítems.

Este hallazgo pasa a C0 como gate prioritario: validar la línea base antes de comparar WCE contra ella.

## 20. C0 — estructura real del grafo de conocimientos

El modelo de contenido observado es Track → Module → Skill → Question. Skill contiene module_id y domain_id; no hay una entidad de relación skill-to-skill ni aristas tipadas de prerequisite/enables/related/transfer_to en los modelos inspeccionados.

El desbloqueo actual es secuencial: un módulo se habilita según la media de p_known de las skills del módulo anterior y min_mastery_to_unlock. No equivale a un grafo cognitivo: no puede expresar prerrequisitos cruzados, dependencias entre disciplinas, ciclos, conceptos alternativos ni rutas de transferencia.

Implicaciones:
- No se puede afirmar que Whetzy ya tenga un Skill Graph dinámico.
- El nuevo grafo debe empezar como artefacto versionado y revisable con procedencia por arista.
- No convertir automáticamente el orden de módulos en prerrequisitos universales.
- Diagnosticar una laguna con evidencia adicional antes de redirigir al alumno.
- Mantener la regla secuencial actual como baseline hasta comparar una política basada en grafo.

Este hallazgo completa parcialmente el mapa de estructura académica, no la validación pedagógica de todas las 963 skills.

## 21. C0 — privacidad, exportación y borrado de datos cognitivos

La inspección de data_export.py y account_deletion.py confirma que:
- La exportación RGPD incluye user_skill_states y study_sessions/responses; existe una regla de clasificación EXPORTED/EXCLUDED para tablas personales.
- La purga de cuenta elimina explícitamente responses, study_sessions y las tablas enumeradas en _OWNED_TABLES; conserva/desvincula otras trazas según clasificación.
- Los tests exigen que cada tabla vinculada a users se clasifique para exportación y borrado/retención.

Regla obligatoria para cualquier entidad WCE nueva:
1. Clasificarla explícitamente en EXPORTED o EXCLUDED con justificación.
2. Clasificarla en _OWNED_TABLES, _HANDLED_IN_PURGE, _DETACHED_TABLES o _KEPT_TABLES con motivo.
3. Definir retención, borrado, exportación, acceso y minimización antes de crear migración.
4. Añadir tests que comprueben que no se filtran datos de otros usuarios y que cada tabla nueva está clasificada.
5. Evitar snapshots cognitivos irreversibles o inferencias que sobrevivan a una solicitud de borrado sin base jurídica documentada.

No se inspeccionó en esta pasada cada proveedor externo ni la totalidad de la política legal; la conclusión se limita a estos servicios de exportación/purga.

## 22. C0 — observabilidad de ayudas y autonomía

La inspección de QuizAnswerRequest, Response, frontend api y tutor endpoint confirma:
- QuizAnswerRequest registra declared_unknown, selected_index, response_time_ms y evidencia de ejecución/widget; no declara hint_count, help_level, solution_revealed ni tutor_interaction_id.
- Response persiste declared_unknown y response_time_ms, pero el tiempo viene en la petición del cliente y no debe tratarse como señal inviolable.
- ExplainRequest del tutor recibe question_id, mode y conversation_history; no recibe session_id ni response_id.
- El endpoint tutor sí tiene límites/registro de uso, pero los artefactos inspeccionados no permiten asociar de forma autoritativa cada explicación a la respuesta posterior de esa misma sesión/pregunta.

Conclusión: hoy se puede distinguir una declaración explícita “no lo sé” de una respuesta incorrecta y se puede observar uso agregado del tutor; no se puede medir de forma fiable la autonomía de una respuesta individual después de recibir ayuda.

Diseño futuro:
1. Introducir un contexto de aprendizaje efímero/identificador de sesión para enlazar pregunta, tutor, pista, ejemplo y respuesta sin guardar conversaciones completas innecesarias.
2. Registrar eventos mínimos: tipo de ayuda, timestamp, question/session, nivel de ayuda y si la respuesta ocurrió después; no persistir contenido privado del chat salvo necesidad justificada.
3. Separar “asistencia disponible”, “asistencia solicitada”, “asistencia consumida” y “respuesta autónoma”.
4. No penalizar a quien usa el tutor para aprender; usar la señal para interpretar la evidencia y recomendar práctica independiente posterior.
5. Tratar response_time_ms como dato informativo no autoritativo hasta verificar su origen y límites.
6. Incluir la asociación de tutor y ayuda en exportación, borrado, retención y privacidad.

C0 no autoriza crear eventos ni vincular historial de tutor con respuestas todavía.

## 23. Reconciliación WCE con el ledger existente

No se crea una serie paralela ni IDs nuevos por ahora. Las fases C0–C10 son un mapa técnico de la arquitectura objetivo y se ejecutan mediante las filas existentes, respetando dependencias y estados actuales de AUTONOMOUS_STATE.md.

| Fase WCE | Filas existentes que cubren el alcance | Dependencia / límite |
|---|---|---|
| C0 Baseline audit | 55.11, 55.12, 55.13, 55.14; 14.10; 32.2, 32.5, 32.6; 51.4 | Auditar sin cambiar estados; 14.10/32.2 bloqueadas por datos/H.10; 51.4 DOING |
| C1 Contracts/versioning | 55.7 + 55.11 | Data lineage y semántica/versionado preceden a snapshots nuevos |
| C2 Cognitive State Model | 55.11 + 55.14 | No confundir evidencia observada, estimación y predicción |
| C3 Memory/knowledge | 32.5 + 32.6 + 51.4 | FSRS-6 parcial; revisar updated_at/olvido; no doble contabilización |
| C4 Psychometrics | 14.10 + 55.13 | IRT bloqueado por datos; calidad de ítems y muestra suficiente |
| C5 Skill Graph | 55.12 | Taxonomía, prerrequisitos y mapping pregunta–skill–evaluación |
| C6 Decision Intelligence | 51.4 + 55.11 | Política explicable; Thompson existente solo en placement |
| C7 Experimentation | 32.2 + 55.15 | A/B BKT/DKT y tutor/aprendizaje bloqueados por H.10; no causalidad observacional |
| C8 Explainability/Readiness | 55.14 + 55.17 | Evidencia y contratos; no credencial nueva sin metodología validada |
| C9 Shadow evaluation | 55.13 + 55.15 + 55.7 | Baseline exacto, versión, calibración, sesgo y límites |
| C10 Pilot/promotion | 55.13 + 55.14 + 55.17 + release gates | aprobación del Owner, rollback, privacidad y evidencia reproducible |

Los estados de cada fila siguen siendo los del ledger consultado el 2026-11-29: 55.11/55.12/55.14 TODO; 55.13 PARCIAL (calibración bloqueada por H.10); 55.15 BLOCKED (H.10); 32.2 BLOCKED (H.10); 32.5 PARCIAL; 32.6 TODO; 51.4 DOING; 14.10 BLOCKED por datos. Este documento no modifica ni sustituye esos estados.

**Orden recomendado:** primero terminar la auditoría C0 y corregir la integridad del baseline de medición; después ejecutar 55.11/55.12/55.7 y 55.14 en su orden de dependencias. No abrir una migración WCE antes de cerrar los contratos y la privacidad.



## 24. Relación con el catálogo integral de capacidades

WCE no es la totalidad de la estrategia de Whetzy. Se integra con el catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` y cubre principalmente D01 (Cognitive Digital Twin), D05 (Evidence & Competency Passport), D06 (Scientific Learning Intelligence) y parte de D02/D04/D08/D09. Los dominios de IDE, comunidad, interoperabilidad, economía, resiliencia, antiabuso, accesibilidad e inteligencia de producto mantienen sus propios requisitos y no deben forzarse dentro del motor cognitivo.

La relación es de coordinación, no de duplicación: WCE produce estimaciones y decisiones pedagógicas versionadas; Evidence Passport consume evidencias con reglas de emisión independientes; Scenario Engine y proyectos pueden aportar evidencia solo si existe evaluación confiable; Career Intelligence consume competencias demostradas sin convertir estimaciones inciertas en hechos; Scientific Learning Intelligence evalúa intervenciones sin confundir correlación con causalidad.

Antes de implementar nuevos contratos WCE, cerrar C0/C1, verificar baseline y reconstrucción histórica, resolver privacidad/exportación/borrado y reconciliar cada fila con `AUTONOMOUS_STATE.md`. No introducir migraciones por el mero hecho de que aparezca un dominio en el catálogo.



## 25. C0 — segunda auditoría de contratos y evidencia en código (2026-11-29)

Esta sección registra hallazgos de lectura estática de la rama; no declara pruebas ejecutadas. Rutas y símbolos concretos permiten reproducir la inspección.

### 25.1 BKT de producción frente a evaluación offline

- Producción usa el singleton BKT de `backend/app/services/quiz.py`, llama a `ensure_params(db, bkt, question.skill_id)` y aplica `guess_rate(question)` por observación.
- `backend/app/services/engine/bkt_params.py` carga `SkillBKTParams` por skill. `scripts/refresh_bkt_params.py` recalcula únicamente priors derivados de contenido (formato de pregunta, opciones y discriminación); no ajusta parámetros a respuestas observadas. El código protege filas `source="calibrated"`, pero la búsqueda de consumidores no encontró un job/command que las calibre y promueva. La tabla guarda `p_l0`, `p_t`, `p_g`, `p_s`, `p_dk_known`, `p_dk_unknown`, `source` y `updated_at`; no contiene un identificador inmutable de versión ni historial de parámetros.
- `backend/app/models/session.py::Response` guarda `p_known_before/after`, `expected_p`, `question_version`, `selection_policy` y `fsrs_r_before`; no guarda snapshot de los seis parámetros BKT, el `p_guess` efectivo, versión del modelo ni predicción BKT.
- `backend/app/ml/offline_eval.py::bkt_prediction` construye `BKTModel()` con defaults y no restaura el registro por skill ni el `p_guess` de la pregunta. `Response.expected_p` es el expected score del Elo usuario–ítem, no la predicción BKT.

**Dictamen:** la evaluación offline BKT actual no reproduce exactamente el modelo/observación de producción. Sus métricas no deben presentarse como evaluación calibrada del BKT productivo. Remediación propuesta: capturar predicción y parámetros efectivos/versionados por respuesta (o un snapshot inmutable referenciado), mantener compatibilidad histórica como `approximate/unknown`, y añadir prueba de equivalencia producción↔offline con parámetros por skill y tipos de pregunta. No migrar hasta definir exportación, borrado y retención.

### 25.2 IRT: serving, parámetros y calibración

- `backend/app/models/content.py::Question` tiene `discrimination` (default 1.0), `guessing` (default 0.2) y `elo_rating` (default 1500).
- `backend/app/services/placement.py::_track_pool` construye `IRTItem` usando `difficulty=_elo_to_irt_difficulty(q.elo_rating)`, `q.discrimination` y `q.guessing`.
- `backend/app/services/engine/placement.py` calcula probabilidad con el modelo que incluye guessing, pero documenta `fisher_information` como aproximación 2PL que ignora guessing para selección.
- `backend/app/ml/irt_calibration.py::calibrate_jmle` es una rutina offline que devuelve diccionarios de parámetros y habilidades; el módulo no escribe esos resultados a PostgreSQL. El buscador del repositorio encontró referencias a `calibrate_jmle` en el módulo, el script de recuperación y sus tests, no una ruta de promoción de parámetros a producción.
- Los tests de `backend/tests/unit/test_irt_calibration.py` usan datos sintéticos. Demuestran recuperación en escenarios controlados, no calibración empírica de ítems reales.

**Dictamen:** placement usa parámetros persistidos en Question, pero no se ha demostrado que sean estimaciones JMLE promovidas y calibradas en producción. La dificultad servida se deriva de Elo. Documentar explícitamente qué es prior editorial, qué es rating Elo y qué sería calibración IRT; decidir si Fisher 2PL es una aproximación aceptada o requiere información 3PL. Mantener 14.10 bloqueada hasta que el ledger permita volumen suficiente y revisión estadística.

### 25.3 Autonomía, ayuda y tutor

- `QuizAnswerRequest` en `backend/app/schemas/session.py` recibe `declared_unknown`, `selected_index`, `response_time_ms`, datos de ejecución/widget y `event_id`; no incluye `hint_count`, `help_level`, `solution_revealed` ni un identificador de interacción del tutor.
- `Response` no contiene esos campos.
- `ExplainRequest` en `backend/app/api/v1/endpoints/tutor.py` recibe `question_id`, `mode` e historial de conversación, sin `session_id` ni `response_id`.
- `backend/app/services/ai/telemetry.py::CallRecord` registra propósito, proveedor, modelo, outcome, tokens, latencia y coste; no registra una asociación por usuario/respuesta. `tutor_usage` es una señal de consumo agregada, no una prueba de ayuda aplicada a una respuesta concreta.

**Dictamen:** no se puede atribuir autonomía por respuesta. Diseñar eventos mínimos que distingan ayuda disponible, solicitada, servida y utilizada, tipo/nivel de ayuda y relación temporal con una respuesta posterior. No almacenar contenido libre del tutor por defecto; no penalizar el uso pedagógico. Definir retención, exportación, borrado y consentimiento/base aplicable antes de migrar.

### 25.4 Tiempo de respuesta y FSRS

`QuizAnswerRequest.response_time_ms` es aportado por el cliente; `quiz.py` lo persiste en Response y lo usa para derivar la nota FSRS mediante `_grade_from_response`. El mismo patrón aparece en placement. No hay un timestamp autoritativo de entrega de cada pregunta en `StudySession` que permita sustituir directamente el dato sin cambiar el contrato.

**Dictamen:** el tiempo cliente no debe tratarse como señal antifraude ni evidencia psicométrica fiable. Para futuras evaluaciones, definir tiempo de servidor monotónico/limitado, política offline y calidad de señal; mantener el valor histórico como client-reported. No penalizar a usuarios por diferencias de dispositivo, accesibilidad o interrupciones.

### 25.5 Skill Graph y proyectos

- `Skill` tiene relación con `Module` y `Domain`, sin relaciones skill-to-skill explícitas en el modelo inspeccionado.
- El unlock de módulos en `quiz.py` se basa en el promedio de mastery del módulo anterior; no es un grafo de prerrequisitos explícitos.
- `Project` se asocia a `track_id`; `ProjectStep` y `ProjectSubmission` no tienen mapping directo a `skill_id` ni rúbrica de transferencia en el modelo inspeccionado.
- `ProjectSubmission.verified` distingue verificación server-side; los comentarios del modelo indican que actualmente SQL es validado en servidor y Python/JS en navegador no cuentan como evidencia.

**Dictamen:** no utilizar `completed=true` como evidencia de transferencia. El mapping proyecto/paso→skills, rúbrica, versión de grader y validación reproducible son requisitos previos.

### 25.6 Exportación, borrado y ciclo de vida

- `backend/app/services/data_export.py` clasifica tablas con FK a users en `EXPORTED` o `EXCLUDED`; incluye `analytics_events`, `experiment_assignments` y `tutor_usage`. `backend/tests/integration/test_export_complete.py` exige clasificación exhaustiva y prueba que no se filtren secretos ni datos de otras personas.
- `backend/app/services/account_deletion.py` define 30 días de gracia, purga periódica cada seis horas, listas de tablas propias, detached y kept; tests unitarios/integración cubren petición, recuperación, purga y anonimización.
- Cualquier tabla/evento nuevo WCE debe incorporarse a exportación y borrado con clasificación explícita, pruebas y reglas de anonimización; no basta con que tenga FK a users.

**Dictamen:** hay mecanismos existentes de exportación y borrado que deben reutilizarse. El diseño WCE debe integrarse en ellos; no crear un ciclo paralelo. La revisión de retención legal, backups y purga completa sigue siendo una validación separada.

### 25.7 Estado C0

C0 ha confirmado hallazgos estáticos y dependencias, pero sigue abierto. Falta el inventario completo de consumidores frontend/proyectos, replay histórico, política de retención/backups, revisión de todos los callers de modelos, contrato de tiempo autoritativo, diseño de asistencia/autonomía y equivalencia BKT. No se ha ejecutado ningún test en esta inspección. No se cambian fórmulas, parámetros, migraciones, datos de alumnos, master ni producción.


## 26. C0 — consumidores secundarios y límites de privacidad

La inspección de consumidores amplía el mapa de §25:

| Consumidor | Campo/flujo | Interpretación válida | Límite |
|---|---|---|---|
| `backend/app/services/academic.py` | `Response.expected_p` | diagnóstico agregado por pregunta: Elo expected score frente a acierto real y versión de contenido | no es predicción BKT ni calibración IRT por sí sola |
| `backend/app/ml/offline_eval.py` | `p_known_before` + `bkt_prediction` | evaluación BKT retrospectiva | hoy predice con defaults, no con parámetros efectivos/versionados de producción |
| `backend/app/ml/engine_metrics.py` | `bkt_prediction` | evaluación sintética del motor | no sustituye evaluación de datos reales ni baseline productivo |
| `backend/app/ml/simulator.py`, `scripts/calibration_curve.py` | estados y respuestas sintéticos | simulación controlada y demostración de comportamiento | los resultados sintéticos no son evidencia de calibración con alumnos reales |
| `backend/app/services/activity.py` | `response_time_ms` | tiempo de respuesta agregado, con tope de 300.000 ms | dato cliente; no equivale a tiempo total de estudio ni es una señal antifraude |
| `backend/app/services/data_export.py` | exportación | tablas vinculadas a user clasificadas como exportadas/excluidas | toda tabla WCE nueva debe entrar en clasificación y pruebas |
| `backend/app/services/account_deletion.py` | purga y anonimización | tablas propias, detached y kept explícitas; gracia 30 días | integrar cualquier evento nuevo en la política; revisar backups/retención separadamente |
| `backend/app/models/llm_call.py` | telemetría LLM | proveedor/modelo/tokens/coste/latencia sin user_id ni texto, por decisión de privacidad | no permite correlacionar una llamada con una respuesta |
| `backend/app/models/tutor_usage.py` | uso de tutor | contador por usuario/día de explicaciones y tokens | agregación de cuota/coste, no evento de ayuda por pregunta |

### 26.1 Contrato mínimo propuesto para evidencia cognitiva

No es una migración autorizada todavía. Antes de diseñar DDL, el contrato lógico debe cubrir:

- `evidence_schema_version`, `question_version`, `model_name`, `model_version`, `parameter_source` y referencia/hash inmutable de los parámetros usados;
- `bkt_prediction_before`, parámetros BKT efectivos y `p_guess_effective`, separados de `elo_expected_p`;
- `fsrs_scheduler_version`, R previa y la fuente de grade/tiempo;
- `response_time_source` (legacy_client_reported, client_reported, server_measured, unknown) y timestamps de servidor cuando puedan medirse de forma fiable;
- procedencia del evento (practice, review, placement, duel, test-out, project) y política de evidencia aplicada;
- clase de calidad del dato (exact, approximate, unknown) para no mezclar históricos que no se pueden reconstruir con eventos nuevos.

La versión de parámetros debe ser reproducible incluso después de recalibrar o desplegar otra versión. Guardar solo `updated_at` no garantiza replay si una fila se sobrescribe.

### 26.2 Contrato mínimo propuesto para asistencia/autonomía

Diseñar un evento separado, minimizado y auditable, con:

- identificadores opacos de sesión, pregunta, petición de tutor y respuesta (cuando ya exista);
- evento enum: assistance_available, assistance_requested, assistance_served, hint_opened, solution_revealed, independent_attempt;
- nivel/categoría de ayuda, timestamp server-side, actor/system y versión de política;
- sin texto libre, código del alumno ni transcript del tutor por defecto;
- relación temporal explícita: la ayuda se produce antes/después de la respuesta y no se presume autonomía si el vínculo es desconocido;
- exportación, borrado, retención, control de acceso y protección de grupos pequeños;
- semántica neutral: solicitar ayuda es parte del aprendizaje y nunca resta mastery ni XP por sí mismo.

Para datos históricos sin vínculo, clasificar autonomy como `unknown`, no como `independent`. Para nuevos eventos, autonomía requiere evidencia de intento independiente bajo una ventana y política documentadas; la ausencia de evento no basta si el tracking puede fallar.

### 26.3 Tiempo y FSRS

El tiempo de cliente seguirá identificado como tal. Para nuevas observaciones, evaluar un timestamp de servidor al servir la pregunta y al recibir la respuesta, con límites para offline, suspensión de pestaña, latencia, reintentos y accesibilidad. No usar reloj del cliente como fuente autoritativa ni penalizar tiempos atípicos sin análisis. La política de grade debe poder distinguir tiempo medido, estimado y desconocido.

### 26.4 Gate C0

Antes de C1/C2: terminar inventario de todos los callers y pantallas; acordar semántica de exact/approximate/unknown; definir retención/export/delete; decidir si el evento de asistencia requiere consentimiento/aviso adicional; diseñar tests de replay y equivalencia; actualizar ADR y ledger solo tras la decisión del Owner. No abrir todavía migración ni cambiar la evaluación actual en producción.


## 27. C0 — confirmación de los callsites frontend

La inspección de la interfaz confirma la procedencia cliente de las señales:

- `frontend/src/pages/QuizScreen.tsx` inicia `questionStart.current = Date.now()` al recibir la pregunta y calcula la duración al responder; `frontend/src/services/api.ts::quiz.answer` envía `response_time_ms` en el JSON. No existe en este flujo un timestamp de servidor que delimite la exposición de la pregunta.
- `frontend/src/services/api.ts::tutor.explain` envía únicamente `question_id` y `mode`; no envía `session_id` ni `response_id`. La interfaz de tutor por sí sola no genera una asociación persistente entre una interacción y la respuesta posterior.
- `frontend/src/pages/ProjectScreen.tsx` muestra resultados locales de Python/JS, pero los etiqueta como no verificados cuando el servidor no puede verificar; el endpoint `backend/app/api/v1/endpoints/project.py` acepta evidencia autoritativa de SQL mediante `check_sql_async` y solo marca `submission.verified` para runtime SQL.
- `frontend/e2e/tutor.spec.ts` intercepta la red con mocks; prueba el flujo de interfaz y los estados de entitlement, no la persistencia ni el vínculo tutor→respuesta en backend.

**Conclusión adicional:** los hallazgos de §25/§26 no son solo limitaciones del schema; también se confirman en los callsites de UI. El diseño de eventos de ayuda requerirá cambiar frontend y backend coordinadamente, con idempotencia/offline handling y sin almacenar transcript por defecto. Los proyectos SQL actuales sí tienen un camino server-authoritative, pero no se deben generalizar sus garantías a Python/JS ni a todos los proyectos.


## 28. C0 — primera corrección segura sin migración (2026-11-29)

Se realizó un cambio acotado y compatible:

- `BKTModel.predict_correct` ahora acepta `p_guess` opcional y valida que sea una probabilidad finita, igual que `update`. La predicción puede usar el guessing efectivo de una pregunta en lugar de forzar el `p_g` medio de la skill.
- `offline_eval.bkt_prediction` acepta `SkillParams` explícitos y `p_guess` por observación, para que las futuras evaluaciones con snapshots puedan reproducir el modelo aplicado.
- Se actualizaron los docstrings del evaluador para dejar claro que la evaluación histórica de DB continúa siendo aproximada: Response no guarda parámetros inmutables ni `p_guess` efectivo por respuesta.
- Se añadieron tests unitarios para el override válido, los límites inválidos y la función offline con parámetros explícitos.

**Límite:** no se modificó el evaluador histórico para fingir exactitud; no se añadieron columnas, eventos ni migraciones; no se cambió la ruta de respuesta en producción. Los tests están escritos, pero no ejecutados: el último CI devuelve jobs sin steps y no hay entorno local con acceso al repo/dependencias. Estado de esta corrección: IMPLEMENTACIÓN EN RAMA / VALIDACIÓN PENDIENTE.


## 29. C0 — precisión del camino BKT de producción (2026-11-29)

La inspección de `backend/app/main.py`, `backend/app/services/quiz.py`, `backend/app/services/engine/bkt_params.py`, `backend/app/models/bkt.py` y `backend/app/models/session.py` corrige una formulación demasiado amplia de auditorías previas: **la parametrización BKT por skill sí está conectada a producción en esta rama**.

### Hechos confirmados en código

1. `main.py` programa `_load_bkt_parameters()` como tarea de startup y llama a `load_registry()` para cargar `SkillBKTParams` en el `BKTModel` compartido.
2. `submit_answer()` y `apply_evidence()` llaman a `ensure_params()` antes de actualizar BKT. Si la skill no está en el registro del proceso, se carga de la fila persistida o se deriva y persiste bajo demanda.
3. `source="prior"` deriva `p_g` y `p_s` de la población de preguntas. `p_l0` y `p_t` permanecen en defaults porque el contenido no permite estimar parámetros del alumno.
4. Para true/false y opción múltiple, `quiz.guess_rate()` pasa un `p_guess` por ítem (0,5 o 1/n), que prevalece sobre el `p_g` de la skill. En respuestas libres devuelve `None` y se usa el `p_g` de skill.
5. `Response` conserva `p_known_before/after`, Elo antes/después, `expected_p`, `selection_policy`, `fsrs_r_before`, `question_version` y `declared_unknown`; no conserva snapshot de los seis parámetros BKT ni el `p_guess` efectivo. Por ello la evaluación histórica de `responses` no puede reconstruir exactamente cada predicción, aunque el motor productivo sí use parámetros por skill.
6. `source="calibrated"` está contemplado por el modelo y protegido frente a sobrescritura por los refreshers. En los callsites revisados no se ha demostrado una ruta completa que calibre con respuestas reales y promueva de forma reproducible esos valores a producción. No afirmar calibración empírica activa sin localizar y validar ese pipeline.

### Consecuencias para C0

- Retirar como diagnóstico vigente la afirmación de que todas las skills usan siempre los cuatro defaults o que `set_params()` nunca se llama: era una descripción histórica del gap G1, ya resuelto en la rama.
- Mantener abierto el problema de replay/calibración offline: los snapshots de respuesta no identifican el conjunto exacto de parámetros ni la probabilidad de guessing efectiva.
- El siguiente contrato debe distinguir `skill_parameter_source`, versión/hash del conjunto de parámetros y `p_guess_effective`; no debe confundir `expected_p` de Elo con predicción BKT.
- Antes de migrar, rastrear todos los caminos que llaman a `_apply_engines`/`apply_evidence`, la carga de registry en workers múltiples, y el pipeline real de promoción `calibrated`; definir consistencia ante actualización de parámetros durante la vida de un worker.

**Estado:** auditoría estática parcial completada; no hay ejecución runtime ni prueba de equivalencia de predicciones. No se cambia fórmula, parámetro, tabla, migración ni comportamiento de producción. C0 sigue abierto.

## 30. C0 — procedencia de asistencia y tiempo de respuesta (2026-11-29)

### Evidencia observada en esta rama

- `QuizAnswerRequest.response_time_ms` valida `ge=0`, pero el valor llega en el payload del cliente. El backend lo utiliza en `_grade_from_response()` y en la actualización FSRS; no se observa en el flujo auditado una medición independiente de duración del lado servidor ni una atestación de integridad del reloj del cliente.
- `Response.response_time_ms` persiste ese valor sin una marca de procedencia, indicador de confianza o señal de calidad. Por tanto, es una señal declarada por el cliente, útil con cautela para UX/analítica, pero no una medición confiable para inferir esfuerzo, autonomía o velocidad cognitiva.
- `/api/v1/tutor/explain` registra cuota y ejecución del tutor, pero `ExplainRequest`/`ExplainResponse` no generan un identificador de asistencia enlazado a la respuesta posterior. `Response` tampoco contiene `hint_used`, `tutor_used`, `solution_revealed`, `assistance_event_ids` ni equivalente.
- El tutor restringe preguntas reservadas y preguntas de simulacros en curso, lo que protege la validez del examen; sin embargo, para práctica normal no queda un vínculo de evento que permita saber si la respuesta fue precedida por explicación, pista o ayuda externa.
- `declared_unknown` distingue correctamente el evento explícito «no lo sé» de una respuesta incorrecta; no representa asistencia ni demuestra autonomía.

### Riesgo para las inferencias

1. No clasificar como independiente una respuesta solo porque no exista un evento de tutor: hoy la ausencia de vínculo no prueba ausencia de ayuda.
2. No utilizar `response_time_ms` sin etiquetarlo como `client_reported` ni asumir que está protegido contra manipulación, suspensión de pestaña, latencia o diferencias de dispositivo.
3. No recalibrar FSRS ni comparar velocidad de alumnos con alta confianza hasta definir límites, calidad de señal, reloj monotónico del cliente y controles anti-abuso. Evitar rechazos rígidos que penalicen dispositivos lentos o tecnologías de asistencia.
4. Separar explícitamente exposición a contenido/ayuda, intento de respuesta y resultado. La telemetría de tutor no debe almacenar prompts privados completos ni datos innecesarios del alumno.

### Contratos propuestos — todavía no implementados

- Evento de asistencia mínimo: `assistance_event_id`, `user_id`, `question_id`, `session_id` opcional, `kind` (tutor explanation / hint / solution reveal / external help declarado), `occurred_at`, `source`, `content_version` y política de retención.
- Enlace opcional desde `Response` a los eventos de asistencia aplicables, con integridad de usuario/sesión/pregunta; permitir varios eventos y orden temporal sin duplicar la respuesta.
- Procedencia temporal: `response_time_source=client_reported|server_observed`, versión del cliente, marcas temporales monotónicas cuando disponibles, y estado de calidad; no convertir una estimación client-side en server-trusted.
- Definir semántica pedagógica por tipo de ayuda: una explicación previa no invalida aprendizaje, pero sí cambia la interpretación de autonomía de esa demostración. La autonomía debe ser un vector contextual, no una etiqueta binaria.
- Privacidad: minimización, retención limitada, exportación y borrado en cascada/anonimización coherentes con derechos del usuario.

**Estado:** auditoría estática parcial completada; se corrigieron docstrings/comentarios para no presentar el tiempo cliente como telemetría confiable ni las respuestas como dataset completamente reproducible. No se añadieron columnas, eventos, migraciones ni cambios de scoring. Contratos pendientes de diseño detallado, tests y aprobación de privacidad; C0 sigue abierto.

## 31. C0 — replay histórico, exportación y borrado (2026-11-29)

### Replay: qué puede y qué no puede reconstruirse

- `Response` conserva `p_known_before/after`, `elo_before/after`, `expected_p`, `grade`, `question_version`, `selection_policy` y `fsrs_r_before`. Esto es una base útil de auditoría, no un snapshot completo del motor.
- BKT: `offline_eval.bkt_pairs_from_db()` vuelve a calcular predicciones con `BKTModel()` por defecto; no carga `SkillBKTParams` históricas ni el `p_guess` efectivo por ítem. El propio docstring de `offline_eval.py` ya califica el resultado como aproximado. No debe utilizarse como baseline científico exacto ni para comparar versiones del motor.
- FSRS: el registro guarda el grade y R previa, pero no la estabilidad/dificultad previas, el due/last_review previo, la versión de pesos/algoritmo ni desired retention usados. `UserSkillState` conserva el estado actual por skill, no la secuencia histórica completa. No se puede reconstruir exactamente cada transición FSRS a partir de `responses`.
- Elo: el snapshot de rating antes/después y `expected_p` permite auditar el resultado observado por respuesta; falta un identificador explícito de versión/configuración del algoritmo y un contrato de replay que demuestre equivalencia.
- `question_version` distingue versiones de contenido, pero no sustituye un snapshot inmutable de los parámetros adaptativos ni garantiza por sí sola que el contenido histórico siga disponible.

### Exportación RGPD: cobertura estructural existente

- `services/data_export.py` declara `EXPORT_VERSION = 2`, clasifica las tablas con FK directa a `users` en `EXPORTED` o `EXCLUDED`, y mantiene un test que falla si aparece una tabla sin clasificación. La exportación incluye respuestas y las columnas actuales de `Response`, más tablas de usuario, intentos de login por email y suscripción al boletín por email.
- `EXCLUDED` declara `device_fingerprints` y `fraud_review_queue` como antifraude. Esta exclusión está explícita en `export_meta`; debe revisarse su fundamento, necesidad, plazo y comunicación al titular, no confundirse con una omisión accidental.
- Los secretos se excluyen por `SECRET_COLUMNS`; en relaciones con otras personas se eliminan campos de terceros según `Rule`. La cobertura estructural del test no demuestra por sí sola exhaustividad de datos indirectos, conectores externos ni copias de seguridad.

### Borrado: comportamiento observado

- `request_deletion()` desactiva la cuenta, incrementa `jwt_version`, revoca refresh tokens y abre/reutiliza una solicitud `pending` con 30 días de gracia. El login puede restaurarla durante la gracia solo tras completar 2FA.
- `account_purge_loop()` se inicia desde `main.py` y consulta cada seis horas; `purge_due()` procesa cada solicitud en savepoint y registra `completed`. La purga elimina sesiones/respuestas y tablas de aprendizaje declaradas, desvincula `analytics_events`, `audit_log` y `campaign_clicks`, elimina intentos de login y datos de moderación escritos por el usuario, y anonimiza la fila `users`.
- Se conservan deliberadamente registros económicos/de pago, antifraude, duelos compartidos, `gdpr_requests` y `admin_action_log`; la fila de usuario se anonimiza en lugar de borrarse físicamente por dependencias FK. Esta arquitectura exige evaluar si los identificadores retenidos son realmente anónimos o siguen siendo seudónimos correlacionables. La afirmación de irreversibilidad no debe darse por probada solo por sustituir email/username.
- Las pruebas unitarias/integración cubren gracia, cancelación, idempotencia, purga, clasificación de tablas y transiciones del ciclo de vida; no se ha podido ejecutar CI en runner funcional. Por tanto, su existencia no se reporta como PASS.

### Decisiones y gates pendientes

1. Crear un contrato versionado de replay por modelo: BKT params + guessing efectivo + source; Elo config; FSRS weights/desired retention + estado previo; contenido/grader y selección. No reconstruir desde valores actuales.
2. Separar snapshots de predicción (qué sabía el motor al decidir) de eventos de resultado (qué ocurrió), con IDs de versión inmutables y trazabilidad de cambios.
3. Añadir a la matriz de exportación los futuros eventos de asistencia/WCE y comprobar exportación round-trip sin secretos ni datos de terceros.
4. Elaborar una matriz de retención por categoría: aprendizaje, antifraude, contabilidad, moderación, auditoría, solicitudes RGPD, logs operativos y backups; definir base, finalidad, plazo, borrado y excepciones con revisión legal.
5. Verificar borrado en proveedores externos, colas, observabilidad, backups y archivos derivados; documentar plazos reales de expiración y prueba de ejecución, no solo el borrado en PostgreSQL.
6. Revisar la anonimización de identificadores conservados y evitar describir como anónimo cualquier dato que siga siendo enlazable por claves persistentes.

**Estado:** auditoría estática de rutas y tests existentes completada parcialmente. No se cambió comportamiento, schema, migraciones, algoritmo, ni política legal. La exportación y purga tienen mecanismos y tests estructurales existentes; la equivalencia histórica y la retención completa multi-sistema siguen sin demostrar. CI/runtime siguen pendientes. C0 continúa abierto.

## 32. C0 — matriz técnica de retención, exportación y borrado (2026-11-29)

La auditoría se amplía en [`WHETZY_DATA_RETENTION_MATRIX_2026-11-29.md`](WHETZY_DATA_RETENTION_MATRIX_2026-11-29.md). Hallazgo y corrección: `newsletter_subscribers` se exportaba por email pero no aparecía en las listas de purga. Se añadió borrado case-insensitive por email en `_purge_user()` y test de regresión. También se conserva `admin_action_log` y parte de la economía/antifraude, mientras que los TTL de logs, proveedores y backups no están demostrados.

**Estado:** matriz técnica creada, sin fijar plazos legales ni modificar comportamiento. RET-01 queda implementado en la rama, pendiente de ejecutar su test; RET-02 a RET-08 permanecen abiertos. C0 no se cierra. La sustitución de identificadores de `users` no prueba anonimización irreversible de filas correlacionables. Tests y runtime siguen sin ejecución verificable por el bloqueo de Actions.


## 33. C0 — replay de placement IRT y trazabilidad de parámetros (2026-11-29)

La calibración JMLE de `backend/app/ml/irt_calibration.py` es un proceso offline puro: recibe respuestas ya preparadas, no consulta la base de datos ni promueve parámetros al banco. La propia documentación de 14.10 la declara validada con simulación, no calibrada con respuestas reales. El serving CAT sí está activo: `services/placement.py` construye `IRTItem` desde los valores actuales de `Question.elo_rating`, `discrimination` y `guessing`, y el motor EAP actualiza theta.

**Defecto corregido en esta rama:** la escritura de `Response` en `services/placement.py` no asignaba `question_version`, por lo que todas las respuestas CAT heredaban el default `1`, aunque `Question.content_version` hubiera avanzado. Ahora copia la versión activa del ítem. Se añadió una regresión de integración que eleva la versión a `7` antes de responder y verifica el valor persistido; está escrita, pendiente de ejecución por el bloqueo actual de CI.

**Brecha de replay reproducible:** `_rebuild_state()` vuelve a cargar el pool y reproduce las respuestas históricas con los parámetros actuales de cada pregunta. `Response` guarda `question_version`, pero no se observó snapshot de dificultad IRT efectiva, discriminación, guessing, versión del algoritmo, prior/grid ni configuración CAT por respuesta/sesión. Si se modifica el banco o los parámetros entre respuestas, el resultado reconstruido puede diferir del resultado calculado en el momento original. La versión de contenido por sí sola no conserva el vector de parámetros IRT.

**Contrato recomendado antes de llamar a esto replay exacto:**
- congelar por sesión un `placement_engine_version`, `irt_model_version`, prior/grid, límites y configuración CAT;
- guardar por ítem administrado el trío efectivo `a/b/c` y la versión de contenido utilizada;
- persistir el estado EAP previo/posterior o una secuencia determinista con todos los inputs;
- mantener un identificador de calibración y aprobación explícita para promover parámetros offline a producción;
- diferenciar pruebas de recuperación simulada, calibración real, validación independiente y promoción.

No se habilitó JMLE en producción ni se alteró el serving. La implementación actual sigue siendo útil para estimación adaptativa en tiempo real, pero no permite afirmar reconstrucción histórica exacta bajo mutación del banco. Tests no ejecutados por el bloqueo de Actions.


## 34. C0 — replay de BKT, Elo y FSRS; semántica del guessing (2026-11-29)

La revisión estática de `quiz.py`, `engine/bkt.py`, `engine/bkt_params.py`, `engine/elo.py`, `engine/fsrs.py`, `models/session.py`, `models/user.py` y `ml/offline_eval.py` precisa el contrato de replay:

**BKT**
- La ruta productiva sí carga/deriva parámetros por skill (`load_registry()` + `ensure_params()`). El prior deriva `p_g` y `p_s` desde el formato/opciones y discriminación del banco; `p_l0`, `p_t` y los parámetros de declaración de ignorancia conservan defaults salvo que se persistan valores explícitos.
- `quiz.guess_rate()` sobrescribe `p_g` para true/false y MCQ. Para free-response devuelve `None`, por lo que BKT usa el `p_g` agregado de la skill. Si una skill mezcla tipos, ese promedio puede incluir guessing de MCQ al procesar una respuesta libre. Esto es una **inconsistencia de semántica que requiere decisión**, no se corrige sin especificar la política por ítem.
- `bkt_params.py` no lee `Question.guessing` para derivar BKT; usa formato/opciones y `Question.discrimination`. `Question.guessing` sí participa en el camino IRT de placement. Además, `collect_populations()` y `refresh_skill_params()` no filtraban `Question.is_active` ni `Question.pool`: el prior podía incorporar preguntas inactivas y del banco reservado de simulacro. **Corregido en esta oleada:** ambos agregadores usan exclusivamente preguntas `is_active=True` y `pool="practica"`; se añadió una regresión parametrizada para inactivas y reservadas. La prueba está escrita, pendiente de ejecución. Esto no resuelve el `p_g` agregado que una pregunta free-response hereda dentro de una skill mixta; esa semántica requiere una decisión y un contrato por ítem. Se corrigió también el docstring de `models/bkt.py` para no afirmar lo contrario.
- `Response` guarda `p_known_before/after`, pero no los seis parámetros BKT efectivos ni el `p_guess` aplicado. El evaluador histórico usa defaults y está correctamente marcado como aproximado.

**Elo**
- `Response.expected_p` conserva la probabilidad Elo anterior al resultado y permite evaluar esa predicción sin reconstruir el modelo. `elo_before/after` conserva la habilidad del alumno, pero no el rating del ítem previo/posterior ni los K efectivos/configuración/contador exactos usados. La dificultad actual del ítem es mutable. Por tanto, evaluación de predicción guardada sí; replay exacto del ajuste de ambos lados, no.
- El evento explícito `declared_unknown` actualiza la habilidad Elo del alumno pero no mueve `Question.elo_rating` ni incrementa `elo_updates`; cualquier replay debe conservar esa distinción de origen.

**FSRS**
- `UserSkillState` conserva estabilidad, dificultad y vencimiento actuales. No conserva un ledger de cada transición FSRS ni snapshots del estado anterior/posterior por respuesta, pesos FSRS, desired retention o versión del scheduler.
- `Response.grade` conserva la nota base usada para XP, no necesariamente la nota efectiva enviada a FSRS: dentro del mismo día, `_apply_engines()` limita la nota de FSRS a Good (3), pero persiste/retorna la nota base (que puede ser Easy=4). No se persiste el grade efectivo FSRS ni `expected_time_ms` usado para derivarlo.
- El número de repeticiones se reconstruye desde el contador general de intentos BKT; no es un contador FSRS independiente. La fecha anterior se toma de `UserSkillState.updated_at`, no de un evento FSRS autónomo. Los tests cubren comportamiento matemático, no replay histórico de DB.

**Decisión de arquitectura**
- No se añaden columnas sueltas para “completar” replay. Antes debe definirse un evento de evidencia versionado, con origen, instante efectivo, versión de contenido/grader, predicción y parámetros efectivos, entrada de tiempo con procedencia, estado de modelo antes/después y configuración/versión del motor.
- Separar snapshot de decisión, evento observado y transición del estado; modelar las tres familias (BKT/Elo/FSRS) sin asumir que una respuesta implica que todos los motores recibieron exactamente la misma observación.
- La evaluación de predicciones ya guardadas (p. ej. `expected_p`) debe permanecer separada de la reconstrucción contrafactual del algoritmo.
- Definir el tratamiento de respuestas libres en skills mixtas antes de cambiar `p_g`; añadir pruebas de integración que distingan MCQ, true/false, free-response y skill mixta.

No se alteraron fórmulas, scoring, selección ni schema. C0 continúa abierto; CI/runtime no están verificados.

## 35. C0 — cobertura de `content_version` frente a inputs del motor (2026-11-29)

La corrección de §33 hace que placement guarde la versión de contenido que conoce, pero la auditoría de `content_loader.student_view()` y `_upsert_question()` detecta que el contador no cubre todos los campos que cambian el comportamiento del motor. El loader incrementa `content_version` al cambiar el conjunto de campos de `student_view` (enunciado, opciones, respuesta, código, explicación e interactivo), pero asigna por separado `skill_id`, `difficulty_tier`, `source`, `pool`, `expected_time_ms`, `discrimination` y `guessing`.

**Impacto observado**
- Cambiar `expected_time_ms` altera `_grade_from_response()` y por tanto la nota que alimenta FSRS, sin subir `content_version`.
- Cambiar `discrimination` o `guessing` cambia parámetros IRT del CAT; `discrimination` también participa en el prior BKT derivado. Esos cambios no suben `content_version`.
- Cambiar `skill_id` reasigna la pregunta a otra unidad de conocimiento y cambia el estado BKT/Elo al que se aplica la evidencia, sin subir `content_version`.
- Cambiar `pool` modifica si el ítem puede aparecer en práctica o queda reservado para simulacro; cambiar `difficulty_tier`/la dificultad editorial puede cambiar el Elo sembrado si `elo_updates == 0`. Ninguno de estos cambios está representado de forma completa por el contador actual.
- `QuestionPatch` incrementa `content_version` para cualquier campo que permita editar, pero el esquema PATCH no expone todos los parámetros anteriores; loader y PATCH no comparten hoy un único contrato de versionado.

**Decisión requerida**
- No ampliar a ciegas `student_view`: el loader asigna cada clave de ese mapping directamente a atributos ORM, mientras que la dificultad IRT de origen puede ser un campo transitorio usado para sembrar Elo. Se necesita separar `learner_content_view`, `grading_view` y `model_parameter_view` o definir un `question_revision` inmutable que abarque todos los inputs relevantes.
- Mantener `content_version` como revisión del contenido visible/corregible, o formalizar que representa también inputs del motor; no mezclar semánticas sin migración/contrato y sin ajustar Content Studio.
- Añadir tests de regresión para mutaciones de `skill_id`, `expected_time_ms`, `discrimination`, `guessing`, `pool` y dificultad, verificando qué versión debe incrementarse y cómo se preserva el rating Elo aprendido.
- El snapshot de parámetros efectivos por respuesta/sesión sigue siendo necesario: un contador de revisión no sustituye los valores históricos `a/b/c`, `p_g/p_s`, `expected_time_ms`, grader ni versiones del algoritmo.

No se modificó el loader ni el esquema en esta pasada porque el cambio puede provocar una subida masiva de versiones en el próximo arranque y afecta al contrato del Content Studio. C0 permanece abierto.

## 36. C0 — contrato propuesto de revisiones inmutables de pregunta (2026-11-29)

Este apartado fija el contrato de diseño para cerrar §35. No implementa todavía tablas ni migraciones: antes se necesita validar compatibilidad de sesiones activas, Content Studio, exportación RGPD, purga, analítica y despliegues con el ledger de evidencia.

### 36.1 Cuatro dimensiones independientes

Una única versión entera no debe representar cuatro clases de cambio distintas. Se añade una dimensión auxiliar de procedencia para fuentes, sin convertirla en un input del motor:

| Dimensión | Incluye | No incluye |
|---|---|---|
| Contenido de presentación | enunciados ES/EN, opciones, código visible, explicaciones, fuentes mostradas | clave efectiva de corrección, parámetros IRT |
| Grader / corrección | clave, respuestas aceptadas, normalización, checker interactivo y versión del evaluador | dificultad, pool |
| Parámetros de modelo | skill destino, dificultad editorial de origen, discriminación, guessing, expected time y versión de parámetros | Elo aprendido en vivo |
| Elegibilidad / entrega | activa/inactiva, pool práctica/simulacro y reglas de exposición | cambios en mastery del alumno |

elo_rating, elo_updates, estados BKT del alumno y estado FSRS son estado aprendido mutable, no parámetros editoriales de la pregunta. No deben sobrescribirse al cargar contenido ni confundirse con una revisión de autoría.

### 36.2 Fuente inmutable y huellas

Contrato recomendado: una revisión inmutable por pregunta con identificador estable, question_id, secuencia, created_at, source_revision (commit/content source), y snapshots JSON canónicos separados por dimensión. Cada dimensión lleva SHA-256 calculado sobre JSON canónico UTF-8 (claves ordenadas, separadores estables y sin valores no deterministas). Un cambio en una dimensión crea una nueva revisión; las dimensiones no modificadas pueden conservar el mismo hash. No actualizar una revisión histórica en sitio.

La respuesta debe apuntar a la revisión exacta servida, no consultar la fila mutable de questions al reconstruir historia. Response.question_version se conserva durante transición como compatibilidad de API/analítica, pero deja de ser la única prueba de procedencia. La sesión debe guardar la revisión servida antes de que el cliente pueda responder; no basta con leer la versión actual al hacer submit.

### 36.3 Snapshot de decisión y ledger de evidencia

Separar tres hechos:

1. **Decisión de entrega:** qué pregunta/revisión se mostró, bajo qué pool, selector, CAT/configuración y modelo/prior.
2. **Observación:** respuesta del alumno, resultado de grader, tiempo reportado con su procedencia, asistencia utilizada, evento declared_unknown y momento efectivo.
3. **Transición:** qué motores consumieron esa observación, qué parámetros/configuración usaron y estados anteriores/posteriores.

No asumir que una respuesta actualiza siempre todos los motores. Registrar por motor si se aplicó, se omitió o se rechazó, con razón estable. Para replay deben poder identificarse grader, BKT params y override efectivo p_guess, Elo item/user ratings y K, FSRS grade efectivo/weights/desired retention, CAT IRT a/b/c + prior/grid, y versiones de código/configuración. Si una pieza no se puede reconstruir, marcar la evidencia como legacy_unverifiable o partial; no rellenarla con valores actuales ni defaults y llamarla replay exacto.

### 36.4 Migración segura y compatibilidad

- Fase A — contrato y clasificadores puros: funciones compartidas por loader, PATCH y Content Studio que produzcan los cuatro snapshots/hashes sin escribir en DB. Tests de equivalencia e idempotencia.
- Fase B — lectura sombra: comparar hashes calculados con contenido vigente; reportar cuántas preguntas cambian en cada dimensión. No incrementar versiones ni alterar preguntas durante el arranque.
- Fase C — backfill explícitamente histórico: crear una revisión inicial por fila actual, marcada como legacy_snapshot con fecha de captura y sin afirmar que representa la pregunta que vio cada respuesta antigua. Respuestas antiguas sin procedencia quedan legacy_unverifiable.
- Fase D — escritura transaccional: al servir una pregunta, fijar revisión en la sesión; al responder, enlazar respuesta y snapshots efectivos en una transacción. Mantener question_version mientras consumidores antiguos dependan de ella.
- Fase E — promoción: cambiar Content Studio para mostrar el impacto por dimensión; activar enforcement solo después de comprobar sesiones activas, exámenes, placement, duelos, exportación y purga.
- Reversión: detener nuevas escrituras de revisiones sin borrar ledger ni reescribir respuestas históricas. Migraciones aditivas; no reinterpretar filas antiguas.

### 36.5 Puertas de aceptación antes de implementar

1. Un cambio de explicación no cambia grader, parámetros ni elegibilidad.
2. Un cambio de clave/checker incrementa grader y no reescribe respuestas anteriores.
3. Un cambio de expected_time_ms, discrimination, guessing o skill destination cambia solo la dimensión de modelo pertinente.
4. Un cambio de pool/active cambia elegibilidad y no reescribe el historial de entrega.
5. Elo aprendido nunca se resiembra por un cambio editorial; un cambio de skill destination requiere una política explícita para el estado acumulado y las respuestas anteriores.
6. Dos arranques con la misma fuente generan hashes idénticos y ninguna escritura adicional.
7. Una sesión activa responde contra la revisión que recibió, incluso si el contenido cambia entre entrega y submit.
8. Exportar y purgar una cuenta trata las nuevas referencias conforme a la matriz de retención; ninguna clave externa queda huérfana ni se borran registros compartidos sin política aprobada.

**Estado:** contrato de diseño propuesto, no implementado. La corrección del prior BKT de esta oleada es independiente y ya filtra a preguntas activas de práctica. C0 sigue abierto hasta completar la implementación por fases y ejecutar pruebas reales.


## 37. C0 — clasificador puro de revisiones y preview dimensional (2026-11-29)

Se incorporó `backend/app/services/question_revisions.py` como contrato sombra, sin escrituras ni cambios de serving. Produce vistas canónicas y fingerprints SHA-256 deterministas para cuatro dimensiones operativas — presentación, grader, parámetros de modelo y elegibilidad/entrega — y una dimensión auxiliar de procedencia (`source`). Los hashes no dependen del orden de inserción de claves. Los defaults de la vista fuente se alinean con los del loader/ORM (`type=mcq`, `difficulty_tier=medium`, `expected_time_ms=15000`, `discrimination=1.0`, `guessing=0.2`, explicaciones vacías y `pool=practica`). El estado aprendido (`elo_rating`, `elo_updates`) queda excluido deliberadamente.

**Reglas importantes del clasificador**
- Enunciado, opciones, código y configuración interactiva forman parte de la entrada contextual del grader además de la presentación; una modificación de opciones puede cambiar qué respuesta es correcta aunque `correct_index` no cambie.
- Las explicaciones afectan presentación, no el grader.
- `skill_id`, dificultad editorial, discriminación, guessing y tiempo esperado afectan la dimensión de modelo.
- `pool` y `is_active` se clasifican como elegibilidad. `is_active` no recibe default en la vista fuente: el loader actual no lo sincroniza desde JSON y la ausencia no puede interpretarse como activo.
- `source` se registra como procedencia, no como input de scoring.

Content Studio `/diff` devuelve ahora `revision_impact` por dimensión en modo solo lectura, junto al `bumps_version` legado. No modifica la semántica del contador actual, no escribe contenido/DB y no pretende que los snapshots estén persistidos. Se añadieron tests unitarios de estabilidad de hashes, aislamiento de dimensiones, entradas de grader, defaults del loader y exposición del impacto por API.

**Límite deliberado:** todavía no hay una revisión inmutable en DB, no se captura la pregunta servida en la sesión, y `submit_answer()` sigue corrigiendo con la fila mutable actual. Tampoco se corrige aún el replay CAT/IRT de placement. El clasificador es la base verificable para la fase de lectura sombra; no cierra por sí solo el riesgo de sesiones activas. Tests escritos, no ejecutados en CI.


## 38. C0 — placement: fijación del alcance y de la pregunta servida (2026-11-29)

La auditoría del endpoint `answer_placement()` detectó que, a diferencia de `submit_answer()`, placement no comprobaba que el `question_id` enviado coincidiera con el ítem que el servidor había entregado. El endpoint cargaba cualquier pregunta existente, derivaba el track inicial desde su skill y añadía una respuesta. Esto permitía intentar inyectar una pregunta de otro track o repetir una pregunta ya consumida; no había una prueba server-side de entrega.

**Corregido en esta oleada, reutilizando columnas existentes (sin migración):**
- `start_placement()` persiste `StudySession.track_id` y `current_question_id` con el alcance y la primera pregunta seleccionada.
- `_session_track_id()` prioriza el track fijado en la sesión; mantiene la consulta histórica por respuestas como fallback para sesiones antiguas.
- `answer_placement()` exige que el ID recibido sea exactamente el pendiente de la sesión; los IDs de otro track, los ítems no servidos y los reenvíos de una pregunta consumida reciben HTTP 409.
- Tras responder, se actualiza `current_question_id` al siguiente ítem servido o a `NULL` cuando placement termina.

Se añadieron pruebas de integración para inyección de una pregunta real de otro track y replay de la pregunta ya consumida. Las pruebas están escritas, no ejecutadas.

**Límite residual:** este guard demuestra qué ID se sirvió, pero no congela los parámetros IRT ni la clave de corrección. `answer_placement()` todavía lee la fila mutable al responder, y `_rebuild_state()`/ `get_placement_result()` reconstruyen con el pool y parámetros actuales. La revisión inmutable por sesión y los snapshots a/b/c siguen pendientes. Las sesiones placement creadas antes de este cambio pueden tener `current_question_id=NULL`; fallan cerradas con 409 al intentar contestar, igual que el contrato histórico de migración de la columna en quiz. C0 permanece abierto.


## 39. C0 — pool activo de placement y replay de ítems retirados (2026-11-29)

La inspección de `_track_pool()` encontró otra discrepancia respecto a práctica: placement excluía `pool="simulacro"` y tipos no respondibles, pero no filtraba `Question.is_active` ni `Track.is_active`. Podía iniciar una prueba en una ruta retirada o seguir seleccionando preguntas desactivadas.

**Corregido en esta oleada:**
- El pool seleccionable por defecto exige track activo, pregunta activa, tipo respondible, `correct_index` presente y `pool != "simulacro"`.
- `start_placement()` rechaza tracks retirados con 404.
- El replay usa un pool histórico ampliado (`include_historical=True`) que incluye ítems inactivos, reservados o de un track retirado para no omitir silenciosamente respuestas ya registradas.
- En `answer_placement()`, el motor reconstruye con el pool histórico, pero el siguiente ítem se elige exclusivamente del pool activo. El cálculo de banda y reparto por módulo sigue contando respuestas previas aunque sus preguntas se hayan retirado. `get_placement_result()` también usa el pool histórico.
- Tests añadidos: pregunta inactiva no seleccionable pero presente en lookup histórico, track retirado sin nuevos ítems, y rechazo de inicio en track retirado.

**Límite:** el pool histórico sigue leyendo los parámetros IRT actuales y enlaza por el `skill_id` actual. Si una pregunta se mueve a otra skill/track, el historial puede no encontrarla en el pool original. Los snapshots IRT por respuesta y la revisión servida siguen pendientes. Tests escritos, no ejecutados.


## 40. Replay adaptativo — contrato estricto de tipos y estados (2026-11-29)

La revisión adversaria del replay encontró que algunas conversiones de JSON a `bool`, `int` y `float` podían normalizar entradas malformadas en vez de rechazarlas. Se endureció `engine_transition_replay.py` para validar los tipos originales antes de reconstruir los motores:

- **Contrato común:** versión de snapshot entera (no boolean), fuente textual permitida, resultado booleano estricto, tiempo de respuesta entero no negativo, IDs no vacíos y tiempo esperado entero positivo; timestamp ISO con zona horaria.
- **BKT:** parámetros validados por `SkillParams`; mastery previa finita dentro de [0,1]; contadores enteros no negativos y coherentes; `p_guess_override` finito dentro de [0,1]. Errores de parámetros se traducen a `TransitionReplayError`.
- **Elo:** ratings, K y probabilidad esperada numéricos finitos; interacciones y horizonte K enteros; escala positiva y límites ordenados; ratings previos dentro de los límites congelados.
- **FSRS:** pesos finitos; retención estrictamente entre 0 y 1; máximo intervalo y contadores enteros; grados 1–4; estados de tarjeta permitidos; estabilidad/dificultad/retrievability finitas y dentro de rango; bandera de same-day cap estrictamente booleana.
- **Provenance:** los tamaños de muestra y de usuarios no aceptan booleanos aunque en Python `bool` herede de `int`.

Se añadieron ocho casos parametrizados adicionales a `backend/tests/unit/test_quiz_engine_transition.py` (17 escenarios de tipos inválidos en el bloque parametrizado total). La prueba de grafo Alembic ahora compara también el AST estático con `ScriptDirectory`, todas las revisiones cargadas y el head que Alembic reconoce.

**Estado:** implementación y regresiones escritas; no ejecutadas por el bloqueo de GitHub Actions (jobs fallan antes de asignar runner). No se afirma replay verificado en producción ni se ha aplicado ninguna migración. Los snapshots siguen sin firma externa/no-repudio; la consistencia matemática no demuestra por sí sola que el registro no haya sido manipulado.


## Ratificación de WCE como dirección arquitectónica — ADR-101 (2026-11-30)

WCE queda aprobado como dirección estratégica de evolución e investigación de Whetzy. Se conservan sus siete motores conceptuales, entidades conceptuales y fases C0–C10 descritas en esta arquitectura y desarrolladas en [WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md](WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md).

Esta ratificación no declara que los motores o entidades estén implementados, ni autoriza migraciones/tablas nuevas. C0 debe contrastar cada contrato y consumidor; C1 especifica semántica y datos; C2–C8 se desarrollan offline y con baseline comparable; C9 exige shadow evaluation; C10 requiere piloto, resultados, rollback y aprobación de promoción. BKT/FSRS/Elo/IRT existentes siguen siendo baseline. La promoción no puede cambiar recomendaciones de alumnos hasta superar integridad de medición, calibración, privacidad, suficiencia de muestra, revisión científica y gate humano.
