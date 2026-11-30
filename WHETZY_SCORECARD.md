> **Current branch status addendum — 2026-11-30 13:06 UTC:** This scorecard's body is a historical snapshot (version 2 generated 2026-11-02) and must not be read as a current score. At the inspected candidate `4c7da05edae7e07c72a44f332cf2c9d2351575a8`, PR #489 is OPEN / DRAFT / unmerged; branch `feat/whetzy-clean-transform-2026-11-28`; base `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`; 1,548 commits ahead / 0 behind; 441 changed files; +41,595 / −3,288. The exact-HEAD workflow run `46425079428` ended with backend/frontend/E2E/Android all failing before execution (`runner_id=0`, `steps=[]`). The current Git tree contains 94 Python files under `backend/alembic/versions/`; this is a file count, **not** proof of a single Alembic head or successful migration lifecycle. The ADR inventory has 96 decision headings through ADR-100, but implementation compliance remains incompletely audited. Migration graph/lifecycle, security, payment sandbox, Track30 sign-offs, backup/restore, rollback and Owner acceptance remain unverified or blocked. **No global percentage is valid.** See [release readiness](docs/RELEASE_READINESS_2026-11-30.md), [ADR inventory](docs/engineering/ADR_INVENTORY_AUDIT_2026-11-30.md), and [ADR traceability audit](docs/engineering/ADR_TRACEABILITY_AUDIT_2026-11-30.md).

> **Versión 2 · generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

> **Alcance:** tarea exclusivamente de **análisis y documentación**. No se implementa ningún dashboard, backend, endpoint, modelo, migración, automatización, integración, Command Center, almacenamiento de evidencias ni cambio de Dockerfile. La versión 1 de este cuadro (120 dimensiones con porcentajes manuales) está en el commit `418c9d6a` de esta rama.

# WHETZY — Inventario consolidado y cuadro técnico-operativo (v2)

Sustituye al cuadro v1 como documento de referencia. Detalle del análisis 121–160: [`WHETZY_ASSURANCE_DIMENSIONS_121_160.md`](WHETZY_ASSURANCE_DIMENSIONS_121_160.md). Diagnóstico y evolución: [`WHETZY_EXECUTIVE_DIAGNOSIS.md`](WHETZY_EXECUTIVE_DIAGNOSIS.md). Discrepancias: [`WHETZY_HISTORICAL_DISCREPANCIES.md`](WHETZY_HISTORICAL_DISCREPANCIES.md).

## 1. Método de análisis (reglas de evidencia)

1. **Los porcentajes históricos no son hechos.** Los de la v1 se pusieron a mano; se conservan en una columna rotulada *opinión, no verificado* y no se usan para nada más que para derivar la banda de implementación (≥ 70 presente, 40–69 parcial, < 40 mínima). **No hay media global** ni se calcula ninguna.
2. **Tres capas separadas.** *Implementación*: qué existe en el código. *Verificación*: qué se comprobó con un procedimiento repetible. *Operación*: qué funciona en el entorno real. **Un test local no prueba producción**; la existencia de tests no es verificación hasta que se ejecutan y se registra el resultado.
3. **Etiquetas de calidad de la evidencia.** **V** = comprobado en esta misión (medición, comando, lectura directa); **L** = inferencia o informe creíble sin contrastar; **G** = estimación débil; **N** = no medido. En *Implementación* la etiqueta entre paréntesis es la de la v1 (la lectura de código por agentes y mía); *Verificación* y *Operación* valen `unknown` salvo evidencia citada.
4. **`unknown` es un resultado**, no 0 % ni 50 %. Se mantiene en todo indicador sin fuente suficiente.
5. **Existencia de código ≠ dimensión completada.** Ninguna fila se da por completada en este documento.
6. **Mejora = evidencia nueva que cambia un criterio que fallaba o era `unknown`**; sin esa comparación no se afirma mejora (véase la evolución en el diagnóstico).
7. **Procedimiento y entorno.** Cada evidencia se acompaña de su comando, entorno, fecha y commit (§5). Si el procedimiento depende de un intérprete o de producción, se dice.

## 2. Recuento

| Concepto | Cantidad |
|---|---|
| Identificadores reservados | 160 (1–160) |
| Dimensiones originales conservadas | 120 (IDs 1–120 intactos) |
| **Dimensiones nuevas** (`NEW_PROPOSED`) | **9**: 122, 124, 126, 127, 133, 144, 148, 151, 153 |
| Dimensiones existentes que reciben criterios adicionales (`COVERED_EXTENDS`) | **23** (IDs 121, 123, 125, 128, 129, 132, 135, 136, 138, 139, 141, 142, 143, 145, 146, 147, 149, 150, 152, 154, 155, 158, 160); no crean fila |
| Fusiones (`MERGED_INTO`) | **2**: 134→133, 157→156 |
| Diferidas (`NOT_APPLICABLE_YET`) | **6**: 130, 131, 137, 140, 156 (incluye 157), 159 |
| **Dimensiones evaluables** | **129** = 120 + 9 (no 160) |
| De ellas, con puntuación propia | 128 (la 124 es transversal y **derivada**; la 158 es transversal pero no es fila: amplía la #42) |

> Nota de coherencia: de las 120 originales, ninguna se retira. Las 6 diferidas son **IDs propuestos** (130, 131, 137, 140, 156, 159): no reducen las 129 porque nunca se sumaron a ellas. Comprobación: 9 nuevas + 23 ampliadas + 2 fusionadas + 6 diferidas = 40 IDs propuestos.

Transversales: **124** (idempotencia) se deriva de #51, #52, #53, #54, #58 y #30; **158** (aislamiento multiusuario) es un criterio añadido a la #42. Ninguna se puntúa dos veces.

## 0. Porcentajes realistas (conservadores)

> **Qué son y qué no son.** A petición del dueño se dan porcentajes "realistas". **No son mediciones**: son la cifra histórica *recortada por un techo* según la evidencia que existe. Etiqueta global **G**. No se calcula ninguna media. Una cifra aquí no declara completada ninguna dimensión.

**Regla (reproducible, solo con datos de este documento):** realista = mínimo(% histórico, techo). Techo **60 %** si no hay verificación registrada; techo **70 %** si hay verificación local `pass` pero ninguna observación en producción; si hay evidencia `fail`, se conserva la cifra histórica baja; sin base histórica, `unknown` (salvo cuatro estimaciones G marcadas). Los tres techos son criterio mío, no un estándar: se eligieron para que "implementado y no comprobado" no pueda parecer "casi listo".

| ID | Dimensión | Hist. | Realista | Motivo |
|---|---|---|---|---|
| 1 | Landing | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 2 | Onboarding | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 3 | Hoy (misiones y estado) | 70 % | 60 % | techo 60 (sin verificación registrada) |
| 4 | Práctica adaptativa | 90 % | 60 % | techo 60 (sin verificación registrada) |
| 5 | Rutas y catálogo | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 6 | Simulacros | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 7 | Certificados verificables | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 8 | Duelos y ligas | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 9 | Perfil y Ajustes (fase 1 de 3) | 55 % | 55 % | techo 60 (sin verificación registrada) |
| 10 | Racha, misiones, tienda de racha | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 11 | Enrutado manual | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 12 | Estado (Zustand) | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 13 | Cliente de API único | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 14 | Tokens de diseño neón | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 15 | i18n ES/EN | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 16 | Accesibilidad | 70 % | 60 % | techo 60 (sin verificación registrada) |
| 17 | Offline / PWA | 60 % | 60 % | techo 60 (sin verificación registrada) |
| 18 | Capacitor (nativo) | 55 % | 55 % | techo 60 (sin verificación registrada) |
| 19 | Pruebas unitarias (283 ficheros) | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 20 | Regresión visual (no reproducible en contenedor) | 60 % | 60 % | techo 60 (sin verificación registrada) |
| 21 | Endpoints (192 rutas con matriz) | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 22 | Servicios | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 23 | Motor BKT/FSRS/Elo | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 24 | Modelos | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 25 | Esquemas Pydantic | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 26 | Configuración | 70 % | 60 % | techo 60 (sin verificación registrada) |
| 27 | Logging | 60 % | 60 % | techo 60 (sin verificación registrada) |
| 28 | Manejo de errores | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 29 | Límite de tasa | 55 % | 55 % | techo 60 (sin verificación registrada) |
| 30 | Bucles de fondo | 70 % | 60 % | techo 60 (sin verificación registrada) |
| 31 | Esquema | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 32 | Migraciones (76, una cabeza) | 90 % | 70 % | techo 70 (verificación local `pass`, sin producción) |
| 33 | Índices | 70 % | 60 % | techo 60 (sin verificación registrada) |
| 34 | Integridad referencial (deriva D-1) | 60 % | 60 % | techo 60 (sin verificación registrada) |
| 35 | Tipos monetarios (Float pendiente en rama) | 50 % | 50 % | techo 60 (sin verificación registrada) |
| 36 | Zonas horarias (5 utcnow, 2 columnas naive) | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 37 | Retención | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 38 | Backups | 35 % | 35 % | evidencia en `fail`: se conserva la cifra baja |
| 39 | Restauración (1 ensayo) | 40 % | 40 % | techo 60 (sin verificación registrada) |
| 40 | Carga de contenido y seeds | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 41 | Autenticación | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 42 | Autorización (matriz) | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 43 | Sesiones y refresh | 60 % | 60 % | techo 60 (sin verificación registrada) |
| 44 | CSRF | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 45 | 2FA | 65 % | 60 % | techo 60 (sin verificación registrada) |
| 46 | Secretos y claves | 55 % | 55 % | techo 60 (sin verificación registrada) |
| 47 | Clave admin en claro (10 rutas) | 40 % | 40 % | techo 60 (sin verificación registrada) |
| 48 | PII en logs | 55 % | 55 % | techo 60 (sin verificación registrada) |
| 49 | Dependencias | — | unknown | unknown: sin base |
| 50 | Cabeceras y CORS | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 51 | Paddle | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 52 | RevenueCat | 25 % | 25 % | techo 60 (sin verificación registrada) |
| 53 | Stripe | 20 % | 20 % | techo 60 (sin verificación registrada) |
| 54 | Créditos | 70 % | 60 % | techo 60 (sin verificación registrada) |
| 55 | Referidos | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 56 | Antifraude | 55 % | 55 % | techo 60 (sin verificación registrada) |
| 57 | Planes y derechos | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 58 | Reembolsos | 55 % | 55 % | techo 60 (sin verificación registrada) |
| 59 | Marketplace de instructores (apagado) | 40 % | 40 % | techo 60 (sin verificación registrada) |
| 60 | Configuración de precios | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 61 | BKT | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 62 | FSRS | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 63 | Elo | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 64 | Colocación | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 65 | Banco de práctica | 100 % | 70 % | techo 70 (verificación local `pass`, sin producción) |
| 66 | Simulacros reservados | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 67 | Lecciones | 55 % | 55 % | techo 60 (sin verificación registrada) |
| 68 | Glosario | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 69 | QA de contenido (piloto de lecciones 6/10) | 60 % | 60 % | techo 60 (sin verificación registrada) |
| 70 | Licencias de fuentes | 90 % | 60 % | techo 60 (sin verificación registrada) |
| 71 | Tutor | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 72 | Cuotas | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 73 | Telemetría llm_calls | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 74 | RAG | 70 % | 60 % | techo 60 (sin verificación registrada) |
| 75 | Proveedor y respaldo | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 76 | Costes reales (llm_prices vacío) | 20 % | 20 % | techo 60 (sin verificación registrada) |
| 77 | Moderación | — | unknown | unknown: sin base |
| 78 | Presupuesto diario (por proceso) | 60 % | 60 % | techo 60 (sin verificación registrada) |
| 79 | Prompts versionados | — | unknown | unknown: sin base |
| 80 | Evaluación de calidad del tutor | — | unknown | unknown: sin base |
| 81 | Docker | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 82 | Railway | 65 % | 60 % | techo 60 (sin verificación registrada) |
| 83 | Cloudflare Pages | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 84 | Codemagic | 40 % | 40 % | techo 60 (sin verificación registrada) |
| 85 | CI remoto (25 de 25 runs en fallo) | 5 % | 5 % | evidencia en `fail`: se conserva la cifra baja |
| 86 | Puerta local | 85 % | 70 % | techo 70 (verificación local `pass`, sin producción) |
| 87 | Observabilidad (Sentry apagado) | 45 % | 45 % | techo 60 (sin verificación registrada) |
| 88 | Alertas | — | unknown | unknown: sin base |
| 89 | Dominios y DNS | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 90 | Entornos (ENVIRONMENT sin fijar) | 45 % | 45 % | techo 60 (sin verificación registrada) |
| 91 | README y arranque | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 92 | Runbook | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 93 | ADR | 90 % | 60 % | techo 60 (sin verificación registrada) |
| 94 | Ledger | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 95 | Changelog | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 96 | Inventario de documentos | 95 % | 70 % | techo 70 (verificación local `pass`, sin producción) |
| 97 | Guarda docs-vs-código | 90 % | 70 % | techo 70 (verificación local `pass`, sin producción) |
| 98 | Protocolo §7 (no pasado en las 8 ramas) | 40 % | 40 % | techo 60 (sin verificación registrada) |
| 99 | Coordinación de sesiones | 65 % | 60 % | techo 60 (sin verificación registrada) |
| 100 | Traspaso a la siguiente IA | 90 % | 60 % | techo 60 (sin verificación registrada) |
| 101 | RGPD | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 102 | CCPA | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 103 | Términos y privacidad | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 104 | App Store 1.2 (reportes y bloqueos) | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 105 | Login con Apple (sin verificar contra Apple) | 50 % | 50 % | techo 60 (sin verificación registrada) |
| 106 | Ficha de Play | 60 % | 60 % | techo 60 (sin verificación registrada) |
| 107 | Compilación iOS | 15 % | 15 % | techo 60 (sin verificación registrada) |
| 108 | Firma Android | 25 % | 25 % | techo 60 (sin verificación registrada) |
| 109 | Cookies y DNT | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 110 | Publicación en tiendas | 10 % | 10 % | techo 60 (sin verificación registrada) |
| 111 | Analítica de servidor | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 112 | Analítica de cliente | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 113 | Atribución | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 114 | SEO y prerender | 80 % | 60 % | techo 60 (sin verificación registrada) |
| 115 | Correo transaccional | 75 % | 60 % | techo 60 (sin verificación registrada) |
| 116 | Correo de marketing (apagado por flag) | 30 % | 30 % | techo 60 (sin verificación registrada) |
| 117 | Push (sin manejador en el SW) | 30 % | 30 % | techo 60 (sin verificación registrada) |
| 118 | Redes y distribución | 20 % | 20 % | techo 60 (sin verificación registrada) |
| 119 | Inteligencia competitiva | 85 % | 60 % | techo 60 (sin verificación registrada) |
| 120 | Experimentos A/B | 50 % | 50 % | techo 60 (sin verificación registrada) |

**Dimensiones nuevas (122–153):**

| ID | Dimensión | Realista | Motivo |
|---|---|---|---|
| 122 | Gestión de incidentes | unknown | unknown |
| 124 | Idempotencia transversal (derivada) | unknown | derivada de #51-#58 y #30; hoy limitada por #52/#53 sin deduplicación |
| 126 | Inventario de procesos | ≈ 25 % (G) | G: parcial, solo evidencia secundaria |
| 127 | Automatización de operaciones | unknown | unknown, bloqueada por 126 y 122 |
| 133 | Coste por usuario y por funcionalidad | ≈ 20 % (G) | G: `llm_calls` existe, precios vacíos |
| 144 | Prompt injection | unknown | unknown |
| 148 | Gestión de proveedores | ≈ 30 % (G) | G: `privacy.py` y DPA existen, contratos sin verificar |
| 151 | Rendimiento percibido | ≈ 25 % (G) | G: solo `check-bundle`, sin vitals |
| 153 | Compatibilidad real | unknown | unknown |

**Lectura:** el recorte hace visible el hueco entre construir y comprobar. Si se registra verificación y operación para una fila, su techo sube; si falla, baja.

## 3. Inventario consolidado — dimensiones originales (1–120)

Bandas de implementación derivadas de la estimación histórica (ver §1.1): mínima = 11, parcial = 29, presente = 75, unknown = 5. Verificación conocida (V) en **7** filas; operación conocida (V) en **1** fila. El resto es `unknown`.

### A. Producto y app

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 1 | Landing | 85 % | L | presente (L) | unknown | unknown |  |
| 2 | Onboarding | 85 % | L | presente (L) | unknown | unknown |  |
| 3 | Hoy (misiones y estado) | 70 % | L | presente (L) | unknown | unknown |  |
| 4 | Práctica adaptativa | 90 % | L | presente (L) | unknown | unknown | Ampliada por 152 |
| 5 | Rutas y catálogo | 85 % | L | presente (L) | unknown | unknown |  |
| 6 | Simulacros | 80 % | L | presente (L) | unknown | unknown |  |
| 7 | Certificados verificables | 85 % | L | presente (L) | unknown | unknown | Ampliada por 150 |
| 8 | Duelos y ligas | 80 % | G | presente (G) | unknown | unknown |  |
| 9 | Perfil y Ajustes (fase 1 de 3) | 55 % | L | parcial (L) | unknown | unknown |  |
| 10 | Racha, misiones, tienda de racha | 80 % | G | presente (G) | unknown | unknown |  |

### B. Frontend

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 11 | Enrutado manual | 80 % | L | presente (L) | unknown | unknown |  |
| 12 | Estado (Zustand) | 85 % | G | presente (G) | unknown | unknown |  |
| 13 | Cliente de API único | 80 % | L | presente (L) | unknown | unknown |  |
| 14 | Tokens de diseño neón | 85 % | L | presente (L) | unknown | unknown |  |
| 15 | i18n ES/EN | 85 % | L | presente (L) | unknown | unknown |  |
| 16 | Accesibilidad | 70 % | L | presente (L) | unknown | unknown | Ampliada por 155 |
| 17 | Offline / PWA | 60 % | G | parcial (G) | unknown | unknown |  |
| 18 | Capacitor (nativo) | 55 % | L | parcial (L) | unknown | unknown |  |
| 19 | Pruebas unitarias (283 ficheros) | 85 % | L | presente (L) | unknown | unknown |  |
| 20 | Regresión visual (no reproducible en contenedor) | 60 % | V | parcial (V) | unknown | unknown |  |

### C. Backend

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 21 | Endpoints (192 rutas con matriz) | 85 % | V | presente (V) | unknown | unknown | Ampliada por 160 |
| 22 | Servicios | 80 % | L | presente (L) | unknown | unknown |  |
| 23 | Motor BKT/FSRS/Elo | 85 % | L | presente (L) | unknown | unknown |  |
| 24 | Modelos | 75 % | L | presente (L) | unknown | unknown |  |
| 25 | Esquemas Pydantic | 80 % | G | presente (G) | unknown | unknown |  |
| 26 | Configuración | 70 % | L | presente (L) | unknown | unknown |  |
| 27 | Logging | 60 % | V | parcial (V) | unknown | unknown |  |
| 28 | Manejo de errores | 75 % | G | presente (G) | unknown | unknown | Ampliada por 154 |
| 29 | Límite de tasa | 55 % | V | parcial (V) | unknown | unknown |  |
| 30 | Bucles de fondo | 70 % | L | presente (L) | unknown | unknown | Ampliada por 123 |

### D. Datos

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 31 | Esquema | 75 % | L | presente (L) | unknown | unknown |  |
| 32 | Migraciones (76, una cabeza) | 90 % | V | presente (V) | V local: EV-0002 (1 cabeza) | unknown |  |
| 33 | Índices | 70 % | G | presente (G) | unknown | unknown |  |
| 34 | Integridad referencial (deriva D-1) | 60 % | V | parcial (V) | unknown | unknown |  |
| 35 | Tipos monetarios (Float pendiente en rama) | 50 % | V | parcial (V) | unknown | unknown |  |
| 36 | Zonas horarias (5 utcnow, 2 columnas naive) | 85 % | V | presente (V) | unknown | unknown |  |
| 37 | Retención | 80 % | L | presente (L) | unknown | unknown | Ampliada por 147 |
| 38 | Backups | 35 % | L | mínima (L) | V local: EV-0003 FALLA (2 `backup*.sql` versionados) | unknown |  |
| 39 | Restauración (1 ensayo) | 40 % | V | parcial (V) | unknown | unknown |  |
| 40 | Carga de contenido y seeds | 85 % | G | presente (G) | unknown | unknown |  |

### E. Seguridad

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 41 | Autenticación | 75 % | L | presente (L) | unknown | unknown |  |
| 42 | Autorización (matriz) | 85 % | L | presente (L) | unknown | unknown | Ampliada por 129, 158 |
| 43 | Sesiones y refresh | 60 % | V | parcial (V) | unknown | unknown |  |
| 44 | CSRF | 85 % | V | presente (V) | unknown | unknown |  |
| 45 | 2FA | 65 % | V | parcial (V) | unknown | unknown |  |
| 46 | Secretos y claves | 55 % | L | parcial (L) | unknown | unknown |  |
| 47 | Clave admin en claro (10 rutas) | 40 % | V | parcial (V) | unknown | unknown |  |
| 48 | PII en logs | 55 % | V | parcial (V) | unknown | unknown |  |
| 49 | Dependencias | — | N | unknown (N) | unknown | unknown |  |
| 50 | Cabeceras y CORS | 75 % | L | presente (L) | unknown | unknown |  |

### F. Negocio y pagos

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 51 | Paddle | 80 % | L | presente (L) | unknown | unknown |  |
| 52 | RevenueCat | 25 % | V | mínima (V) | unknown | unknown |  |
| 53 | Stripe | 20 % | V | mínima (V) | unknown | unknown |  |
| 54 | Créditos | 70 % | L | presente (L) | unknown | unknown |  |
| 55 | Referidos | 75 % | L | presente (L) | unknown | unknown |  |
| 56 | Antifraude | 55 % | V | parcial (V) | unknown | unknown |  |
| 57 | Planes y derechos | 75 % | L | presente (L) | unknown | unknown |  |
| 58 | Reembolsos | 55 % | V | parcial (V) | unknown | unknown |  |
| 59 | Marketplace de instructores (apagado) | 40 % | V | parcial (V) | unknown | unknown |  |
| 60 | Configuración de precios | 80 % | G | presente (G) | unknown | unknown |  |

### G. Académico y contenido

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 61 | BKT | 85 % | L | presente (L) | unknown | unknown |  |
| 62 | FSRS | 85 % | L | presente (L) | unknown | unknown |  |
| 63 | Elo | 85 % | L | presente (L) | unknown | unknown | Ampliada por 138 |
| 64 | Colocación | 80 % | L | presente (L) | unknown | unknown |  |
| 65 | Banco de práctica | 100 % | V | presente (V) | V local: `catalog_coverage.py` → práctica pendiente 0 (mide cobertura, no calidad) | unknown |  |
| 66 | Simulacros reservados | 75 % | V | presente (V) | unknown | unknown |  |
| 67 | Lecciones | 55 % | L | parcial (L) | unknown | unknown |  |
| 68 | Glosario | 80 % | G | presente (G) | unknown | unknown |  |
| 69 | QA de contenido (piloto de lecciones 6/10) | 60 % | V | parcial (V) | unknown | unknown | Ampliada por 136, 139 |
| 70 | Licencias de fuentes | 90 % | L | presente (L) | unknown | unknown |  |

### H. IA

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 71 | Tutor | 80 % | L | presente (L) | unknown | unknown |  |
| 72 | Cuotas | 85 % | L | presente (L) | unknown | unknown |  |
| 73 | Telemetría llm_calls | 75 % | L | presente (L) | unknown | unknown |  |
| 74 | RAG | 70 % | G | presente (G) | unknown | unknown | Ampliada por 143 |
| 75 | Proveedor y respaldo | 80 % | L | presente (L) | unknown | unknown | Ampliada por 125 |
| 76 | Costes reales (llm_prices vacío) | 20 % | V | mínima (V) | unknown | unknown |  |
| 77 | Moderación | — | N | unknown (N) | unknown | unknown |  |
| 78 | Presupuesto diario (por proceso) | 60 % | L | parcial (L) | unknown | unknown | Ampliada por 135 |
| 79 | Prompts versionados | — | N | unknown (N) | unknown | unknown | Ampliada por 145 |
| 80 | Evaluación de calidad del tutor | — | N | unknown (N) | unknown | unknown | Ampliada por 141, 142 |

### I. Infraestructura y DevOps

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 81 | Docker | 80 % | L | presente (L) | unknown | unknown |  |
| 82 | Railway | 65 % | L | parcial (L) | unknown | unknown |  |
| 83 | Cloudflare Pages | 80 % | L | presente (L) | unknown | unknown |  |
| 84 | Codemagic | 40 % | L | parcial (L) | unknown | unknown |  |
| 85 | CI remoto (25 de 25 runs en fallo) | 5 % | V | mínima (V) | V: 25 de 25 runs recientes en `failure` (3-32 s) | unknown |  |
| 86 | Puerta local | 85 % | L | presente (L) | V local: nivel 1 del hook verde en los pushes de la misión | unknown |  |
| 87 | Observabilidad (Sentry apagado) | 45 % | V | parcial (V) | unknown | V parcial (producción, GET): EV-0001 `/health/live` y `/health/ready` 200; `/metrics` público (88 series) | Ampliada por 121 |
| 88 | Alertas | — | N | unknown (N) | unknown | unknown | Ampliada por 128 |
| 89 | Dominios y DNS | 80 % | G | presente (G) | unknown | unknown |  |
| 90 | Entornos (ENVIRONMENT sin fijar) | 45 % | L | parcial (L) | unknown | unknown |  |

### J. Documentación y gestión

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 91 | README y arranque | 80 % | G | presente (G) | unknown | unknown |  |
| 92 | Runbook | 75 % | V | presente (V) | unknown | unknown |  |
| 93 | ADR | 90 % | V | presente (V) | unknown | unknown |  |
| 94 | Ledger | 80 % | L | presente (L) | unknown | unknown |  |
| 95 | Changelog | 85 % | G | presente (G) | unknown | unknown |  |
| 96 | Inventario de documentos | 95 % | V | presente (V) | V local: `check_docs.py` [22] pasa | unknown |  |
| 97 | Guarda docs-vs-código | 90 % | V | presente (V) | V local: `check_docs.py` pasa | unknown |  |
| 98 | Protocolo §7 (no pasado en las 8 ramas) | 40 % | V | parcial (V) | unknown | unknown |  |
| 99 | Coordinación de sesiones | 65 % | L | parcial (L) | unknown | unknown |  |
| 100 | Traspaso a la siguiente IA | 90 % | V | presente (V) | unknown | unknown |  |

### K. Cumplimiento y tiendas

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 101 | RGPD | 85 % | L | presente (L) | unknown | unknown | Ampliada por 146, 149 |
| 102 | CCPA | 75 % | L | presente (L) | unknown | unknown |  |
| 103 | Términos y privacidad | 80 % | G | presente (G) | unknown | unknown |  |
| 104 | App Store 1.2 (reportes y bloqueos) | 80 % | L | presente (L) | unknown | unknown |  |
| 105 | Login con Apple (sin verificar contra Apple) | 50 % | V | parcial (V) | unknown | unknown |  |
| 106 | Ficha de Play | 60 % | G | parcial (G) | unknown | unknown |  |
| 107 | Compilación iOS | 15 % | V | mínima (V) | unknown | unknown |  |
| 108 | Firma Android | 25 % | V | mínima (V) | unknown | unknown |  |
| 109 | Cookies y DNT | 80 % | L | presente (L) | unknown | unknown |  |
| 110 | Publicación en tiendas | 10 % | V | mínima (V) | unknown | unknown |  |

### L. Mercado y analítica

| ID | Dimensión | % histórico (opinión, no verificado) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
|---|---|---|---|---|---|---|---|
| 111 | Analítica de servidor | 75 % | L | presente (L) | unknown | unknown | Ampliada por 132 |
| 112 | Analítica de cliente | 75 % | L | presente (L) | unknown | unknown |  |
| 113 | Atribución | 80 % | L | presente (L) | unknown | unknown |  |
| 114 | SEO y prerender | 80 % | L | presente (L) | unknown | unknown |  |
| 115 | Correo transaccional | 75 % | L | presente (L) | unknown | unknown |  |
| 116 | Correo de marketing (apagado por flag) | 30 % | V | mínima (V) | unknown | unknown |  |
| 117 | Push (sin manejador en el SW) | 30 % | V | mínima (V) | unknown | unknown |  |
| 118 | Redes y distribución | 20 % | L | mínima (L) | unknown | unknown |  |
| 119 | Inteligencia competitiva | 85 % | L | presente (L) | unknown | unknown |  |
| 120 | Experimentos A/B | 50 % | G | parcial (G) | unknown | unknown |  |

## 4. Inventario consolidado — IDs 121–160 (bloques M–T)

Solo las filas `NEW_PROPOSED` tienen columnas propias; las `COVERED_EXTENDS` remiten a la fila existente y las fusionadas/diferidas se explican en la nota.

### M. Fiabilidad y resiliencia operativa (IDs propuestos)

| ID | Dimensión | Disposición | Implementación | Verificación | Operación | Nota |
|---|---|---|---|---|---|---|
| 121 | Health checks | COVERED_EXTENDS(87) | (ver #87) | (ver #87) | (ver #87) | criterio añadido a la fila #87; no cuenta como fila aparte |
| 122 | Gestión de incidentes | NEW_PROPOSED | unknown (N) | unknown | unknown | no se conoce un registro de incidentes; la ausencia no se buscó de forma sistemática |
| 123 | Recuperación automática | COVERED_EXTENDS(30) | (ver #30) | (ver #30) | (ver #30) | criterio añadido a la fila #30; no cuenta como fila aparte |
| 124 | Idempotencia transversal | NEW_PROPOSED · TRANSVERSAL (derivada) | derivada | unknown | unknown | su estado sale de #51-#58, #30 y #124.1; no tiene puntuación propia. Hallazgos Pg-1…Pg-8 son los casos rojos conocidos |
| 125 | Degradación controlada | COVERED_EXTENDS(75) | (ver #75) | (ver #75) | (ver #75) | criterio añadido a la fila #75; no cuenta como fila aparte |

### N. Automatización y autonomía empresarial (IDs propuestos)

| ID | Dimensión | Disposición | Implementación | Verificación | Operación | Nota |
|---|---|---|---|---|---|---|
| 126 | Inventario de procesos | NEW_PROPOSED | parcial (L) | unknown | unknown | `WHETZY_AUTOMATIONS_AND_JOBS.md` es evidencia secundaria; sin propietario por proceso; llamador de `/push/streak-reminder` sin identificar |
| 127 | Automatización de operaciones | NEW_PROPOSED · bloqueada | unknown (N) | unknown | unknown | bloqueada por 126 y 122: sin historial de operaciones no hay con qué medir |
| 128 | Escalado de excepciones | COVERED_EXTENDS(88) | (ver #88) | (ver #88) | (ver #88) | criterio añadido a la fila #88; no cuenta como fila aparte |
| 129 | Aprobaciones y permisos | COVERED_EXTENDS(42) | (ver #42) | (ver #42) | (ver #42) | criterio añadido a la fila #42; no cuenta como fila aparte |
| 130 | Recuperación sin propietario | NOT_APPLICABLE_YET | — | — | — | Un solo operador. Revisar: al dar acceso a un segundo operador o antes del lanzamiento público |

### O. Observabilidad y control económico (IDs propuestos)

| ID | Dimensión | Disposición | Implementación | Verificación | Operación | Nota |
|---|---|---|---|---|---|---|
| 131 | Trazabilidad distribuida | NOT_APPLICABLE_YET | — | — | — | Un solo servicio. Revisar: con más de un servicio propio o un incidente no reconstruible con los logs |
| 132 | Métricas de negocio fiables | COVERED_EXTENDS(111) | (ver #111) | (ver #111) | (ver #111) | criterio añadido a la fila #111; no cuenta como fila aparte |
| 133 | Coste por usuario y por funcionalidad | NEW_PROPOSED · bloqueada | parcial (L) | unknown | unknown | `llm_calls` existe (sin `user_id` por ADR-95 #8); `llm_prices.json` vacío; bloqueada por la fuente de precios del dueño |
| 134 | Coste por funcionalidad | MERGED_INTO(133) | — | — | — | Mismo dato que 133 |
| 135 | Presupuestos y límites | COVERED_EXTENDS(78) | (ver #78) | (ver #78) | (ver #78) | criterio añadido a la fila #78; no cuenta como fila aparte |

### P. Calidad académica y validez de evaluación (IDs propuestos)

| ID | Dimensión | Disposición | Implementación | Verificación | Operación | Nota |
|---|---|---|---|---|---|---|
| 136 | Validez de contenido | COVERED_EXTENDS(69) | (ver #69) | (ver #69) | (ver #69) | criterio añadido a la fila #69; no cuenta como fila aparte |
| 137 | Fiabilidad de evaluación | NOT_APPLICABLE_YET | — | — | — | Requiere cohorte con respuestas reales. Revisar: al alcanzar H.10 (≥ 30 usuarios) |
| 138 | Calibración de dificultad | COVERED_EXTENDS(63) | (ver #63) | (ver #63) | (ver #63) | criterio añadido a la fila #63; no cuenta como fila aparte |
| 139 | Detección de preguntas defectuosas | COVERED_EXTENDS(69) | (ver #69) | (ver #69) | (ver #69) | criterio añadido a la fila #69; no cuenta como fila aparte |
| 140 | Validación externa | NOT_APPLICABLE_YET | — | — | — | Requiere resultados externos reales. Revisar: tras las primeras decenas de intentos con resultado de examen declarado |

### Q. IA responsable y calidad del tutor (IDs propuestos)

| ID | Dimensión | Disposición | Implementación | Verificación | Operación | Nota |
|---|---|---|---|---|---|---|
| 141 | Evaluación sistemática del tutor | COVERED_EXTENDS(80) | (ver #80) | (ver #80) | (ver #80) | criterio añadido a la fila #80; no cuenta como fila aparte |
| 142 | Detección de alucinaciones | COVERED_EXTENDS(80) | (ver #80) | (ver #80) | (ver #80) | criterio añadido a la fila #80; no cuenta como fila aparte |
| 143 | Evaluación de RAG | COVERED_EXTENDS(74) | (ver #74) | (ver #74) | (ver #74) | criterio añadido a la fila #74; no cuenta como fila aparte |
| 144 | Seguridad frente a prompt injection | NEW_PROPOSED | unknown (N) | unknown | unknown | el tutor no tiene herramientas (superficie acotada, L); no se ha probado ninguna entrada hostil |
| 145 | Versionado y reproducibilidad | COVERED_EXTENDS(79) | (ver #79) | (ver #79) | (ver #79) | criterio añadido a la fila #79; no cuenta como fila aparte |

### R. Privacidad, cumplimiento y gobernanza (IDs propuestos)

| ID | Dimensión | Disposición | Implementación | Verificación | Operación | Nota |
|---|---|---|---|---|---|---|
| 146 | Inventario de datos personales | COVERED_EXTENDS(101) | (ver #101) | (ver #101) | (ver #101) | criterio añadido a la fila #101; no cuenta como fila aparte |
| 147 | Ciclo de vida de datos | COVERED_EXTENDS(37) | (ver #37) | (ver #37) | (ver #37) | criterio añadido a la fila #37; no cuenta como fila aparte |
| 148 | Gestión de proveedores | NEW_PROPOSED | parcial (L) | unknown | unknown | `privacy.py` lista destinatarios y existe `docs/legal/dpa.*`; el contrato real con cada proveedor no está verificado |
| 149 | Derechos de los usuarios | COVERED_EXTENDS(101) | (ver #101) | (ver #101) | (ver #101) | criterio añadido a la fila #101; no cuenta como fila aparte |
| 150 | Gobernanza de evidencias | COVERED_EXTENDS(7) | (ver #7) | (ver #7) | (ver #7) | criterio añadido a la fila #7; no cuenta como fila aparte |

### S. Experiencia y calidad de producto (IDs propuestos)

| ID | Dimensión | Disposición | Implementación | Verificación | Operación | Nota |
|---|---|---|---|---|---|---|
| 151 | Rendimiento percibido | NEW_PROPOSED | parcial (L) | unknown | unknown | existe `check-bundle` en la puerta local; no hay Core Web Vitals ni latencia de API; solo una lectura propia de `/health/*` |
| 152 | Estabilidad de sesiones | COVERED_EXTENDS(4) | (ver #4) | (ver #4) | (ver #4) | criterio añadido a la fila #4; no cuenta como fila aparte |
| 153 | Compatibilidad real | NEW_PROPOSED | unknown (N) | unknown | unknown | no se verificaron los proyectos de Playwright ni dispositivos físicos |
| 154 | Recuperación de experiencia | COVERED_EXTENDS(28) | (ver #28) | (ver #28) | (ver #28) | criterio añadido a la fila #28; no cuenta como fila aparte |
| 155 | Accesibilidad verificable | COVERED_EXTENDS(16) | (ver #16) | (ver #16) | (ver #16) | criterio añadido a la fila #16; no cuenta como fila aparte |

### T. Escalabilidad y preparación comercial (IDs propuestos)

| ID | Dimensión | Disposición | Implementación | Verificación | Operación | Nota |
|---|---|---|---|---|---|---|
| 156 | Pruebas de carga y de estrés | NOT_APPLICABLE_YET | — | — | — | Sin carga real ni objetivo de capacidad. Revisar: antes de la primera campaña de captación de pago o con un objetivo de concurrencia fijado |
| 157 | Pruebas de estrés | MERGED_INTO(156) | — | — | — | Misma herramienta y entorno que 156 |
| 158 | Aislamiento multiusuario | COVERED_EXTENDS(42) · TRANSVERSAL (derivada) | (ver #42) | (ver #42) | (ver #42) | criterio añadido a la fila #42; no cuenta como fila aparte |
| 159 | Preparación B2B | NOT_APPLICABLE_YET | — | — | — | Sin organizaciones ni roles de equipo. Revisar: al iniciar el primer piloto B2B (H.39) |
| 160 | Contratos de integración | COVERED_EXTENDS(21) | (ver #21) | (ver #21) | (ver #21) | criterio añadido a la fila #21; no cuenta como fila aparte |

## 5. Evidencia registrada (con sus limitaciones)

| ID | Criterio | Procedimiento | Esperado | Obtenido | Resultado | Entorno | Commit | Limitaciones |
|---|---|---|---|---|---|---|---|---|
| EV-0001 | 121.1 (liveness/readiness responden) | `curl -s -m 15 -w '%{http_code}' https://api.whetzy.com/health/live` y `…/health/ready` | HTTP 200 con `{"status":"ok"}` y `{"status":"ready"}` | 200 en 0,44 s y 200 en 0,49 s | `pass` | producción (GET de solo lectura) | checkout `418c9d6a`; versión desplegada **unknown** | No demuestra detección de BD caída (no se inyectó fallo) ni experiencia del usuario; un solo instante; verificador no independiente |
| EV-0002 | #32 una sola cabeza de Alembic | `cd backend && PYTHONPATH=. alembic heads` (venv 3.12) | 1 cabeza | `20261101_llm_calls (head)` | `pass` | local | `418c9d6a` | No prueba que producción esté en esa revisión ni que las migraciones apliquen sobre datos reales |
| EV-0003 | #38 (provisional) no hay volcados versionados | `git ls-files \| grep -c "backup.*\.sql"` | 0 | 2 ficheros de 0 bytes | `fail` | local | `418c9d6a` | Asignado a #38 provisionalmente (no hay fila de higiene del repo); los ficheros están vacíos, no hay datos expuestos |

**Observaciones de la misión, sin formalizar como EV** (calidad V pero sin ficha completa): (a) los 25 runs más recientes de CI en GitHub terminan en `failure` en 3–32 s (API de GitHub, 2026-11-02); (b) `GET /metrics` público devuelve 88 series sin datos personales (producción, GET, 2026-11-02); (c) `/api/v1/auth/oauth/providers` devuelve `["google"]` (producción, GET). Ninguna prueba que la función completa opere.

## 6. Criterios de aceptación añadidos a dimensiones existentes (23)

Cada criterio amplía la fila indicada; la capa es I (implementación), V (verificación) u O (operación, solo con evidencia del entorno real). **No hay evidencia ejecutada para ninguno**; son criterios para una verificación futura.

| Origen | Fila | Criterio añadido | Capa |
|---|---|---|---|
| 121 | #87 | `/health/ready` detecta BD no disponible (503) y distingue «degradado» de «caído» | V, O |
| 123 | #30 | Un trabajo fallido se reintenta con límite y retroceso, y deja registro; el reintento es seguro (depende de 124) | I, V |
| 125 | #75 | Para cada proveedor (LLM, correo, pagos) existe comportamiento definido y probado cuando falla | I, V |
| 128 | #88 | Una alerta llega a un destinatario con contexto (qué, dónde, desde cuándo) | I, O |
| 129 | #42 | Toda acción sensible exige rol + 2FA o aprobación del dueño y audita (ya hay test de cobertura) | I, V |
| 132 | #111 | Ingresos y conversiones del panel concilian con Paddle del mismo periodo; cifra sin fuente = «sin dato» | V, O |
| 135 | #78 | Una desviación de gasto o de llamadas LLM dispara aviso; el límite es global, no por proceso | I, V |
| 136 | #69 | Cada pregunta mapea a un objetivo del blueprint oficial; cobertura medida sin proxy | I, V |
| 138 | #63 | Dificultad estimada se contrasta con respuestas reales (n mínimo definido). *Solo evaluable con cohorte* | V |
| 139 | #69 | Las preguntas reportadas se resuelven en un plazo y con motivo; las revocadas dejan rastro | I, O |
| 141 | #80 | Conjunto de preguntas de oro con rúbrica; precisión, utilidad y consistencia medidas por ejecución | V |
| 142 | #80 | Tasa de afirmaciones no respaldadas por la fuente recuperada, medida sobre una muestra | V |
| 143 | #74 | Recuperación y fidelidad a la fuente medidas (aciertos de recuperación, respuestas fundadas) | V |
| 145 | #79 | Cada respuesta del tutor puede asociarse a versión de modelo, versión de plantilla e ids de fuentes **sin guardar texto** (respeta ADR-95 #8; requiere decisión del dueño) | I, V |
| 146 | #101 | Inventario de datos personales generado desde el esquema y reconciliado con la política publicada | V |
| 147 | #37 | Cada tabla con datos personales tiene regla de retención o motivo de conservación probado | V, O |
| 149 | #101 | Cada derecho tiene un flujo con plazo y prueba (exportación, borrado ya existen) | V, O |
| 150 | #7 | Los resultados académicos no se alteran retroactivamente y su acceso está auditado | I, V |
| 152 | #4 | Una caída de red en mitad de una sesión no pierde respuestas ya enviadas ni duplica | V |
| 154 | #28 | Todo error de API muestra un estado recuperable y no deja la pantalla bloqueada | V |
| 155 | #16 | Recorridos completos con teclado y lector de pantalla real, no solo reglas automáticas | V, O |
| 158 | #42 | Pruebas de propiedad por objeto: un usuario no accede a recursos de otro por id | V |
| 160 | #21 | Contrato de webhooks y de rutas de script documentado, versionado y probado; límites declarados | I, V |

## 7. Dimensiones diferidas (`NOT_APPLICABLE_YET`)

| ID | Motivo | Disparador de revisión |
|---|---|---|
| 130 | Un solo operador; sin delegación | Segundo operador con acceso, o antes del lanzamiento público |
| 131 | Un solo servicio; sin id de correlación medido | Más de un servicio propio, o un incidente no reconstruible con los logs |
| 137 | Requiere cohorte con respuestas reales (H.10) | Alcanzar ≥ 30 usuarios de la cohorte beta |
| 140 | Requiere resultados externos reales | Primeras decenas de intentos con resultado de examen declarado |
| 156 (+157) | Sin carga real ni objetivo de capacidad | Antes de la primera campaña de captación de pago, o al fijar un objetivo de concurrencia |
| 159 | Sin organizaciones ni roles de equipo (H.39 bloqueada) | Inicio del primer piloto B2B |

## 8. Historial de versiones de este documento

| Versión | Fecha | Cambio | Motivo |
|---|---|---|---|
| v1 | 2026-11-02 | 120 dimensiones con porcentajes manuales (commit `418c9d6a`) | Primer cuadro de mando |
| v2 | 2026-11-02 | Inventario consolidado de 129 evaluables, tres capas, `unknown` explícito, porcentajes marcados como opinión | Corrección de alcance del dueño: análisis documental, sin herramientas |


## Addendum — catálogo D01–D15 — 2026-11-29

Los quince dominios de `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` son un mapa de capacidades de producto, no quince dimensiones nuevas ni porcentajes que deban sumarse al scorecard. Antes de ampliar las dimensiones 1–160, realizar crosswalk contra criterios existentes, eliminar duplicaciones y mantener `unknown` cuando no exista evidencia. Las cifras de esta versión siguen siendo el snapshot documental del 2026-11-02 y no deben presentarse como estado actual.


## Snapshot de evidencia por dimensión — 2026-11-29

Este corte no altera las métricas históricas de este documento. No existe una media global válida ni debe calcularse promediando dimensiones incomparables. Evaluar cada dimensión por separado y asociarla al SHA exacto.

| Dimensión | Implementación | Integración | Pruebas ejecutadas | Seguridad | Operación | Despliegue |
|---|---|---|---|---|---|---|
| Adaptive engine / replay | Ampliado en rama #489 | Quiz, duelo, test-out y Placement conectados en rutas específicas | Escritas; no ejecutadas | límites conocidos: pool CAT no demuestra exhaustividad; replay no es no-repudio | calibración real no verificada | no verificado |
| Auditoría admin / privacidad | result/request_id, export v4, purga, retención 90 días | API y panel Owner ES/EN | Escritas; no ejecutadas | TTL evento mínimo y auditoría de intentos fallidos pendientes | no verificado | no verificado |
| API client stability | deadlines 30/45/60 s; body timeout; outcome unknown | API común + Quiz | Escritas; no ejecutadas | mutación no se reintenta automáticamente | timeouts DB/worker/provider requieren auditoría separada | no desplegado |
| Academic content | catálogo/checkers/source index disponibles | loaders/rutas existentes | QA estructural disponible; ejecución del SHA pendiente | licencia y precisión por lote requieren revisión | revisión pedagógica completa pendiente | no verificado |
| UX / accessibility | sistema visual y controles existentes | journeys parciales | visual/axe y E2E no validados en SHA actual | WCAG 2.2 AA no acreditado | research H.10 pendiente | no verificado |
| Payments / commercial | reglas y ledgers aprobados; cambios de rama | flujos conectados | sandbox/concurrency sin ejecución | revisión de firma/idempotencia pendiente | reconciliación real pendiente | payouts/producción no autorizados |
| CI / release | workflows configurados | cuatro jobs definidos | runner sin steps en runs previos; reconsultar el SHA actual | supply chain pendiente | staging/backup/restore pendiente | release bloqueado |

No derivar un total o porcentaje global. La matriz de estado por tarea está en AUTONOMOUS_STATE.md y la evidencia detallada en TECHNICAL_DEBT_REGISTER_2026-11-29.md.


## Snapshot de continuidad y evidencia — 2026-11-30

**SHA:** `a16b46a9373a2b728e74cc49beafd5c5b4db132f` · **PR:** #489 OPEN/DRAFT · **base:** master `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.

Este snapshot complementa la tabla del 2026-11-29; no recalcula los porcentajes históricos del 2 de noviembre, no crea una media global y no convierte pruebas escritas en pruebas ejecutadas.

| Área | Implementación en la rama | Pruebas | Estado real |
|---|---|---|---|
| Alembic / migraciones | Test de grafo actualizado a `20261130_admin_failure_audit`; 94 archivos fuente | Test escrito | No ejecutado; PostgreSQL fresh/upgrade/downgrade/re-upgrade desconocido |
| Billing / payouts | Payout por ID + instructor + processing, con lock y verificación estricta del importe | Regresiones escritas | No ejecutadas; payout permanece desactivado y sin transferencia |
| Sandbox JavaScript | Worker dedicado, CSP por Worker, retorno privado por MessagePort | E2E adversarial escrito | No ejecutado; no declarar aislamiento verificado |
| Certificate / Mastery | 404 genérico y error temporal recuperable diferenciados | Tests de retry escritos | No ejecutados |
| Duel | ACK obligatorio para avanzar; replay idéntico idempotente; selección distinta devuelve 409 | Backend + E2E de pérdida de respuesta escritos | No ejecutados |
| Project | Python/JS local no otorgan progreso; SQL verificado en servidor | Backend ya cubre manipulación `passed=true`; no ejecutado | Python/JS aún sin verificador confiable |
| Contenido Track30 | 32 lecciones/420 preguntas con sustitución de fuentes y correcciones registradas | Gates estructurales disponibles | NO_GO hasta revisión humana independiente, exactitud/pedagogía ES/EN y ejecución |
| Accesibilidad / UX | Criterios por ruta en UX_ACCEPTANCE_GATES y baseline visual histórica | Automatización y revisión manual pendientes | WCAG 2.2 AA no acreditado; beta H.10 no realizada |
| CI / release | Workflow define backend/frontend/E2E/Android | Run exacto 46363197279 | BLOCKED: runner_id=0, steps=[]; ningún test fue ejecutado |

No derivar un total o porcentaje global. Los próximos estados deben asociarse al SHA y a logs/artefactos reales. Los gates P0 y los bloqueos humanos siguen abiertos.


## Snapshot de continuidad y evidencia — 2026-11-30, corte remoto posterior

**HEAD remoto observado:** `9e5c522cf0b5a5a329e2998653ba30528944ec00`; PR #489 OPEN / DRAFT / unmerged; base `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`. El corte anterior de esta misma tabla, sobre `a16b46a...`, es histórico y no representa el HEAD de este addendum.

| Área | Implementación al SHA observado | Prueba/artefacto escrito | Verificación real |
|---|---|---|---|
| Alembic | 94 revisiones fuente; test AST/ScriptDirectory espera `20261130_admin_failure_audit` | Test de grafo y guardas de downgrade | No ejecutado; PostgreSQL fresh/upgrade/downgrade/re-upgrade desconocido |
| CI | Workflow contiene backend/frontend/E2E/Android | Run [46365686879](https://github.com/Neopram/whetzy/actions/runs/46365686879) | Cuatro jobs `runner_id=0`, `steps=[]`; ningún test llegó a arrancar |
| JavaScript Worker | Worker dedicado, CSP propia, retorno por MessagePort | E2E red/import/child worker/spoof | No ejecutado; CSP de producción no verificada |
| Markdown de contenido | Allowlist de esquemas y degradación a texto plano | Regresiones javascript/data/vbscript/obfuscación/mailto/tel | No ejecutadas |
| Evidencia del catálogo | Build expone código SHA y content tree SHA por separado; fecha del último commit de content, con fallback en historial superficial | Prueba i18n/metadatos y fallback | No ejecutada; SHA identifica archivos, no acredita calidad/licencia |
| Tutor | Prompt multidominio y reglas curriculares/runtime | Tests de contexto Python/JS/fill_blank/fix_bug con proveedor capturador | No ejecutados; factualidad real por materia no medida |
| Perfil / Push | Preferencia cargada desde servidor; control bloqueado durante carga y secuencia DELETE-first | Regresión de error de lectura y baja fallida | No ejecutadas; falta E2E multi-dispositivo/permisos |
| Payout | Identidad, estado, lock e importe exacto fail-closed | Tests de mismatch/missing/bool/string | No ejecutados; falta moneda/proveedor canónicos y sandbox; payouts siguen apagados |
| Retención | `admin_action_failures` purgado a 90 días y descrito en la matriz | Test de retención | No ejecutado; TTL legal de otras tablas sigue pendiente |
| Gobierno Git | PR sin merge; master reportado sin protección | Evidencia API de objeto/rulesets | Owner debe activar protección o aprobar alternativa compatible |
| Contenido Track30 | Reescritura/cambio de fuentes y gate explícito | Gates estructurales | `NO_GO`; falta sign-off humano independiente |
| UX / accesibilidad | Criterios por ruta y base visual histórica | Tests y checklist | WCAG 2.2 AA no acreditado; H.9/H.10 requieren dispositivos y beta reales |

No modificar los porcentajes históricos ni calcular media global. La mejora solo se puede elevar de implementación a verificada al incorporar comando, entorno, SHA, logs y artefacto con ejecución real.


## Snapshot exacto de continuidad — 2026-11-30

**SHA de código observado:** `1fb31fa5e7bc00bd0a44bb32b342b7d93aa47af2`; PR #489 OPEN / DRAFT / unmerged; base `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`; 1.484 commits ahead, 0 behind. Este snapshot posterior no altera porcentajes históricos ni calcula una media.

| Área | Estado de implementación | Evidencia actual | Resultado de verificación |
|---|---|---|---|
| Alembic | 94 archivos fuente; test de grafo espera `20261130_admin_failure_audit` | Tests/guardas fuente | No ejecutado; PostgreSQL fresh/downgrade/re-upgrade desconocido |
| CI | Workflow define 4 jobs | Run [46366111315](https://github.com/Neopram/whetzy/actions/runs/46366111315) | Cuatro jobs `runner_id=0`, `steps=[]`; ningún test ejecutado |
| Worker JS | Worker dedicado, CSP por Worker, retorno privado MessagePort | E2E adversarial escrito | No ejecutado; no declarar aislamiento verificado |
| Markdown | Allowlist http/https/mailto/tel; unsafe URL a texto plano | Casos javascript/data/vbscript/obfuscación escritos | No ejecutados |
| Tutor | Prompt multidominio y reglas específicas de Python/JS/fill_blank/fix_bug | Integración con proveedor capturador | No ejecutada; factualidad por dominio sin medir |
| Evidence | Código SHA separado de content tree SHA; fecha de contenido y dirty/shallow fallback | Tests de meta y fallback | No ejecutados; el hash identifica contenido, no calidad/licencia |
| Perfil / Push | Preferencia leída desde servidor; control bloqueado durante carga | Regresiones de carga y baja fallida | No ejecutadas; falta E2E multi-dispositivo |
| Billing / payouts | ID + instructor + status + lock + importe exacto | Tests fail-closed | No ejecutados; moneda/proveedor y sandbox P0; payouts apagados |
| Privacidad | Eventos admin 5xx independientes, retención 90 días | Test de retención añadido | No ejecutado; TTL legal de eventos restantes pendiente |
| Gobierno | PR Draft; master reportado sin protección | Objeto de rama + restricción de rulesets observados | Owner debe activar protección o aprobar alternativa |

No promediar estas dimensiones. No declarar release-ready mientras sigan abiertos P0, no exista ejecución real de suites y falten los sign-offs humanos.
