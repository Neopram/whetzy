# Capturas de las fichas de tienda

Generadas el 2026-10-26 por `frontend/e2e/tienda-capturas.spec.ts` (ADR-77), desde la build de
producción, simulando la app nativa (sin pago de la web ni login social) y con la API simulada.
El contenido es real del catálogo: Python Básico, la pregunta `q010102001` y los dominios
oficiales de CompTIA Security+ (SY0-701). La alumna «Lucía», su liga y sus cifras son de demo.

| Carpeta | Tamaño | Para |
|---|---|---|
| `ios-iphone-6.1/` | 1179×2556 | App Store, iPhone con Dynamic Island (obligatorio) |
| `ios-iphone-6.9/` | 1320×2868 | App Store, iPhone grande (sustituye al de 6,5") |
| `ios-ipad-13/` | 2064×2752 | App Store, iPad 13" (obligatorio: el proyecto declara iPad) |
| `android-phone/` | 1080×1920 | Google Play, teléfono (9:16; 4 o más para optar a recomendaciones) |
| `android-feature-graphic/` | 1024×500 | Google Play, gráfico destacado |

Cada carpeta tiene `es/` y `en/`, con 6 pantallas en este orden: Hoy, una pregunta, su explicación,
Preparación para la certificación, Rutas y Liga. JPEG, porque Apple no acepta canal alfa.
Tamaños leídos el 2026-10-26 en las páginas de Apple (screenshot specifications) y de Google Play
(ayuda «Add preview assets»).

Regenerarlas (tarda unos minutos; compila la build):

```
cd frontend
npx playwright test -c playwright.store.config.ts
```
