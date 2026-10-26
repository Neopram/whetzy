import { defineConfig, devices } from '@playwright/test';

/**
 * Capturas para las fichas de App Store y Google Play (ADR-77). No es un test:
 * genera los JPEG de `docs/store/screenshots/` con la app de verdad y la API
 * simulada (`e2e/tienda-capturas.spec.ts`), igual que la regresión visual pero
 * a los tamaños que piden las tiendas. Se corre a mano, nunca en la puerta:
 *
 *   npx playwright test -c playwright.store.config.ts
 */
const executablePath = process.env.PW_CHROMIUM_EXECUTABLE || undefined;

export default defineConfig({
  testDir: './e2e',
  testMatch: /tienda-capturas\.spec\.ts/,
  fullyParallel: false,
  workers: 1,
  retries: 1,
  reporter: [['list']],
  timeout: 90_000,
  use: {
    baseURL: 'http://localhost:5199',
    trace: 'off',
    video: 'off',
    screenshot: 'off',
    // La build registra un service worker; sus peticiones no pasarían por page.route.
    serviceWorkers: 'block',
    ...devices['Desktop Chrome'],
    launchOptions: { executablePath },
  },
  webServer: {
    // La build de producción, no el servidor de desarrollo: lo que solo existe en
    // desarrollo (la insignia Elo de Hoy, la barra de dominio del quiz) no puede
    // salir en una ficha de tienda.
    command: 'npx vite build && npx vite preview --port 5199 --strictPort',
    url: 'http://localhost:5199',
    reuseExistingServer: false,
    timeout: 300_000,
  },
});
