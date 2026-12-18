# Whetzy — plan integral de transformación a producto de clase mundial

> **Corte documental:** 2026-11-29.  
> **Rama de trabajo:** feat/whetzy-clean-transform-2026-11-28.  
> **PR de integración:** #489.  
> **HEAD de referencia al redactar (snapshot histórico, no HEAD actual):** `8916acd102f73ad62ccc844940f724eed7de9f38`.  
> **Base de master:** ea3e11b59f472bb0e8842dd56ab1f740af5a4855.  
> **Estado:** plan estratégico y especificación de aceptación; no es una declaración de implementación, de calidad certificada ni de release.  
> **Límite:** no modifica master, no fusiona, no despliega y no autoriza cambios en producción.

Este documento reúne y amplía la auditoría de producto, experiencia, pedagogía, contenido, gamificación, negocio, ingeniería, seguridad, privacidad, legalidad, operación y crecimiento. Está diseñado para convertir la percepción actual de Whetzy —aproximadamente 4/10 según el Owner— en un programa de mejora medible. No afirma que la puntuación sea una medición independiente ni promete un 10/10 automático.

---

## 1. Dictamen y ambición de producto

Whetzy no debe convertirse en una colección de quizzes con puntos, ni en un clon de Duolingo, ni en un IDE genérico. Su posicionamiento diferencial debe ser:

**La escuela bilingüe de tecnología que enseña con profundidad, permite practicar de verdad, adapta el recorrido al conocimiento demostrado y explica con honestidad cuándo existe evidencia suficiente para considerar a alguien preparado.**

La combinación estratégica es:

1. **Enseñanza antes que evaluación.** La pregunta no debe sustituir a la explicación. El alumno debe comprender un concepto, ver cómo se aplica, practicar con ayuda y después demostrar que puede usarlo sin ayuda.
2. **Competencia demostrada.** No basta con responder correctamente preguntas de selección múltiple. Se debe poder explicar, depurar, construir, justificar decisiones y transferir conocimientos a situaciones nuevas.
3. **Adaptación útil y explicable.** El sistema debe proponer la siguiente actividad por motivos visibles y comprobables, no por una sensación opaca de personalización.
4. **Práctica real sin promesas falsas.** El playground y los proyectos deben ser espacios de trabajo útiles, con límites de seguridad claros y distinción entre ejecución exploratoria y evidencia verificada.
5. **Progreso no destructivo.** La persona conserva su aprendizaje, proyectos, badges y logros. El descanso no borra lo conseguido.
6. **Confianza como característica del producto.** Datos, fuentes, licencias, pagos, certificados, privacidad y estados del sistema deben ser exactos y auditables.
7. **Bilingüismo editorial real.** Español e inglés no son una cadena de traducción; ambos deben ser textos naturales, técnicamente correctos y equivalentes en profundidad.
8. **Diseño memorable y funcional.** La identidad neón y 3D debe ayudar a orientarse y comprender, no competir con la lectura ni perjudicar accesibilidad o rendimiento.

### 1.1 Lo que debe permanecer invariable

- Free mantiene el motor adaptativo completo, práctica, simulacros, examen final y certificado; no se degradará la enseñanza para forzar una conversión.
- Pro Max mantiene el tutor ilimitado. No se cambiará su promesa por “reportes avanzados” o “certificaciones completas”.
- Readiness expresa evidencia, cobertura, incertidumbre y brechas. Nunca garantiza aprobar un examen oficial.
- No se presentarán usuarios, popularidad, retención, testimonios, resultados laborales ni superioridad competitiva sin datos reales y fechados.
- La ejecución arbitraria no se trasladará a un servidor por comodidad. La arquitectura seguirá browser-first salvo una decisión explícita y un análisis de seguridad/coste que demuestren necesidad.
- Whetzy Intelligence es un proyecto separado: ninguna dependencia de runtime, credenciales del Owner o datos personales de alumnos.
- No se introducirá Redis ni otra infraestructura gestionada por anticipación; ADR-61 D1 se conserva. Cualquier servicio nuevo requiere caso de uso, coste, operación, fallback y aprobación.
- No se reescribirá la plataforma para perseguir una arquitectura “perfecta”. Se mejora sobre la base existente con cambios pequeños, reversibles y medibles.

### 1.2 Principio que corrige el problema “demasiadas preguntas y poca información”

La unidad principal de Whetzy debe ser la **experiencia de aprendizaje**, no la pregunta.

Una pregunta sirve para diagnosticar, recuperar, practicar o evaluar. No debe ser el contenido central de una lección ni el sustituto de un ejemplo trabajado. El número de preguntas por sí solo no mide la calidad de una ruta.

Cada pantalla de aprendizaje debe responder, con claridad, a cinco preguntas del alumno:

- ¿Qué voy a aprender?
- ¿Por qué importa en el trabajo, en un proyecto o en el examen?
- ¿Cómo funciona, explicado de manera comprensible?
- ¿Cómo se aplica y cómo sé que lo hice bien?
- ¿Qué puedo hacer ahora y por qué es el siguiente paso correcto?

Si una pantalla solo contesta “¿qué opción eliges?”, no ha enseñado lo suficiente.

---

## 2. Estado real, alcance y autoridad documental

### 2.1 Corte vivo de GitHub

| Dato | Estado comprobado |
|---|---|
| PR integradora | #489 |
| URL | https://github.com/Neopram/whetzy/pull/489 |
| Rama | feat/whetzy-clean-transform-2026-11-28 |
| HEAD | 8916acd102f73ad62ccc844940f724eed7de9f38 |
| Base | master |
| SHA base | ea3e11b59f472bb0e8842dd56ab1f740af5a4855 |
| Estado | abierta, draft, no fusionada |
| Divergencia | 231 commits delante, 0 detrás |
| Diff reportado por GitHub | 182 archivos, +14.976 / −1.474 |
| CI más reciente inspeccionado para el HEAD | run 46218283116 |
| Jobs del run | backend, frontend, e2e y android |
| Resultado operativo | failure antes de ejecutar steps; el campo steps es null, sin ejecución de suites |
| Master | no modificado por esta documentación |
| Producción | no desplegada por esta tarea |

El error de asignación de runner no es un test funcional fallido y tampoco es un test superado. No se repetirá el mismo reintento sin una causa corregida.

Las cifras del PR son datos de GitHub en ese corte. No deben copiarse a documentos históricos como si fueran cifras permanentes.

### 2.2 Jerarquía documental

1. **docs/DECISIONS.md:** decisiones del Owner y ADR. Ningún plan puede reescribirlas.
2. **docs/AUTONOMOUS_STATE.md:** fuente operativa de estados, prioridades, dependencias y evidencia por ítem.
3. **Ledger/series existentes:** IDs y criterios ejecutables. Un requisito estratégico todavía no registrado no se declara “en marcha” ni “terminado”.
4. **Código, migraciones y contratos:** prueban qué está implementado en la rama revisada.
5. **Tests ejecutados, CI y revisión independiente:** prueban qué ha sido validado. Un test escrito no equivale a un test pasado.
6. **Este documento:** especificación estratégica, orden de producto, criterios y propuestas. No es una segunda fuente de estado.
7. **Auditoría PRODUCT_TEARDOWN_AND_GAP_REGISTER_2026-11-29.md:** hallazgos con evidencias y límites de inspección.
8. **TRANSFORMATION_RECONCILIATION_2026-11-28.md:** reconciliación técnica, snapshots y PRs.

No se añadirán IDs improvisados al ledger ni se cambiarán porcentajes a mano. La creación, asignación o modificación de filas se hará con el procedimiento del proyecto y las guardas existentes, después de reconciliar dependencias. Hasta entonces, las propuestas nuevas de este documento son backlog estratégico no aceptado como DONE.

### 2.3 Qué se inspeccionó y qué no

La auditoría base enumeró 38 entradas de página, 103 componentes React y la estructura de 5.432 entradas del árbol en el snapshot descrito por el informe. La revisión de páginas y de los subsistemas críticos fue estática y selectiva. No se leyó línea por línea todo el repositorio, no se renderizaron todas las rutas en navegador, no se ejecutó el conjunto de pruebas, no se realizó pentest externo y no hubo revisión legal profesional.

Esta precisión es parte de la calidad del trabajo: no se confunde inventario con inspección completa ni código presente con experiencia validada.

---

## 3. Modelo de calidad: cómo distinguir realidad, estimación y promesa

Whetzy debe adoptar una **capa de verdad del producto**: una afirmación visible al usuario debe tener tipo, fuente, fecha, alcance, versión y propietario.

### 3.1 Cinco clases de dato

| Clase | Ejemplo | Cómo se presenta |
|---|---|---|
| Hecho operativo confirmado | Una respuesta se guardó; un pago fue confirmado por webhook; una prueba se ejecutó en servidor | Confirmado, con fecha/estado; si falla la confirmación no se presenta como realizado |
| Dato de catálogo versionado | Número de tracks, skills, lecciones o preguntas | Snapshot con fecha, SHA/versión y método de conteo |
| Estimación del modelo | BKT, FSRS, Elo, intervalo de dominio o readiness | Estimado; explicar muestra, incertidumbre y actualización |
| Dato externo sujeto a cambio | Precio, blueprint de certificación, versión de una tecnología, condición de proveedor | Fuente primaria, fecha de consulta, versión/país y fecha de revisión |
| Afirmación comercial | “Job-ready”, “popular”, “mejor”, “reconocido”, “oficial” | Prohibida hasta tener evidencia y permiso verificables; se omite si no puede probarse |

### 3.2 Estado de verificación del contenido

Cada unidad curricular, pregunta, explicación, ejemplo, imagen, dataset y ejercicio debe tener un estado explícito:

1. **DRAFT:** autoría en curso; no se presenta como aprobado.
2. **SOURCED:** fuente primaria o fuentes suficientes identificadas y guardadas.
3. **FACT-CHECKED:** datos, definiciones, ejemplos y respuestas contrastados.
4. **TECH-VALIDATED:** código, comandos, outputs, queries o procedimientos ejecutados en un entorno reproducible cuando corresponda.
5. **PEDAGOGY-REVIEWED:** nivel, objetivos, secuencia, dificultad, feedback y evaluación revisados.
6. **BILINGUAL-REVIEWED:** ES y EN revisados por significado, naturalidad y equivalencia; no basta con que existan ambas cadenas.
7. **RIGHTS-CLEARED:** licencia, permisos, atribución y restricciones documentados por artefacto.
8. **APPROVED:** revisión independiente y release gate completos.
9. **REVIEW-DUE / RETIRED:** fuente, software, examen o dato externo cambió; el contenido necesita nueva revisión o se oculta.

No existe “100 % verificado para siempre”. La promesa realista es: **verificado para una versión, con fuentes y fecha, con caducidad de revisión cuando el tema cambia**.

### 3.3 Pasaporte de procedencia por artefacto

Metadatos mínimos:

- ID estable y versión del artefacto.
- Track, módulo, skill, idioma y prerrequisitos.
- Autor y revisor independiente.
- Fuente primaria, URL, título, versión o fecha de publicación.
- Fecha de consulta y fecha de próxima revisión.
- Licencia del material original y licencia del derivado.
- Registro de qué parte se reutilizó y qué parte se redactó de forma original.
- Hash/commit o snapshot de la fuente si el contenido requiere reproducibilidad.
- Tipo de validación técnica ejecutada y versión del runtime.
- Resultado de revisión factual, pedagógica, lingüística y de derechos.
- Estado de publicación y motivo de retirada.

Una cita no demuestra por sí sola originalidad, exactitud ni autorización para adaptar. El gate de track30 permanece NO-GO hasta obtener las revisiones independientes registradas en sus release gates. La eliminación de URLs no demuestra originalidad.

### 3.4 Verificación de cifras y snapshots públicos

- Generar recuentos desde los artefactos fuente, no desde contadores duplicados escritos a mano.
- Registrar fórmula, filtros, fecha y commit.
- Separar “tracks publicados”, “tracks declarados”, “skills activas”, “skills con lección aprobada”, “skills con práctica bilingüe”, “preguntas aprobadas” y “preguntas reservadas”.
- Mostrar en Evidence una fecha de captura generada, no una constante manual.
- Si un snapshot no puede regenerarse o no coincide con los archivos, no se muestra como cifra actual.
- Mantener un chequeo que falle si catálogo, documentación, evidence screen e i18n divergen.
- Los datos de mercado nunca se convierten en hechos intemporales: cada afirmación lleva geografía, moneda, plan, fecha y URL.

---

## 4. La experiencia que debería vivir un alumno

### 4.1 Antes de registrarse: entender el valor en menos de tres minutos

La landing debe demostrar aprendizaje, no solo anunciarlo.

**Experiencia objetivo:**
- El alumno ve una demo real de una habilidad, un fragmento de explicación, un mini-lab ejecutable y un ejemplo de readiness.
- Entiende que la plataforma es bilingüe, qué disciplinas cubre y qué significa el motor adaptativo.
- Puede explorar una ruta y ver resultados de aprendizaje antes de crear cuenta.
- Comprende claramente qué es gratis y qué añade Pro Max.
- Ve fuentes y límites de las afirmaciones importantes.
- No ve testimonios, contadores, ratings ni claims sociales ficticios.

**Mejora creativa:** una demo interactiva llamada **“Prueba el motor”** que presenta un pequeño reto y después enseña por qué Whetzy recomendaría una explicación, una práctica o un repaso. No debe crear progreso falso ni enviar datos sensibles. Es una demostración aislada.

### 4.2 Onboarding: preguntar lo mínimo que cambia el recorrido

No convertirlo en un formulario largo. Recoger:
- Objetivo principal: aprender, construir un proyecto, cambiar de rol, preparar certificación o explorar.
- Tiempo sostenible por sesión: 5, 10, 20 o 40 minutos.
- Experiencia declarada, sin tratarla como prueba de habilidad.
- Track o problema de interés.
- Herramientas disponibles solo cuando afecten a los ejercicios.

La prueba de nivel es opcional, con explicación de su valor y de su incertidumbre. Al finalizar, generar una **ruta explicada**: qué aprenderá, qué prerrequisitos tiene, qué proyecto realizará y qué evidencia le permitirá saber que avanza. Toda respuesta debe poder editarse después.

### 4.3 Hoy: una decisión clara, no un panel de métricas

Mantener la acción principal única, pero explicarla:
- “Hoy te proponemos esto porque…”
- Mostrar si es repaso vencido, concepto débil, prerequisito, continuación de proyecto o elección del alumno.
- Indicar duración estimada con datos reales y margen razonable.
- Permitir “Hoy tengo menos tiempo” y escoger una alternativa equivalente.
- No usar lenguaje de culpa, urgencia ficticia o pérdida de estatus.
- Si una fuente de datos falla, mostrar “No pudimos actualizar tu plan” en vez de inventar una recomendación personalizada.

### 4.4 Dentro de una lección: enseñar, ilustrar, practicar y transferir

La lección debería sentirse como una clase técnica compacta, no como una sucesión de tarjetas de texto y preguntas.

Patrón recomendado para la mayoría de skills:
1. **Objetivo observable:** qué podrá hacer el alumno al terminar.
2. **Contexto:** dónde aparece el concepto en un sistema o trabajo real.
3. **Modelo mental:** explicación y diagrama, animación o analogía verificable.
4. **Fundamento:** explicación suficiente, no un resumen telegráfico.
5. **Ejemplo resuelto:** procedimiento paso a paso, con razonamiento visible.
6. **Error frecuente:** una solución incorrecta y por qué falla.
7. **Checkpoint de comprensión:** una pregunta breve o predicción que sirve para orientar; no una batería de preguntas por defecto.
8. **Práctica guiada:** el alumno completa parte del trabajo y recibe pistas.
9. **Práctica independiente:** resuelve sin la pista principal.
10. **Transferencia:** aplica la misma idea en otro contexto o decide cuándo no usarla.
11. **Resumen:** conceptos, comandos, fórmulas o criterios que conviene recordar.
12. **Fuentes y versión:** enlaces primarios, fecha y nota de vigencia.

No todas las skills necesitan doce pantallas. Una definición sencilla puede ser una lección corta; una habilidad compleja necesita un tutorial, laboratorio y proyecto. La duración declarada debe medir el recorrido real, no el número de palabras.

### 4.5 Evitar que haya demasiadas preguntas

- Cada pregunta debe declarar su función: diagnóstico, recuerdo, comprensión, aplicación, depuración, análisis, transferencia o evaluación.
- Evitar varias preguntas que midan el mismo recuerdo superficial con palabras distintas.
- Reducir MCQ repetitivas cuando el objetivo se pueda evaluar con código, explicación, decisión técnica o artefacto.
- Después de un error, no lanzar automáticamente otra pregunta idéntica: enseñar la idea, ofrecer pista y cambiar el contexto.
- Las sesiones deben admitir “aprender”, “practicar”, “repasar” y “demostrar”; no mezclar los cuatro modos sin avisar.
- Proporcionar una explicación antes del primer test de una skill, salvo diagnóstico optativo.
- La proporción de formatos se ajusta al tipo de skill. Como hipótesis de diseño para auditar, no como regla universal, se puede empezar con una mezcla de explicación, ejemplos, práctica guiada, recuperación y transferencia; los datos de aprendizaje y entrevistas deben decidir el equilibrio.
- Medir preguntas por objetivo y no por volumen: preguntas únicas, redundantes, defectuosas, desactualizadas, con explicación útil y con evidencia de discriminación adecuada.

### 4.6 Una clase no termina al acertar

El alumno debe salir con un resultado visible: una idea que entiende, un ejercicio que sabe resolver, un fragmento de código que funciona, una decisión que puede justificar o un punto concreto que debe revisar. “Has respondido 10 preguntas” no es una conclusión pedagógica suficiente.

---

## 5. Arquitectura pedagógica: una escuela, no un banco de preguntas

### 5.1 Contrato de cada skill

Toda skill publicada debe incluir:
- Definición y alcance.
- Objetivos observables.
- Prerrequisitos y skills dependientes.
- Nivel y razón de ese nivel.
- Explicación de base.
- Ejemplo trabajado.
- Al menos una forma de aplicación.
- Errores habituales y feedback.
- Evaluación alineada con el objetivo.
- Fuente y control de vigencia.
- Equivalencia ES/EN.
- Criterio de dominio y evidencia que lo alimenta.

La ausencia de un elemento se justifica según el tipo de skill; no se completa con contenido de relleno.

### 5.2 Cuatro familias de lección

| Familia | Mejor formato | Evidencia adecuada |
|---|---|---|
| Conceptual | Explicación, visualización, analogía, predicción y contraste | Explicar, clasificar, relacionar y aplicar a un caso |
| Procedimental | Guía paso a paso, comandos, entorno y errores frecuentes | Ejecutar procedimiento, diagnosticar resultado |
| Programación / herramientas | Código, lab, pruebas, output y depuración | Código que supera tests o explicación de la solución |
| Certificación / arquitectura | Escenario, restricciones, trade-offs y justificación | Decisión defendida con criterios y blueprint alineado |

### 5.3 Variedad cognitiva por pregunta

Etiquetar cada pregunta con su objetivo cognitivo:
- Recall: recordar un concepto o término.
- Interpret: explicar un resultado, gráfico, log o fragmento.
- Apply: usar el conocimiento en un caso.
- Debug: identificar el origen de un fallo.
- Analyze: separar hipótesis, restricciones y efectos.
- Evaluate: comparar opciones y justificar el trade-off.
- Create/Transfer: producir una solución nueva o reutilizar el concepto en otro contexto.

El banco debe detectar redundancia semántica y preguntas que tienen la respuesta correcta obvia por longitud, gramática o pistas. Las claves deben ser únicas, justificadas y revisadas por persona independiente.

### 5.4 Práctica técnica con feedback de calidad

El feedback de una respuesta incorrecta no debe limitarse a mostrar la opción correcta. Debe explicar:
- qué suposición llevó al error;
- qué concepto lo corrige;
- cómo reconocerlo la próxima vez;
- un contraejemplo;
- una siguiente actividad breve para reparar la brecha.

La explicación correcta también debe enseñar por qué las alternativas son menos adecuadas, cuando eso ayude al objetivo.

### 5.5 Proyectos como entregables verificables

Un proyecto de aprendizaje debe especificar:
- problema y contexto;
- restricciones;
- entregables;
- archivos iniciales y estructura;
- tests de aceptación;
- rúbrica;
- pistas graduadas;
- errores comunes;
- versión del runtime;
- criterio de verificación;
- artefacto exportable;
- fuente de la tecnología usada.

La progresión no debe llamarse “verificada” si el servidor no ha ejecutado validaciones confiables. La señal enviada desde el navegador no puede convertirse en evidencia autoritativa.

---

## 6. Motor adaptativo y Skill Graph 2.0

### 6.1 Grafo de habilidades

Representar el catálogo como un grafo de:
- skills;
- prerrequisitos;
- habilidades relacionadas;
- aplicaciones en proyectos;
- conceptos que se usan en varios tracks;
- objetivos de certificación;
- fuentes y versiones.

Cada nodo debería mostrar qué significa dominarlo y qué evidencia lo sostiene. El camino visual no debe ser solo un mapa de nodos atractivos: debe explicar dependencias, por qué está bloqueado un nodo y qué acción lo desbloquea.

### 6.2 El motor debe explicar cada recomendación

Una recomendación combina, de forma versionada y medible:
- incertidumbre del dominio estimado por BKT;
- fecha y urgencia de revisión FSRS;
- dificultad / calibración Elo;
- prerequisitos pendientes;
- objetivo y ruta elegidos por el alumno;
- errores recientes;
- proyecto abierto;
- presupuesto de tiempo y energía declarado;
- modalidad preferida;
- diversidad de actividad para evitar monotonía.

La recomendación debe incluir una razón legible, por ejemplo: “Te proponemos revisar IAM porque fallaste dos escenarios distintos y es requisito de la habilidad de redes que elegiste”.

No cambiar fórmulas, parámetros, pesos o certificaciones del motor sin un experimento, calibración, revisión y versión explícita. No usar la señal de una única pregunta para declarar dominio.

### 6.3 Misiones adaptativas

La lógica actual de misiones diarias estáticas debe sustituirse por un planificador que seleccione una misión principal y, como máximo, una o dos alternativas relevantes.

La misión se arma con:
- motivo;
- objetivo;
- duración aproximada;
- dificultad;
- skill;
- tipo de actividad;
- criterio de éxito;
- recompensa no destructiva;
- origen de la recomendación;
- alternativa equivalente.

La persona debe poder elegir una misión distinta sin que el motor castigue el desvío.

### 6.4 Señales que no deben dominar el motor

No premiar ni optimizar solo:
- cantidad de preguntas;
- velocidad;
- días consecutivos;
- tiempo en pantalla;
- clics;
- visitas a la app;
- gasto de créditos;
- aciertos repetidos sobre preguntas memorizadas.

Una señal de actividad no es una señal de aprendizaje. Para declarar progreso se requiere evidencia apropiada al objetivo de la skill.

---

## 7. Gamificación 3.0 — Whetzy Atlas: expediciones que construyen competencia

La gamificación puede ser una ventaja distintiva si transforma el aprendizaje técnico en una aventura con entregables reales. Propuesta creativa: **Whetzy Atlas**, un mapa de territorios tecnológicos que evoluciona con el conocimiento demostrado.

### 7.1 Los territorios

| Territorio | Identidad narrativa | Ejemplos de misiones |
|---|---|---|
| Code Foundry | Taller de ingeniería | Bug archaeology, refactor, test repair, API builder |
| Cloud Frontier | Infraestructura y operaciones | Cloud Rescue, IAM audit, cost detective, recovery drill |
| Data Observatory | Datos y análisis | SQL Detective, data quality incident, dashboard investigation |
| Security Operations | Seguridad y respuesta | Cyber Incident Room, threat hunt, secure-by-design review |
| AI Nexus | IA y sistemas inteligentes | Prompt evaluation, RAG failure hunt, model testing, bias review |
| Quality Forge | Testing y fiabilidad | Regression hunter, test design, failure triage, release readiness |

El mapa no es un simple tema visual. Cada territorio representa una familia de competencias y muestra el nivel de dominio, skills próximas y proyectos que dejan evidencia.

### 7.2 Tipos de expedición

1. **Skill Echo:** repaso espaciado de un concepto que está perdiendo disponibilidad de recuerdo.
2. **Bug Archaeology:** investigar un fallo desde síntomas, logs, hipótesis y pruebas.
3. **Production Incident:** diagnosticar una avería simulada con tiempo flexible; evaluar razonamiento y priorización, no rapidez.
4. **Architecture Decision:** elegir entre opciones reales con restricciones de coste, seguridad, latencia y mantenimiento.
5. **Build Quest:** construir un artefacto progresivo y probarlo.
6. **Explain the System:** enseñar el concepto con palabras propias o un diagrama.
7. **Transfer Rift:** aplicar una habilidad conocida en otro dominio.
8. **Source Detective:** comprobar una afirmación técnica contra fuentes primarias.
9. **Pair Expedition:** resolver por turnos una misión asíncrona con un compañero.
10. **Boss Mission:** proyecto integrador de varias skills, con rúbrica y revisión.
11. **Recovery Mission:** volver tras una pausa con un objetivo pequeño, sin ponerse al día de golpe.
12. **Certification Route:** completar evidencias alineadas con una versión concreta de un blueprint público.

### 7.3 Ciclo de una expedición

- Briefing narrativo de 20–40 segundos, con contexto profesional.
- Elección del objetivo y del tiempo disponible.
- Reto que requiere entender, no solo elegir.
- Ayudas graduadas: pista conceptual, pista técnica y ejemplo parcial.
- Feedback después de cada decisión importante.
- Artefacto, explicación o evidencia final.
- Reflexión: “qué aprendiste”, “qué repetirías” y “qué harías diferente”.
- Recompensa visual y de progreso ligada a evidencia real.
- Recomendación del siguiente paso, con explicación.

La narrativa se adapta al nivel y evita que una persona principiante quede bloqueada por una misión “épica” demasiado difícil.

### 7.4 Jefes cooperativos: Raid de ingeniería

Equipos opcionales de 3–5 personas reciben un incidente, arquitectura o proyecto. Cada integrante tiene una responsabilidad complementaria: diagnóstico, seguridad, datos, implementación o QA. La misión puede completarse de forma asíncrona para no exigir que todos estén conectados a la vez.

La rúbrica valora:
- calidad del razonamiento;
- integración entre entregables;
- pruebas;
- comunicación;
- revisión de riesgos;
- contribución individual demostrable.

No se premia al que escribe más mensajes ni se penaliza al que necesita más tiempo. Moderación, denuncias, bloqueo, salida del equipo y privacidad deben existir antes de abrir cooperación pública.

### 7.5 Sistema de gremios, no de presión social

Los gremios permiten compartir progreso, proyectos y retos. Deben ser:
- opt-in;
- privados por defecto;
- sin contacto obligatorio;
- con perfiles y artefactos compartibles por separado;
- con controles para ocultarse, abandonar, bloquear y denunciar;
- sin ranking público obligatorio.

### 7.6 Recompensas

Separar claramente:
- **XP:** historial de actividad/progreso gamificado; no equivale a competencia.
- **Mastery:** estimación de dominio basada en evidencia.
- **Skill proof:** evidencia verificable asociada a una skill.
- **Credits:** saldo gastable con reglas y caducidad explícitas.
- **Cosmetics:** personalización visual, sin ventaja académica.
- **Achievements:** hitos permanentes con criterio visible.

Recompensas creativas:
- constelaciones de skills que se iluminan al dominar prerrequisitos;
- insignias de especialidad con evidencia;
- efectos cosméticos de territorios;
- salas/talleres desbloqueados por proyectos verificados;
- “debugging streak” por volver a corregir errores, no por entrar todos los días;
- colecciones de patrones de arquitectura;
- portfolio cards que muestran el artefacto final y la rúbrica superada;
- títulos descriptivos basados en competencias demostradas.

No se crearán loot boxes, azar pagado, pay-to-win, ventajas de certificación por compra ni recompensas que incentiven responder sin pensar.

### 7.7 No destrucción: reglas innegociables

- Nunca reducir maestría por una pausa o por un mal día.
- Nunca borrar XP histórico, insignias obtenidas, proyectos o evidencias.
- Una racha puede terminar como métrica temporal, pero el récord y la actividad histórica permanecen.
- Las misiones expiradas desaparecen como tarea, no como progreso.
- Un alumno puede pausar temporadas y retos sociales.
- No hay descenso de nivel académico por no participar en ligas.
- No se bloquea contenido educativo por perder una racha.
- No se fuerza una sesión diaria; se recompensa la consistencia sostenible y el regreso.
- Se muestran controles para desactivar animaciones, sonidos, vibración y presión social.
- No se monetiza el miedo a perder progreso.

### 7.8 Ligas rediseñadas

La liga actual, si se conserva, debe tener temporadas voluntarias y un score de progreso saludable. La clasificación debería ponderar mejora demostrada, repasos de calidad, transferencia y proyectos verificados; limitar el dominio de usuarios con más horas; y no traducir ranking en nivel de competencia. La persona puede abandonar sin penalización ni perder evidencia histórica.

---

## 8. Tutor IA: entrenador contextual y verificable

El tutor debe conocer la disciplina que se enseña, no asumir que todo problema es Python.

### 8.1 Contexto mínimo

Cada solicitud de tutor puede incluir, solo cuando sea necesario:
- track, skill y objetivo;
- explicación/lección actual y versión;
- tipo de pregunta y respuesta del alumno;
- historial breve de intentos relevantes;
- código/SQL/log pertinente que el usuario haya aportado;
- runtime y resultado de ejecución;
- nivel de ayuda que el alumno eligió;
- fuentes aprobadas del contenido.

No enviar más historial ni datos personales de los necesarios.

### 8.2 Modos de ayuda

- **Pista:** da una pista pequeña sin resolver.
- **Socrático:** pregunta qué hipótesis probaría el alumno.
- **Explícame:** ofrece una explicación paso a paso.
- **Depura conmigo:** analiza código, test, logs y errores.
- **Revisión profesional:** comenta claridad, seguridad, mantenibilidad y alternativas.
- **Preparación de examen:** explica qué competencia evalúa el escenario, no memoriza dumps.
- **Repaso rápido:** síntesis y una comprobación breve.

### 8.3 Escalera de pistas

1. Orientar hacia el concepto.
2. Señalar la parte del problema relevante.
3. Mostrar un ejemplo mínimo análogo.
4. Proponer un paso incompleto.
5. Entregar solución completa solo cuando el objetivo pedagógico y la elección del alumno lo permitan.

Cada respuesta debe indicar si usa fuentes Whetzy, referencias externas o conocimiento general. Si la fuente no basta, reconocerlo. No inventar RFC, documentación de cloud, APIs, comandos ni referencias.

### 8.4 Guardas del tutor

- Contextualización por Python, SQL, JavaScript, networking, cloud, seguridad, testing, IA y demás disciplinas del catálogo.
- Ejemplos compatibles con el runtime actual y con la versión del lenguaje.
- Protección contra prompt injection en texto de fuentes, código y documentos del alumno.
- Separar instrucciones del sistema de datos proporcionados por el estudiante.
- No revelar prompts, claves, datos de otros usuarios ni contexto administrativo.
- No afirmar que ha ejecutado código si solo lo ha leído.
- No certificar la corrección de un programa sin tests y entorno apropiados.
- Controles de coste, cuota y abuso sin convertir límites ocultos en una promesa comercial engañosa.
- Métricas de utilidad: resolución tras una pista, comprensión posterior, repetición de error, calidad de cita y feedback reportado.

---

## 9. Playground e IDE browser-first

El playground actual ofrece una base real de editor y runtimes, pero debe evolucionar gradualmente. No se le debe llamar IDE completo hasta que tenga capacidades de proyecto y flujo de trabajo suficientes.

### 9.1 Experiencia objetivo

- Workspace por proyecto con árbol de archivos y pestañas.
- Archivos de entrada, salida, datasets y fixtures.
- Editor Monaco con diagnóstico contextual donde el runtime lo permita.
- Panel de salida, errores, resultados y trazas.
- Tests visibles y explicación de cada test fallido.
- Reset reproducible y guardado/versionado del trabajo.
- Importación/exportación de ZIP o formato portable, con validación.
- Ejemplos iniciales y plantillas por lenguaje.
- Historial de ejecuciones y diferencias entre intentos.
- Visualizador paso a paso para estructuras, variables, consultas o algoritmos cuando sea viable.
- Guía de depuración: hipótesis, breakpoint conceptual, inspección, test y corrección.
- Interfaz móvil adaptada; en pantallas pequeñas, no forzar un editor de escritorio comprimido.

### 9.2 Capacidades por fases

| Nivel | Entrega | No prometer |
|---|---|---|
| 1 | Multiarchivo, guardado, reset, consola, tests y exportación | Depurador nativo completo en todos los lenguajes |
| 2 | Visualización de ejecución, datasets, historial y comparación | Terminal de sistema operativo real |
| 3 | Flujos guiados de debugging, test runner mejorado y linting disponible | Acceso arbitrario a paquetes o red |
| 4 | Plantillas de proyectos completos, portfolio y evaluación verificable | IDE remoto con acceso a servicios internos |

Un “terminal” educativo puede ser una consola controlada del entorno WASM. No debe simular un shell real si no ejecuta comandos de sistema operativo.

### 9.3 Aislamiento y amenaza

Web Workers no son una frontera de seguridad completa. Un Worker puede realizar peticiones de red según el origen, consumir CPU y abusar de APIs disponibles. Pyodide y los puentes JavaScript requieren revisión de capacidades, no listas de módulos bloqueados como única defensa.

Diseño a investigar e implementar:
- origen separado para código no confiable;
- iframe sandbox con origen opaco cuando sea compatible;
- CSP estricta y allowlist de conexiones del entorno;
- ningún token, cookie de sesión ni secreto disponible en runtime;
- comunicación estructurada y validada entre app y sandbox;
- código del usuario nunca se convierte en HTML confiable de la app;
- terminación de workers y límites de ejecución;
- límites de tamaño de input/output y protección ante bucles o memoria excesiva;
- bloqueo de navegación, popups, acceso a archivos y puentes nativos;
- prueba adversaria de red, CORS, exfiltración, same-origin, IndexedDB, Service Workers, WebSocket, importScripts, WASM y comunicación entre frames;
- telemetría que no recoja código sensible sin base y consentimiento adecuados.

Los límites de CPU/memoria en navegador varían por motor y dispositivo. Donde no exista un límite duro, se debe documentar como límite blando, terminar procesos y no venderlo como aislamiento perfecto. No se afirmará “sandbox seguro” hasta disponer de threat model, revisión especializada y evidencia de pruebas adversarias.

---

## 10. Proyectos, readiness, certificados y portfolio

### 10.1 Progreso verificado

Separar estados visibles:
- explorado;
- ejecutado localmente en navegador;
- validado por tests del entorno;
- revisado por mentor/persona;
- evidencia publicada por el alumno.

Un booleano del cliente nunca da una certificación ni una prueba de dominio. SQL puede tener pruebas de servidor; Python/JavaScript requieren una estrategia de validación compatible con la restricción browser-first antes de elevar sus resultados a evidencia autoritativa. Hasta entonces, se conserva la etiqueta no verificada en todas las superficies.

### 10.2 Readiness serio

Cada informe debe incluir:
- blueprint y versión;
- fecha de captura;
- dominio y skill incluidos;
- muestra observada y habilidades sin muestrear;
- método de estimación;
- incertidumbre;
- fortalezas;
- brechas;
- fecha sugerida de próxima revisión;
- aclaración de que no garantiza el resultado oficial.

No fabricar escalas de aprobado, porcentajes oficiales, preguntas reales ni endorsements de proveedores.

### 10.3 Certificados

- Identificador estable, versión y estado.
- Fecha de emisión y revocación si aplica.
- Criterio, blueprint, banco y método.
- Integridad criptográfica o mecanismo de verificación adecuado.
- Página pública que no confunda error de red con código inválido.
- No publicar datos personales innecesarios.
- Diferenciar certificado Whetzy, completion certificate y certificación oficial de proveedor.

### 10.4 Portfolio con evidencia

Cada artefacto compartible debe mostrar:
- descripción del problema;
- rol y contribución;
- skills utilizadas;
- código o demo que el alumno autorizó compartir;
- resultados de tests;
- rúbrica;
- fecha y versión;
- verificación real, si existe;
- controles de privacidad y revocación.

El alumno elige qué publicar. Racha, username, progreso, actividad, nombre legal y datos de cuenta no se exponen por defecto.

---

## 11. Diseño visual de clase mundial

La identidad neón debe ser un lenguaje visual, no una colección de estilos similares.

### 11.1 Cuatro zonas con una misma identidad

1. **Learn:** Hoy, Rutas, Lecciones, Quiz, Readiness y exámenes. Lectura, foco, jerarquía y progreso.
2. **Build:** Playground y Proyectos. Espacio de trabajo, paneles, código, ejecución y resultados.
3. **Explore:** Catálogo, territorios, expediciones y portfolio. Descubrimiento visual sin saturación.
4. **Operate:** Admin, Instructor, Billing y Status. Datos operativos, permisos, tablas, filtros, trazabilidad.

Deben compartir tokens, tipografía, iconografía, componentes, feedback y accesibilidad, pero no la misma plantilla de layout.

### 11.2 Reglas visuales

- Una jerarquía clara: título, objetivo, acción primaria, contenido, evidencia y acciones secundarias.
- Un lenguaje consistente para cards, chips, tabs, tablas, inputs, modales y estados.
- Densidad ajustada a la tarea: menos paneles y números durante el aprendizaje; más filtros y datos en Admin.
- Espaciado, radios, elevación y contraste sistemáticos; evitar bordes duros innecesarios.
- Cubos y objetos 3D como señales de territorio o logro, no como relleno en cada tarjeta.
- Animación funcional: comunica transición, progreso o resultado; siempre con opción reduced motion.
- Loading, empty, error, offline, disabled, permission denied y stale data diseñados como estados reales.
- Un CTA primario por contexto.
- Evitar que el texto secundario se vuelva ilegible por tamaños diminutos o brillo excesivo.
- No depender solo del color para indicar estado.
- La vista de escritorio debe ser diseñada, no simplemente estirar la pantalla móvil.
- La vista móvil debe preservar lectura y acción; no reducir un dashboard de escritorio a miniaturas.

### 11.3 Auditoría de fidelidad de las 38 entradas

La matriz de la sección 12 del informe de auditoría contiene los hallazgos estáticos por página. La aceptación visual requiere capturas reales y revisión en:
- móvil 390 × 844;
- escritorio de referencia;
- tema oscuro y tema claro;
- español e inglés;
- zoom de navegador 200 %;
- teclado;
- lector de pantalla;
- reduced motion;
- red lenta y estado sin datos.

No se interpretan los 7 archivos sin CSS de nombre coincidente como siete defectos automáticos. La revisión debe inspeccionar estilos heredados, componentes compartidos y el árbol realmente renderizado.

### 11.4 Lo que no haría

- No convertir todas las pantallas en ventanas flotantes.
- No usar 3D en cada contenedor.
- No llenar la Home con estadísticas que no cambian la siguiente acción.
- No usar badges de colores intensos para cada dato.
- No añadir animaciones que ralenticen el primer uso.
- No forzar el tema oscuro para parecer “más tecnológico”.
- No imitar una maqueta si sus cifras, claims o interacciones son falsas.

---

## 12. Matriz de revisión de las 38 pantallas/entradas

Esta tabla complementa el análisis técnico detallado de la auditoría. Cada fila es una revisión de producto desde el punto de vista del usuario; la aceptación final requiere render y comportamiento, no solo leer el archivo.

| Pantalla / archivo principal | Pregunta que se hace el usuario | Mejora prioritaria |
|---|---|---|
| Admin — AdminScreen / CommandCenter | ¿Puedo confiar en cada cifra y ejecutar una acción sin equivocarme? | Fuente, hora de actualización, filtros, permisos, confirmaciones, action log completo con actor/resultado/request ID y pruebas backend por rol. |
| Auth — AuthScreen | ¿Por qué necesito estos datos y qué proveedor recibe información? | Flujo simple, recuperación clara, errores neutros, OAuth y privacidad coherentes, consentimiento comercial separado y paridad ES/EN. |
| Certificate — CertificateScreen | ¿Este certificado existe y qué demuestra? | Diferenciar código inválido de fallo de verificación; mostrar método, versión, fecha, estado y límites; no insinuar certificación oficial. |
| Checkout — CheckoutScreen | ¿Cuánto pagaré, cuándo renueva y qué obtengo? | Precio único del registro comercial, impuestos/periodicidad, fecha de renovación, cancelación, consentimiento digital y confirmación durable. |
| Delete Account — DeleteAccountScreen | ¿Qué se borrará y cuándo? | Resumen previo, exportación, fecha exacta de purga, estado, excepciones legales y recuperación; probar todos los estados. |
| Duel — DuelScreen | ¿Se guardó mi respuesta y puedo jugar sin presión? | No avanzar sin ACK del servidor; retry idempotente; desconexión recuperable; retos de aprendizaje y no de velocidad. |
| Evidence — EvidenceScreen | ¿Son actuales esas cifras y qué significan? | Snapshot generado, commit y fecha, fórmula, alcance y licencia exacta de código/contenido/terceros. |
| Forgot Password — ForgotPasswordPage | ¿Puedo recuperar acceso sin revelar si una cuenta existe? | Mensaje neutro, cooldown, estados de token, reenvío accesible y prevención de enumeración. |
| Home / Hoy — HomeScreen | ¿Qué debería hacer hoy y por qué? | Una acción principal personalizada, razón visible, duración realista, alternativa de menos tiempo y estado honesto cuando faltan datos. |
| Instructor — InstructorScreen | ¿Puedo publicar, vender y cobrar de verdad? | Distinguir acceso al panel, curso publicado, venta, saldo y payout operativo; habilitar solo con contrato, moderación y rails listos. |
| Landing — LandingScreen | ¿Qué aprenderé y puedo comprobar que Whetzy enseña bien? | Demo de clase, proyecto, tutor y readiness reales; explicación de Free/Pro Max; claims y métricas exclusivamente probados. |
| League — LeagueScreen | ¿La liga reconoce aprendizaje o solo horas disponibles? | Temporadas opt-in, descanso, score por mejora y dominio, sin pérdida académica ni ranking por spam. |
| Legal — LegalScreen | ¿Quién opera el servicio y qué derechos tengo? | Coherencia entre términos, privacy, checkout, confirmación y procesadores; revisión jurídica profesional ES/EN. |
| Lesson — LessonScreen | ¿Estoy aprendiendo algo o solo pasando tarjetas? | Objetivos, modelos mentales, ejemplos resueltos, errores frecuentes, checkpoints, práctica guiada, transferencia y fuentes. |
| Marketplace / Catálogo — MarketplaceScreen | ¿Qué ruta elegiré y qué voy a saber hacer? | Renombrar si solo es catálogo; mostrar syllabus, prerequisitos, duración medida, proyectos, nivel, calidad y versión. |
| Mastery Report — MasteryReportScreen | ¿Qué datos estoy haciendo públicos y siguen vigentes? | Preview, consentimiento, campos seleccionables, snapshot fechado, expiración/revocación y errores de verificación honestos. |
| Mock Exam — MockExamScreen | ¿Es un simulacro, un examen final o una certificación? | Diferenciar modalidades, indicar banco real/reservado, blueprint, duración, versión, cobertura y disponibilidad real. |
| Onboarding — OnboardingScreen | ¿Whetzy entiende qué quiero conseguir? | Preguntas mínimas editables; objetivo, tiempo y experiencia; plan resultante explícito y placement optativo con incertidumbre. |
| Placement — PlacementScreen | ¿Qué demuestra el diagnóstico y qué no sabe todavía? | Explicar evidencia, intervalo de incertidumbre, skills no muestreadas y saltos recomendados sin borrar progreso. |
| Playground — PlaygroundScreen | ¿Puedo construir, ejecutar, depurar y guardar algo útil? | Workspace multiarchivo, tests, salida persistente explicada, debugging guiado, datasets, exportación y aislamiento reforzado. |
| Practice — PracticeScreen | ¿Qué tipo de práctica necesito y cuánto durará? | Planificador por intención/tiempo; MCQ + debugging + escenarios + lab + proyecto; explicar la selección adaptativa. |
| Profile — ProfileScreen | ¿Mis ajustes reflejan realmente lo que está guardado? | Hidratar preferencias desde servidor, guardar con ACK/error y revertir fallos; organizar privacidad, accesibilidad, aprendizaje y facturación. |
| Project — ProjectScreen | ¿He demostrado que funciona o solo marqué un botón? | Validación autoritativa, estado verified/unverified siempre visible, rúbrica, artefactos, pruebas y evidencia portable. |
| Public Profile — PublicProfileScreen | ¿Qué ve exactamente otra persona? | Preview, opt-in granular, privacidad por campo, revocación y ausencia de datos sensibles por defecto. |
| Quiz — QuizScreen | ¿Por qué esta pregunta, por qué fallé y qué aprendí? | Reducir monolito, renderer por formato, feedback pedagógico, citas, recuperación de estado y variedad cognitiva. |
| Readiness — ReadinessScreen | ¿Estoy preparado y qué tan segura es esa conclusión? | Cobertura y muestra por dominio, uncertainty, fecha/blueprint, huecos no evaluados y siguiente paso. |
| Reset Password — ResetPasswordPage | ¿Mi enlace funciona y qué pasa con mis sesiones? | Estado de token expirado/usado, política de contraseña, confirmación y cierre de sesiones cuando corresponda. |
| Stats — StatsScreen | ¿Estoy aprendiendo mejor o solo haciendo más actividad? | Tendencia por skill, recuerdo, transferencia, dificultad, proyectos verificados y sesiones; no usar tiempo en pantalla como proxy. |
| Status — StatusPage | ¿Qué parte del servicio está operativa? | Nombrar el scope real del probe; componentes adicionales solo con checks verdaderos y fecha; nunca decir “todo bien” por un SELECT 1. |
| Track Exam — TrackExamScreen | ¿Qué competencias cubre el examen final y cómo se aprueba? | Blueprint, criterio, versión, tiempo, cobertura y protección contra memorizar el banco; no reducir dominio previo por un intento. |
| Tracks — TracksScreen | ¿Qué ruta encaja con mi objetivo y qué incluye? | Ficha comparable, mapa explicable, skill/prerrequisitos, lecciones, labs, proyectos, glosario y estado de calidad. |
| UI Kit — UiKitScreen | ¿Esta herramienta es solo interna? | Restringir a desarrollo/QA; accesibilidad, componentes reales y ningún acceso accidental desde producción. |
| Verify Email — VerifyEmailPage | ¿Qué hago si el enlace expiró o ya fue usado? | Estados explícitos, reenvío seguro, cooldown y continuidad al idioma correcto sin exponer tokens. |
| Wallet — WalletScreen | ¿Qué saldo tengo, de dónde viene y cuándo vence? | Separar XP/credits, origen, vencimiento, FIFO, recibos y reglas; nunca vincular créditos con dominio. |
| Blog — BlogPage | ¿Puedo confiar en el artículo y en sus enlaces? | Parser seguro, enlaces permitidos, fuentes, fecha de revisión, lectura accesible y tests sobre el corpus completo. |
| Career — CareerPage | ¿Esta oferta está disponible de verdad? | Mantener noindex/no disponible hasta que haya programa real, oferta clara y soporte; no presentar roadmap como producto. |
| Enterprise — EnterprisePage | ¿Existe un servicio empresarial listo para contratar? | No anunciar features, contratos, SSO, dashboards o soporte inexistentes; activar al tener producto y obligaciones operativas. |
| Blog Markdown — blogMarkdown | ¿Un enlace o formato puede comprometer la página? | Allowlist de protocolos, HTML deshabilitado/sanitizado, corpus probado, headings accesibles y contenido editorial confiable. |

### 12.1 Flujos transversales

- Home, Practice, Tracks y Catálogo deben consumir las mismas definiciones de ruta, idioma, progreso y estado de publicación.
- Quiz, Duel, Placement, Track Exam y Project no deben tener reglas divergentes sobre cuándo se registra una respuesta o se avanza.
- Mock Exam, Readiness y Track Exam deben distinguir objetivos y métodos.
- Profile, Wallet y Checkout deben compartir la misma verdad de plan, precio, entitlements, saldo y renovación.
- Certificate y Mastery Report deben compartir el patrón de verificación robusto.
- Auth, Verify Email, Forgot Password y Reset Password deben compartir idioma, seguridad, estados y accesibilidad.
- Admin e Instructor deben respetar permisos del backend y no exponer una capacidad por el mero hecho de renderizar una pestaña.

---

## 13. Negocio, planes, billing y economía

### 13.1 Fuente única de verdad

Definir un registro canónico para:
- plan comercial;
- identificador interno;
- precio y moneda;
- periodicidad;
- canal web/iOS/Android;
- entitlements;
- límites;
- periodo de prueba;
- renovación;
- estado de cancelación;
- impuestos donde corresponda;
- provider price/product IDs;
- feature flags;
- fecha de vigencia y versión.

Frontend, backend, Paddle, RevenueCat y cualquier rail heredado deben derivar de esa matriz. No mantener precios y beneficios duplicados en constantes incompatibles.

### 13.2 Derechos del producto

- Free: el motor completo y el núcleo académico.
- Pro Max: tutor ilimitado, con controles de coste transparentes internamente.
- No activar cuotas ocultas que contradigan la promesa comercial.
- No mostrar botón de compra para función que el servidor no puede conceder.
- No confundir “código preparado” con “proveedor conectado”, ni “sandbox” con “cobro real”.

### 13.3 Billing robusto

- Webhook idempotente, autenticado y tolerante a eventos duplicados y fuera de orden.
- Máquina de estados de suscripción y reconciliación contra el proveedor.
- Registro append-only de eventos de cobro.
- Cancelación, reactivación, refund, chargeback y fallo de pago definidos.
- Entitlements actualizados en backend antes de dar acceso.
- Reintentos y conciliación que puedan recuperarse tras interrupciones.
- Desacoplar estado de pago de estado del usuario.
- Mensaje claro ante retraso del webhook.
- Pruebas de precios, moneda, periodo, upgrade, downgrade, cancelación y restauración en cada canal.

### 13.4 Créditos y economía

- XP nunca se gasta.
- Mastery nunca caduca.
- Créditos promocionales y créditos de aprendizaje son unidades contables distintas.
- Mostrar vencimiento y lotes antes de consumir.
- Mantener ledger contable de movimientos, idempotencia y origen.
- Ninguna compra otorga mastery, ranking académico o ventaja en examen.
- Revisar la expiración de learning credits y explicar sus condiciones sin letra pequeña.
- Los referidos no deben pagar por eventos fácilmente falsificables ni permitir auto-referidos/abuso.

### 13.5 Marketplace e instructores

Marketplace de rutas no debe llamarse mercado de cursos hasta que exista mercado real. Para abrir el marketplace de instructores se necesitan:
- verificación del instructor;
- contrato y derechos;
- estándares de contenido;
- syllabus y outcomes;
- revisión técnica/pedagógica;
- moderación y retirada;
- soporte y disputas;
- pagos, impuestos y facturación;
- comisiones y payout reconciliados;
- analítica transparente;
- protección frente a reseñas falsas y fraude.

---

## 14. Seguridad, privacidad y fiabilidad técnica

### 14.1 Integridad de los eventos

- Una respuesta solo se confirma cuando el servidor emite ACK.
- Mutaciones con idempotency key.
- Reintentos sin doble recompensa ni doble cargo.
- Estados temporales guardados y recuperables.
- Distinguir estado local, pendiente, confirmado y fallido.
- Registro de auditoría para acciones sensibles.
- No tomar flags del cliente como verdad para dominio, pago, certificado, rewards o proyectos verificados.

### 14.2 API y backend

- Autorización server-side para cada endpoint, no solo ocultar UI.
- Validación de schema en entrada/salida.
- Rate limit por usuario, IP y tipo de operación, con protección frente a abuso distribuido.
- CORS, CSRF, cookies, OAuth redirect y session rotation revisados.
- Timeouts, cancelación, tamaño máximo de payload y límites de concurrencia.
- SQL parametrizado y consultas con índices medidos.
- Evitar N+1, consultas duplicadas y cargas sin paginación.
- Contratos versionados entre frontend/backend.
- Respuestas de error normalizadas sin revelar información sensible.
- Gestión consistente de feature flags y fail-closed en operaciones de confianza.

### 14.3 Workers y jobs

- Catálogo de jobs con owner, frecuencia, lock, idempotencia y política de reintento.
- Recuperación después de reinicio/interrupción.
- Dead-letter o estado terminal observable.
- Reconciliación de cuotas y reservas.
- Evitar dos workers ejecutando la misma tarea de forma concurrente.
- Alertas sobre backlog, edad de la tarea, fallo repetido y lock huérfano.
- Runbook con acciones seguras y rollback.
- Los jobs “implementados” deben tener ruta de ejecución y pruebas de integración.

### 14.4 Base de datos y migraciones

- Migraciones secuenciales, revisadas y reversibles cuando sea razonable.
- Fresh install, upgrade, downgrade y re-upgrade probados.
- Mapa de callers antes de modificar contratos.
- Índices y constraints como garantía real, no solo validación en Python.
- Evitar crear tablas automáticamente en startup.
- Backups, PITR cuando el proveedor lo soporte y restore probado.
- Borrado/anonimización compatible con retención legal y consistencia referencial.
- No borrar tracks/skills que tengan progreso sin mapa de migración.

### 14.5 Observabilidad

- Logs estructurados y correlación con request ID.
- Métricas de latencia, tasa de errores, saturación, colas, coste IA y éxito de pagos.
- Trazas donde aporten valor y respetando minimización de datos.
- Alertas basadas en umbral útil, no cada excepción.
- SLO por servicio y runbook de incidente.
- Status público solo muestra componentes realmente comprobados; health readiness y liveness no se confunden.
- Registro interno de cambio de feature flag y estado de proveedores.

### 14.6 Supply chain y dependencias

- Inventario/SBOM de paquetes, licencias y versiones.
- Actualizaciones automatizadas con revisión.
- Escaneo de vulnerabilidades y secretos.
- Pinning y lockfiles coherentes.
- Revisión de paquetes abandonados y dependencias transitivas.
- Firmas/procedencia de artefactos cuando sea viable.
- No incorporar dependencia grande solo para ahorrar una pequeña cantidad de código.

---

## 15. Legal, privacidad, propiedad intelectual y confianza

Esta sección es un plan de preparación, no una opinión jurídica ni una declaración de cumplimiento.

### 15.1 RGPD / privacidad

Crear matriz proveedor–dato–finalidad–rol–base jurídica–país–retención–DPA–transferencia–medida técnica. Incluir:
- titular y datos de contacto;
- finalidades y base jurídica;
- categorías de datos;
- destinatarios y proveedores OAuth (Google, GitHub, Apple cuando se usen);
- transferencias internacionales y garantías;
- retención por dato;
- derechos, canal de solicitud y plazos;
- cookies/analytics y consentimiento aplicable;
- datos enviados a modelos IA;
- eliminación, exportación, anonimización y backups;
- tratamiento de menores y edad objetivo, si aplica;
- notificación/gestión de incidentes.

No listar un proveedor como processor sin analizar su rol real; ciertos proveedores pueden actuar como controllers independientes para algunas operaciones.

### 15.2 AI Act

A 2026-11-29, la Comisión indica que la mayor parte del AI Act aplica desde 2026-08-02; las obligaciones de sistemas de alto riesgo de Annex III tienen fecha de aplicación revisada a 2027-12-02 tras los cambios del Digital Omnibus. El uso educativo debe analizarse por finalidad prevista. Un sistema que evalúa resultados de aprendizaje o determina el nivel educativo adecuado puede necesitar análisis de alto riesgo; un tutor explicativo no se clasifica automáticamente como tal por llamarse IA.

Acciones:
- documentar intended purpose y usos prohibidos;
- clasificar funciones individualmente (tutor, placement, readiness, proctoring si llegara a existir);
- transparencia al interactuar con IA;
- AI literacy de personal;
- supervisión humana cuando corresponda;
- logging y control de versiones;
- gobernanza de datasets;
- evaluar si una función puede influir en acceso, nivel o trayectoria educativa;
- no introducir proctoring o scoring de consecuencias significativas sin análisis legal y técnico.

### 15.3 Accesibilidad

Objetivo de producto: WCAG 2.2 AA como estándar de diseño y pruebas, sin presumir que eso por sí solo resuelve todas las obligaciones legales.

La European Accessibility Act contempla servicios de e-commerce y determinadas categorías de productos y servicios; la Directiva prevé una exención para microempresas que prestan servicios. La aplicabilidad de Whetzy debe confirmarse según entidad, tamaño, servicio, canal, legislación griega de transposición y modelo comercial. No asumir ni la aplicación automática ni la exención automática.

Implementar:
- foco visible y orden de tabulación;
- labels, nombres accesibles y estados;
- contraste;
- zoom y reflow;
- captions/transcripciones;
- uso completo por teclado;
- lector de pantalla;
- reduced motion;
- alternativas a drag/drop y gestos;
- errores comprensibles;
- formularios tolerantes;
- pruebas automatizadas y manuales.

### 15.4 Consumidor y desistimiento digital

La Directiva de derechos de consumidores exige condiciones específicas para la excepción del derecho de desistimiento de contenido digital sin soporte material: consentimiento expreso previo para iniciar durante el periodo, reconocimiento de pérdida del derecho y confirmación del comerciante conforme al artículo correspondiente. La redacción actual de términos y el checkbox deben revisarse como un flujo completo con confirmación durable; no basta con una frase “renuncias al desistimiento”.

Revisar también información precontractual, renovación, cancelación, reembolsos, impuestos, moneda, identidad del comerciante y soporte.

### 15.5 DSA, perfiles y contenido de terceros

Analizar la aplicabilidad según funcionalidades realmente ofrecidas: perfiles públicos, comentarios, comunidad, marketplace de instructores, subida de material y alojamiento de contenido de terceros. Si se abre contenido generado por usuarios, diseñar desde el principio:
- reportar y retirar;
- apelación;
- contacto de soporte;
- reglas comunitarias;
- moderación y trazabilidad;
- privacidad;
- mecanismos antiabuso;
- respuesta a solicitudes legales.

### 15.6 Derechos de autor y marcas

- Separar licencia del código, contenido original y material de terceros.
- No colocar una licencia global que contradiga licencias de artefactos individuales.
- Mantener atribución donde sea necesaria.
- Evitar copiar preguntas de examen, dumps, libros, videos o cursos propietarios.
- Verificar condiciones de uso de documentación oficial, imágenes, datasets y logos.
- Registrar marca/dominio después de búsqueda jurídica/registral; el dominio comprado no demuestra disponibilidad de marca.
- Comprobar uso nominativo de marcas de certificación y disclaimers.
- Mantener inventario de obras generadas por IA y sus restricciones.
- Revisar material de marketing y contenido editorial para no insinuar asociación oficial inexistente.

---

## 16. Internacionalización, soporte, comunidad y crecimiento

### 16.1 ES/EN como producto bilingüe

- Revisión humana de terminología técnica y tono por idioma.
- No traducir literalmente expresiones que pierden significado.
- Glosario de términos canónicos y variantes regionales.
- Tests de truncamiento, wrapping y longitud.
- Emails, legal, billing, soporte, landing y mensajes de error en ambos idiomas.
- Misma profundidad y mismos objetivos en ES/EN.
- Preferencia de idioma persistida y compartida entre web/app.
- No mezclar idioma de UI con idioma del contenido sin permitir elección.

### 16.2 Soporte de producto

Área que todavía merece prioridad explícita:
- Centro de ayuda ES/EN con búsqueda.
- Reporte de error desde pregunta, lección, proyecto y pago.
- Estado del ticket y respuesta.
- FAQ sobre certificados, readiness, créditos, suscripciones y privacidad.
- Historial de incidencias públicas cuando sea necesario.
- Feedback contextual con screenshot opcional y consentimiento.
- Procedimiento de escalado para incidentes de pago, privacidad y seguridad.

### 16.3 SEO y adquisición sin claims vacíos

- Landing por intención y por idioma.
- Páginas de skill con resultados de aprendizaje y fuentes.
- Blog con calendario de revisión técnica.
- Datos estructurados donde correspondan.
- Rendimiento de Core Web Vitals y móvil.
- Demo sin cuenta.
- Casos de uso reales solo con permiso.
- No usar contenido programático de baja calidad para multiplicar URLs.
- Medir conversión sin seguimiento invasivo.

### 16.4 Retención saludable

- Motivo de regreso: tarea útil, no miedo a perder racha.
- Recordatorios elegidos por el usuario y fáciles de pausar.
- Sesiones pequeñas para días ocupados.
- Resumen semanal de progreso real.
- Reentrada después de ausencia sin backlog infinito.
- Recomendación de un objetivo, no feed infinito.
- Encuestas breves después de un momento de valor, no interrumpir una lección.

---

## 17. Analítica, investigación con usuarios y experimentación

### 17.1 North Star

No usar “preguntas contestadas”, “XP” ni “minutos dentro de la app” como North Star.

Propuesta: **número de habilidades con evidencia de dominio retenido y transferencia**, observado en una ventana y segmentado por nivel/track. Esta métrica necesita metodología validada, muestra y límites de interpretación; no se publicará como claim sin calibración.

### 17.2 Métricas complementarias

- Activation: primera clase útil terminada y primera práctica aplicada.
- Time-to-value: tiempo hasta que el usuario entiende y demuestra un concepto.
- Learning gain: diferencia pre/post con ítems equivalentes, no idénticos.
- Retention: recuerdo después de un intervalo, comparado con oportunidad de práctica.
- Transfer: rendimiento al usar la skill en contexto nuevo.
- Project proof: proporción de proyectos con tests verificados.
- Calibration: confianza del motor frente a rendimiento posterior.
- Tutor helpfulness: la pista ayuda sin revelar la respuesta demasiado pronto.
- Content quality: error reportado, fuente válida, vigencia y calidad de explicación.
- Accessibility completion: flujos completados con teclado y tecnologías de asistencia.
- Reliability: disponibilidad, latencia, error rate y recuperación.
- Economics: coste por usuario activo, coste IA por sesión y margen por plan.
- Trust: disputas de pago, certificados no verificables, solicitudes de privacidad y correcciones de contenido.

### 17.3 Experimentación

- Hipótesis registrada antes del experimento.
- Métrica primaria y guardrails.
- Segmento y tamaño muestral apropiados.
- Asignación reproducible.
- Evitar experimentos que retiren funciones educativas esenciales del plan Free.
- Medir efectos adversos: abandono, ansiedad, carga cognitiva, exclusión y desigualdad por tiempo disponible.
- No usar experimentos oscuros ni manipular consentimiento.
- Guardar resultado negativo y decisiones; no seleccionar solo métricas favorables.

### 17.4 Investigación cualitativa

Cohorte piloto de al menos 30 usuarios es un punto de partida del ledger, no una prueba estadística universal. Entrevistar perfiles novatos, intermedios y profesionales. Observar tareas sin explicar la interfaz. Registrar dónde dudan, se pierden, abandonan o no comprenden el feedback. Comparar ES y EN. Medir si completan una tarea real después de aprender.

---

## 18. Lecciones de la competencia y diferenciación

La investigación se basa principalmente en páginas oficiales vigentes consultadas el 2026-11-29. Las características y precios pueden variar por país, plan y fecha.

| Referente | Patrón público observado | Adaptación recomendada para Whetzy |
|---|---|---|
| Boot.dev | Retos de escritura de código, debugging, entrevistas, práctica personalizada, spaced repetition, quests y streaks | Tres tipos de desafío: construir, reparar y razonar; conectar práctica con skills y proyectos |
| DataCamp | Cursos interactivos, proyectos de principio a fin, portfolios y certificaciones orientadas a competencias | Proyecto final que se puede enseñar, portfolio con evidencia y rutas basadas en roles |
| Exercism | Ejercicios CLI/browser, análisis automático y mentoría humana para mejorar soluciones | Combinar tests automatizados, revisión de estilo y mentoría opcional; no limitar feedback a “pasa/no pasa” |
| Brilliant | Problemas interactivos y tutor contextual que guía sin entregar de inmediato la respuesta | Coach que entiende pantalla/problema y usa pistas graduadas y visualizaciones |
| Khan Academy | Dashboard de dominio, misiones y learning queue asociada al trabajo pendiente | Skill Graph claro, cola de siguiente actividad y misiones vinculadas a mastery |
| Duolingo | Friend Quests y funciones sociales configurables/opt-out | Cooperación voluntaria; ninguna mecánica social obligatoria ni castigo por desactivarla |
| LeetCode | Colecciones de problemas y planes de estudio curados | Rutas técnicas con objetivos, niveles, problemas y evidencias; no convertir todo en un ranking |
| CodeCombat | Contextualiza programación como aventura con niveles y progresión | Usar narrativa para dar contexto a proyectos, conservando código y conceptos técnicamente serios |

**Posición recomendada:** Whetzy no debe competir por tener más preguntas ni por gamificación más ruidosa. Debe competir por la calidad de la explicación, la honestidad de readiness, la profundidad de proyectos, la adaptación demostrable y la combinación ES/EN.

---

## 19. Plan masivo de implementación: 12 oleadas

Las oleadas son secuencia estratégica. Los ítems concretos deben asignarse a los IDs reales del ledger y respetar sus dependencias; no se crearán IDs paralelos en este documento.

### Oleada 0 — Reconciliación y verdad

**Objetivo:** una fuente por afirmación y un inventario de lo implementado.

Entregables:
- matriz requisito → pantalla → archivo → endpoint → modelo/migración → test → evidencia;
- estado real por feature: implemented, partial, doc-only, missing, blocked, obsolete;
- registro de claims visibles al usuario y sus fuentes;
- inventario de providers/flags/entitlements;
- inventario de contenido y pasaportes de procedencia;
- mapa de 38 páginas, componentes compartidos y rutas reales;
- historial de contradicciones resueltas.

Aceptación:
- ningún requisito de producto importante sin propietario, estado, dependencia y criterio;
- cada claim público tiene fuente o se elimina;
- los snapshots llevan SHA/fecha;
- no se marca como DONE a partir de documentación solamente.

### Oleada 1 — Integridad y P0 de confianza

**Objetivo:** que la app no registre ni anuncie algo que no ocurrió.

Prioridades:
- progreso Python/JS de proyectos y señal client-side;
- confirmación de respuestas de Duel;
- flags de perfil y preferencias;
- errores públicos Certificate/Mastery Report;
- estados de checkout y webhook;
- idempotencia de eventos y rewards;
- roles y autorización de Admin/Instructor;
- seguridad de sandbox y amenaza de red;
- secretos, CORS, OAuth, CSP y sesiones.

Aceptación:
- operaciones de confianza confirmadas server-side;
- fallos de red recuperables y visibles;
- sin doble cobro/doble recompensa;
- pruebas adversarias de sandbox;
- permisos backend comprobados en todas las rutas críticas.

### Oleada 2 — Educación primero: lecciones profundas

**Objetivo:** corregir la percepción “muchas preguntas, poca enseñanza”.

Prioridades:
- contrato de skill y plantillas de lección;
- auditoría de profundidad por skill mediante `scripts/audit_lesson_depth.py` (solo señales estructurales; no aprobación);
- variedad cognitiva;
- ejemplos y errores frecuentes;
- ejercicios guiados y transfer;
- calidad de preguntas y claves;
- duración medida;
- paridad editorial ES/EN;
- fuentes y vigencia.

Aceptación:
- cada skill publicada cubre su objetivo con explicación y evaluación alineadas;
- ningún banco con preguntas ambiguas o claves sin revisión;
- gates editoriales independientes;
- no promocionar contenido NO-GO.

### Oleada 3 — Sistema visual de punta a punta

**Objetivo:** que Whetzy parezca y se sienta un producto único de calidad premium.

Prioridades:
- inventario y screenshots de 38 páginas;
- comparación con maquetas aprobadas;
- tokens y componentes;
- escritorio adaptativo;
- modo claro/oscuro;
- estados vacíos, errores, loading y offline;
- accesibilidad;
- microinteracciones y motion;
- rendimiento en móvil.

Aceptación:
- ninguna ruta con estilos accidentales;
- capturas aprobadas por viewport, tema e idioma;
- teclado y lector de pantalla cubren flujos centrales;
- sin overflow, contraste defectuoso ni targets pequeños críticos.

### Oleada 4 — Playground, proyectos y portfolio

**Objetivo:** pasar de editor con botón Ejecutar a entorno de práctica útil.

Prioridades:
- multiarchivo;
- tests;
- consola;
- debugging guiado;
- datasets;
- persistencia/exportación;
- aislamiento;
- artefactos verificables;
- portfolio.

Aceptación:
- un proyecto completo puede iniciarse, ejecutarse, depurarse, probarse y exportarse;
- el estado se conserva según el contrato;
- no hay acceso a secretos;
- la evidencia distingue validación de exploración.

### Oleada 5 — Whetzy Atlas y gamificación adaptativa

**Objetivo:** que la motivación conduzca a competencias y nunca destruya progreso.

Prioridades:
- mapa de territorios;
- planner por skill/FSRS/BKT/Elo y objetivo;
- expediciones;
- Recovery Mission;
- Skill Echo;
- Bug Archaeology;
- Boss Missions;
- cosméticos;
- temporadas opt-in;
- cooperación moderada.

Aceptación:
- el motor explica por qué selecciona una misión;
- permite alternativa equivalente;
- conserva mastery e historial;
- no premia spam ni velocidad;
- los retos sociales son opcionales y reversibles.

### Oleada 6 — Tutor contextual

**Objetivo:** un tutor competente en cada materia.

Prioridades:
- contexto por skill y runtime;
- fuentes;
- escalera de pistas;
- modos de ayuda;
- feedback después de error;
- evaluación de utilidad;
- seguridad y coste.

Aceptación:
- ejemplos correctos para el dominio;
- sin requisito universal de Python;
- incertidumbre reconocida;
- respuestas sensibles y no fundamentadas bloqueadas;
- no declarar ejecuciones ficticias.

### Oleada 7 — Negocio y administración

**Objetivo:** cada derecho comercial y operación coincide con lo que el sistema presta.

Prioridades:
- plan registry canónico;
- precios y entitlements;
- billing y webhooks;
- cancel/refund;
- crédito y saldo;
- marketplace e instructor;
- action log;
- dashboard y métricas;
- reportes y soporte.

Aceptación:
- UI y backend concuerdan;
- provider activo por canal claramente definido;
- payout o marketplace no se anuncia hasta ser real;
- conciliación financiera reproducible.

### Oleada 8 — Legal, privacidad e IP

**Objetivo:** documentación, UX y tratamiento real de datos coherentes.

Prioridades:
- proveedor y rol;
- GDPR;
- términos/checkout;
- AI Act;
- EAA/accesibilidad;
- DSA cuando aplique;
- licencia por artefacto;
- marca;
- certificaciones y logos;
- contratos de instructores;
- revisión profesional.

Aceptación:
- bloqueo humano/documental resuelto por profesional donde corresponda;
- matriz de datos completa;
- artefactos de contenido con rights-cleared;
- ninguna afirmación legal automática.

### Oleada 9 — Arquitectura, deuda y operación

**Objetivo:** simplificar, eliminar duplicación y soportar crecimiento sin sobreingeniería.

Prioridades:
- mapas de endpoints y callers;
- componentes grandes y state machines;
- dead code con evidencia;
- migraciones;
- jobs;
- observabilidad;
- performance;
- supply chain;
- backup/restore;
- incident response.

Aceptación:
- cada eliminación tiene prueba de no uso;
- jobs recuperables;
- presupuesto de rendimiento definido;
- restore demostrado;
- errores y degradaciones observables.

### Oleada 10 — Growth y soporte

**Objetivo:** adquirir, ayudar y retener usuarios sin claims ni tácticas oscuras.

Prioridades:
- demo sin cuenta;
- SEO útil;
- soporte ES/EN;
- feedback contextual;
- tutoriales y help center;
- piloto con usuarios;
- análisis de onboarding;
- mensajes de regreso;
- referencias y portfolio.

Aceptación:
- usuarios pueden completar tareas sin ayuda del fundador;
- soporte resuelve casos reales;
- métricas no dependen de actividad superficial;
- claims derivados de resultados observados.

### Oleada 11 — Aceptación integral y release

**Objetivo:** una versión coherente, probada, documentada y aprobada.

Prioridades:
- congelar SHA;
- matriz de pruebas;
- suite completa;
- E2E;
- visual;
- accesibilidad;
- performance;
- security review/pentest;
- migraciones fresh/upgrade/downgrade;
- restauración;
- revisión legal y de contenido;
- beta;
- runbooks;
- aprobación Owner;
- merge/deploy controlados.

Aceptación:
- todo resultado tiene SHA, comando, artefacto y responsable;
- CI ejecuta realmente los steps;
- ningún gate P0/P1 abierto;
- bloqueos humanos resueltos;
- rollback y monitorización listos;
- Owner aprueba cualquier merge y release.

---

## 20. Prioridad y dependencias

Orden sugerido de ejecución, sujeto al ledger:
1. Integridad del progreso, eventos, respuestas y recompensas.
2. Seguridad del sandbox y del backend.
3. Truth layer de negocio y pagos.
4. Fuentes, factualidad y release gates del contenido.
5. Lecciones y tutor.
6. Render y consistencia visual.
7. Playground y proyectos.
8. Gamificación y skill graph.
9. Legal, privacidad y propiedad intelectual.
10. Observabilidad, soporte y crecimiento.
11. Beta y release.

No significa postergar accesibilidad/legalidad al final de forma que el producto quede expuesto; la revisión legal y de accesibilidad debe participar desde el diseño y bloquear las funciones que lo necesiten. Significa que no se lanzan gamificaciones complejas mientras la integridad del progreso está sin resolver.

### 20.1 Reutilización de series e IDs existentes

El plan se debe reconciliar con las series abiertas; no reemplaza ni cierra automáticamente estas líneas:
- 55: base de integridad, operaciones, inteligencia y readiness futura.
- 53/52/34/24: sistema visual y UX.
- 51/49/43/32/31: motor, evidencia, flujo de alumno, calibración, cifras y staging.
- 40/35: experiencia y competencia.
- 37/18/17/14: contenido, catálogo, certs y expansión.
- 28/29: instructor, marketplace y economía.
- 21/22: legal, infraestructura y blindaje.
- 23/26/27: ES/EN y distribución.
- 11: aprendizaje y evidencia con cohorte.

Cada fila se vuelve a leer antes de trabajar porque estados y dependencias cambian. Ninguna serie antigua se toma como prueba de que una funcionalidad esté en el HEAD actual.

### 20.2 Paralelismo sin conflictos

Se pueden preparar carriles independientes de:
- contenido y procedencia;
- diseño visual e inventario de pantallas;
- auditoría de seguridad/arquitectura;
- business registry y documentación;
- tutor y especificación pedagógica.

No se permite que dos sesiones modifiquen los mismos archivos compartidos, migraciones, i18n, ledger, tokens o contracts sin coordinación. Antes de trabajar en paralelo se declara ownership por fichero y revisión del integrador.

---

## 21. Rúbrica de aceptación 10/10

La rúbrica no otorga una nota por el número de funcionalidades. Cada dimensión requiere evidencia.

| Dimensión | Qué significa excelencia | Evidencia de aceptación |
|---|---|---|
| Propuesta de valor | El alumno entiende Whetzy en menos de 3 minutos | Observación de tareas y demo real |
| Enseñanza | Explicación suficiente y aplicación real | Revisión pedagógica y aprendizaje pre/post |
| Contenido | Correcto, vigente, trazable y con derechos | Pasaporte, fact-check y sign-off |
| Personalización | Recomendación útil y explicada | Logs/versiones y validación posterior |
| Evaluación | Mide el objetivo y reconoce incertidumbre | Blueprint, calibración y validez |
| Playground | Permite practicar y depurar de forma útil | Proyectos y tests reproducibles |
| Tutor | Contextual, fundamentado y didáctico | Batería por dominio y evaluación humana |
| Gamificación | Motiva sin presión ni pérdida de progreso | Reglas no destructivas y pruebas de comportamiento |
| Visual | Consistente, atractivo y adaptable | Screenshots aprobadas en todos los estados |
| Accesibilidad | Flujos usables por diferentes capacidades | WCAG audit, teclado y lector de pantalla |
| Negocio | Planes y pagos coherentes | Registro canónico y conciliación |
| Confianza | Progreso, certificados y datos no falsificables | Integridad server-side y auditoría |
| Ingeniería | Cambios mantenibles, recuperables y observables | Suites, migraciones, SLO y restore |
| Privacidad/legal | Datos y derechos transparentes | Matriz y revisión profesional |
| Valor real | Los usuarios comprenden y retienen mejor | Cohorte, entrevistas y métricas |

### 21.1 Escala de madurez por dimensión

- **0 — Ausente:** no existe.
- **1 — Declarado:** solo aparece en documentos o marketing.
- **2 — Parcial:** existe en un flujo o con limitaciones importantes.
- **3 — Implementado:** funciona en el caso previsto.
- **4 — Verificado:** pruebas ejecutadas y evidencia trazable.
- **5 — Validado en uso:** usuarios reales demuestran valor y no hay guardrails adversos.

El total no se calcula hasta definir pesos y método. P0, legal, seguridad o privacidad no se pueden compensar con una gran puntuación visual.

---

## 22. Pruebas y definición de DONE

### 22.1 Matriz técnica

- Unitarias de lógica, cálculo, permisos y parser.
- Integración de API/DB y transacciones.
- Contrato frontend/backend.
- Concurrencia, idempotencia y retry.
- Migración fresh, upgrade, downgrade y re-upgrade.
- Tests de contenido: estructura, fuentes, claves, duplicados, idioma, licencias.
- Tests de runtime: Python, SQL y JS en sus entornos reales.
- E2E de recorridos completos.
- Regresión visual de 38 pantallas.
- Accesibilidad automatizada y manual.
- Performance en dispositivo real y red limitada.
- Security tests de auth, sandbox, API, CORS, sesiones, uploads y datos públicos.
- Backup/restore y recuperación de jobs.
- Cobros de sandbox y reconciliación, nunca pruebas con dinero real sin autorización.

### 22.2 Definición de DONE por bloque

Un bloque solo puede marcarse DONE cuando:
1. requisito y alcance están definidos;
2. callers y dependencias inspeccionados;
3. código está implementado y conectado;
4. pruebas relevantes se ejecutaron en el SHA citado;
5. resultados y logs/artefactos se guardaron;
6. docs y contratos reflejan la realidad;
7. permisos, telemetría y rollback están considerados;
8. review independiente realizada cuando corresponde;
9. sin deuda crítica introducida;
10. Owner aprueba cualquier acción de cuenta, merge, despliegue o decisión irreversible.

Si la prueba no se pudo ejecutar, estado PARCIAL/BLOCKED, no DONE. Si hay una revisión profesional externa pendiente, se marca HUMAN-BLOCKED aunque el código esté listo.

### 22.3 CI y runner

El run 46218283116 terminó con los cuatro jobs sin steps. El primer trabajo operativo no es reintentar a ciegas: es diagnosticar asignación de runner, permisos, disponibilidad, límites y configuración de GitHub Actions con acceso administrativo apropiado. Después se debe probar un workflow mínimo que realmente asigne runner y ejecute un comando inocuo; solo entonces se repite el pipeline completo.

---

## 23. Decisiones humanas y bloqueos que no puede cerrar el código

- Entidad legal y país de establecimiento/operación.
- Responsable del tratamiento y contacto de privacidad.
- Edad objetivo y política para menores.
- Revisión profesional de términos, desistimiento, privacidad, AI Act, EAA y DSA.
- Búsqueda/registro de marca.
- Aprobación de contenido con licencias de terceros.
- Sign-off independiente de track30 y de otros tracks NO-GO.
- Política final de caducidad de créditos.
- Apertura del marketplace de instructores, contratos y payout.
- Activación de proveedores de producción, OAuth, email, pagos y tiendas.
- Permisos para publicar perfiles, portfolio y datos compartibles.
- Participación en temporadas/ligas y configuración de notificaciones.
- Merge, despliegue, migraciones en producción y cambios de cuenta.
- Beta con usuarios reales, consentimiento y tratamiento de feedback.

El software puede preparar expedientes, matrices, borradores y pruebas. No puede fingir una aprobación humana.

---

## 24. Bibliografía y evidencia externa consultada

Las páginas se consultaron el 2026-11-29. Las referencias sirven como benchmark o punto de partida jurídico; hay que volver a comprobarlas cuando se implementen las funciones.

### Producto y aprendizaje

- Boot.dev, práctica de programación, debugging, entrevistas, práctica personalizada y spaced repetition: https://www.boot.dev/practice
- DataCamp, proyectos de análisis de principio a fin: https://www.datacamp.com/projects
- DataCamp, portfolio de proyectos, cursos y certificaciones: https://www.datacamp.com/data-portfolio
- DataCamp, certificaciones basadas en competencias y evaluaciones prácticas: https://www.datacamp.com/certification
- Exercism, 85 lenguajes, análisis automático y mentoría: https://exercism.org/
- Brilliant, tutor Koji e interactivos: https://brilliant.org/help/features/
- Khan Academy, dashboard, mastery learning, misiones y learning queue: https://support.khanacademy.org/hc/en-us/articles/46935588089997-How-do-I-use-the-student-dashboard
- Khan Academy, niveles de dominio por habilidad: https://support.khanacademy.org/hc/en-us/articles/47078681852045-Where-can-i-view-my-skill-progress-in-Khan-Academy-Reimagined
- Duolingo, Friend Quests y controles opt-out: https://blog.duolingo.com/friends-quests/

### Seguridad web

- OWASP HTML5 Security Cheat Sheet, riesgos de Web Workers y sandboxed frames: https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html
- OWASP Content Security Policy Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html
- OWASP Session Management Cheat Sheet, límites de aislamiento de Worker y manejo de secretos: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html

### Regulación y derechos de consumidores

- Comisión Europea, principios de transparencia RGPD e información a interesados: https://commission.europa.eu/law/law-topic/data-protection/information-business-and-organisations/principles-gdpr_en
- AI Act Service Desk, calendario de aplicación actualizado: https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act
- Comisión Europea, marco regulatorio AI Act y modificaciones: https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai
- EUR-Lex, Reglamento (UE) 2024/1689 consolidado: https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng
- Comisión Europea, European Accessibility Act: https://commission.europa.eu/strategy-and-policy/policies/justice-and-fundamental-rights/disability/european-accessibility-act-eaa_en
- EUR-Lex, Directiva (UE) 2019/882: https://eur-lex.europa.eu/eli/dir/2019/882/oj
- EUR-Lex, Directiva 2011/83/UE — derechos del consumidor, contenido digital y desistimiento: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A02011L0083-20260927

---

## 25. Decisión final de producto

Whetzy debe crecer hacia una **escuela técnica bilingüe basada en dominio demostrado**:

- más explicación útil, menos preguntas repetitivas;
- más ejemplos, labs y proyectos, menos progreso cosmético;
- más evidencia y trazabilidad, menos claims;
- más misiones inteligentes, menos presión diaria;
- más accesibilidad y coherencia, menos estilos aislados;
- más rigor comercial y legal, menos módulos “aparentemente listos”;
- más validación real, menos porcentajes aspiracionales.

El orden es deliberado: asegurar integridad y confianza; elevar el contenido y la enseñanza; hacer coherente la experiencia visual; enriquecer laboratorios y gamificación; completar negocio, soporte y cumplimiento; validar con usuarios y pruebas.

**El objetivo 10/10 no se consigue añadiendo diez pantallas o cien badges. Se consigue cuando un usuario entra, entiende qué puede aprender, recibe una buena clase, resuelve un problema real, conserva su progreso, puede confiar en sus evidencias y recomienda Whetzy porque realmente aprendió.**

---

## Addendum 2026-11-29 — Whetzy Cognitive Engine

Se incorpora como arquitectura objetivo el **Whetzy Cognitive Engine (WCE)**, especificado en [WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md](WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md).

WCE amplía la dimensión de aprendizaje y adaptación: estado cognitivo probabilístico y multidimensional; memoria/olvido; psicometría; grafo de skills y transferencia; selección de intervenciones; experimentación; explicabilidad y readiness.

### Reglas de integración
- BKT, FSRS, Elo e IRT actuales son la línea base; no se sustituyen por anticipación.
- No se promedian sus salidas ni se mezclan señales correlacionadas sin un modelo explícito.
- La primera fase C0 es una auditoría de solo lectura de código, parámetros, datos, contratos, consumidores y tests.
- El nuevo cálculo comienza offline y en shadow mode; no modifica decisiones, puntuaciones, certificados ni experiencia.
- No hay migraciones, backfills, recalibración de alumnos ni activación productiva autorizados por esta especificación.
- Las fases C0–C10 son una descomposición estratégica, no IDs ni estados del ledger.
- Superioridad, novedad científica y causalidad permanecen como hipótesis hasta obtener evidencia reproducible.

El plan integral conserva sus doce oleadas de producto. WCE es un programa técnico transversal que se integra en las oleadas de integridad, motor académico, tutor, evidencia y aceptación; no crea una secuencia paralela que duplique tareas. El ledger y las ADR mantienen su autoridad.

## Último corte de GitHub — 2026-11-29 (antes de este addendum)

PR #489 abierta, draft, no fusionada, mergeable=true. Head branch feat/whetzy-clean-transform-2026-11-28; HEAD observado 93c367c1c1d8ff91b525facbf09f2ff9985aa472; 401 commits ahead / 0 behind; 252 archivos, +19.831 / -1.981. Run 46229082910 terminó con los cuatro jobs (android, frontend, e2e, backend) en failure y steps=null; ninguna suite se ejecutó. No PASS ni fallo funcional confirmado. Este corte es histórico al momento de consulta; el commit de este addendum hará avanzar la rama. Consultar GitHub antes de cualquier integración.

## Integración del roadmap WCE con las oleadas y el ledger

WCE es una línea técnica transversal, no un programa independiente que duplique trabajo. Su implementación queda subordinada a las dependencias de las series existentes: 55.7/55.11 (semántica y versionado), 55.12 (competencias), 55.13 (calidad psicométrica), 55.14 (Evidence Profile), 55.15 (aprendizaje/tutor y causalidad), además de 14.10, 32.2, 32.5, 32.6 y 51.4. Las fases C0–C10 se mapean en WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md §23. El ledger conserva la autoridad; no se crean IDs ni se alteran estados con este plan.



## Ampliación integral del alcance: catálogo D01–D15 — 2026-11-29

El catálogo `WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` formaliza quince dominios transversales y sus criterios de aceptación. No añade oleadas a las doce ya definidas ni supone que cada capacidad esté ausente. Su función es impedir puntos ciegos y hacer que cada área reciba auditoría, decisión y evidencia.

### Dominios incorporados

1. Cognitive Digital Twin / Knowledge Intelligence.
2. Autonomous Curriculum Intelligence.
3. Professional Engineering Simulator.
4. Real-World Scenario Engine.
5. Evidence & Competency Passport.
6. Scientific Learning Intelligence.
7. Social Learning & Community Intelligence.
8. Career & Workforce Intelligence.
9. AI Governance & Model Intelligence.
10. Global Platform & Interoperability.
11. Business Intelligence & Unit Economics.
12. Reliability & Resilience Engineering.
13. Trust, Integrity & Anti-Abuse.
14. Universal Learning Accessibility.
15. Product Intelligence & Continuous Discovery.

### Condición de integración

Cada dominio debe clasificarse tras inspección como existente, parcial, ausente, bloqueado, diferido o no aplicable. Una página o una especificación no prueba un flujo terminado; un test escrito no prueba ejecución; un run de CI sin runner/steps no prueba PASS. Los criterios de aceptación detallados están en el catálogo, que además define evidencias para seguridad, pedagogía, accesibilidad, calibración, release y claims de superioridad.

La integración se distribuye así: oleada 1 (D10–D12, D15); oleada 2 (D09, D12, D13); oleada 3 (D01, D05, D06); oleada 4 (D02, D04, D06); oleada 5 (D01, D05, D08); oleada 6 (D07, D10, D14, D15); oleada 7 (D03, D04, D14); oleada 8 (D07, D13, D15); oleada 9 (D01, D06, D09); oleada 10 (D08, D09, D11, D13, D15); oleada 11 (D05, D08, D10, D13, D14, D15); oleada 12 (gates de los quince dominios).

**No se declara completitud por documentación.** Se requiere reconciliación dominio por dominio con código, ledger, contratos, privacidad, licencias, pruebas ejecutadas y aceptación. Se preservan las restricciones de no merge/no deploy hasta cerrar gates y revisión del Owner.


## Addendum obligatorio — aceptación de clase mundial sin reconstrucción (2026-11-29)

La orden del Founder se incorpora como una capa de aceptación sobre las doce oleadas, ADRs y ledger existentes. No reemplaza el plan ni habilita nueva infraestructura. Antes de declarar una capacidad completa se aplican los estados separados de FINAL_EXECUTION_PROTOCOL.md y el mapeo de PRODUCT_INVARIANTS.md.

### Criterios transversales
- Deuda histórica: los riesgos de informes anteriores se revalidan contra código y SHA actuales; no se cierran por antigüedad de PR.
- Lógica comercial: Free, Pro Max, tutor, checkout, certificaciones y créditos siguen los ADR vigentes; las ambigüedades se elevan al Owner.
- Motor: baseline y fórmulas versionadas; simulaciones no equivalen a calibración real; incertidumbre, historial y límites de replay quedan visibles.
- UX: journeys completos, componentes del sistema visual existente, estados loading/empty/error/offline/timeout/recovery, teclado/lector de pantalla, ES/EN, reduced motion y vista móvil/tablet/desktop.
- Accesibilidad: WCAG 2.2 AA es el objetivo de aceptación; axe automatizado no sustituye revisión manual.
- Rendimiento: baseline por dispositivo/red, p50/p95/p99 y Core Web Vitals antes de fijar umbrales; no optimizar sin medir.
- Investigación: no se inventan cohortes, feedback, completion ni resultados de usabilidad. H.10 sigue siendo dependencia humana.
- Release: clean build, migraciones, staging, E2E, security review, backup/restore, rollback, smoke, observabilidad y aprobación del Owner.

Las rutas y criterios concretos están en UX_ACCEPTANCE_GATES.md; las invariantes y sus consumidores en PRODUCT_INVARIANTS.md; las brechas en TECHNICAL_DEBT_REGISTER_2026-11-29.md.

### Decisión de integración
No se añaden nuevas oleadas. Las brechas se asignan a filas de ledger existentes cuando haya correspondencia, y se elevan al Owner si cambian alcance, coste, ADR o datos. La documentación no marca la serie 55 como terminada ni genera porcentaje global.


## Snapshot de ejecución de oleadas — 2026-11-30

**SHA observado al corte:** `a16b46a9373a2b728e74cc49beafd5c5b4db132f`; **PR #489** OPEN / DRAFT / unmerged. Este cuadro no sustituye los criterios de aceptación anteriores y no declara completadas las oleadas.

| Oleada | Estado al corte | Evidencia y trabajo incorporado | Lo que sigue bloqueando el cierre |
|---|---|---|---|
| 0 — Reconciliación y verdad | PARCIAL | PR/HEAD/base, CI, inventario Alembic, debt register, Runbook, scorecard y handoff reconciliados en este corte | Trazabilidad requisito→ruta→modelo→test completa; inventario de 38 páginas y claims públicos por SHA; actualizar métricas solo con evidencia |
| 1 — Integridad y P0 de confianza | PARCIAL | Certificate/Mastery separan 404 de outage; Duel no avanza sin ACK y prueba replay idempotente; proyectos ignoran `passed=true`; payout fail-closed; JS Worker CSP + MessagePort | Ejecutar pruebas; security review completa; resolver cancelaciones Paddle y todos los caminos de authz/entitlements |
| 2 — Educación profunda | BLOCKED / PARCIAL | Auditorías estructurales y gates de contenido existen; Track30 conserva NO_GO | Revisión pedagógica independiente de 32 lecciones/420 preguntas; answer-key/factualidad, similitud/originalidad, equivalencia ES/EN; muestra real H.10 para calibración |
| 3 — Sistema visual | PARCIAL | Design system, tokens y baseline histórica de 288 capturas | Capturas aprobadas por viewport/tema/idioma; tablet y estados; teclado/lector real H.9; WCAG 2.2 AA manual |
| 4 — Playground, proyectos y portfolio | PARCIAL | Runtimes locales; SQL verificado en server; JS CSP reforzada; el booleano cliente no otorga progreso | Verificador confiable Python/JS sin ejecución arbitraria en servidor; workspace multiarchivo/debug/datasets/export; prueba adversaria real |
| 5 — Atlas y gamificación adaptativa | PARCIAL / NO ACEPTADA | BKT/FSRS/Elo, Placement y evidencias CAT/EAP existentes y ampliados | Planner/Atlas/Recovery/Missions, evaluación de spam/abuso, explicación de selección y alternativa equivalente; calibración con datos reales |
| 6 — Tutor contextual | PARCIAL | Tutor, cuotas, fallback y contexto de skill existen | Evaluación independiente por dominio, grounding/fuentes, utilidad y sesgo; coste/latencia observados; prueba cross-user y fallos reales |
| 7 — Negocio y administración | PARCIAL | Paddle hardening, ledger de conflictos, revisión Owner+2FA, payout fail-closed, auditoría de fallos 5xx | Outbox/reconciliación de cancelación Paddle, sandbox/concurrencia, alertas/SLA, precios/entitlements y autorización Owner |
| 8 — Legal, privacidad e IP | BLOCKED / PARCIAL | Export/purge, minimización, matriz de retención y control de licencias | Asesoría legal para GDPR/AI Act/EAA/DSA/consumidor; TTL de ledger; titularidad/licencia y Track30; no automatizar aceptación legal |
| 9 — Arquitectura y operación | PARCIAL | Worker claim/lease/fencing; deadlines; 94 migraciones fuente; runbook y deuda priorizada | CI runner; PostgreSQL fresh/downgrade/re-upgrade; backup/restore medido; SLO/performance/supply-chain e incident response |
| 10 — Growth y soporte | BLOCKED / PARCIAL | Textos ES/EN y flujos básicos de soporte/feedback existentes | Beta real H.10, resultados de onboarding/retención, soporte con casos, SEO/claims observados; Owner autoriza publicación |
| 11 — Aceptación integral y release | BLOCKED | Gates y protocolo de aceptación están escritos | CI ejecutable, suites, E2E, visual/a11y, performance, seguridad, migraciones, restore, revisión legal/editorial, beta y aprobación Owner |

**Regla de cierre:** una oleada solo cambia a DONE tras superar sus criterios y adjuntar SHA, comando, resultado, logs/artefacto y responsable. Run de Actions sin runner/steps no es evidencia de tests. No se promedia el progreso entre oleadas ni se autoriza merge/deploy por este snapshot.


## Owner governance gate — 2026-11-30

A separate pre-release control is now recorded: the remote `master` branch object reports `protected=false`; the available connection cannot inspect its protection rules and the rulesets API returns a plan/public-repository restriction. Wave 0/9/11 cannot be accepted until the Owner establishes branch protection (review, required checks with real runners, no self-approval, no force-push/deletion) or documents an approved alternative. This is not a code-wave task and was not modified automatically.


## Snapshot de ejecución — 2026-11-30, corte remoto posterior

**HEAD observado:** `9e5c522cf0b5a5a329e2998653ba30528944ec00`; PR #489 OPEN / DRAFT / unmerged; 1.483 commits ahead, 0 behind. Este snapshot supersede el corte anterior que citaba `a16b46a...`; conserva las doce oleadas y no declara ninguna terminada sin evidencia.

| Oleada | Estado | Avances adicionales al corte | Bloqueos de aceptación |
|---|---|---|---|
| 0 — Reconciliación y verdad | PARCIAL | Runbook, deuda, handoff, retención, scorecard y mapa de oleadas reconciliados con cortes separados | Paginación completa de PRs/ramas y correspondencia integral requisito→ruta→modelo→test; protección de master |
| 1 — Integridad y P0 de confianza | PARCIAL | Worker JS/CSP, Markdown safe links, errores públicos Certificate/Mastery, replay Duel, payout fail-closed, perfil Push, test tutor runtime | Ejecutar suites; seguridad/abuso en runtime; Paddle outbox y cancelación restaurable; moneda payout |
| 2 — Educación profunda | BLOCKED / PARCIAL | Auditor de alineación lección/quiz ahora falla cerrado ante JSON inválido y usa filtro exacto de track | Revisión pedagógica/originalidad/answer-key y equivalencia ES/EN de Track30; calibración con datos reales |
| 3 — Sistema visual | PARCIAL | Evidence añade identidad separada de app y contenido, sin contadores no verificados | Capturas aprobadas por viewport/tema/idioma; teclado/lector en dispositivo; WCAG 2.2 AA |
| 4 — Playground/proyectos | PARCIAL | JS Worker dedicado con CSP; SQL server-side; Python/JS no aceptan passed del browser | E2E adversarial ejecutado; verificador fiable Python/JS o portfolio explícitamente no verificado |
| 5 — Atlas/gamificación adaptativa | PARCIAL | Replay CAT/EAP, snapshots y provenance BKT | Exhaustividad de pool, validación científica/usuario y calibración productiva |
| 6 — Tutor contextual | PARCIAL | Prompt multidominio y reglas para Python/JS/fill_blank/fix_bug; regresiones de integración añadidas | Ground truth por disciplina, citas/grounding, sesgo, coste/latencia observados; usuarios reales |
| 7 — Negocio/administración | PARCIAL | Auditoría admin 5xx independiente, retención 90d, conflict ledger, payout fail-closed | Outbox Paddle, sandbox, reconciliación externa, moneda payout y autorización Owner |
| 8 — Legal/privacidad/IP | BLOCKED / PARCIAL | Matriz incluye failed admin events, retención y export/purge de nuevos ledgers | Asesoría GDPR/AI Act/EAA/DSA/consumer; TTL ledger; sign-off contenido/licencias |
| 9 — Arquitectura/operación | PARCIAL | 94 migraciones fuente, Runbook alineado, worker lease/fencing, build content-tree SHA | CI runner, PostgreSQL, backup/restore, performance/SLO, SBOM/supply-chain e incident response |
| 10 — Growth/soporte | BLOCKED / PARCIAL | Flujos y textos ES/EN existentes | Beta H.10, métricas onboarding/retención, soporte real y consentimiento |
| 11 — Aceptación/release | BLOCKED | Gates y protocolo versionados | Ejecutar suites, E2E, a11y, performance, seguridad, migraciones, restore, legal/editorial, beta y aprobación Owner |

**CI exacto:** [run 46365686879](https://github.com/Neopram/whetzy/actions/runs/46365686879), SHA `9e5c522cf0b5a5a329e2998653ba30528944ec00`; cuatro jobs con `runner_id=0`, `steps=[]`, sin checkout ni comandos. No es PASS ni fallo funcional. **Regla de cierre:** ningún estado pasa a DONE por tests escritos, commits o documentación solamente.


## Snapshot exacto de oleadas — 2026-11-30, SHA `1fb31fa5e7bc00bd0a44bb32b342b7d93aa47af2`

PR #489 continúa OPEN / DRAFT / unmerged; 1.484 commits ahead, 0 behind. Esta actualización mantiene los estados de las doce oleadas; no transforma items implementados en aceptación.

| Oleada | Estado del código | Condición restante para cierre |
|---|---|---|
| 0 — Reconciliación y verdad | PARCIAL; architecture, teardown, scorecard, debt, handoff y Runbook reconciliados | Inventario integral reproducible por SHA y reglas Git de master protegidas |
| 1 — Integridad/P0 | PARCIAL; Markdown safe links, Worker CSP, Duel replay, Certificate/Mastery retry, Push fail-safe y payout fail-closed | CI real, pruebas dinámicas, Paddle outbox/cancelación y revisión de autorización |
| 2 — Educación | PARCIAL/BLOCKED; alineación lección/quiz fail-closed | Sign-off pedagógico, claves/ambigüedad, similitud/originalidad y ES/EN independiente en Track30 |
| 3 — Sistema visual | PARCIAL | Evidencia visual por viewport/tema/idioma, H.9 con dispositivo/lector y WCAG 2.2 AA manual |
| 4 — Playground/proyectos | PARCIAL; JS Worker CSP; SQL server-verified; Python/JS sin crédito por booleano del cliente | E2E adversarial y verificador confiable Python/JS o portfolio no verificado |
| 5 — Atlas/gamificación | PARCIAL | Evaluación real de selección/calibración y datos de alumnos; replay no acredita exhaustividad del pool vivo |
| 6 — Tutor | PARCIAL; contexto multidominio/track/runtime | Ground truth por disciplina, factualidad/citas, sesgo, coste/latencia y beta |
| 7 — Negocio/admin | PARCIAL; Paddle hardening, ledger, revisión Owner, auditoría 5xx | Outbox Paddle, sandbox, reconciliación real, moneda de payouts y autorización Owner |
| 8 — Legal/IP | BLOCKED/PARCIAL | Asesoría GDPR/AI Act/EAA/DSA/consumidor, TTL, licencias y sign-off Track30 |
| 9 — Arquitectura/operación | PARCIAL; 94 migraciones fuente, worker leases/fencing, build provenance | CI, PostgreSQL, backup/restore, SLO, SBOM, incident response y protección master |
| 10 — Growth/soporte | BLOCKED/PARCIAL | H.10 beta real, resultados de onboarding/retención, soporte y decisión Owner |
| 11 — Aceptación/release | BLOCKED | Suites reales, E2E, a11y/performance/security, migraciones/restore, legal/editorial y Owner sign-off |

Run exacto del SHA: [46366111315](https://github.com/Neopram/whetzy/actions/runs/46366111315); cuatro jobs sin runner/steps. La falta de runner es bloqueo externo y no autoriza a debilitar gates.


## Ratificación del plan integral — ADR-101 (2026-11-30)

El alcance de transformación de este plan queda aprobado estratégicamente para Whetzy, sujeto a reconciliación por capacidad. Se incorporan los dominios D01–D15, WCE, las expansiones de producto A–J, las nueve dimensiones NEW_PROPOSED y el mapa de doce oleadas documentados en [WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md](WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md).

La aprobación resuelve el gate de aprobación del alcance, no los gates de implementación o release. La ejecución sigue siendo incremental y no destructiva: inventariar primero, reutilizar contratos existentes, no duplicar motores/servicios/series, conservar Free/Pro Max, mantener PostgreSQL y el runtime browser-side acordado, y no introducir tecnologías candidatas sin ADR. Ningún dominio cambia a IMPLEMENTED/TESTED/VERIFIED/OPERATIONAL por esta ratificación.

La priorización ejecutiva queda: P0 integridad, privacidad, seguridad, CI, licencias y recuperación; P1 WCE y evidencia educativa en modo offline/sombra; P2 simuladores, escenarios, proyectos, tutor y experiencia; P3 comunidad, career, unit economics, interoperabilidad y growth. W0–W11 siguen siendo las doce oleadas canónicas.
