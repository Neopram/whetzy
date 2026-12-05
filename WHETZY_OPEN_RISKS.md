> **Aviso de vigencia — 2026-11-30:** El cuerpo de este archivo se generó el 2026-11-02 sobre un snapshot histórico; no es una lista viva ni refleja por sí solo el estado de PR #489. Para la tranche actual de ADR, pagos, créditos y bloqueos, consultar [ADR_TRACEABILITY_AUDIT_2026-11-30.md](docs/engineering/ADR_TRACEABILITY_AUDIT_2026-11-30.md) y [RELEASE_READINESS_2026-11-30.md](docs/RELEASE_READINESS_2026-11-30.md). Riesgos revalidados y abiertos: #491 runner CI, #492 aislamiento Worker, #493 contrato de regalos masivos, #494 semántica sesión 40 min, #495 serialización de payouts, #496 eventos RevenueCat no soportados, #497 caducidad de suscripciones, #498 trust boundary IP privada Railway, #499 retención/pseudonimización de IP en rate-limit stats. No cerrar filas históricas sin volver a contrastar el código y evidencia del SHA candidato.

> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Riesgos abiertos

Escala: **Alta** = puede perder dinero/datos/acceso o bloquear lanzamiento; **Media** = degrada seguridad o fiabilidad con condición; **Baja** = higiene. «Estado» usa las etiquetas del conjunto. Las filas de seguridad conservan el ID de [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md).

## Diagrama 17 — Dónde se rompe Whetzy hoy

```mermaid
flowchart TD
    OWN["Un solo humano fusiona y despliega"] --> NOCI["CI de GitHub no verifica<br/>25/25 runs en fallo en segundos"]
    NOCI --> LOC["Solo la puerta local verifica<br/>y no deja rastro remoto"]
    LOC --> DEPLOY["Merge a master = producción<br/>migraciones en el arranque"]
    DEPLOY --> MIGR["Migración lenta o fallida<br/>= caída hasta corregir"]
    DEPLOY --> ENV["ENVIRONMENT sin fijar en prod<br/>proveedor OAuth test, CORS, init_db"]
    PAY["Webhooks de pago"] --> RACE["Carreras: reembolso con commit intermedio,<br/>promo sin bloqueo, spend_fifo sin lock"]
    PAY --> NIDEM["Stripe y RevenueCat sin idempotencia"]
    ADM["Rutas con X-Admin-Key"] --> KEY["Una clave filtrada = edición de contenido"]
    BK["Backups"] --> UNV["Programación y restauración no verificadas"]
    UI["Cambios visuales"] --> BASE["Baselines no reproducibles en contenedor"]
```

## 1. Riesgos de plataforma y proceso

| ID | Riesgo | Sev. | Evidencia | Estado | Acción |
|---|---|---|---|---|---|
| P-1 | **El CI de GitHub no verifica nada**: los 25 runs más recientes (1790–1819, push a `master`, PR, cron) acabaron en `failure` en 3–32 s | Alta | `list_workflow_runs` 2026-11-02 | **Verificado** (resultado); causa no verificada | Dueño: revisar facturación/runners (H.13); mientras, tratar la puerta local como la única |
| P-2 | `ENVIRONMENT=production` sin fijar (declaración del dueño) | Alta si cierta | S-7 | **No verificado** en Railway | Dueño fija la variable; luego comprobar `GET` de solo lectura y `test` provider |
| P-3 | Despliegue automático desde `master` con migración en el arranque; pre-deploy no declarado en `railway.toml` | Media | `start.sh`, `RUNBOOK.md:86-93` | **Parcialmente verificado** | Configurar pre-deploy (`BOOT_TASKS_IN_PREDEPLOY=1`) o aceptar el riesgo |
| P-4 | Backups: sin programación ni evidencia de los de Railway; un solo ensayo de restauración (2026-09-26) | Alta | `db_backup.sh`, `restore_log.md` | **No verificado** | Dueño: verificar copias del proveedor y hacer un ensayo |
| P-5 | Líneas base visuales no reproducibles fuera del entorno de referencia: #407, #410, `hoy-estado` cambian capturas | Media | PR #410 cuerpo | **Verificado** | Regenerar en el entorno de referencia antes de fusionar |
| P-6 | Dependencias: 9 avisos ignorados en `pip-audit`; auditoría no ejecutada | Media | `ci.yml:45-55` | **No verificado** | Ejecutar `pip-audit` y `npm audit` |
| P-7 | Ninguna de las 8 ramas de esta sesión pasó el verificador adversario §7 ni el nivel 2 completo | Media | PR #407–#410 | **Verificado** | Pasar §7 antes de fusionar |
| P-8 | Un único punto humano (dueño) para fusionar, desplegar, rotar claves y decidir | Media | ADR-45 | **Verificado** (diseño) | Documentado; no es defecto |

## 2. Riesgos de seguridad (resumen)

| ID | Riesgo | Sev. | Estado |
|---|---|---|---|
| S-1 | `X-Admin-Key` en claro aceptada en producción en 10 rutas | Media-alta | Corregido en rama `admin-hmac`, **no integrado** |
| S-6 | Bloqueo por (email, IP); límite por proceso | Media | Abierto |
| S-3 | Refresh no rotado/revocado | Media-baja | Abierto |
| S-5 | TOTP reutilizable en su ventana | Baja-media | Abierto |
| S-4 | Activar 2FA no invalida sesiones previas | Baja | Abierto |
| S-2 | `/metrics` público | Baja | Abierto |
| S-8 | Correos en logs | Baja-media | Abierto |
| S-10 | Sal antifraude por defecto; huella enviada por el cliente | Baja | Abierto |
| — | Rotación de la clave de Groq (H.12) | Alta si no se hizo | **No verificado** |

## 3. Riesgos de pagos y dinero (Verificado por lectura del agente de pagos; **ninguno reproducido**)

| ID | Riesgo | Sev. | Ref. |
|---|---|---|---|
| Pg-1 | Reembolso de suscripción con commit intermedio: si falla tras el commit del evento, el reintento de Paddle lo descarta y el plan no se retira | Media | `webhooks.py:139-146,255-266` |
| Pg-2 | Orden de `subscription.*` no atómico (lectura de máximo y alta sin bloqueo) | Baja-media | `webhooks.py:136-148` |
| Pg-3 | Saldo sobrestimado tras extender el lote de bienvenida | Baja | `economy.py:228,451-468,107-108` |
| Pg-4 | Promo `max_uses` sin bloqueo; unicidad sin captura | Media | `economy.py:858-895` |
| Pg-5 | Unicidad sin savepoint en `grant_credits`/`register_referral` | Baja | `economy.py:78-97,364-376` |
| Pg-6 | Pagos de instructor duplicables por periodo (sin único) — solo con marketplace encendido | Media (latente) | `instructor_service.py:183-198` |
| Pg-7 | `spend_fifo` sin bloqueo propio | Media | `economy.py:175-210` |
| Pg-8 | Stripe sin deduplicación ni orden; RevenueCat sin `REFUND` y devuelve `True` ante evento desconocido | Media (raíles sin uso) | `billing.py:113-145`, `revenuecat_service.py:37-46,156` |
| Pg-9 | Acceso decidido por caducidad (`subscription_expires_at`): con Stripe, caducidad `NULL` mantiene acceso | Baja-media | `entitlements.py:74-83` |
| Pg-10 | Creador sin camino de compra vivo | Informativo | `paddle_billing.py:129-141` |
| Pg-11 | Reembolso de certificación borra la fila (corregido en #409, no integrado) | Media | `certification.py:285-308` |
| Pg-12 | `price_usd` en `Float` (corregido en #408, no integrado) | Media | `models/exam.py` |

## 4. Riesgos de datos y modelo

D-1 deriva modelo/BD (tablas de pago sin migración; `CASCADE` real que el modelo no declara); D-6 y D-7 datetimes naive; D-9 restauración con `|| true`; ver [`WHETZY_DATABASE_AND_MIGRATIONS.md`](WHETZY_DATABASE_AND_MIGRATIONS.md#5-hallazgos-de-base-de-datos).

## 5. Riesgos de producto y contenido

| ID | Riesgo | Estado |
|---|---|---|
| C-1 | **Piloto de lecciones largas no superado (6/10)**; plan de contenido de 20.170 líneas no está en el repo; decisión del dueño pendiente (parar, Plan A o segunda ronda); la sesión que lo generaba se archivó el 2026-11-02 y la copia fiable del plan es el adjunto que recibió el dueño | Parcialmente verificado |
| C-2 | Simulacros y test-out accesibles sin comprobación de plan (ver Motor académico) | Verificado por el agente; confirmar intención |
| C-3 | Web push sin manejador en el service worker; recordatorios dependen de llamador externo desconocido | Verificado (SW) / No verificado (llamador) |
| C-4 | Tiendas bloqueadas por cuentas de desarrollador, keystore y SDK de Android (H.2, H.3, H.5, H.14) | Verificado en el ledger |
| C-5 | `jobs` sin productores; handlers `NotImplementedError` | Verificado |
| C-6 | Revisión pendiente: dos «cambios de comportamiento» y «30 merges sin base» mencionados por la sesión «Código visual de tarjeta» no están identificados en ningún fichero | No verificado |

## 6. Cosas que **no** sé (para no darlas por buenas)

Valores de variables de Railway/Cloudflare; si hay `REDIS_URL`; si hay copias de seguridad; qué tráfico llama a `X-Admin-Key`; si hay un cron externo para push; si Paddle está en sandbox o producción (la variable es `PADDLE_ENVIRONMENT`); si la clave de Groq se rotó; cuántos usuarios reales existen.

## 7. Bloqueos abiertos (actualización v2)

Qué impide avanzar y quién lo desbloquea. Lista ampliada en [`WHETZY_EXECUTIVE_DIAGNOSIS.md`](WHETZY_EXECUTIVE_DIAGNOSIS.md) §4.

| Bloqueo | Quién | Dimensiones afectadas |
|---|---|---|
| `ENVIRONMENT` sin fijar (declaración del dueño; valor real no verificado) | Dueño | 46, 50, 90 |
| Llamadores de `X-Admin-Key` sin identificar | Dueño | 47, 129 |
| Causa del fallo del CI remoto | Dueño | 85, 98 |
| Fuente de precios de LLM | Dueño | 76, 133 |
| Acceso de lectura a Railway/Cloudflare (variables, backups) | Dueño | 38, 39, 82, 90 |
| Cohorte beta (H.10) | Dueño/mercado | 137, 138, 140 |
| Piloto B2B (H.39) | Dueño/mercado | 159 |
| Decisión del Plan C de contenido | Dueño | 66, 67, 69 |
| Cuentas y firmas de tienda (H.2, H.3, H.5, H.14) | Dueño | 84, 105–108, 110 |

## 8. Riesgos de método (propios del análisis)

| ID | Riesgo | Mitigación documental |
|---|---|---|
| M-1 | De 120 dimensiones originales, 113 no tienen verificación registrada y 119 no tienen observación en producción; el resto del cuadro puede dar una impresión de solidez que no se ha comprobado | El cuadro v2 muestra `unknown` por capa; no hay media global |
| M-2 | Los porcentajes históricos podrían citarse como hechos | Rotulados como opinión; la media de 68 % queda retirada |
| M-3 | La existencia de tests puede confundirse con verificación | Regla del método: tests sin ejecución registrada no cuentan |
| M-4 | Doble recuento de dimensiones transversales (124, 158) | 124 derivada, 158 solo amplía #42 |
| M-5 | Informes de agentes Haiku usados como base de la lectura de subsistemas; contrastados solo por muestreo | Cada documento declara su sección *No verificado* |


---

## Actualización de riesgos — rescate #408/#409 en #489 (2026-11-29)

Los registros Pg-11 y Pg-12 describían correctamente el estado histórico de master. En la rama #489:
- Pg-11: se conserva la compra reembolsada con `revoked_at`; se retira el derecho activo, se permite recomprar mediante índice único parcial y se protege el replay de la misma transaction ID.
- Pg-12: el importe histórico se representa con `Numeric(10,2)`/`Decimal`; la migración se niega a convertir datos históricos cuyo importe cambie al redondearse; el índice parcial de lotes se crea con `CREATE INDEX CONCURRENTLY`.

**Estado de riesgo:** remediación implementada en la rama, todavía no validada para release. Falta ejecutar la cadena Alembic en PostgreSQL desechable y revisar una sola cabeza, datos históricos, upgrade/downgrade/re-upgrade, idempotencia bajo concurrencia y reembolso/reentrega en sandbox. Master sigue conservando el comportamiento histórico hasta que se apruebe y fusione #489.


---

## Rescate #488 en #489 — riesgos aún abiertos (2026-11-29)

- **Rate limit distribuido:** el código de #489 ahora usa PostgreSQL en staging/production y fail-closed 503 si el store falla; HMAC del bucket evita guardar IP en claro. Estado: implementado en la rama, NOT TESTED. Riesgo abierto hasta ejecutar concurrencia multi-worker, outage/recovery y ventana/limpieza en PostgreSQL.
- **Background lifecycle:** #489 retiene y cancela las siete tareas de startup antes del drain/close DB; tests preparados para cancelación y excepción. Estado: implementado en la rama, NOT TESTED. Falta validar que todos los loops atienden cancelación y que el shutdown no se bloquea.
- **Estado de master:** conserva el rate limiter histórico (Redis/memoria por proceso) y asyncio.create_task sin retención/espera explícita; la remediación solo existe en la rama #489 hasta su aceptación/fusión futura.


## Riesgos transversales del catálogo de capacidades — 2026-11-29

Estos riesgos se registran para auditoría; no implican que exista ya una vulnerabilidad o que todas las capacidades estén implementadas.

- **Cognitive Digital Twin:** inferencias inciertas presentadas como hechos, perfilado excesivo, retención indefinida o imposibilidad de corregir/exportar/borrar.
- **Curriculum Intelligence:** fuentes sin licencia, versiones obsoletas, contenido incorrecto o publicación automática sin revisión.
- **Professional Simulator / Scenario Engine:** escape del sandbox, acceso de red/secretos, consumo abusivo de recursos o grading no reproducible.
- **Competency Passport:** credenciales sin rúbrica, emisión fraudulenta, falta de revocación o divulgación excesiva.
- **Learning Science:** métricas no calibradas, sesgo de selección, falsos claims causales y promoción prematura de modelos.
- **Community:** acoso, spam, colusión, moderación insuficiente y filtración de datos personales.
- **Career Intelligence:** recomendaciones engañosas, sesgo geográfico o claims de empleabilidad no sustentados.
- **AI Governance:** drift, proveedor/modelo no trazable, coste descontrolado y ausencia de rollback.
- **Interoperability:** semántica incorrecta, incompatibilidad de versiones y exposición de datos por integraciones.
- **Unit Economics:** ingresos brutos confundidos con netos, costes de IA/soporte omitidos y decisiones basadas en métricas incompletas.
- **Reliability:** backups no restaurables, objetivos RPO/RTO inexistentes y migraciones sin rollback.
- **Anti-Abuse:** falsos positivos, sanciones automáticas injustas y controles basados en fingerprinting invasivo.
- **Accessibility:** conformidad declarada solo por tests automáticos o componentes inaccesibles en journeys reales.
- **Product Intelligence:** captura de texto/código sensible, retención excesiva y optimización de engagement a costa del aprendizaje.

La severidad, probabilidad, controles existentes y owner deben determinarse en la auditoría técnica de cada dominio. No elevar ni cerrar riesgos sin evidencia.


## Revalidación de riesgos y orden del Founder — corte 2026-11-29

Los hallazgos heredados de este registro siguen conservados como historia. El corte actual usa TECHNICAL_DEBT_REGISTER_2026-11-29.md para diferenciar lo confirmado de lo que necesita revalidación. No trasladar automáticamente el severity/state antiguo al SHA actual.

Confirmado/reconciliado en la rama:
- PR #489 sigue siendo la PR de integración abierta; se trabaja en rama y no se fusiona ni despliega.
- GitHub Actions ha producido runs en commits anteriores con cuatro jobs sin steps; el YAML declara ubuntu-latest y pasos reales. La causa raíz externa (servicio, cuota, facturación, permisos o política) no se ha demostrado.
- La rama contiene una secuencia fuente de 91 migraciones, que espera terminar en 20261130_admin_action_log_context. No se han ejecutado Alembic heads, upgrade, downgrade ni re-upgrade en PostgreSQL.
- El registro admin/export/purge y su migración tienen código y tests escritos; el evento mínimo requiere decisión de retención y los intentos fallidos no tienen registro independiente completo.
- El cliente API acota requests (30/45/60 s), cubre lectura del body y distingue outcome unknown; Quiz no encola un timeout como offline. Tests escritos, sin ejecución acreditada.
- La paginación del inventario de branches devolvió 373 nombres. No se han borrado ramas. Los hotfix Alembic históricos no justifican integración duplicada, pues su corrección relevante está ya en master.

No verificado:
- Tests de backend/frontend/Android/E2E en el HEAD vigente; CI de ese SHA debe consultarse de nuevo.
- Migraciones runtime SQLite/PostgreSQL, restore/rollback, pagos sandbox/concurrencia, WCAG manual, SLO performance, cohort beta y estado desplegado.
- Las filas de riesgo de seguridad/pagos/infraestructura fechadas 2026-11-02 o antes requieren retest sobre el candidate SHA; no son hallazgos automáticamente vigentes.

Norma: usar FINAL_EXECUTION_PROTOCOL.md y clasificar cada hallazgo; la ausencia de logs o steps no demuestra PASS ni defecto funcional.

### Background queue: reconciliación de handlers legacy — 2026-11-29

La cola `jobs` no tiene un productor interno en el código inspeccionado. Los tipos legacy `send_email`, `export_csv` y `dkt_retrain` se han retirado del registry ejecutable en PR #489:
- email sigue usando `app.services.email` directamente;
- exportación CSV no tiene contrato de payload, productor ni política de almacenamiento autorizada;
- DKT retraining continúa fuera del worker online.

Las filas antiguas de esos tipos fallan terminalmente con código `job_type_disabled`; los tipos desconocidos fallan con `unknown_job_type`. No hay falso `done`, no-op ni retry automático. Tests de estado terminal añadidos en `backend/tests/test_background.py`, sin ejecutar.

La resiliencia total sigue abierta: las filas `running` no tienen lease/recuperación después de crash del proceso, y faltan timeout por tipo, retry persistente y dead-letter formal. No reencolar automáticamente filas cuyo side effect pueda haberse completado antes de que el worker escribiera el estado. Consultar `DEBT-OPS-01`.
