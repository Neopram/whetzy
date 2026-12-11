# ADR inventory and implementation audit — 2026-11-30

**Target:** `Neopram/whetzy`  
**Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**Decision source:** `docs/DECISIONS.md` blob `bf0541438f09dfddcac276ebbe9c2ea3e92ce86c`  
**Decision headings found:** 96

## Audit semantics

This inventory is deliberately conservative. It records the current decision-log inventory, not proof of implementation. Every row below is **UNASSESSED_IMPLEMENTATION** until the exact decision is traced to current code, API/schema, data migration, consumers, tests and runtime evidence. A title/qualifier may identify a withdrawn or superseded decision, but implementation compliance must still be checked against the governing successor.

- `UNASSESSED_IMPLEMENTATION`: no complete current-branch trace established.
- `GOVERNANCE_REVIEW_REQUIRED`: decision title/qualifier indicates proposal, withdrawal, rejection, amendment or delegation; inspect canonical body and signature before implementation assessment.
- `IMPLEMENTATION_VERIFIED`: not assigned by this inventory; requires executed evidence on the candidate SHA.

## Complete heading inventory

| ADR | Decision heading | Decision-log qualifier | Implementation status |
|---|---|---|---|
| ADR-1 | Monolith, not microservices | 2026-09-07 | UNASSESSED_IMPLEMENTATION |
| ADR-2 | Groq + qwen3.8-27b for AI tutor | 2026-09-07 | UNASSESSED_IMPLEMENTATION |
| ADR-3 | Alembic with auto-stamp in start.sh | 2026-09-08 | UNASSESSED_IMPLEMENTATION |
| ADR-4 | DKT with torch optional + EWA fallback | 2026-09-08 | UNASSESSED_IMPLEMENTATION |
| ADR-5 | Ledger-based orchestration | 2026-09-08 | UNASSESSED_IMPLEMENTATION |
| ADR-6 | Parallel workers over shared files | 2026-09-08 | UNASSESSED_IMPLEMENTATION |
| ADR-7 | Recurring cron task for session continuity | 2026-09-08 | UNASSESSED_IMPLEMENTATION |
| ADR-8 | Raw token never stored; SHA-256 hash only | 2026-09-08 | UNASSESSED_IMPLEMENTATION |
| ADR-9 | Executable practice is measured per track, and some tracks are exempt | 2026-09-15 | UNASSESSED_IMPLEMENTATION |
| ADR-10 | JavaScript runtime via Blob-URL Web Worker, not eval or iframe | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-11 | Contenido solo desde fuentes gratuitas y legales | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-12 | Herramientas externas de autoría fuera de la app; notebooklm-mcp no se adopta | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-13 | Social login antes de tiendas; Sign in with Apple obligatorio en cuanto exista otro OAuth | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-14 | Modelos y tokens: sin Opus ni Fable en sesiones autónomas; Haiku por defecto | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-15 | Coste cero hasta 5.000 usuarios | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-16 | Rail de pagos y entidad: decidir con datos, no con prisa | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-17 | Español e inglés son dos segmentos, un producto | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-18 | Despliegue autónomo: un solo push verificado por sesión | ACEPTADA 2026-09-18; resuelve H.16 | UNASSESSED_IMPLEMENTATION |
| ADR-19 | Preparado para un millón sin pagar por un millón | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-20 | Verificación adversaria obligatoria para cada DONE | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-21 | Precio Pro $14.99/mes | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-22 | B2B antes que escalar B2C | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-23 | YouTube como canal de distribución primario | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-24 | Ventana de adquisición Coursera+Udemy | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-25 | Meta de contenido: 100 cursos × 27 tracks | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-26 | Serie 24 scope completo: UI/UX + competencia + video | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-27 | Distribución dual ES + EN con canales separados | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-28 | Segmentos de usuario: 5 personas con flujos diferenciados | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-29 | Marketplace de instructores: revenue share 70/30 | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-30 | Stack de producción de video 100% gratuito y legal | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-31 | Competencia indirecta: coexistir y posicionarse como "el siguiente paso" | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-32 | Métricas de producto: benchmarks del mercado como norte | 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-33 | No hay token ni criptomoneda propia | RECHAZADO 2026-09-18 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-34 | Créditos Whetzy: economía cerrada, sin valor externo | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-35 | Referidos por activación y códigos autogenerados de cinco tipos | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-36 | Stablecoin como rail de pago, nunca como activo | ACEPTADA 2026-09-18; subordinada a H.19 | UNASSESSED_IMPLEMENTATION |
| ADR-37 | Credenciales verificables: Open Badges 3.0 obligatorio, cNFT opcional | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-38 | track32 Solana/Web3 developer en español; segmento 6; Superteam como canal | ACEPTADA 2026-09-18 | UNASSESSED_IMPLEMENTATION |
| ADR-39 | El panel /admin se autentica solo con JWT role=owner; X-Admin-Key no se extiende a él | ACEPTADA 2026-09-19 | UNASSESSED_IMPLEMENTATION |
| ADR-40 | La memoria del proyecto es el repositorio, no un servicio externo | ACEPTADA 2026-09-19 | UNASSESSED_IMPLEMENTATION |
| ADR-41 | Precios y reparto del marketplace: Pro 14,99 $, Pro Max 19,99 $, Creador 99,99 $, 80/20 por venta | DUEÑO, 2026-09-24 | UNASSESSED_IMPLEMENTATION |
| ADR-45 | Control total de la sesión: rama + PR; master lo fusiona el dueño a mano | ACEPTADA 2026-09-24; era «ADR-41» en el PR #7 hasta que `master` ocupó ese número con los precios del dueño | UNASSESSED_IMPLEMENTATION |
| ADR-46 | HISTÓRICA; sustituida por ADR-53: catálogo total ≥ 50 cursos por track sobre corpus abierto | ACEPTADA 2026-09-24 | UNASSESSED_IMPLEMENTATION |
| ADR-47 | Valores por defecto de la cola humana, para que la sesión no se detenga | ACEPTADA 2026-09-24; numerada 47 el 2026-09-25 porque `master` ya tenía ADR-41…44 ocupadas por decisiones paralelas del dueño | UNASSESSED_IMPLEMENTATION |
| ADR-48 | Documentos de planificación paralelos se archivan; el ledger es el único plan | ACEPTADA 2026-09-24 | UNASSESSED_IMPLEMENTATION |
| ADR-49 | Pro Max = tutor IA ilimitado; certificación a 39,99 $ de pago único | DUEÑO, 2026-09-25 | UNASSESSED_IMPLEMENTATION |
| ADR-50 | Aprobación en bloque del dueño y decisiones de la noche del 2026-09-26 | DUEÑO en bloque; valores elegidos por la sesión | UNASSESSED_IMPLEMENTATION |
| ADR-51 | Decisiones de la sesión del 2026-09-26 por la noche | delegación total del dueño; valores elegidos por la sesión | UNASSESSED_IMPLEMENTATION |
| ADR-52 | Política de modelos del dueño | DUEÑO, 2026-09-27; sustituye la línea de modelos de ADR-50 y su enmienda del 2026-09-26 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-53 | HISTÓRICA; sustituida por ADR-54: plan del catálogo por cobertura, suelo competitivo, ideal por temario, simulacros reservados y prioridad por demanda | DUEÑO, 2026-09-30; cifras elegidas por la sesión con fuentes; sustituye la meta de volumen de ADR-46 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-54 | Catálogo uniforme 32 × 10 (2026-10-01, decisión del dueño). Sustituye el suelo y el ideal de ADR-53. | — | GOVERNANCE_REVIEW_REQUIRED |
| ADR-55 | Fuente legal canónica: lo publicado | 2026-10-01; el dueño lo delegó en la sesión: «investiga, asume los roles que debas» | UNASSESSED_IMPLEMENTATION |
| ADR-56 | Fin de la pausa de sesiones | DUEÑO, 2026-10-01 | UNASSESSED_IMPLEMENTATION |
| ADR-57 | Referidos abiertos ya, sin esperar al «cuándo» de ADR-35 | DUEÑO, 2026-10-01 | UNASSESSED_IMPLEMENTATION |
| ADR-58 | Los créditos no compran simulacros ni cursos: el acceso lo da el plan; política de privacidad con IP y navegador | DUEÑO, 2026-10-02 | UNASSESSED_IMPLEMENTATION |
| ADR-59 | Autoría de contenido: Sonnet 5 escribe desde la fuente, por Workflow, en paralelo al piloto | DUEÑO, 2026-10-03; enmienda la fila de autoría de ADR-52 y el punto 7 de ADR-54 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-60 | Decisiones de producto del 2026-10-10: Knowledge/Retention/Readiness, principio rector y Career Path | DUEÑO | UNASSESSED_IMPLEMENTATION |
| ADR-61 | Decisiones del dueño tras la auditoría de integración y de docs | DUEÑO, 2026-10-09; transcrito el 2026-10-16 por la Oleada 0; **confirmado fiel por el dueño el 2026-10-22, salvo la edad mínima: 16 años**, ADR-70 | UNASSESSED_IMPLEMENTATION |
| ADR-62 | Contenido nuevo en espera por consumo de tokens; el contenido de estudio queda como deuda registrada | PROPUESTA de la sesión, 2026-10-16; **firmada por el dueño el 2026-10-22: se mantiene la pausa**, ADR-70 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-63 | Política de evidencia por fuente y prior del onboarding | PROPUESTA de la sesión, 2026-10-16; **firmada por delegación el 2026-10-22**, ADR-69 #5 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-65 | Flujo del alumno listo para pruebas | DECIDIDO por delegación expresa del dueño, 2026-10-17 | UNASSESSED_IMPLEMENTATION |
| ADR-66 | Alta con correo | DECIDIDO por el dueño, 2026-10-17, al fusionar #240 | UNASSESSED_IMPLEMENTATION |
| ADR-67 | Decisiones D1–D4 de la serie 46 | DECIDIDO por el dueño, 2026-10-19 | UNASSESSED_IMPLEMENTATION |
| ADR-68 | Fin del veto a la analítica y pase de movimiento por toda la app | DECIDIDO por el dueño, 2026-10-20 | UNASSESSED_IMPLEMENTATION |
| ADR-69 | Decisiones delegadas del 2026-10-22: cola humana con su valor recomendado | DECIDIDO por delegación expresa del dueño | UNASSESSED_IMPLEMENTATION |
| ADR-70 | Decisiones del dueño del 2026-10-22: precios que faltaban, titular, edad mínima y contenido | DUEÑO; y por delegación lo marcado | UNASSESSED_IMPLEMENTATION |
| ADR-71 | Decisiones de UI del 2026-10-23, tomadas por delegación del dueño | DELEGACIÓN | UNASSESSED_IMPLEMENTATION |
| ADR-72 | Lenguaje visual «estilo Duo» aprobado por el dueño el 2026-10-25: relieve, efectos y un solo PR | DUEÑO | UNASSESSED_IMPLEMENTATION |
| ADR-73 | Porcentajes que quedaban ante el alumno e iconos que faltaban, 2026-10-25 | DELEGACIÓN | UNASSESSED_IMPLEMENTATION |
| ADR-74 | Compras dentro de la app: RevenueCat con StoreKit y Google Play Billing, 2026-10-26 | DUEÑO | UNASSESSED_IMPLEMENTATION |
| ADR-75 | Hoy: una sola acción, el detalle plegado | DUEÑO, 2026-10-26 | UNASSESSED_IMPLEMENTATION |
| ADR-76 | Huecos legales del 2026-10-26: ley griega, analítica, normas y marcas | DUEÑO | UNASSESSED_IMPLEMENTATION |
| ADR-77 | Paddle solo en la web y la app nativa solo con email, 2026-10-26 | DUEÑO | UNASSESSED_IMPLEMENTATION |
| ADR-78 | Proyectos: verificación, contenido, tutor, creadores, entradas y créditos | PROPUESTA de la sesión, 2026-10-26; FIRMADA por el dueño el 2026-10-27, H.64: ver «Firma» al final | GOVERNANCE_REVIEW_REQUIRED |
| ADR-79 | Tipografía disciplinada sin rediseño | DUEÑO, 2026-10-26 | UNASSESSED_IMPLEMENTATION |
| ADR-80 | Sistema Evidencia: una gramática visual para toda la app y la landing | PROPUESTA de la sesión, 2026-10-26; el dueño pidió proceder; FIRMADA el 2026-10-27, H.65: ver «Firma» al final | GOVERNANCE_REVIEW_REQUIRED |
| ADR-81 | Decisiones del dueño del 2026-10-27: orden de trabajo, B1–B7, datos y CI | DUEÑO, 2026-10-27 | UNASSESSED_IMPLEMENTATION |
| ADR-82 | Serie 52: la interfaz al nivel gráfico de las referencias; dirección 52.0 aprobada | DUEÑO, 2026-10-28 | UNASSESSED_IMPLEMENTATION |
| ADR-83 | El examen certificador se cobra ya y también se desbloquea con créditos | DUEÑO, 2026-10-28; aclara ADR-58 | UNASSESSED_IMPLEMENTATION |
| ADR-84 | Titular en los textos legales, qué se cobra en noviembre y banco reservado | DUEÑO, 2026-10-29 | UNASSESSED_IMPLEMENTATION |
| ADR-85 | Vuelve el contenido nuevo, por lotes y empezando por la práctica de certificación | DUEÑO, 2026-10-29 | UNASSESSED_IMPLEMENTATION |
| ADR-86 | Serie 53: Whetzy idéntico a las maquetas neón; la ejecuta dreamy-faraday | DUEÑO, 2026-10-30; sustituye ADR-82 #3 y #4 en lo visual | GOVERNANCE_REVIEW_REQUIRED |
| ADR-87 | Sistema de diseño global v2: una sola norma para toda la app | DUEÑO, 2026-10-31; amplía ADR-86 | UNASSESSED_IMPLEMENTATION |
| ADR-88 | «Idéntico a la maqueta»: qué significa y cómo se mide | DUEÑO, 2026-10-31; amplía ADR-86 y ADR-87 | UNASSESSED_IMPLEMENTATION |
| ADR-89 | Control total del dueño para cerrar la serie 53: las pantallas sin maqueta se construyen con el lenguaje neón, sin lámina previa | DUEÑO, 2026-10-31; enmienda ADR-88 #4 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-90 | Modelos de autoría y revisión: Haiku 5.5 escribe y revisa bajo la puerta G1 | PROPUESTA, 2026-10-31; **RETIRADA por el dueño el 2026-11-06**, ADR-99 #1: sigue ADR-59, Sonnet escribe y revisa | GOVERNANCE_REVIEW_REQUIRED |
| ADR-91 | Tamaño por track según su temario, no por la media del mercado | PROPUESTA, 2026-10-31; **FIRMADA solo para track01–03 el 2026-11-06**, ADR-99 #2: el resto sigue en 32 × 10 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-92 | Lección larga: formato, esquema y autoría | PROPUESTA, 2026-10-31; **FIRMADA por el dueño el 2026-11-06** | GOVERNANCE_REVIEW_REQUIRED |
| ADR-93 | Sistema visual v3: Manrope, escala 32/24/18/16/14/12/11, paleta y estados; sin barra de escritorio | DUEÑO, 2026-10-31; enmienda ADR-87 #3, #4 y #6 | GOVERNANCE_REVIEW_REQUIRED |
| ADR-94 | Vender el resultado, no la receta: qué se publica del motor adaptativo | DUEÑO, 2026-11-01; enmienda ADR-71 y ADR-80 §E | GOVERNANCE_REVIEW_REQUIRED |
| ADR-95 | Command Center: sin escritura en producción, costes de IA con fuente verificable y módulos futuros condicionados | DUEÑO, 2026-11-01; transcrita | UNASSESSED_IMPLEMENTATION |
| ADR-96 | Enmienda propuesta a ADR-72 y ADR-82 #5: el camino de Rutas es una lista y su nodo no lleva relieve | propuesta de la sesión, 2026-10-31; **FIRMADA por el dueño el 2026-11-01** | GOVERNANCE_REVIEW_REQUIRED |
| ADR-97 | Aceptación en bloque del 2026-11-01: las recomendaciones de la sesión coordinadora pasan a ser decisiones del dueño | DUEÑO, 2026-11-01 | UNASSESSED_IMPLEMENTATION |
| ADR-98 | Cuatro decisiones del dueño tras el informe de una sesión paralela | DUEÑO, 2026-11-01 | UNASSESSED_IMPLEMENTATION |
| ADR-99 | Aceptación en bloque del 2026-11-06: las 18 decisiones del plan de contenido | DUEÑO, 2026-11-06 | UNASSESSED_IMPLEMENTATION |
| ADR-100 | Las rutas de script exigen HMAC en todos los entornos; la clave en claro X-Admin-Key ya no se acepta | DUEÑO, 2026-11-02; enmienda ADR-39 | GOVERNANCE_REVIEW_REQUIRED |

## Required closure protocol — each ADR

1. Read the full ADR body, including owner signature, amendments, links and referenced decisions.
2. Resolve the effective decision after supersession, withdrawal, partial approval and scope limits.
3. Identify affected code, API contracts, schemas, migrations, frontend/mobile consumers, provider integrations, legal/content obligations and operations.
4. Add exact path and symbol references; identify gaps and contradictions.
5. Link executable tests and run them on the exact candidate SHA; record command, environment, result and artifact.
6. For external/production-only obligations, mark `BLOCKED` with the required credential, service, owner or approval. Never infer PASS from source.
7. Update `docs/engineering/ADR_IMPLEMENTATION_MATRIX.md` and the ledger only after evidence exists.

## Known matrix defect

The previous matrix explicitly left ADR-28…ADR-86 unclassified and used a historical code baseline. It also predates ADR-100. It must not be used as a complete current-branch compliance statement.

## Release rule

The ADR audit is not closed while any active decision is unassessed, any conflict lacks a signed resolution, or any required implementation/test/runtime evidence is missing. This inventory does not grant release approval.
