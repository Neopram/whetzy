# Plan maestro de experiencia: superar a Brilliant y Kodree donde hoy ganan

> **Documento vivo nº 21.** Abierto el 2026-09-28 a petición del dueño. Las filas
> ejecutables son la **serie 40** de `AUTONOMOUS_STATE.md`; este documento es su
> spec. Un plan que no sea una fila del ledger no es un plan (ADR-48).
>
> **Punto de partida.** `COMPETENCIA.md` §A.2b (captura del 2026-09-28): con todo el
> backlog cerrado, a Whetzy le seguían faltando cinco cosas que Brilliant o Kodree
> tienen, y ninguna fila las cubría. Son problemas visuales manipulables, tutor por
> voz que señala, comunidad dentro de la app, plan anual (vitalicio y familiar
> descartados por el dueño el 2026-09-28), y
> rutas de análisis de datos, TypeScript/Java y UX/UI.

## 0. Qué significa «superar» aquí

Igualar no basta. Cada pilar dice qué hace el rival, qué hará Whetzy **además**
y cómo se mide. Hasta que la fila 40.13 lo mida, **ninguna** afirmación de
superioridad sale a la landing ni a un listing (línea roja 9). Las ventajas
estructurales de Whetzy entran en cada pilar:

- **Motor adaptativo.** Todo lo nuevo alimenta BKT, FSRS y Elo; nada es un
  contenido aparte.
- **Certificaciones.** Todo se mapea a un dominio de un exam guide y suma al
  *readiness*.
- **Bilingüe.** ES y EN nativos (línea roja 3).
- **Líneas rojas del ORCHESTRATOR.** Offline (4), privacidad (5), accesible (6) y
  rápido en móvil (8) son la vara, no un extra.

## 1. Pilar A: problemas visuales manipulables (frente a Brilliant)

**Qué tiene Brilliant.** Lecciones de lienzo interactivo: el alumno mueve
piezas y ve la consecuencia. En programación se queda en lo conceptual y en
Python. No da certificados, no publica declaración de accesibilidad y su
secuencia es fija. Datos en `COMPETENCIA.md` §A.2b; parte son reportados y no
reproducidos.

**Qué hará Whetzy además:**

1. **Cada manipulación es un ítem del motor.** Nuevo tipo de pregunta
   `interactive`: estado inicial, objetivo y un *checker* determinista. El
   resultado actualiza BKT/Elo y entra en el repaso espaciado de FSRS.
   Brilliant no anuncia repaso espaciado.
2. **Widget y código en los dos sentidos.** Al mover el widget se reescribe el
   código de ejemplo. Al ejecutar código en Pyodide, sql.js o el Worker de JS,
   el widget se anima con el resultado real. Ningún rival une el lienzo con un
   runtime real.
3. **Widgets de certificación.** Subnetting CIDR (Network+/CCNA), evaluador de
   políticas IAM (AWS), grafo de commits de Git, handshake TCP, JOIN de SQL,
   planificador de CPU. Brilliant no toca ese terreno.
4. **Accesible de verdad.** Cada widget se puede operar solo con teclado y
   tiene alternativa textual equivalente. Axe da 0 violaciones.
5. **Offline y ligero.** Solo React + SVG, sin motor gráfico. Carga perezosa
   por widget, con presupuesto de **≤ 30 KB gz por widget**, medido en el build.

**Arquitectura.**

- **Esquema.** `interactive` = `{widget, params, target, checker}` en
  `content/` con esquema validado por `check_question_bank.py`.
- **Doble corrección.** El checker corre en cliente, para dar feedback
  inmediato, y en servidor, para puntuar. Si los dos discrepan, el test se pone
  en rojo.
- **Una sola fuente.** Una biblioteca `frontend/src/widgets/` con un contrato
  común: `render`, `serialize` y `check`. Un widget sin test de contrato no se
  registra.

**Piloto antes de escalar**, como el vídeo (18.9):

- **Qué entra.** Tres widgets: búsqueda binaria (track16), CIDR (track17) y
  JOIN (SQL), con 10 ítems cada uno en ES/EN.
- **Cuándo escala.** Solo si el e2e pasa en móvil y escritorio, axe da 0, el
  presupuesto de peso se cumple y el LCP de la lección sigue < 2,5 s en 4G.

## 2. Pilar B: tutor que habla y señala (frente a Koji de Brilliant)

**Qué tiene Koji.** Voz (ElevenLabs), dibuja en el lienzo y no da la
respuesta. No publica qué modelo de texto usa ni si cita fuentes. Datos
reportados en `COMPETENCIA.md` §A.2b.

**Qué hará Whetzy además:**

1. **Cita o calla** (línea roja 2). Cada respuesta hablada lleva sus fuentes
   en pantalla. Si no hay grounding, lo dice en voz alta.
2. **Señala, no garabatea.** El tutor devuelve **acciones estructuradas**
   validadas contra un esquema: resaltar la línea 7, marcar este nodo, animar
   este paso del widget. Sin trazos libres: es reproducible, testeable y
   accesible, porque cada acción tiene su descripción textual.
3. **Sabe en qué fallas.** El contexto incluye las skills débiles según BKT.
   Koji «tracks what you've mastered», pero no dice con qué modelo.
4. **ES y EN nativos en voz.** Koji solo existe en inglés.

**Voz, decidida por el dueño el 2026-09-28 (H.49):**

- **Texto a voz.** `speechSynthesis` del navegador: voces locales del sistema,
  sin coste y sin tercero. Piper (MIT) en servidor queda como alternativa si la
  calidad ES no basta.
- **Voz a texto: el mismo proveedor que el tutor.** Groq expone
  `https://api.groq.com/openai/v1/audio/transcriptions`, con modelos
  `whisper-large-v3` y `whisper-large-v3-turbo`, en la misma base URL que
  `GROQ_BASE_URL` (comprobado en console.groq.com/docs/speech-to-text el
  2026-09-28). Esa página **no** lista el español ni dice cuánto guarda el
  audio. Las dos cosas son criterio de 40.6: WER en ES medido con muestras
  propias y política de retención leída con URL antes de activar nada.
- **Condiciones fijas:** pulsar para hablar, consentimiento explícito, audio
  no almacenado por Whetzy (solo la transcripción) y todo documentado en la
  política de privacidad.
- **Coste.** La voz cuenta contra el cupo de 38.6 y contra el techo de gasto
  diario de 39.11. El tutor ilimitado de Pro Max (ADR-49) incluye voz solo si
  el techo de gasto lo sostiene. Eso se mide antes de anunciarlo.

## 3. Pilar C: comunidad con contexto (frente a Kodree)

**Qué tiene Kodree.** Chat de comunidad genérico dentro de la app. Dato
reportado en `COMPETENCIA.md` §A.2b.

**Qué hará Whetzy además:**

1. **Hilos pegados al contenido.** Un hilo por pregunta y por lección. Las
   soluciones de otros se ven **solo después** de haberla resuelto o agotado,
   para no regalar la respuesta.
2. **Grupos de estudio por certificación**, con fecha de examen y readiness
   medio del grupo, sin datos personales de nadie.
3. **Revisión por pares de los proyectos** de 37.11. Los revisores son
   usuarios con la credencial Open Badges del track (29.10).
4. **Salas separadas ES y EN.** No se mezclan idiomas en un mismo hilo.

**Moderación desde el día uno.**

- Se reutiliza `question_report` para denunciar, más límite de frecuencia y
  antifraude (29.5).
- Procedimiento de notificación y retirada redactado ES/EN (serie 21). La
  política la aprueba el dueño.
- **Se construye entera y se abre al público solo con ≥ 100 usuarios
  activos.** Es la misma regla que el marketplace (`CATALOGO_MAESTRO.md` §9):
  una comunidad vacía resta.

## 4. Pilar D: plan anual (solo mensual y anual)

**Qué tienen.**

- **Brilliant:** $161.88/año y plan familiar de $45/mes para 6 plazas.
  Reembolso «solely as a courtesy».
- **Kodree:** $98.99/año y $199.99 de por vida. Reembolso solo si
  completaste un módulo y renovaciones no reembolsables.
- **Competencia directa** (`COMPETENCIA.md` §A.1): Codecademy, Boot.dev y
  Platzi venden mensual y anual. EDteam añade un semestral.

**Decisiones del dueño (2026-09-28):**

- **Solo mensual y anual.** Vitalicio y familiar quedan fuera. Es lo mismo que
  ofrece la competencia directa medida en §A.1.
- **Precio anual y reembolso como la competencia directa.** Se toman de lo que
  esta practica y está registrado con URL y fecha en `COMPETENCIA.md` §A. No
  hay política propia de reembolso: la propuesta que había aquí (antigua H.50; hoy H.50 es otra fila) queda
  descartada.
- **Punto pendiente de H.35.** El precio anual era el punto (1) de H.35; esta
  decisión le da el criterio.

**Lo que se construye:**

1. **Plan anual** junto al mensual en los planes de pago. Ningún importe
   ni condición entra sin la fila de §A que lo respalda.
2. **Cancelar en dos toques** (línea roja 7), con aviso de renovación antes de
   cobrar un anual (ya exigido en la UE, 21.4). Estas dos cosas no dependen
   de lo que haga la competencia.

## 5. Pilar E: rutas que hoy no están en el catálogo

> **Orden por demanda (niveles de ADR-53, plan de ADR-54 desde el 2026-10-01):** TypeScript
> (track38) y Java (track33) son nivel A de demanda y entran por 37.8 después del piloto; el
> analista de datos no es un track nuevo sino elegir bien las 32 skills de track21 (roadmap
> data-analyst como referencia; el «ideal» de ADR-53 quedó sustituido); UX/UI no
> está en los 45 tracks del plan (sin medida de demanda en la encuesta y una sola fuente de
> temario) y solo entra si 37.1 le encuentra ambas.

1. **Analista de datos ejecutable.** pandas en Pyodide + SQL en el navegador,
   con datasets de licencia abierta (ADR-11). Kodree enseña Excel/Power BI sin
   ejecutar nada en la lección, según lo publicado. La certificación a mapear
   (p. ej. PL-300) se confirma con URL antes de construir.
2. **TypeScript ejecutable.** Transpilar en el Worker de JS con carga perezosa
   solo en el track de TS (línea roja 8). Las fuentes y la licencia del
   compilador se verifican antes de construir.
3. **Java y UX/UI: primero investigación.** Java en el navegador exige un
   runtime pesado o de licencia incierta. UX/UI hoy tiene una sola fuente
   (`CATALOGO_MAESTRO.md` §2.0.1). Cada uno entra en el catálogo solo con
   fuentes libres verificadas (H.LIC) y un runtime que cumpla la línea roja 8.

## 6. Orden y dependencias

1. **Motor y piloto:** 40.1 y 40.2. La puerta es el piloto verde.
2. **Tutor y planes:** 40.5 y luego 40.6 (el tutor que señala necesita
   widgets; la voz va encima) y, en paralelo, 40.9 (plan anual).
3. **Escala:** 40.3–40.4 (biblioteca de widgets) y 40.7–40.8 (comunidad,
   cerrada al público).
4. **Rutas:** 40.10–40.12.
5. **Medición:** 40.13 cierra la serie. Sin ella, nada de esto se anuncia.

## 7. Lo que este plan no promete

- **Adelantar a Brilliant en todo.** Brilliant tiene un equipo de contenido
  dedicado a matemáticas escolares; Whetzy no entra en ese terreno.
- **Ganar a Kodree en rutas no técnicas** (gestión de proyectos genérica,
  diseño gráfico).
- **Una fecha.** Cada fila se cierra con evidencia, no con calendario.


## 8. Actualización competitiva — 2026-11-28

La captura vigente está en `COMPETENCIA.md` §A.5. La competencia ya anuncia tutoría visual e interactiva, lessons adaptativas, rutas de carrera, proyectos, laboratorios cloud, AI code feedback/debugger y preparación de entrevistas. Por tanto, Whetzy no ganará por añadir otro chatbot o por copiar una biblioteca más grande.

### La experiencia diferenciadora: Readiness Loop

El flujo del alumno debe sentirse como una misión guiada, no como una lista de cursos:

1. **Diagnóstico útil:** detectar conocimientos previos sin repetir lo que domina; dejar claro qué se observó y qué todavía no se sabe.
2. **Misión diaria:** un objetivo corto con un resultado visible (resolver, depurar, diseñar, consultar o configurar), no solo leer.
3. **Práctica ejecutable:** usar el sandbox existente de navegador; evaluación determinista y mensajes que expliquen el error sin regalar la respuesta.
4. **Memoria adaptativa:** registrar evidencia válida y dejar que BKT/FSRS/Elo influyan en el siguiente paso; no actualizar mastery con intentos inválidos, duplicados ni respuestas generadas automáticamente.
5. **Simulacro de blueprint:** recrear duración, distribución de dominios y dificultad según fuentes oficiales; separar práctica y simulacro del examen final.
6. **Pasaporte de evidencia:** vista por dominio que muestre cobertura, intentos válidos, desempeño, fecha/recencia y brechas. Cuando no hay muestra suficiente, mostrar «evidencia insuficiente». No mostrar una probabilidad de aprobar si no existe calibración externa válida.

### Prioridades existentes (sin inventar IDs del ledger)

| Orden | Capacidad | Filas existentes | Criterio de aceptación |
|---|---|---|---|
| P0 | Base de evidencia y calidad del contenido | 55.11–55.14, 55.16, 37.6 | Procedencia y licencia trazables; ES/EN equivalentes; pregunta y explicación ligadas a una skill y a una fuente; tests de esquema, duplicados, cobertura y sandbox. |
| P1 | Misiones interactivas que alimentan el motor | 40.1–40.4, 37.11 | Widget con `render/serialize/check`, checker determinista, prueba teclado/lector de pantalla, paridad de evaluación cliente/servidor y límite de peso definido en la especificación 40.2. |
| P1 | Tutor contextual que guía sin resolver por el alumno | 40.5–40.6, 55.15 | Acciones estructuradas tipadas; rechazo de acciones fuera de esquema; fuentes visibles; pistas graduadas; consentimiento para voz; medición de coste/latencia y respeto del presupuesto. |
| P2 | Pasaporte de evidencia y siguiente mejor acción | 55.14, 55.17, 40.13 | Fórmula versionada y explicable; muestras, cobertura y recencia visibles; estado «insuficiente» cuando falte evidencia; no prometer aprobación. |
| P2 | UX mobile-first y accesible | 40.2–40.4, 50.2–50.6, 52.2, 52.4–52.7, 53.9–53.18 | Tests responsive, teclado, foco, contraste y lector de pantalla; rendimiento en móvil medido; flujos completos en ES/EN. |
| P3 | Proyectos de carrera, comunidad y grupos | 37.11, 40.7–40.8, 40.10–40.12 | Proyectos demostrables; comunidad cerrada hasta cumplir el mínimo de usuarios ya decidido; no invertir en infraestructura cloud costosa si el runtime seguro de navegador satisface la misión. |

### Contratos mínimos de pruebas

- **Evidencia:** un intento válido crea una sola observación; reintentos, duplicados, timeouts e inputs inválidos no alteran mastery ni calendario FSRS.
- **Blueprint:** cada pregunta activa tiene skill, dominio, fuente, licencia, dificultad, idioma y versión del blueprint; el informe identifica cobertura faltante.
- **Paridad:** el mismo caso ES/EN conserva intención, dificultad, checker y criterios de puntuación; comparar por IDs estables, no por texto literal.
- **Misión:** casos de éxito, casi acierto, error, timeout, código malicioso, estado corrupto y recarga; teclado y alternativa no visual.
- **Tutor:** solo acepta acciones del esquema; cita contenido disponible; se abstiene cuando no hay grounding; no expone PII/secretos ni cambia estado académico sin evento evaluado.
- **Readiness:** devuelve «insuficiente» en cohortes/cobertura bajo el mínimo aprobado; fórmula, versión, timestamps y limitaciones quedan visibles y auditables.
- **Release:** regresión de usuario de extremo a extremo desde onboarding hasta el primer aprendizaje, práctica, simulacro y certificado; pruebas ES y EN en móvil y escritorio.

Estas son especificaciones de aceptación para las filas existentes, no implementaciones ya completadas ni nuevas filas `DONE`. La secuencia sigue gobernada por `AUTONOMOUS_STATE.md` y las decisiones Owner.


### Corrección de evidencia por dominio — ADR-63 / ADR-81 (2026-11-28)

La preparación por dominio debe separar **actividad total** de **evidencia de práctica**. Duelo, placement y test-out actualizan parte del estado del motor, y sus respuestas pueden seguir apareciendo en las marcas observables (H.65); no cuentan para el umbral de evidencia de banda, que exige al menos siete respuestas de práctica.

Contrato incorporado en el PR integrador:
- `DomainReadiness.answers` y `correct`: mantienen el total de actividad visible, sin ocultar respuestas de fuentes no prácticas.
- `DomainReadiness.practice_answers`: contador específico para bandas y avance del mapa.
- `bandForDomain`, anillo «Desbloquea tu banda» y relleno del mapa usan exclusivamente `practice_answers`; ausencia del campo falla de forma conservadora (cero).
- ES/EN explican que faltan respuestas **de práctica**.
- `ready_for_simulacro` conserva su contrato B.11 basado en el umbral BKT del dominio. No se altera esa política sin nueva decisión del Owner; la banda de evidencia informa por separado si la evidencia de práctica es insuficiente.

Pruebas añadidas/actualizadas: unidad frontend para 0/6/7 respuestas de práctica y total alto de actividad; regresión de pantalla con 20 respuestas no prácticas y 0 de práctica; prueba de API que comprueba que 9 respuestas totales y 2 prácticas se devuelven separadas. **Escritas, no ejecutadas**: la puerta CI sigue sin asignar runner. No declarar esta capacidad terminada hasta ejecutar backend y frontend sobre el mismo SHA final.
