# 52.0 — Dirección visual de la serie 52 (2026-10-28)

Maquetas HTML a 390 px de cómo queda la app en la dirección 52.0. **Aprobadas por el dueño el 2026-10-28:**
«me gusta absolutamente todo» (ADR-82 #4). Son maquetas, no la app: la construyen las filas 52.1–52.7.

| Fichero | Qué es |
|---|---|
| `direccion-52-0.html` | Las 10 pantallas de dirección: Hoy, Rutas, Quiz, Resumen, Practicar, Preparación, Yo, Liga, Onboarding (patrón A) y Acceso (patrón B), cada una junto a la captura de la app de hoy (incrustada) |
| `png/01-hoy.png` … `png/10-acceso.png` | Esas 10, en PNG |
| `todas-las-pantallas.html` | Las 27 pantallas restantes (de 03 Iniciar sesión a 40 Checkout), con «Qué cambia» bajo cada una |
| `landing.html`, `landing-390-oscuro.png`, `landing-390-claro.png` | La landing entera (fila 52.7) |

Los HTML se abren en un navegador sin servidor. Solo cargan las fuentes de Google Fonts, igual que la app de hoy.

## Reglas que aplican las maquetas

- Superficies en 4 tonos (`--s0` a `--s3`), sin bordes y con un brillo superior.
- **Una sola pieza de foco por pantalla**: degradado de marca y resplandor. En la landing, una por tramo visible.
- El color de campo (cloud, seguridad, programación, datos e IA) va solo en iconos y nodos. Verde, oro y rojo son de
  las bandas. Cian es la marca y el botón primario.
- El cristal, solo en la barra superior y apagado con el dial de efectos (`data-fx="0"`) o con
  `prefers-reduced-transparency`.
- El relieve, solo en el botón principal.
- Las pantallas de estudio (lección, simulacro, examen, playground) sin cristal ni degradado en el contenido.
- ADR-60: ningún porcentaje del modelo. Sí se muestran recuentos, el acierto observado, la nota frente al aprobado y
  los pesos oficiales.
- No se quita ninguna función que la pantalla tenga hoy.

## Cómo se comprobaron

- **Textos.** Salen de `frontend/src/i18n/es/*.json`. En la landing, 76 de 106 textos coinciden literalmente con una
  cadena; los otros 30 son datos o interpolaciones que aparecen en la captura real (nombres y formatos de examen,
  recuentos). Los datos de ejemplo («Ana», @ana) se marcan como de ejemplo.
- **Márgenes.** Medidos con Playwright: ningún bloque se sale del teléfono y todos dejan 16 px a cada lado.
- **Landing.** Mide 8.251 px de alto, frente a los 12.836 de la actual, y conserva sus 13 secciones en el mismo orden.

## Lo que queda por hacer

- **Capturas a 1280 px.** No se hicieron. Llegan con cada fila, junto con las capturas reales ES/EN a 390 y 1280.
- **Referencias.** Las cinco imágenes de referencia del dueño son de terceros y no están aquí.
