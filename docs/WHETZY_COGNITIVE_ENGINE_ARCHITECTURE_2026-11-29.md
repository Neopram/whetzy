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
