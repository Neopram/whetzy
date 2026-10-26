import { test, expect } from '@playwright/test';

/**
 * 19.2 (ADR-13): el botón «Continuar con Apple» cumple la HIG de Apple para
 * botones propios (Human Interface Guidelines › Sign in with Apple › Creating a
 * custom Sign in with Apple button, leída el 2026-10-26):
 * - el título mide el 43 % del alto del botón («the title's font size would be
 *   43% of the button's height»), con el mínimo de 140 × 30;
 * - fondo, logo y título solo en blanco o negro, también al pasar el ratón
 *   («The overall color needs to remain black or white»);
 * - al menos un 8 % del ancho entre el título y el borde derecho.
 * App Review evalúa los botones propios; el botón solo sale si el servidor
 * ofrece Apple (H.2), así que aquí se fija la lista de proveedores.
 */
test.beforeEach(async ({ page }) => {
  await page.route('**/api/v1/auth/oauth/providers', (route) =>
    route.fulfill({ json: { providers: ['apple', 'google'] } }),
  );
});

const PURE = ['rgb(0, 0, 0)', 'rgb(255, 255, 255)'];

for (const theme of ['dark', 'light'] as const) {
  test(`botón de Apple según la HIG (${theme})`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('whetzy_theme', t), theme);
    await page.goto('/auth');
    const btn = page.getByRole('button', { name: 'Continuar con Apple' });
    await expect(btn).toBeVisible({ timeout: 10_000 });

    const medir = () => btn.evaluate((el) => {
      const cs = getComputedStyle(el);
      const box = el.getBoundingClientRect();
      const text = [...el.childNodes].find((n) => n.nodeType === Node.TEXT_NODE && n.textContent?.trim());
      const range = document.createRange();
      range.selectNodeContents(text!);
      const t = range.getBoundingClientRect();
      return {
        height: box.height, width: box.width, fontSize: parseFloat(cs.fontSize),
        bg: cs.backgroundColor, color: cs.color, filter: cs.filter, rightGap: box.right - t.right,
      };
    });

    const m = await medir();
    expect(m.width).toBeGreaterThanOrEqual(140);
    expect(m.height).toBeGreaterThanOrEqual(30);
    // 43 % del alto, redondeado a px entero como hace la HIG (44 → 19, 56 → 24).
    expect(Math.round(m.height * 0.43)).toBe(Math.round(m.fontSize));
    expect(PURE).toContain(m.bg);
    expect(PURE).toContain(m.color);
    expect(m.bg).not.toBe(m.color);
    expect(m.rightGap).toBeGreaterThanOrEqual(m.width * 0.08);

    await btn.hover();
    const h = await medir();
    expect(h.bg).toBe(m.bg);
    expect(h.color).toBe(m.color);
    expect(h.filter).toBe('none');
  });
}
