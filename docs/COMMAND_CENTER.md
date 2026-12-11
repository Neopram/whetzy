# Whetzy Command Center — arquitectura y plan

**Estado (2026-11-01):** la Fase 0 (defectos críticos del panel), el escritorio (Slice 1), el Content Studio
con borradores y parche descargable (Slices 2 y 3, **sin escritura**) y Academic Intelligence (Slice 5, solo
lectura) están **fusionados** en `master` por el dueño
([Neopram/whetzy#363](https://github.com/Neopram/whetzy/pull/363)). Lo siguiente y lo pospuesto está en la
**serie 54** del ledger y en el **ADR-95** (decisiones del dueño del 2026-11-01); ver §7. Contrato visual:
`docs/Whetzy_Command_Center_Design_Spec.html`.

Este documento dice qué hay, dónde está y qué falta. Lo que no he comprobado en el código lo marca
**[sin verificar]**.

## 1. Qué es

La única entrada administrativa (`/admin`). Un escritorio con lanzador de módulos, ventanas internas
(minimizar, maximizar, cerrar) que **siguen montadas** al cambiar de ventana, un dock, una paleta
Ctrl/⌘ K y enlaces profundos (`/admin?w=users&t=log`). No hay un segundo panel ni endpoints nuevos para
el shell: reutiliza los de `/admin/*`.

Los permisos no se deciden en el cliente. Los endpoints de `/admin/*` exigen dueño y 2FA en el backend (excepción: `content.py`, `push.py` y
`analytics.py`, que usan `X-Admin-Key` sin 2FA, ver «Pendiente de la Fase 0»); el cliente solo
explica el 401/403 y el `2fa_required` cuando llegan.

## 2. Dónde está (frontend)

| Pieza | Fichero |
|---|---|
| Registro estático de módulos | `frontend/src/components/command/registry.ts` |
| Estado del escritorio (reductor puro) y enlaces profundos | `…/command/deskState.ts` |
| Contexto y `useWindowDirty` | `…/command/deskContext.ts` |
| Raíz: atajos, URL, almacenamiento, confirmación al cerrar | `…/command/CommandCenter.tsx` |
| Lanzador, ventana, dock, paleta | `Launcher.tsx`, `DeskWindow.tsx`, `Dock.tsx`, `CommandPalette.tsx` |
| Cuerpo de cada pestaña (movido, no reescrito) | `frontend/src/components/admin/AdminTabs.tsx` |
| Entrada `/admin` | `frontend/src/pages/AdminScreen.tsx` → `<CommandCenter />` |

Reglas de diseño que el código cumple:

- **El registro es una lista revisable en el PR**, no un sistema de plugins. Un módulo nuevo es una fila
  en `registry.ts` y su cuerpo en `DeskWindow`; el shell no cambia.
- **Un módulo sin pestañas no se abre.** Una tarjeta que llevara a una pantalla vacía sería una función
  simulada (spec §9).
- **Lo que se recuerda** (`sessionStorage`, clave `whetzy_cc_desk_v1`): qué ventanas hay, su modo, pestaña,
  rango y segmento. **Nunca** ids de personas ni cambios sin guardar.
- **Enlace profundo solo con `pathname === '/admin'`.** Lo que no está en el registro se ignora.
- **Cambios sin guardar:** una ventana los declara con `useWindowDirty`; cerrarla pide confirmación y la
  pestaña del navegador avisa con `beforeunload`.
- **Estilos:** solo tokens `--le-*` existentes; no se añadió ninguna paleta nueva.

## 3. De las 9 pestañas viejas a los módulos

| Módulo | Pestañas que contiene | Estado |
|---|---|---|
| Resumen (`overview`) | summary, growth | vivo |
| Negocio (`business`) | revenue, economy | vivo |
| Contenido (`content`) | content | vivo (el actual, sin editor) |
| Seguridad (`security`) | ops, security | vivo |
| Usuarios (`users`) | users, reports, gdpr, log | vivo |
| Content Studio (`contentStudio`) | studio | vivo, solo lectura (§6) |
| Inteligencia académica (`academic`) | academic | vivo, solo lectura (§6 bis) |

Las 9 pestañas originales (`metrics`, `users`, `log`, `security`, `content`, `ops`, `gdpr`, `revenue`,
`economy`) siguen existiendo con el mismo cuerpo; solo cambia dónde viven.

## 4. Fase 0: defectos del panel corregidos

Cada uno se reprodujo con un test antes de arreglarse (`backend/tests/unit/test_admin_fase0.py` y los
tests adaptados). Detalle y evidencia en el cuerpo del PR #363.

1. Cancelar el borrado RGPD **reactivaba** a una cuenta suspendida → ahora no (`restore_if_pending` y el
   endpoint comprueban `admin_log.is_suspended`).
2. `reactivate` no cancelaba un borrado pendiente → lo cancela y lo deja en el registro.
3. `require_owner`/`require_admin` no exigían 2FA → ahora 403 `2fa_required` sin ella.
4. Acciones sin fila en `admin_action_log` (clawback, email de prueba, lote de promos, estado de curso,
   estado de payout, rollback de ML) → ahora la escriben.
5. Los bloqueos por intentos fallidos ignoraban la IP → ahora por (email, ip) con las constantes de
   `core/security.py`.
6. La etiqueta «Stripe» del panel cuando el cobro es Paddle → `billing_provider` / `billing_mode`.
7. `X-Admin-Key` se comparaba con `==` → `hmac.compare_digest`, hoy en `core/admin_auth.py` (`static_key_matches`), que usan `content.py` y `push.py`.

**Pendiente de la Fase 0:** `core/admin_auth.py` (HMAC) no lo usa ninguna ruta; la autenticación por
clave de `content.py`, `push.py` y `analytics.py` sigue siendo `CONTENT_ADMIN_KEY` sin 2FA. Búsqueda:
`grep -rn "X-Admin-Key\|CONTENT_ADMIN_KEY" backend/app --include=*.py` → solo esos tres endpoints.
`docs/API.md` dice «Admin routes require `X-Admin-Key`» en varias secciones; **[sin verificar]** a qué
rutas se refiere cada una, y no lo he corregido.

## 5. Arquitectura del contenido (lo que hay que respetar antes de editar nada)

Todo lo que sigue lo he leído en el código salvo lo marcado.

- **La fuente de verdad son los JSON de `content/**`** y viajan dentro de la imagen de Docker.
- **`content_loader` corre en cada arranque** (`backend/app/services/content_loader.py`): hace upsert. Una
  pregunta existente cuyo texto visible cambia **sube `content_version`** (líneas 218-249); una nueva
  arranca en 1. Hasta el 2026-10-31 editar el JSON no subía la versión.
- **`Response.question_version`** guarda qué versión veía el alumno: se escribe en
  `backend/app/services/quiz.py:899` (`question_version=question.content_version`) y se define en
  `backend/app/models/session.py:85`. Un grep sobre `backend/app` y `backend/alembic` no encuentra ningún
  punto que lo **lea**. Hoy no se usa para nada; la Slice 5 sería su primer consumidor.
- **Hay dos caminos de edición con efectos distintos:** el JSON del repo (se despliega) y
  `PATCH` de `content.py` (sube `content_version` en la base de datos, línea 83). Una edición por la API
  **no vuelve al JSON**. Leído en `content_loader._upsert_question` (no ejecutado): en cada arranque el
  loader escribe sobre la base los campos del fichero, así que la siguiente carga pisa la edición hecha por
  la API y, al diferir, vuelve a subir `content_version`. Por eso el Studio no ofrece editar la base.
- **Calibración Elo en línea:** `Question.elo_rating`/`elo_updates` se calibran con las respuestas. Leído en
  el loader: solo se resiembra el Elo `if not question.elo_updates`. Es decir, editar una pregunta ya
  calibrada **no** reajusta su Elo: sigue calibrado para la pregunta anterior. El Studio lo avisa antes de
  que ocurra (`calibration_not_reseeded`) y no deja editar la dificultad, que en ese caso no tendría efecto.
- **Ejecutables:** las soluciones de referencia de las preguntas ejecutables viven en
  `backend/tests/content/*.json`, no en `content/`. Un editor que solo mire `content/` las rompería.
- **Banco reservado de simulacros:** `MOCK_EXAM_RESERVED_POOL_ENABLED` (`core/config.py:338`) está en
  `False` por defecto.

## 6. Content Studio: modelos de edición y decisión del dueño

Implementado el modelo A (solo lectura). Tres modelos posibles:

| | A. Solo lectura | B. Borrador como PR | C. Edición directa en la base de datos |
|---|---|---|---|
| Qué hace | explorar el árbol, validar contra las guardas del repo, previsualizar como el alumno | A + generar un PR con el JSON cambiado | `PATCH` desde el panel |
| Riesgo | ninguno | un PR de contenido llega a producción en el siguiente despliegue; necesita un credencial de escritura en GitHub | edita producción sin revisión ni vuelta al JSON (ver §5) |
| Respeta «la IA propone, el humano valida» | sí | sí (el dueño fusiona) | solo si se añade un paso de revisión |
| Estado | **hecho** (Slices 2 y 3) | **rechazado por el dueño** (2026-11-01, ADR-95 #1) | no se construye |
| Compatible con ADR-45 (`master` solo por el dueño) | sí | sí | **no** de forma natural |

### Qué hay hecho del modelo A

- **Backend** (`backend/app/services/content_studio.py`, `backend/app/api/v1/endpoints/admin_studio.py`):
  `GET /admin/content/studio/tree` y `GET /admin/content/studio/file?path=…`, solo dueño con 2FA. No hay
  ninguna ruta que escriba y un test lo vigila. La ruta pedida se resuelve y debe quedar dentro de
  `content/{questions,lessons,glossary}`; un `..`, una ruta absoluta o un enlace simbólico que salga dan 404.
- **Frontend** (`frontend/src/components/admin/ContentStudio.tsx`): árbol de ficheros por sección y carpeta
  con filtro, lista de elementos, inspector con los avisos de validación y vista previa del alumno en ES/EN.
  La vista previa solo dibuja `mcq` y `multiple_choice`; para cualquier otro tipo enseña los campos y lo dice.
- **Validación:** la de `content_qa._structural_check`, ya dentro de `app/`. `scripts/check_question_bank.py`
  **no** está en la imagen (el `Dockerfile` copia `backend/scripts`, no el `scripts/` de la raíz), así que el
  Studio no puede ejecutar las guardas del repo en producción; esas siguen en la puerta local y el CI.

### Lo que el validador dice hoy (medido el 2026-11-01, con el banco del repo)

- El árbol lista 1046 ficheros (287 de preguntas, 730 de lecciones, 29 de glosario) y 12123 preguntas, las
  mismas cifras que carga `content_loader`.
- 9018 preguntas son de elección (`mcq`, `multiple_choice`) y se validan; 3105 son de otros tipos y salen
  «sin validar». Que no se puedan validar no quiere decir que estén bien.
- `content_qa` solo conoce los niveles easy/medium/hard, y el loader pone `medium` por defecto y acepta
  `expert`. Sin alinear eso, 5335 preguntas sin nivel y 158 `expert` salían como aviso falso; el Studio
  usa el vocabulario del loader.
- Con eso quedan 134 avisos, 10 de ellos `CRITICAL`. De los ocho `CORRECT_IS_DUPLICATE_ES` abrí dos
  (`q030401004`, `q040102003`): son falsos positivos de comparar sin distinguir mayúsculas
  (`List[int]`/`list[int]`, `-D`/`-d`). Los otros seis **no los he mirado**. `q170203015` tiene 3 opciones
  y parece un defecto real del banco **[sin confirmar con el dueño del contenido]**. Los 108
  `PLACEHOLDER_OPTION_*` son sobre todo siglas legítimas (VM, TCP, GET); no se han revisado uno a uno.

### Slice 3: borradores, validación e impacto (sin escribir)

El Studio sigue sin escribir nunca. Un **borrador** vive solo en la ventana (en memoria; la ventana avisa al
cerrarse, es el primer uso real de `useWindowDirty`) y se convierte en un **parche `git apply`** que el dueño
aplica y abre como PR. Es el mismo flujo que el modelo B pero sin dar permiso de escritura a producción.

- **Campos editables** (lista cerrada en `content_studio.EDITABLE_FIELDS`): enunciado, opciones, opción
  correcta, explicación y fuente, solo en preguntas `mcq`/`multiple_choice`. No `id`, `skill_id`, tipo ni
  dificultad. El servidor aplica solo esos campos sobre el elemento original, así que no cambia el orden de
  las claves ni escribe `1.0` como `1`.
- **Parche limpio.** Medido: los 287 ficheros de preguntas se reserializan **byte a byte** con
  `json.dumps(indent=2, ensure_ascii=False)` más salto final (286 con él, 1 sin él). Si un fichero no cumple
  eso, el Studio **rechaza** generar el parche (`not_canonical_format`) en lugar de arrastrar cambios de
  formato, y avisa. El fichero sin salto final tampoco se puede parchear desde aquí.
- **Efecto al desplegar** (`student_view` se sacó del loader para que el aviso y el loader sean una sola
  definición): sube `content_version` (de vN a vN+1); las respuestas ya dadas se quedan con la versión
  anterior; el Elo calibrado no se resiembra; cambia la opción correcta.
- **Rutas:** `POST /admin/content/studio/validate` y `/diff`. Son POST pero cálculos puros; un test comprueba
  que ni el fichero ni la base cambian, y otro fija el conjunto exacto de 4 rutas del Studio.
- **Qué no hace:** no edita lecciones ni glosario, ni preguntas ejecutables; no aplica el parche ni abre el PR;
  no convierte la sugerencia de una IA en cambio (no hay ninguna IA en este flujo: propone un humano, valida
  el validador estructural y fusiona el dueño).

**Decisión del dueño (2026-11-01, ADR-95 #1):** se queda el modelo A con borradores y **parche
descargable**; el **B queda rechazado por ahora** y el C no se construye (rompe la regla de que el repo es
la fuente de verdad y deja contenido servido que ningún JSON respalda). Por tanto el Command Center **no
tiene ni pedirá permisos de escritura sobre producción ni capacidad de crear PR**: el propietario conserva el
control de los cambios. No hay ningún credencial de GitHub que configurar.

Discrepancia que el dueño debe aclarar antes de producir contenido nuevo: `CLAUDE.md` y el ADR-62/70
hablan de contenido en espera, y el PR #382 menciona un ADR-85 que lo reanuda. **No he reconciliado**
cuál manda.

## 6 bis. Academic Intelligence (Slice 5, solo lectura)

`GET /admin/academic/calibration` y `GET /admin/academic/questions` (`backend/app/services/academic.py`),
solo dueño con 2FA, agregados, sin ningún id de persona.

- **Calibración.** Reutiliza `app/ml/offline_eval.py` sin cambiar el método (Brier, ECE, AUC y la regla de
  muestra mínima `CALIBRATION_MIN_RESPONSES`=3000 y `CALIBRATION_MIN_USERS`=30). Dos predictores distintos:
  BKT (`p_known_before` → `predict_correct`) y el Elo alumno-pregunta (`expected_p`). Se añadió la tabla de
  fiabilidad por tramos, con el mismo reparto que `ece`. Se excluyen los «no lo sé» y la prueba de nivel.
  Con la muestra por debajo del mínimo las cifras se enseñan marcadas **no concluyentes** (ADR-60), nunca
  como conclusión.
- **Por pregunta.** Acierto frente a `expected_p` medio, ordenadas por el valor absoluto de la diferencia,
  solo con ≥ 30 respuestas, y el acierto **por `question_version`**: el campo que se escribía en
  `backend/app/services/quiz.py:899` y que nadie leía. Sirve para ver si una edición cambió cómo responde la
  gente.
- **Límites que conviene saber.** El umbral de 30 por pregunta es la regla habitual para una proporción, no
  un valor calibrado con datos de Whetzy. No hay ventana temporal: es todo el histórico. Solo se listan las 50
  mayores diferencias; una pregunta con diferencia grande y menos de 30 respuestas no sale. Las métricas de
  modelo se muestran a 3 decimales, porque con 2 cifras significativas Brier 0,214 y 0,205 serían ambos «0,21».
- **Qué NO es.** No decide nada ni cambia ningún parámetro del motor: enseña cifras. Con los datos de hoy
  (pocos alumnos) saldrán casi siempre como insuficientes, y es lo correcto.

## 7. Fases

| Slice | Contenido | Estado |
|---|---|---|
| 0 | Defectos críticos del panel | hecho (PR #363) |
| 1 | Shell: lanzador, ventanas, dock, paleta, enlaces profundos | hecho (PR #363) |
| 2 | Content Studio de solo lectura (modelo A) | hecho (PR #363); modelo B rechazado por el dueño (ADR-95 #1) |
| 3 | Versionado editorial: borradores, validación, efecto y parche (§6) | hecho, sin escritura (PR #363) |
| 4 | Usuarios y confianza | resuelta por la Slice 1 y la Fase 0; sin hueco que cerrar (ver abajo) |
| 5 | Inteligencia académica (calibración Brier/ECE, estadísticas por `question_version`, mínimos de muestra) | hecho, solo lectura (PR #363) |
| 6 | Negocio y operaciones | los módulos Negocio y Seguridad ya reúnen Ingresos, Economía, Operación y Seguridad (Slice 1); lo pendiente es la serie 54 (ver abajo) |

### Las Slices 4 y 6: qué se entregó y qué no se inventa

- **Slice 4, Usuarios y confianza.** Búsqueda, ficha, acciones con motivo, Reportes, RGPD y Registro ya
  existían como pestañas y están agrupadas en el módulo *Usuarios* (Slice 1). Lo que la Slice 4 pedía de
  integridad (reactivación RGPD, suspensión, 2FA, registro de acciones) es la Fase 0. No queda un hueco
  conocido que se pueda cerrar sin datos nuevos.
- **Slice 6, Negocio y operaciones.** Igual: Ingresos, Economía, Operación y Seguridad están en los módulos
  *Negocio* y *Seguridad*, con sus endpoints de siempre. La propuesta original incluía contabilidad,
  SEO, experimentos, costes de tutor IA, riesgo y observabilidad como paneles propios. **No existen en el
  repo las tablas ni las fuentes de esas cifras** (salvo `tutor-usage`, que ya se muestra en Operación);
  construir esos paneles sería inventar datos. Cada uno necesita primero su fuente (una integración
  contable, Search Console, una plataforma de experimentos) y una decisión del dueño.

### Módulos pendientes de integración (serie 54, ADR-95)

El dueño decidió el 2026-11-01 que estas capacidades **no salen de la visión** del Command Center, pero que
**no se construye ningún panel sin una fuente de datos verificable** y que no se presentan estimaciones como
datos. Cada una es una fila de la serie 54 en `docs/AUTONOMOUS_STATE.md`, y las bloqueadas están en
`HUMAN-BLOCKED` hasta que el dueño aporte la fuente.

| Módulo | Estado | Qué hace falta para construirlo | Fila |
|---|---|---|---|
| Costes de IA: registro | **hecho (54.1, #398)**; aún no he visto la primera fila en producción | Nada externo para registrar. El **coste** solo con un precio verificable (fuente y fecha) que aporta el dueño en `backend/app/data/llm_prices.json`, que se entrega **vacío**; sin él, `NULL` | 54.1 |
| Costes de IA: lectura en Operación | tras 54.1 | Que haya datos registrados que mirar | 54.2 |
| Contabilidad | pospuesto | Una fuente contable verificable, elegida por el dueño | 54.3 |
| SEO | pospuesto | Una fuente verificable (p. ej. Search Console), elegida por el dueño | 54.4 |
| Experimentos | pospuesto | Hoy existen solo la asignación determinista, `GET /experiments/flags` y los hooks (`docs/ab-framework.md`): faltan datos de resultados y una conclusión | 54.5 |
| Riesgo y observabilidad | pospuesto | Definir qué decisión ayudaría a tomar y de qué fuente saldría | 54.6 |

**Criterio de crecimiento (ADR-95 #5).** El Command Center crece según las necesidades reales de Whetzy, no
por acumular pestañas, gráficos o funcionalidades. Una fila nueva se acepta si dice qué decisión concreta
ayuda a tomar y con qué dato verificable; si no, no se añade.

**Costes de IA: qué registra el 54.1 y qué no** (`llm_calls`, `app/services/ai/telemetry.py`).
- **Registra**, por cada intento contra un proveedor: propósito (`tutor`, `content_agent`, `content_qa`), proveedor,
  modelo, tokens de entrada, de salida y total, latencia, resultado (`ok`, `error`, `budget_exhausted`) y, si
  falló, de qué clase (`timeout`, `transport`, `http_429`, `http_5xx`, `http_4xx`, `http_other`, `cancelled`,
  `other`). Incluye lo que hasta ahora se tragaba: los timeouts y 5xx que caían al fallback, las llamadas
  canceladas y el presupuesto diario agotado.
- **No registra:** `user_id`, el texto del prompt ni el de la respuesta (ADR-95 #8). Un test fija los campos
  exactos del registro y comprueba que ni el texto ni los logs lo filtran. La respuesta del `NullProvider`
  (sin LLM) no es una llamada y no deja fila.
- **Lo desconocido es `NULL`, nunca 0 ni una estimación:** si la API no da los tokens, quedan vacíos. El cupo
  del tutor sigue recibiendo un entero (0 si falta), como antes.
- **Coste:** solo si hay un precio vigente con `source_url` https, `verified_on` no futura y precios válidos, y
  solo con los tokens de entrada **y** de salida conocidos; se guarda con su `price_ref`. Una entrada que no
  cumpla se descarta con un aviso. Un precio o unos tokens tan grandes que el coste no cabe en `cost_usd`
  (`Numeric(12,8)`) dejan el coste en `NULL`, pero la fila se conserva. Lo registrado no se recalcula.
- **Registrar no puede romper la respuesta al alumno:** `telemetry.note()` no lanza, no espera a la base y descarta
  (con aviso) por encima de 200 registros en vuelo. El `lifespan` los vacía al apagar con un tope de 5 s. Un
  script que use el LLM bajo `asyncio.run` debe llamar a `telemetry.drain()` antes de terminar o perderá los últimos.
- **Lo que este bloque NO resuelve:** no hay purga de `llm_calls` (la tabla crece como mucho al ritmo del tope
  diario de llamadas); un precio ya verificado **no caduca** por sí solo (el `price_ref` lleva su fecha, pero el
  coste no se marca como antiguo); y nada garantiza que un precio con formato válido sea el verdadero: eso lo
  responde quien lo aporta con su fuente, y se revisa en el PR que lo añade.


## 8. Lo que no cubre esta entrega

- La regresión visual no se ha corrido (el contenedor no tiene el Chromium que pide Playwright 1.64).
- Al fusionarse el PR #363, el nivel 2 local sobre el commit final no llegó a terminar (el contenedor se reinició dos veces); lo que sí se vio es el CI de GitHub sobre `4839b20e` (ver la descripción del PR).
- Los 9 fallos de e2e y `check-prerender` del CI vienen de `master` (se reprodujeron en `master` limpio) y
  no son de este PR.


## Addendum — D09/D11 governance boundary — 2026-11-29

El catálogo `WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` incorpora gobernanza de IA y unit economics. Este documento describe el Command Center y su estado de referencia al 2026-11-01; no se debe inferir que los módulos o cifras siguen iguales en el HEAD actual. Cualquier nuevo panel de modelos, costes o competencias requiere datos con procedencia, permisos, minimización y conciliación; no habilita acciones financieras o cambios de producción.
