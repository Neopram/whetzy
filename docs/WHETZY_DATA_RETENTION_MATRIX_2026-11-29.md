# Whetzy — matriz técnica de retención, exportación y borrado

> Corte: 2026-11-29. Estado: inventario técnico parcial; **no es una política legal ni fija plazos legales**. Los plazos no demostrados se marcan como desconocidos. Requiere aprobación del Owner y revisión jurídica antes de convertirse en compromiso público.

## 1. Método y distinciones

Fuentes inspeccionadas: `backend/app/services/data_export.py`, `account_deletion.py`, `account_lifecycle.py`, `api/v1/endpoints/privacy.py`, modelos de usuario, sesión, auth, analítica, auditoría, LLM y newsletter, y pruebas de borrado.

- **Exportar** no equivale a borrar.
- **Borrar** elimina filas o datos.
- **Desvincular** elimina una FK pero puede dejar datos indirectamente identificables.
- **Anonimizar** exige que la reidentificación no sea razonablemente posible; sustituir email/username no lo demuestra.
- La gracia de 30 días y el intervalo del worker de seis horas son comportamiento operativo, no periodos generales de retención ni plazos legales.

## 2. Matriz técnica

| Categoría / fuente | Finalidad observada | Exportación | Purga observada | Retención demostrada | Brecha |
|---|---|---|---|---|---|
| Perfil `users` | Cuenta y preferencias | Sí, excluye secretos | Anonimiza campos y reinicia atributos; conserva fila e ID | 30 días de gracia; sin TTL de la fila residual | No llamar anónimo al ID sin análisis de correlación |
| Respuestas y sesiones | Aprendizaje y motor adaptativo; incluye snapshots de entrega, replay API y transición BKT/Elo/FSRS | Sí, columnas ORM exportadas | Elimina `responses` y `study_sessions` (incluidos JSON snapshots) | Gracia de 30 días; no se observa TTL posterior | Backups, réplicas y derivados no verificados; response_time_ms es client-reported |
| Estados, lecciones, certificados y progreso | Personalización y avance | Tablas con FK directo clasificadas | Elimina tablas de `_OWNED_TABLES` | Sin TTL individual demostrado | Comprobar tablas indirectas, cachés y artefactos |
| Tutor / IA (`tutor_usage`, `llm_calls`) | Cuotas, coste y observabilidad | `tutor_usage` sí; `llm_calls` no tiene user_id | Elimina `tutor_usage`; no se borra `llm_calls` por usuario | Sin TTL demostrado | Metadatos de proveedor/modelo/tiempo y logs externos requieren política |
| Analítica (`analytics_events`) | Uso de producto | Sí | Pone `user_id=NULL` | Sin TTL demostrado | Revisar JSON `properties` por identificadores indirectos |
| Auditoría (`audit_log`, `admin_action_log`) | Seguridad y responsabilidad | Exporta acciones donde la persona es actor o afectado; oculta IDs, IP, request_id y payload JSON; en filas actor-side también oculta el texto libre reason | audit_log se desvincula; al purgar una cuenta, admin_action_log elimina ambos vínculos de identidad y limpia reason/data/IP/request_id, conservando action/result/created_at | IP y request_id del admin log: 90 días; TTL del evento restante pendiente de decisión | El evento conservado puede seguir siendo dato personal contextual; definir plazo, acceso y base jurídica con asesoría |
| Failed admin requests (`admin_action_failures`) | Evidencia operacional mínima de excepciones y HTTP 5xx en rutas `/admin/*`: request_id, método, plantilla de ruta, status y clase de excepción | No; tabla sin FK a users y no incluida en exportación por usuario | Se elimina automáticamente por `purge_security_logs` tras 90 días | 90 días en el código | No cubre rechazos 4xx ni cada fallo de proveedor; request_id puede correlacionarse indirectamente durante la ventana y exige control de acceso |
| Auth y seguridad | Sesión, MFA, recuperación, antifraude | Tablas directas salvo exclusiones; secretos filtrados | Elimina sesiones, tokens, MFA, fingerprints y login attempts por email | Sin TTL general demostrado | Definir expiración de tokens, intentos, fingerprints y logs de proxy |
| Antifraude (`fraud_review_queue`) | Prevención de fraude | Excluida explícitamente | Se conserva | Sin plazo demostrado | Justificación por caso, acceso restringido, revisión y plazo pendientes |
| Economía y pagos | Contabilidad, suscripción y reconciliación | Tablas clasificadas se exportan | Varias tablas se conservan; se limpian IDs de proveedor en `users`, no necesariamente filas relacionadas | No fijada en el código inspeccionado | Asesoría debe determinar obligaciones por jurisdicción; claves persistentes pueden correlacionar |
| Eventos billing (`billing_provider_events`) | Deduplicación/orden Stripe y RevenueCat; conflictos manual_review de Paddle/Stripe/RevenueCat; Paddle usa PaddleEvent para la deduplicación normal | Sí, como metadatos de suscripción con FK interna omitida | Borra la fila al purgar la cuenta después de la gracia GDPR | Sin TTL independiente para cuentas activas | Aprobar plazo legal/acceso; ledger no sustituye contabilidad ni conciliación externa |
| Duelos, referrals y moderación | Funciones compartidas e integridad | Reglas filtran campos de terceros | Algunos registros se conservan por participación de terceros | Sin plazo demostrado | Revisar texto libre, IDs de participantes y reidentificación |
| Newsletter (`newsletter_subscribers`) | Doble opt-in y comunicaciones | Sí, por email | Se elimina por coincidencia de email sin distinción de mayúsculas/minúsculas durante la purga | Sin TTL de fila; el docstring menciona token de baja de 400 días, no TTL de suscripción | Confirmar si una suscripción independiente con el mismo email debe sobrevivir a la purga de una cuenta |
| Solicitudes RGPD (`gdpr_requests`) | Evidencia de solicitudes | Sí | Se conserva con `user_id` no nulo apuntando a la fila users seudonimizada | Sin plazo demostrado | La relación estable impide afirmar que el registro no sea correlacionable; decidir retención, minimización y pseudonimización de la FK |
| OpenTelemetry, stdout y logs | Diagnóstico y operación | Sin exportación específica observada | Sin purga por usuario demostrada | Depende de exporter/plataforma; no verificado | Inventariar OTLP/console/Railway/Cloudflare, acceso, región y TTL |
| Proveedores (Paddle, Stripe, Resend, Groq, hosting) | Pagos, correo, IA e infraestructura | No hay exportación consolidada demostrada | No hay propagación de borrado demostrada en todos | Depende de contratos/configuración no inspeccionados | Inventario de procesadores, DPA, subprocesadores, datos enviados y borrado |
| Backups, snapshots, réplicas y archivos derivados | Recuperación y continuidad | No incluidos en exportación de aplicación | No se demuestra borrado selectivo | Runbook existe; TTL real no verificado | Expiración, tombstones y reaplicación de borrados tras restore pendientes |

## 3. Hallazgos críticos

1. **Newsletter — corrección incorporada en esta rama.** `NewsletterSubscriber` no tiene FK a `users`; exportación la localiza por email. `_purge_user()` ahora elimina por coincidencia case-insensitive la suscripción que corresponda al email de la cuenta. Se añadió una aserción de regresión con email en mayúsculas. Es un cambio reversible por re-suscripción, pero debe validarse en CI y revisarse si una suscripción independiente con el mismo email debía sobrevivir.
2. **Identificadores persistentes.** Una fila `users` con email sintético conserva su ID. Filas económicas, antifraude, solicitudes o duelos que retienen ese ID pueden ser correlacionables; eso es seudonimización potencial, no anonimización demostrada.
3. **Auditoría administrativa — minimización ampliada en esta rama.** La purga conserva el evento mínimo (action, result, created_at), pero pone actor_id y target_user_id a NULL y limpia reason, data, IP y request_id cuando el actor o el afectado es la cuenta purgada. La exportación filtra por ambos roles, excluye IDs/IP/correlation IDs/payload JSON de terceros y no exporta notas actor-side. La nueva migración añade resultado y correlación; IP y request_id se limpian a los 90 días. Tests unitarios/integración escritos, pendientes de ejecución. La fila mínima retenida sigue requiriendo decisión documentada de plazo y acceso.
4. **Terceros y copias.** El worker de base de datos no prueba borrado en proveedores, logs, colas, backups ni copias descargadas.
5. **No inventar TTLs.** Fuera de la gracia de 30 días, el intervalo de seis horas y la expiración de 400 días del token de baja descrita en docstring, no hay evidencia suficiente para fijar plazos.

## 4. Registro de decisiones

| ID | Decisión requerida | Estado |
|---|---|---|
| RET-01 | Eliminar `newsletter_subscribers` por email al purgar cuenta | IMPLEMENTADO EN RAMA; TEST PENDIENTE |
| RET-02 | Mapear tablas conservadas a finalidad, base jurídica, acceso y plazo aprobado | PENDIENTE |
| RET-03 | Evaluar anonimización frente a seudonimización y claves correlacionables | PENDIENTE |
| RET-04 | Definir TTL y minimización de logs, analítica, auditoría y antifraude | PENDIENTE |
| RET-05 | Inventariar procesadores/subprocesadores y procedimientos de exportación/borrado | PENDIENTE |
| RET-06 | Definir ciclo de vida de backups, réplicas, snapshots y tombstones post-restore | PENDIENTE |
| RET-07 | Añadir pruebas para fuentes sin FK directa y datos retenidos | PENDIENTE |
| RET-08 | Aprobar matriz y textos públicos con asesoría legal | PENDIENTE |
| RET-09 | Minimizar y desvincular eventos de admin_action_log durante purga y exportar ambos roles sin datos de terceros | IMPLEMENTACIÓN Y TESTS ESCRITOS EN RAMA; EJECUCIÓN PENDIENTE |
| RET-10 | Fijar plazo, acceso y base jurídica del ledger mínimo `billing_provider_events`; comprobar borrado al purgar cuenta | PURGA Y TEST ESCRITOS EN RAMA; TTL PARA CUENTAS ACTIVAS PENDIENTE DE OWNER/REVISIÓN LEGAL |

## 5. Criterio de cierre

No cerrar hasta que cada categoría tenga finalidad, base jurídica revisada, plazo aprobado o justificación; cada fuente tenga responsable, exportación, borrado y evidencia; las fuentes sin FK directa estén testeadas; purga/exportación se verifiquen en PostgreSQL y con proveedores simulados; restore reaplique borrados pendientes; y los textos públicos describan las retenciones reales.

**Límite:** auditoría estática, no opinión legal ni prueba de ejecución. Los tests no se han ejecutado en esta oleada; Actions sigue fallando antes de asignar runner.


## 6. Replay histórico IRT de placement

El CAT reconstruye el estado desde respuestas, pero consulta los parámetros actuales del banco. Aunque cada `Response` tiene `question_version`, no guarda el snapshot efectivo de dificultad, discriminación y guessing ni la versión/configuración del motor y del prior. Una modificación posterior de la pregunta puede cambiar la estimación que se reconstruye. JMLE sigue siendo offline y sin pipeline demostrado de promoción. Véase WCE §33; el replay exacto queda pendiente de contrato y snapshots.


### Actualización 2026-11-30 — snapshots adaptativos

`Response.engine_transition_snapshot` es dato de aprendizaje asociado a la respuesta: exportación incluida por el serializador ORM y purga mediante borrado de `responses`. Se añadieron assertions a las pruebas de exportación y purga. No se asigna un TTL nuevo ni se inventa una retención distinta; se mantiene la política de la fila Response y las limitaciones de backups/replicas ya descritas.


### Actualización 2026-11-29 — telemetría de asistencia pedagógica

`learning_assistance_events` registra únicamente entregas de tutor confirmadas por el servidor (y reserva tipos `hint`/`solution` para futuras superficies). Se exporta bajo `tables.learning_assistance_events` y se elimina en la purga de cuenta; eventos vinculados a una sesión también desaparecen al borrar la sesión. La migración se niega a hacer downgrade si existen eventos o sesiones con `assistance_audit_version`. No se ha definido TTL independiente: hereda la gracia de cuenta y el ciclo de vida de las tablas de aprendizaje; backups, réplicas y copias siguen sin verificación. Sesiones legacy no reciben cobertura retroactiva.


### Actualización 2026-11-29 — ledger de eventos de proveedores de billing

La tabla `billing_provider_events` es un ledger operacional mínimo para eventos Stripe/RevenueCat y conflictos manual_review de cualquier rail; Paddle conserva su deduplicación normal en `PaddleEvent`: guarda proveedor, ID/event_type, user_id, ID de transacción/suscripción, timestamp, estado y processed_at; no guarda el body del webhook. La purga de cuenta elimina las filas del usuario después de la gracia GDPR de 30 días. Las cuentas activas no tienen TTL individual configurado todavía; el Owner debe aprobarlo (RET-10), con revisión jurídica de base/retención y control de acceso. La migración no se ha ejecutado en PostgreSQL y el test de purga no se ha ejecutado.

 
### Actualización 2026-11-29 — exportación del ledger y conflictos de rails

billing_provider_events se clasifica como dato exportable bajo tables.billing_provider_events; la exportación incluye proveedor, ID/event_type, referencia de suscripción/transacción, timestamp y estado, pero omite la FK interna user_id. La purga elimina filas asociadas al usuario. Cuando el evento puede implicar un cargo en un rail distinto del vigente, queda marcado manual_review y aparece en una bandeja Owner protegida por 2FA; la acción reviewed queda en admin_action_log, pero solo significa inspección humana. No hay alerta duradera, SLA ni reconciliación externa verificada (DEBT-PAY-04). El registro no es contabilidad de pagos ni evidencia de que se haya resuelto el cargo.


### Nota H.29 — estado de rails (2026-11-29)

Stripe está deshabilitado por defecto mediante STRIPE_LEGACY_BILLING_ENABLED=false. La presencia de secretos no activa checkout ni webhook; ambas rutas responden 410 salvo reautorización explícita del titular. El rail web vigente es Paddle (MoR); RevenueCat continúa inactivo hasta la publicación de apps.


### Addendum — fallos de solicitudes administrativas — 2026-11-30

`admin_action_failures` conserva únicamente request_id validado, método, route template, status_code, error_type y created_at, sin actor/target, IP, body, query, headers ni mensaje de excepción. No tiene FK a users, no se incluye en exportación por usuario y se elimina por `purge_security_logs` después de 90 días. La auditoría registra excepciones y HTTP 5xx bajo `/admin/*`, no rechazos 4xx ni todos los fallos externos. Que una fila carezca de FK no demuestra anonimización: request_id sigue siendo correlación indirecta dentro de su ventana de retención.
