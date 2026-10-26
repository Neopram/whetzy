# App Store Review Guidelines — Whetzy Compliance Checklist
> Evaluated against Apple App Store Review Guidelines (current as of 2026-09)
> App: Whetzy · Bundle ID: app.whetzy · Category: Education

Legend: ✅ Compliant · ⚠️ Action needed · ❌ Blocker · N/A Not applicable

---

## 1. Safety

| # | Guideline | Status | Evidence / Notes |
|---|---|---|---|
| 1.1 | Objectionable Content | ✅ | Educational quiz app; no offensive material; content is AI-generated and QA-reviewed |
| 1.1.1 | Realistic portrayals of harm | ✅ | No violence, weapons, drug content |
| 1.2 | User Generated Content | ✅ | Las preguntas son admin-curadas (sin UGC); lo que un alumno ve de otro es su `username`/`display_name` (duelos, ligas, aviso push del reto). Las cuatro medidas de 1.2 están (2026-10-26): filtro de palabras en los nombres (`username_filter.py`); «⋯ Reportar o bloquear» en cada fila de la liga y cada duelo (`ReportUserSheet`), con correo al dueño (`OWNER_EMAIL`) y bandeja Admin → Reportes para resolverlos (`admin_moderation.py`, motivo en `admin_action_log`); bloqueo bidireccional en duelos y ligas con lista para deshacerlo (Perfil → Ajustes); contacto `support@whetzy.com` visible en Perfil → Ajustes → Ayuda y contacto (buzón sin confirmar: ver `docs/legal/community-guidelines.es.md`) |
| 1.2.1 | Creator Content | ⚠️ | Hoy ningún alumno ve cursos de otro instructor: la API del marketplace de instructores solo lista los propios (`GET /instructor/courses`, filtrado por `instructor_id`) y el catálogo público (28.8, #183) no está en `master`. Así que no hay contenido de creadores a la vista. (Corrige la versión anterior de esta fila, que citaba un `MARKETPLACE_PUBLIC` que no existe en `master`.) Cuando se abra, aplica 1.2 a esos cursos (reportar un curso, retirarlo) y 1.2.1(a): marcar el contenido que supere la clasificación por edad |
| 1.3 | Kids Category | ✅ | App not targeting under-13; not submitted to Kids category; no COPPA obligation |
| 1.4 | Physical Harm | N/A | No health/medical advice beyond quiz content |
| 1.4.1 | Medical / Dangerous content | N/A | — |
| 1.5 | Developer Information | ⚠️ | App Store Connect must list valid support URL (whetzy.com), support email, and privacy policy URL |
| 1.6 | Data Security | ✅ | HTTPS everywhere; JWT auth; timing-safe login; ASVS L2 audit passed (7.1 DONE) |

---

## 2. Performance

| # | Guideline | Status | Evidence / Notes |
|---|---|---|---|
| 2.1 | App Completeness | ✅ | All features described in listing work; no stubs in production paths |
| 2.2 | Beta Testing | N/A | Not using TestFlight before final submission |
| 2.3.1 | Accurate Metadata — Screenshots | ⚠️ | Screenshots must show actual app UI, not mockups (task 9.3 pending) |
| 2.3.2 | Accurate Metadata — Description | ⚠️ | App description must match actual features; no mention of features not yet live |
| 2.3.3 | Accurate Metadata — Rating | ⚠️ | **No es 4+**: el registro exige 16 años (ADR-70) y hay contenido entre alumnos (nombres en ligas y duelos). El valor sale del cuestionario de App Store Connect; ver la nota de `store/ios/listing.md` |
| 2.3.4 | Previews | ⚠️ | Optional but recommended; must use device recording (task 9.3) |
| 2.3.7 | Localized metadata | ⚠️ | App is bilingual (ES/EN); App Store listing should have both EN and ES localizations |
| 2.4 | Hardware Compatibility | ✅ | No hardware peripherals used |
| 2.4.1 | Location services | N/A | Not used |
| 2.5.2 | Código ejecutado en la app | ✅ | Whetzy cae en la excepción explícita de Apple para apps educativas que enseñan/prueban código ejecutable, con una condición: «the source code provided by the app [must be] completely viewable and editable by the user». Confirmado en vivo (2026-09-30): el editor es Monaco (`MonacoCodeEditor.tsx`, `QuizScreen.tsx`, `ProjectScreen.tsx`, `PlaygroundScreen.tsx`) — el alumno ve y edita el código real. Pyodide y sql.js van **empaquetados en el bundle** (`frontend/vite.config.ts`: `pyodideSelfHostPlugin` reescribe cualquier URL de CDN y sirve los ficheros desde `/pyodide/`; `useSqlRuntime.ts` sirve sql.js desde `/sql-js/`), no se descargan de un CDN en tiempo de ejecución |
| 2.5.4 | Push notifications | ✅ | User-initiated via ProfileScreen toggle; not used for advertising |

---

## 3. Business

| # | Guideline | Status | Evidence / Notes |
|---|---|---|---|
| **3.1.1** | **In-App Purchase (IAP)** | **❌ BLOCKER** | **2026-10-26 (ADR-77):** la app nativa ya no vende con Paddle ni enlaza a `/checkout` (Perfil, Simulacro, aviso del tutor, portada y la ruta `/checkout` dependen de `lib/billing`, que en nativo no vende; guarda `billing.appNativa.test.tsx`). **Sigue bloqueando el envío:** 3.1.3(b) solo deja usar en la app lo comprado en la web si también se puede comprar dentro ("provided those items are also available as in-app purchases within the app", leído el 2026-10-26). Falta el cliente de RevenueCat (ADR-74, fila 17.14): SDK, pantalla de compra y restaurar. Backend hecho desde el 2026-09-27: `POST /billing/revenuecat/webhook` escribe los mismos permisos que Paddle (`subscription_provider`). |
| 3.1.1.a | Reader app exception | ⚠️ | If Whetzy qualifies as a "reader app" (consuming previously purchased content), external payment link may be allowed via [StoreKit External Purchase](https://developer.apple.com/documentation/storekit/appstore/externalpurchaselinkconfiguration). Evaluate post-17.14. |
| 3.1.2 | Subscriptions | ❌ | Igual que 3.1.1: hasta RevenueCat la app no vende, pero Pro comprado en la web no se puede desbloquear en iOS sin compra integrada (3.1.3(b)) |
| 3.1.3 | Loot Boxes | N/A | No loot boxes; XP/badges earned through gameplay, not purchased |
| 3.2.1 | Acceptable Business Models | ✅ | Freemium with subscription; no advertising; no data monetization |
| 3.2.2 | Other App Variations | N/A | — |

---

## 4. Design

| # | Guideline | Status | Evidence / Notes |
|---|---|---|---|
| 4.1 | Copycats | ✅ | Original app; distinctive Whetzy brand |
| 4.2 | Minimum Functionality | ✅ | Full-featured learning engine; not a website wrapper with no native value |
| 4.2.2 | Primarily web content | ⚠️ | Capacitor apps are hybrid; ensure the App Store description emphasizes native value (offline, push, deep links, safe areas). Do NOT describe the app as "a website." |
| 4.3 | Spam | N/A | — |
| 4.5.6 | Apple Pay | N/A | Not using Apple Pay currently |
| 4.7 | HTML5 Games / Bots | ✅ | Not primarily a game; educational app with native shell |
| 4.8 | Login Services | ✅ | **2026-10-26 (ADR-77):** la app nativa entra **solo con email**; Google, GitHub y Apple quedan en la web. 4.8 solo se aplica a las apps que usan un login de terceros para la cuenta principal (texto leído el 2026-10-26), así que no exige otro servicio. Además Google bloquea su OAuth en WebView (`disallowed_useragent`). Si se añade login social nativo (19.3), 4.8 vuelve a aplicar (19.2, H.2) |

---

## 5. Legal

| # | Guideline | Status | Evidence / Notes |
|---|---|---|---|
| 5.1 | Privacy | ✅ | Privacy policy at `https://whetzy.com/privacy` (LegalScreen DONE) |
| 5.1.1 | Privacy Policy | ✅ | Policy URL configured; must be entered in App Store Connect |
| 5.1.2.1 | Data collection & use | ✅ | Privacy policy lists all data types; see play-store-data-safety.md for inventory |
| 5.1.2.2 | App Tracking Transparency (ATT) | ✅ | Whetzy does NOT use IDFA or cross-app tracking → ATT prompt not required |
| 5.1.2.4 | Data minimization | ✅ | Only email + username + quiz performance collected |
| 5.1.2.5 | Age gates / minors | ✅ | Registration requires age confirmation ("I am 16 or older" / parental consent per jurisdiction); 19.11 DONE |
| 5.1.3 | Health and health research | N/A | No HealthKit |
| 5.1.5 | Location services | N/A | Not used |
| 5.2 | Intellectual Property | ⚠️ | All questions must have `source` field populated with citable reference (task P.8 criterion). Verify 100% source coverage before submission |
| 5.2.1 | IP ownership | ✅ | App code is proprietary; content uses cited sources |
| 5.3 | Gambling | N/A | — |
| 5.4 | VPN | N/A | — |
| 5.5 | Developer Code of Conduct | ✅ | — |

---

## 6. Summary — Blockers and Action Items

### ❌ Hard Blockers (will be rejected)

| ID | Issue | Fix |
|---|---|---|
| B1 | Sin compra integrada (3.1.1 / 3.1.3(b)) | Paddle ya no aparece en la app (ADR-77). Falta el cliente de RevenueCat (17.14, ADR-74). No enviar a App Store hasta 17.14 DONE. |

### ⚠️ Required Before Submission

| ID | Issue | Fix |
|---|---|---|
| A1 | No actual screenshots (9.3 pending) | Complete task 9.3; capture on iPhone 15 Pro Max (6.7") and iPhone SE (4.7") |
| A2 | App Store Connect metadata not created | Create listing in App Store Connect; fill EN + ES localizations |
| ~~A3~~ | ~~Age gate / minors~~ | ✅ DONE (19.11) — age confirmation in registration |
| A4 | Source coverage for all questions | 100% of questions must have non-empty `source` field (se comprueba con `python scripts/check_question_bank.py`) |
| A5 | Privacy policy URL in App Store Connect | Enter `https://whetzy.com/privacy` in the ASC app record |
| A6 | Support URL and email in App Store Connect | Enter `https://whetzy.com` and support email |
| ~~A7~~ | ~~Sign in with Apple (4.8)~~ | ✅ No aplica mientras la app sea solo email (ADR-77); vuelve si entra el login social nativo (19.3) |

### ✅ Already Compliant

- ASVS L2 security audit (7.1)
- Privacy policy and Terms of Service (9.4, P.4)
- GDPR data export and deletion (P.7, 9.4)
- Push notifications opt-in (user-initiated, P.13)
- No IDFA / ATT not required
- La app nativa no usa login de terceros (ADR-77) → 4.8 no aplica
- No loot boxes or gambling mechanics
- Accessibility WCAG 2.2 AA (9.2)
- Prefers-reduced-motion support (9.1)
- Dark mode (P.10)
- Safe areas (7.5)

---

## 7. iOS Capacitor Submission Checklist

El proyecto iOS ya existe (`frontend/ios`); en un Mac o en Codemagic:

- [ ] Set `Bundle Identifier` = `app.whetzy` in Xcode → Signing & Capabilities
- [ ] Set `Version` = `1.0` and `Build` = `1` (or use fastlane)
- [ ] Upload app icon set (1024×1024 App Store icon, all required sizes — task 9.3)
- [ ] Enable Push Notifications capability in Xcode (Signing & Capabilities → + Push Notifications)
- [ ] Add `NSUserNotificationUsageDescription` to Info.plist: `"Whetzy sends you duel challenges and streak reminders."`
- [ ] Enable Associated Domains for App Links (`applinks:whetzy.com`)
- [ ] Archive → Validate → Upload to App Store Connect
- [ ] Clasificación por edad según el cuestionario de App Store Connect (no 4+: ver 2.3.3)
- [ ] Submit for review **only after** task 17.14 (RevenueCat IAP) is DONE
