import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { formatViolations, registerAndCompleteAQuiz, registerUser, uniqueUsername, waitForAnimations } from './helpers';

/**
 * 47.3 (criterio: «axe sin violaciones nuevas; CLS Hoy < 0,01»). El verificador
 * §7 cazó que ningún e2e medía el CLS de Hoy (esqueletos-pantallas mide Perfil,
 * Liga, Duelos y Cartera) ni pasaba axe con los Ajustes abiertos. Contra el
 * backend real; cada llamada a la API llega 800 ms tarde, para que misiones,
 * «Hoy toca» y bandas entren después de pintar (ADR-75). El alumno ha hecho antes un
 * quiz de 10 preguntas: sin skills practicadas la barra de bandas no se pinta y
 * el CLS no la mediría (verificador §7 de 47.3, segunda ronda).
 */
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'];

async function slowApi(page: Page) {
  await page.route('**/api/v1/**', async (route) => {
    if (route.request().method() === 'GET') await new Promise((r) => setTimeout(r, 800));
    await route.continue();
  });
}

for (const width of [390, 1280]) {
  test(`Hoy: CLS < 0,01 con la red lenta (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 800 });
    await registerAndCompleteAQuiz(page, { username: uniqueUsername('e2e_hoy47_'), displayName: 'Hoy' });
    await expect(page.getByTestId('home-active-track')).toBeVisible({ timeout: 15_000 });
    await slowApi(page);
    await page.reload();
    // Empieza a medir cuando Home ya está montada, pero mientras las llamadas
    // propias de la pantalla siguen retenidas por slowApi. Así no se cuentan
    // como CLS los cambios de ruta/autenticación anteriores a la pantalla.
    await expect(page.getByTestId('home-screen')).toBeVisible({ timeout: 20_000 });
    // Excluye la animación de entrada de la pantalla; la medición empieza
    // con Home estable mientras las respuestas API siguen retenidas.
    await waitForAnimations(page);
    // Manrope/JetBrains Mono are self-hosted with font-display: swap. Establish
    // final font metrics before measuring API-driven layout shifts.
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(() => {
          const w = window as unknown as { __cls: number; __clsSources: string[] };
          w.__cls = 0;
          w.__clsSources = [];
          type Shift = { value: number; hadRecentInput: boolean; sources?: { node?: Node; previousRect: DOMRectReadOnly; currentRect: DOMRectReadOnly }[] };
          new PerformanceObserver((list) => {
            for (const e of list.getEntries() as unknown as Shift[]) {
              if (e.hadRecentInput) continue;
              w.__cls += e.value;
              for (const src of e.sources ?? []) {
                const el = src.node as Element | undefined;
                w.__clsSources.push(`${e.value.toFixed(4)} ${el?.getAttribute?.('class') ?? el?.nodeName ?? '?'}: y ${Math.round(src.previousRect.y)}→${Math.round(src.currentRect.y)}, h ${Math.round(src.previousRect.height)}→${Math.round(src.currentRect.height)}`);
              }
            }
          }).observe({ type: 'layout-shift', buffered: false });
        });
    await expect(page.getByTestId('home-active-track')).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId('missions-count')).toBeVisible({ timeout: 20_000 });
    // ADR-75: «Hoy toca» y la banda de «Tu estado» entran cuando llega su API:
    // son las inserciones tardías que medir.
    await expect(page.getByTestId('home-today')).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId('home-band')).toBeVisible({ timeout: 20_000 });
    await expect(page.locator('[aria-busy="true"]:visible')).toHaveCount(0, { timeout: 20_000 });
    await page.waitForLoadState('networkidle', { timeout: 15_000 }).catch(() => {});
    await page.waitForTimeout(800);
    await waitForAnimations(page);
    const cls = await page.evaluate(() => (window as unknown as { __cls: number }).__cls);
    const sources = await page.evaluate(() => (window as unknown as { __clsSources: string[] }).__clsSources);
    expect(cls, `desplazamientos:\n${sources.join('\n')}`).toBeLessThan(0.01);
    // Y axe sobre esta misma Hoy, plegada y con el detalle abierto (barra de
    // bandas pintada; verificador §7 de 47.3, tercera ronda: los tests de axe de
    // abajo usan un alumno sin skills).
    await waitForAnimations(page);
    const folded = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    expect(folded.violations, formatViolations(folded.violations)).toHaveLength(0);
    // A 1280 px (53.22) el detalle ya viene abierto: solo se pulsa si está plegado.
    const detalle = page.getByRole('button', { name: /Ver detalle|Ocultar detalle/ });
    if ((await detalle.getAttribute('aria-expanded')) === 'false') await detalle.click();
    await expect(page.locator('[class*="bandBar_"]')).toBeVisible();
    await waitForAnimations(page);
    const open = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    expect(open.violations, formatViolations(open.violations)).toHaveLength(0);
  });
}

for (const lang of ['es', 'en'] as const) {
  test(`Hoy con los Ajustes abiertos: axe sin violaciones (${lang}, 390 px)`, async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    // registerUser rellena el formulario en español; el idioma va después.
    await registerUser(page, { username: uniqueUsername(`e2e_aj47_${lang}_`), displayName: 'Ajustes' });
    await page.evaluate((l) => {
      const w = window as unknown as { __whetzyStore: { getState: () => { user: object }; setState: (s: object) => void } };
      w.__whetzyStore.setState({ user: { ...w.__whetzyStore.getState().user, language: l } });
    }, lang);
    const name = lang === 'es' ? 'Ajustes' : 'Settings';
    await page.getByRole('button', { name }).click();
    await expect(page.getByRole('region', { name })).toBeVisible();
    await waitForAnimations(page);
    const r = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    expect(r.violations, formatViolations(r.violations)).toHaveLength(0);
  });
}
