# Mapa del producto — páginas, pantallas, subvistas y dónde se especifican

Inventario único de **todo lo que existe en la app** y del documento que lo especifica.
Hasta el 2026-10-01 ningún documento enumeraba todas las pantallas (el que más nombraba
era el ledger, 15 de 31); este fichero cierra ese hueco. La fuente de verdad es el código:
`frontend/src/App.tsx` (rutas y conmutador), `frontend/src/stores/useAppStore.ts` (tipo
`Screen`) y `frontend/src/pages/`. La guarda `scripts/check_docs.py` comprueba que cada
fichero de `frontend/src/pages/` y cada ruta de `App.tsx` aparecen aquí: si añades una
pantalla sin apuntarla, el commit no pasa.

Nivel de especificación de la columna «Especificación»:
**E2** = qué muestra, cómo se comporta, estados y criterio de aceptación;
**E1** = qué es y para qué, sin detalle para construirla;
**E0** = solo mencionada (ledger, STATUS, competencia).

## 1. Rutas con URL propia (fuera de la sesión)

Se resuelven en `App()` antes de cualquier hook; no necesitan sesión salvo donde se dice.

| Ruta | Pantalla | Para qué | Especificación |
|---|---|---|---|
| `/landing` | `LandingScreen` | Portada pública, ES/EN, hero pre-renderizado | E1: `docs/design/identidad.md`, `competitive-teardown.md` |
| `/auth`, `/login`, `/register` | `AuthScreen` (modos login / register / forgot → `ForgotPasswordPage`) | Acceso, registro, recuperar contraseña, OAuth Apple/Google/GitHub, segundo paso con código si la cuenta tiene 2FA (O1.3). Patrón B (53.3): con proveedores configurados, la primera vista son sus botones y «Continuar con correo», y el formulario va en su propia vista con «Otras opciones» para volver; sin proveedores (app nativa, `/providers` caído) sale el formulario directo | E1: `docs/design/auth-hardening.md`, `docs/API.md` |
| `/reset-password?token=` | `ResetPasswordPage` | Nueva contraseña desde el correo | E0: `docs/API.md` (endpoint) |
| `/verify-email?token=&lang=` | `VerifyEmailPage` | Confirma el correo desde el enlace enviado al registrarse (0.2, PR #145). Sale en el idioma del enlace; con sesión, «Continuar» a `/` (la franja de 45.3 desaparece); sin sesión, «Iniciar sesión» a `/login?lang=` (45.4, ADR-66 E5) | E1: `docs/PLAN_CORREO_ALTA.md`, `docs/API.md` (endpoint) |
| `/delete-account` | `DeleteAccountScreen` | Borrado de cuenta (GDPR, purga a 30 días) | E1: política publicada (`legal.privacy*`, ADR-55), `RUNBOOK.md` |
| `/privacy`, `/terms`, `/refund` | `LegalScreen doc=…` | Textos legales publicados (claves i18n `legal.*`) | E1: las propias claves `legal.*` (ADR-55; los borradores, en `docs/archive/legal-borradores/`) |
| `/evidence` | `EvidenceScreen` | Cifras reales del producto | E0: ledger 38.5 |
| `/status` | `StatusPage` | Estado público del servicio | E0: ledger 22.7 |
| `/es/carrera`, `/en/career`, `/es/empresas`, `/en/enterprise` | `marketing/CareerPage`, `marketing/EnterprisePage` | **Reservadas**: título y aviso «no disponible», con `noindex` (fase 0, 2026-10-02; las rellena S6) | E0: `docs/SESIONES.md` |
| `/blog` | `marketing/BlogPage` | Lista y detalle de los artículos de `content/blog/{es,en}` (revisión 2026-10-23: ya no está vacía) | E0: `docs/SESIONES.md` |
| `/checkout?plan=&track=` | `CheckoutScreen` | Pago web con Paddle (cabeceras propias, sin COEP) | E1: ledger H.29, `docs/API.md` |
| `/admin` | `AdminScreen` (9 pestañas: metrics, users, log, security, content, ops, gdpr, revenue, economy; «Usuarios» y «Registro» exigen además 2FA, serie 44) | Panel del dueño (`role=owner`) | E2: `docs/design/admin-spec.md` |
| `/certificate/<código>`, `/verify/<código>` | `CertificateScreen` | Verificación pública de un certificado | E1: `docs/ECONOMIA.md` §11, ADR-37 |
| `/report/<código>` | `MasteryReportScreen` | Informe de dominio público comprado con 300 créditos: instantánea con fecha, «Guardar como PDF» por la impresión del navegador | E1: `docs/ECONOMIA.md` §2.3 |
| `/u/<usuario>` | `PublicProfileScreen` | Perfil público opt-in; con `PUBLIC_PROFILES_ENABLED=False` (hoy) el backend responde 404 a todos | E0: `SEGMENTOS.md`, `ECONOMIA.md` |
| `/r/<código>` | (redirección) | Guarda el código de referido y lleva a `/register` | E1: `docs/ECONOMIA.md` §3 |
| `/` | la app con sesión (§2) | — | — |
| `/_ui` | `UiKitScreen` | Muestrario de componentes, **solo en desarrollo** (`import.meta.env.DEV`) | — (herramienta interna) |

## 2. Pantallas dentro de la app (tipo `Screen`, sin URL)

Navegación inferior de 5 pestañas (design/v2): **Hoy · Rutas · Practicar · Ranking · Yo**. Las pantallas de una
sola tarea la ocultan (`IMMERSIVE_SCREENS`, `lib/immersiveScreens.ts`: quiz, prueba de nivel, exámenes, lección,
preparación, playground, proyectos y duelos). Las principales tienen URL propia (`SCREEN_PATHS`,
`lib/screenHistory.ts`: `/tracks`, `/ranking`, `/profile`, `/stats`, `/wallet`, `/catalog`); recargarla sirve el SPA
(`frontend/public/_redirects`).
Antes de Hoy, un usuario nuevo pasa por `OnboardingScreen` (una vez por usuario; desde 43.3 lo recuerda el servidor,
`onboarding_completed_at`, y no el navegador): objetivo → ruta de aprendizaje (24, agrupadas) → certificación
relacionada opcional → experiencia → prueba de nivel de 20 o «empiezo de cero» → Hoy. Desde 53.4 (patrón A) cada paso es una
`QuestionCard`: barra por segmentos, baldosas que son botones con `aria-pressed`, teclas 1–9 y «Volver» sin perder lo elegido.

Mientras la cuenta no tenga el correo verificado, todas las pantallas con sesión muestran arriba la franja
`VerifyEmailBanner` (45.3, ADR-66 E4): «Te enviamos un enlace a fe***@gmail.com», «Reenviar» (endpoint público
`/auth/resend-verification`, 60 s entre envíos) y × (la oculta durante la sesión del navegador). No bloquea nada (E3).

| `Screen` | Pantalla | Se llega desde | Subvistas | Especificación |
|---|---|---|---|---|
| `home` | `HomeScreen` | pestaña Hoy | «Tu ruta» con «Cambiar»; «Hoy toca»: una sola acción (repaso vencido → palanca de la certificación → siguiente lección → práctica, `lib/todayAction.ts`); «Tu estado» en una línea con el detalle plegado (recuentos, barra y resumen por dominio o módulo); tira de racha y misiones. Todo de la ruta activa (43.4). ADR-75, 2026-10-26 | E2: `design/v2/brief-msg1.md` |
| `tracks` | `TracksScreen` | pestaña Rutas, filas de «Tus rutas» | catálogo (filtros Todas / Aprender / Certificaciones y buscador por nombre en ES y EN, sin mayúsculas ni tildes, 53.5) y detalle (vistas Camino por skill —la de entrada desde 47.4; desde 53.5 es una lista de filas, no un zigzag— / Currículo / Glosario; en cada módulo disponible, la prueba para saltarlo si el backend puede montarla, O1.4) | E2: `design/v2/brief-msg2.md` §A–B |
| `lesson` | `LessonScreen` | «Aprender», una habilidad en Rutas | pasos de texto + paso de ejemplo | E2: `design/v2/brief-msg2.md` §C |
| `practice` | `PracticeScreen` | pestaña Practicar (47.5) | práctica adaptativa, repaso, simulacro (solo ruta de certificación), duelo | E0: `docs/PLAN_UI_AVANZADA.md` §8 |
| `quiz` | `QuizScreen` | Practicar → «Práctica adaptativa» o «Repaso», «Practicar» en Rutas | pregunta, ejecución de código, feedback, tutor («¿Por qué?», con etiqueta de IA y «Reportar esta explicación»; se apaga en Ajustes), «Reportar un problema» con la pregunta | E2: `design/v2/brief-msg2.md` §D |
| `placement` | `PlacementScreen` | «¿Ya sabes algo de esto?» en el detalle de ruta, la oferta al entrar en una ruta sin práctica y el onboarding | intro, cargando, test, resultado, error | E0: ledger |
| `readiness` | `ReadinessScreen` | «Preparación para la certificación» | arco + dominios por estado en una barra de bandas (`BandBar`, 47.4) | E2: `design/v2/brief-msg2.md` §E |
| `mockexam` | `MockExamScreen` | «Simulacro de examen» | modos simulacro / certificador; fases intro, en curso, corrigiendo, resultado | E2: `design/v2/brief-msg2.md` §F |
| `trackexam` | `TrackExamScreen` | «Examen final del curso» | intro, examen, resultado; admite `test_out` de módulo, que lanza el detalle de ruta en Rutas | E2: `design/v2/brief-msg2.md` §F |
| `league` | `LeagueScreen` | pestaña Ranking | pestañas Liga / Duelos (`RankingTabs`) | E1: `docs/API.md` (league) |
| `duels` | `DuelScreen` | pestaña Ranking → Duelos | lista (nombre de la habilidad, no su id), reto (rival + habilidad practicada o al azar entre las practicadas), jugando, resultado. Un duelo no da XP | E0: ledger 3.1 |
| `profile` | `ProfileScreen` | pestaña Yo | ajustes (incluida la verificación en dos pasos: alta con QR, desactivar con código), plan y cancelación, plan ganado con referidos y hasta cuándo (ADR-57), tema, idioma, accesos a Stats/Cartera/Instructor/Admin | E1: `design/v2/brief-msg1.md` (nav) |
| `stats` | `StatsScreen` | Yo → Estadísticas | resumen y progreso | E0: ledger |
| `wallet` | `WalletScreen` | Yo → Cartera | saldo, fuentes y gastos que lista `/economy/prices`, canje de códigos; «Invitar amigos» solo si el referido figura como fuente (desde ADR-57, sí). Sin lista de movimientos | E1: `docs/ECONOMIA.md` §2–5 |
| `instructor` | `InstructorScreen` | Yo → Instructor (solo con `can_create_courses`; la venta sigue cerrada con `INSTRUCTOR_MARKETPLACE_ENABLED=False`) | panel del instructor | E1: `docs/MARKETPLACE.md` §4 |
| `marketplace` | `MarketplaceScreen` | Yo → Marketplace; deslizar a la izquierda en móvil | catálogo con filtros Todos / Aprender / Certificación | E1: `docs/MARKETPLACE.md` |
| `playground` | `PlaygroundScreen` | «Probar este código» en la lección; libre, desde Rutas (43.7: ya no sale de Hoy) | editor Python / SQL / JS | E0: CHANGELOG (serie 19) |
| `projects` | `ProjectScreen` | Rutas → detalle de la ruta → «Proyectos de esta ruta», solo si la ruta tiene proyectos (ADR-65 D8; Hoy ya no lo abre, ADR-75; 0 en `content/`) | proyecto multi-paso, pasa / falla | E0: CHANGELOG |
| `admin` | `AdminScreen` | Yo → Admin (solo owner) | las 9 pestañas de `/admin`: buscar usuarios, su ficha y las acciones de soporte con motivo (44.3) | E2: `docs/design/admin-spec.md` |

Total: las **filas de la tabla §1** (agrupadas; contadas el 2026-10-23, `App()` resuelve 21 rutas exactas, los
prefijos `/r/`, `/u/`, `/verify/`, `/certificate/` y `/report/`, y las 6 de `STANDALONE_DOC`, con `/_ui` solo en desarrollo),
**18 pantallas** del tipo `Screen` más el onboarding, **33 ficheros** en `frontend/src/pages/`.

## 3. API

174 operaciones en el OpenAPI local (`app.openapi()`, 2026-10-16; 148 el 2026-10-01 + `POST
/billing/paddle/cancel`, que llegó con el #64). `docs/API.md` documenta todas salvo `GET /`
(la raíz). Comprobación: comparar `/api/v1/openapi.json` con los `MÉTODO /ruta` de API.md.

## 4. Contenido

Cifras con `python scripts/catalog_coverage.py` (no se copian aquí para que no envejezcan).
El 2026-10-01: 45 rutas en el plan, 24 construidas, 2 en cuarentena, 19 planificadas; 0 en la
forma de ADR-54. Pendiente en las construidas: 261 habilidades, 261 lecciones, 266 términos y
2.610 preguntas.

## 5. Huecos

### 5.1 Prometido en un documento y sin código (comprobado el 2026-10-01)

Búsqueda en `frontend/src` y `backend/app` (sin tests) y en las claves i18n ES.

| Qué | Dónde se promete | Estado del código |
|---|---|---|
| Panel B2B / equipos | `docs/legal/b2b_pilot_offer_*.md`, ledger 24.9 | no existe |
| `/blog`, `/compare`, `/pricing` | ledger 26.9, 27.10; `archive/SPEC_WEB.md` | `/blog` existe (lista y detalle de `content/blog/`); las otras dos no existen |
| Sign in with Apple | ADR-13 (obligatorio antes de App Store) | código hecho (19.2: `oauth.py`, botón en `AuthScreen`), oculto hasta que el servidor tenga sus cuatro variables (H.2) |
| Comunidad y grupos de estudio | ledger 40.7–40.8 | no existe |
| Widgets interactivos, tutor por voz | ledger 40.1–40.6 | no existe |
| Vídeos | ledger 18.9 | no existe |
| Créditos por proyecto entregado (200) y por simulacro aprobado (150) | `docs/ECONOMIA.md` §2.2 | **no se pagan**: el paso de proyecto lo da por bueno el navegador (`passed` del cliente) y el simulacro no tiene nota de corte. Los demás grifos de aprendizaje sí (`services/learning_rewards.py`, 2026-10-02) |
| Antifraude por dispositivo/IP (1 activación cada 30 días) | `docs/ECONOMIA.md` §3.5 | el código existe (`check_device_rate_limit`), pero el frontend no manda `X-Device-Fingerprint`: no corre. La huella puede caer en el art. 5(3) de ePrivacy (consentimiento); se enciende cuando lo diga la revisión legal (ADR-58) |
| Clawback de referidos automático (reembolso, baneo) | `docs/ECONOMIA.md` §3.5 | el clawback existe como acción de admin (Admin → Economía → Referidos, 2026-10-02); **nada lo dispara solo**: no hay flujo de baneo, y un reembolso del referido no está ligado a su activación |

### 5.2 Existe y no tiene especificación (E0 en §1–§2)

`ResetPasswordPage`, `EvidenceScreen`, `StatusPage`, `PublicProfileScreen`, `PlacementScreen`,
`DuelScreen`, `StatsScreen`, `PlaygroundScreen`, `ProjectScreen`: solo menciones. Si una de
ellas se rehace, su especificación se escribe aquí o en un brief antes de tocar el código.

### 5.3 Contradicciones comprobadas

- ~~Reparto del marketplace 70 % frente a 80 %~~ — **resuelta el 2026-10-02:** el kit de
  reclutamiento ES/EN, `MARKETPLACE.md` y `API.md` dicen ya 80/20, como ADR-41 y el código
  (`payment_service.INSTRUCTOR_SHARE = 0.80`). ADR-29 (70/30) queda como historia, enmendada
  por ADR-41.


## Addendum — capacidades transversales D01–D15 — 2026-11-29

El mapa de páginas y rutas se complementa con `WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`, que describe quince dominios de capacidad que pueden atravesar varias pantallas y servicios. Una pantalla no es evidencia de una capacidad completa: mapear journeys, backend, contratos, datos, accesibilidad, estados de error y pruebas. Este catálogo no altera las rutas existentes ni autoriza nuevas páginas por defecto.
