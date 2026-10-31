# Identidad visual — guía de tokens (24.1)

Documenta lo que el código tiene HOY, no un rediseño nuevo. Fuente de verdad:
`frontend/src/styles/design-tokens.css` (namespace `--le-*`, canónico desde la
serie 34 — paleta "Obsidian"; ningún ADR la define, la fija la serie 34 del ledger: antes se citaba ADR-47, que
trata de la cola humana). No narrativa RPG, no plantilla genérica.

## Un solo fichero de tokens

`frontend/src/styles/design-tokens.css` (namespace `--le-*`) es el único
sistema. El anterior, `theme/tokens.css` (`--color-*`, `--bg-dark-*`, `--text-*`,
`--border-color`, `--space-*`…), se migró y se borró en 46.4 (2026-10-21):
`grep -rl "var(--color-" frontend/src` da 0 y nada importa ya ese fichero.
Equivalencias, por si se lee código o historia vieja: `--color-primary` →
`--le-brand`, `--color-accent` → `--le-blue`, `--color-error` → `--le-red`,
`--bg-dark` → `--le-bg`, `--bg-dark-secondary` → `--le-surface`,
`--bg-dark-tertiary` → `--le-surface-2` (nuevo: en claro es #E9EDF5, no el blanco
de `--le-bg-elevated`), `--text-primary/secondary/tertiary/inverse` →
`--le-text`/`-secondary`/`-muted`/`-inverse`, `--border-color` → `--le-border`,
`--space-N` → `--le-space-*`, `--radius-*` → `--le-radius-*`.

## Color

Tema por defecto: **oscuro** (`:root` en `design-tokens.css`, sin
`[data-theme]`). El claro vive en `:root[data-theme="light"]`, solo si el
usuario lo pide — antes era al revés y la landing (oscura, cian) y la app
(clara, azul cielo) parecían dos productos distintos.

- **Marca:** `--le-brand` (cian `#00BFFF`) para CTAs, hero, logo, acentos.
  `--le-brand-text` para texto/glifos (el fill no pasa AA como texto).
- **Éxito:** `--le-green`/`--le-success-text` — significa solo acierto,
  nunca otra cosa (línea roja).
- **Superficies:** `--le-bg`, `--le-bg-elevated`, `--le-surface`,
  `--le-surface-2`, `--le-border`/`--le-border-light` — todas cambian con el tema.
- **Texto:** `--le-text`, `--le-text-secondary`, `--le-text-muted`,
  `--le-text-inverse` (esta última se INVIERTE con el tema — casi negro en
  oscuro, blanco en claro; no vale para un fondo que no sigue el tema, ver
  «Colores fijos» abajo).
- **Semántico:** `--le-danger`/`--le-danger-text`, `--le-warning-text`,
  `--le-orange`, `--le-gold`, `--le-purple`, cada uno con variante `-dark`/
  `-light`/`-on-tint` cuando hace falta un par con contraste AA verificado
  (`src/test/tokens.contraste.test.ts`, mutado en rojo antes de
  aceptarlo — vigila la regresión real de 2026-09-20: cuatro combinaciones a
  1.08–2.75:1 de contraste en producción).

### Superficies y acabado neón (52.1, 53.1; ADR-82, ADR-86)

La app se acabó con el estilo de las maquetas de `docs/design/neon/` (serie 53). Vive en los mismos tokens,
oscuro y claro, y los componentes lo toman de ahí, no de literales:

- **Superficies 0–3:** `--le-s0` … `--le-s3` (52.1); `--le-glass-bg` y `--le-glass-filter` son el cristal (hoy en la barra
  superior, la inferior y la cabecera del quiz); `--le-shadow-inset` es el borde de luz interior de las tarjetas.
- **Línea y halo neón:** `--le-neon` (`#2D7BFF` en oscuro, `#1F5FD6` en claro), `--le-neon-line`,
  `--le-neon-line-strong`, `--le-neon-glow` y `--le-neon-glow-strong`. La línea es fina y va por `color-mix` con
  `transparent`, no por `rgba`. El tema claro redefine lo que depende del color y hereda el resto.
- **Tarjeta y fondo:** `--le-card-bg` (degradado de `--le-neon` sobre `--le-s1`) y `--le-bg-aura`, el halo de arriba
  que `body` pinta como `background-image` en `global.css`.
- **Botón principal:** píldora (`--le-radius-full`) con el degradado `--le-cta-bg` (`--le-cta-top` → `--le-cta-bottom`,
  los dos en hex para que `tokens.contraste` mida el texto inverso encima) y `--le-cta-glow`. Conserva el relieve de
  ADR-72 (`--le-depth`).
- **Dial de efectos:** `data-fx="0"` y `prefers-reduced-transparency: reduce` ponen a `none` los halos
  (`--le-neon-glow*`, `--le-cta-glow`) y el cristal pasa a la superficie sólida; la línea fina se queda.
- **Color por campo:** `--le-field-programming`, `-software`, `-dataAi`, `-cloudInfra` y `-security`, solo en iconos y
  nodos, nunca por ruta (`tokens.sinColorDeTracks.test.ts`).

Guardas: `tokens.neon.test.ts` (los tokens existen y el claro redefine los que dependen del color; el botón y el fondo
los usan), `tokens.superficies.test.ts` (halos y su puerta), `tokens.contraste.test.ts` (texto sobre la píldora) y
una guarda por oleada (`neon.entrada`, `neon.primerDia`, `neon.elegirAprender`, `neon.practicar`, `neonArt`).

### Colores fijos (no siguen el tema, a propósito)

Un puñado de superficies deben verse igual en claro y oscuro: el logo de un
lenguaje de programación no cambia de azul porque el usuario cambie de tema.
Viven en el bloque `:root` de `design-tokens.css` sin redefinirse en
`[data-theme="light"]`:

- `--brand-python`, `--brand-sql`, `--brand-js`/`--brand-js-bg` — identidad
  de marca de terceros (`ProjectScreen.module.css`).
- `--le-code-bg`/`--le-code-text` — editor de código, siempre oscuro como
  Monaco/VS Code (`LessonScreen.module.css`).
- `--le-editor-loading-bg`/`--le-editor-loading-text`
  — placeholder de Monaco mientras carga (`PlaygroundScreen.module.css`).
- `--le-art-bg` (`#0A0E1A`, 53.2) — fondo de las portadas de ruta de `NeonArt` (`TrackCover`): navy en los dos temas,
  como el arte de la lámina maestra, para que una portada hecha en CSS parezca de la misma serie que una dibujada.
- `--le-pro-card-from`/`--le-pro-card-to` — tarjeta "Pro" con `!important`
  (`ProfileScreen.module.css`).
- La palabra clave CSS `white`/`black` (no un token) cuando el texto va
  siempre sobre un relleno de color fijo — mismo caso, sin necesidad de un
  token nuevo (p. ej. `WhyButton.module.css`, `EvidenceScreen.module.css`).

## Tipografía

Inter para la interfaz (`--le-font`), Bricolage Grotesque para títulos
(`--le-font-display`) y JetBrains Mono para cifras y código (`--le-font-mono`),
autoalojadas en `global.css`. Escala en `--le-fs-*` (`xs` 11 px → `5xl` 60 px,
más `input` y `code`), interlineado en `--le-lh-*`, tracking en `--le-ls-*` y peso
en `--le-fw-*`. Ningún literal: lo vigila `tipografia.tokens.test.ts` (ADR-79).

## Espaciado y radios

`--le-space-*` (`xs` a `xl`, base 8px) y `--le-radius-*` (`sm`/`md`/`lg`/
`full`). `--le-nav-height`, `--le-topbar-height`, `--le-max-width` fijan el
layout de la app (no de la landing, que tiene su propio `landing.css`).

## Modo oscuro

Por defecto (ver «Color»). `prefers-reduced-motion` se respeta en las
transiciones (`--le-transition-*`) donde el componente lo comprueba — no es
un token, es una media query por componente.

## Guarda anti-regresión

`src/test/tokens.noLiterals.test.ts` (24.1, 2026-09-28): recorre todos los
`.module.css` y falla si aparece un color hex fuera de un comentario.
Mutado en rojo (color de prueba reinyectado) antes de aceptarlo. Antes de
esta fila: 6 de 51 ficheros con hex literal (88,2 %, bajo el 90 % del
criterio); ahora 0 de 51 (100 %).

## Pendiente (no lo cubre esta fila)

- Aprobación del dueño registrada — este documento describe el sistema
  actual; no sustituye esa firma.
