> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Mapa del frontend

Raíz: `frontend/`. En las citas del informe, `FE/` = `frontend/`.

## Diagrama 3 — Cómo se pinta una pantalla

```mermaid
flowchart TD
    M["main.tsx<br/>captureAttribution, i18n, Zustand"] --> APP["App.tsx<br/>enrutado manual por pathname<br/>lazy por pantalla"]
    APP --> G{"Guardas<br/>sesión, onboarding, canSell, rol"}
    G --> PG["pages/*Screen.tsx"]
    PG --> CMP["components/* + styles/design-tokens.css<br/>tokens --le-*"]
    PG --> API["services/api.ts"]
    API --> BE["/api/v1"]
    PG --> ST["stores Zustand"]
    PG --> I18N["i18n/es y en<br/>namespaces por rol"]
    PG --> NAT["Capacitor: lib/billing, push, haptics"]
```

## 1. Stack y versiones (rangos de `FE/package.json`, no versiones instaladas)

| Pieza | Versión declarada | Línea |
|---|---|---|
| React / react-dom | ^19.3.1 | :47, :48 |
| Vite | ^6.4.5 | :72 |
| TypeScript | 7.0 | :71 |
| Vitest / jsdom | ^4.1.11 / ^30.1.3 | :73 / :69 |
| Playwright (`@playwright/test`) | ^1.64.1 | :59 |
| Capacitor core / cli / android / ios | ^8.5.3 (todos) | :29 / :28 / :26 / :31 |
| zustand | ^5.0.16 | :52 |
| react-i18next / i18next | ^17.1.9 / ^26.5.11 | :49 / :43 |
| framer-motion | ^13.5.1 | :42 |
| Monaco, Pyodide, sql.js, idb | ^0.57.0 / 0.29.5 / ^1.15.2 / ^8.0.4 | :40 (monaco-editor :45), :46, :51, :44 |
| react-router-dom | ^7.18.4 (declarado, sin uso en `src/`) | :50 |
| @tanstack/react-query | ^5.105.0 (declarado, 0 importaciones en `src/`) | :41 |
| oxlint / testing-library | ^1.89.0 / ^16.3.3 | :70 / :61 |

Motor: Node `>=20.19.0` (`package.json:7`; `.nvmrc` fija 20.19.0). Scripts: `package.json:9-24`.

## 2. Estructura de `src/` (recuentos con `find`)

- Raíz (5): `App.tsx` (642 líneas), `main.tsx`, `i18n.ts`, `theme.ts`, `sw-register.ts`.
- `components/` (177 ficheros, 94 `.tsx`), 14 subcarpetas:
  - `common/` 76 (41 tsx + 35 css): Button, Card, Modal, Sheet, Toast, QuestionCard, Segmented, Switch, ProgressBar, EmptyState, ErrorState, Podium, RingGauge, etc.
  - `quiz/` 21, `admin/` 18, `command/` 10 (Command Center, Dock, Launcher, DeskWindow), `instructor/` 10, `layout/` 10 (TopBar, BottomNav, SettingsPopover), `profile/` 5, `home/` 8, `tracks/` 4, `readiness/` 4, `landing/` 4, `certificate/` 2, `exam/` 2, `social/` 3.
- `pages/`: 65 ficheros directos (34 `.tsx` más módulos CSS) y `pages/marketing/` (8).
- `hooks/` 13. `services/` 3 (`api.ts` 2120 líneas, `offlineQueue.ts`, `playgroundDb.ts`). `stores/` 1 (`useAppStore.ts`).
- `lib/` 36 ficheros más `lib/billing/index.ts`: lógica de dominio (`evidenceBand.ts`, `fxLevel.ts`, `screenHistory.ts`, `paddle.ts`, `billing/`, etc.).
- `widgets/` 3 directos (registry, checkers, css) y 3 subcarpetas (`binarySearch`, `cidr`, `sqlJoin`), 2 ficheros cada una.
- `i18n/{es,en}/` 7 JSON por idioma. `styles/` 2 (`design-tokens.css` 491 líneas, `global.css` 275). `entry-server/landingEntry.tsx` (solo prerender). `test/` 283 ficheros `*.test.*` más fixtures.

## 3. Enrutado

No hay React Router en uso: `react-router-dom` no se importa. El enrutado es manual en `App.tsx`:

- `App()` lee `window.location.pathname` en cada render (`App.tsx:246`) y lo compara con ramas `if (path === ...)`. Las rutas públicas y standalone se resuelven **antes** de cualquier sesión:
  - `/landing` (253), `/checkout` (268, solo si `canSell()`), `/status` (272), `/es/carrera`, `/en/career`, `/es/empresas`, `/en/enterprise` (275-278, stubs `noindex`), `/blog` (279), `/_ui` (281, solo `import.meta.env.DEV`, línea 112).
  - `/r/<código>` guarda `whetzy_ref` y redirige a `/register` (283-294).
  - `/auth`, `/login`, `/register` (296), `/reset-password` (297), `/verify-email` (305).
  - Mapa `STANDALONE_DOC` (117-124) para `/delete-account`, `/privacy`, `/terms`, `/refund`, `/evidence`, `/landing` (314).
  - `/certificate/<c>` y `/verify/<c>` (318-323), `/report/<c>` (324), `/u/<handle>` (327).
- Sesión: `authState` = `checking | retrying | unauthed | authed` (`App.tsx`, bloque de hidratación). `hydrateFromApi()` llama a `/auth/me` (`stores/useAppStore.ts`). Un 401 definitivo hace `logout()`. La ruta `/admin` ya no devuelve UI antes de esta máquina: tras `authed`, `AdminRoute` exige `user.isOwner`; usuarios anónimos ven AuthScreen y roles no-owner reciben denegación sin montar CommandCenter. La guarda visual es adicional: cada API admin sigue exigiendo Owner + 2FA en backend. `useScreenHistory` se desactiva en `/admin` para conservar esa URL durante la hidratación.
  - `unauthed`: `/` muestra `LandingPage` (487-489), el resto `AuthScreen` (492).
  - `authed` sin onboarding: `renderScreen()` (511-568) según `currentScreen` del store. `default` = Home (566).
- Pantallas autenticadas sin URL propia: el store guarda `currentScreen`, y `lib/screenHistory.ts:26-35` (`SCREEN_PATHS`) asigna URL solo a `/`, `/tracks`, `/practice`, `/ranking`, `/profile`, `/stats`, `/wallet`, `/catalog`. El resto (quiz, lesson, mockexam, trackexam, readiness, placement, duels...) no tiene URL.
- Las ramas por path de 253 a 329 están antes de los hooks de `App` (`useAppStore` en 331-349, `useRef` en 363, `useEffect` en 351). El comentario de `App.tsx:315-317` dice que los returns van por encima de todos los hooks. El orden de hooks es estable mientras la URL no cambie a una ruta de retorno temprano, y `screenHistory` solo empuja rutas de `SCREEN_PATHS`. No reproducido.
- Transiciones: `framer-motion` con `AnimatePresence` (584-595). Gestos de swipe bloqueados en pantallas inmersivas (`lib/immersiveScreens.ts:10`).

## 4. Estado global

Un único store: `useAppStore` (`stores/useAppStore.ts:283`), `create` de zustand con `persist` (284), clave de almacenamiento `learning-engine-store` (441), `version: 3` (447) con migraciones (448-456).

- Slices (interfaz en 82-187): `currentScreen`/`previousScreen` (84-86, no persistidos), `user` (89, perfil con plan, rol, `onboardingCompleted`, `language`, etc.), `quiz` y `quizRun` (96-107), `mockExam*` (110-114), `trackExam*` (119-129), `lessonSkillId` (131), `readinessTrackId` (135), `placementTrackId` (138), `selectedTrackId`/`activeTrackId` (143-152), `projectsTrackId` (155), `playgroundSeed` (159), `lessonReturn` (162), `missions` (166), `language` (170), `soundEnabled`/`soundChosen` (172-175), `aiExplanations` (178), `hapticEnabled` (180), `fxLevel` (183), `streakShieldAt` (186).
- Persistido (`partialize`, 457-468): `user`, `language`, `soundEnabled`, `soundChosen`, `aiExplanations`, `hapticEnabled`, `fxLevel`, `missions`, `selectedTrackId`, `activeTrackId`.
- Usuario por defecto `DEFAULT_USER_ID = 'demo-user'` (227-257). `App.tsx:457-462` lo usa para volver a la pantalla de login cuando el store se resetea.
- Fuera del store, `localStorage`/`sessionStorage`: `whetzy_onboarded_<id>` (App.tsx:201, 470), `whetzy_ref` (286), `whetzy_next` en sessionStorage (214-221), `whetzy_lang` (i18n.ts:35, 69), `whetzy_theme` (theme.ts:6), `whetzy_session_bridge` en sessionStorage (api.ts:130). IndexedDB: `whetzy_offline` (`services/offlineQueue.ts`) y la cola de playground (`services/playgroundDb.ts`, idb).

## 5. Capa de API (`services/api.ts`, 2120 líneas)

- Base: `BASE_URL = VITE_API_URL || '/api/v1'` (54). En producción `VITE_API_URL=https://api.whetzy.com/api/v1` (`FE/.env.production:19`); en dev, Vite hace proxy de `/api` a `127.0.0.1:8000` (`vite.config.ts:462`).
- `request<T>()` (249-306): `fetch` con `credentials: 'include'` (255) y `Authorization: Bearer` solo si hay token de puente (192-196, 254).
- Errores: `ApiError(message, status, detail)` (20-34). `esTransitorio` = sin red o status ≥ 500 (37-39). Un fallo de red se convierte en `ApiError('Network error', null)` (257-267). `detail` estructurado (cupo Free 429) en 44-52 y 277-300.
- 401: una única renovación compartida (`tryRefresh`, 218-225) y reintento (269-272). Si falla, `onSessionExpired` (273) y `ApiError 401`. `App.tsx:444-447` suscribe ese callback a `signOut`.
- 403 `'Inactive user'` (no en `/auth/logout`) también dispara `onSessionExpired` (296-298). 204 devuelve `undefined` (304).
- Cookies: el backend emite cookies HttpOnly. `whetzy_logged_in` solo es legible en el mismo dominio (72-90) y la app no decide por ella (comentario 391-396). Puente de Safari/cookies bloqueadas (116-190): tras el login, `bridgeIfCookiesBlocked` (177-190) guarda los tokens en `sessionStorage`. Limpieza de tokens antiguos de `localStorage` (61-70). `logout()` (97-114) con `retry=false` para evitar bucles.
- CSRF: no hay token CSRF en el frontend (grep vacío en `src/`). La protección es del servidor y la menciona la suite e2e: `e2e/gamification.spec.ts:59`, `e2e/duel.spec.ts:103`, `e2e/primer-minuto.spec.ts:60` (exige Origin permitido). CSP con `connect-src` a `api.whetzy.com`: `public/_headers:9`.
- Clientes agrupados (28, `export const`): `auth` 388, `quiz` 621, `progress` 774, `glossary` 806, `lessonsApi` 827, `placement` 880, `tutor` 961, `masteryReports` 1036, `adminEconomy` 1063, `economy` 1084, `reports` 1120, `league` 1130, `gamification` 1143, `duels` 1228, `content` 1274, `exams` 1406, `certificates` 1541, `instructor` 1598, `projects` 1687, `clientEvents` 1755, `moderation` 1777, `privacy` 1789, `billing` 1809, `profiles` 1863, `adminStudio` 2036, `adminData` 2042, `adminModeration` 2090, `adminUsers` 2104. OAuth: `window.location.href` a `/auth/oauth/<provider>/start` (476). Login usa `fetch` directo (402).

## 6. i18n

- `src/i18n.ts`: siete namespaces por idioma en `src/i18n/{es,en}/`: `common`, `producto`, `contenido`, `motor`, `legal`, `marketing`, `instructor`. Carga en `resources` (42-60). `ROLE_NAMESPACES` (21) = `producto, contenido, motor, legal, marketing`. `instructor` **no** está en esa lista ni se importa en `i18n.ts`.
- Idioma inicial (`detectLanguage`, 25-40): `whetzy_lang` y si no el navegador; fuera del navegador, `'es'` (33). `fallbackLng: 'es'` (64). `escapeValue: false` (65).
- Cambio de idioma:
  - Con sesión, `SettingsPopover.tsx:70-73` hace `updateUser({language})`, `auth.updateMe` e `i18n.changeLanguage`.
  - `ProfileScreen.tsx:145-146` igual.
  - Sin sesión, `AuthScreen.tsx:167` cambia solo `i18n` (y el store `setLanguage`).
  - `App.tsx:351-354` aplica `user.language` a i18n y a `<html lang>`. El store `setLanguage` (`useAppStore.ts:425`) actualiza solo `language`, y `App` lee `user.language` (`App.tsx:347`).
  - `i18n.ts:68-70` persiste `whetzy_lang` en cada `languageChanged`.
- Paridad (`src/test/i18n.parity.test.ts`, 26-80): mismas claves ES/EN, ningún valor vacío, placeholders de interpolación iguales, mismos ficheros en ambos idiomas, y cada namespace de `ROLE_NAMESPACES` registrado en el loader. `i18n.cobertura.test.ts:95-119`: toda clave de pantalla alcanzable existe en ambos idiomas y ninguna cadena inglesa se copió del español.
- `common.json:1183` contiene un bloque `instructor` y `CourseTab.tsx:18,61` usa `t('instructor.common.error')` sin namespace, así que esas claves resuelven en `common`. `instructor.json` existe en ambos idiomas y no se importa.

## 7. Sistema de diseño

- Tokens `--le-*` en `styles/design-tokens.css`: tema oscuro por defecto en `:root` (línea 1) y claro en `:root[data-theme="light"]` (366). `theme.ts:28` fija `'dark'` como preferencia por defecto y `theme.ts:43` escribe `data-theme`. Secciones: color y marca (1-95), superficies (96-134), neón (135-160), tipografía (183-229), espaciado (246), bordes y sombras (259-279), transiciones (285), z-index (305), colores de terceros y editor fijo (314-355).
- Componentes comunes en `components/common/` (41 tsx). Ejemplo: `Button.tsx:5-6` define variantes `primary|secondary|ghost|danger|success|text` y tamaños `xs…xl`.
- Guardas en `src/test/` (lo que hacen cumplir):
  - `tokens.noLiterals.test.ts:35`: sin hex literales en `.module.css`. Las 3 menciones de hex en CSS son comentarios (`Badge.module.css:19`, `PlaygroundScreen.module.css:121`, `ProjectScreen.module.css:277`).
  - `tokens.noHexFallback.test.ts:32`: sin `var(--x, #hex)` en `src/`. `tokens.noRgba.test.ts`.
  - `tipografia.tokens.test.ts:99`: R1-R6 (`font-size`, `line-height`, `letter-spacing` solo con tokens, sin `font:` con literales). Excepciones en `tipografia.excepciones.json`, y una excepción que ya no casa también falla.
  - `button.listaBlanca.test.ts:122`: un `<button>` a mano solo se permite si está en `PROPIOS` (16) con su motivo. Cualquier otro falla.
  - `css.soloModulos.test.ts:29`: ningún componente importa hojas globales fuera de la lista.
  - `cssVarsDefinidas.test.ts:54`: todo `var(--x)` está definido.
  - `tokens.contraste.test.ts:80`, `tokens.neon.test.ts:28`, `tokens.sinColorDeTracks.test.ts`, `tokens.superficies.test.ts`, `tokens.v2.test.ts`, `tokens.duo.test.ts`.

## 8. Pantallas por dominio (ruta → propósito)

Asignación por dominio hecha a partir del nombre y de los comentarios del código.

- **Aprender:** `HomeScreen` (`/`, Hoy); `TracksScreen` (`/tracks`, catálogo de rutas); `LessonScreen` (`lesson`, sin URL); `QuizScreen` (`quiz`, inmersiva, Monaco en lazy); `PracticeScreen` (`/practice`); `PlaygroundScreen` (`playground`); `ProjectScreen` (`projects`); `PlacementScreen` (`placement`, prueba de nivel CAT); `StatsScreen` (`/stats`); `LeagueScreen` (`/ranking`); `DuelScreen` (`duels`); `MarketplaceScreen` (`/catalog`); `WalletScreen` (`/wallet`); `ProfileScreen` (`/profile`); `OnboardingScreen` (previa a la app).
- **Certificación:** `MockExamScreen` (`mockexam`, simulacro); `TrackExamScreen` (`trackexam`, examen final y test-out); `ReadinessScreen` (`readiness`); `CertificateScreen` (`/certificate/<c>`, `/verify/<c>`, verificación pública); `MasteryReportScreen` (`/report/<c>`, informe público); `EvidenceScreen` (`/evidence`).
- **Cuenta y sesión:** `AuthScreen` (`/auth`, `/login`, `/register`; incluye `ForgotPasswordPage` en modo `forgot`, `AuthScreen.tsx:5, 220`); `ResetPasswordPage` (`/reset-password`); `VerifyEmailPage` (`/verify-email`); `DeleteAccountScreen` (`/delete-account`); `CheckoutScreen` (`/checkout`, Paddle en web); `PublicProfileScreen` (`/u/<handle>`); `LegalScreen` (`/privacy`, `/terms`, `/refund`); `StatusPage` (`/status`).
- **Admin / instructor:** `AdminRoute` protege `/admin` y `currentScreen=admin` tras `/auth/me`; exige `user.isOwner` antes de montar `AdminScreen`/Command Center (`components/command/*`), mientras el backend mantiene Owner + 2FA. `InstructorScreen` comprueba `canCreateCourses` incluso si se llega por estado interno/deep link; `UiKitScreen` (`/_ui`) solo existe en dev.
- **Marketing / portada:** `LandingScreen` (`/landing` y `/` sin sesión, `App.tsx:487`; prerender en build); `CareerPage` (`/es/carrera`, `/en/career`; stub `noindex` con texto honesto); `EnterprisePage` (`/es/empresas`, `/en/enterprise`; stub `noindex`); `BlogPage` (`/blog`, Markdown de `content/blog`).

## 9. Capas nativas (Capacitor)

- `capacitor.config.ts`: `appId: 'app.whetzy'` (4), `webDir: 'dist'` (6), `hostname: 'app.whetzy.com'` (17, con comentario sobre CORS y loopback en 9-16), plugins SplashScreen, StatusBar, Keyboard, PushNotifications (19-37), iOS (38-42), Android con `allowMixedContent: false` (43-46).
- `android/app/src/main/java/app/whetzy/MainActivity.java`; el resto de la carpeta es el proyecto Gradle. `ios/App/` (`AppDelegate.swift`, `SceneDelegate.swift`, `PrivacyInfo.xcprivacy`, `CapApp-SPM`).
- Diferencias web/nativa en el código:
  - `App.tsx:249` (`native = Capacitor.isNativePlatform()`): sin landing de marketing (253, 314, 487); sin sesión, `/` va a login.
  - `lib/billing/index.ts:20`: `'store'` en nativa y `'web'` (Paddle) en navegador.
  - `lib/screenHistory.ts:145-147`: botón «atrás» de Android vía `@capacitor/app`, instalado desde `main.tsx:27`.
  - `lib/feedbackFx.ts:90-97`: háptica con `@capacitor/haptics` en nativa.
  - `pages/WalletScreen.tsx:35` y `pages/AuthScreen.tsx:153`: comportamiento propio en nativa.
  - `hooks/usePushNotifications.ts:69`.

## 10. Estrategia de pruebas

- **Vitest** (`vitest.config.ts`): jsdom (17), `globals`, `setupFiles: ./src/test/setup.ts` (20), exclusión de `e2e/` y `e2e-prod/` (30). Cobertura v8 solo sobre `src/hooks/**` y `src/services/**` (31-37), umbrales 70/70/60. `npm test` = `vitest run`. Ficheros: 283 `*.test.*` en `src/test/`.
- **Playwright e2e** (`playwright.config.ts`): proyectos `chromium` (29; excluye visual y tienda-capturas) y `entre-sitios` (42; puerto 5198, cookies de terceros bloqueadas). Servidores: uvicorn `:8000` (60), Vite `:5199` (90) y `:5198` (97), salvo que `E2E_BASE_URL` esté definido. 65 specs en `e2e/` y 1 en `e2e-prod/` (`ttfq.spec.ts`).
- **Regresión visual** (`playwright.visual.config.ts`): solo `visual.spec.ts` (19), servidor Vite `:5197` (31, 39), sin backend (API simulada con `page.route`). Matriz en `e2e/visual.spec.ts:217-442` (36 pantallas) × `es/en` × `dark/light` × `390/1280` (444-448) = **288 capturas**. Baselines en `e2e/__screenshots__/linux/` (288 ficheros). Tolerancia `maxDiffPixelRatio: 0.002` (29). Con `WHETZY_VISUAL_AXE=1` pasa axe (`visual.spec.ts:483`).

## 11. Build

- `vite.config.ts` plugins (415-424): `typecheckPlugin` que ejecuta `tsc -b` en build (400-410), `buildCommitMetaPlugin`, `swVersionPlugin`, `react()`, `cloudflarePrettyUrlsPreviewPlugin` (25), `pyodideSelfHostPlugin` (72), `monacoDropUnusedLanguageServices`, `requireApiUrl`, `prerenderLandingPlugin` (326).
- `prerenderLandingPlugin` lanza `scripts/prerender-landing.mjs` (336) y falla el build si no sale bien.
- `build`: `manifest: true` (432), `modulePreload: { polyfill: false }` (439), para CSP sin `unsafe-inline`.
- Cabeceras de dev y preview: COOP `same-origin` y COEP `credentialless` (457, 474) por SharedArrayBuffer de Pyodide. Proxy `/api` a `127.0.0.1:8000` (462, 479).
- Producción: `public/_headers` (CSP en la línea 9, cabeceras específicas en `/checkout`) y `public/_redirects`.
- Scripts de comprobación en `scripts/` (14 ficheros): `check-bundle.mjs` (presupuesto de tamaño gzip), `check-deployed.mjs` (`npm run check:deployed`), `check-dev-only.mjs` (que `/_ui` no llega a producción), `check-e2e-target.mjs` (`pretest:e2e`), `check-exec-pyodide.mjs`, `check-no-third-party.mjs` (sin terceros sin consentimiento), `check-prerender.mjs` (salida del prerender), `prerender-landing.mjs`, `lighthouse-landing.mjs`, `lighthouse-app-a11y.mjs`, `ui-snapshots.mjs`, `generate-icons.mjs`, `short-capture.cjs`, `swVersion.ts`.

## 12. Código sin uso aparente (candidatos, no muertos)

Búsqueda por nombre base en `src/` (`/Nombre'`, `/Nombre"`, `/Nombre.tsx`), excluyendo el propio fichero y `src/test/`:

- `FE/src/components/common/DistributionBanner.tsx`: candidato. Exporta `DistributionBanner` (:34). Sin importador en `src/` ni en tests.
- `FE/src/components/common/ResponsiveTable.tsx`: candidato. Exporta `ResponsiveTable` (:10). Sin importador en `src/` ni en tests.
- `pages/`: ningún candidato. Todas las pantallas tienen importador (lazy en `App.tsx:31-96`, o `AuthScreen.tsx:5` para `ForgotPasswordPage`).

Fuera del alcance pedido, pero visto en el mismo recuento:
- `src/i18n/{es,en}/instructor.json`: candidato. No se importa ni está en `ROLE_NAMESPACES`.
- Dependencias declaradas y sin uso en `src/`: `react-router-dom` (`package.json:50`), `@tanstack/react-query` (:41).

## NO VERIFICADO

- No se ejecutó ni `npm`, ni tests, ni build, ni lint. Todo lo de comportamiento es lectura de código.
- Cuerpo de la mayoría de componentes, hooks, libs y pantallas: solo cabeceras, nombres y greps.
- Contenido de los 283 tests (solo nombres de fichero y algunos `describe`/`it`).
- Contenido de `e2e/*.spec.ts` (solo comentarios citados) y de `e2e-prod/`.
- Contenido de `MainActivity.java` y `AppDelegate.swift` (solo listado).
- Scripts `scripts/*.mjs`: solo cabeceras de 4 de 14.
- `public/_redirects`, `public/sw.js`, `manifest.json`, workers de Pyodide y SQL.
- Si `instructor.json` es idéntico al bloque `instructor` de `common.json`.
- Versiones instaladas reales (solo rangos de `package.json`; no se revisó `package-lock.json`). TypeScript 7.0 es lo declarado.
- Que el orden de hooks de `App.tsx` (§3) no falle en la práctica.
- La búsqueda de candidatos (§12) puede fallar con imports dinámicos o construidos por cadena.
- El fichero `FE/Neon Cloud Certification Dashboard.png` (raíz de `frontend/`) no se analizó.
- El inventario de las 36 pantallas del visual (§10) es el número de IDs en la matriz; no se revisó cada `abre` ni `listo`.


## Notas de verificación de esta misión

- **Verificado:** `frontend/src/**/*.test.ts(x)` son 283 ficheros en `7b145b8f` (284 en las ramas con un test nuevo); `frontend/e2e/` tiene decenas de `*.spec.ts` (Playwright) y las capturas visuales (288 PNG según `CLAUDE.md`) solo corren en el nivel 2 y con la plataforma de referencia.
- **Verificado:** la regresión visual **no es reproducible** en el contenedor de esta sesión (líneas base de otro entorno). Las ramas #407/#410 y `hoy-estado` cambian pantallas con captura: hay que regenerar en el entorno de referencia.
- **Contraste (parcialmente verificado):** el agente marca `react-router-dom` y `@tanstack/react-query` como declaradas y sin uso en `src/`; ver [`WHETZY_DUPLICATION_AND_DEAD_CODE.md`](WHETZY_DUPLICATION_AND_DEAD_CODE.md).


## Capability UX coverage — 2026-11-29

The product-wide capability scope is in `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`. Frontend audit should map actual user journeys for D03/D04 (simulator/scenarios), D05 (competency evidence), D07 (opt-in community), D08 (career routes), D10 (locales/interoperability), D14 (accessibility) and D15 (product feedback/analytics controls). A route or component existing does not prove a complete journey. Include loading, empty, error, permission, mobile, keyboard, screen-reader and recovery states.
