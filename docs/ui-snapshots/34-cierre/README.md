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
| `simulacro` | 34.6 | track09: 65 preguntas · 90 minutos, sacado del track. El examen certificante sale «todavía no disponible». |
| `examen-ruta` | 34.6 | track01, examen final: 20 preguntas · 30 minutos · se aprueba con 70 %, del backend. |
| `certificado-no-existe` | 34.6 | `/certificate/E2E-NO-EXISTE`. En local no hay certificados emitidos; es lo que ve quien abre un enlace roto. |
| `perfil-publico-desactivado` | 34.6 | `/u/<alumno>`. Los perfiles públicos son privados por defecto (24.8) y el flag global `PUBLIC_PROFILES_ENABLED` vale `False` (`backend/app/core/config.py`). Se ve el mismo «no existe» que para una cuenta inexistente, que es lo que pide 24.8. |
| `admin-sin-permiso` | 34.7 | `/admin` con un alumno: «solo para la cuenta del dueño» (34.8). El panel con datos es solo del dueño y no se captura. |
| `instructor` | 34.7 | Cuenta sin rol de creador: el aviso y «Volver al perfil». |
| `marketplace` | 34.7 | El catálogo real. «35 tracks · 12.037 preguntas» sale de `lib/catalog.ts`, que `scripts/check_docs.py` [4] compara con el banco de verdad. |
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

## Lo que estas capturas no prueban

- **El aspecto con datos de un alumno con historia.** Las cuentas son nuevas y casi todo sale vacío.
- **El panel del dueño y el de un creador.** Hace falta un rol que el e2e no se da a sí mismo.
- **El tema claro.** Su accesibilidad la mide `e2e/axe-rutas.spec.ts` en los dos temas.
