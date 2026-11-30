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
