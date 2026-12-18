import { test, expect, type Route } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { formatViolations, openAdminModule, openAdminTab, registerUser, uniqueUsername, waitForAnimations } from './helpers';

// 47.9: respuestas con la forma real de cada endpoint (src/test/fixtures/adminBodies.json,
// comprobadas contra el contrato compartido en adminContract.test.ts). El mock viejo
// inventaba campos (`total_users` en /metrics/users) y tapaba que el panel no los recibía.
const BODIES: Record<string, unknown> = JSON.parse(
  // Los specs son módulos ES: la ruta sale de import.meta.url (e2e.esm.test.ts).
  readFileSync(fileURLToPath(new URL('../src/test/fixtures/adminBodies.json', import.meta.url)), 'utf8'),
).bodies;

async function serveAdminBodies(page: import('@playwright/test').Page) {
  // Owner-screen E2Es test the rendered client journey with synthetic admin
  // responses. Elevate only the /auth/me response in this browser context;
  // the real backend remains untouched, and backend integration tests continue
  // to prove that actual owner + 2FA credentials are required by every endpoint.
  await page.route('**/api/v1/auth/me', async (route) => {
    const response = await route.fetch();
    if (!response.ok()) return route.fulfill({ response });
    const body = await response.json() as Record<string, unknown>;
    return route.fulfill({ response, json: { ...body, is_owner: true } });
  });

  await page.route('**/api/v1/admin/**', (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname.slice(url.pathname.indexOf('/admin/'));
    const body = BODIES[path];
    return body === undefined
      ? route.fallback()
      : route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
  });
}

/**
 * 44.3 (docs/PLAN_BACKOFFICE.md): pestañas «Usuarios» y «Registro».
 *
 * El dueño necesita rol `owner` y 2FA activa, que un e2e no puede darse a sí
 * mismo sin tocar la base: por eso el primer test simula las rutas
 * `/admin/users*` y `/admin/action-log` y comprueba la pantalla de verdad (lo
 * que se manda y lo que se ve). Las reglas del servidor —solo el dueño, 2FA,
 * motivo, 90 días, registro— las cubren los tests de integración contra
 * Postgres de 44.1 y 44.2. El segundo test va contra el backend real.
 */

const ANA = {
  id: '11111111-2222-3333-4444-555555555555',
  account: {
    username: 'anabanana', display_name: 'Ana', email: 'federica@gmail.com', email_verified: false,
    language: 'es', status: 'active', role: 'user', created_at: '2026-10-01T10:00:00Z', last_active: null,
  },
  plan: {
    subscription_tier: null, subscription_status: null, subscription_expires_at: null, subscription_provider: null,
    paddle_subscription_id: null, granted_tier: null, granted_tier_expires_at: null, certification_purchases: [],
  },
  progress: { target_track_id: null, target_certification_id: null, skills_practiced: 3, answers: 42, level: 2, current_streak: 1 },
  // Con un elemento cada una, para que la ficha pinte (y axe revise) esas listas
  // y su traducción (verificador §7 de 47.9, ronda 3).
  security: { recent_events: [{ action: 'login_failed', result: 'failed', timestamp: '2026-10-24T08:00:00Z' }] },
  gdpr: { pending: [{ type: 'export', status: 'pending', created_at: '2026-10-22T00:00:00Z' }] },
};

for (const width of [390, 1280]) {
  test(`el dueño busca, abre una ficha y regala un plan (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await registerUser(page, { username: uniqueUsername('e2e_adm_'), displayName: 'Dueño' });

    const sent: { url: string; body: unknown }[] = [];
    const json = (route: Route, body: unknown) => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
    // La pestaña que abre por defecto (Resumen) también es del dueño: sin
    // simularla, el 403 real pinta el aviso «solo para el dueño» (34.8).
    await serveAdminBodies(page);
    await page.route('**/api/v1/admin/users?**', (r) => json(r, {
      items: [{ id: ANA.id, username: 'anabanana', email_masked: 'fe***@gmail.com', created_at: ANA.account.created_at, status: 'active' }],
      page: 1, page_size: 20, total: 1,
    }));
    await page.route(`**/api/v1/admin/users/${ANA.id}`, (r) => json(r, ANA));
    await page.route(`**/api/v1/admin/users/${ANA.id}/actions/*`, (r) => {
      sent.push({ url: r.request().url(), body: r.request().postDataJSON() });
      return json(r, { ok: true, action: 'grant_plan', data: {} });
    });

    await page.goto('/admin');
    await openAdminTab(page, 'Usuarios');
    await page.getByLabel('Buscar por email, usuario o id').fill('fede');
    await page.getByRole('button', { name: 'Buscar', exact: true }).click();
    await expect(page.getByText('fe***@gmail.com')).toBeVisible();
    await page.getByRole('button', { name: /anabanana/ }).click();
    await expect(page.getByRole('heading', { name: 'Ficha de anabanana' })).toBeVisible();
    await expect(page.getByText('federica@gmail.com')).toBeVisible();
    await expect(page.getByText(/Entrada fallida · Falló/)).toBeVisible();
    await expect(page.getByText('Exportación')).toBeVisible();

    // Las pestañas pasan de color en 150 ms: axe a mitad de la transición mide
    // contrastes que no existen (CI de #335: 3,32:1 y 3,22:1 en Resumen/Crecimiento).
    await waitForAnimations(page);
    const axeFicha = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
    expect(axeFicha.violations, formatViolations(axeFicha.violations)).toHaveLength(0);
    // Sin desbordamiento horizontal a 390 px.
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    await page.screenshot({ path: `../docs/ui-snapshots/44.3/ficha-es-${width}.png`, fullPage: true });

    await page.getByRole('button', { name: 'Regalar plan' }).click();
    const confirmar = page.getByRole('button', { name: 'Confirmar' });
    await expect(confirmar).toBeDisabled();
    await page.getByLabel('Días (1–90)').fill('45');
    await page.getByLabel('Motivo (obligatorio)').fill('probador del piloto');
    await page.screenshot({ path: `../docs/ui-snapshots/44.3/regalar-plan-es-${width}.png` });
    await confirmar.click();
    await expect(page.getByRole('status').filter({ hasText: 'Hecho: Regalar plan.' })).toBeVisible();
    expect(sent).toEqual([{ url: expect.stringContaining('/actions/grant_plan'), body: { reason: 'probador del piloto', tier: 'pro', days: 45 } }]);
  });
}

test('un visitante anónimo que abre /admin recibe autenticación antes de montar el panel', async ({ page }) => {
  const adminRequests: string[] = [];
  page.on('request', (request) => {
    const url = new URL(request.url());
    if (url.pathname.startsWith('/api/v1/admin/')) adminRequests.push(url.pathname);
  });

  await page.goto('/admin');
  await expect(page.getByRole('button', { name: 'Iniciar sesión' })).toBeVisible({ timeout: 15_000 });
  expect(adminRequests).toEqual([]);
});

test('un alumno no ve «Admin» en su perfil y el deep-link queda bloqueado por la ruta', async ({ page }) => {
  await registerUser(page, { username: uniqueUsername('e2e_alu_'), displayName: 'Alumno' });
  await page.getByRole('button', { name: 'Yo', exact: true }).click();
  await expect(page.getByRole('button', { name: /Panel de administración|Admin/ })).toHaveCount(0);

  // La navegación directa pasa primero por la hidratación de /auth/me y la
  // guarda del cliente. Un alumno no debe montar el Command Center ni llegar
  // a disparar consultas administrativas; las pruebas del backend siguen
  // cubriendo independientemente los 401/403 de cada endpoint protegido.
  const adminRequests: string[] = [];
  page.on('request', (request) => {
    const url = new URL(request.url());
    if (url.pathname.startsWith('/api/v1/admin/')) adminRequests.push(url.pathname);
  });
  await page.goto('/admin');
  await expect(page.getByText('Este panel es solo para la cuenta del dueño.')).toBeVisible();
  expect(adminRequests).toEqual([]);
  await expect(page.getByRole('tab', { name: 'Usuarios', exact: true })).toHaveCount(0);

});

test('Ingresos permite revisar conflictos de billing sin ejecutar operaciones externas', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 900 });
  await registerUser(page, { username: uniqueUsername('e2e_bill_review_'), displayName: 'Dueño' });
  await serveAdminBodies(page);

  const sent: { url: string; body: unknown }[] = [];
  await page.route('**/api/v1/admin/billing/provider-events/*/review', async (route) => {
    sent.push({ url: route.request().url(), body: route.request().postDataJSON() });
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        id: '8d0b1c8b-2e78-44aa-81e6-40da3f509d17',
        event_id: 'evt_admin_contract_review',
        status: 'reviewed',
      }),
    });
  });

  await page.goto('/admin');
  await openAdminModule(page, 'overview');
  await openAdminTab(page, 'Ingresos');
  await expect(page.getByRole('heading', { name: 'Conflictos entre proveedores' })).toBeVisible();
  await expect(page.getByText('INITIAL_PURCHASE')).toBeVisible();
  await expect(page.getByText(/no reembolsa ni cancela suscripciones/i)).toBeVisible();

  await page.getByRole('button', { name: 'Revisar', exact: true }).click();
  await page.getByLabel('Motivo / resultado de la revisión').fill('Revisado manualmente fuera del proveedor');
  await page.getByRole('button', { name: 'Guardar revisión' }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Revisión registrada en el registro administrativo.' })).toBeVisible();

  expect(sent).toHaveLength(1);
  expect(sent[0].url).toContain('/admin/billing/provider-events/8d0b1c8b-2e78-44aa-81e6-40da3f509d17/review');
  expect(sent[0].body).toEqual({ reason: 'Revisado manualmente fuera del proveedor' });
});


// 47.9: cada pestaña del panel, con datos de forma real, sin violaciones de axe y
// sin desbordar a 390 px.
for (const width of [390, 1280]) {
  test(`panel del dueño: cada pestaña pinta sus datos, axe limpio (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await registerUser(page, { username: uniqueUsername('e2e_pan_'), displayName: 'Dueño' });
    await serveAdminBodies(page);
    await page.goto('/admin');
    await openAdminModule(page, 'overview');
    await expect(page.getByTestId(/^kpi-/).first()).toBeVisible();
    for (const tab of ['Resumen', 'Crecimiento', 'Ingresos', 'Economía', 'Contenido', 'Operación', 'Seguridad', 'RGPD', 'Reportes']) {
      await openAdminTab(page, tab);
      await expect(page.getByRole('heading', { level: 2 }).first()).toBeVisible();
      await expect(page.getByText(/undefined|NaN/)).toHaveCount(0);
      await waitForAnimations(page);
      const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
      expect(axe.violations, `${tab}: ${formatViolations(axe.violations)}`).toHaveLength(0);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), tab).toBe(true);
    }
  });
}

// Slice 2 (Content Studio, solo lectura): el árbol, el inspector con la validación y la vista
// previa del alumno, con la misma regla que las demás pantallas del panel: axe limpio y sin
// desbordar a 390 px. Los datos son los del contrato compartido (`adminBodies.json`).
for (const width of [390, 1280]) {
  test(`Content Studio: árbol, inspector y vista previa, axe limpio (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await registerUser(page, { username: uniqueUsername('e2e_studio_'), displayName: 'Dueño' });
    await serveAdminBodies(page);
    await page.goto('/admin');
    // El borrador: validar y pedir el parche son cálculos del servidor; aquí responden fixtures.
    await page.route('**/api/v1/admin/content/studio/validate', (r) =>
      r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ checked: true, reason: null, issues: [] }) }));
    await page.route('**/api/v1/admin/content/studio/diff', (r) =>
      r.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify({
          patch: '--- a/content/x.json\n+++ b/content/x.json\n@@ -1 +1 @@\n-a\n+b\n',
          changes: [{ index: 0, id: 'q010101001', fields: ['source'], bumps_version: false, effects: { in_database: true, from_version: 2, to_version: 2, responses: 64, elo_updates: 64, notes: [] } }],
        }),
      }));
    await openAdminModule(page, 'contentStudio');
    await page.locator('[data-studio-file^="questions/"]').first().click();
    await page.locator('[data-studio-item]').first().click();
    await expect(page.locator('[data-preview="choice"]')).toBeVisible();
    // Con el formulario del borrador y el parche a la vista: la parte más densa de la pantalla.
    await page.getByRole('button', { name: 'Editar este elemento' }).click();
    await page.getByLabel('Fuente', { exact: true }).fill('otra fuente');
    await page.getByRole('button', { name: 'Preparar parche' }).click();
    await expect(page.locator('[data-patch-text]')).toBeVisible();
    await expect(page.getByText(/undefined|NaN/)).toHaveCount(0);
    await waitForAnimations(page);
    const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
    expect(axe.violations, formatViolations(axe.violations)).toHaveLength(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    // Nada de lo que hay en las ventanas guarda ni publica. Se mira dentro de <main>: el botón de la
    // ventana en el dock se llama «… Cambios sin guardar» mientras hay borrador, y eso no es una acción.
    await expect(page.getByRole('main').getByRole('button', { name: /guardar|publicar|save|publish/i })).toHaveCount(0);
  });
}

// Slice 5 (Academic Intelligence, solo lectura): calibración y preguntas por versión. Mismas
// reglas que el resto del panel: axe limpio, sin desbordar a 390 px, sin NaN ni undefined.
for (const width of [390, 1280]) {
  test(`Academic Intelligence: calibración y preguntas, axe limpio (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await registerUser(page, { username: uniqueUsername('e2e_acad_'), displayName: 'Dueño' });
    await serveAdminBodies(page);
    await page.goto('/admin');
    await openAdminModule(page, 'academic');
    await expect(page.getByRole('heading', { name: 'Preguntas que se apartan de lo esperado' }).first()).toBeVisible();
    await expect(page.getByText(/Muestra insuficiente/).first()).toBeVisible();
    await expect(page.getByText(/undefined|NaN/)).toHaveCount(0);
    await waitForAnimations(page);
    const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
    expect(axe.violations, formatViolations(axe.violations)).toHaveLength(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  });
}

  await registerUser(page, { username: uniqueUsername('e2e_alu_'), displayName: 'Alumno' });
  await page.getByRole('button', { name: 'Yo', exact: true }).click();
  await expect(page.getByRole('button', { name: /Panel de administración|Admin/ })).toHaveCount(0);

  // La navegación directa pasa primero por la hidratación de /auth/me y la
  // guarda del cliente. Un alumno no debe montar el Command Center ni llegar
  // a disparar consultas administrativas; las pruebas del backend siguen
  // cubriendo independientemente los 401/403 de cada endpoint protegido.
  const adminRequests: string[] = [];
  page.on('request', (request) => {
    const url = new URL(request.url());
    if (url.pathname.startsWith('/api/v1/admin/')) adminRequests.push(url.pathname);
  });
  await page.goto('/admin');
  await expect(page.getByText('Este panel es solo para la cuenta del dueño.')).toBeVisible();
  expect(adminRequests).toEqual([]);
  await expect(page.getByRole('tab', { name: 'Usuarios', exact: true })).toHaveCount(0);

});

test('Ingresos permite revisar conflictos de billing sin ejecutar operaciones externas', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 900 });
  await registerUser(page, { username: uniqueUsername('e2e_bill_review_'), displayName: 'Dueño' });
  await serveAdminBodies(page);

  const sent: { url: string; body: unknown }[] = [];
  await page.route('**/api/v1/admin/billing/provider-events/*/review', async (route) => {
    sent.push({ url: route.request().url(), body: route.request().postDataJSON() });
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        id: '8d0b1c8b-2e78-44aa-81e6-40da3f509d17',
        event_id: 'evt_admin_contract_review',
        status: 'reviewed',
      }),
    });
  });

  await page.goto('/admin');
  await openAdminModule(page, 'overview');
  await openAdminTab(page, 'Ingresos');
  await expect(page.getByRole('heading', { name: 'Conflictos entre proveedores' })).toBeVisible();
  await expect(page.getByText('INITIAL_PURCHASE')).toBeVisible();
  await expect(page.getByText(/no reembolsa ni cancela suscripciones/i)).toBeVisible();

  await page.getByRole('button', { name: 'Revisar', exact: true }).click();
  await page.getByLabel('Motivo / resultado de la revisión').fill('Revisado manualmente fuera del proveedor');
  await page.getByRole('button', { name: 'Guardar revisión' }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Revisión registrada en el registro administrativo.' })).toBeVisible();

  expect(sent).toHaveLength(1);
  expect(sent[0].url).toContain('/admin/billing/provider-events/8d0b1c8b-2e78-44aa-81e6-40da3f509d17/review');
  expect(sent[0].body).toEqual({ reason: 'Revisado manualmente fuera del proveedor' });
});


// 47.9: cada pestaña del panel, con datos de forma real, sin violaciones de axe y
// sin desbordar a 390 px.
for (const width of [390, 1280]) {
  test(`panel del dueño: cada pestaña pinta sus datos, axe limpio (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await registerUser(page, { username: uniqueUsername('e2e_pan_'), displayName: 'Dueño' });
    await serveAdminBodies(page);
    await page.goto('/admin');
    await openAdminModule(page, 'overview');
    await expect(page.getByTestId(/^kpi-/).first()).toBeVisible();
    for (const tab of ['Resumen', 'Crecimiento', 'Ingresos', 'Economía', 'Contenido', 'Operación', 'Seguridad', 'RGPD', 'Reportes']) {
      await openAdminTab(page, tab);
      await expect(page.getByRole('heading', { level: 2 }).first()).toBeVisible();
      await expect(page.getByText(/undefined|NaN/)).toHaveCount(0);
      await waitForAnimations(page);
      const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
      expect(axe.violations, `${tab}: ${formatViolations(axe.violations)}`).toHaveLength(0);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), tab).toBe(true);
    }
  });
}

// Slice 2 (Content Studio, solo lectura): el árbol, el inspector con la validación y la vista
// previa del alumno, con la misma regla que las demás pantallas del panel: axe limpio y sin
// desbordar a 390 px. Los datos son los del contrato compartido (`adminBodies.json`).
for (const width of [390, 1280]) {
  test(`Content Studio: árbol, inspector y vista previa, axe limpio (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await registerUser(page, { username: uniqueUsername('e2e_studio_'), displayName: 'Dueño' });
    await serveAdminBodies(page);
    await page.goto('/admin');
    // El borrador: validar y pedir el parche son cálculos del servidor; aquí responden fixtures.
    await page.route('**/api/v1/admin/content/studio/validate', (r) =>
      r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ checked: true, reason: null, issues: [] }) }));
    await page.route('**/api/v1/admin/content/studio/diff', (r) =>
      r.fulfill({
        status: 200, contentType: 'application/json',
        body: JSON.stringify({
          patch: '--- a/content/x.json\n+++ b/content/x.json\n@@ -1 +1 @@\n-a\n+b\n',
          changes: [{ index: 0, id: 'q010101001', fields: ['source'], bumps_version: false, effects: { in_database: true, from_version: 2, to_version: 2, responses: 64, elo_updates: 64, notes: [] } }],
        }),
      }));
    await openAdminModule(page, 'contentStudio');
    await page.locator('[data-studio-file^="questions/"]').first().click();
    await page.locator('[data-studio-item]').first().click();
    await expect(page.locator('[data-preview="choice"]')).toBeVisible();
    // Con el formulario del borrador y el parche a la vista: la parte más densa de la pantalla.
    await page.getByRole('button', { name: 'Editar este elemento' }).click();
    await page.getByLabel('Fuente', { exact: true }).fill('otra fuente');
    await page.getByRole('button', { name: 'Preparar parche' }).click();
    await expect(page.locator('[data-patch-text]')).toBeVisible();
    await expect(page.getByText(/undefined|NaN/)).toHaveCount(0);
    await waitForAnimations(page);
    const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
    expect(axe.violations, formatViolations(axe.violations)).toHaveLength(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    // Nada de lo que hay en las ventanas guarda ni publica. Se mira dentro de <main>: el botón de la
    // ventana en el dock se llama «… Cambios sin guardar» mientras hay borrador, y eso no es una acción.
    await expect(page.getByRole('main').getByRole('button', { name: /guardar|publicar|save|publish/i })).toHaveCount(0);
  });
}

// Slice 5 (Academic Intelligence, solo lectura): calibración y preguntas por versión. Mismas
// reglas que el resto del panel: axe limpio, sin desbordar a 390 px, sin NaN ni undefined.
for (const width of [390, 1280]) {
  test(`Academic Intelligence: calibración y preguntas, axe limpio (${width} px)`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await registerUser(page, { username: uniqueUsername('e2e_acad_'), displayName: 'Dueño' });
    await serveAdminBodies(page);
    await page.goto('/admin');
    await openAdminModule(page, 'academic');
    await expect(page.getByRole('heading', { name: 'Preguntas que se apartan de lo esperado' }).first()).toBeVisible();
    await expect(page.getByText(/Muestra insuficiente/).first()).toBeVisible();
    await expect(page.getByText(/undefined|NaN/)).toHaveCount(0);
    await waitForAnimations(page);
    const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
    expect(axe.violations, formatViolations(axe.violations)).toHaveLength(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  });
}
