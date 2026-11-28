> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

> **Alcance:** diagnóstico **documental**. Ninguna parte de este documento implica implementar herramientas de medición, dashboards, endpoints, modelos, migraciones ni cambios de arquitectura. Ningún porcentaje de aquí es una medición: los que aparecen son los históricos, rotulados como opinión.

# WHETZY — Diagnóstico técnico y operativo (v2)

Inventario y método: [`WHETZY_SCORECARD.md`](WHETZY_SCORECARD.md). Riesgos: [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md). Discrepancias: [`WHETZY_HISTORICAL_DISCREPANCIES.md`](WHETZY_HISTORICAL_DISCREPANCIES.md). Traspaso: [`WHETZY_NEXT_AI_HANDOFF.md`](WHETZY_NEXT_AI_HANDOFF.md).

## 1. Diagnóstico ejecutivo

**En una frase:** Whetzy tiene mucho más construido que comprobado. El producto y el motor adaptativo están implementados y bien documentados (calidad de evidencia: lectura de código, **L**), pero de 120 dimensiones originales solo **7** tienen una verificación registrada en esta misión (2 de ellas **fallan**) y solo **1** tiene una observación en producción (limitada). El resto es `unknown`, no «bueno» ni «malo».

| Área | Lo que se sabe | Calidad | Lo que NO se sabe |
|---|---|---|---|
| Producto y motor académico | Implementado y coherente con las constantes documentadas (BKT, FSRS, Elo, certificación) | L | Si se comporta así en producción; calidad pedagógica con datos reales |
| Banco de contenido | `catalog_coverage.py`: práctica pendiente 0; reservadas pendientes 821 | V (cobertura) | Calidad de las preguntas (piloto de lecciones 6/10, no superado) |
| Seguridad | 16 hallazgos documentados; 10 rutas con clave en claro; refresh sin rotar; TOTP reutilizable | V/L (lectura) | Explotabilidad real, dependencias (no auditadas), configuración de producción |
| Pagos | Paddle idempotente y firmado; 12 fallos y riesgos por lectura (carreras incluidas) | L | Ninguno reproducido; si Paddle opera en producción o sandbox |
| Infraestructura | Imagen, arranque y despliegue descritos; CI remoto sin verificar nada (25 de 25 runs fallan) | V el CI, L el resto | Backups, `ENVIRONMENT` en Railway, variables, alertas |
| Datos | Una cabeza de Alembic (EV-0002); deriva modelo/BD (D-1) | V cabeza, V deriva | Estado real de la BD de producción; cascadas |
| Documentación | Guarda docs-vs-código pasa; inventario al día | V | Documentos vivos desfasados (ver discrepancias) |
| Gestión | Ledger, ADR y protocolo §7; 8 ramas sin §7 ni nivel 2 | V | Estado de otras sesiones (no se pueden leer) |
| Operación y observabilidad | `/health/*` responde (EV-0001); `/metrics` público | V limitado | Degradación, alertas, incidentes, costes |

## 2. Evolución respecto a la evaluación anterior (v1)

| Aspecto | v1 (commit `418c9d6a`) | v2 (ahora) | ¿Cambió el sistema? |
|---|---|---|---|
| Dimensiones | 120 | 129 evaluables (160 IDs reservados) | No: solo el inventario |
| Porcentajes | Numéricos, con media simple de 68 % | Conservados como *opinión, no verificado*; **la media de 68 % queda retirada** | No |
| Capas | Una cifra por fila | Implementación, verificación y operación por separado | No |
| Etiquetas | V 37, L 61, G 17, N 5 (recontadas) | Conservadas para implementación; verificación conocida 7/120; operación conocida 1/120 | No |
| Evidencias | Ninguna ficha | EV-0001, EV-0002, EV-0003 + 3 observaciones | No: solo se documentó |
| Contrastes | — | 40 IDs propuestos contrastados: 9 nuevas, 23 amplían, 2 fusionadas, 6 diferidas | No |
| Estado real del sistema | Sin cambios de código | Sin cambios de código | **Ninguno** |

**Regla de comparación aplicada (mejora solo con evidencia nueva):** no hay ninguna mejora ni deterioro que afirmar. Lo que cambió es la **precisión con la que se sabe** el estado, y se ha rebajado la confianza en las cifras anteriores.

## 3. Qué ha cambiado realmente y qué continúa sin verificar

**Cambió (verificable en el repo, rama `claude/youthful-allen-i8k7zb-handbook`):**
- Inventario ampliado a 129 evaluables con trazabilidad de los 160 IDs.
- 23 filas con criterios de aceptación ampliados (sin ejecutar ninguno).
- Método de evidencia en tres capas; `unknown` explícito.
- Tres evidencias con limitaciones y tres observaciones; registro de discrepancias.

**Continúa sin verificar (lista no exhaustiva, véase el cuadro):** valores de Railway/Cloudflare; si existe `REDIS_URL`; backups de producción; cobertura real de tests; suite de `master` completa; `pip-audit`/`npm audit`; llamadores de `X-Admin-Key`; llamador de `/push/streak-reminder`; que los precios configurados coincidan con Paddle; calidad lingüística ES/EN; rendimiento; accesibilidad con lector de pantalla real; el contenido de las sesiones que no puedo leer.

## 4. Bloqueos

| Bloqueo | Quién | Qué desbloquea |
|---|---|---|
| `ENVIRONMENT=production` sin fijar (declaración del dueño) | Dueño | Interpretar S-7; comprobar el proveedor `test` de OAuth |
| Identificar llamadores de `X-Admin-Key` | Dueño | Valorar el riesgo S-1 antes de cualquier decisión |
| CI de GitHub (causa desconocida) | Dueño (facturación/runners) | Verificación remota |
| Fuente de precios de LLM | Dueño | Dimensión 133 |
| Cohorte beta ≥ 30 usuarios (H.10) | Dueño/mercado | Dimensiones 137, 138, 140 |
| Primer piloto B2B (H.39) | Dueño/mercado | Dimensión 159 |
| Acceso de solo lectura a Railway/Cloudflare (variables y backups) | Dueño | Operación de la mayoría de filas de infraestructura |
| Decisión del Plan C de contenido (piloto 6/10) | Dueño | Dimensiones 66, 67, 69 |
| Cuentas de tienda, keystore, SDK Android (H.2, H.3, H.5, H.14) | Dueño | Dimensiones 84, 105–108, 110 |

## 5. Prioridades (orden propuesto; **nada iniciado**)

**P0 — saber más sin cambiar nada (análisis de solo lectura):**
1. Registrar, con ficha completa, las observaciones ya hechas (CI, `/metrics`, proveedores OAuth) y las 3 comprobaciones sencillas pendientes: `ENVIRONMENT` (si el dueño lo autoriza), versión desplegada (`GET` de solo lectura sobre un endpoint que la exponga, si existe) y estado de backups (dato del dueño).
2. Ejecutar y registrar la suite completa de `master` en un entorno controlado (dimensiones 19, 21, 22, 23…).
3. Ejecutar `pip-audit` y `npm audit` y registrar el resultado (dimensión 49).
4. Reproducir uno a uno los riesgos de carrera de pagos (124, 51–58) antes de calificarlos.

**P1 — cerrar discrepancias documentales:** véase el registro; todas son de texto.

**P2 — decisiones del dueño ya listadas** (`WHETZY_DECISIONS_AND_PENDING_WORK.md` «Cuestiones abiertas»).

**P3 — dimensiones diferidas:** revisar solo cuando se cumpla su disparador.

**Fuera de este diagnóstico (ya documentado en otros sitios):** integración de las 8 ramas (`WHETZY_GITHUB_DEPLOYMENT_ORDER.md`) y backlog de seguridad (`WHETZY_OPEN_RISKS.md`). No se inicia nada de eso aquí.

## 6. Siguiente orden de trabajo para otra IA

1. Leer `WHETZY_SCORECARD.md` §1 (método) y el registro de discrepancias.
2. Elegir una fila `unknown` de la lista P0, ejecutar **solo comprobaciones de lectura**, registrar procedimiento, entorno, fecha, commit y resultado, y actualizar la fila **sin** usar porcentajes.
3. No implementar herramientas de seguimiento; no abrir PR de código; no cerrar ni fusionar PR.

## Addendum ejecutivo — estado de la rama Whetzy #488, 2026-11-28

El diagnóstico principal es una fotografía de master 7b145b8f del 2026-11-02 y se conserva como histórico. La rama feat/whetzy-reconciled-transform-2026-11-28 contiene estas mejoras propuestas:

- **Integridad:** nonce HMAC, cuota diaria LLM y rate limit multi-worker con PostgreSQL; readiness ya no necesita Redis; migración y tests añadidos.
- **Admin/2FA:** 10 rutas script-admin protegidas con HMAC, rechazo de clave en claro, tests de cobertura; activación 2FA revoca sesiones previas e incrementa jwt_version; anti-replay TOTP y pruebas nuevas.
- **Datos/KPIs:** primer Metric Registry tipado para 7 métricas; las definiciones de retención/referidos siguen esperando al Owner y NPS permanece null sin encuesta.
- **Motor:** validaciones defensivas de parámetros/entradas FSRS, BKT e IRT sin cambiar fórmulas pedagógicas.
- **Contenido:** verificador SPDX fail-closed y errores controlados para índices malformados; contenido no licenciado sigue en cuarentena.
- **Cola:** CI habilita pruebas de dos workers sobre PostgreSQL; send_email, export_csv y dkt_retrain siguen bloqueados hasta contratos seguros.

**Nada de lo anterior está aceptado todavía:** las pruebas están escritas, pero el run GitHub Actions consultado termina con todos los jobs y steps=[]. No hay PASS/FAIL funcional, migración ejecutada, smoke en staging ni mediciones de rendimiento. #488 permanece open/draft; master y producción no han cambiado. No se afirma que el producto sea competitivo hasta superar las gates y evaluar experiencia, accesibilidad, contenido y uso real.
