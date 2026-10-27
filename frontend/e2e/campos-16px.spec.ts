import { test, expect, type Page } from '@playwright/test';
import { registerUser, uniqueUsername } from './helpers';

/**
 * 50.1 (ADR-81 #1): en el móvil, ningún campo de texto por debajo de 16px.
 * iOS Safari acerca la pantalla al enfocar un campo más pequeño, y el
 * `font-size: var(--le-fs-input)` de global.css (≤ 480px) lo pisa cualquier
 * clase de un módulo: medido el 2026-10-27, los cuatro campos de /auth salían
 * a 15px. Aquí se mide el tamaño calculado, no el CSS: lo que ve el navegador.
 */
test.use({ viewport: { width: 390, height: 844 } });

const MIN_PX = 16;
const FIELDS = 'input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=hidden]):not([type=file]):not([type=color]), select, textarea';

type Finding = { where: string; field: string; px: number };

async function measure(page: Page, where: string): Promise<Finding[]> {
  const found = await page.$$eval(FIELDS, (els) => els.flatMap((el) => {
    const e = el as HTMLInputElement;
    const r = e.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return [];
    const st = getComputedStyle(e);
    if (st.display === 'none' || st.visibility === 'hidden') return [];
    const label = e.getAttribute('aria-label') || e.name || e.id || e.placeholder || e.type || e.tagName;
    return [{ field: `<${e.tagName.toLowerCase()}> ${label}`, px: parseFloat(st.fontSize) }];
  }));
  return found.filter((f) => f.px < MIN_PX).map((f) => ({ where, ...f }));
}

function report(findings: Finding[], seen: number) {
  const summary = findings.map((f) => `${f.where}: ${f.field} — ${f.px}px`).join('\n');
  // Una guarda que no mide nada no vigila nada.
  expect(seen, 'no se encontró ningún campo que medir').toBeGreaterThan(0);
  expect(findings, summary).toHaveLength(0);
}

test('sin sesión: /auth, /login, /register, /landing, /delete-account y /reset-password', async ({ page }) => {
  const findings: Finding[] = [];
  let seen = 0;
  for (const path of ['/auth', '/login', '/register', '/landing', '/delete-account', '/reset-password?token=e2e-no-valido']) {
    await page.goto(path);
    await expect(page.locator('h1, h2').first()).toBeVisible({ timeout: 15_000 });
    seen += await page.locator(FIELDS).count();
    findings.push(...await measure(page, path));
  }
  report(findings, seen);
});

type StoreW = { __whetzyStore: { setState: (s: object) => void } };

test('con sesión: Rutas (glosario), Cartera, Duelos, Marketplace e Instructor', async ({ page }) => {
  test.setTimeout(120_000);
  await registerUser(page, { username: uniqueUsername('e2e_campos_'), displayName: 'Campos 16' });
  const findings: Finding[] = [];
  let seen = 0;

  await page.getByRole('button', { name: 'Rutas' }).click();
  await expect(page.getByTestId('path-detail')).toBeVisible({ timeout: 20_000 });
  await page.getByRole('tab', { name: 'Glosario' }).click();
  await expect(page.locator('input[type=search]')).toBeVisible({ timeout: 20_000 });
  seen += await page.locator(FIELDS).count();
  findings.push(...await measure(page, 'tracks (glosario)'));

  // Cada pantalla se mide cuando ya enseña su propio campo: si no, se mide la
  // anterior (la primera versión midió el glosario como si fuera Cartera).
  const screens: { screen: string; field: ReturnType<Page['locator']>; open?: () => Promise<void> }[] = [
    { screen: 'wallet', field: page.getByPlaceholder('Ingresa tu código') },
    // El formulario del reto sale al pulsar «Retar».
    { screen: 'duels', field: page.getByPlaceholder('Nombre de usuario'), open: () => page.getByRole('button', { name: 'Retar' }).click() },
    { screen: 'marketplace', field: page.getByPlaceholder('Buscar cursos...') },
  ];
  for (const { screen, field, open } of screens) {
    await page.evaluate((s) => (window as unknown as StoreW).__whetzyStore.setState({ currentScreen: s }), screen);
    if (open) await open();
    await expect(field).toBeVisible({ timeout: 20_000 });
    seen += await page.locator(FIELDS).count();
    findings.push(...await measure(page, screen));
  }

  // Instructor (verificador §7 de 50.1: se había dejado fuera con una razón
  // falsa; `.formGroup input` los ponía a 15 px). Un alumno no ve el panel, así
  // que se abre como instructor con la API de instructor simulada.
  await page.route('**/api/v1/instructor/profile', (r) => r.fulfill({ json: { display_name: 'Campos 16', bio: null, avatar_url: null, website: null } }));
  await page.route('**/api/v1/instructor/courses', (r) => r.fulfill({ json: [] }));
  await page.evaluate(() => {
    const w = window as unknown as { __whetzyStore: { getState: () => { user: object }; setState: (s: object) => void } };
    w.__whetzyStore.setState({ user: { ...w.__whetzyStore.getState().user, canCreateCourses: true }, currentScreen: 'instructor' });
  });
  await expect(page.locator('#display_name')).toBeVisible({ timeout: 20_000 });
  seen += await page.locator(FIELDS).count();
  findings.push(...await measure(page, 'instructor (perfil)'));
  await page.getByRole('button', { name: 'Cursos', exact: true }).click();
  await page.getByRole('button', { name: 'Publicar curso' }).click();
  await expect(page.locator('#ic-title')).toBeVisible({ timeout: 20_000 });
  seen += await page.locator(FIELDS).count();
  findings.push(...await measure(page, 'instructor (curso nuevo)'));
  report(findings, seen);
});

// Verificador §7 de 50.1, ronda 2: con el iPhone en horizontal (844 px) y en un
// iPad (768 px) los campos medían 15 px, porque los 16 px solo valían hasta 480
// px de ancho. En una pantalla táctil (`hasTouch` → `pointer: coarse`) da igual
// el ancho.
for (const { name, viewport } of [
  { name: 'móvil en horizontal', viewport: { width: 844, height: 390 } },
  { name: 'iPad en vertical', viewport: { width: 768, height: 1024 } },
]) {
  test.describe(`pantalla táctil: ${name}`, () => {
    test.use({ viewport, hasTouch: true });

    test(`/auth, /login, /landing y /delete-account a 16 px (${viewport.width}×${viewport.height})`, async ({ page }) => {
      const findings: Finding[] = [];
      let seen = 0;
      for (const path of ['/auth', '/login', '/landing', '/delete-account']) {
        await page.goto(path);
        await expect(page.locator('h1, h2').first()).toBeVisible({ timeout: 15_000 });
        seen += await page.locator(FIELDS).count();
        findings.push(...await measure(page, `${path} @${viewport.width}`));
      }
      report(findings, seen);
    });
  });
}
