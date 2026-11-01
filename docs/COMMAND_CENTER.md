# Whetzy Command Center — arquitectura y plan

**Estado (2026-11-01):** Slice 1 (el escritorio), Fase 0 (defectos críticos del panel) y Slice 2 en su
modelo A (Content Studio **de solo lectura**) y Slice 5 (Academic Intelligence, también de solo lectura)
están en el PR [Neopram/whetzy#363](https://github.com/Neopram/whetzy/pull/363), en borrador. Ya no queda
ningún módulo «en construcción» en el lanzador; qué no existe y por qué está en §7. Contrato visual: `docs/Whetzy_Command_Center_Design_Spec.html`.

Este documento dice qué hay, dónde está y qué falta. Lo que no he comprobado en el código lo marca
**[sin verificar]**.

## 1. Qué es

La única entrada administrativa (`/admin`). Un escritorio con lanzador de módulos, ventanas internas
(minimizar, maximizar, cerrar) que **siguen montadas** al cambiar de ventana, un dock, una paleta
Ctrl/⌘ K y enlaces profundos (`/admin?w=users&t=log`). No hay un segundo panel ni endpoints nuevos para
el shell: reutiliza los de `/admin/*`.

Los permisos no se deciden en el cliente. Cada endpoint exige dueño y 2FA en el backend; el cliente solo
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
7. `X-Admin-Key` se comparaba con `==` → `hmac.compare_digest` en `content.py` y `push.py`.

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
  **no vuelve al JSON**, y el siguiente arranque del loader puede pisarla. **[sin verificar]** el
  comportamiento exacto del upsert cuando ambos difieren; hay que probarlo antes de abrir el editor.
- **Calibración Elo en línea:** `Question.elo_rating`/`elo_updates` se calibran con las respuestas; **[sin
  verificar]** que el loader no resiembre una pregunta con `elo_updates > 0`. Editar una pregunta
  cambiando su dificultad invalida esa calibración y no puede hacerse en silencio.
- **Ejecutables:** las soluciones de referencia de las preguntas ejecutables viven en
  `backend/tests/content/*.json`, no en `content/`. Un editor que solo mire `content/` las rompería.
- **Banco reservado de simulacros:** `MOCK_EXAM_RESERVED_POOL_ENABLED` (`core/config.py:338`) está en
  `False` por defecto.

## 6. Content Studio: modelos de edición y decisión pendiente

Implementado el modelo A (solo lectura). Tres modelos posibles:

| | A. Solo lectura | B. Borrador como PR | C. Edición directa en la base de datos |
|---|---|---|---|
| Qué hace | explorar el árbol, validar contra las guardas del repo, previsualizar como el alumno | A + generar un PR con el JSON cambiado | `PATCH` desde el panel |
| Riesgo | ninguno | un PR de contenido llega a producción en el siguiente despliegue; necesita un credencial de escritura en GitHub | edita producción sin revisión ni vuelta al JSON (ver §5) |
| Respeta «la IA propone, el humano valida» | sí | sí (el dueño fusiona) | solo si se añade un paso de revisión |
| Estado | **hecho** (Slice 2) | sin empezar | no se construye |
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

Recomendación: **A ahora, B después**, y no construir C. Razón: C rompe la regla de que el repo es la
fuente de verdad y deja contenido servido que ningún JSON respalda. **La elección entre A y B es del
dueño** (B necesita decidir un credencial); la pregunta sigue abierta en el PR/sesión y no se empieza
Content Studio hasta que se responda.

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
| 2 | Content Studio de solo lectura (modelo A) | hecho (PR #363); B espera al dueño (§6) |
| 3 | Versionado editorial | sin empezar |
| 4 | Usuarios y confianza | sin empezar |
| 5 | Inteligencia académica (calibración Brier/ECE, estadísticas por `question_version`, mínimos de muestra) | hecho, solo lectura (PR #363) |
| 6 | Negocio y operaciones | los módulos Negocio y Seguridad ya reúnen Ingresos, Economía, Operación y Seguridad (Slice 1); ver abajo |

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


## 8. Lo que no cubre esta entrega

- La regresión visual no se ha corrido (el contenedor no tiene el Chromium que pide Playwright 1.64).
- El nivel 2 (`scripts/ci_local.sh`) no se ha corrido sobre `8074c236`.
- Los 9 fallos de e2e y `check-prerender` del CI vienen de `master` (se reprodujeron en `master` limpio) y
  no son de este PR.
