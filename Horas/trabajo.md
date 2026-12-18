# Horas/trabajo — Whetzy
**Corte:** 2026-11-29 15:37 (Europe/Athens)  
**Repositorio:** [Neopram/whetzy](https://github.com/Neopram/whetzy)  
**Autoridad:** Founder / Owner  
**Tipo de registro:** auditoría documental de estado, estimación de esfuerzo y scorecard de cobertura  
**Rama base observada:** `master`  
**SHA base observado:** `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`  
**Rama de este informe:** `docs/horas-trabajo-2026-11-29`  
**Política:** documentación solamente; no modifica código de producto, datos, configuración de producción ni contratos.

> Este informe es una fotografía de evidencia, no una certificación de producción. Los porcentajes son estimaciones explícitas de cobertura funcional a partir de artefactos inspeccionados y antecedentes fechados. No son métricas automáticas ni sustituyen pruebas exactas sobre el SHA actual.

## 1. Resumen ejecutivo

Whetzy ya contiene una base de producto amplia: frontend bilingüe, catálogo educativo, motor adaptativo, backend/API, evaluación, infraestructura de pagos y despliegue, y un conjunto considerable de pruebas y controles de repositorio. El panel Hoy v3 fue integrado en `master` mediante el merge #480, visible en el SHA de corte.

La conclusión no es que Whetzy esté vacío ni que esté listo para producción. La conclusión es: **producto con amplitud funcional significativa, pero cierre de integración, verificación reproducible y preparación operativa todavía pendientes**.

| Indicador | Estado al corte |
|---|---:|
| Rama principal | `master` |
| SHA principal | `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` |
| Último cambio de producto identificado en master | Merge #480 — Home panel v3 |
| PR de transformación abierto | [#489](https://github.com/Neopram/whetzy/pull/489) |
| Head de PR #489 | `6a03031a6767351da478c830a2a1509bec24ca53` |
| Estado PR #489 | OPEN; base `master`; no fusionado |
| Workflow asociado a PR #489 | CI = FAILURE; no se atribuye causa sin logs de pasos |
| Pruebas ejecutadas sobre SHA actual de master en esta auditoría | No ejecutadas |
| Despliegue de producción validado en esta auditoría | No |
| Preparación para release | NO VERIFICADA |

### Hecho importante sobre #489

El PR #489, `feat(whetzy): clean transformation wave 1–4 foundations`, se encuentra abierto y dirigido a `master`. No se ha fusionado ni se debe contabilizar como funcionalidad integrada en la rama principal. Su CI asociado aparece como `failure`; no se ha demostrado aquí si el fallo corresponde a código, runner, configuración o infraestructura. No se convierte un estado rojo en una explicación sin inspeccionar el log del job.

## 2. Qué existe: inventario funcional conocido

Los documentos técnicos de la rama principal describen y catalogan:

- Frontend React/TypeScript con experiencia ES/EN, pantallas de aprendizaje, panel Hoy y componentes de producto.
- Backend Python con API, servicios, esquemas, persistencia y lógica de negocio.
- Catálogo de tracks, skills, lecciones, práctica, simulacros y glosario.
- Motor adaptativo con BKT, FSRS y Elo; colocación basada en IRT/EAP en el estado documentado.
- Flujos de evaluación, elegibilidad, certificados y evidencias.
- Tutor IA, límites/cuotas y configuración de proveedores.
- Pagos y derechos de plan con integración Paddle documentada.
- Trabajos en segundo plano, automatizaciones y operaciones administrativas.
- Infraestructura Docker/Railway/Cloudflare Pages y workflows GitHub Actions.
- Guardas de contenido, autorización, internacionalización, documentación y pruebas.

### Cifras históricas de catálogo — no asumir que son el recuento actual

El último inventario consolidado recordado en la auditoría técnica previa registraba **35 tracks, 912 skills, 14.021 preguntas, 912 lecciones y 1.335 entradas de glosario**. Es una referencia de inventario anterior, no un recuento recién ejecutado sobre el SHA de este informe. Debe recalcularse desde los manifiestos actuales y reconciliarse con la cobertura ES/EN y los gates de publicación.

### Inventario de pruebas histórico — no es un resultado actual

El documento `WHETZY_TESTING_AND_QUALITY.md` (generado el 2026-11-02 sobre un SHA anterior) registraba 233 archivos de pruebas backend, 283 archivos de pruebas frontend y decenas de specs E2E Playwright. También documentaba una puerta local de dos niveles y limitaciones de CI remoto. Estos recuentos describen la estructura histórica, no demuestran que los tests pasen hoy.

La conversación de auditoría del 2026-11-24 registró un resultado local BUILD-08 de 2.177 PASS y 50 FAIL. No se ha vuelto a ejecutar ni vinculado ese resultado al SHA actual; por tanto se conserva como antecedente y no como aceptación de release.

## 3. Scorecard exhaustivo de cobertura funcional

**Escala:** porcentaje = estimación de cuánto del alcance funcional está representado por implementación identificable. No significa que ese porcentaje esté integrado, probado, verificado o desplegado. La confianza de las estimaciones es media-baja hasta ejecutar el inventario exacto y el plan de aceptación sobre SHA fijado.

| Dominio | Cobertura estimada | Implementación | Integración | Pruebas / verificación | Producción | Pendiente principal |
|---|---:|---|---|---|---|---|
| Landing, marketing y navegación | 75% | Amplia | Parcial/alta | No verificado en SHA | No verificado | E2E completo, SEO, enlaces y estados reales |
| Registro, autenticación y onboarding | 65% | Existe | Parcial | No verificado en SHA | No verificado | Flujos completos, recuperación, sesiones y abuso |
| Panel Hoy / dashboard | 85% | Home v3 integrado (#480) | Alta en master | No verificado en SHA | No verificado | Datos reales, responsive, estados vacíos y fallos |
| Tracks, rutas y catálogo | 75% | Catálogo amplio | Parcial/alta | Inventario histórico | No verificado | Integridad, prerrequisitos, paridad y publicación |
| Lecciones y aprendizaje guiado | 65% | Existe base | Parcial | QA editorial incompleto | No verificado | Calidad pedagógica y cobertura bilingüe |
| Práctica y banco de preguntas | 75% | Amplia | Parcial/alta | Guardas documentadas | No verificado | Validación de cada answer key y explicación |
| Simulacros | 65% | Infraestructura y contenido reservado | Parcial | No verificado | No verificado | Temporizador, aleatorización, scoring y equivalencia |
| Examen final | 60% | Flujos y reglas presentes | Parcial | No verificado | No verificado | Anti-leakage, persistencia y validación servidor |
| Placement / IRT / EAP | 65% | Base implementada | Parcial | No verificado | No verificado | Calibración, reproducibilidad y telemetría |
| Test-outs y elegibilidad | 55% | Parcial | Parcial | No verificado | No verificado | Evidencia verificable y gates no eludibles |
| Duelos y ligas | 60% | Funcionalidad parcial | Parcial | No verificado | No verificado | Ciclo completo, concurrencia y antifraude |
| Motor BKT | 65% | Implementado en código | Parcial | Historial de pruebas, no exact-SHA | No verificado | Parámetros persistidos y trazabilidad |
| Motor FSRS | 65% | Implementado en código | Parcial | Historial de pruebas, no exact-SHA | No verificado | Scheduler real, replay y calibración |
| Elo / dificultad adaptativa | 65% | Implementado en código | Parcial | No verificado | No verificado | Consistencia de actualización y auditoría |
| Mastery / evidence ledger | 55% | Base identificada | Parcial | No verificado | No verificado | Evidencia no-Quiz, snapshots y no-fabricación |
| Certificados y verificación | 60% | Flujos presentes | Parcial | No verificado | No verificado | Emisión, revocación y validación pública segura |
| Glosario y referencias | 70% | Catálogo amplio | Parcial | No verificado | No verificado | Duplicados, fuentes, enlaces y paridad |
| Tutor IA | 55% | Base funcional documentada | Parcial | No verificado | No verificado | Aislamiento, cuotas, fallback, evaluación y coste |
| Proveedores / routing IA | 50% | Adaptadores/configuración | Parcial | No verificado | No verificado | Probar timeout, fallback y credenciales reales |
| Contabilidad de uso IA | 40% | Telemetría parcial | Baja/parcial | No verificado | No verificado | Coste real por usuario, límites y reconciliación |
| Backend / API | 70% | Amplia | Parcial/alta | No exact-SHA | No verificado | Contratos, autorización y fallos transaccionales |
| Base de datos / modelos | 70% | Amplia | Parcial/alta | Migraciones históricas | No verificado | Clean install, upgrade, índices y FKs |
| Migraciones Alembic | 70% | Históricamente una cabeza | Por reconfirmar | No exact-SHA | No verificado | Validar desde DB vacía y ruta soportada |
| Pagos Paddle | 55% | Integración y webhook base | Parcial | Sandbox no verificado | No verificado | Webhook replay, idempotencia y reconciliación |
| Free / Pro Max / entitlements | 55% | Reglas documentadas | Parcial | No verificado | No verificado | Entitlements servidor, refund y revocación |
| Seguridad y privacidad | 55% | Controles y matriz documentados | Parcial | No exact-SHA | No verificado | Threat model, autorización negativa y PII |
| Administración / auditoría | 55% | Superficies presentes | Parcial | No exact-SHA | No verificado | Acciones reales, 2FA, audit log y permisos |
| Jobs / workers | 50% | Infraestructura base | Parcial | No verificado | No verificado | Cerrar handlers, retry, DLQ y recuperación |
| Email / notificaciones / OAuth | 40% | Integraciones parciales | Baja/parcial | No verificado | No verificado | Proveedor real, consentimiento y entrega |
| CI / calidad automatizada | 40% | Workflows y puertas locales | Parcial | #489 CI FAILURE | No verificado | Obtener runner/logs y ejecutar suite real |
| E2E / accesibilidad / visual | 45% | Specs y guardas históricas | Parcial | No exact-SHA | No verificado | E2E completo, baseline y WCAG |
| Observabilidad / alertas | 40% | Instrumentación parcial | Parcial | No verificado | No verificado | Alertas, dashboards, trazas y SLO |
| Rendimiento / escalabilidad | 35% | Diseño y algunas guardas | Baja | No hay load/soak actual | No verificado | Benchmarks, límites y profiling |
| Backups / restauración / DR | 35% | Scripts/documentación histórica | No demostrado | Sin ensayo actual | No verificado | Restauración real y RPO/RTO |
| Infraestructura / despliegue | 60% | Docker/Railway/Cloudflare | Parcial | Preview/CI histórico | No verificado | Staging/prod, TLS, smoke y rollback |
| Operación comercial/legal | 35% | Modelo y decisiones | Baja | No verificado | No verificado | Entidad, términos, impuestos, soporte y cobros reales |

### Lectura de los porcentajes

- **Cobertura de producto:** amplia; la mayoría de los dominios tiene una base de implementación.
- **Integración:** menor que la cobertura; varias capacidades dependen de rutas, persistencia, configuración o proveedores que deben probarse juntos.
- **Verificación:** insuficiente para declarar un release. No hay un paquete completo de resultados exact-SHA en este corte.
- **Producción:** no se ha demostrado con evidencia observada durante esta auditoría.

No se publica una media aritmética como “porcentaje real de Whetzy”: sería engañosa porque mezcla catálogo, código, pruebas y operación. La puerta de lanzamiento es conjuntiva: los criterios críticos deben pasar individualmente.

## 4. Horas de trabajo — estimación de cierre

Se conserva como baseline de planificación la estimación anterior, no como medición nueva:

| Bloque | Horas profesionales equivalentes |
|---|---:|
| Cierre de integración, defectos y contratos | 25–40 h |
| Motor adaptativo, persistencia y evidencia | 20–32 h |
| Contenido, assessment y certificación | 15–25 h |
| Pagos, tutor y entitlements | 15–25 h |
| Seguridad, privacidad y administración | 15–25 h |
| CI, E2E, performance y recovery | 20–35 h |
| Staging, despliegue, smoke y release | 10–15 h |
| **Estimación consolidada previa** | **120–197 h** |

Estas partidas explican áreas de trabajo y se solapan parcialmente; el total consolidado de 120–197 h es el baseline de la proyección previa. No sumar nuevamente las filas si se utiliza ese total.

**Interpretación:** horas equivalentes de ingeniería, no horas que una persona deba trabajar ni una promesa de calendario. No descuentan automáticamente trabajo generado por IA o commits que aún no estén integrados y validados.

## 5. Bloqueos y acciones para cerrar

| Prioridad | Bloqueo | Acción verificable | Criterio de salida |
|---|---|---|---|
| P0 | PR #489 abierto | Revisar diff, dependencias, migraciones y conflictos; no fusionar a ciegas | Revisión aprobada y CI verde sobre head exacto |
| P0 | CI de #489 en FAILURE | Inspeccionar workflow run, jobs, runner y logs | Causa identificada y ejecución real |
| P0 | No hay suite exact-SHA registrada | Ejecutar backend, frontend, integración y E2E en SHA fijado | Totales PASS/FAIL/SKIP y artefactos |
| P0 | Pagos no verificados end-to-end | Sandbox Paddle, replay y eventos duplicados | Idempotencia y ledger reconciliado |
| P0 | Mastery y certificados | Recorrer alumno sintético de registro a certificado | Evidencia reproducible y verificación externa |
| P0 | Migraciones y restauración | DB limpia, upgrade soportado, backup y restore | Dos rutas reproducibles sin pérdida |
| P1 | Paridad ES/EN y calidad de contenido | Auditoría automatizada + revisión editorial por muestra estratificada | Errores críticos cero y equivalencia documentada |
| P1 | Tutor y costes | Pruebas de cuota, fallback, timeout y contabilidad | Sin fuga de contexto ni coste no contabilizado |
| P1 | Seguridad | Matriz negativa multiusuario, roles, CSRF/XSS, secretos y rate limits | Sin acceso cruzado ni vulnerabilidades P0/P1 |
| P1 | Rendimiento | Carga, soak, límites, cancelación y degradación | Umbrales acordados medidos |
| P1 | Producción | Staging, smoke, rollback, alertas y TLS | Release checklist firmada |

## 6. Registro de evidencia y cambios

| Evidencia | Referencia | Qué demuestra | Qué no demuestra |
|---|---|---|---|
| SHA master | `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` | Snapshot de rama principal | Que toda la app funcione |
| Merge #480 | Commit anterior | Home panel v3 integrado | E2E ni producción |
| PR #489 | [Pull request](https://github.com/Neopram/whetzy/pull/489) | Transformación wave 1–4 abierta | Integración en master |
| CI de #489 | Workflow asociado: FAILURE | Resultado del workflow | Causa del fallo sin logs |
| `WHETZY_SCORECARD.md` | Documento en master, versión histórica 2026-11-02 | Método y 160 dimensiones/129 evaluables del inventario previo | Porcentajes actuales o release readiness |
| `WHETZY_TESTING_AND_QUALITY.md` | Documento en master, versión histórica 2026-11-02 | Inventario de tests y diseño de CI | Resultado de la suite actual |

## 7. Checkpoint de cierre de la noche

Añadir una fila al terminar cada ciclo de trabajo. No sobrescribir snapshots anteriores.

| Hora local | SHA master | SHA PR | Tests ejecutados | PASS | FAIL | SKIP | Hallazgos nuevos | PR/commit añadido | Estado |
|---|---|---|---|---:|---:|---:|---|---|---|
| 15:37 | `ea3e11b59f47` | `6a03031a6767` | No ejecutados en esta auditoría | N/D | N/D | N/D | CI #489 FAILURE; causa sin determinar | Rama documental creada | Baseline |

### Plantilla para la siguiente actualización

- **Fecha/hora:**
- **SHA base y SHA candidato:**
- **Cambios integrados desde el corte:**
- **Tests realmente ejecutados (comando y entorno):**
- **PASS / FAIL / SKIP:**
- **Defectos corregidos y evidencia:**
- **Defectos abiertos y responsable:**
- **Estado de PR, CI y deploy:**
- **Porcentaje que cambia y por qué:**

## 8. Regla de aceptación

Whetzy no se declara 100% terminado por tener todos los módulos, pantallas o documentos. El producto solo se acepta cuando el recorrido real **registro → aprendizaje → práctica → evaluación → evidencia de dominio → certificado verificable** funciona sobre el candidato exacto, con seguridad, persistencia, pagos/entitlements, observabilidad, recuperación y despliegue comprobados.

**Estado al corte: NO DECLARADO LISTO PARA PRODUCCIÓN.**  
**Siguiente prioridad:** cerrar la cadena de evidencia exact-SHA y el circuito completo del alumno antes de ampliar alcance.
