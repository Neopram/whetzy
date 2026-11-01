import { test, expect, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { openAdminModule, registerUser, uniqueUsername, waitForAnimations } from './helpers';

/**
 * 47.8: capturas «después» de la serie 47 (estilo Duo) de lo que las baselines
 * visuales no cubren: Practicar, Cartera, el camino con su detalle abierto, los
 * ajustes abiertos y el panel del dueño. Contra el backend real, con un alumno
 * recién creado; el panel del dueño, con las respuestas de la forma real de cada
 * endpoint (src/test/fixtures/adminBodies.json, contrato compartido), porque un
 * e2e no puede darse rol `owner` con 2FA. Las «antes» son las baselines de
 * `8b8e1df` (64/64 en el nivel 2 de `b826980`), copiadas en `docs/ui-snapshots/47/antes`.
 */
const SHOTS = '../docs/ui-snapshots/47/despues';
type StoreW = { __whetzyStore: { getState: () => { user: Record<string, unknown> }; setState: (s: object) => void } };

const BODIES: Record<string, unknown> = JSON.parse(
  // Los specs son módulos ES: la ruta sale de import.meta.url (e2e.esm.test.ts).
  readFileSync(fileURLToPath(new URL('../src/test/fixtures/adminBodies.json', import.meta.url)), 'utf8'),
).bodies;

async function shot(page: Page, name: string) {
  await page.waitForLoadState('networkidle', { timeout: 8_000 }).catch(() => {});
  await expect(page.locator('[data-boot-splash]')).toHaveCount(0, { timeout: 15_000 });
  await expect(page.locator('[aria-busy="true"]:visible')).toHaveCount(0, { timeout: 20_000 });
  await waitForAnimations(page);
  await page.screenshot({ path: `${SHOTS}/${name}.png`, type: 'png' });
}

const setScreen = (page: Page, screen: string) =>
  page.evaluate((s) => (window as unknown as StoreW).__whetzyStore.setState({ currentScreen: s }), screen);

for (const lang of ['es', 'en'] as const) {
  for (const width of [390, 1280]) {
    test(`47.8 capturas (${lang}, ${width} px)`, async ({ page }) => {
      test.setTimeout(240_000);
      await page.setViewportSize({ width, height: width === 390 ? 844 : 800 });
      await registerUser(page, { username: uniqueUsername(`e2e_c47_${lang}_`), displayName: 'Capturas' });
      await page.addInitScript((l) => {
        try { localStorage.setItem('whetzy_lang', l); } catch { /* sin almacenamiento */ }
      }, lang);
      await page.evaluate((l) => {
        const w = window as unknown as StoreW;
        w.__whetzyStore.setState({ user: { ...w.__whetzyStore.getState().user, language: l } });
      }, lang);
      const sfx = `${lang}-${width}`;

      await expect(page.getByTestId('home-active-track')).toBeVisible({ timeout: 15_000 });
      await shot(page, `hoy-${sfx}`);

      await page.getByRole('button', { name: lang === 'es' ? 'Ajustes' : 'Settings' }).click();
      await expect(page.getByRole('region', { name: lang === 'es' ? 'Ajustes' : 'Settings' })).toBeVisible();
      await shot(page, `ajustes-${sfx}`);
      await page.keyboard.press('Escape');

      await setScreen(page, 'tracks');
      const node = page.locator('main [data-testid="path-node"]').first();
      await expect(node).toBeVisible({ timeout: 15_000 });
      await shot(page, `camino-${sfx}`);
      await node.click();
      await expect(page.getByTestId('path-detail')).toBeVisible();
      await page.getByTestId('path-detail').scrollIntoViewIfNeeded();
      await shot(page, `camino-detalle-${sfx}`);

      for (const [name, screen] of [['practicar', 'practice'], ['cartera', 'wallet'], ['liga', 'league']] as const) {
        await setScreen(page, screen);
        await expect(page.getByTestId('home-active-track')).toHaveCount(0);
        await shot(page, `${name}-${sfx}`);
      }

      await page.route('**/api/v1/admin/**', (route) => {
        const url = new URL(route.request().url());
        const body = BODIES[url.pathname.slice(url.pathname.indexOf('/admin/'))];
        return body === undefined
          ? route.fallback()
          : route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
      });
      await page.goto('/admin');
      // Command Center: se recorre módulo a módulo y, dentro de cada uno, todas sus pestañas
      // (nombres de la propia pantalla, así vale en español y en inglés). Un módulo con una
      // sola pestaña no pinta barra: se captura tal cual.
      let n = 0;
      for (const module of ['overview', 'business', 'content', 'security', 'users']) {
        await openAdminModule(page, module);
        const tabs = page.getByRole('tab');
        const count = await tabs.count();
        for (let k = 0; k < Math.max(count, 1); k++) {
          if (count) {
            await tabs.nth(k).click();
            await expect(tabs.nth(k)).toHaveAttribute('aria-selected', 'true');
          }
          n += 1;
          const name = count ? ((await tabs.nth(k).innerText()).trim().toLowerCase()) : module;
          await shot(page, `admin-${n}-${name}-${sfx}`);
        }
      }
    });
  }
}
