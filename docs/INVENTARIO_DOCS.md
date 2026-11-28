# Inventario de documentos — corte 2026-11-28

Reconciliación efectuada sobre `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`. El inventario clasifica propósito y autoridad; no certifica por sí solo que un documento siga técnicamente vigente. Los snapshots antiguos se conservan como evidencia y nunca prevalecen sobre el ledger, las ADR ni el código del SHA actual.

**Clases.** *normativo-vivo*: manda sobre el trabajo. *referencia-viva*: describe el sistema o el mercado y se mantiene al día. *histórico-vivo*: corte fechado que se amplía con nueva evidencia, pero no sustituye al ledger ni a las ADR. *histórico*: registro fechado; no manda. *obsoleto*: describe un plan, cifra o estado sustituido sin marcarlo. *legal*: texto legal; ninguna sesión lo cambia, solo señala contradicciones.

**Guarda.** `scripts/check_docs.py` [12] indexa los Markdown vivos de `docs/` en `docs/README.md` o en este inventario y comprueba enlaces relativos. Su regla [22] exige que las filas de este inventario cuadren con el resumen y que los Markdown vivos rastreados tengan fila. Las fichas generadas de `docs/auditoria-tracks/**/tracks/` se indexan por su resumen; `docs/archive/` permanece histórico.

**Recuento de este corte.** El árbol de master contiene 295 Markdown rastreados en total. El inventario registra 266 filas: 27 normativo-vivo, 100 referencia-viva, 2 histórico-vivo, 92 histórico, 39 legal y 6 obsoleto. Las fichas de auditoría generadas se mantienen agrupadas; no se eliminan por no tener fila individual. Este recuento estructural no sustituye la ejecución local de `python scripts/check_docs.py`.

## Resumen

Recontado para este corte del 2026-11-28 con las filas de las tablas de abajo. `check_docs.py` [22]
exige que los recuentos por clase y el total cuadren con las filas, y que todo `.md` vivo tenga
su entrada. El recuento previo del 2026-10-16 era histórico: decía 128 con 117 filas y dejaba
19 `.md` sin clasificar; no debe interpretarse como el recuento actual.

| Clase | Ficheros |
|---|---|
| normativo-vivo | 27 |
| referencia-viva | 100 |
| histórico-vivo | 2 |
| histórico | 92 |
| legal | 39 |
| obsoleto | 6 |
| **Total** | **266** |

## Raíz del repo y otras carpetas

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `CLAUDE.md` | normativo-vivo | instrucciones del proyecto; check_docs vigila HEAD de Alembic y la pausa | se queda; ruta de AUDITORIA_EXTERNA actualizada | 2026-09-30 |
| `docs/archive/COMPETITIVE_RESEARCH.md` | obsoleto | investigación de 8 plataformas del 2026-09-23, sin referencias; la sustituye docs/COMPETENCIA.md (URL y fecha) | archivado el 2026-10-01 | 2026-09-23 |
| `docs/archive/EVALUACION_COMPLETA_WHETZY.md` | histórico | evaluación fechada con notas «Superado»; no manda | archivado el 2026-10-01 (histórico, sin referencias vivas) | 2026-09-30 |
| `README.md` | referencia-viva | presentación del repo (raíz) | se queda | 2026-09-26 |
| `WHETZY_ACADEMIC_ENGINE.md` | referencia-viva | documentación integral del 2026-11-02: academic engine | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_API_AND_INTEGRATIONS.md` | referencia-viva | documentación integral del 2026-11-02: api and integrations | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_ARCHITECTURE.md` | referencia-viva | snapshot de arquitectura del 2026-11-02 con addendum fechado del PR #488; separación explícita master vs rama | se conserva junto a `docs/ARCHITECTURE.md` porque tiene diagramas y hallazgos transversales | 2026-11-28 |
| `WHETZY_AUTOMATIONS_AND_JOBS.md` | referencia-viva | documentación integral del 2026-11-02: automations and jobs | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_BACKEND_MAP.md` | referencia-viva | documentación integral del 2026-11-02: backend map | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_BUSINESS_LOGIC.md` | referencia-viva | documentación integral del 2026-11-02: business logic | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md` | referencia-viva | mapa de subsistemas, glosario y método de verificación; snapshot de la misión del 2026-11-02 | se queda como manual de consulta; su aviso de vigencia remite a README/ledger/ADR y a la reconciliación actual. No se usa como estado operativo | 2026-11-28 |
| `WHETZY_DATABASE_AND_MIGRATIONS.md` | referencia-viva | documentación integral del 2026-11-02: database and migrations | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_DECISIONS_AND_PENDING_WORK.md` | referencia-viva | documentación integral del 2026-11-02: decisions and pending work | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_DEPLOYMENT_AND_RECOVERY.md` | referencia-viva | documentación integral del 2026-11-02: deployment and recovery | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_DUPLICATION_AND_DEAD_CODE.md` | histórico-vivo | candidatos de código muerto/duplicación identificados el 2026-11-02, sujetos a nueva búsqueda en el SHA actual | se conserva como evidencia; no autoriza borrados sin reauditoría estática/dinámica y pruebas de no regresión | 2026-11-28 |
| `WHETZY_FRONTEND_MAP.md` | referencia-viva | documentación integral del 2026-11-02: frontend map | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_GITHUB_DEPLOYMENT_ORDER.md` | referencia-viva | orden de integración de las ramas de la auditoría, puertas, verificaciones y recuperación | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_NEXT_AI_HANDOFF.md` | referencia-viva | traspaso a la siguiente IA: qué hacer primero, qué no repetir, trampas del entorno | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_OPEN_RISKS.md` | referencia-viva | documentación integral del 2026-11-02: open risks | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_SECURITY_AUDIT.md` | referencia-viva | auditoría snapshot 2026-11-02 con estados de remediación de S-1/S-4/S-5/S-6 en rama #488 | se conserva como registro de hallazgos, remediaciones y riesgo residual; no sustituye ADRs ni tests | 2026-11-28 |
| `WHETZY_SESSION_AND_BRANCH_INVENTORY.md` | referencia-viva | inventario de sesiones, 297 ramas y PR, con registro de cierre del 2026-11-02 | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_SCORECARD.md` | referencia-viva | inventario consolidado v2 (129 evaluables) con capas de implementación, verificación y operación | se queda; se repuntúa citando evidencia | 2026-11-02 |
| `WHETZY_EXECUTIVE_DIAGNOSIS.md` | referencia-viva | diagnóstico técnico y operativo v2: evolución, bloqueos, prioridades | se queda | 2026-11-02 |
| `WHETZY_HISTORICAL_DISCREPANCIES.md` | referencia-viva | registro de discrepancias históricas con su estado | se queda; solo se añaden filas | 2026-11-02 |
| `WHETZY_ASSURANCE_DIMENSIONS_121_160.md` | referencia-viva | PROPUESTA: contraste de las dimensiones 121–160 con las 120 y criterios de aceptación | se queda; referencia del análisis, sin implementación | 2026-11-02 |
| `WHETZY_ASSURANCE_FRAMEWORK.md` | referencia-viva | PROPUESTA: diseño del sistema de aseguramiento con evidencia reproducible e integración en el Command Center | se queda; referencia del análisis, sin implementación | 2026-11-02 |
| `WHETZY_TESTING_AND_QUALITY.md` | referencia-viva | documentación integral del 2026-11-02: testing and quality | se queda; nace de la misión final de documentación (sin sustituir documentos previos) | 2026-11-02 |
| `WHETZY_MASTER_AUDIT_REPORT.md` | referencia-viva | informe maestro de auditoría v3 sobre `aa551c80`: puerta de lanzamiento, cola del dueño, S-*, Pg-*, ramas y evidencias | se queda; es evidencia fechada del 2026-11-06, no sustituye a los demás `WHETZY_*.md` | 2026-11-06 |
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
| `docs/IMPLEMENTATION_MASTER_PLAN.md` | normativo-vivo | índice de la serie 55 (Whetzy 2036): capacidades, dependencias y definición de DONE; el estado vive en el ledger | se queda hasta cerrar la serie |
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
| `docs/API.md` | referencia-viva | referencia de la API | se queda [sin verificar] ruta a ruta contra openapi.json | 2026-09-27 |
| `docs/ARCHITECTURE.md` | referencia-viva | arquitectura del sistema | se queda [sin verificar] frase a frase | 2026-09-29 |
| `docs/archive/AUDITORIA_EXTERNA_2026-09-19.md` | histórico | foto del 2026-09-19; dice que el CI nunca ha corrido, falso desde el 2026-10-01 (H.13 resuelto) | archivado el 2026-10-01; CLAUDE.md y capacity.md apuntan a archive/ | 2026-09-25 |
| `docs/AUTONOMOUS_STATE.md` | normativo-vivo | ledger, fuente de verdad (ADR-40); ledger.py check | se queda | 2026-09-30 |
| `docs/archive/BALANCE-12-DIAS.md` | histórico | balance narrativo escrito el 2026-09-20 («no es un plan ni un informe de estado») | archivado el 2026-10-01 | 2026-09-23 |
| `docs/CATALOGO_MAESTRO.md` | normativo-vivo | alcance del producto; ADR-54 en #51/#52 | se queda | 2026-09-30 |
| `docs/PLAN_BACKOFFICE.md` | normativo-vivo | plan del dueño del 2026-10-17: back-office de soporte (búsqueda, ficha, 5 acciones, registro de administración); serie 44, tras la 43 | se queda | 2026-10-17 |
| `docs/PLAN_CONTENIDO.md` | normativo-vivo | método de autoría desde la fuente, piloto 37.25, orden y organización (ADR-59) | se queda | 2026-10-03 |
| `docs/COMMAND_CENTER.md` | referencia-viva | arquitectura del Command Center (`/admin`), mapa de pestañas a módulos, defectos de la Fase 0 y plan del Content Studio | se queda | 2026-11-01 |
| `docs/PLAN_CORREO_ALTA.md` | normativo-vivo | plan del dueño del 2026-10-17: alta con correo (idioma de la cuenta, un solo correo, franja «verifica tu correo», página de verificación); serie 45, tras la 43 y antes de la 44 | se queda | 2026-10-17 |
| `docs/PLAN_UI_AVANZADA.md` | normativo-vivo | plan del dueño del 2026-10-17: interfaz y experiencia al nivel de Brilliant/Duolingo (feedback del quiz, haptics y sonido opt-in, widgets 40.1–40.4, tutor 40.5–40.6, tokens únicos, regresión visual, medición); serie 46, tras la 45 | se queda | 2026-10-17 |
| `docs/PROMPT_UI_AVANZADA.md` | normativo-vivo | prompt literal de la serie 46 para la sesión que la ejecuta; pasa a archive/ al cerrar la serie | se queda | 2026-10-17 |
| `docs/PLAN_MAESTRO.md` | normativo-vivo | norte del producto: tesis, flujos por actor, arquitectura, oleadas A–H con criterio de salida, cola del dueño (aprobado 2026-10-04) | se queda | 2026-10-04 |
| `docs/WHETZY2036_OLEADA1.md` | normativo-vivo | registro de estado de la oleada 1 WHETZY 2036 del 2026-11-01 (Fase 0 + P0 + P1): estado por bloque con su evidencia, riesgos al desplegar y decisiones del dueño; no es plan maestro, el índice es el de #390; las filas del ledger mandan | se queda | 2026-11-01 |
| `docs/CHANGELOG.md` | histórico | registro por versión; solo se añade | se queda (6.4: 0 enlaces rotos) | 2026-09-30 |
| `docs/CIERRE_2026-09-30.md` | referencia-viva | registro de la pausa (levantada el 2026-10-01, ADR-56); §2 scorecard y §7 trampas del entorno; check_docs [11] | se queda | 2026-09-30 |
| `docs/COMPETENCIA.md` | referencia-viva | mercado con URL y fecha; §A.5 revalidado con páginas oficiales el 2026-11-28 | se queda; la captura más reciente manda sobre precios anteriores | 2026-11-28 |
| `docs/CONECTORES.md` | normativo-vivo | qué servicios externos toca una sesión y con qué permiso | se queda | 2026-09-26 |
| `docs/DECISIONS.md` | normativo-vivo | ADR; solo se añade al final | se queda (6.4: 0 enlaces rotos) | 2026-09-30 |
| `docs/DISTRIBUCION.md` | normativo-vivo | plan de distribución («manda» sobre distribución) | se queda | 2026-09-30 |
| `docs/ECONOMIA.md` | normativo-vivo | economía de créditos («manda»); check_docs [9] la contrasta con credits.json | se queda | 2026-09-30 |
| `docs/INVENTARIO_DOCS.md` | normativo-vivo | este inventario; check_docs [12] | nuevo | 2026-10-01 |
| `docs/LANZAMIENTO_PILOTO.md` | normativo-vivo | kit del piloto de 20-50 personas (fila 31.8, #50); llegó a `master` después de la primera versión de este inventario | se queda | 2026-10-01 |
| `docs/MARKETPLACE.md` | referencia-viva | spec del marketplace (serie 28) | se queda | 2026-09-30 |
| `docs/ORCHESTRATOR.md` | normativo-vivo | prompt operativo; check_docs [11] | se queda | 2026-09-30 |
| `docs/PLAN_EXPERIENCIA.md` | referencia-viva | spec de la serie 40; §8 Readiness Loop y pruebas de diferenciación | se queda; no sustituye al ledger | 2026-11-28 |
| `docs/archive/PROMPT_CIERRE_2026-09-30.md` | histórico | prompt de un solo uso para cerrar el #34, ya ejecutado (#34 fusionado el 2026-10-01) | archivado el 2026-10-01 | 2026-09-30 |
| `docs/PROMPT_CONTROL_TOTAL.md` | normativo-vivo | prompt de arranque con control total | se queda; ruta de i18n-audit actualizada | 2026-09-30 |
| `docs/PLAN_ULTRACODE.md` | normativo-vivo | plan del dueño del 2026-10-16: Oleada 0 (documentación) y oleadas 1-9 de código, sin contenido; series 41 y 42 | se queda; las oleadas ya hechas en `master` las marca su §0 | 2026-10-16 |
| `docs/PLAN_FLUJO_ALUMNO.md` | normativo-vivo | anexo del dueño del 2026-10-17: flujo del alumno listo para pruebas (serie 43, ADR-65) | se queda | 2026-10-17 |
| `docs/PROTOCOLO_VERIFICACION.md` | normativo-vivo | protocolo de verificación | se queda | 2026-09-27 |
| `docs/README.md` | normativo-vivo | índice de documentos vivos | se queda; filas de los archivados actualizadas | 2026-09-30 |
| `docs/RELEASE.md` | normativo-vivo | guía de release | se queda [sin verificar] paso a paso | 2026-09-25 |
| `docs/RUNBOOK.md` | normativo-vivo | operación: despliegue, migraciones, backup | se queda [sin verificar] comando a comando | 2026-09-27 |
| `docs/SEGMENTOS.md` | referencia-viva | segmentos y personas | se queda | 2026-09-30 |
| `docs/STATUS.md` | histórico | registro por sesión; no se reescribe | se queda (6.4: 0 enlaces rotos) | 2026-09-30 |
| `docs/STORE_LISTING.md` | referencia-viva | ficha de tienda consolidada (iOS + Android), citada por el ledger | se queda | 2026-09-30 |
| `docs/ab-framework.md` | referencia-viva | framework A/B (24.14) | se queda [sin verificar] | 2026-09-25 |
| `docs/capacity.md` | referencia-viva | capacidad y escalado a coste cero (22.6); escenarios no medidos y diseño PostgreSQL propuesto en #488 | se queda porque explicita hipótesis de dimensionamiento; no usar cifras como métricas reales | 2026-11-28 |
| `docs/cloudflare-config.md` | referencia-viva | configuración de Cloudflare free tier (22.5) | se queda [sin verificar] contra el panel | 2026-09-23 |
| `docs/competitive-teardown.md` | referencia-viva | marcador competitivo con pesos fijos; §14 histórico desde #52 | se queda | 2026-09-30 |
| `docs/restore_log.md` | referencia-viva | registro del simulacro de restauración; lo escribe scripts/db_restore_test.sh | se queda | 2026-09-26 |
| `docs/supply-chain.md` | referencia-viva | seguridad de la cadena de suministro (22.4) | se queda [sin verificar] | 2026-09-26 |
| `docs/ESTADO_AUTOMATICO.md` | referencia-viva | informe de estado automático (`scripts/estado.py`), dónde programarlo y foto de las sesiones del 2026-10-05 | se queda | 2026-10-05 |
| `docs/SESIONES.md` | normativo-vivo | sesiones en paralelo S1–S6: qué ficheros escribe cada una (bus #89) | se queda | 2026-10-04 |
| `docs/STATUS.md` | histórico | registro por sesión; no se reescribe hacia atrás (solo se añaden entradas) | se queda | 2026-09-30 |
| `docs/CHANGELOG.md` | histórico | cambios por versión, ES y EN; solo se añaden entradas | se queda | 2026-10-01 |

## `docs/` — subcarpetas

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/analisis-estrategico/README.md` | referencia-viva | análisis de la sesión bf, no normativo (lo dice su README) | se queda | 2026-09-30 |
| `docs/design/admin-spec.md` | referencia-viva | spec del panel de admin (22.1) | se queda [sin verificar] | 2026-09-23 |
| `docs/design/auth-hardening.md` | referencia-viva | spec de endurecimiento de auth (22.3, DONE) | se queda [sin verificar] | 2026-09-23 |
| `docs/design/decisiones-24.0.md` | referencia-viva | decisiones de identidad visual 24.0/24.1 | se queda | 2026-09-25 |
| `docs/archive/i18n-audit.md` | histórico | auditoría i18n del 2026-09-19, marcada «Histórico» por ella misma | archivado el 2026-10-01 | 2026-09-25 |
| `docs/design/identidad.md` | referencia-viva | guía de tokens de diseño (24.1) | se queda | 2026-09-28 |
| `docs/design/threat-model-stride.md` | referencia-viva | modelo de amenazas STRIDE (2026-09-23) | se queda [sin verificar] | 2026-09-23 |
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
| `docs/ui-snapshots/34.1/README.md` | histórico | evidencia de capturas de 34.1 | se queda (junto a sus PNG) | 2026-09-28 |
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
| `docs/ui-snapshots/design-v2/README.md` | histórico | evidencia de capturas de los pasos 4 y 5 del port design/v2 (Rutas y Lección) | se queda (junto a sus PNG) | 2026-10-01 |
| `docs/MAPA_PRODUCTO.md` | referencia-viva | inventario de rutas, pantallas y subvistas con el documento que especifica cada una y sus huecos; `check_docs.py` exige que nombre todo lo que existe | se queda | 2026-10-01 |
| `docs/ml/rag_scaling_39_32.md` | referencia-viva | 39.32: por qué `test_rag_self_retrieval` era O(N²) y las cifras reales antes/después del índice invertido + muestra fija en `RAGIndex.retrieve()` | se queda | 2026-10-02 |
| `docs/ml/beta_binomial_calibration_14_8.md` | referencia-viva | 14.8: validación por simulación (recuperación de parámetros + curva de calibración + Brier score) del predictor beta-binomial de aprobado, con datos simulados mientras H.10 bloquea los reales | se queda | 2026-10-02 |
| `docs/ml/irt_calibration_14_10.md` | referencia-viva | 14.10: calibración JMLE de dificultad/discriminación de ítems IRT validada por simulación (recuperación de parámetros), el bug de `OverflowError` en `fisher_information` que encontró, y por qué `update_ability` no sirve para recalcular una historia completa | se queda | 2026-10-02 |
| `docs/ml/ab_bkt_vs_dkt_32_2.md` | referencia-viva | 32.2: diseño del experimento A/B BKT vs DKT (framework 24.14, regla de adopción literal del ledger) y análisis de potencia (D7 y AUC, fórmula cerrada cruzada con Monte Carlo) — preparado, sin activar, bloqueado por H.10 | se queda | 2026-10-02 |
| `docs/ml/engine_sim_51_3.md` | referencia-viva | 51.2–51.3: el motor entero (Elo, BKT, FSRS, banda y prueba de nivel de producción) frente a alumnos simulados; cifras con 5 semillas, la puerta lenta y los hallazgos para 51.4 | se queda | 2026-10-28 |
| `docs/ml/domain_report_14_9.md` | referencia-viva | 14.9: la aritmética del informe de dominio verificable (N de M skills, respuestas/semanas, % a la primera) lista y probada; por qué la URL pública en sí (token + migración + endpoint) queda fuera de mi terreno, con un NECESITO a S1 | se queda | 2026-10-02 |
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
| `docs/legal/revision-terminos-privacidad-2026-10-04.md` | legal | 7 propuestas (Oleada 0.12/D.8) sobre contradicciones verificadas en Términos/Privacidad/Reembolsos publicados, con 2 opciones cada una | se queda, DRAFT, pendiente de NECESITO (dueño) | 2026-10-04 |
| `docs/legal/community-guidelines.es.md` | legal | texto mínimo de moderación para App Store 1.2/1.2.1 (ledger 19.11); no registrado en `scripts/check_legal_facts.py` EXPECTED_DOCS (fuera de mi terreno tocar ese script) | se queda, DRAFT sin publicar | 2026-10-02 |
| `docs/legal/community-guidelines.en.md` | legal | par EN del anterior | se queda, DRAFT sin publicar | 2026-10-02 |
| `docs/legal/README.md` | legal | textos legales ES/EN | no se toca el texto; contradicciones abajo | 2026-09-26 |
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

| Documento | Clase | Por qué | Acción | Último commit |
|---|---|---|---|---|
| `docs/TRANSFORMATION_RECONCILIATION_2026-11-28.md` | histórico-vivo | mapa W0–W7, reconciliación de series históricas, revisión de #488 y 13 PR fuente, solapamientos, higiene y gates de aceptación; §37 es el corte vigente de esta revisión | se amplía con snapshots fechados; no sustituye el ledger ni las ADR. Los apartados antiguos se conservan como historia, no como estado actual | 2026-11-28 |
| `docs/engineering/ADR_IMPLEMENTATION_MATRIX.md` | histórico | matriz BUILD-08 anclada al corte `58a90c6b` | conservar como snapshot; contrastar cada ADR con master antes de reutilizar estados | 2026-11-16 |
| `docs/engineering/BUILD_BASELINE.md` | histórico | baseline BUILD-08, ramas y estado anterior de PR #480 | conservar como snapshot de 2026-11-16; no usar como HEAD actual | 2026-11-16 |
| `docs/engineering/BUILD_CANONICAL_SPECIFICATION.md` | histórico | especificación redactada durante BUILD-08; duplica parcialmente la serie 55 | conservar como referencia histórica; la serie 55 vigente se indexa en `docs/IMPLEMENTATION_MASTER_PLAN.md` | 2026-11-16 |
| `docs/engineering/BUILD_DOCUMENTATION_INDEX.md` | histórico | índice de artefactos y entregables del ciclo BUILD-08 | conservar; sus referencias se deben comprobar antes de usarlas | 2026-11-16 |
| `docs/engineering/FINAL_BUILD_ACCEPTANCE_REPORT.md` | histórico | aceptación BUILD-08 con recuentos de tests y estado de dominios del corte 2026-11-16 | conservar como informe histórico; no equivale a aceptación del master actual | 2026-11-16 |
| `docs/engineering/MASTER_DEVELOPMENT_BACKLOG.md` | histórico | backlog del ciclo BUILD-08, con estados y responsables propios de ese corte | conservar; no sustituye `AUTONOMOUS_STATE.md` | 2026-11-16 |
| `docs/engineering/PR_INTEGRATION_LEDGER.md` | histórico | inventario de PRs/ramas y autorización del ciclo BUILD-08 | conservar como snapshot; el estado vigente se comprueba en GitHub y en el ledger | 2026-11-16 |
| `scripts/content_qa/piloto_lecciones_sonnet/INFORME.md` | histórico | informe del primer piloto de lecciones largas, no superado | conservar como evidencia del criterio de parada; no incorporar las lecciones al catálogo | 2026-11-06 |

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



## Higiene del árbol Git — corte 2026-11-28

Revisión de nombres, tamaños y tipos de ruta sobre el árbol recursivo del commit de referencia `544431391d08c56fa8e493a6666b8e2b00d52273` (árbol completo, respuesta no truncada):

- **5.386 entradas:** 4.980 blobs y 406 árboles/directorios.
- No aparecieron artefactos reconocibles de build/cache/runtime en estas rutas: `node_modules/`, `dist/`, `build/`, `coverage/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `.next/`, `.gradle/`, `.venv/`, `venv/`, `*.tmp`, `*.temp`, `*.bak`, `*.orig`, `*.rej`, `*.swp`, `*.log`, `.DS_Store` y `Thumbs.db`.
- Hay **14 blobs vacíos**, todos con una función legítima: 13 `__init__.py` (marcadores de paquetes Python) y un `.gitkeep` que mantiene el directorio de resultados de detección. Se conservan.
- Los archivos grandes reconocidos incluyen la especificación HTML del Command Center (referenciada por el registro de espacios y `docs/COMMAND_CENTER.md`) y vídeos de marketing entregados en `marketing/reel-v3/` y `marketing/reel-v4/`. No se clasifican como basura.
- Las carpetas `scripts/content_qa/*_wip/`, `lote_track15/out/`, pilotos y `reservadas_37_24/wip/` son artefactos de QA o trabajo en curso. Sus READMEs dicen que no deben integrarse en runtime ni tocar `content/` automáticamente. Se conservan como evidencia y quedan fuera de CI/producto salvo ejecución deliberada y revisada.
- `scripts/content_qa/piloto_lecciones_sonnet/INFORME.md` registra un piloto **NO SUPERADO** con defectos de fuente/copia y calidad en varias lecciones. Es evidencia de un criterio de parada; no se borrará ni se promoverá el contenido del piloto al catálogo.
- `scripts/placeholder_known.json` contiene actualmente `[]`, pero `scripts/check_question_bank.py` lo lee activamente como la lista decreciente de IDs conocidos de preguntas de relleno (test `test_sin_relleno.py`, regla 39.37). No es un archivo sobrante.
- `scripts/db_backup.sh` es un script operativo de respaldo, no un artefacto de backup.
- `frontend/.env.production` contiene dos claves `VITE_API_URL` y `VITE_FEEDBACK_EMAIL`; por su prefijo `VITE_` son configuración expuesta al cliente, no credenciales secretas. `.env.example` también parece ser plantilla. No se hallaron coincidencias con patrones comunes de tokens/llaves privadas en las inspecciones textuales puntuales.

**Resultado de limpieza:** en este corte no se identificó un archivo que pueda eliminarse con seguridad. No se borró ningún archivo. Los resultados WIP/QA quedan conservados y segregados; los archivos grandes preservan diseño/material de marketing intencional.

**Límite importante:** esto es un barrido de árbol + inspección de rutas y una pequeña muestra de contenidos, no un escaneo completo de secretos ni auditoría de cada archivo binario/textual. Antes de release todavía deben correr secret scanning (por ejemplo, el mecanismo aprobado del repositorio), licencia/supply-chain y análisis de contenido en el runner; un resultado sin coincidencias aquí no equivale a certificación de ausencia de secretos.
