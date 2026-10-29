# 52.3.0: el marco común de la app (2026-10-28)

Esta es la única regeneración de la regresión visual que pide la serie 52
(ADR-82). Las capturas de las filas 52.3.1–8 se regeneran pantalla a pantalla.

## Qué cambia

- **Barra superior:** pasa a cristal con `--le-glass-bg` y `--le-glass-filter`.
  Su puerta (`data-fx="0"`, `prefers-reduced-transparency`) vive en los tokens.
  Pierde el borde inferior. Las cápsulas de racha y gemas pasan a píldoras
  sobre s2, sin borde.
- **Barra inferior:** pasa a sólida, con s1 y el brillo superior. Pierde el
  borde superior. La pestaña activa es una píldora s3 con el texto normal; antes
  era solo el texto en cian.
- **`Card`:** toma el aspecto de `Surface` tono 1: s1, sin borde, con el brillo
  superior y radio de tarjeta. Las pantallas pasan a `Surface` en 52.3.1–8.

## Regresión visual

- `npx playwright test -c playwright.visual.config.ts --update-snapshots`
  cambia **32 de 64** capturas: Hoy, Rutas, Perfil, Liga y las dos del quiz,
  en ES/EN y oscuro/claro. Las 32 restantes no se reescriben porque quedan
  dentro de la tolerancia de la comparación (el umbral por píxel de Playwright
  y `maxDiffPixelRatio: 0.002`), no porque sean idénticas al píxel. La portada
  y el acceso no usan el marco. En Hoy, Rutas y quiz a 1280 el cambio del marco
  queda, probablemente, por debajo del umbral: es el tono de la barra superior
  y su línea de 1 px. Esto no lo he medido aparte.
- La pasada siguiente sin `--update` sale con **64 de 64 verdes**: las
  capturas nuevas son estables.
- `antes-despues.png` compara 6 de ellas, a la mitad de tamaño. Los bloques
  magenta son las máscaras de datos que cambian, que ya estaban.

## Guardas

- `src/test/marco.52.test.ts` comprueba tres cosas: la barra superior va de
  cristal por los tokens y sin borde, la inferior es sólida sin borde ni
  cristal, y `Card` es s1, sin borde y con brillo. Se mutaron dos (volver al
  borde en la barra y en `Card`) y las dos dieron rojo.
- La suite entera de vitest: 1808 de 1808.

## Antes y después de cada fila (52.3.1–52.3.8)

Cada carpeta `docs/ui-snapshots/52.3.N/` tiene su `antes-despues.png`, en ES
a 390 px, oscuro y claro. Añadidas el 2026-10-29 para 52.3.4–52.3.8 tras el §7
de 52.3, que las echó en falta. Su origen no es el mismo:

| Filas | Antes | Después |
|---|---|---|
| 52.3.1–52.3.3 | baseline de `visual.spec` anterior al commit de la fila | baseline del commit de la fila |
| 52.3.6 Yo, 52.3.7 Liga | `perfil-*` y `liga-*` en el padre de `4eaea173` y de `a887ff86` | las mismas en el commit de la fila |
| 52.3.4 Preparación, 52.3.5 Práctica, 52.3.8 Catálogo | `preparacion-*`, `practica-*` y `catalogo-*` en el padre de `44e04e3e`, `0f119a48` y `70269f80` | sus baselines en la cabeza de la serie |

Preparación, Práctica y Catálogo entraron en `visual.spec` con el segundo §7
de 52.3 (11 pantallas, 88 capturas), con mocks propios: una certificación
(PCEP, 30 preguntas, 40 min) y una preparación con cuatro dominios (22, 12, 4
y 0 respuestas). Su «antes» se reproduce así: un checkout del padre de la
fila, el `visual.spec.ts` de la serie copiado encima y
`npx playwright test -c playwright.visual.config.ts -g "es · (dark|light) · 390 <pantalla>$" --update-snapshots`.
