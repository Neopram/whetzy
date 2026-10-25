import { test, expect, type Page } from '@playwright/test';
import { registerUser, uniqueUsername, waitForAnimations } from './helpers';

/**
 * 34.6 y 34.7 (criterio en docs/archive/LEDGER_HISTORY.md): capturas ES/EN de las
 * pantallas de los dos bloques, a 390 y 1280 px, contra el backend real. No se
 * simula nada: el perfil público es el del alumno recién creado y lo que en
 * local no existe (un certificado válido, el panel del dueño) sale en el estado
 * que vería cualquiera sin él. Deja las imágenes en `docs/ui-snapshots/34-cierre`.
 */
const SHOTS = '../docs/ui-snapshots/34-cierre';
type StoreW = { __whetzyStore: { getState: () => { user: Record<string, unknown> }; setState: (s: object) => void } };

async function shot(page: Page, name: string) {
  await page.waitForLoadState('networkidle', { timeout: 8_000 }).catch(() => {});
  await expect(page.locator('[data-boot-splash]')).toHaveCount(0, { timeout: 15_000 });
  await expect(page.locator('[aria-busy="true"]:visible')).toHaveCount(0, { timeout: 20_000 });
  await waitForAnimations(page);
  await page.screenshot({ path: `${SHOTS}/${name}.png`, type: 'png' });
}

// 34.6 (Perfil, Stats, Liga, Duelo, Preparación, Simulacro, Examen de ruta) y
// 34.7 (Instructor, Marketplace): pantallas internas, por el store como la app.
// El simulacro se abre como lo abre el alumno, con el botón de Preparación, que
// le pasa el formato del track; el Examen de ruta pide el suyo al backend. Antes
// se ponía la pantalla a pelo y salían las cifras por defecto del store, que no
// eran las del examen (verificador de 34.6, 2026-10-25).
const IN_APP: { name: string; screen: string; state?: object; via?: RegExp }[] = [
  { name: 'perfil', screen: 'profile' },
  { name: 'stats', screen: 'stats' },
  { name: 'liga', screen: 'league' },
  { name: 'duelo', screen: 'duels' },
  { name: 'preparacion', screen: 'readiness', state: { readinessTrackId: 'track09' } },
  { name: 'simulacro', screen: 'readiness', state: { readinessTrackId: 'track09' }, via: /Hacer simulacro ahora|Take a mock exam now/ },
  { name: 'examen-ruta', screen: 'trackexam', state: { trackExamTargetId: 'track01', trackExamKind: 'track_final' } },
  { name: 'instructor', screen: 'instructor' },
  { name: 'marketplace', screen: 'marketplace' },
];

for (const lang of ['es', 'en'] as const) {
  for (const width of [390, 1280]) {
    test(`34.6/34.7 capturas (${lang}, ${width} px)`, async ({ page }) => {
      test.setTimeout(240_000);
      await page.setViewportSize({ width, height: width === 390 ? 844 : 800 });
      const username = uniqueUsername(`e2e_cap_${lang}_`);
      // registerUser rellena el formulario en español; el idioma va después.
      await registerUser(page, { username, displayName: 'Capturas' });
      // i18n.ts lee el idioma de aquí al arrancar: así las rutas propias (que
      // recargan la página) también salen en el idioma de la captura.
      await page.addInitScript((l) => {
        try { localStorage.setItem('whetzy_lang', l); } catch { /* sin almacenamiento */ }
      }, lang);
      await page.evaluate((l) => {
        const w = window as unknown as StoreW;
        w.__whetzyStore.setState({ user: { ...w.__whetzyStore.getState().user, language: l } });
      }, lang);
      const sfx = `${lang}-${width}`;

      for (const { name, screen, state, via } of IN_APP) {
        await page.evaluate(([s, extra]) => {
          (window as unknown as StoreW).__whetzyStore.setState({ ...(extra as object), currentScreen: s });
        }, [screen, state ?? {}] as const);
        if (via) await page.getByRole('button', { name: via }).click();
        await expect(page.getByTestId('home-active-track')).toHaveCount(0);
        await shot(page, `${name}-${sfx}`);
        await page.evaluate(() => (window as unknown as StoreW).__whetzyStore.setState({ currentScreen: 'home' }));
        await expect(page.getByTestId('home-active-track')).toBeVisible({ timeout: 15_000 });
      }

      // Rutas propias. El perfil público es el del alumno de esta prueba; el
      // certificado, uno que no existe; /admin, con un alumno que no es el dueño.
      const paths: [string, string][] = [
        ['perfil-publico-desactivado', `/u/${username}`],
        ['certificado-no-existe', '/certificate/E2E-NO-EXISTE'],
        ['admin-sin-permiso', '/admin'],
        ['legal-privacidad', '/privacy'],
        ['legal-terminos', '/terms'],
        ['evidencia', '/evidence'],
        ['borrar-cuenta', '/delete-account'],
      ];
      for (const [name, path] of paths) {
        await page.goto(path);
        await expect(page.locator('h1, h2').first()).toBeVisible({ timeout: 15_000 });
        await shot(page, `${name}-${sfx}`);
      }
    });
  }
}

// 34.3: «/_ui con cada componente en sus variantes; capturas en el PR». Solo
// existe en desarrollo (App.tsx lo carga con import.meta.env.DEV y
// scripts/check-dev-only.mjs vigila que no llegue al build), por eso sus rótulos
// de ejemplo van en español sin i18n. Página entera, oscuro y claro.
for (const theme of ['dark', 'light'] as const) {
  for (const width of [390, 1280]) {
    test(`34.3 /_ui (${theme}, ${width} px)`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.addInitScript((th) => {
        try { localStorage.setItem('whetzy_theme', th); } catch { /* sin almacenamiento */ }
      }, theme);
      await page.goto('/_ui');
      await expect(page.getByTestId('uikit-bottomnav')).toBeVisible();
      await waitForAnimations(page);
      await page.screenshot({ path: `${SHOTS}/ui-kit-${theme}-${width}.png`, fullPage: true });
      // Modal y Sheet solo se ven abiertos: una captura de cada uno.
      for (const [name, file] of [['Abrir Modal', 'modal'], ['Abrir Sheet', 'sheet']] as const) {
        await page.getByRole('button', { name }).click();
        await expect(page.getByRole('dialog')).toBeVisible();
        await waitForAnimations(page);
        await page.screenshot({ path: `${SHOTS}/ui-kit-${file}-${theme}-${width}.png` });
        await page.keyboard.press('Escape');
        await expect(page.getByRole('dialog')).toHaveCount(0);
      }
    });
  }
}
