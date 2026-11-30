# Whetzy — matriz inicial de reconciliación D01–D15
**Fecha:** 2026-11-30 · **PR:** #489 · **Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**SHA de referencia al crear:** `84f3f152192ea1c60f6b3da6c0e8d9b75ce85ff2`

## Alcance y cautela

Esta matriz es el arranque de T04. El crosswalk estratégico de ADR-101 se toma de `docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md` §7. Las referencias de ledger se toman únicamente de las notas explícitas de integración en `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`. **No es una auditoría de implementación**: no se afirma que un dominio esté construido, probado o aceptado. Los paths, contratos, consumidores y ejecuciones exact-SHA se completarán con inspección de código y pruebas.

| Dominio | Oleadas canónicas | Referencias de ledger explícitas en catálogo | Estado de reconciliación |
|---|---|---|---|
| D01 Cognitive Digital Twin | W0, W1, W2, W4, W5, W6, W11 (transversal) | 55.11, 55.14, 32.5, 32.6, 51.4 | INCOMPLETE — mapear código/provenance/evidencia |
| D02 Autonomous Curriculum Intelligence | W0, W2, W11 | Series de contenido existentes, sin IDs concretos en nota de integración | INCOMPLETE — localizar filas exactas |
| D03 Professional Engineering Simulator | W4 | No se cita ID concreto; conservar Monaco/Pyodide/sql.js/Worker como baseline | INCOMPLETE — revisar runtime y aislamiento |
| D04 Real-World Scenario Engine | W4, W2 | No se cita ID concreto | INCOMPLETE — proyectos/escenarios/rúbricas |
| D05 Evidence & Competency Passport | W1, W4, W7, W8, W11 | No se cita ID concreto | INCOMPLETE — credenciales, privacidad y verificación |
| D06 Scientific Learning Intelligence | W2, W9, W11 | 32.2, 55.13, 55.15 | INCOMPLETE — evaluación offline/shadow y cohortes |
| D07 Social Learning & Community Intelligence | W5, W8, W10 | No se cita ID concreto | INCOMPLETE — validar necesidad, moderación y privacidad |
| D08 Career & Workforce Intelligence | W7, W8, W10 | No se cita ID concreto | INCOMPLETE — perfiles, skills y fuentes laborales |
| D09 AI Governance & Model Intelligence | W1, W6, W9, W11 | No se cita ID concreto | INCOMPLETE — inventario de modelos, prompts, costes y fallback |
| D10 Global Platform & Interoperability | W0, W3, W8, W9, W11 | No se cita ID concreto | INCOMPLETE — APIs, estándares y compatibilidad |
| D11 Business Intelligence & Unit Economics | W7, W9, W10 | No se cita ID concreto | INCOMPLETE — definiciones, fuentes y conciliación |
| D12 Reliability & Resilience Engineering | W0, W1, W9, W11 | No se cita ID concreto | INCOMPLETE — SLO, backups, restore y DR |
| D13 Trust, Integrity & Anti-Abuse | W1, W4, W5, W8, W11 | No se cita ID concreto | INCOMPLETE — controles, falsos positivos y apelaciones |
| D14 Universal Learning Accessibility | W3, W6, W11 | No se cita ID concreto | INCOMPLETE — WCAG, auditoría manual y automática |
| D15 Product Intelligence & Continuous Discovery | W0, W3, W7, W10, W11 | No se cita ID concreto | INCOMPLETE — eventos, feedback y privacidad |

## Hallazgos iniciales del ledger

- `docs/AUTONOMOUS_STATE.md` no contiene referencias textuales a ADR-101 ni a D01–D15; por tanto, el crosswalk estratégico existe en documentos de aprobación, pero todavía no está expresado como trazabilidad directa en las filas del ledger.
- En la inspección estática se localizaron cinco filas con PRI 0: 31.1, 31.5, 31.8, 41.3 y 42.1. No se altera su prioridad ni su estado; requieren interpretación del protocolo y validación mediante `scripts/ledger.py next/check`.
- El escaneo simple de la tabla identificó 203 filas con forma de ID y ningún ID repetido en ese conjunto; esto no sustituye al parser canónico.
- `scripts/ledger.py` documenta `next`, `show`, `series`, `blocked`, `inv`, `stats`, `check`, `fases` y `cost`; no se ejecutó en un checkout local durante esta sesión.

## Siguiente trabajo

Para cada dominio, completar columnas adicionales: paths exactos; modelo/schema/API/migración; consumidores; tests; comando/entorno; SHA y artefacto; gaps confirmados; IDs de ledger existentes; riesgo; aceptación. Crear tareas nuevas solo después de demostrar que no existe una fila equivalente y siguiendo el proceso del ledger. 


## Reconciliación adicional — candidatos de ledger por dominio (búsqueda textual)

Los IDs siguientes son **candidatos de trazabilidad**, no asignaciones aprobadas ni prueba de que el dominio esté implementado. Se obtuvieron buscando términos en títulos/filas del ledger; cada fila debe abrirse con `ledger.py show ID` y verificarse contra código, contratos, consumidores y criterios antes de cerrar el crosswalk.

| Dominio | IDs candidatos encontrados | Nota de cautela |
|---|---|---|
| D01 Cognitive Digital Twin | 24.4, 32.2, 32.5, 32.6, 42.1, 51.4, 55.11, 55.14 | Motores y evidencia cognitiva; 32.2/42.1 tienen bloqueos de datos/decisión; 55.11/55.14 aún abiertos |
| D02 Autonomous Curriculum Intelligence | 14.13, 17.5, 18.10, 37.1, 37.6, 37.7, 37.8, 37.9, 37.11, 37.15 | Contenido, cobertura, fuentes y proyectos; no todos son trabajo de currículo autónomo |
| D03 Professional Engineering Simulator | 40.2, 40.4, 40.10, 40.11, 40.12, 53.11 | Widgets, ejecución y playground; 40.2 parcial y 40.4 depende de 40.2 |
| D04 Real-World Scenario Engine | 37.11, 40.8, 43.6, 50.3, 50.4 | Proyectos y colaboración; verificar si las filas cubren escenarios empresariales y rúbricas |
| D05 Evidence & Competency Passport | 14.7, 37.10, 37.13, 55.14, 55.17 | Certificaciones, evidencia y contratos; 55.14/55.17 siguen abiertos |
| D06 Scientific Learning Intelligence | 11.8, 14.10, 24.4, 32.2, 42.1, 51.4, 55.13, 55.15 | Psicometría/calibración; 11.8 HUMAN-BLOCKED, 14.10 bloqueado por datos, 55.15 por H.10 |
| D07 Social Learning & Community Intelligence | 40.7, 52.4, 53.9 | Comunidad y capa social; no abrir funciones hasta validar moderación y privacidad |
| D08 Career & Workforce Intelligence | 26.4, 27.7, 37.12, 55.12 | Career-switcher, competencia laboral y taxonomía de skills; requiere validar fuentes y utilidad |
| D09 AI Governance & Model Intelligence | 21.5, 37.4, 40.5, 40.6, 50.4, 55.9, 55.14, 55.15 | Tutor, governance, fuentes y coste; 55.9/55.15 bloqueadas |
| D10 Global Platform & Interoperability | 23.3, 26.9, 28.1, 39.10, 40.2, 50.2, 52.7, 53.15 | i18n, API, UX y landing; falta identificar estándares/interoperabilidad externa |
| D11 Business Intelligence & Unit Economics | 17.14, 19.3, 24.6, 55.3, 55.4, 55.10 | Billing, wallet y economía; 55.10 bloqueada por H.29; pagos/payouts apagados |
| D12 Reliability & Resilience Engineering | 31.1, 42.3, 54.6, 55.2, 55.8 | Staging, E2E, observabilidad; 31.1 HUMAN-BLOCKED y 54.6 HUMAN-BLOCKED |
| D13 Trust, Integrity & Anti-Abuse | 34.4, 39.26, 42.3, 52.5 | Auth, seguridad y flujos sensibles; búsqueda textual incompleta para threat model/antiabuso |
| D14 Universal Learning Accessibility | 24.2, 39.10, 52.2 | Evidencia a11y parcial en landing; no aparece un programa WCAG completo por búsqueda textual |
| D15 Product Intelligence & Continuous Discovery | 31.5, 31.6, 42.3, 54.5, 55.3, 55.13 | Analítica/experimentos; decisiones de dueño pendientes, datos de experimento limitados |

**Criterio de aceptación T04:** cada dominio tendrá al menos una fila canónica o una decisión documentada de que no existe; no se crean filas nuevas por similitud semántica. Los candidatos anteriores se deben revisar y deduplicar antes de considerarlos vinculaciones finales.
