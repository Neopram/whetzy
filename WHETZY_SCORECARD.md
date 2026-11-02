> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

> **Estado bajo el marco de aseguramiento propuesto:** este cuadro es **histórico/opinión**, no fuente de verdad: sus porcentajes se pusieron a mano. Se conserva intacto (numeración e historial de las 120). Ver [`WHETZY_ASSURANCE_FRAMEWORK.md`](WHETZY_ASSURANCE_FRAMEWORK.md) (propuesta, no adoptada) y [`WHETZY_ASSURANCE_DIMENSIONS_121_160.md`](WHETZY_ASSURANCE_DIMENSIONS_121_160.md).

# WHETZY — Cuadro de mando (120 dimensiones)

**Fecha:** 2026-11-02, sobre `origin/master` = `7b145b8f`. Estos porcentajes son una **estimación de la sesión coordinadora**, no una medición automática. Sirven para priorizar, no para certificar nada.

## Etiquetas

- **V** — hay un dato medido o comprobado en esta misión (cuenta, ejecución, lectura directa).
- **L** — inferencia razonable de lo que se leyó; no contrastada con producción.
- **G** — estimación débil; trátala como orientación.
- **N** — no medida; no se pone número porque sería inventado.

## Criterios (para repetirlo)

100 % = funciona, está probado, documentado, integrado en `master` y verificado en producción. 0 % = no existe. Una función **implementada en rama y no integrada** no pasa del 50 %; **apagada por flag** se puntúa por lo que existe, no por lo que vende. Volver a puntuar exige citar la evidencia nueva en la fila.

## A. Producto y app

| # | Dimensión | % | Et. |
|---|---|---|---|
| 1 | Landing | 85 | L |
| 2 | Onboarding | 85 | L |
| 3 | Hoy (misiones y estado) | 70 | L |
| 4 | Práctica adaptativa | 90 | L |
| 5 | Rutas y catálogo | 85 | L |
| 6 | Simulacros | 80 | L |
| 7 | Certificados verificables | 85 | L |
| 8 | Duelos y ligas | 80 | G |
| 9 | Perfil y Ajustes (fase 1 de 3) | 55 | L |
| 10 | Racha, misiones, tienda de racha | 80 | G |

## B. Frontend

| # | Dimensión | % | Et. |
|---|---|---|---|
| 11 | Enrutado manual | 80 | L |
| 12 | Estado (Zustand) | 85 | G |
| 13 | Cliente de API único | 80 | L |
| 14 | Tokens de diseño neón | 85 | L |
| 15 | i18n ES/EN | 85 | L |
| 16 | Accesibilidad | 70 | L |
| 17 | Offline / PWA | 60 | G |
| 18 | Capacitor (nativo) | 55 | L |
| 19 | Pruebas unitarias (283 ficheros) | 85 | L |
| 20 | Regresión visual (no reproducible en contenedor) | 60 | V |

## C. Backend

| # | Dimensión | % | Et. |
|---|---|---|---|
| 21 | Endpoints (192 rutas con matriz) | 85 | V |
| 22 | Servicios | 80 | L |
| 23 | Motor BKT/FSRS/Elo | 85 | L |
| 24 | Modelos | 75 | L |
| 25 | Esquemas Pydantic | 80 | G |
| 26 | Configuración | 70 | L |
| 27 | Logging | 60 | V |
| 28 | Manejo de errores | 75 | G |
| 29 | Límite de tasa | 55 | V |
| 30 | Bucles de fondo | 70 | L |

## D. Datos

| # | Dimensión | % | Et. |
|---|---|---|---|
| 31 | Esquema | 75 | L |
| 32 | Migraciones (76, una cabeza) | 90 | V |
| 33 | Índices | 70 | G |
| 34 | Integridad referencial (deriva D-1) | 60 | V |
| 35 | Tipos monetarios (Float pendiente en rama) | 50 | V |
| 36 | Zonas horarias (5 utcnow, 2 columnas naive) | 85 | V |
| 37 | Retención | 80 | L |
| 38 | Backups | 35 | L |
| 39 | Restauración (1 ensayo) | 40 | V |
| 40 | Carga de contenido y seeds | 85 | G |

## E. Seguridad

| # | Dimensión | % | Et. |
|---|---|---|---|
| 41 | Autenticación | 75 | L |
| 42 | Autorización (matriz) | 85 | L |
| 43 | Sesiones y refresh | 60 | V |
| 44 | CSRF | 85 | V |
| 45 | 2FA | 65 | V |
| 46 | Secretos y claves | 55 | L |
| 47 | Clave admin en claro (10 rutas) | 40 | V |
| 48 | PII en logs | 55 | V |
| 49 | Dependencias | — | N |
| 50 | Cabeceras y CORS | 75 | L |

## F. Negocio y pagos

| # | Dimensión | % | Et. |
|---|---|---|---|
| 51 | Paddle | 80 | L |
| 52 | RevenueCat | 25 | V |
| 53 | Stripe | 20 | V |
| 54 | Créditos | 70 | L |
| 55 | Referidos | 75 | L |
| 56 | Antifraude | 55 | V |
| 57 | Planes y derechos | 75 | L |
| 58 | Reembolsos | 55 | V |
| 59 | Marketplace de instructores (apagado) | 40 | V |
| 60 | Configuración de precios | 80 | G |

## G. Académico y contenido

| # | Dimensión | % | Et. |
|---|---|---|---|
| 61 | BKT | 85 | L |
| 62 | FSRS | 85 | L |
| 63 | Elo | 85 | L |
| 64 | Colocación | 80 | L |
| 65 | Banco de práctica | 100 | V |
| 66 | Simulacros reservados | 75 | V |
| 67 | Lecciones | 55 | L |
| 68 | Glosario | 80 | G |
| 69 | QA de contenido (piloto de lecciones 6/10) | 60 | V |
| 70 | Licencias de fuentes | 90 | L |

## H. IA

| # | Dimensión | % | Et. |
|---|---|---|---|
| 71 | Tutor | 80 | L |
| 72 | Cuotas | 85 | L |
| 73 | Telemetría llm_calls | 75 | L |
| 74 | RAG | 70 | G |
| 75 | Proveedor y respaldo | 80 | L |
| 76 | Costes reales (llm_prices vacío) | 20 | V |
| 77 | Moderación | — | N |
| 78 | Presupuesto diario (por proceso) | 60 | L |
| 79 | Prompts versionados | — | N |
| 80 | Evaluación de calidad del tutor | — | N |

## I. Infraestructura y DevOps

| # | Dimensión | % | Et. |
|---|---|---|---|
| 81 | Docker | 80 | L |
| 82 | Railway | 65 | L |
| 83 | Cloudflare Pages | 80 | L |
| 84 | Codemagic | 40 | L |
| 85 | CI remoto (25 de 25 runs en fallo) | 5 | V |
| 86 | Puerta local | 85 | L |
| 87 | Observabilidad (Sentry apagado) | 45 | V |
| 88 | Alertas | — | N |
| 89 | Dominios y DNS | 80 | G |
| 90 | Entornos (ENVIRONMENT sin fijar) | 45 | L |

## J. Documentación y gestión

| # | Dimensión | % | Et. |
|---|---|---|---|
| 91 | README y arranque | 80 | G |
| 92 | Runbook | 75 | V |
| 93 | ADR | 90 | V |
| 94 | Ledger | 80 | L |
| 95 | Changelog | 85 | G |
| 96 | Inventario de documentos | 95 | V |
| 97 | Guarda docs-vs-código | 90 | V |
| 98 | Protocolo §7 (no pasado en las 8 ramas) | 40 | V |
| 99 | Coordinación de sesiones | 65 | L |
| 100 | Traspaso a la siguiente IA | 90 | V |

## K. Cumplimiento y tiendas

| # | Dimensión | % | Et. |
|---|---|---|---|
| 101 | RGPD | 85 | L |
| 102 | CCPA | 75 | L |
| 103 | Términos y privacidad | 80 | G |
| 104 | App Store 1.2 (reportes y bloqueos) | 80 | L |
| 105 | Login con Apple (sin verificar contra Apple) | 50 | V |
| 106 | Ficha de Play | 60 | G |
| 107 | Compilación iOS | 15 | V |
| 108 | Firma Android | 25 | V |
| 109 | Cookies y DNT | 80 | L |
| 110 | Publicación en tiendas | 10 | V |

## L. Mercado y analítica

| # | Dimensión | % | Et. |
|---|---|---|---|
| 111 | Analítica de servidor | 75 | L |
| 112 | Analítica de cliente | 75 | L |
| 113 | Atribución | 80 | L |
| 114 | SEO y prerender | 80 | L |
| 115 | Correo transaccional | 75 | L |
| 116 | Correo de marketing (apagado por flag) | 30 | V |
| 117 | Push (sin manejador en el SW) | 30 | V |
| 118 | Redes y distribución | 20 | L |
| 119 | Inteligencia competitiva | 85 | L |
| 120 | Experimentos A/B | 50 | G |

## Lectura global (recontada del propio cuadro)

- Dimensiones: **120**. Por etiqueta: V = 37, L = 61, G = 17, N = 5.
- Media simple de las 115 con número: **68 %** (estimación; las N no cuentan).
- Filas con 40 % o menos (donde está el riesgo):
- #85 CI remoto (25 de 25 runs en fallo): 5 %
- #110 Publicación en tiendas: 10 %
- #107 Compilación iOS: 15 %
- #53 Stripe: 20 %
- #76 Costes reales (llm_prices vacío): 20 %
- #118 Redes y distribución: 20 %
- #52 RevenueCat: 25 %
- #108 Firma Android: 25 %
- #116 Correo de marketing (apagado por flag): 30 %
- #117 Push (sin manejador en el SW): 30 %
- #38 Backups: 35 %
- #39 Restauración (1 ensayo): 40 %
- #47 Clave admin en claro (10 rutas): 40 %
- #59 Marketplace de instructores (apagado): 40 %
- #84 Codemagic: 40 %
- #98 Protocolo §7 (no pasado en las 8 ramas): 40 %
- Lo que más pesa: CI remoto, backups, entornos, tiendas, clave admin en claro y dinero en `Float`. Producto y motor están más avanzados que la operación.

Relacionado: [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md), [`WHETZY_GITHUB_DEPLOYMENT_ORDER.md`](WHETZY_GITHUB_DEPLOYMENT_ORDER.md), [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md).
