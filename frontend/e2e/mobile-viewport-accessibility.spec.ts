import { test, expect } from '@playwright/test';
import { registerUser, uniqueUsername } from './helpers';

const VIEWPORTS = [
  { name: 'compact portrait', width: 320, height: 640 },
  { name: 'large portrait', width: 390, height: 844 },
  { name: 'landscape phone', width: 844, height: 390 },
] as const;

for (const viewport of VIEWPORTS) {
  test(`mobile auth and home layout remain usable at ${viewport.name} (${viewport.width}×${viewport.height})`, async ({
    browser,
  }) => {
    const context = await browser.newContext({
      viewport: { width: viewport.width, height: viewport.height },
      isMobile: true,
      hasTouch: true,
      deviceScaleFactor: 2,
    });
    const page = await context.newPage();

    try {
      await page.goto('/auth');
      await expect(page.getByRole('button', { name: 'Crear cuenta' })).toBeVisible();

      const formMetrics = await page.evaluate(() => {
        const visible = (element: Element) => {
          const rect = element.getBoundingClientRect();
          const style = getComputedStyle(element);
          return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
        };
        const inputs = Array.from(document.querySelectorAll('input'))
          .filter(visible)
          .map((input) => Number.parseFloat(getComputedStyle(input).fontSize));
        const submit = Array.from(document.querySelectorAll('button'))
          .find((button) => button.textContent?.includes('EMPEZAR A APRENDER'));
        const viewportMeta = document.querySelector('meta[name="viewport"]')?.getAttribute('content') ?? '';
        return {
          viewportWidth: window.innerWidth,
          documentWidth: document.documentElement.scrollWidth,
          inputFontSizes: inputs,
          submitHeight: submit?.getBoundingClientRect().height ?? 0,
          viewportMeta,
          safeBottomToken: getComputedStyle(document.documentElement).getPropertyValue('--safe-bottom').trim(),
        };
      });

      expect(formMetrics.documentWidth).toBeLessThanOrEqual(formMetrics.viewportWidth);
      expect(formMetrics.inputFontSizes.length).toBeGreaterThan(0);
      expect(formMetrics.inputFontSizes.every((size) => size >= 16)).toBe(true);
      expect(formMetrics.submitHeight).toBeGreaterThanOrEqual(44);
      expect(formMetrics.viewportMeta).toContain('viewport-fit=cover');
      expect(formMetrics.safeBottomToken).not.toBe('');

      const nameInput = page.getByLabel('Nombre');
      await nameInput.focus();
      await expect(nameInput).toBeFocused();
      const focusedRect = await nameInput.boundingBox();
      expect(focusedRect).not.toBeNull();
      expect(focusedRect!.y).toBeGreaterThanOrEqual(0);
      expect(focusedRect!.y + focusedRect!.height).toBeLessThanOrEqual(viewport.height);

      await registerUser(page, {
        username: uniqueUsername(`e2e_mobile_${viewport.width}_`),
        displayName: 'E2E Mobile Viewport',
      });

      await expect(page.getByRole('button', { name: 'Hoy', exact: true })).toBeVisible();
      const homeWidth = await page.evaluate(() => ({
        viewport: window.innerWidth,
        document: document.documentElement.scrollWidth,
      }));
      expect(homeWidth.document).toBeLessThanOrEqual(homeWidth.viewport);
    } finally {
      await context.close();
    }
  });
}
