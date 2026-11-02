> **Versión 2 · generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

> **Alcance:** tarea exclusivamente de **análisis y documentación**. No se implementa ningún dashboard, backend, endpoint, modelo, migración, automatización, integración, Command Center, almacenamiento de evidencias ni cambio de Dockerfile. La versión 1 de este cuadro (120 dimensiones con porcentajes manuales) está en el commit `418c9d6a` de esta rama.

# WHETZY — Inventario consolidado y cuadro técnico-operativo (v2)

Sustituye al cuadro v1 como documento de referencia. Detalle del análisis 121–160: [`WHETZY_ASSURANCE_DIMENSIONS_121_160.md`](WHETZY_ASSURANCE_DIMENSIONS_121_160.md). Diagnóstico y evolución: [`WHETZY_EXECUTIVE_DIAGNOSIS.md`](WHETZY_EXECUTIVE_DIAGNOSIS.md). Discrepancias: [`WHETZY_HISTORICAL_DISCREPANCIES.md`](WHETZY_HISTORICAL_DISCREPANCIES.md).

## 1. Método de análisis (reglas de evidencia)

1. **Los porcentajes históricos no son hechos.** Los de la v1 se pusieron a mano; se conservan rotulados *opinión, no verificado*. Lo que se muestra en la columna principal es la **EIAE** (estimación de implementación ajustada por evidencia, §0), no una medición. La banda de implementación del §3 (≥ 70 presente, 40–69 parcial, < 40 mínima) es solo una lectura de esa estimación. **No hay media global ni índice de preparación**, y no se calculan.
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
| De ellas, con estimación propia | hasta 128 (la 124 es un **riesgo transversal** sin estimación; la 158 es transversal pero no es fila: amplía la #42) |

> Nota de coherencia: de las 120 originales, ninguna se retira. Las 6 diferidas son **IDs propuestos** (130, 131, 137, 140, 156, 159): no reducen las 129 porque nunca se sumaron a ellas. Comprobación: 9 nuevas + 23 ampliadas + 2 fusionadas + 6 diferidas = 40 IDs propuestos.

Transversales: **124** (idempotencia) es un **riesgo transversal**: se relaciona con #51, #52, #53, #54, #58 y #30 solo para **detectar fallos**, y **no hereda aprobaciones** de ellas; **158** (aislamiento multiusuario) es un criterio añadido a la #42. Ninguna se estima dos veces.

## 0. Estimación de implementación ajustada por evidencia (EIAE)

> **Cómo leer las cifras.** Las cifras de esta sección son **estimaciones históricas ajustadas por evidencia**. **No miden calidad, preparación para producción ni cumplimiento.** No hay media ni índice global de preparación, y no se calcularán.

### 0.1 Qué es la EIAE y cómo se obtiene

- **Estimación histórica (v1):** la cifra que puse a mano en el cuadro v1 (commit `418c9d6a`), a partir de lectura de código y de informes de agentes. Es una opinión, etiquetas V/L/G.
- **EIAE:** la estimación histórica **recortada por un techo** según la evidencia registrada. Solo habla de **implementación**; no dice nada sobre verificación ni operación (que están en sus propias columnas del §3).
- **Los techos son criterios heurísticos internos**: **60 %** cuando no hay verificación registrada y **70 %** cuando hay verificación local `pass` sin observación en producción. **No son estándares ni mediciones**; los fijé yo para que "implementado y no comprobado" no pueda parecer "casi listo". Podrían ser otros valores; lo que importa es que el techo existe y por qué.
- **El techo no mejora ni empeora la realidad.** Una fila con EIAE 60 % no está "al 60 % de nada": significa *construido, sin comprobar*.
- Si una evidencia cambia (se registra verificación, o falla), la EIAE de la fila se recalcula con la misma regla y el cambio queda en el registro histórico (§0.7).

### 0.2 Estados

| Estado | Significado | Filas |
|---|---|---|
| `CAPPED_UNVERIFIED` | Estimación limitada al techo de 60 % por falta de verificación registrada | **81** (73 fueron recortadas desde una cifra histórica mayor; 8 ya valían 60 y solo alcanzan el techo) |
| `CAPPED_LOCAL_ONLY` | Techo de 70 %: verificación local `pass`, sin producción | 5 |
| `UNVERIFIED_BELOW_CAP` | Por debajo del techo y sin verificación registrada | 27 |
| `EVIDENCE_FAIL` | Evidencia registrada en `fail`; cifra histórica baja conservada | 2 |
| `UNKNOWN_ORIGINAL` | Original sin estimación histórica | 5 |
| **Total originales** | | **120** |

Las **81** filas `CAPPED_UNVERIFIED` están marcadas una por una en la tabla de §0.3. Las 73 recortadas indican cuánto optimismo histórico había; las 8 restantes no han cambiado.

### 0.3 Dimensiones originales (1–120)

| ID | Dimensión | Estimación histórica (v1, opinión) | EIAE | Estado | Motivo |
|---|---|---|---|---|---|
| 1 | Landing | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 2 | Onboarding | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 3 | Hoy (misiones y estado) | 70 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 4 | Práctica adaptativa | 90 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 5 | Rutas y catálogo | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 6 | Simulacros | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 7 | Certificados verificables | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 8 | Duelos y ligas | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 9 | Perfil y Ajustes (fase 1 de 3) | 55 % | 55 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 10 | Racha, misiones, tienda de racha | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 11 | Enrutado manual | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 12 | Estado (Zustand) | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 13 | Cliente de API único | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 14 | Tokens de diseño neón | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 15 | i18n ES/EN | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 16 | Accesibilidad | 70 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 17 | Offline / PWA | 60 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada (la cifra histórica ya valía 60) |
| 18 | Capacitor (nativo) | 55 % | 55 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 19 | Pruebas unitarias (283 ficheros) | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 20 | Regresión visual (no reproducible en contenedor) | 60 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada (la cifra histórica ya valía 60) |
| 21 | Endpoints (192 rutas con matriz) | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 22 | Servicios | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 23 | Motor BKT/FSRS/Elo | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 24 | Modelos | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 25 | Esquemas Pydantic | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 26 | Configuración | 70 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 27 | Logging | 60 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada (la cifra histórica ya valía 60) |
| 28 | Manejo de errores | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 29 | Límite de tasa | 55 % | 55 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 30 | Bucles de fondo | 70 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 31 | Esquema | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 32 | Migraciones (76, una cabeza) | 90 % | 70 % | `CAPPED_LOCAL_ONLY` | techo 70: verificación local `pass`, sin observación en producción |
| 33 | Índices | 70 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 34 | Integridad referencial (deriva D-1) | 60 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada (la cifra histórica ya valía 60) |
| 35 | Tipos monetarios (Float pendiente en rama) | 50 % | 50 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 36 | Zonas horarias (5 utcnow, 2 columnas naive) | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 37 | Retención | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 38 | Backups | 35 % | 35 % | `EVIDENCE_FAIL` | hay una evidencia en `fail`; se conserva la cifra histórica baja |
| 39 | Restauración (1 ensayo) | 40 % | 40 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 40 | Carga de contenido y seeds | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 41 | Autenticación | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 42 | Autorización (matriz) | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 43 | Sesiones y refresh | 60 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada (la cifra histórica ya valía 60) |
| 44 | CSRF | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 45 | 2FA | 65 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 46 | Secretos y claves | 55 % | 55 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 47 | Clave admin en claro (10 rutas) | 40 % | 40 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 48 | PII en logs | 55 % | 55 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 49 | Dependencias | — | unknown | `UNKNOWN_ORIGINAL` | sin estimación histórica: no hay base para una cifra |
| 50 | Cabeceras y CORS | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 51 | Paddle | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 52 | RevenueCat | 25 % | 25 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 53 | Stripe | 20 % | 20 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 54 | Créditos | 70 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 55 | Referidos | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 56 | Antifraude | 55 % | 55 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 57 | Planes y derechos | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 58 | Reembolsos | 55 % | 55 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 59 | Marketplace de instructores (apagado) | 40 % | 40 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 60 | Configuración de precios | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 61 | BKT | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 62 | FSRS | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 63 | Elo | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 64 | Colocación | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 65 | Banco de práctica | 100 % | 70 % | `CAPPED_LOCAL_ONLY` | techo 70: verificación local `pass`, sin observación en producción |
| 66 | Simulacros reservados | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 67 | Lecciones | 55 % | 55 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 68 | Glosario | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 69 | QA de contenido (piloto de lecciones 6/10) | 60 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada (la cifra histórica ya valía 60) |
| 70 | Licencias de fuentes | 90 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 71 | Tutor | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 72 | Cuotas | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 73 | Telemetría llm_calls | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 74 | RAG | 70 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 75 | Proveedor y respaldo | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 76 | Costes reales (llm_prices vacío) | 20 % | 20 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 77 | Moderación | — | unknown | `UNKNOWN_ORIGINAL` | sin estimación histórica: no hay base para una cifra |
| 78 | Presupuesto diario (por proceso) | 60 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada (la cifra histórica ya valía 60) |
| 79 | Prompts versionados | — | unknown | `UNKNOWN_ORIGINAL` | sin estimación histórica: no hay base para una cifra |
| 80 | Evaluación de calidad del tutor | — | unknown | `UNKNOWN_ORIGINAL` | sin estimación histórica: no hay base para una cifra |
| 81 | Docker | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 82 | Railway | 65 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 83 | Cloudflare Pages | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 84 | Codemagic | 40 % | 40 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 85 | CI remoto (25 de 25 runs en fallo) | 5 % | 5 % | `EVIDENCE_FAIL` | hay una evidencia en `fail`; se conserva la cifra histórica baja |
| 86 | Puerta local | 85 % | 70 % | `CAPPED_LOCAL_ONLY` | techo 70: verificación local `pass`, sin observación en producción |
| 87 | Observabilidad (Sentry apagado) | 45 % | 45 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 88 | Alertas | — | unknown | `UNKNOWN_ORIGINAL` | sin estimación histórica: no hay base para una cifra |
| 89 | Dominios y DNS | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 90 | Entornos (ENVIRONMENT sin fijar) | 45 % | 45 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 91 | README y arranque | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 92 | Runbook | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 93 | ADR | 90 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 94 | Ledger | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 95 | Changelog | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 96 | Inventario de documentos | 95 % | 70 % | `CAPPED_LOCAL_ONLY` | techo 70: verificación local `pass`, sin observación en producción |
| 97 | Guarda docs-vs-código | 90 % | 70 % | `CAPPED_LOCAL_ONLY` | techo 70: verificación local `pass`, sin observación en producción |
| 98 | Protocolo §7 (no pasado en las 8 ramas) | 40 % | 40 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 99 | Coordinación de sesiones | 65 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 100 | Traspaso a la siguiente IA | 90 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 101 | RGPD | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 102 | CCPA | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 103 | Términos y privacidad | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 104 | App Store 1.2 (reportes y bloqueos) | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 105 | Login con Apple (sin verificar contra Apple) | 50 % | 50 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 106 | Ficha de Play | 60 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada (la cifra histórica ya valía 60) |
| 107 | Compilación iOS | 15 % | 15 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 108 | Firma Android | 25 % | 25 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 109 | Cookies y DNT | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 110 | Publicación en tiendas | 10 % | 10 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 111 | Analítica de servidor | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 112 | Analítica de cliente | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 113 | Atribución | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 114 | SEO y prerender | 80 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 115 | Correo transaccional | 75 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 116 | Correo de marketing (apagado por flag) | 30 % | 30 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 117 | Push (sin manejador en el SW) | 30 % | 30 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 118 | Redes y distribución | 20 % | 20 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |
| 119 | Inteligencia competitiva | 85 % | 60 % | `CAPPED_UNVERIFIED` | techo 60: sin verificación registrada |
| 120 | Experimentos A/B | 50 % | 50 % | `UNVERIFIED_BELOW_CAP` | por debajo del techo; sin verificación registrada |

### 0.4 Dimensiones desconocidas: originales frente a nuevas

Son dos grupos distintos y no se suman:

**a) Cinco originales sin estimación histórica** (`UNKNOWN_ORIGINAL`; ya lo eran en la v1): #49 Dependencias, #77 Moderación, #79 Prompts versionados, #80 Evaluación de calidad del tutor, #88 Alertas.

**b) Cuatro dimensiones nuevas sin estimación** (nacen en esta ronda; no existía cifra que perder): #122 Gestión de incidentes, #127 Automatización de operaciones, #144 Seguridad frente a prompt injection, #153 Compatibilidad real. Estado: `UNKNOWN_NEW`.

**Aparte, #124 Idempotencia transversal:** no es una dimensión sin estimación en el mismo sentido. Es un **riesgo transversal** (ver §0.6): no se estima y **no hereda ninguna aprobación** de las filas con las que se relaciona.

### 0.5 Estimaciones históricas frente a estimaciones nuevas

| Origen | Filas | Naturaleza |
|---|---|---|
| **Históricas** | 115 de las 120 originales (todas menos las 5 sin estimación) | Opinión de la v1, **ajustada** por techo; ya existían |
| **Nuevas de esta ronda** | **#126** Inventario de procesos ≈ 25 % · **#133** Coste por usuario y funcionalidad ≈ 20 % · **#148** Gestión de proveedores ≈ 30 % · **#151** Rendimiento percibido ≈ 25 % | **Estimaciones G sin precedente histórico**, puestas ahora a partir de lectura de código y documentos (`privacy.py`, `docs/legal/dpa.*`, `check-bundle`, `llm_calls`). Estado `NEW_ESTIMATE_G`. No hay ninguna evidencia de verificación detrás. **No son comparables con las históricas** y no deben mezclarse en ningún cómputo |

### 0.6 #124 Idempotencia: riesgo transversal, sin aprobación derivada

#124 no tiene EIAE y **no se deriva ningún aprobado**: aunque #51 (Paddle) tenga controles de idempotencia, eso **no** extiende un visto bueno a créditos, promociones, reembolsos o raíles secundarios. Los problemas conocidos (por lectura, ninguno reproducido) son:

- **Stripe y RevenueCat sin deduplicación**; RevenueCat sin `REFUND` y devolviendo `True` ante un evento desconocido (Pg-8).
- **Reembolso con commit intermedio**: un fallo posterior hace que el reintento de Paddle se descarte (Pg-1).
- **Promo `max_uses` sin bloqueo** y unicidad sin captura (Pg-4); **unicidad sin savepoint** en créditos y referidos (Pg-5).
- **Pagos de instructor duplicables por periodo** (Pg-6, latente) y **`spend_fifo` sin bloqueo** (Pg-7).
- **Orden de `subscription.*` no atómico** (Pg-2).

La derivación entre #124 y las filas de pagos sirve **solo para detectar fallos** (una fila en `fail` marca el riesgo), nunca para conceder un `pass`. Detalle: [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md) §3.

### 0.7 Registro histórico de cifras y evidencias

**Versiones del cuadro**

| Versión | Commit | Qué contenía | Cifras |
|---|---|---|---|
| v1 | `418c9d6a` | 120 dimensiones, un porcentaje manual por fila | Estimación histórica; **media de 68 % publicada (retirada)**; recuento de etiquetas V 37, L 61, G 17, N 5 |
| v2 | `1d78e283` | 129 evaluables, tres capas, porcentajes marcados como opinión | Las mismas cifras históricas; sin media |
| v2.1 | `5d977070` | Sección de "porcentajes realistas" con techos | EIAE bajo el nombre «realista» |
| v2.2 | este commit | Renombrado a EIAE; estados `CAPPED_*`; separación de desconocidas y nuevas | Sin cambios de valor respecto a v2.1 |

**Filas cuya cifra cambió entre la estimación histórica y la EIAE:** 78 de 115. Lista (ID: histórica → EIAE): #1: 85→60, #2: 85→60, #3: 70→60, #4: 90→60, #5: 85→60, #6: 80→60, #7: 85→60, #8: 80→60, #10: 80→60, #11: 80→60, #12: 85→60, #13: 80→60, #14: 85→60, #15: 85→60, #16: 70→60, #19: 85→60, #21: 85→60, #22: 80→60, #23: 85→60, #24: 75→60, #25: 80→60, #26: 70→60, #28: 75→60, #30: 70→60, #31: 75→60, #32: 90→70, #33: 70→60, #36: 85→60, #37: 80→60, #40: 85→60, #41: 75→60, #42: 85→60, #44: 85→60, #45: 65→60, #50: 75→60, #51: 80→60, #54: 70→60, #55: 75→60, #57: 75→60, #60: 80→60, #61: 85→60, #62: 85→60, #63: 85→60, #64: 80→60, #65: 100→70, #66: 75→60, #68: 80→60, #70: 90→60, #71: 80→60, #72: 85→60, #73: 75→60, #74: 70→60, #75: 80→60, #81: 80→60, #82: 65→60, #83: 80→60, #86: 85→70, #89: 80→60, #91: 80→60, #92: 75→60, #93: 90→60, #94: 80→60, #95: 85→60, #96: 95→70, #97: 90→70, #99: 65→60, #100: 90→60, #101: 85→60, #102: 75→60, #103: 80→60, #104: 80→60, #109: 80→60, #111: 75→60, #112: 75→60, #113: 80→60, #114: 80→60, #115: 75→60, #119: 85→60.

**Evidencias vigentes** (quedan igual; ver §5): EV-0001 (`pass`, producción, limitada), EV-0002 (`pass`, local), EV-0003 (`fail`, local) y tres observaciones sin ficha. Ninguna evidencia nueva se ha añadido en esta ronda; **ninguna cifra se ha cambiado para mejorar el aspecto del resultado**: la única operación aplicada es el techo, que solo puede bajar una cifra.

**Regla para cambios futuros:** cada vez que cambie una EIAE se añade una fila aquí con fecha, ID, cifra anterior, cifra nueva, evidencia que lo justifica y quién la registró. No se editan filas antiguas.

### 0.8 Prioridades

Las prioridades ejecutivas **no se ordenan por EIAE**; se basan en impacto, riesgo y calidad de la evidencia. Véase [`WHETZY_EXECUTIVE_DIAGNOSIS.md`](WHETZY_EXECUTIVE_DIAGNOSIS.md) §5.

## 3. Inventario consolidado — dimensiones originales (1–120)

Bandas de implementación derivadas de la estimación histórica (ver §1.1): mínima = 11, parcial = 29, presente = 75, unknown = 5. Verificación conocida (V) en **7** filas; operación conocida (V) en **1** fila. El resto es `unknown`.

### A. Producto y app

| ID | Dimensión | Estimación histórica (v1, opinión) | Etiq. hist. | Implementación | Verificación | Operación | Ampliación |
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
| 124 | Idempotencia transversal | NEW_PROPOSED · TRANSVERSAL (riesgo) | sin estimación | unknown | unknown | riesgo transversal; no hereda aprobaciones de otras filas. Casos rojos conocidos: Pg-1…Pg-8 (por lectura, sin reproducir) |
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
