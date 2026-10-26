# Tipografía disciplinada (2026-10-26, ADR-79): antes y después

Seis capturas de la regresión visual (`e2e/visual.spec.ts`), con los datos simulados de ese spec (ninguna
cuenta real). Los recuadros magenta son zonas que el spec tapa porque cambian solas.

- `antes/`: `master` (`3dbaa90e`) renderizado en el mismo entorno que `despues/` (Chromium de Playwright,
  Linux), para que la comparación no mezcle diferencias de entorno.
- `despues/`: la rama de 48.2, con la escala de tokens, el suelo de 11 px y el cuerpo a 15 px en el móvil.

Las 64 baselines completas están en `frontend/e2e/__screenshots__/linux/`. El color del engranaje de la barra
superior depende de dónde queda el puntero en el spec, no de la tipografía.

Capturas de tienda (`docs/store/screenshots/`): regeneradas con la tipografía nueva (`playwright.store.config.ts`).
Cambian 48 de 50; el gráfico destacado de Google Play (ES y EN) sale igual. `tienda-antes.jpg` y `tienda-despues.jpg`
son la pregunta en iPhone 6,1" en español: el cambio es pequeño (interlineado del enunciado de 1,4 a 1,3 y código en
línea a 0,9em). Las 50 siguen en JPEG RGB sin canal alfa y con los tamaños de su README.
