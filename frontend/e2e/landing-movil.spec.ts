import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { formatViolations, waitForAnimations } from './helpers';

/**
 * Landing en móvil (COMPETENCIA.md §A.2e, 2026-10-24): Brilliant y Duolingo
 * enseñan el producto en la primera pantalla del móvil; Whetzy lo dejaba debajo
 * de las cifras, fuera de los 844 px de un iPhone. La vista previa del quiz
 * tiene que empezar dentro de la primera pantalla, sin mover nada al cargar, y
 * en escritorio sigue a la derecha del titular. 49.3 (ADR-80 §E): la vista previa
 * es la demo con una pregunta real (`HeroQuizDemo`), y el botón principal crea la
 * cuenta y anuncia la prueba de nivel.
 */
const MOCK = {
  es: 'Pregunta real del catálogo de AWS Cloud Practitioner (CLF-C02)',
  en: 'A real question from the AWS Cloud Practitioner (CLF-C02) catalogue',
};
// 53.21 (ADR-94): el botón principal del hero es «Empieza gratis»; la prueba de nivel se anuncia en la nota de debajo.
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
  // El hero es la primera <section>: la barra también tiene «Empieza gratis» y saldría primero.
  const cta = await page.locator('section').first().getByRole('link', { name: CTA[lang] }).first().boundingBox();
  expect(cta!.y + cta!.height).toBeLessThanOrEqual(844);

  // ADR-98: no mostramos contadores públicos del banco ni de rutas en la portada.
  // La prueba valida la demo real, no inventa cifras para satisfacer un selector antiguo.
  await expect(page.locator('dl')).toHaveCount(0);
  await expect(page.locator('section').first().getByRole('link', { name: CTA[lang] })).toBeVisible();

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

// 49.3 (ADR-80 §E): la pregunta llega en el HTML pre-renderizado y el clic funciona en cuanto
// carga el JS. Al responder pinta la primera marca y el mapa, sin prometer que se guarde.
for (const lang of ['es', 'en'] as const) test(`390 px (${lang}): la demo se responde y pinta la primera marca`, async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript((l) => {
    try { localStorage.setItem('whetzy_lang', l); } catch { /* sin almacenamiento */ }
  }, lang);
  await page.goto('/landing');
  const demo = page.getByRole('figure', { name: MOCK[lang] });
  await expect(demo.getByTestId('evidence-marks')).toHaveCount(0);
  await demo.getByRole('button', { name: lang === 'es' ? 'Fiabilidad' : 'Reliability' }).click();
  // 53.15: como en el simulacro, se elige y luego se comprueba.
  await demo.getByRole('button', { name: lang === 'es' ? 'Comprobar' : 'Check' }).click();
  const marks = demo.getByTestId('evidence-marks');
  await expect(marks).toBeVisible();
  await expect(marks.locator('[data-cell="ok"]')).toHaveCount(1);
  await expect(demo.getByTestId('exam-map')).toBeVisible();
  await expect(demo.getByRole('link', { name: /Well-Architected/ })).toHaveAttribute('href', /docs\.aws\.amazon\.com/);
  await expect(demo).toContainText(lang === 'es' ? 'no se guarda' : 'not saved');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await waitForAnimations(page);
  const axe = await new AxeBuilder({ page }).include('figure').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(axe.violations, formatViolations(axe.violations)).toHaveLength(0);
});
