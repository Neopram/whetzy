> **ANÁLISIS incorporado al inventario v2 ([`WHETZY_SCORECARD.md`](WHETZY_SCORECARD.md)); sigue siendo solo documentación, sin ADR ni implementación.** Generado el 2026-11-02 sobre `origin/master` = `7b145b8f`. Las dimensiones 121–160 son **propuestas** hasta que el dueño apruebe este análisis. La numeración y el historial de las 120 originales (`WHETZY_SCORECARD.md`) **no se tocan**. Diseño del sistema de seguimiento: [`WHETZY_ASSURANCE_FRAMEWORK.md`](WHETZY_ASSURANCE_FRAMEWORK.md). No se modificó código, infraestructura, producción, precios, permisos ni migraciones.

> **Estado actualizado 2026-11-30:** el Owner aprobó por ADR-101 la incorporación al roadmap de las nueve dimensiones NEW_PROPOSED (122, 124, 126, 127, 133, 144, 148, 151 y 153). La aprobación es de alcance y criterios; no implica implementación, verificación ni puntuación. La nota histórica «sin ADR» del análisis original ya no describe la decisión vigente.

# WHETZY — Dimensiones 121–160: contraste con las 120 y criterios de aceptación

## 1. Resultado del contraste (resumen)

Se contrastó cada una de las 40 propuestas con las 120 existentes (números de `WHETZY_SCORECARD.md`). Disposiciones:

| Disposición | Significado | Cantidad | IDs |
|---|---|---|---|
| `NEW_PROPOSED` | Capacidad no cubierta por ninguna de las 120; se propone como fila nueva | **9** | 122, 124, 126, 127, 133, 144, 148, 151, 153 |
| `COVERED_EXTENDS(#n)` | Ya cubierta; **no** se crea fila, se amplían los criterios de aceptación de la existente | **23** | 121, 123, 125, 128, 129, 132, 135, 136, 138, 139, 141, 142, 143, 145, 146, 147, 149, 150, 152, 154, 155, 158, 160 |
| `MERGED_INTO(#n)` | Mismo dato o misma herramienta que otra propuesta; se fusiona | **2** | 134 → 133, 157 → 156 |
| `NOT_APPLICABLE_YET` | No aplica a la fase actual; con disparador de revisión | **6** | 130, 131, 137, 140, 156, 159 |

**Efecto neto:** las evaluables pasan de 120 a **129** (120 + 9). Los IDs 121–160 se **reservan todos** para trazabilidad, pero solo 9 añaden filas; decir «160 dimensiones» sería inflar el inventario (regla 3 y 4 del encargo). Tampoco hay media global (regla del propio encargo): el estado se determina por criterios y evidencias.

> Esta clasificación es **mi análisis de lectura**, no una verificación en producción. Lo que dice «existe» se apoya en lo ya documentado en el conjunto `WHETZY_*.md`; si una afirmación no estaba verificada allí, aquí tampoco lo está.

## 2. Tabla de contraste completa

Leyenda de dependencias: «dep» = no puede evaluarse bien sin la otra; «solapa» = comparte evidencia o criterio.

### M. Fiabilidad y resiliencia operativa

| ID | Dimensión | Disposición | Contraste con las 120 (por qué) | Dependencias |
|---|---|---|---|---|
| 121 | Health checks | `COVERED_EXTENDS(87)` | #87 Observabilidad y #82 Railway ya incluyen `healthcheckPath=/health`; `main.py` define `/health/live` y `/health/ready` (este último consulta la BD). Falta el criterio de **degradación** (no solo caída) | dep 87 |
| 122 | Gestión de incidentes | `NEW_PROPOSED` | Ninguna fila mide registrar/clasificar/resolver incidentes. #88 Alertas es la detección, no la gestión | dep 88; alimenta 126–130 |
| 123 | Recuperación automática | `COVERED_EXTENDS(30)` | #30 Bucles de fondo ya cubre reintentos del `job_worker`; Paddle reintenta si el webhook responde 500 (cubierto en #51) | solapa 51; dep 124 |
| 124 | Idempotencia transversal | `NEW_PROPOSED` | Propiedad transversal que hoy se reparte entre #51 (Paddle sí), #52/#53 (RevenueCat y Stripe no), #54 y #58 (carreras Pg-1…Pg-8). **Regla anti-doble-recuento:** su estado se deriva de los criterios de esas filas, no se puntúa aparte | dep 51–58, 30 |
| 125 | Degradación controlada | `COVERED_EXTENDS(75)` | #75 Proveedor y respaldo ya documenta la cadena primario → respaldo → `NullProvider`; el correo cae a log. Se amplía el criterio a otros proveedores | solapa 115 |

### N. Automatización y autonomía empresarial

| ID | Dimensión | Disposición | Contraste | Dependencias |
|---|---|---|---|---|
| 126 | Inventario de procesos | `NEW_PROPOSED` | #30 mide el código de los bucles, no que cada proceso tenga propietario y documentación; `WHETZY_AUTOMATIONS_AND_JOBS.md` es evidencia secundaria | dep 30, 94 |
| 127 | Automatización de operaciones | `NEW_PROPOSED` | Distinta de #86 (puerta local) y #85 (CI). **Bloqueada**: sin historial de operaciones no hay con qué medir | dep 126, 122 |
| 128 | Escalado de excepciones | `COVERED_EXTENDS(88)` | Es la parte de enrutado de #88 Alertas (hoy `N`) | dep 88, 122 |
| 129 | Aprobaciones y permisos | `COVERED_EXTENDS(42)` | #42 Autorización + owner con 2FA, `admin_action_log` (14 de 17 mutaciones) y ADR-45/95 (sin escritura en producción) ya cubren «acciones sensibles requieren autorización» | solapa 47 |
| 130 | Recuperación sin propietario | `NOT_APPLICABLE_YET` | Whetzy tiene un solo operador. Ver §4 | dep 126, 38, 39 |

### O. Observabilidad y control económico

| ID | Dimensión | Disposición | Contraste | Dependencias |
|---|---|---|---|---|
| 131 | Trazabilidad distribuida | `NOT_APPLICABLE_YET` | Monolito de un servicio; una traza distribuida añade poco hoy. La correlación por id de petición cae bajo #27/#87. Ver §4 | dep 87 |
| 132 | Métricas de negocio fiables | `COVERED_EXTENDS(111)` | #111–#113 (analítica) y el hallazgo R-5 (tres sitios, filtros distintos). Criterio: conciliar con Paddle | dep 51, 111 |
| 133 | Coste por usuario y por funcionalidad | `NEW_PROPOSED` | #76 mide la fuente de precios de LLM (vacía), no la **atribución** del coste. **Bloqueada** por ADR-95 #3 (precios verificables del dueño) y #8 (`llm_calls` sin `user_id`: el coste por persona sale de `tutor_usage`) | dep 76, 73; bloquea 135 |
| 134 | Coste por funcionalidad | `MERGED_INTO(133)` | Misma tabla de atribución, otro corte | — |
| 135 | Presupuestos y límites | `COVERED_EXTENDS(78)` | #72 Cuotas y #78 Presupuesto diario (2000 llamadas por proceso) ya existen; falta detección de desviación | dep 133 |

### P. Calidad académica y validez de evaluación

| ID | Dimensión | Disposición | Contraste | Dependencias |
|---|---|---|---|---|
| 136 | Validez de contenido | `COVERED_EXTENDS(69)` | #69 QA de contenido y `catalog_coverage.py` (cobertura de objetivos por proxy) | dep 66 |
| 137 | Fiabilidad de evaluación | `NOT_APPLICABLE_YET` | Requiere respuestas reales de una cohorte. Ver §4 | dep 138, H.10 |
| 138 | Calibración de dificultad | `COVERED_EXTENDS(63)` | #63 Elo, `ml/irt_calibration.py` y `/admin/academic/calibration` existen; el criterio «respaldada por datos» exige cohorte | dep H.10 |
| 139 | Detección de preguntas defectuosas | `COVERED_EXTENDS(69)` | Tabla `question_reports` y bandeja de administración ya existen | solapa 104 |
| 140 | Validación externa | `NOT_APPLICABLE_YET` | Requiere resultados reales de examen. Ver §4 | dep 137 |

### Q. IA responsable y calidad del tutor

| ID | Dimensión | Disposición | Contraste | Dependencias |
|---|---|---|---|---|
| 141 | Evaluación sistemática del tutor | `COVERED_EXTENDS(80)` | **Duplicado exacto** de #80 «Evaluación de calidad del tutor» (hoy `N`). Se amplían sus criterios | dep 71 |
| 142 | Detección de alucinaciones | `COVERED_EXTENDS(80)` | Es un método de #80; `grounded` ya existe como señal parcial | dep 143 |
| 143 | Evaluación de RAG | `COVERED_EXTENDS(74)` | Es la medición de #74 RAG | — |
| 144 | Seguridad frente a prompt injection | `NEW_PROPOSED` | #77 Moderación no la cubre. Hoy el tutor no tiene herramientas (solo devuelve texto), lo que acota el riesgo a fuga/manipulación de salida; el historial se sanea (`_sanitize_history`) | dep 71, 77 |
| 145 | Versionado y reproducibilidad | `COVERED_EXTENDS(79)` | **Tensión con ADR-95 #8**: `llm_calls` no guarda prompt ni respuesta. Reproducir exige guardar **versiones/identificadores** (modelo, versión de plantilla, ids de fuentes), no texto; añadir campos requiere decisión del dueño | dep 73, 79 |

### R. Privacidad, cumplimiento y gobernanza

| ID | Dimensión | Disposición | Contraste | Dependencias |
|---|---|---|---|---|
| 146 | Inventario de datos personales | `COVERED_EXTENDS(101)` | #101 RGPD; `data_export` recorre toda tabla con FK a `users`; `privacy.py` declara categorías | solapa 102 |
| 147 | Ciclo de vida de datos | `COVERED_EXTENDS(37)` | #37 Retención + purga de cuentas | dep 101 |
| 148 | Gestión de proveedores | `NEW_PROPOSED` | Ninguna fila evalúa contratos/subencargados. `privacy.py` lista destinatarios (Railway, Cloudflare, Stripe, Groq) y `docs/legal/dpa.*` existe | dep 101, 103 |
| 149 | Derechos de los usuarios | `COVERED_EXTENDS(101)` | Exportación, borrado con gracia y cola de administración ya existen | solapa 147 |
| 150 | Gobernanza de evidencias | `COVERED_EXTENDS(7)` | #7 Certificados (revocado = flag, nunca borrado) + `admin_action_log`; se amplía a integridad de `responses` | dep 42 |

### S. Experiencia y calidad de producto

| ID | Dimensión | Disposición | Contraste | Dependencias |
|---|---|---|---|---|
| 151 | Rendimiento percibido | `NEW_PROPOSED` | **No existe fila de rendimiento** entre las 120 (el cuadro lo admitía como «no medido»). Hay `check-bundle` en CI local, pero no Core Web Vitals ni latencia de API | dep 83, 87 |
| 152 | Estabilidad de sesiones | `COVERED_EXTENDS(4)` | #4 Práctica: `event_id` idempotente en `/quiz/answer` y 409 si la pregunta actual cambió; falta la parte cliente | solapa 17, 124 |
| 153 | Compatibilidad real | `NEW_PROPOSED` | #20 es regresión visual en un solo entorno; #18 Capacitor no mide dispositivos. No verifiqué los proyectos de Playwright | dep 20, 18 |
| 154 | Recuperación de experiencia | `COVERED_EXTENDS(28)` | #28 Manejo de errores, extendido al frontend | solapa 13 |
| 155 | Accesibilidad verificable | `COVERED_EXTENDS(16)` | **Duplicado** de #16 (el bloqueo H.9 es el lector de pantalla real) | — |

### T. Escalabilidad y preparación comercial

| ID | Dimensión | Disposición | Contraste | Dependencias |
|---|---|---|---|---|
| 156 | Pruebas de carga y de estrés | `NOT_APPLICABLE_YET` | Sin carga real que modelar. Ver §4 | dep 29, 30 |
| 157 | Pruebas de estrés | `MERGED_INTO(156)` | Misma herramienta y entorno | — |
| 158 | Aislamiento multiusuario | `COVERED_EXTENDS(42)` | La matriz cubre la **política por ruta**, no la propiedad por **objeto** (que un usuario no lea datos de otro). El nivel organización es N/A hasta B2B | dep 159 |
| 159 | Preparación B2B | `NOT_APPLICABLE_YET` | Ver §4 | H.39 |
| 160 | Contratos de integración | `COVERED_EXTENDS(21)` | `/api/v1` versionado, `docs/API.md` y `check_api_docs.py` existen; se amplían a webhooks y a consumidores de scripts | solapa 13 |

## 3. Criterios de aceptación

**Formato.** Cada criterio lleva su capa: **[I]** implementación, **[V]** verificación, **[O]** operación (solo se satisface con evidencia del entorno real). Un criterio [O] **no** se cumple con un test unitario ni con una ejecución local. «Procedimiento» es el comando exacto; si todavía no existe, dice `por definir (fase 1)` y **no se inventa**.

### 3.1 Dimensiones nuevas (9)

**122 Gestión de incidentes**
- [I] Existe un registro de incidentes con id, severidad, hora de detección, hora de resolución, causa y acción. *Procedimiento:* por definir (fase 1).
- [V] Los incidentes del último periodo tienen ambas horas y una causa.
- [O] Cada incidente real registrado tiene evidencia de producción (logs/estado del proveedor) enlazada.
- Bloqueo: sin fuente de detección (#88 = N) solo se pueden registrar incidentes comunicados manualmente.

**124 Idempotencia transversal** (derivada; sin puntuación propia)
- [I] Para cada entrada que cambia dinero, créditos, acceso o estado (webhooks Paddle/RevenueCat/Stripe, `grant_credits`, `register_referral`, promo, payouts, `/quiz/answer`) existe una clave de idempotencia o una unicidad con captura.
- [V] Existe una prueba por entrada que entrega el mismo evento dos veces y comprueba un solo efecto, y una que lo entrega **concurrentemente**. *Procedimiento:* por definir (fase 1); el hallazgo Pg-4/Pg-5/Pg-8 son los casos rojos conocidos.
- [O] La tabla de eventos de producción no muestra duplicados con efecto (consulta de solo lectura **autorizada por el dueño**).
- Estado derivado: ninguno [I] de Stripe y RevenueCat se cumple hoy (sin deduplicación; `WHETZY_BUSINESS_LOGIC.md` Pg-8).

**126 Inventario de procesos**
- [I] Lista versionada de procesos recurrentes (bucles, scripts, cron externos, webhooks entrantes) con propietario, frecuencia, efecto y runbook.
- [V] Un script compara la lista con el código (bucles arrancados en `main.py:68-81`) y falla si hay un proceso sin entrada. *Procedimiento:* por definir (fase 1).
- Evidencia secundaria: `WHETZY_AUTOMATIONS_AND_JOBS.md`. **Hueco conocido:** el llamador de `/push/streak-reminder` no está identificado.

**127 Automatización de operaciones** — *bloqueada por 126 y 122*
- [I] Cada tarea rutinaria listada en 126 tiene un disparador automático.
- [O] Durante un periodo, el registro muestra ejecuciones sin intervención manual. Sin historial no se puntúa (queda `unknown`).

**133 Atribución de costes (incluye 134)** — *bloqueada por ADR-95 #3*
- [I] Existe una fuente de precios con proveedor, fecha y URL aportada por el dueño; el coste se guarda `NULL` hasta entonces (nunca 0 ni estimación).
- [V] Una consulta reproduce el coste por funcionalidad desde `llm_calls` (proveedor, modelo, tokens) y por persona **solo** desde `tutor_usage`, nunca desde `llm_calls`.
- [O] El coste calculado se concilia con la factura real del proveedor del mismo periodo. Hoy no se cumple ni se puede evaluar: `llm_prices.json` está vacío.

**144 Seguridad frente a prompt injection**
- [I] Las entradas del usuario al tutor se delimitan y sanean; la salida no ejecuta acciones.
- [V] Un conjunto versionado de entradas hostiles (extraer el prompt del sistema, ignorar instrucciones, ofrecer contenido de preguntas de `simulacro`) se ejecuta contra una **sandbox/doble** del proveedor y no filtra ni cambia el comportamiento. Hay que decidir si se ejecuta contra Groq real (gasta cuota). *Procedimiento:* por definir (fase 1).
- [O] No aplicable hasta que el tutor tenga herramientas o acceso a datos de terceros; hoy se registra como «superficie reducida», no como «protegido».

**148 Gestión de proveedores**
- [I] Registro de proveedores con servicio, datos tratados, país, contrato/DPA y fecha de revisión.
- [V] Cada proveedor del código (Groq, Paddle, Railway, Cloudflare, Resend/SMTP, Sentry/PostHog si activos) aparece en el registro y en la política de privacidad publicada. *Procedimiento:* por definir (fase 1).
- Riesgo conocido: el contenido de las preguntas del alumno viaja a Groq; el cumplimiento del contrato con Groq **no está verificado**.

**151 Rendimiento percibido**
- [I] Existe medición de carga y respuesta (laboratorio: Lighthouse/Playwright; campo: métricas reales si se activa y cumple privacidad).
- [V] Presupuestos definidos (p. ej., LCP, tamaño de bundle) y una ejecución reproducible los compara. *Procedimiento parcial real:* `node scripts/check-bundle` desde `frontend/` (bundle); el resto por definir.
- [O] Mediciones desde producción con fecha. Hoy: una sola lectura propia de latencia `GET /health/live` = 0,44 s y `/health/ready` = 0,49 s (evidencia EV-0001 del marco), que **no** representa la experiencia del usuario.

**153 Compatibilidad real**
- [I] Matriz declarada de navegadores/dispositivos soportados (decisión de producto).
- [V] Playwright (u otro) ejecuta los recorridos críticos en cada elemento de la matriz. *Procedimiento:* por definir; no verifiqué los `projects` actuales de Playwright.
- [O] Dispositivo físico para iOS/Android (H.9/H.14 bloqueados).

### 3.2 Criterios añadidos a dimensiones existentes (23)

Cada línea se añade a los criterios de la fila existente; **no** crea fila.

| Origen | Fila existente | Criterio añadido | Capa |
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

### 3.3 Dimensiones diferidas (`NOT_APPLICABLE_YET`)

Ver §4.

## 4. Aplicabilidad diferida: por qué y cuándo revisar

| ID | Por qué no aplica todavía | Cuándo revisar (disparador) |
|---|---|---|
| 130 | No hay segundo operador ni acceso delegado; el runbook y el traspaso ya existen (#92, #100) pero no pueden demostrar una recuperación sin el dueño | Al conceder acceso a un segundo operador, o antes de lanzamiento público |
| 131 | Un solo servicio; sin id de correlación medido; coste/beneficio bajo | Cuando haya más de un servicio propio, o un incidente que no se pudo reconstruir con los logs |
| 137 | Requiere una cohorte con respuestas reales; la cohorte beta está bloqueada (H.10: ≥ 30 usuarios) | Al alcanzar el tamaño mínimo de H.10 |
| 140 | Requiere resultados reales de examen externos | Tras las primeras decenas de intentos de simulacro con resultado de examen real declarado |
| 156 | Sin carga real ni objetivo de capacidad; el límite de tasa es por proceso y hay 2 workers | Antes de la primera campaña de captación de pago, o cuando el dueño fije un objetivo de usuarios concurrentes |
| 159 | No hay organizaciones ni roles de equipo; los pilotos B2B (H.39) están bloqueados | Al iniciar el primer piloto B2B |

## 5. Riesgos y notas del análisis

1. **Doble recuento.** 124 y 158 son transversales: su estado se **deriva** de otras filas; si se puntuaran aparte inflarían la media. Se prohíbe en el marco (regla D-2).
2. **Conflicto con ADR-95 #8** en 145 y con ADR-95 #5 en todo el programa: cada fila debe declarar la **decisión concreta que ayuda a tomar**.
3. **Conflicto potencial con el cuadro de 120.** `WHETZY_SCORECARD.md` contiene porcentajes manuales; bajo las nuevas reglas queda como **histórico/opinión** (ver marco §9).
4. **Nada de esto está implementado.** Ningún criterio de las nuevas filas se ha ejecutado salvo los tres registros de muestra del marco.


## Addendum — relación con D01–D15 — 2026-11-29

El catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` no crea otras quince dimensiones ni aprueba las propuestas 121–160. Se debe construir un crosswalk entre D01–D15 y las dimensiones ya existentes para detectar cobertura, solapamiento y vacíos. La aprobación de alcance quedó resuelta por ADR-101; la implementación sigue sujeta a reconciliación individual, ledger, privacidad, seguridad, coste y evidencia. No cambia la clasificación ni la puntuación.


## Ratificación de assurance — ADR-101 (2026-11-30)

El Owner aprueba incorporar al roadmap las nueve propuestas clasificadas NEW_PROPOSED: 122, 124, 126, 127, 133, 144, 148, 151 y 153. Su aprobación es de alcance/criterios, no certifica implementación ni cambia puntuaciones. Se conserva la clasificación original de las demás 31 propuestas (23 COVERED_EXTENDS, 2 MERGED_INTO y 6 NOT_APPLICABLE_YET), y se prohíbe el doble conteo de propiedades transversales como 124/158.

Crosswalk y criterios de aceptación: [WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md](docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md). El detalle de 122, 124, 126, 127, 133, 144, 148, 151 y 153 se integra a W0/W1/W3/W6/W7/W8/W9/W11 según ese mapa. La dimensión 127 sigue requiriendo historial operativo; 124 se deriva de las pruebas de idempotencia de cada dominio y no debe puntuarse como una implementación separada.
