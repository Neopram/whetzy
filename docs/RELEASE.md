# Whetzy — Guía de release definitiva

> Actualizado: 2026-09-18 (sesión bc — H.11 cerrado, deploy web con wrangler; requisito 4.8 de Apple añadido). Serie 17.9 — DONE.
> Changelog completo: [docs/CHANGELOG.md](CHANGELOG.md)
> iOS listing: [docs/store/ios/](store/ios/) · PrivacyInfo: `frontend/ios/App/App/PrivacyInfo.xcprivacy`
> Play Store Data Safety: [docs/store/play-store-data-safety.md](store/play-store-data-safety.md)

---

## 1. Web (Cloudflare Pages)

### Pre-requisitos
- Node 20 para el build web (`frontend/.nvmrc`, `20.19.0`), `npm ci` limpio. El CI y Codemagic usan 22, porque
  `@capacitor/cli` 8.5 exige Node >= 22 para `cap sync`; el build web no ejecuta la CLI de Capacitor
- **`VITE_API_URL` vive en `frontend/.env.production`, commiteada.** Desde 2026-09-24
  `vite.config.ts` ignora cualquier otro valor (el panel de Cloudflare tenía
  `https://whetzy.com`, origen del 405 del login) y lo avisa en el log del build.
  Cuando faltó, el bundle salió apuntando a `/api/v1` del propio dominio, Cloudflare
  respondió a eso con el `index.html` y un **200**, y la aplicación se quedó entera sin
  backend sin un solo error en consola. Hoy el build se planta si no está.

### Build y deploy
```bash
cd frontend
npm run build          # = `vite build` (el prerender va dentro; `package.json` no tiene scripts pre/post-build)
```

**Corrección 2026-09-24:** el proyecto de Cloudflare Pages (`whetzy`) **sí está conectado
a Git**. Un commit en `master` (fusión del dueño, ADR-45) construye y publica en producción; las demás ramas generan
un preview. La subida directa con wrangler sigue funcionando (primera vez por máquina:
`npx wrangler login`):

```bash
cd frontend
npm run build
npx wrangler pages deploy dist --project-name whetzy --branch main   # --branch main = Production (whetzy.com)
```

Sin `--branch main` el deploy va a *Preview* y `whetzy.com` no cambia. Verificado el
2026-09-18 (H.11 cerrado): 153 ficheros, `https://8c077b9a.whetzy.pages.dev` → Production.

### Checks antes de publicar
```bash
npm run build 2>&1 | grep -E "error|warning"   # 0 errores
node scripts/check-bundle.mjs                   # chunk inicial ≤ 300 KB gz, total inicial ≤ 350 KB gz
node scripts/check-no-third-party.mjs           # 0 terceros en dist/
```

### Verificar que el deploy está activo (tras cada `wrangler pages deploy`)
```bash
cd frontend
npm run check:deployed                          # 9/9 checks PASS (salida del 2026-10-16 sobre 0de27ad)
# Para probar en staging:
npm run check:deployed https://whetzy.pages.dev
```

`check-deployed.mjs` verifica: commit esperado · HTML del build actual · prerender del hero · bundle con API viva · `/api/*` del dominio da 404 · sitemap.xml · robots.txt · Pyodide autohospedado · 0 terceros en HTML+CSS servido.

### Cloudflare Headers (configurado en `frontend/public/_headers`)

La fuente es el fichero; no se copia aquí. Comprobado el 2026-10-01 con `curl -sI https://whetzy.com/`:
producción sirve COOP `same-origin`, COEP `credentialless`, `X-Frame-Options`, `Referrer-Policy`,
HSTS y la CSP del fichero. `Cross-Origin-Resource-Policy` **no** está ni en el fichero ni en
producción (este bloque la listaba hasta el 2026-10-01).

---

## 2. Backend (Railway)

**El deploy es AUTOMÁTICO desde `master`** (verificado 2026-09-16, ledger H.16):
cada commit que llega a `master` (una fusión del dueño, ADR-45) reconstruye la imagen y
`start.sh` ejecuta `alembic upgrade head` → `content_loader` → `bootstrap_owner` → seed de
gamificación → gunicorn. Cada despliegue provoca ~1 min de 502/503 para quien esté dentro
(medido 2026-09-24, fila 35.8).

### Antes de pedir la fusión de un PR a `master`
```bash
cd backend && python -m pytest tests/content -q     # lecciones, ejecutables, blueprints
python ../scripts/check_question_bank.py            # banco
python ../scripts/check_docs.py                     # docs = código
# Si hay migración: backup de prod ANTES del push (RUNBOOK → DB backup / restore)
```

Verificar después: `curl https://api.whetzy.com/health` →
`{"status":"healthy"}`; si hubo contenido nuevo, `GET /api/v1/glossary/<track>` lo sirve.

---

## 3. Android (Google Play)

### Pre-requisitos
- Android Studio (o `./gradlew` en CLI) — Java 17+
- Keystore de firma creado y guardado en lugar seguro (**NUNCA en el repo**)
- Google Play Console cuenta activa (H.3 — $25 one-time)

### Build release AAB
```bash
cd frontend
npm run build
npx cap sync android

cd frontend/android
./gradlew bundleRelease \
  -Pandroid.injected.signing.store.file=/ruta/al/whetzy.keystore \
  -Pandroid.injected.signing.store.password=TU_KEYSTORE_PASS \
  -Pandroid.injected.signing.key.alias=TU_KEY_ALIAS \
  -Pandroid.injected.signing.key.password=TU_KEY_PASS
```

AAB generado en: `frontend/android/app/build/outputs/bundle/release/app-release.aab`

### Subir a Play Store
1. Play Console → Whetzy app → Production → Create release
2. Subir el `.aab`
3. Rellenar release notes (ES + EN)
4. Submit for review

### Codemagic CI (alternativa automatizada — free 500 min/month)
Ver `codemagic.yaml` — workflow `android-release` se dispara al crear un tag `v*`.

### assetlinks.json (deep links)
**Sin configurar** (comprobado el 2026-10-01): no hay `frontend/public/.well-known/` en el repo y
`https://whetzy.com/.well-known/assetlinks.json` devuelve el HTML de la SPA, no JSON. Hasta el
2026-10-01 esta línea decía «Ya configurado». Hace falta el SHA-256 del keystore de firma (del dueño)
para crearlo; después, verifica con:
```bash
curl https://whetzy.com/.well-known/assetlinks.json
# Debe devolver el SHA256 del keystore de firma
```

---

## 4. iOS (App Store)

> **H.14 BLOQUEANTE**: iOS requiere macOS + Xcode. No se puede hacer en Windows.
> Opciones gratuitas:
> - **Mac propio o de un amigo**: `npx cap add ios` + `xcodebuild`
> - **Codemagic Mac mini**: $0.095/min — ~$8.55 por build de 90 min (ver `codemagic.yaml`)
> - **GitHub Actions con runner self-hosted macOS**: gratis con tu propio Mac
> - **Expo EAS Build**: free 30 builds/month (requiere migrar a Expo — no recomendado)

### Una vez en macOS

```bash
cd frontend
npm run build
npx cap sync ios    # sync assets to ios/
npx cap open ios    # abre Xcode
```

### En Xcode
1. Signing & Capabilities → Team: tu Apple Developer account (H.2 — $99/año)
2. Bundle ID: `app.whetzy`
3. Version + Build number
4. Product → Archive → Distribute App → App Store Connect

### Pre-submission checklist
- [x] `PrivacyInfo.xcprivacy` en el bundle (en el target desde ADR-77)
- [ ] `Info.plist`: NSCameraUsageDescription, NSPhotoLibraryUsageDescription (si aplica)
- [ ] Iconos iOS 1024px (se generarán en `frontend/ios/App/App/Assets.xcassets/AppIcon.appiconset/`; `frontend/ios/` aún no existe)
- [ ] Screenshots 6.5" (iPhone 15 Pro Max) y 12.9" (iPad Pro) — H.9
- [ ] RevenueCat 17.14 IAP configurado antes de submit (B1 — App Store Review blocker)
- [ ] TestFlight: mínimo 1 semana de beta antes de production

---

## 5. Checklist de release completa (web + stores)

| Item | Web | Android | iOS |
|---|---|---|---|
| `npm run build` sin errores | ✅ | ✅ | ✅ |
| `check-bundle.mjs` PASS | ✅ | n/a | n/a |
| `check-no-third-party.mjs` PASS | ✅ | n/a | n/a |
| `alembic upgrade head` en prod | ✅ | ✅ | ✅ |
| Content loader ejecutado (H.SEED) | ✅ | ✅ | ✅ |
| Playwright e2e PASS | 54/56 (#220) | n/a | n/a |
| Backend health check | ✅ | ✅ | ✅ |
| Signing keystore disponible | n/a | pendiente (H.3) | pendiente (H.2) |
| Store listing completo | n/a | ✅ (H.3) | ✅ (H.2) |
| Screenshots en listing | n/a | pendiente (H.9) | pendiente (H.9) |
| RevenueCat IAP | n/a | parcial: solo backend (17.14, H.5) | parcial: solo backend (17.14, H.5) |

---

## 6. Versionado

`package.json` es la única fuente de verdad de la versión. `build.gradle` y el proyecto Xcode se actualizan a mano para que coincidan antes de cada release.

| Archivo | Campo | Valor actual |
|---|---|---|
| `frontend/package.json` | `version` | `1.0.0` |
| `frontend/android/app/build.gradle` | `versionName` | `"1.0.0"` |
| `frontend/android/app/build.gradle` | `versionCode` | `1` (incrementar en cada release) |
| `frontend/ios/.../project.pbxproj` | `MARKETING_VERSION` | `1.0.0` (H.14) |

Formato: `MAJOR.MINOR.PATCH` (semver). `versionCode` de Android es siempre creciente (no puede bajar).

```bash
# Antes de cada release:
# 1. Actualizar version en package.json
# 2. Actualizar versionName+versionCode en build.gradle
# 3. Etiquetar en git
git tag v1.0.0
git push origin v1.0.0
```

### Changelog

Mantener [docs/CHANGELOG.md](CHANGELOG.md) actualizado con cada release. Formato: [Keep a Changelog](https://keepachangelog.com/).

---

## 7. Listings de tiendas

### Google Play

Ver [docs/store/play-store-data-safety.md](store/play-store-data-safety.md) para el formulario Data Safety.

**Screenshots requeridos por Play Store (generados con Playwright):**

```bash
cd frontend
npx playwright test e2e/screenshots.spec.ts --headed
# Genera en docs/store/android/screenshots/:
#   phone_1080x1920_*.png   (teléfono)
#   tablet7_1200x1920_*.png (tablet 7")
#   tablet10_1920x1200_*.png (tablet 10")
#   feature_1024x500.png    (feature graphic)
```

> `e2e/screenshots.spec.ts` aún no existe (pendiente de implementar con `page.setViewportSize`). Alternativa manual: capturar desde Chrome DevTools en modo responsive.

**Listing ES/EN:**

| Campo | ES | EN |
|---|---|---|
| Título (50 chars) | Whetzy — Aprende a programar | Whetzy — Learn to Code |
| Descripción corta (80 chars) | Motor adaptativo · bilingüe · Python, AWS, IA · ejecutable | Adaptive engine · bilingual · Python, AWS, AI · runnable |
| Categoría | Educación | Education |

Descripción larga: usar el texto de [docs/store/ios/listing.md](store/ios/listing.md) §Descripción larga (misma para Android).

### iOS App Store

Ver [docs/store/ios/listing.md](store/ios/listing.md) para el listing completo ES/EN, notas del revisor, IAP y screenshots.

`PrivacyInfo.xcprivacy` está en `frontend/ios/App/App/` y en la fase Resources del target (ADR-77; lo vigila `iosPrivacyManifest.test.ts`).

---

## 8. HUMAN-BLOCKED — Acciones solo del dueño

| Bloqueo | Acción | Desbloquea |
|---|---|---|
| ~~H.11~~ | **Cerrado 2026-09-18** — `wrangler pages deploy … --branch main` | Web visible a usuarios ✅ |
| ~~H.SEED~~ | **Caducado**: el loader corre en cada deploy (glosario de prod = repo, término a término) | Contenido en prod ✅ |
| **H.2** | Apple Developer Program ($99/año) **+ Services ID y clave `.p8` para Sign in with Apple** (obligatorio por 4.8 en cuanto exista otro OAuth — 19.2) | iOS build, App Store, 19.2 |
| **H.3** | Google Play Console ($25) + crear keystore de firma | Android Play Store, 19.3 |
| **H.14** | Mac propio/Codemagic/cloud builder para compilar iOS | App Store submission |
| **H.5** | Completar H.2 + H.3 + H.14 + 17.14 (IAP) + **19.1 + 19.2 (social login con Apple)** → submit a tiendas | App en tiendas |


## Gates transversales del catálogo — 2026-11-29

Antes de release, consultar `WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` y verificar los dominios afectados: seguridad, privacidad, accesibilidad, datos, modelos, contenido, economía y resiliencia. Exigir CI con steps/logs reales en el SHA exacto, migraciones y rollback probados, smoke tests, restore cuando aplique y aprobación del Owner. `mergeable=true`, documentación actualizada o jobs sin steps no constituyen aceptación. Esta nota no autoriza merge ni deploy.
