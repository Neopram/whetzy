# Inventario de documentos — corte 2026-11-30

Paso 6 del prompt del dueño del 2026-10-01: todos los `.md` del repo fuera de `node_modules`, cada uno
con su clase y una línea de por qué. La cobertura se contrasta con `git ls-files '*.md'` mediante
`scripts/check_docs.py`; las filas duplicadas se eliminan y el total debe coincidir con las rutas únicas. **[sin verificar]**
marca un documento cuyo contenido no se ha contrastado frase a frase con el código: no se da por bueno
ni se borra.

**Clases.** *normativo-vivo*: manda sobre el trabajo. *referencia-viva*: describe el sistema o el mercado
y se mantiene al día. *histórico*: registro fechado; no manda. *obsoleto*: describe un plan, una cifra o un
estado sustituido y no lo dice. *legal*: texto legal; ninguna sesión lo cambia, solo señala contradicciones.

**Guarda.** `scripts/check_docs.py` [12]: todo `.md` de `docs/` fuera de `archive/` aparece en
`docs/README.md` o en este inventario, no hay rutas duplicadas en la tabla, y ningún enlace markdown relativo
de los `.md` fuera de `archive/` está roto.

## Resumen

La tabla conserva como base el inventario estructural reconciliado en el corte `a0c14e8ca5b9068112fab50507bc533b274ebfe0`; esta ampliación incorpora documentos de gobierno, invariantes, UX, deuda técnica y continuidad API/worker, y actualiza el resumen a 305 rutas únicas. `check_docs.py` [22] exige que el resumen cuadre con las filas y todo Markdown vivo tenga clasificación. El HEAD vivo de la rama se consulta en GitHub y no se congela en este inventario. Este recuento documental no certifica que los estados técnicos de snapshots antiguos sigan vigentes.

| Clase | Ficheros |
|---|---|
| normativo-vivo | 31 |
| referencia-viva | 117 |
| histórico | 94 |
| legal | 39 |
| obsoleto | 6 |
| operativo-vivo | 9 |
| auditoría-viva | 7 |
| seguridad-viva | 1 |
| checkpoint-histórico | 1 |
| **Total** | **305** |

## Raíz del repo y otras carpetas

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `CLAUDE.md` | normativo-vivo | instrucciones del proyecto; check_docs vigila HEAD de Alembic y la pausa | se queda; ruta de AUDITORIA_EXTERNA actualizada | 2026-11-29 |
| `.github/copilot-instructions.md` | normativo-vivo | instrucciones de Copilot para entrar en WAOS y respetar los límites de herramientas | mantener alineado con AGENTS.md y docs/AGENT_OS/README.md | 2026-12-04 |
| `AGENTS.md` | normativo-vivo | punto de entrada para agentes de código, preflight WAOS y límites de ejecución | mantener sincronizado con Prompt Control Total y las protecciones de rama | 2026-12-04 |
| `Horas/trabajo.md` | operativo-vivo | registro de horas y scorecard fechado; evidencia de actividad, no estado autoritativo de tareas | conservar como registro; no inferir aceptación de producto ni release | 2026-11-29 |
| `WHETZY_AXIOM_INSPIRED_ASSURANCE_METHOD.md` | auditoría-viva | método AXIOM adaptado a Whetzy, gates, revisión adversaria y evidencia | mantener los gates; actualizar solo con resultados exact-SHA | 2026-12-04 |
| `docs/AGENT_OS/GENERATION_1_EXPANSION.md` | histórico | registro fechado del alcance y la implementación de la expansión WAOS de generación 1 | preservar como historial; consultar estado actual en PR y CI exact-SHA | 2026-12-04 |
| `docs/AGENT_OS/README.md` | referencia-viva | arquitectura, uso, generaciones y límites del sistema de operación de prompts WAOS | actualizar con versiones, evidencia exact-SHA y controles vigentes | 2026-12-04 |
| `docs/FINAL_EXECUTION_PROTOCOL.md` | normativo-vivo | orden de ejecución no destructiva, estados de evidencia, release gates y boundary Whetzy–WI | se queda; norma de ejecución en la rama #489 | 2026-11-29 |
| `docs/PRODUCT_INVARIANTS.md` | referencia-viva | reglas no negociables de producto, academia, pagos, seguridad y privacidad mapeadas a código/evidencia | se queda; actualizar por invariant ID y SHA | 2026-11-29 |
| `docs/UX_ACCEPTANCE_GATES.md` | referencia-viva | journeys, estados, responsive, WCAG 2.2 AA, rendimiento e investigación de usuario | se queda; criterios de aceptación, no pruebas pasadas | 2026-11-29 |
| `docs/TECHNICAL_DEBT_REGISTER_2026-11-29.md` | referencia-viva | deuda priorizada con severidad, evidencia, responsable, dependencia y criterio de cierre | se queda; actualizar con evidencia de resolución | 2026-11-29 |
| `docs/CONTINUITY_2026-11-29_API_WORKER.md` | referencia-viva | continuidad técnica de deadlines API, ownership de jobs, CI y límites de validación | se mantiene como handoff fechado; registrar pruebas solo cuando estén ejecutadas | 2026-11-29 |
| `docs/archive/COMPETITIVE_RESEARCH.md` | obsoleto | investigación de 8 plataformas del 2026-09-23, sin referencias; la sustituye docs/COMPETENCIA.md (URL y fecha) | archivado el 2026-10-01 | 2026-09-23 |
| `docs/archive/EVALUACION_COMPLETA_WHETZY.md` | histórico | evaluación fechada con notas «Superado»; no manda | archivado el 2026-10-01 (histórico, sin referencias vivas) | 2026-09-30 |
| `README.md` | referencia-viva | presentación del repo (raíz) | se queda | 2026-11-29 |
| `WHETZY_ACADEMIC_ENGINE.md` | referencia-viva | documentación integral del 2026-11-02: academic engine | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_API_AND_INTEGRATIONS.md` | referencia-viva | documentación integral del 2026-11-02: api and integrations | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_ARCHITECTURE.md` | referencia-viva | documentación integral del 2026-11-02: architecture | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_AUTOMATIONS_AND_JOBS.md` | referencia-viva | documentación integral del 2026-11-02: automations and jobs | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_BACKEND_MAP.md` | referencia-viva | documentación integral del 2026-11-02: backend map | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_BUSINESS_LOGIC.md` | referencia-viva | documentación integral del 2026-11-02: business logic | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md` | referencia-viva | punto de entrada de la documentación integral del 2026-11-02 (mapa de documentos, glosario, método de verificación) | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_DATABASE_AND_MIGRATIONS.md` | referencia-viva | documentación integral del 2026-11-02: database and migrations | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_DECISIONS_AND_PENDING_WORK.md` | referencia-viva | documentación integral del 2026-11-02: decisions and pending work | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_DEPLOYMENT_AND_RECOVERY.md` | referencia-viva | documentación integral del 2026-11-02: deployment and recovery | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_DUPLICATION_AND_DEAD_CODE.md` | referencia-viva | documentación integral del 2026-11-02: duplication and dead code | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_FRONTEND_MAP.md` | referencia-viva | documentación integral del 2026-11-02: frontend map | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_GITHUB_DEPLOYMENT_ORDER.md` | referencia-viva | orden de integración de las ramas de la auditoría, puertas, verificaciones y recuperación | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_NEXT_AI_HANDOFF.md` | referencia-viva | traspaso a la siguiente IA: qué hacer primero, qué no repetir, trampas del entorno | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_OPEN_RISKS.md` | referencia-viva | documentación integral del 2026-11-02: open risks | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_SECURITY_AUDIT.md` | referencia-viva | documentación integral del 2026-11-02: security audit | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_SESSION_AND_BRANCH_INVENTORY.md` | referencia-viva | inventario de sesiones, 297 ramas y PR, con registro de cierre del 2026-11-02 | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_SCORECARD.md` | referencia-viva | inventario consolidado v2 (129 evaluables) con capas de implementación, verificación y operación | se queda; se repuntúa citando evidencia | 2026-11-29 |
| `WHETZY_EXECUTIVE_DIAGNOSIS.md` | referencia-viva | diagnóstico técnico y operativo v2: evolución, bloqueos, prioridades | se queda | 2026-11-29 |
| `WHETZY_HISTORICAL_DISCREPANCIES.md` | referencia-viva | registro de discrepancias históricas con su estado | se queda; solo se añaden filas | 2026-11-02 |
| `WHETZY_ASSURANCE_DIMENSIONS_121_160.md` | referencia-viva | PROPUESTA: contraste de las dimensiones 121–160 con las 120 y criterios de aceptación | se queda; referencia del análisis, sin implementación | 2026-11-29 |
| `WHETZY_ASSURANCE_FRAMEWORK.md` | referencia-viva | PROPUESTA: diseño del sistema de aseguramiento con evidencia reproducible e integración en el Command Center | se queda; referencia del análisis, sin implementación | 2026-11-29 |
| `WHETZY_DATA_RETENTION_MATRIX_2026-11-29.md` | referencia-viva | auditoría técnica de exportación, purga, retención y brechas multi-sistema; sin plazos legales inventados | se queda; requiere decisiones RET-01–RET-08 y revisión legal | 2026-11-29 |
| `WHETZY_TESTING_AND_QUALITY.md` | referencia-viva | documentación integral del 2026-11-02: testing and quality | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-29 |
| `WHETZY_MASTER_AUDIT_REPORT.md` | referencia-viva | informe maestro de auditoría v3 sobre `aa551c80`: puerta de lanzamiento, cola del dueño, S-*, Pg-*, ramas y evidencias | se queda; es evidencia fechada del 2026-11-06, no sustituye a los demás `WHETZY_*.md` | 2026-11-29 |
| `frontend/ios/App/CapApp-SPM/README.md` | referencia-viva | lo genera `npx cap add ios` (Capacitor 8): paquete SPM de los plugins; no se edita a mano | se queda (generado) | 2026-10-20 |
| `docs/archive/SERIE_28_STATUS.md` | obsoleto | estado de la serie 28 del 2026-09-19; ADR-48 archiva los SERIE*_STATUS y el ledger es el único plan | archivado el 2026-10-01 | 2026-09-23 |
| `docs/archive/IMPLEMENTATION_GUIDE_22_6.md` | referencia-viva | guía de integración de 22.6 (rate limit, paginación, caché, jobs) | archivado el 2026-10-01: su lista de 13 tareas sigue sin marcar aunque varias existen (worker de jobs, docs que pedía crear) | 2026-09-23 |
| `content/_quarantine/README.md` | normativo-vivo | regla de la carpeta en cuarentena (no se carga ni se mide) | se queda | 2026-09-23 |
| `docs/legal/affiliation_dossier_en.md` | legal | textos comerciales/contractuales (afiliación, piloto B2B, créditos, instructores) | movido desde `content/legal/` el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/legal/affiliation_dossier_es.md` | legal | textos comerciales/contractuales (afiliación, piloto B2B, créditos, instructores) | movido desde `content/legal/` el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/legal/b2b_pilot_offer_en.md` | legal | textos comerciales/contractuales (afiliación, piloto B2B, créditos, instructores) | movido desde `content/legal/` el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/legal/b2b_pilot_offer_es.md` | legal | textos comerciales/contractuales (afiliación, piloto B2B, créditos, instructores) | movido desde `content/legal/` el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/legal/credits_terms_en.md` | legal | textos comerciales/contractuales (afiliación, piloto B2B, créditos, instructores) | movido desde `content/legal/` el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/legal/credits_terms_es.md` | legal | textos comerciales/contractuales (afiliación, piloto B2B, créditos, instructores) | movido desde `content/legal/` el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/legal/instructor_recruitment_kit_en.md` | legal | textos comerciales/contractuales (afiliación, piloto B2B, créditos, instructores) | movido desde `content/legal/` el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/legal/instructor_recruitment_kit_es.md` | legal | textos comerciales/contractuales (afiliación, piloto B2B, créditos, instructores) | movido desde `content/legal/` el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/archive/detallessesionultima.md` | histórico | volcado de la sesión 2026-09-29/30 pedido por el dueño | archivado el 2026-10-01 | 2026-09-30 |
| `docs/archive/frontend-README-plantilla-vite.md` | obsoleto | plantilla de Vite («React + TypeScript + Vite»): no describe el frontend de Whetzy | archivado el 2026-10-01 | 2026-09-23 |
| `docs/legal/antifraud-legal-basis.md` | legal | borradores legales de la raíz (el README de docs/ dice que no mandan) | movido desde `legal/` (raíz) el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/legal/dmca-policy.md` | legal | borradores legales de la raíz (el README de docs/ dice que no mandan) | movido desde `legal/` (raíz) el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/archive/legal-borradores/raiz-dpa-template.md` | legal | borradores legales de la raíz (el README de docs/ dice que no mandan) | archivado el 2026-10-01: duplicado de `docs/legal/dpa.{es,en}.md` (ADR-55) | 2026-09-26 |
| `docs/archive/legal-borradores/raiz-privacy-policy.md` | legal | borradores legales de la raíz (el README de docs/ dice que no mandan) | archivado el 2026-10-01: duplicado de lo publicado (ADR-55) | 2026-09-26 |
| `docs/legal/security-breach-procedure.md` | legal | borradores legales de la raíz (el README de docs/ dice que no mandan) | movido desde `legal/` (raíz) el 2026-10-01 (ADR-55) | 2026-09-26 |
| `docs/archive/legal-borradores/raiz-terms-of-service.md` | legal | borradores legales de la raíz (el README de docs/ dice que no mandan) | archivado el 2026-10-01: duplicado de lo publicado (ADR-55) | 2026-09-26 |
| `scripts/content_qa/README.md` | referencia-viva | herramientas de QA de contenido | se queda | 2026-09-26 |
| `scripts/integracion/README.md` | referencia-viva | integrar varios PR en uno solo sin Claude: receta, qué resuelve solo y qué no | se queda | 2026-11-08 |
| `content/blog/README.md` | referencia-viva | cómo se publica el blog `/blog` ES/EN (26.9); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `content/blog/en/how-whetzy-adapts.md` | referencia-viva | artículo publicado del blog (26.9/27.10); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `content/blog/en/from-0-to-10000-questions.md` | referencia-viva | artículo publicado del blog (26.9/27.10); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `content/blog/en/honest-comparison.md` | referencia-viva | artículo publicado del blog (26.9/27.10); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `content/blog/en/reviews-at-the-right-time.md` | referencia-viva | artículo publicado del blog (26.9/27.10); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `content/blog/es/comparativa-honesta.md` | referencia-viva | artículo publicado del blog (26.9/27.10); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `content/blog/es/de-0-a-10000-preguntas.md` | referencia-viva | artículo publicado del blog (26.9/27.10); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `content/blog/es/repasos-en-el-momento-justo.md` | referencia-viva | artículo publicado del blog (26.9/27.10); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `content/blog/es/como-se-adapta-whetzy.md` | referencia-viva | artículo publicado del blog (26.9/27.10); dueño S6 | se queda; hechos con aviso en #89 | 2026-10-03 |
| `design/iconos/PROCEDENCIA.md` | referencia-viva | procedencia de los iconos propios generados con IA: los neón de ChatGPT en WebP (53.2) y, como histórico, los de Canva; cómo se regeneran | se queda | 2026-10-30 |
| `docs/design/neon/README.md` | referencia-viva | maquetas «neón» del dueño (ChatGPT, 2026-10-30): cuál manda en cada oleada de la serie 53 y qué no se copia | se queda hasta cerrar la serie 53 | 2026-10-30 |
| `docs/design/neon/v3/README.md` | referencia-viva | maquetas v3 (escritorio y bibliotecas, 2026-10-31/11-02): decisiones del dueño del 2026-11-06 y reparto de piezas por pantalla con rutas comprobadas | se queda hasta cerrar la serie 53 | 2026-11-06 |
| `docs/IMPLEMENTATION_MASTER_PLAN.md` | normativo-vivo | índice de la serie 55 (Whetzy 2036): capacidades, dependencias y definición de DONE; el estado vive en el ledger | se queda hasta cerrar la serie | 2026-11-29 |
| `marketing/reel-v3/README.md` | referencia-viva | reel de marketing v3 (certificación, voz Piper, subtítulos): cómo regenerarlo con un comando, qué hay y licencias | se queda mientras se use el vídeo | 2026-10-30 |
| `marketing/reel-v4/README.md` | referencia-viva | reel de marketing v4 «El requisito» (40 s y 15 s, voz Kokoro, Valeria): cómo regenerarlo, verificación, decisiones y licencias | se queda mientras se use el vídeo | 2026-10-30 |
| `design/brand/README.md` | referencia-viva | marca: logo y colores (#197) | se queda | 2026-10-13 |
| `design/mascota/BRIEF.md` | referencia-viva | brief de la mascota para un ilustrador (ADR-67 D2) y tres direcciones bocetadas con IA | se queda hasta que el dueño tenga el diseño final | 2026-10-19 |
| `design/v2/GUIA.md` | referencia-viva | guía visual v2 de la app | se queda | 2026-10-13 |
| `design/v2/brief-msg1.md` | histórico | brief de diseño enviado a la herramienta de diseño, fechado | se queda; no se reescribe | 2026-10-01 |
| `design/v2/brief-msg2.md` | histórico | brief de diseño enviado a la herramienta de diseño, fechado | se queda; no se reescribe | 2026-10-01 |
| `scripts/content_qa/reservadas_37_24/README.md` | referencia-viva | estado y cómo retomar las reservadas de 37.24 | se queda; dueño de contenido | 2026-10-13 |
| `scripts/content_qa/known_defects/README.md` | referencia-viva | banco de defectos conocidos de los lotes 3 y 4 de ADR-85, para medir revisores | se queda; dueño de contenido | 2026-10-31 |

## `docs/` — vivos

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/archive/25.0-planning.md` | obsoleto | marcado SUPERADO (ADR-48); se conservaba solo por un test de tests/ (raíz) que pytest no recoge | archivado el 2026-10-01; ruta del test actualizada | 2026-09-30 |
| `docs/archive/32_0_response_inventory.md` | histórico | inventario de datos por respuesta de la tarea 32.0 (2026-09-26), sin referencias | archivado el 2026-10-01 | 2026-09-26 |
| `docs/API.md` | referencia-viva | referencia de la API | se queda [sin verificar] ruta a ruta contra openapi.json | 2026-11-29 |
| `docs/ARCHITECTURE.md` | referencia-viva | arquitectura del sistema | se queda [sin verificar] frase a frase | 2026-11-29 |
| `docs/archive/AUDITORIA_EXTERNA_2026-09-19.md` | histórico | foto del 2026-09-19; dice que el CI nunca ha corrido, falso desde el 2026-10-01 (H.13 resuelto) | archivado el 2026-10-01; CLAUDE.md y capacity.md apuntan a archive/ | 2026-09-25 |
| `docs/AUTONOMOUS_STATE.md` | normativo-vivo | ledger, fuente de verdad (ADR-40); ledger.py check | se queda | 2026-09-30 |
| `docs/archive/BALANCE-12-DIAS.md` | histórico | balance narrativo escrito el 2026-09-20 («no es un plan ni un informe de estado») | archivado el 2026-10-01 | 2026-09-23 |
| `docs/CATALOGO_MAESTRO.md` | normativo-vivo | alcance del producto; ADR-54 en #51/#52 | se queda | 2026-11-29 |
| `docs/PLAN_BACKOFFICE.md` | normativo-vivo | plan del dueño del 2026-10-17: back-office de soporte (búsqueda, ficha, 5 acciones, registro de administración); serie 44, tras la 43 | se queda | 2026-11-29 |
| `docs/PLAN_CONTENIDO.md` | normativo-vivo | método de autoría desde la fuente, piloto 37.25, orden y organización (ADR-59) | se queda | 2026-11-29 |
| `docs/COMMAND_CENTER.md` | referencia-viva | arquitectura del Command Center (`/admin`), mapa de pestañas a módulos, defectos de la Fase 0 y plan del Content Studio | se queda | 2026-11-29 |
| `docs/PLAN_CORREO_ALTA.md` | normativo-vivo | plan del dueño del 2026-10-17: alta con correo (idioma de la cuenta, un solo correo, franja «verifica tu correo», página de verificación); serie 45, tras la 43 y antes de la 44 | se queda | 2026-10-17 |
| `docs/PLAN_UI_AVANZADA.md` | normativo-vivo | plan del dueño del 2026-10-17: interfaz y experiencia al nivel de Brilliant/Duolingo (feedback del quiz, haptics y sonido opt-in, widgets 40.1–40.4, tutor 40.5–40.6, tokens únicos, regresión visual, medición); serie 46, tras la 45 | se queda | 2026-11-29 |
| `docs/PROMPT_UI_AVANZADA.md` | normativo-vivo | prompt literal de la serie 46 para la sesión que la ejecuta; pasa a archive/ al cerrar la serie | se queda | 2026-11-29 |
| `docs/PLAN_MAESTRO.md` | normativo-vivo | norte del producto: tesis, flujos por actor, arquitectura, oleadas A–H con criterio de salida, cola del dueño (aprobado 2026-10-04) | se queda | 2026-11-29 |
| `docs/WHETZY2036_OLEADA1.md` | normativo-vivo | registro de estado de la oleada 1 WHETZY 2036 del 2026-11-01 (Fase 0 + P0 + P1): estado por bloque con su evidencia, riesgos al desplegar y decisiones del dueño; no es plan maestro, el índice es el de #390; las filas del ledger mandan | se queda | 2026-11-01 |
| `docs/CIERRE_2026-09-30.md` | referencia-viva | registro de la pausa (levantada el 2026-10-01, ADR-56); §2 scorecard y §7 trampas del entorno; check_docs [11] | se queda | 2026-09-30 |
| `docs/COMPETENCIA.md` | referencia-viva | mercado con URL y fecha | se queda | 2026-11-29 |
| `docs/CONECTORES.md` | normativo-vivo | qué servicios externos toca una sesión y con qué permiso | se queda | 2026-11-29 |
| `docs/DECISIONS.md` | normativo-vivo | ADR; solo se añade al final | se queda (6.4: 0 enlaces rotos) | 2026-09-30 |
| `docs/DISTRIBUCION.md` | normativo-vivo | plan de distribución («manda» sobre distribución) | se queda | 2026-11-29 |
| `docs/ECONOMIA.md` | normativo-vivo | economía de créditos («manda»); check_docs [9] la contrasta con credits.json | se queda | 2026-11-29 |
| `docs/INVENTARIO_DOCS.md` | normativo-vivo | este inventario; check_docs [12] | nuevo | 2026-11-29 |
| `docs/LANZAMIENTO_PILOTO.md` | normativo-vivo | kit del piloto de 20-50 personas (fila 31.8, #50); llegó a `master` después de la primera versión de este inventario | se queda | 2026-11-29 |
| `docs/MARKETPLACE.md` | referencia-viva | spec del marketplace (serie 28) | se queda | 2026-11-29 |
| `docs/ORCHESTRATOR.md` | normativo-vivo | prompt operativo; check_docs [11] | se queda | 2026-11-29 |
| `docs/PLAN_EXPERIENCIA.md` | referencia-viva | spec de la serie 40 | se queda | 2026-11-29 |
| `docs/archive/PROMPT_CIERRE_2026-09-30.md` | histórico | prompt de un solo uso para cerrar el #34, ya ejecutado (#34 fusionado el 2026-10-01) | archivado el 2026-10-01 | 2026-09-30 |
| `docs/PROMPT_CONTROL_TOTAL.md` | normativo-vivo | prompt de arranque con control total | se queda; ruta de i18n-audit actualizada | 2026-11-29 |
| `docs/PLAN_ULTRACODE.md` | normativo-vivo | plan del dueño del 2026-10-16: Oleada 0 (documentación) y oleadas 1-9 de código, sin contenido; series 41 y 42 | se queda; las oleadas ya hechas en `master` las marca su §0 | 2026-10-16 |
| `docs/PLAN_FLUJO_ALUMNO.md` | normativo-vivo | anexo del dueño del 2026-10-17: flujo del alumno listo para pruebas (serie 43, ADR-65) | se queda | 2026-11-29 |
| `docs/PROTOCOLO_VERIFICACION.md` | normativo-vivo | protocolo de verificación | se queda | 2026-11-29 |
| `docs/README.md` | normativo-vivo | índice de documentos vivos | se queda; filas de los archivados actualizadas | 2026-11-29 |
| `docs/RELEASE.md` | normativo-vivo | guía de release | se queda [sin verificar] paso a paso | 2026-11-29 |
| `docs/RUNBOOK.md` | normativo-vivo | operación: despliegue, migraciones, backup | se queda [sin verificar] comando a comando | 2026-11-29 |
| `docs/SEGMENTOS.md` | referencia-viva | segmentos y personas | se queda | 2026-11-29 |
| `docs/STORE_LISTING.md` | referencia-viva | ficha de tienda consolidada (iOS + Android), citada por el ledger | se queda | 2026-09-30 |
| `docs/ab-framework.md` | referencia-viva | framework A/B (24.14) | se queda [sin verificar] | 2026-11-29 |
| `docs/capacity.md` | referencia-viva | capacidad y escalado a coste cero (22.6) | se queda [sin verificar]; ruta de AUDITORIA_EXTERNA actualizada | 2026-11-29 |
| `docs/cloudflare-config.md` | referencia-viva | configuración de Cloudflare free tier (22.5) | se queda [sin verificar] contra el panel | 2026-09-23 |
| `docs/competitive-teardown.md` | referencia-viva | marcador competitivo con pesos fijos; §14 histórico desde #52 | se queda | 2026-11-29 |
| `docs/restore_log.md` | referencia-viva | registro del simulacro de restauración; lo escribe scripts/db_restore_test.sh | se queda | 2026-09-26 |
| `docs/supply-chain.md` | referencia-viva | seguridad de la cadena de suministro (22.4) | se queda [sin verificar] | 2026-11-29 |
| `docs/ESTADO_AUTOMATICO.md` | referencia-viva | informe de estado automático (`scripts/estado.py`), dónde programarlo y foto de las sesiones del 2026-10-05 | se queda | 2026-10-05 |
| `docs/SESIONES.md` | normativo-vivo | sesiones en paralelo S1–S6: qué ficheros escribe cada una (bus #89) | se queda | 2026-10-04 |
| `docs/STATUS.md` | histórico | registro por sesión; no se reescribe hacia atrás (solo se añaden entradas) | se queda | 2026-09-30 |
| `docs/CHANGELOG.md` | histórico | cambios por versión, ES y EN; solo se añaden entradas | se queda | 2026-10-01 |

## `docs/` — subcarpetas

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/analisis-estrategico/README.md` | referencia-viva | análisis de la sesión bf, no normativo (lo dice su README) | se queda | 2026-11-29 |
| `docs/design/admin-spec.md` | referencia-viva | spec del panel de admin (22.1) | se queda [sin verificar] | 2026-11-29 |
| `docs/design/auth-hardening.md` | referencia-viva | spec de endurecimiento de auth (22.3, DONE) | se queda [sin verificar] | 2026-11-29 |
| `docs/design/decisiones-24.0.md` | referencia-viva | decisiones de identidad visual 24.0/24.1 | se queda | 2026-09-25 |
| `docs/archive/i18n-audit.md` | histórico | auditoría i18n del 2026-09-19, marcada «Histórico» por ella misma | archivado el 2026-10-01 | 2026-09-25 |
| `docs/design/identidad.md` | referencia-viva | guía de tokens de diseño (24.1) | se queda | 2026-09-28 |
| `docs/design/threat-model-stride.md` | referencia-viva | modelo de amenazas STRIDE (2026-09-23) | se queda [sin verificar] | 2026-11-29 |
| `docs/distribucion-assets/CANAL_ES_CHECKLIST.md` | referencia-viva | material de distribución (guiones, códigos de campaña, checklist del canal ES) | se queda | 2026-09-25 |
| `docs/archive/CRITERIOS_ACEPTACION_26.md` | obsoleto | una sola línea («scaffolding ready»): no describe nada | archivado el 2026-10-01 | 2026-09-23 |
| `docs/distribucion-assets/campaign-codes.md` | referencia-viva | material de distribución (guiones, códigos de campaña, checklist del canal ES) | se queda | 2026-09-23 |
| `docs/distribucion-assets/guiones/motor-en.md` | referencia-viva | material de distribución (guiones, códigos de campaña, checklist del canal ES) | se queda | 2026-09-23 |
| `docs/distribucion-assets/guiones/motor-es.md` | referencia-viva | material de distribución (guiones, códigos de campaña, checklist del canal ES) | se queda | 2026-09-23 |
| `docs/distribucion-assets/guiones/producto-en.md` | referencia-viva | material de distribución (guiones, códigos de campaña, checklist del canal ES) | se queda | 2026-09-23 |
| `docs/distribucion-assets/guiones/producto-es.md` | referencia-viva | material de distribución (guiones, códigos de campaña, checklist del canal ES) | se queda | 2026-09-23 |
| `docs/distribucion-assets/guiones/short-en.md` | referencia-viva | material de distribución (guiones, códigos de campaña, checklist del canal ES) | se queda | 2026-09-30 |
| `docs/distribucion-assets/guiones/short-es.md` | referencia-viva | material de distribución (guiones, códigos de campaña, checklist del canal ES) | se queda | 2026-09-30 |
| `docs/archive/incidents-postmortem-template.md` | referencia-viva | respuesta a incidentes (22.7) y plantilla de post-mortem | archivado el 2026-10-01: RUNBOOK.md ya trae su plantilla; esta tenía un ejemplo con 50k usuarios inventados | 2026-09-25 |
| `docs/archive/incidents-runbook.md` | referencia-viva | respuesta a incidentes (22.7) y plantilla de post-mortem | archivado el 2026-10-01: describe Slack, PagerDuty, guardias e Instatus que no existen; RUNBOOK.md § Incident Management es la fuente única | 2026-09-23 |
| `docs/archive/24-12-implementation.md` | obsoleto | dice «Commit: Pendiente»; 24.12 está DONE (c912713, LEDGER_HISTORY) | archivado el 2026-10-01 | 2026-09-23 |
| `docs/store/android/listing.md` | referencia-viva | ficha de Google Play (23.3), contraparte de `ios/listing.md` — mismo copy; gráfico destacado en `screenshots/android-feature-graphic/` | se queda | 2026-10-02 |
| `docs/store/app-store-review-checklist.md` | referencia-viva | fichas y checklists de tiendas | se queda | 2026-09-30 |
| `docs/store/ios/listing.md` | referencia-viva | fichas y checklists de tiendas | se queda | 2026-09-30 |
| `docs/store/play-store-data-safety.md` | referencia-viva | fichas y checklists de tiendas | se queda | 2026-09-30 |
| `docs/store/screenshots/README.md` | referencia-viva | capturas de iPhone, iPad y Google Play y gráfico destacado (ADR-77): tamaños y cómo regenerarlas | se queda | 2026-10-26 |
| `docs/distribucion-assets/show-hn/en.md` | referencia-viva | kit de Show HN en inglés (27.1) — texto, sin publicar | se queda | 2026-10-02 |
| `docs/distribucion-assets/show-hn/es.md` | referencia-viva | adaptación en español del mismo kit para foros hispanos (26.6; HN no acepta español) | se queda | 2026-10-02 |
| `docs/distribucion-assets/product-hunt/kit.md` | referencia-viva | kit de lanzamiento de Product Hunt (27.4) — tagline, checklist, sin la lista de upvoters (personas reales, solo el dueño) | se queda | 2026-10-02 |
| `docs/distribucion-assets/prs-repos-externos/free-programming-books.md` | referencia-viva | texto de PR a EbookFoundation/free-programming-books (26.2), sin abrirlo — incluye el riesgo de rechazo por su regla "solo gratis" | se queda | 2026-10-02 |
| `docs/distribucion-assets/prs-repos-externos/coding-interview-university.md` | referencia-viva | texto de PR a jwasham/coding-interview-university (27.3), sin abrirlo; recomienda NO abrir el de system-design-primer (no hay sitio honesto donde insertarlo) | se queda | 2026-10-02 |
| `docs/distribucion-assets/universidades/email-template.md` | referencia-viva | plantilla de email a universidades LATAM (26.3) ES+EN, sin lista de contactos personales | se queda | 2026-10-02 |
| `docs/support/response-templates-en.md` | referencia-viva | plantillas de respuesta de soporte ES/EN | se queda | 2026-09-23 |
| `docs/support/response-templates-es.md` | referencia-viva | plantillas de respuesta de soporte ES/EN | se queda | 2026-09-23 |
| `docs/ui-snapshots/34-cierre/README.md` | histórico | evidencia de capturas de 34.3 (`/_ui`), 34.6 y 34.7 (ES/EN, 390 y 1280 px, backend real) y de la auditoría de datos inventados | se queda (junto a sus PNG) | 2026-10-24 |
| `docs/ui-snapshots/52.0-direccion/README.md` | referencia-viva | maquetas de la dirección 52.0 (10 pantallas, las 27 restantes y la landing), aprobadas por el dueño (ADR-82): mandan sobre las filas 52.1–52.7 | se queda hasta cerrar la serie 52 | 2026-10-28 |
| `docs/ui-snapshots/52.3.0/README.md` | histórico | evidencia de 52.3.0: el marco común (barra de cristal, barra inferior sólida, Card sin borde) y la regeneración declarada de 32 de 64 capturas | se queda (junto a su PNG) | 2026-10-28 |
| `docs/ui-snapshots/46.1/README.md` | histórico | evidencia de capturas de la fila 46.1 (respuesta del quiz con la animación dentro de la tarjeta) | se queda (junto a sus PNG) | 2026-10-18 |
| `docs/ui-snapshots/46.2/README.md` | histórico | evidencia de capturas de la fila 46.2 (interruptores de sonido y vibración en Perfil) | se queda (junto a sus PNG) | 2026-10-18 |
| `docs/ui-snapshots/46.3b/README.md` | histórico | evidencia de capturas de la fila 46.3b (misión completada en Hoy, celebrada una vez) | se queda (junto a sus PNG) | 2026-10-18 |
| `docs/ui-snapshots/46.3a/README.md` | histórico | evidencia de capturas de la fila 46.3a (estados comunes con tokens `--le-*`, hover de «Reintentar» en modo claro) | se queda (junto a sus PNG) | 2026-10-18 |
| `docs/ui-snapshots/46.7/README.md` | histórico | evidencia de capturas de la fila 46.7 (una ceremonia por sesión y el resto como tarjetas) | se queda (junto a sus PNG) | 2026-10-18 |
| `docs/ui-snapshots/44.3/README.md` | histórico | evidencia de capturas de la fila 44.3 (pestaña «Usuarios» del back-office: ficha y diálogo de regalar plan) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.12/README.md` | histórico | evidencia de capturas de la fila 46.12 (Hoy cuenta misiones y rutas desde la última visita) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/hoy-por-dominios/README.md` | histórico | antes y después del bloque de Hoy que sustituye a «Tu territorio» por el resumen por dominio o módulo (2026-10-26) | se queda (junto a sus PNG) | 2026-10-26 |
| `docs/ui-snapshots/hoy-una-accion/README.md` | histórico | antes y después de Hoy con una sola acción, «Tu estado» plegado y la tira de racha y misiones (ADR-75, 2026-10-26) | se queda (junto a sus PNG) | 2026-10-26 |
| `docs/ui-snapshots/tipografia/README.md` | histórico | antes y después de la pasada de tipografía: escala de tokens, suelo de 11 px y cuerpo a 15 px en el móvil (ADR-79, 2026-10-26) | se queda (junto a sus PNG) | 2026-10-26 |
| `docs/ui-snapshots/landing-evidencia/README.md` | histórico | antes y después de la landing sobre Evidencia: titular, botón principal con la prueba de nivel y demo con una pregunta real (ADR-80 §E, 2026-10-26) | se queda (junto a sus PNG) | 2026-10-26 |
| `docs/ui-snapshots/46.7b/README.md` | histórico | evidencia de capturas de la fila 46.7b (recuento del resumen de sesión, saltable, y la versión con movimiento reducido) | se queda (junto a sus PNG) | 2026-10-19 |
| `docs/ui-snapshots/landing-ola2/README.md` | histórico | evidencia de la landing de la ola 2: banderas en SVG, contenedor de 80rem, JSON-LD y tabla comparativa con foco; axe 0 | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/auth-ola2/README.md` | histórico | evidencia de /auth en la ola 2: Apple y Google antes del formulario con colores de marca, enlaces legales y tuteo; axe 0 | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/catalogo-campos/README.md` | histórico | evidencia del catálogo por los cinco campos del onboarding, combinado con Aprender/Certificaciones; axe 0 | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/tutor-modos/README.md` | histórico | evidencia del tutor por modos (¿Por qué?, ¿Cómo?, A fondo solo Pro Max) y del contraste del aviso info; axe 0 | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/46.3c/README.md` | histórico | evidencia de capturas de la fila 46.3c (prueba de nivel en el onboarding y «Tu mayor palanca» como primera tarjeta de Hoy) | se queda (junto a sus PNG) | 2026-10-19 |
| `docs/ui-snapshots/46.10/README.md` | histórico | evidencia de capturas de la fila 46.10 (la opción late o tiembla y el «+XP» vuela al marcador) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.11/README.md` | histórico | evidencia de capturas de la fila 46.11 (la llama de la racha en tres tamaños y el escudo del comodín) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.13/README.md` | histórico | evidencia de capturas de la fila 46.13 (Liga y Preparación escalonadas, sin ceremonia de ascenso) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.14/README.md` | histórico | evidencia de capturas de la fila 46.14 (esqueletos de carga y su CLS medido) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.15a/README.md` | histórico | evidencia de capturas de la fila 46.15 bloque A (error que tiembla, check dibujado, pasos del alta, contraste del error de Auth) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.15b/README.md` | histórico | evidencia de capturas de la fila 46.15 bloque B (copiar el ejemplo, banda que sube en Rutas, paso de proyecto aceptado) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.15c/README.md` | histórico | evidencia de capturas de la fila 46.15 bloque C (reloj de examen a 5 minutos, veredicto, desenlace del duelo) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.15d/README.md` | histórico | evidencia de capturas de la fila 46.15 bloque D (insignia nueva, barras que crecen, listas escalonadas, sello del certificado) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.15e/README.md` | histórico | evidencia de capturas de la fila 46.15 bloque E (catálogo escalonado; éxito del checkout solo con el servidor) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/46.15f/README.md` | histórico | evidencia de capturas de la fila 46.15 cierre (tabla de §7.5 rehecha a 390 px; check de Restablecer, páginas sueltas con transición) | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/46.4/README.md` | histórico | evidencia de capturas de la fila 46.4 (un solo sistema de tokens: antes/después de migrar `--color-*` a `--le-*`) | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/certificado-idioma/README.md` | histórico | evidencia del certificado público (y legales) en el idioma del visitante sin cuenta | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/editor-contraste/README.md` | histórico | evidencia del tema propio del editor de código: cada token a ≥ 4,5:1 y axe sin excluir Monaco | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/ui-snapshots/legal-prerender/README.md` | histórico | evidencia de /terms, /privacy y /refund pre-renderizadas (revisión de dominio de Paddle) y axe 0 | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/checkout-rediseno/README.md` | histórico | evidencia del rediseño de /checkout: plan, precio, selector, confianza y errores en palabras; axe 0 | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/46.6/README.md` | histórico | evidencia de la encuesta de la primera sesión (46.6): tres respuestas cerradas, sin usuario, una vez por navegador; axe 0 | se queda (junto a sus PNG) | 2026-10-21 |
| `docs/ui-snapshots/duelo-grabado/README.md` | histórico | evidencia del duelo con la partida grabada del rival (acierto y tiempo tras cada pregunta) | se queda (junto a sus PNG) | 2026-10-20 |
| `docs/MAPA_PRODUCTO.md` | referencia-viva | inventario de rutas, pantallas y subvistas con el documento que especifica cada una y sus huecos; `check_docs.py` exige que nombre todo lo que existe | se queda | 2026-11-29 |
| `docs/ml/rag_scaling_39_32.md` | referencia-viva | 39.32: por qué `test_rag_self_retrieval` era O(N²) y las cifras reales antes/después del índice invertido + muestra fija en `RAGIndex.retrieve()` | se queda | 2026-11-29 |
| `docs/ml/beta_binomial_calibration_14_8.md` | referencia-viva | 14.8: validación por simulación (recuperación de parámetros + curva de calibración + Brier score) del predictor beta-binomial de aprobado, con datos simulados mientras H.10 bloquea los reales | se queda | 2026-11-29 |
| `docs/ml/irt_calibration_14_10.md` | referencia-viva | 14.10: calibración JMLE de dificultad/discriminación de ítems IRT validada por simulación (recuperación de parámetros), el bug de `OverflowError` en `fisher_information` que encontró, y por qué `update_ability` no sirve para recalcular una historia completa | se queda | 2026-11-29 |
| `docs/ml/ab_bkt_vs_dkt_32_2.md` | referencia-viva | 32.2: diseño del experimento A/B BKT vs DKT (framework 24.14, regla de adopción literal del ledger) y análisis de potencia (D7 y AUC, fórmula cerrada cruzada con Monte Carlo) — preparado, sin activar, bloqueado por H.10 | se queda | 2026-11-29 |
| `docs/ml/engine_sim_51_3.md` | referencia-viva | 51.2–51.3: el motor entero (Elo, BKT, FSRS, banda y prueba de nivel de producción) frente a alumnos simulados; cifras con 5 semillas, la puerta lenta y los hallazgos para 51.4 | se queda | 2026-11-29 |
| `docs/ml/domain_report_14_9.md` | referencia-viva | 14.9: la aritmética del informe de dominio verificable (N de M skills, respuestas/semanas, % a la primera) lista y probada; por qué la URL pública en sí (token + migración + endpoint) queda fuera de mi terreno, con un NECESITO a S1 | se queda | 2026-11-29 |
| `docs/ui-snapshots/34.1/README.md` | histórico | capturas aprobadas de la serie 34.1, fechadas | se queda; no se reescribe | 2026-09-28 |
| `docs/ui-snapshots/design-v2/README.md` | histórico | capturas del diseño v2, fechadas | se queda; no se reescribe | 2026-10-01 |
| `docs/analisis-estrategico/00-auditoria-e2e.html` | histórico | análisis fechado de la sesión bf (2026-09-22); sus cifras no mandan: vigente en `ECONOMIA.md` y ADR-49 | se queda con aviso; ADR-61 §8 manda archivarlo (H.54) | 2026-09-22 |
| `docs/analisis-estrategico/01-como-funciona-y-competencia.html` | histórico | análisis fechado de la sesión bf (2026-09-22); sus cifras no mandan: vigente en `ECONOMIA.md` y ADR-49 | se queda con aviso; ADR-61 §8 manda archivarlo (H.54) | 2026-09-22 |
| `docs/analisis-estrategico/02-proyeccion-ingresos-1k-20k.html` | histórico | análisis fechado de la sesión bf (2026-09-22); sus cifras no mandan: vigente en `ECONOMIA.md` y ADR-49 | se queda con aviso; ADR-61 §8 manda archivarlo (H.54) | 2026-09-22 |
| `docs/analisis-estrategico/03-hito-1M-usuarios.html` | histórico | análisis fechado de la sesión bf (2026-09-22); sus cifras no mandan: vigente en `ECONOMIA.md` y ADR-49 | se queda con aviso; ADR-61 §8 manda archivarlo (H.54) | 2026-09-22 |
| `docs/analisis-estrategico/04-coste-desbloqueo-total.html` | histórico | análisis fechado de la sesión bf (2026-09-22); sus cifras no mandan: vigente en `ECONOMIA.md` y ADR-49 | se queda con aviso; ADR-61 §8 manda archivarlo (H.54) | 2026-09-22 |

## `docs/legal/`

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/legal/H29-DECISION-LOG.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-23 |
| `docs/legal/h29-grecia-paddle-revenuecat-obligaciones.md` | legal | investigación vigente (21.1/21.2) de lo que exige operar bajo H.29 | se queda, DRAFT para H.20 | 2026-10-02 |
| `docs/legal/h20-paquete-abogado.md` | legal | índice, preguntas abiertas y riesgos por gravedad para la revisión profesional (H.20) | se queda, DRAFT | 2026-10-02 |
| `docs/legal/revision-terminos-privacidad-2026-10-04.md` | legal | 7 propuestas (Oleada 0.12/D.8) sobre contradicciones verificadas en Términos/Privacidad/Reembolsos publicados, con 2 opciones cada una | se queda, DRAFT, pendiente de NECESITO (dueño) | 2026-11-29 |
| `docs/legal/community-guidelines.es.md` | legal | texto mínimo de moderación para App Store 1.2/1.2.1 (ledger 19.11); no registrado en `scripts/check_legal_facts.py` EXPECTED_DOCS (fuera de mi terreno tocar ese script) | se queda, DRAFT sin publicar | 2026-10-02 |
| `docs/legal/community-guidelines.en.md` | legal | par EN del anterior | se queda, DRAFT sin publicar | 2026-10-02 |
| `docs/legal/README.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-11-29 |
| `docs/legal/ai-act-dsa-eaa.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-23 |
| `docs/legal/ai-notice.en.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-23 |
| `docs/legal/ai-notice.es.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-23 |
| `docs/archive/legal-borradores/cookie-policy.en.md` | legal | textos legales ES/EN | archivado el 2026-10-01: lo publicado (claves `legal.*`) manda (ADR-55) | 2026-09-23 |
| `docs/archive/legal-borradores/cookie-policy.es.md` | legal | textos legales ES/EN | archivado el 2026-10-01: lo publicado (claves `legal.*`) manda (ADR-55) | 2026-09-23 |
| `docs/legal/dpa.en.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-26 |
| `docs/legal/dpa.es.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-26 |
| `docs/legal/h21-decision.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-25 |
| `docs/legal/ip-disclaimers.en.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-23 |
| `docs/legal/ip-disclaimers.es.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-23 |
| `docs/legal/privacy-matrix.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-23 |
| `docs/archive/legal-borradores/privacy-policy.en.md` | legal | textos legales ES/EN | archivado el 2026-10-01: lo publicado (claves `legal.*`) manda (ADR-55) | 2026-09-28 |
| `docs/archive/legal-borradores/privacy-policy.es.md` | legal | textos legales ES/EN | archivado el 2026-10-01: lo publicado (claves `legal.*`) manda (ADR-55) | 2026-09-28 |
| `docs/archive/legal-borradores/refund-policy.en.md` | legal | textos legales ES/EN | archivado el 2026-10-01: lo publicado (claves `legal.*`) manda (ADR-55) | 2026-09-23 |
| `docs/archive/legal-borradores/refund-policy.es.md` | legal | textos legales ES/EN | archivado el 2026-10-01: lo publicado (claves `legal.*`) manda (ADR-55) | 2026-09-23 |
| `docs/archive/legal-borradores/terms-of-service.en.md` | legal | textos legales ES/EN | archivado el 2026-10-01: lo publicado (claves `legal.*`) manda (ADR-55) | 2026-09-23 |
| `docs/archive/legal-borradores/terms-of-service.es.md` | legal | textos legales ES/EN | archivado el 2026-10-01: lo publicado (claves `legal.*`) manda (ADR-55) | 2026-09-23 |
| `docs/legal/trademark-search.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-23 |

## `docs/archive/`

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/archive/PROMPT_SINCRONIZACION_DOCS.md` | histórico | prompt de un solo uso de la Oleada 0 (serie 41), ya ejecutado | archivado el 2026-10-16 | 2026-10-16 |
| `docs/archive/26-PLANNING.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/28-INTEGRATION.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/28-PLANNING.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/29-PLANNING.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/EXECUTION_PLAN_25-29.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/LEDGER_HISTORY.md` | histórico | archivo: no manda (README) | se queda | 2026-09-30 |
| `docs/archive/MASTER_PROMPT.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/PROMPT_DEPLOY.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/PROMPT_FASE2_CIERRE.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/PROMPT_PROD_VERIFY.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/ROADMAP_25-29.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/SERIE29_STATUS.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/SERIES_22_4_7_SUMMARY.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/SPEC_PYODIDE.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/SPEC_WEB.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/STRATEGY_MARKETPLACE_CERTS.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/VERIFICATION_CHECKLIST_FINAL.md` | histórico | archivo: no manda (README) | se queda | 2026-09-24 |
| `docs/archive/VERIFY_MASTER_PROMPT.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/VERIFY_TRACK07.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/competencia-analysis-2026-09-19.md` | histórico | archivo: no manda (README) | se queda | 2026-09-25 |
| `docs/archive/competencia-screenshots-2026-09-19/README.md` | histórico | archivo: no manda (README) | se queda | 2026-09-25 |
| `docs/archive/runbook_db_backup_restore.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/verificacion/claims-2026-09-18.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/archive/whetzy_estrategia_definitiva_v3.md` | histórico | archivo: no manda (README) | se queda | 2026-09-23 |
| `docs/AUDITORIA_CONTENIDO_2026-10-31.md` | histórico | registro fechado de la sesión de G1 y del mandato Haiku-only; no manda | se queda; decisiones pendientes del dueño en §10 | 2026-10-31 |


## Evidencias de BUILD-08 y reconciliación (cortes históricos)

Los siguientes documentos se habían quedado fuera de la tabla de inventario. Se conservan porque aportan evidencia histórica; no se convierten en fuentes normativas ni se borran por antigüedad.

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/TRANSFORMATION_RECONCILIATION_2026-11-28.md` | histórico | informe fechado de discrepancias, PRs y oleadas; no sustituye ledger ni ADR | se conserva como fotografía de auditoría; actualizar con cortes posteriores | 2026-11-29 |
| `docs/PRODUCT_TEARDOWN_AND_GAP_REGISTER_2026-11-29.md` | histórico | auditoría estática de producto, competencia, seguridad, contenido, negocio y brechas legales al HEAD `a0c14e8`; no sustituye ledger ni revisión profesional | conservar como corte fechado; convertir brechas en filas y cerrar con evidencia | 2026-11-29 |
| `docs/engineering/ADR_IMPLEMENTATION_MATRIX.md` | histórico | matriz BUILD-08 anclada al corte 58a90c6b y anterior al master auditado | conservar como snapshot; contrastar cada ADR con master antes de reutilizar estados | 2026-11-29 |
| `docs/engineering/BUILD_BASELINE.md` | histórico | baseline BUILD-08 de ramas, pruebas y PRs del 2026-11-16 | conservar como snapshot; no usar como HEAD actual | 2026-11-16 |
| `docs/engineering/BUILD_CANONICAL_SPECIFICATION.md` | histórico | especificación del ciclo BUILD-08; no sustituye el ledger ni el plan de serie 55 | conservar como referencia histórica, no normativa | 2026-11-16 |
| `docs/engineering/BUILD_DOCUMENTATION_INDEX.md` | histórico | índice de artefactos y entregables del ciclo BUILD-08 | conservar; verificar referencias antes de reutilizar | 2026-11-29 |
| `docs/engineering/FINAL_BUILD_ACCEPTANCE_REPORT.md` | histórico | aceptación BUILD-08 con recuentos de tests y estado de dominios del corte 2026-11-16 | conservar como informe histórico; no equivale a aceptación de master actual | 2026-11-29 |
| `docs/engineering/MASTER_DEVELOPMENT_BACKLOG.md` | histórico | backlog de BUILD-08 con estados y responsables propios de ese corte | conservar; no sustituye AUTONOMOUS_STATE.md | 2026-11-29 |
| `docs/engineering/PR_INTEGRATION_LEDGER.md` | histórico | inventario de PRs/ramas y autorización del ciclo BUILD-08 | conservar como snapshot; el estado vigente se consulta en GitHub y ledger | 2026-11-29 |
| `scripts/content_qa/piloto_lecciones_sonnet/INFORME.md` | histórico | informe del primer piloto de lecciones largas; evidencia del criterio de parada | conservar; no promover las lecciones fallidas al catálogo | 2026-11-06 |
| `scripts/content_qa/piloto_lecciones_sonnet_v2/INFORME.md` | histórico | informe del segundo piloto de lecciones largas con Sonnet; 10 muestras, 7 con defectos graves y 4 bloqueos críticos | conservar como evidencia NO-GO; no promover al catálogo | 2026-11-06 |

## Legal: contradicciones con el código (para que decida el dueño)

Ninguna sesión cambia estos textos. Lo comprobable, comprobado el 2026-10-01:

1. ~~Purga de cuenta a 30 días que no existe~~ — **resuelta en código por el #44 (fila 19.12)**. La primera
   versión de este inventario se escribió sobre una rama anterior a esa fusión y la daba por abierta; era
   falso sobre `master`. Hoy `backend/app/services/account_deletion.py` hace lo que prometen
   `docs/legal/privacy-policy.{es,en}.md` §4 y `terms-of-service.*.md` §8.3: la baja desactiva y abre una
   solicitud en `gdpr_requests` (`request_deletion`), volver a entrar en 30 días la recupera
   (`restore_if_pending`, llamada desde el login en `auth.py:181`) y `purge_due` anonimiza y borra al vencer
   (`GRACE_PERIOD = timedelta(days=30)`), en un bucle de fondo cada 6 h (`main.py:71`). [Verified: lectura del
   código y log de producción «Account purge: background loop started (19.12, every 6 h)» del 2026-10-01
   11:00 UTC.] Que una purga real haya corrido en producción: [sin verificar] (una sesión no consulta datos de
   producción).
2. **Proveedores que el código trae y la política de privacidad no nombra**: Paddle (pagos, H.29) y
   RevenueCat (compras dentro de la app, 17.14). Hoy sus claves están vacías por defecto
   (`backend/app/core/config.py:244-265`) y el webhook de RevenueCat responde 503 sin ellas; la política tiene
   que nombrarlos **antes** de encenderlos. Si ya están configurados en producción: [sin verificar] (no se
   leen variables de producción desde una sesión).
3. ~~`legal/` (raíz) y `docs/legal/` con versiones distintas~~ — **resuelto por ADR-55 (2026-10-01)**: la app publica las claves i18n `legal.*` (`LegalScreen.tsx`), que son la fuente canónica; los borradores largos de ambas carpetas están en `docs/archive/legal-borradores/`.

## Hallazgos de la auditoría (no arreglados aquí)

- `tests/integration/test_security_tracks.py` vive en una carpeta `tests/` de la raíz que
  `backend/pytest.ini` (`testpaths = tests`, relativo a `backend/`) no recoge: probablemente no corre nunca
  [Likely]. Era la única razón para conservar `docs/25.0-planning.md` (archivado el 2026-10-01; el test apunta a `docs/archive/`).
- ~~`docs/README.md` dice «veintiún documentos vivos»~~ — **resuelto el 2026-10-01**: el índice se agrupa por propósito y ya no da una cifra que nadie vigila.
- Los documentos marcados [sin verificar] en la tabla (API, ARCHITECTURE, RUNBOOK, RELEASE, specs de las
  series 22 y 24) no se han contrastado frase a frase con el código en esta sesión.



## Nuevo plan integral de producto — 2026-11-29

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md` | referencia-viva | plan estratégico integral para elevar Whetzy: pedagogía, experiencia, datos, gamificación, IDE, negocio, seguridad, legal, accesibilidad y 12 oleadas; el estado de ejecución sigue en el ledger | mantener sincronizado con auditoría y series; no usarlo como fuente de estados ni como aceptación de release | 2026-11-29 |
| `docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md` | referencia-viva | arquitectura objetivo del motor cognitivo longitudinal; diseño, contratos, fases C0–C10 y gates; no es implementación ni fuente de estados | mantener junto al plan integral; reconciliar fases con ledger antes de crear IDs | 2026-11-29 |
| `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` | referencia-viva | catálogo de 15 dominios de capacidad, estándares candidatos, mapa de oleadas, prioridades y criterios de aceptación; no declara gaps ni implementación sin auditoría | reconciliar cada dominio con código, ledger, privacidad, licencias y pruebas; mantener enlazado desde README | 2026-11-29 |


| `docs/CI_RUNNER_BLOCKER_2026-11-29.md` | referencia-viva | diagnóstico fechado del bloqueo de CI; registra evidencia de runner/steps y el gate de desbloqueo, sin inferir causa raíz | se mantiene hasta que exista ejecución verificable | 2026-11-29 |


## Auditorías y continuidad — 2026-11-30

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/CONTINUITY_2026-11-29_BKT_ELIGIBILITY.md` | referencia-viva | continuidad técnica de elegibilidad/calibración BKT y evidencia asociada; no certifica despliegue | mantener como handoff fechado y reconciliar con el motor y ledger | 2026-11-29 |
| `docs/RELEASE_READINESS_2026-11-30.md` | referencia-viva | evaluación fechada de release gates y riesgos; no sustituye los estados del ledger ni la aprobación del dueño | actualizar solo con evidencia ejecutada y mantener bloqueos explícitos | 2026-11-30 |
| `docs/WHETZY_DATA_RETENTION_MATRIX_2026-11-29.md` | referencia-viva | matriz de datos, finalidad, retención, purga y exportación; referencia para privacidad y RGPD | reconciliar con modelos, tareas, exportación y borrado antes de release | 2026-11-29 |
| `docs/engineering/ADR_INVENTORY_AUDIT_2026-11-30.md` | histórico | auditoría fechada del inventario de ADRs; no sustituye DECISIONS.md | conservar como evidencia y trasladar gaps confirmados al ledger | 2026-11-30 |
| `docs/engineering/ADR_TRACEABILITY_AUDIT_2026-11-30.md` | histórico | auditoría fechada de trazabilidad ADR → código → tests → evidencia | conservar como corte histórico y repetir al cerrar la reconciliación | 2026-11-30 |
| `docs/WAVE_STATUS_UPDATE_2026-11-30.md` | referencia-viva | reconciliación de las 12 oleadas de aceptación, conteo corregido de 27 capacidades y estado de CI por evidencia | actualizar solo con resultados exact-SHA; no sustituye el ledger autónomo ni el release gate | 2026-11-30 |
| `docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md` | normativo-vivo | aprobación estratégica del alcance World-Class de Whetzy, D01–D15, WCE, expansiones de producto, assurance y crosswalk W0–W11; no aprueba ejecución automática | usar como inventario de alcance junto a ADR-101; reconciliar cada capacidad con ledger, código, privacidad y evidencia | 2026-11-30 |


| `docs/WHETZY_FAST_TRACK_EXECUTION_PLAN_2026-11-30.md` | referencia-viva | secuencia de desbloqueo P0/P1/P2/P3, paralelización read-only, matriz de evidencia y gates de ejecución acelerada tras ADR-101 | mantener sincronizado con HEAD exacto, W0–W11 y release readiness; no sustituye al ledger ni autoriza release | 2026-11-30 |

| `docs/WHETZY_EXECUTION_BATCHES_2026-11-30.md` | operativo-vivo | programa granular de 8 macro-oleadas y 32 tandas, de menor a mayor complejidad; registro de sesión y estados T01–T32 | actualizar al cierre de cada tanda con SHA, evidencia, hallazgos y siguiente paso; no sustituye el ledger ni W0–W11 | 2026-11-30 |

| `WHETZY_ARCHITECTURE.md`, `WHETZY_BACKEND_MAP.md`, `WHETZY_FRONTEND_MAP.md`, `WHETZY_TESTING_AND_QUALITY.md` | snapshot-histórico | mapas técnicos generados 2026-11-02 sobre SHA anterior; el inventario de rama #489 ya muestra diferencias (94 migraciones frente a 76 citadas en arquitectura) | no asumir vigencia; reconciliar por sección y evidencia exact-SHA antes de sustituir o actualizar | 2026-11-30 |

| `docs/WHETZY_DOMAIN_RECONCILIATION_MATRIX_2026-11-30.md` | operativo-vivo | matriz inicial D01–D15 ↔ W0–W11 ↔ referencias de ledger explícitas; distingue alcance aprobado de implementación verificada | completar paths, contratos, consumidores, tests y evidencia exact-SHA; no inventar IDs ni duplicar ledger | 2026-11-30 |


## Continuidad y auditoría — 2026-12-01

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/CONTINUITY_2026-12-01_CI_AND_P0.md` | operativo-vivo | continuidad de CI real, remediaciones P0, IDs de jobs y próximos pasos sobre SHA exacto | actualizar tras cada run; no copiar PASS entre SHA ni cerrar Issue #492 sin E2E adversarial | 2026-12-01 |
| `docs/WHETZY_EXACT_HEAD_CONTINUATION_AUDIT_2026-11-30_02.md` | auditoría-viva | auditoría exact-HEAD de CI, playground y Track30; documento fechado que conserva el alcance y las limitaciones de su SHA | conservar como corte histórico; usar PR/Actions live para el estado actual | 2026-12-01 |
| `docs/WHETZY_TRACK30_INTERNAL_AUDIT_2026-12-01.md` | auditoría-viva | auditoría estática bilingüe de 32 lecciones/420 preguntas, referencias, diversidad y correcciones; no es firma independiente | mantener NO_GO hasta revisión humana independiente, licencias y validación exact-SHA | 2026-12-01 |
| `docs/WHETZY_TRACK30_REMEDIATION_REVIEW_2026-11-30.md` | auditoría-viva | revisión de remediación del corpus Track30, gates y límites de aprobación editorial | conservar como evidencia del estado NO_GO; añadir resultados de validación solo con SHA y logs verificables | 2026-12-01 |

| `docs/WHETZY_CI_STATIC_AUDIT_2026-11-30.md` | auditoría-viva | estructura, cobertura declarada, gates, artefactos y bloqueos de ejecución del workflow CI | actualizar con logs y SHA real; no equiparar YAML completo con CI operativo | 2026-11-30 |
| `docs/WHETZY_PLAYGROUND_THREAT_MODEL_2026-11-30.md` | seguridad-viva | threat model del playground, riesgo same-origin Worker/IndexedDB/CacheStorage y plan de aceptación | P0 abierto; requiere decisión supersedente ADR-10 y pruebas Chromium/Firefox/WebKit exact-SHA | 2026-11-30 |
| `docs/AGENT_OS/PROMPT_SCRIPTS/HIERARCHICAL_PLANNER.md` | referencia-viva | contrato del planificador jerárquico WAOS; describe DAG, límites y validación, no ejecución autónoma | mantener sincronizado con `scripts/waos_hierarchy.py` y sus regresiones | 2026-12-05 |
| `docs/testing/QUALITY_ASSURANCE_MASTER_PLAN_2026-12-09.md` | operativo-vivo | matriz integral de aceptación y plan para construir todas las pruebas sin ejecutarlas antes del gate final; incluye QA-23 replay/owner del 2026-12-13 | actualizar el estado por SHA; nunca convertir pruebas escritas en PASS | 2026-12-13 |
| `docs/testing/QA-01_LINEAGE.md` | operativo-vivo | mapa parcial ADR → código → consumidor → prueba → evidencia para administración, motor adaptativo, analítica y control de release; anclado al SHA inspeccionado | ampliar a todas las afirmaciones materiales; los gaps y tests NOT_RUN no se consideran cobertura | 2026-12-14 |
| `docs/testing/QA-18_ANDROID.md` | operativo-vivo | alcance exacto de `NativeEntryPointTest` y `NativeLifecycleTest`; separa contratos instrumentales NOT_RUN de trabajo real de WebView/dispositivo/iOS | mantener el caso QA-18-002 estrecho; no inferir FCM ni aceptación de dispositivo | 2026-12-14 |
| `docs/testing/QA-20_SUPPLY_CHAIN.md` | operativo-vivo | contrato para congelar dependencias Python, generar y validar SBOM CycloneDX, revisar licencias y cubrir el historial de secretos | mantener instrucciones separadas de ejecución; completar solo con evidencia final-SHA | 2026-12-12 |
| `docs/testing/QA-22_ANALYTICS_AND_ECONOMICS.md` | operativo-vivo | diccionario de métricas, exclusión de cuentas internas/Owner, privacidad de cohortes y gaps del ledger financiero | mantener definiciones vinculadas a fuentes; no inferir ingresos desde derechos de acceso | 2026-12-12 |
| `docs/testing/QA-23_ADMIN_OWNER.md` | operativo-vivo | contratos QA-23-005 para ocho mutaciones privilegiadas idempotentes, rollback ML fail-closed y brechas de concurrencia por endpoint | mantener handlers, fixtures y pruebas NOT_RUN sincronizados; no inferir certificación global | 2026-12-13 |
| `docs/testing/operations/rollback-drill.md` | operativo-vivo | contrato de ensayo de rollback y recuperación en staging aislado; exige SHA, revisiones Alembic, backup, invariantes y aprobación Owner | documenta procedimiento, no evidencia una ejecución; completar con rehearsal exact-SHA | 2026-12-12 |

| `docs/WHETZY_DEPENDENCY_AND_CONFIG_AUDIT_2026-11-30.md` | auditoría-viva | inventario Python/npm, lockfiles, Actions refs, .env y hallazgos de supply chain | completar scanner de secretos, licencias transitivas y pinning solo tras revisión; no cambiar dependencias a ciegas | 2026-11-30 |

| `docs/WHETZY_AUTH_PRIVACY_STATIC_AUDIT_2026-11-30.md` | auditoría-viva | autorización, sesiones, 2FA, exportación RGPD, borrado, retención y gaps legales/operativos | completar con tests ejecutados, pentest y revisión legal; no presentar pseudonimización como anonimización | 2026-11-30 |

| `docs/WHETZY_EXACT_HEAD_CONTINUATION_AUDIT_2026-11-30.md` | checkpoint-histórico | snapshot de CI, playground P0 y Track30 NO_GO sobre SHA `df05bb16...` | preservar como historial; no usar como HEAD vigente; consultar PR/Actions live | 2026-11-30 |


## Catálogo de pruebas — 2026-12-09

| `docs/testing/acceptance-matrix.v1.json` | operativo-vivo | 24 familias QA, 107 casos y 28 fixtures; QA-23 incluye replay Owner, ocho mutaciones activas, ML fail-closed y concurrencia endpoint-específica aún pendiente | mantener paths, conteos y estados sincronizados; nunca marcar PASS desde el inventario | 2026-12-14 |
| `docs/testing/test-cases.v1.json` | operativo-vivo | 107 contratos de caso con ID estable, tipo, ruta destino, fixture, aceptación y estado NOT_RUN | 89 existentes y 7 pendientes de autoría; ejecutar solo en el gate final | 2026-12-14 |
| `docs/testing/fixture-catalog.v1.json` | operativo-vivo | 28 contratos de fixtures sintéticos sin PII real, secretos ni proveedores live | 16 candidatos existentes, 8 pendientes de autoría, 3 Owner decisions y 1 revisión independiente; conservar determinismo y reset seguro | 2026-12-14 |
| `docs/testing/test-case.schema.json` | contrato | esquema JSON para validar el catálogo de casos QA | versionar de forma compatible y mantenerlo alineado con el validador | 2026-12-09 |
| `docs/testing/test-evidence.schema.json` | contrato | esquema JSON para evidencias NOT_RUN/PASS/FAIL vinculadas a SHA y run | nunca aceptar PASS sin comando, SHA y workflow_run_id verificables | 2026-12-09 |
| `scripts/check_test_case_catalog.py` | guardia | validador estático de IDs, familias, fixtures sintéticos, bloqueos y ejecución diferida | ejecutar en la fase final; durante construcción solo autoría | 2026-12-09 |
| `tests/test_test_case_catalog.py` | test | regresiones positivas/negativas del contrato de catálogo y fixtures | no ejecutar hasta pasar a validation_mode=final | 2026-12-09 |
| `backend/tests/test_migration_protection.py` | test | regresiones sintéticas adversarias: cada downgrade protegido rechaza evidencia persistida antes de invocar DDL; `NOT_RUN` | 2026-12-11 |
| `backend/tests/content/test_answer_key_independent.py` | test de contenido | muestra de diez claves contrastadas con referencias, explicaciones bilingües y registro de licencias; `NOT_RUN` | 2026-12-11 |
| `backend/tests/content/fixtures/answer_key_reference.sample.json` | fixture de contenido | diez referencias independientes, cinco fuentes/licencias y cuatro modos de respuesta; no ejecuta código | 2026-12-11 |
| `backend/tests/content/test_bilingual_equivalence.py` | test de contenido | ocho pares ES/EN: skill curricular, dificultad efectiva, semántica, distractores y código/salida; `NOT_RUN` | 2026-12-11 |
| `backend/tests/content/fixtures/bilingual_equivalence_reference.sample.json` | fixture bilingüe | ocho pares ES/EN curados en tres tracks y siete skills; anclas semánticas y mapeo de opciones | 2026-12-11 |

| `backend/tests/unit/test_offline_eval_properties.py` | test | propiedades deterministas de AUC/ECE/Brier y límites de calibración con fixtures sintéticos | ampliar solo con contratos académicos explícitos; validar en la fase final | 2026-12-09 |
| `scripts/check_final_evidence_bundle.py` | guardia de release | valida cobertura, SHA, CI, revisiones independientes, Owner decisions y ausencia de bloqueos en dossier final | ejecutar solo en modo final y con evidencia remota autenticada; no realiza merge/deploy | 2026-12-09 |
| `tests/test_final_evidence_bundle.py` | test | regresiones positivas/adversarias para dossier de aceptación exact-SHA; incluye duplicados y tipos inválidos de run/case | escrito; `NOT_RUN`; ejecutar solo en la fase final | 2026-12-11 |
| `docs/testing/final-evidence-bundle.schema.json` | contrato | dossier final congelado con CI, casos, revisiones independientes y decisiones Owner | validar todo contra un único SHA; el resultado no autoriza merge/deploy | 2026-12-09 |
| `backend/tests/unit/test_calibration_holdout.py` | test | holdout determinista por alumno, casos de muestra insuficiente y validación de entradas BKT | ampliar sin mezclar usuarios entre entrenamiento/validación; ejecutar en aceptación final | 2026-12-09 |
| `backend/tests/integration/test_health_readiness.py` | test | separa liveness y readiness frente a PostgreSQL disponible/no disponible, con dependencia fallida sintética | nunca ejecutar contra DB real; comprobar 503 sin filtrar excepción | 2026-12-09 |
| `frontend/e2e/keyboard-journeys.spec.ts` | test | recorrido de registro solo con teclado; orden de tabulación, foco visible, idioma, consentimiento y envío | mantener sin pointer interactions; ejecutar en aceptación final y ampliar por journey crítico | 2026-12-09 |
| `frontend/src/test/component-state-contracts.test.tsx` | test | contratos de accesibilidad para estados de carga/vacío/error/éxito, acción vacía, reintento ES/EN y etiqueta visible del estado | escrito; `NOT_RUN`; ejecutar solo con `validation_mode=final` |
| `backend/tests/unit/test_quiz_engine_transition.py` | test | replay versionado BKT/Elo/FSRS, tipos de snapshot, timestamps opcionales y captura timezone-aware obligatoria | escrito/ampliado; `NOT_RUN`; ejecutar solo en aceptación final | 2026-12-11 |
| `backend/tests/unit/test_domain_state_properties.py` | property/unit | matriz sintética de transiciones BKT/Elo/FSRS, replay determinista y detección de tampering | escrito; `NOT_RUN`; sin Hypothesis ni ejecución estadística | 2026-12-14 |
| `backend/tests/integration/test_quiz_transition_properties.py` | integración | replay por event_id sin side effects duplicados, aislamiento entre usuarios y rollback DB tras fallo post-mutación | escrito; `NOT_RUN`; fixture SQLite desechable | 2026-12-14 |
| `backend/tests/fixtures/domain_state_properties.json` | fixture | ocho entradas sintéticas de estados adaptive para practice/duel/test_out/placement, unknown y boundary cases | creado; sin PII, secretos ni proveedores | 2026-12-14 |
| `frontend/src/test/store-idempotency.test.ts` | test | idempotencia de setActiveTrack: repetir target activo no duplica PATCH; cambio de target produce uno | escrito; `NOT_RUN`; ejecutar solo con `validation_mode=final` | 2026-12-11 |
| `frontend/e2e/admin.spec.ts` | E2E | deep-link /admin: visitante anónimo entra en autenticación; alumno autenticado recibe denegación; ambos sin peticiones /api/v1/admin/*; `NOT_RUN` | 2026-12-11 |
| `backend/tests/integration/test_admin_owner_journey.py` | integración | Owner + 2FA concede plan y deja audit event persistido/visible; alumno y Owner sin 2FA no cambian cuenta ni log; `NOT_RUN` | 2026-12-11 |
| `frontend/e2e/timed-exam-recovery.spec.ts` | E2E | QA-16-005: reload real de mock y track final; mismo attempt_id, deadline, preguntas y respuestas; `NOT_RUN` | 2026-12-11 |
| `backend/tests/integration/test_exam_resume.py` | integración | seis contratos sintéticos de resume mock/track final/test-out, snapshot/deadline, respuestas/índice, ownership, versión optimista, rechazo de IDs/índices inválidos y bloqueo tras submit; `NOT_RUN` | 2026-12-11 |
| `backend/tests/integration/test_track_exam.py` | integración | intento de track final expirado rechaza segundo submit con 409; `NOT_RUN` | 2026-12-11 |
| `backend/tests/integration/test_mock_exam.py` | integración | expiración, rechazo de rescore y recuperación idéntica del reporte expired; `NOT_RUN` | 2026-12-11 |
| `frontend/e2e/placement-exam-snapshots.spec.ts` | E2E | placement 20 ids únicos en secuencia; mock 65 ids congelados, respuestas de set servido y reporte 3/62; `NOT_RUN` | 2026-12-11 |
| `frontend/e2e/learning-complete-journey.spec.ts` | E2E | lesson gate → 10 respuestas → fin de sesión; dashboard y attempts persistidos enlazados al mismo session_id; `NOT_RUN` | 2026-12-11 |
| `frontend/src/test/route-authorization.test.tsx` | test | seis regresiones: Owner, alumno, creador, revocación en vivo y permiso Instructor; `NOT_RUN` | 2026-12-11 |
| `frontend/src/pages/AdminRoute.tsx` | guardia de ruta | /admin exige sesión hidratada e isOwner antes de montar CommandCenter; backend mantiene owner + 2FA | 2026-12-11 |

| `backend/tests/test_project_endpoints.py` | test | flujo de proyectos y autorización por propietario de ProjectSubmission (lectura de progreso y envío de pasos) | escrito; `NOT_RUN`; ejecutar solo en aceptación final | 2026-12-11 |

| `backend/tests/unit/test_paddle_billing.py` | test | firma Paddle (secreto, cuerpo, timestamp y cabecera) y rechazo HTTP sin escribir el ledger ni conceder entitlement | escrito; `NOT_RUN`; solo fixtures sintéticas | 2026-12-11 |

| `backend/tests/unit/test_model_registry.py` | test | descubrimiento/versionado de checkpoints DKT y preservación del modelo servido y su provenance ante carga fallida del candidato | escrito; `NOT_RUN`; artefactos sintéticos sin pesos reales | 2026-12-11 |

| `backend/tests/integration/test_admin_mutation_http_concurrency_pg.py` | integración PostgreSQL | siete mutaciones privilegiadas concurrentes por dos clientes HTTP/AsyncSessions con barrera pre-reserva; correo con fake bloqueante para pending/duplicate; cleanup sintético; `NOT_RUN` | ejecutar solo con `WHETZY_PG_TEST_URL` desechable y `validation_mode=final` | 2026-12-13 |
| `backend/tests/integration/test_transaction_recovery_pg.py` | test de recuperación | cancelación de worker revierte efecto DB no confirmado y deja outcome unknown; deadlock PostgreSQL SQLSTATE 40P01 revierte el payout del perdedor y deja un único commit ganador | escrito; `NOT_RUN`; SQLite efímero + PostgreSQL desechable `WHETZY_PG_TEST_URL` | 2026-12-11 |

| `backend/tests/integration/test_mock_exam.py` | integración | examen cronometrado: expiración, rechazo de doble submit, reporte persistido/inmutable, intento sin resultado y aislamiento por usuario; `NOT_RUN` | 2026-12-11 |
| `backend/tests/integration/test_track_exam.py` | integración | examen final/test-out: expiración sin certificado, rechazo de doble submit, snapshot de entrega y atribución de evidencia; `NOT_RUN` | 2026-12-11 |
| `frontend/e2e/mobile-viewport-accessibility.spec.ts` | E2E móvil | tres viewports touch-enabled, overflow auth/home, inputs ≥16px, CTA ≥44px, viewport-fit/safe-area token y foco visible; no emula teclado físico ni WebView nativo; `NOT_RUN` | 2026-12-11 |
| `frontend/android/app/src/androidTest/java/app/whetzy/NativeEntryPointTest.java` | Android instrumentation | lanzamiento de MainActivity y resolución de intent filters custom/HTTPS; back/resume y permisos Push aún pendientes; `NOT_RUN` | 2026-12-11 |
| `backend/alembic/versions/20261211_exam_progress.py` | migración | añade saved_answers/current_index/progress_version; downgrade bloqueado si existe progreso versionado; pendiente de ejecución | 2026-12-11 |
| `frontend/src/hooks/useTimedExam.ts` | hook | recupera intento activo, restaura answers/index y serializa guardados con expected_version; pruebas `NOT_RUN` | 2026-12-11 |
| `frontend/src/test/hooks.useTimedExam.test.tsx` | test | recuperación del estado y orden/versionado de guardados; `NOT_RUN` | 2026-12-11 |
| `frontend/android/app/src/androidTest/java/app/whetzy/NativeLifecycleTest.java` | Android instrumentation | ActivityScenario CREATED→RESUMED y recreation de MainActivity; no afirma recuperación de estado JS ni WebView; `NOT_RUN` | 2026-12-11 |
| `backend/tests/load/api_latency.js` | k6 load | 10 VUs; read-only API mix; route latency/errors and p50/p95/p99; guarded local/isolated target; `NOT_RUN` | 2026-12-11 |
| `backend/tests/load/db_pool_saturation.js` | k6 stress | 40-VU read-only DB pressure + recovery probe; no job/payment/tutor side effects; guarded target; `NOT_RUN` | 2026-12-11 |
| `backend/tests/load/tutor_budget.js` | k6 performance | five local-only fake-provider tutor calls; requires disposable Plus token/question; `NOT_RUN`; budgets pending Owner approval | 2026-12-11 |
| `backend/tests/load/fake_openai_server.py` | fixture server | loopback-only fake OpenAI-compatible provider, fixed 128/32/160 token usage, requires qa-local-fake key; no external calls or prompt logging | 2026-12-11 |
| `backend/tests/load/tutor_budget_report.sql` | report SQL | p50/p95/p99, tokens and verified cost from llm_calls plus per-user tutor_usage; no prompt/user ID in provider telemetry | 2026-12-11 |
| `backend/tests/load/README.md` | runbook | disposable target guardrails, declared workloads, no production use, tutor fake-provider setup and no-SLA/no-price boundary | 2026-12-11 |
| `backend/tests/load/baseline.js` | k6 compatibility entrypoint | re-exports guarded read-only `api_latency.js`; retired malformed 1,000-VU mixed/live-tutor workload | 2026-12-11 |
| `docs/capacity.md` | runbook | removes unsafe production URL/1,000-VU load instructions; points to guarded disposable k6 workloads and no-SLA/no-price boundary | 2026-12-11 |
