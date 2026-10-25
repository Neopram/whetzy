import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { formatViolations, waitForAnimations } from './helpers';

/**
 * Landing en móvil (COMPETENCIA.md §A.2e, 2026-10-24): Brilliant y Duolingo
 * enseñan el producto en la primera pantalla del móvil; Whetzy lo dejaba debajo
 * de las cifras, fuera de los 844 px de un iPhone. La vista previa del quiz
 * (`HeroQuizMock`) tiene que empezar dentro de la primera pantalla, sin mover nada
 * al cargar, y en escritorio sigue a la derecha del titular.
 */
const MOCK = { es: 'Ejemplo de pregunta en Whetzy', en: 'Example of a Whetzy question' };
const CTA = { es: 'Empieza gratis', en: 'Start free' };

for (const lang of ['es', 'en'] as const) test(`390 px (${lang}): la vista previa del producto empieza en la primera pantalla`, async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript((l) => {
    try { localStorage.setItem('whetzy_lang', l); } catch { /* sin almacenamiento */ }
  }, lang);
  await page.addInitScript(() => {
    (window as unknown as { __cls: number }).__cls = 0;
    new PerformanceObserver((list) => {
      for (const e of list.getEntries() as unknown as { value: number; hadRecentInput: boolean }[]) {
        if (!e.hadRecentInput) (window as unknown as { __cls: number }).__cls += e.value;
      }
    }).observe({ type: 'layout-shift', buffered: true });
  });
  await page.goto('/landing');
  const mock = page.getByRole('figure', { name: MOCK[lang] });
  await expect(mock).toBeVisible();
  await waitForAnimations(page);

  const box = await mock.boundingBox();
  expect(box, 'la vista previa tiene caja').not.toBeNull();
  expect(box!.y, `la vista previa empieza a ${Math.round(box!.y)} px`).toBeLessThan(844 - 80);

  // Lo que ya había arriba sigue arriba: titular y CTA antes que la vista previa.
  const h1 = await page.locator('[data-lcp="hero"]').boundingBox();
  expect(h1!.y).toBeLessThan(box!.y);
  const cta = await page.getByRole('link', { name: CTA[lang] }).nth(1).boundingBox();
  expect(cta!.y + cta!.height).toBeLessThanOrEqual(844);

  // Las cifras del hero siguen ahí, debajo de la vista previa.
  const stats = await page.locator('dl').first().boundingBox();
  expect(stats!.y).toBeGreaterThan(box!.y);

  const cls = await page.evaluate(() => (window as unknown as { __cls: number }).__cls);
  expect(cls, `CLS ${cls}`).toBeLessThan(0.01);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);

  const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(axe.violations, formatViolations(axe.violations)).toHaveLength(0);
});

test('1280 px: la vista previa sigue a la derecha del titular', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto('/landing');
  const mock = await page.getByRole('figure', { name: MOCK.es }).boundingBox();
  const h1 = await page.locator('[data-lcp="hero"]').boundingBox();
  expect(mock!.x).toBeGreaterThan(h1!.x + h1!.width - 1);
});
