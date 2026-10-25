# 34.6 y 34.7 — capturas ES/EN a 390 y 1280 px (2026-10-24)

Las genera `frontend/e2e/capturas-34-cierre.spec.ts`:

- un alumno recién registrado por prueba (un idioma y un ancho cada una);
- backend local real: Postgres 16, `whetzy_e2e`, `ENVIRONMENT=test`;
- Chromium 1194 del entorno, tema oscuro (el de por defecto).

**No se simula ninguna respuesta** (sin `page.route`).

Nombre de fichero: `<pantalla>-<idioma>-<ancho>.png`. Hay 16 pantallas × 2 idiomas × 2 anchos = 64 capturas.

## Qué sale y por qué

| Pantalla | Fila | Estado que se ve |
|---|---|---|
| `perfil` | 34.6 | Alumno nuevo: nivel 1, 0 XP, racha 0. Avisa de que falta verificar el correo (el e2e no lo verifica). |
| `stats` | 34.6 | Sin respuestas: 0 XP, 0 preguntas, «35 rutas sin empezar». |
| `liga` | 34.6 | Liga Bronce de la semana con las cuentas que haya en la base local. Son otros alumnos de e2e («Ada», «Encuesta»…), no nombres inventados. |
| `duelo` | 34.6 | «Sin duelos activos». |
| `preparacion` | 34.6 | track09 (PCEP): «Evidencia insuficiente», sin % (ADR-60). La palanca cita el peso oficial del dominio en el examen. |
| `simulacro` | 34.6 | track09, abierto con «Hacer simulacro ahora» de Preparación: 30 preguntas · 40 minutos, los de `content/curriculum/tracks.json` (PCEP-30-02). El examen certificante sale «todavía no disponible». |
| `examen-ruta` | 34.6 | track01, examen final: 50 preguntas · 75 minutos · se aprueba con 70 %, de `GET /exams/track/track01/blueprint` (`backend/app/services/track_exam.py`: 52 skills con tope de 50 preguntas, 90 s por pregunta, 70 % por defecto). |
| `certificado-no-existe` | 34.6 | `/certificate/E2E-NO-EXISTE`. En local no hay certificados emitidos; es lo que ve quien abre un enlace roto. |
| `perfil-publico-desactivado` | 34.6 | `/u/<alumno>`. Los perfiles públicos son privados por defecto (24.8) y el flag global `PUBLIC_PROFILES_ENABLED` vale `False` (`backend/app/core/config.py`). Se ve el mismo «no existe» que para una cuenta inexistente, que es lo que pide 24.8. |
| `admin-sin-permiso` | 34.7 | `/admin` con un alumno: «solo para la cuenta del dueño» (34.8). El panel con datos es solo del dueño y no se captura. |
| `instructor` | 34.7 | Cuenta sin rol de creador: el aviso y «Volver al perfil». |
| `marketplace` | 34.7 | El catálogo real. «35 rutas · 12.037 preguntas» lo cuenta la pantalla con lo que devuelve `GET /content/tracks` (número de rutas y suma de `total_questions`); en la base `whetzy_e2e` hay 35 rutas y 12.037 preguntas. Guarda: `src/test/marketplace.resumen.test.tsx`. |
| `legal-privacidad`, `legal-terminos` | 34.7 | Textos publicados (ADR-55). |
| `evidencia` | 34.7 | Cifras del benchmark. |
| `borrar-cuenta` | 34.7 | Formulario de borrado. |

## «Sin datos inventados en pantallas conectadas» (criterio de 34.6/34.7)

Búsqueda hecha el 2026-10-24 sobre las 15 pantallas de los dos bloques y sus componentes:

- `pages/{Profile,Stats,League,Duel,Readiness,MockExam,TrackExam,Certificate,PublicProfile,Admin,Instructor,Marketplace,Legal,Evidence,DeleteAccount}Screen.tsx`;
- `components/{instructor,profile,certificate,readiness,exam}/*.tsx`.

**1. Literales numéricos en el texto del JSX** (`>[^<{]*\b[0-9]{2,}[^<]*<`). Salen dos sitios, y los dos son reales:

- **Evidencia: 0.7983, 0.8294 y +0.031.** Son `test_auc` de BKT y de DKT en `docs/ml/kt-benchmark.json`; la diferencia es 0,0311.
- **Instructor, reparto 80 % / 20 %.** Es el de ADR-41 y coincide con `INSTRUCTOR_SHARE = Decimal("0.80")` en `backend/app/services/payment_service.py`.

**2. Datos de muestra** (`mock|fake|sample|dummy|demo|lorem` y nombres propios). No hay ninguno; solo aparecen nombres de clases y de claves.

**3. Cifras en los textos i18n ES y EN de esas pantallas** (sin contar `{{variables}}`). Son reglas, precios o mediciones, no datos de un alumno:

- precios de ADR-41/49;
- créditos de referidos 200/300 (`REFERRAL_WELCOME_CREDITS` y `REFERRAL_CREDITS` en `backend/app/services/economy.py`);
- umbrales del 80 % y del 95 %;
- `acc 0,7281 / 0,7563` y `39.200 predicciones`, que coinciden con `test_acc` y `n_test_predictions` del mismo benchmark.

Resultado: **ningún dato de alumno inventado** en estas pantallas.

## Corrección (2026-10-25)

La versión del 2026-10-24 de este README decía que el simulacro mostraba «65 preguntas · 90 minutos,
sacado del track» y el examen de ruta «20 preguntas · 30 minutos · 70 %, del backend». **Las dos
filas eran falsas** y las escribí leyendo la captura sin cruzarla con la fuente: track09 es 30 · 40 y
el final de track01 es 50 · 75 · 70. Lo encontró el verificador adversario de 34.6.

No era solo el README: era un fallo del producto que la búsqueda de arriba no cazó, porque las cifras
no estaban en el JSX sino en los **valores por defecto del store** (`stores/useAppStore.ts`: 65 · 90
para el simulacro y 20 · 30 · 70 para el examen de ruta). Cualquier entrada sin cifras —una
Preparación cuyo track aún no había cargado, o la propia prueba de capturas, que ponía la pantalla a
pelo— las pintaba como si fueran del examen. Arreglo:

- el store ya no trae cifras: valen `null` hasta que alguien pasa las del track;
- el Simulacro sin formato no pinta la línea de cifras;
- el Examen de ruta sin cifras pide las suyas al backend (`trackBlueprint` / `testOutBlueprint`);
- `TracksScreen` deja de caer en 65 · 90;
- guarda: `src/test/examenes.cifrasReales.test.tsx`, comprobada en rojo con el valor por defecto
  devuelto a 65 y con la petición al backend quitada;
- la prueba de capturas abre el simulacro desde Preparación, como el alumno.

Se regeneraron solo las 8 capturas `simulacro-*` y `examen-ruta-*`.

**Segunda corrección (2026-10-25, verificador adversario de 34.7).** La fila de `marketplace` decía que
«35 tracks · 12.037 preguntas» salía de `lib/catalog.ts` y que la vigilaba `check_docs` [4]. **Era
falso**: `MarketplaceScreen.tsx` no importa `lib/catalog.ts`; cuenta las rutas y suma las preguntas de
`/content/tracks`. La cifra era real (la de la base), pero la procedencia estaba mal y ninguna guarda la
vigilaba. Quien sí usa `lib/catalog.ts` es Evidencia («Dónde vamos por detrás»), y esa sí la compara
`check_docs` [4]. Además, en español decía «tracks»; ahora dice «rutas», con singular («1 ruta»), como
el resto de la app. Guarda nueva `src/test/marketplace.resumen.test.tsx`: en rojo con el texto anterior
y con el recuento cambiado por una constante. Se regeneraron solo `marketplace-es-*`; en
`evidencia-es-*` la frase cambiada queda por debajo de lo que entra en la captura.

## Lo que estas capturas no prueban

- **El aspecto con datos de un alumno con historia.** Las cuentas son nuevas y casi todo sale vacío.
- **El panel del dueño y el de un creador.** Hace falta un rol que el e2e no se da a sí mismo.
- **El tema claro.** Su accesibilidad la mide `e2e/axe-rutas.spec.ts` en los dos temas.
