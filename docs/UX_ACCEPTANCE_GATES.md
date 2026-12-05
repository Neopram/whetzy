# Programa de calidad UX — Whetzy

**Corte:** 2026-11-29  
**Objetivo:** una experiencia bilingüe, responsive, accesible, comprensible y centrada en aprendizaje demostrable.  
**Regla:** UX es comportamiento comprobable; no es una colección de capturas ni un retoque cosmético.

Este programa reutiliza el sistema visual, los componentes, las decisiones de diseño y el backlog existentes (incluidos ADR-86, serie 53, serie 24 y 17.6). No autoriza reconstruir la interfaz ni introducir un sistema visual competidor.

## 1. Principios de producto

1. El alumno debe comprender qué hacer ahora, por qué se le recomienda y qué evidencia cambiará la recomendación.
2. La explicación y el ejemplo preceden a la evaluación cuando el tipo de habilidad lo requiere. No imponer una plantilla única a habilidades conceptuales, procedimentales, de programación o de herramientas.
3. El progreso mostrado procede de estados y eventos autoritativos. Nunca usar contadores ficticios, actividad simulada o porcentajes del modelo no aprobados.
4. La interfaz debe mostrar la incertidumbre del motor con palabras comprensibles; no prometer aprobación o mastery garantizados.
5. El alumno puede elegir otra actividad disponible sin castigo oculto. Los controles que alteran elegibilidad conservan la autoridad del backend.
6. El tutor ayuda a comprender, pero no crea progreso, resultados, puntos ni evidencia.
7. La UX conserva coherencia ES/EN, navegación accesible, diseño existente y funcionamiento aceptable en móvil, tablet y escritorio.

## 2. Sistema visual y componentes

La revisión debe partir de:
- `docs/design/neon/README.md`, ADR-86 y las referencias aprobadas;
- `frontend/src/design/` / tokens `--le-*` y componentes compartidos existentes;
- tipografía, paleta, espacio, tamaños, iconos, surfaces, focus, estados, reduced-motion y temas reales en CSS;
- biblioteca compartida de botones, inputs, cards, dialogs, tables, feedback, skeletons y navigation.

Criterios:
- No introducir valores duplicados para colores, radios, tipografía o spacing cuando existe token.
- No añadir un icon pack/brand externo ni logotipos de vendors como iconografía propia.
- No usar bordes, elevaciones, glow o animaciones que perjudiquen legibilidad o rendimiento.
- Los componentes semánticos son reutilizables; no abstraer una familia de pantallas antes de entender los estados y contratos.
- Cada nueva interacción debe tener estados normal, hover/focus/pressed/disabled/loading/success/error según aplique.

## 3. Journeys que deben aceptarse

| Journey | Resultado observable | Evidencia requerida |
|---|---|---|
| Visitante → landing | Entiende qué enseña Whetzy, cómo se adapta y qué no promete | Copy ES/EN, demo real, enlaces funcionales, revisión editorial |
| Alta → autenticación | Puede registrarse/iniciar sesión y recuperar sesión | E2E de cookies, refresh, errores, 2FA y expiración |
| Onboarding → objetivo | Elige objetivo/tiempo y entiende cómo se construye su ruta | E2E con persistencia backend y vuelta a Perfil |
| Hoy → siguiente acción | Reconoce qué toca hoy y el motivo de la recomendación | API real, evidencia fuente, loading/empty/error/offline |
| Track → lección | Entiende objetivo, ejemplo y práctica asociada | revisión pedagógica y navegación de regreso |
| Práctica → feedback | Recibe corrección y explicación sin perder respuesta | pruebas de scoring, replay, red caída y timeout ambiguo |
| Playground | Ejecuta con aislamiento en el navegador y límites visibles | pruebas runtime reales, timeout, reset y aislamiento; no solo FakeWorker |
| Tutor | Entiende la explicación y puede continuar si el proveedor falla | grounding, quota, auth, timeout/fallback y privacidad |
| Simulacro/examen | Conoce tiempo/reglas, responde y recibe resultado servidor | E2E, timing, randomización, answer-key protection y concurrencia |
| Placement/test-out | Puede interrumpir/reanudar donde proceda; resultado incluye incertidumbre | CAT/EAP replay, eligibility, session recovery y test-outs |
| Duelo/proyecto | Comprende qué cuenta como evidencia y qué no | authz, turnos, scoring y rúbrica / verified status |
| Evidencia/mastery | Distingue observaciones, estimaciones e incertidumbre | trazabilidad de skill/response/model version; copy sin falsa certeza |
| Certificado | Solo aparece cuando hay elegibilidad real; se verifica/revoca | test de issuance/verification/revocation |
| Perfil/suscripción/checkout | Entiende plan, renovación, límites, pago y cancelación | sandbox payment + webhook + entitlement reconciliation |
| Administración | Solo Owner autorizado accede a datos/acciones; cada acción deja rastro | authz matrix, 2FA, audit log y export/purge |

## 4. Estados de interfaz — requisito transversal

Toda vista que espera datos debe contemplar:
- **Loading:** skeleton apropiado al contenido y anunciado por tecnologías de asistencia; sin destello innecesario.
- **Empty:** explica por qué no hay datos y cuál es el siguiente paso legítimo.
- **Error:** mensaje comprensible y opción de recuperación; no exponer stack traces ni detalles sensibles.
- **Offline:** distingue dato local pendiente de respuesta no confirmada.
- **Timeout:** el usuario recibe límite y acción; una mutación con resultado incierto no se etiqueta como guardada ni se repite automáticamente.
- **Session expired:** la sesión se cierra solo si la credencial es realmente inválida; fallo temporal de refresh no debe expulsar al alumno.
- **Success:** solo después de confirmación de servidor o evidencia local claramente identificada.
- **Partial data:** explica qué parte está disponible y qué no, sin rellenar con cifras ficticias.

La capa HTTP de la rama #489 usa 30 s general, 45 s tutor y 60 s exportación; el resto de rutas de producto tiene budgets dedicados: flags 8 s, Web Push 8/12 s, navegador Push 12 s (permiso 60 s), newsletter 12 s, telemetría 1,5 s y health status 5 s. El deadline cubre lectura JSON; `AbortError` por deadline no se absorbe como body vacío. Quiz no se encola offline ante timeout; Newsletter muestra resultado incierto; Push no quita el estado local si DELETE no confirma. Tests escritos, no ejecutados.

## 5. Responsive y dispositivos

Matriz mínima de diseño y prueba:
- móvil estrecho: 360–390 px;
- móvil grande: 430 px;
- tablet: 768–1024 px;
- escritorio: 1280 px y superior.

Verificar:
- sin overflow horizontal ni contenido cortado;
- navegación usable con pulgar y teclado;
- targets táctiles adecuados;
- dialogs/modals sin trampas de foco;
- tablas/listas convertibles a presentación móvil accesible;
- forms y mensajes sin solaparse con teclado virtual;
- zoom de texto y reflow;
- layout ES/EN, especialmente strings largos;
- modo oscuro/claro donde el sistema ya lo soporte.

La regresión visual existente documenta 288 capturas (pantallas × 390/1280 × ES/EN × oscuro/claro). Esto es una baseline de cobertura, no evidencia de que se haya ejecutado en el SHA actual. La matriz nueva debe incorporar tablet y estados de carga/error/offline, sin regenerar baselines sin un cambio visual aprobado.

## 6. Accesibilidad — objetivo WCAG 2.2 AA

No declarar conformidad WCAG por usar componentes semánticos o por tener cero errores axe en una muestra.

Automatizado:
- axe-core en rutas y estados relevantes;
- nombres accesibles, roles, landmarks y relaciones de labels;
- contraste de texto/controles;
- headings y estructura;
- idioma `lang` ES/EN;
- validación de formularios y errores.

Manual:
- navegación completa por teclado;
- orden y visibilidad del foco;
- lector de pantalla en journeys críticos;
- zoom/text resize y reflow;
- diálogos, menus, tooltips y controles complejos;
- reduced motion;
- targets táctiles y separación de controles;
- mensajes de actualización de resultados y errores;
- tareas de práctica y playground con alternativas accesibles.

Gates:
1. Cero defectos críticos/bloqueantes conocidos en journeys de login, aprendizaje, evaluación, pago y certificado.
2. Todos los defectos restantes registrados por severidad, ruta, navegador/dispositivo, impacto y workaround.
3. Una prueba automatizada no reemplaza verificación manual con lector de pantalla.
4. Las pruebas en dispositivo físico requieren H.9 y autorización/recursos; no declarar verificado si no se ha hecho.

## 7. Rendimiento y rapidez percibida

Medir antes de optimizar:
- Core Web Vitals: LCP, INP y CLS en móvil/desktop;
- bundle inicial y carga de rutas;
- cambios de pantalla y render de listas/mapas;
- carga de catálogo/skill graph;
- inicio de Pyodide/Monaco/SQL runtime;
- submit de respuesta y actualización de Hoy;
- tutor: tiempo total, timeout, fallback y coste;
- llamadas/queries y saturación de DB.

No fijar SLO numérico arbitrario en este documento. El responsable de producto/operación debe proponer umbrales a partir de baseline real, tráfico objetivo y coste; el Owner aprueba. Reportar distribución p50/p95/p99, tamaño de muestra, dispositivo, red, versión y SHA. Un benchmark sintético se etiqueta como sintético.

## 8. Calidad pedagógica y claridad

Las lecciones deben ofrecer lo que corresponda a su naturaleza:
- objetivo observable;
- contexto profesional o conceptual;
- explicación;
- modelo visual/diagrama si ayuda;
- ejemplo trabajado;
- error común;
- práctica guiada;
- práctica independiente;
- transferencia/aplicación;
- feedback útil;
- resumen;
- referencia o fuente defendible.

No forzar todas las secciones si empeoran una skill procedimental o de referencia. No sustituir lección por quiz. No reducir aprendizaje a XP, rachas, minutos o número de preguntas. La rúbrica, el contenido y las recomendaciones deben ser revisados por expertos cuando el riesgo académico lo exija.

## 9. Investigación de usuarios y beta

No hay resultados de usabilidad reales documentados por esta auditoría. La cohorte beta de 30 usuarios (H.10) es un bloqueo humano y no se simula.

Cuando se habilite una beta autorizada:
- reclutar perfiles diversos sin tratar datos sensibles innecesarios;
- consentimiento informado, propósito, retención y opción de retirada;
- tareas observables para primera visita, alta, primera lección, primera respuesta, repaso, examen, evidencia, certificado y billing;
- medir completion, tiempo, error, abandono, comprensión y confianza;
- entrevistas/citas anonimizadas y sin atribuir causalidad con una muestra pequeña;
- conservar los datos de forma agregada y revisar sesgo;
- diferenciar expert review, test moderado y datos de producción.

Hasta entonces, usar expert review estructurado y etiquetarlo como tal.

## 10. Gate de aceptación UX por ruta

Una ruta se acepta cuando:
1. Tiene propósito, actor y tarea documentados.
2. Su fuente de datos es autoritativa.
3. Todos los controles tienen acción real.
4. Loading, empty, error, offline, timeout, cancelación y recuperación aplican y están cubiertos.
5. ES/EN revisados.
6. Responsive en los viewports aplicables.
7. Automatización + revisión manual de accesibilidad.
8. Tests de comportamiento, contratos y journey.
9. Regresión visual cuando el diseño cambie.
10. Rendimiento medido y comparado con baseline.
11. Riesgos y permisos comprobados.
12. Código, prueba, documentos y release status coinciden.

## 11. Estado del programa al corte

| Dominio | Estado |
|---|---|
| Sistema visual existente | Implementado en gran parte; revalidación completa por ruta pendiente |
| Mapa de journeys | Requisitos enumerados; cobertura E2E integral pendiente |
| Loading/error/offline | Existen componentes y patrones; no significa que toda pantalla cumpla |
| Timeout de API y Quiz | Implementado en PR #489; tests escritos/no ejecutados |
| Responsive | Baselines visuales existentes; tablet y estados completos por verificar |
| WCAG 2.2 AA | Objetivo aprobado; verificación completa automatizada/manual pendiente |
| Rendimiento | Algunos datos históricos Lighthouse existen; baseline actual por SHA pendiente |
| Investigación de usuarios | No verificada; beta H.10 requiere Founder |
| Equivalencia educativa ES/EN | Herramientas estructurales existen; revisión pedagógica completa pendiente |

## 12. Relación con el backlog

Este documento define criterios, no añade una segunda fuente de tareas. Las tareas se mantienen en `docs/AUTONOMOUS_STATE.md` y las decisiones en `docs/DECISIONS.md`. El trabajo UX reutiliza los ítems existentes de series 17, 24, 34, 46, 52 y 53; las brechas nuevas se agregan al ledger solo tras comprobar que no existe un ítem equivalente y con autorización cuando amplíen alcance.

### Estado transversal de las rutas HTTP adicionales

Flags, push, newsletter, telemetría y health status tienen budgets independientes (8 s, 8/12 s, 12 s, 1,5 s best-effort y 5 s, respectivamente; las operaciones del navegador Push tienen 12 s y el prompt de permiso 60 s). El helper incluye lectura JSON. Un timeout de newsletter se muestra como estado incierto, no éxito ni fallo definitivo. La baja Push conserva el endpoint local y la preferencia del perfil cuando no se confirma la eliminación remota.

Se añadieron regresiones para:
- flags que no responden y fin del estado loading;
- health status bloqueado;
- timeout newsletter sin segundo POST automático;
- VAPID lookup que no responde;
- baja Push que falla y preferencia que no se apaga;
- orden de operación: DELETE remoto/local confirmado antes de guardar preferencia desactivada.

Todas están escritas; no se han ejecutado. No se infiere conformidad WCAG ni estabilidad global de estas pruebas aisladas.
