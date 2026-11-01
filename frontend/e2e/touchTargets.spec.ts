import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { registerUser, markLessonSeen, answerCurrentQuestion, uniqueUsername, waitForAnimations, openAdminTab } from './helpers';

/**
 * 34.3's own criterion: every interactive control reachable at a 390px
 * viewport measures at least 44x44 CSS px (WCAG 2.5.5 / Apple HIG). A CSS
 * fix that only sets `min-width` (no `min-height`) passes a width-only
 * check but still fails real users — that's exactly the bug this spec
 * caught in `.langToggle` (QuizScreen.module.css): width-fixed at 44px,
 * height left at ~18px by the button's own `line-height: normal` and a
 * flex parent with `align-items: center`. Kept as a real, committed spec
 * (not a throwaway `_zzz-*` script) so the audit is reproducible, per the
 * project's own "evidencia ejecutable o no paso" rule.
 */
const VIEWPORT = { width: 390, height: 844 };
const MIN = 44;

type Finding = { where: string; role: string; name: string; width: number; height: number; layout: string };

async function auditTargets(page: import('@playwright/test').Page, where: string): Promise<Finding[]> {
  // getBoundingClientRect incluye los transform: si una transición de pantalla
  // sigue a medias (App.tsx entra con `scale: 0.985`, un muelle de
  // framer-motion), un botón de 44 px mide 43,x. El CI de 8fa7180 (#316),
  // 13f38c9 (#317) y b80a872 (#312) dio 147x44 en las pestañas de /auth con
  // `min-height: 44px` servido. Una tolerancia de 0,5 px no bastaba (b80a872:
  // maquetación 147x44, pantalla 43,x): el muelle pasa mucho rato cerca de 1.
  // Se espera a que ningún ancestro de un objetivo tenga escala distinta de 1;
  // un objetivo pequeño de verdad sigue siendo pequeño sin transform.
  await page.waitForFunction(() => {
    const scaled = (el: Element | null): boolean => {
      for (let n = el; n; n = n.parentElement) {
        const cs = getComputedStyle(n);
        // La propiedad `scale` va aparte de `transform` y no sale en él.
        if (cs.scale && cs.scale !== 'none' && cs.scale !== '1') return true;
        const t = cs.transform;
        if (t && t !== 'none') {
          const m = new DOMMatrixReadOnly(t);
          if (m.a !== 1 || m.d !== 1) return true;
        }
      }
      return false;
    };
    for (const el of document.querySelectorAll<HTMLElement>('button, a[href], input, select, textarea, [role="button"]')) {
      if (scaled(el)) return false;
    }
    return true;
  }, undefined, { timeout: 5_000 }).catch(() => { /* se mide igual y el informe lleva los dos tamaños */ });
  return page.evaluate(({ where, min }) => {
    const selectors = 'button, a[href], input, select, textarea, [role="button"]';
    const out: { where: string; role: string; name: string; width: number; height: number; layout: string }[] = [];
    document.querySelectorAll<HTMLElement>(selectors).forEach((el) => {
      const style = getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0) return;
      const rect = el.getBoundingClientRect();
      if (rect.width === 0 && rect.height === 0) return;

      // WCAG 2.5.5 "Inline" exception: a target whose size is constrained by
      // the line-height of surrounding text (a glossary term inside an
      // explanation sentence) is exempt — GlossaryText.tsx renders exactly
      // that as a <button class="term_...">.
      if (el.className && String(el.className).includes('term_')) return;

      // La misma excepción para un enlace dentro de una frase: los enlaces
      // legales de /auth («Al continuar aceptas los Términos y la Política de
      // privacidad», #318) van en línea con el texto, como pide 2.5.8.
      if (el.tagName === 'A' && style.display === 'inline' && el.closest('p')) return;

      // El editor de código: el objetivo es la caja entera de Monaco (cientos de
      // px), no su <textarea> interna, que Monaco mueve y redimensiona según el
      // cursor (salió a 163x38 una vez de cada pocas en el Playground, 2026-10-24).
      if (el.closest('.monaco-editor')) return;

      // A checkbox/radio wrapped in its own <label> isn't the real target —
      // the label (AuthScreen.tsx's age-confirmation row) is what receives
      // the click and toggles the input; the input itself stays UA-sized.
      const input = el as HTMLInputElement;
      if ((input.type === 'checkbox' || input.type === 'radio') && el.closest('label')) return;

      // 0,05 px de margen solo para el redondeo subpíxel (CI de #322 en 3b08648:
      // «exacto 147.00x44.00», es decir 43,99x); un objetivo pequeño de verdad
      // se queda muy por debajo.
      const EPS = 0.05;
      if (rect.width < min - EPS || rect.height < min - EPS) {
        out.push({
          where,
          role: el.tagName.toLowerCase(),
          name: el.getAttribute('aria-label') || el.textContent?.trim().slice(0, 40) || '(sin nombre)',
          width: Math.round(rect.width),
          height: Math.round(rect.height),
          layout: `${el.offsetWidth}x${el.offsetHeight}; exacto ${rect.width.toFixed(3)}x${rect.height.toFixed(3)}`,
        });
      }
    });
    return out;
  }, { where, min: MIN });
}

test.describe('34.3: objetivos tactiles >= 44x44px a 390px', () => {
  test.use({ viewport: VIEWPORT });

  test('Auth, Tracks, Quiz, Lesson', async ({ page }) => {
    const allFindings: Finding[] = [];

    await page.goto('/auth');
    await expect(page.getByRole('button', { name: 'Crear cuenta' })).toBeVisible();
    allFindings.push(...await auditTargets(page, 'Auth — register'));

    await page.getByRole('button', { name: 'Iniciar sesión' }).click();
    await expect(page.getByLabel('Correo electrónico')).toBeVisible();
    allFindings.push(...await auditTargets(page, 'Auth — login'));

    const username = uniqueUsername('e2e_touch_');
    await registerUser(page, { username, displayName: 'Touch Target' });
    await markLessonSeen(page);

    await page.getByRole('button', { name: 'Rutas' }).click();
    // 47.4: primero el camino (nodos de 68 px y botones del detalle)…
    await expect(page.getByTestId('path-detail')).toBeVisible({ timeout: 15_000 });
    allFindings.push(...await auditTargets(page, 'Tracks — camino'));
    // …y luego el currículo, con sus módulos plegables.
    await page.getByRole('tab', { name: 'Currículo' }).click();
    // Dentro de <main>: desde 47.3 el engranaje de Ajustes de la barra superior
    // también lleva aria-expanded y es el primero del DOM.
    await expect(page.locator('main [aria-expanded]').first()).toBeVisible({ timeout: 15_000 });
    allFindings.push(...await auditTargets(page, 'Tracks — colapsado'));

    await page.locator('main [aria-expanded="false"]').first().click();
    allFindings.push(...await auditTargets(page, 'Tracks — expandido'));

    await page.getByRole('button', { name: /Aprender/ }).first().click();
    const closeLesson = page.getByRole('button', { name: 'Cerrar' });
    await expect(closeLesson).toBeVisible({ timeout: 15_000 });
    allFindings.push(...await auditTargets(page, 'Lesson'));
    await closeLesson.click();

    await page.getByRole('button', { name: 'Hoy', exact: true }).click();
    await page.getByRole('button', { name: 'ESTUDIAR AHORA' }).click();
    await expect(page.locator('[class*="questionCard_"]')).toBeVisible({ timeout: 15_000 });
    allFindings.push(...await auditTargets(page, 'Quiz'));
    await answerCurrentQuestion(page);
    allFindings.push(...await auditTargets(page, 'Quiz — feedback'));

    const summary = allFindings
      .map((f) => `  ${f.where}: <${f.role}> "${f.name}" — ${f.width}x${f.height}px (maquetación ${f.layout})`)
      .join('\n');
    console.log(allFindings.length === 0
      ? 'Sin objetivos por debajo de 44x44px.'
      : `${allFindings.length} objetivo(s) por debajo de 44x44px:\n${summary}`);

    expect(allFindings, summary).toHaveLength(0);
  });
});

// Serie 34 (cierre, 2026-10-24): el resto de la app, con el mismo recorrido que
// `axe-rutas.spec.ts`. Las pantallas internas sin ruta propia se abren por el
// store, como hace la app.
type StoreW = { __whetzyStore: { setState: (s: object) => void } };
const PUBLIC = [
  '/landing', '/privacy', '/terms', '/refund', '/evidence', '/status', '/es/carrera', '/es/empresas', '/blog',
  '/reset-password?token=e2e-no-valido', '/verify-email?token=e2e-no-valido', '/delete-account',
  '/certificate/E2E-NO-VALIDO', '/report/e2e-no-valido', '/u/e2e-no-existe',
  // /_ui enseña cada Button en todos sus tamaños: si uno baja de 44 px, sale aquí
  // (verificador adversario de 34.3, 2026-10-24: `xs`, `sm` y los de rótulo corto).
  '/_ui',
];
const IN_APP: { screen: string; state?: object }[] = [
  { screen: 'stats' }, { screen: 'league' }, { screen: 'profile' }, { screen: 'duels' }, { screen: 'wallet' },
  { screen: 'marketplace' }, { screen: 'playground' }, { screen: 'projects' }, { screen: 'instructor' },
  { screen: 'readiness', state: { readinessTrackId: 'track09' } },
  { screen: 'placement', state: { placementTrackId: 'track01' } },
  { screen: 'mockexam', state: { mockExamTrackId: 'track09' } },
  { screen: 'trackexam', state: { trackExamTargetId: 'track01', trackExamKind: 'track_final' } },
];

test.describe('34.3: objetivos tactiles >= 44x44px en el resto de la app', () => {
  test.use({ viewport: VIEWPORT });

  test('rutas públicas', async ({ page }) => {
    test.setTimeout(300_000);
    const allFindings: Finding[] = [];

    for (const path of PUBLIC) {
      await page.goto(path);
      await expect(page.locator('h1, h2').first()).toBeVisible({ timeout: 15_000 });
      await waitForAnimations(page);
      allFindings.push(...await auditTargets(page, path));
    }

    // Modal y Sheet solo montan su panel abiertos: cerrados, su ✕ no se medía
    // (segundo verificador de 34.3, 2026-10-24: el ✕ del Modal era de 32 px).
    await page.goto('/_ui');
    for (const name of ['Abrir Modal', 'Abrir Sheet']) {
      await page.getByRole('button', { name }).click();
      await expect(page.getByRole('dialog')).toBeVisible();
      await waitForAnimations(page);
      allFindings.push(...await auditTargets(page, `/_ui ${name}`));
      await page.keyboard.press('Escape');
      await expect(page.getByRole('dialog')).toHaveCount(0);
    }

    report(allFindings);
  });

  // Página nueva: el alta tras recorrer las públicas en la misma pestaña se
  // quedaba en el formulario (2026-10-24).
  test('Hoy y pantallas internas', async ({ page }) => {
    test.setTimeout(300_000);
    const allFindings: Finding[] = [];
    await registerUser(page, { username: uniqueUsername('e2e_touch_all_'), displayName: 'Touch All' });
    await waitForAnimations(page);
    allFindings.push(...await auditTargets(page, 'Hoy'));
    for (const { screen, state } of IN_APP) {
      await page.evaluate(([s, extra]) => {
        (window as unknown as StoreW).__whetzyStore.setState({ ...(extra as object), currentScreen: s });
      }, [screen, state ?? {}] as const);
      await expect(page.getByTestId('home-active-track')).toHaveCount(0);
      await expect(page.locator('[aria-busy="true"]:visible')).toHaveCount(0, { timeout: 20_000 });
      await waitForAnimations(page);
      allFindings.push(...await auditTargets(page, screen));
      await page.evaluate(() => (window as unknown as StoreW).__whetzyStore.setState({ currentScreen: 'home' }));
      await expect(page.getByTestId('home-active-track')).toBeVisible({ timeout: 15_000 });
    }

    report(allFindings);
  });
});

// App Store 1.2 (2026-10-26): el «⋯» de reportar o bloquear solo sale junto a
// otros alumnos, y un alta nueva está sola en su liga y sin duelos. Liga y
// duelos simulados con gente, y la hoja abierta, para medir de verdad.
test.describe('App Store 1.2: «⋯» de reportar o bloquear >= 44x44px', () => {
  test.use({ viewport: VIEWPORT });

  test('liga, duelos y la hoja abierta', async ({ page }) => {
    test.setTimeout(180_000);
    const people = Array.from({ length: 6 }, (_, i) => ({
      rank: i + 1, user_id: `00000000-0000-4000-8000-00000000000${i}`, username: `rival${i}`, display_name: `Rival ${i}`,
      avatar_emoji: '🦊', xp_earned: 300 - i * 10, is_current_user: false,
    }));
    await page.route('**/api/v1/league/current', (r) => r.fulfill({ json: {
      league: { id: 'l1', name: 'Plata', tier: 'silver', min_xp: 0 }, week_start: '2026-10-19', standings: people,
      promotion_zone: 0, demotion_zone: 0, total_members: 6, participating: true, last_week_movement: null,
    } }));
    await page.route('**/api/v1/duels/my', (r) => r.fulfill({ json: people.slice(0, 2).map((p, i) => ({
      duel_id: `d${i}`, status: 'completed', skill_id: 'sk010101', opponent_username: p.username, opponent_id: p.user_id,
      opponent_avatar: '🦊', your_correct: 3, opponent_correct: 2, winner_id: null, is_your_turn: false, created_at: '2026-10-26T09:00:00Z',
    })) }));
    await registerUser(page, { username: uniqueUsername('e2e_touch_mod_'), displayName: 'Touch Mod' });
    const allFindings: Finding[] = [];
    for (const screen of ['league', 'duels']) {
      await page.evaluate((s) => (window as unknown as StoreW).__whetzyStore.setState({ currentScreen: s }), screen);
      await expect(page.getByRole('button', { name: /^Reportar o bloquear a / }).first()).toBeVisible({ timeout: 15_000 });
      await waitForAnimations(page);
      allFindings.push(...await auditTargets(page, screen));
    }
    await page.getByRole('button', { name: /^Reportar o bloquear a / }).first().click();
    await expect(page.getByRole('dialog')).toBeVisible();
    await waitForAnimations(page);
    allFindings.push(...await auditTargets(page, 'hoja reportar/bloquear'));
    report(allFindings);
  });
});

function report(allFindings: Finding[]) {
  const summary = allFindings
    .map((f) => `  ${f.where}: <${f.role}> "${f.name}" — ${f.width}x${f.height}px (maquetación ${f.layout})`)
    .join('\n');
  console.log(allFindings.length === 0 ? 'Sin objetivos por debajo de 44x44px.' : `${allFindings.length} objetivo(s):\n${summary}`);
  expect(allFindings, summary).toHaveLength(0);
}

// 47.9 (verificador §7, ronda 12): el criterio pide «táctiles en /admin» y
// ninguna prueba lo medía. Un e2e no puede darse rol `owner` con 2FA, así que
// el panel sale con las respuestas de la forma real de cada endpoint (el mismo
// fixture que el contrato compartido), como en admin.spec y capturas-47.
const ADMIN_BODIES: Record<string, unknown> = JSON.parse(
  readFileSync(fileURLToPath(new URL('../src/test/fixtures/adminBodies.json', import.meta.url)), 'utf8'),
).bodies;
const ADMIN_TABS = ['Resumen', 'Crecimiento', 'Ingresos', 'Economía', 'Contenido', 'Operación', 'Seguridad', 'RGPD', 'Reportes', 'Registro', 'Usuarios', 'Estudio', 'Inteligencia académica'];

test.describe('47.9: objetivos tactiles >= 44x44px en /admin', () => {
  test.use({ viewport: VIEWPORT });
  test('cada pestaña y la ficha de un usuario', async ({ page }) => {
    test.setTimeout(240_000);
    await registerUser(page, { username: uniqueUsername('e2e_touch_admin_'), displayName: 'Dueño' });
    await page.route('**/api/v1/admin/**', (route) => {
      const url = new URL(route.request().url());
      const path = url.pathname.slice(url.pathname.indexOf('/admin/')).replace(/^\/admin\/users\/[0-9a-f-]{36}$/, '/admin/users/{user_id}');
      const body = ADMIN_BODIES[path];
      return body === undefined
        ? route.fallback()
        : route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
    });
    await page.goto('/admin');
    const allFindings: Finding[] = [];
    for (const tab of ADMIN_TABS) {
      await openAdminTab(page, tab);
      await expect(page.locator('[aria-busy="true"]:visible')).toHaveCount(0, { timeout: 15_000 });
      await waitForAnimations(page);
      allFindings.push(...await auditTargets(page, `Admin — ${tab}`));
    }
    // El Studio con un fichero y un elemento abiertos: el árbol ya se midió arriba, aquí el inspector.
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
    await openAdminTab(page, 'Estudio');
    await page.locator('[data-studio-file^="questions/"]').first().click();
    await page.locator('[data-studio-item]').first().click();
    await expect(page.locator('[data-preview="choice"]')).toBeVisible();
    // Con el formulario del borrador y el parche a la vista: la parte más densa de la pantalla.
    await page.getByRole('button', { name: 'Editar este elemento' }).click();
    await page.getByLabel('Fuente', { exact: true }).fill('otra fuente');
    await page.getByRole('button', { name: 'Preparar parche' }).click();
    await expect(page.locator('[data-patch-text]')).toBeVisible();
    await waitForAnimations(page);
    allFindings.push(...await auditTargets(page, 'Admin — Estudio (inspector)'));
    await openAdminTab(page, 'Usuarios');
    await page.getByLabel('Buscar por email, usuario o id').fill('test');
    await page.getByRole('button', { name: 'Buscar', exact: true }).click();
    await page.getByRole('button', { name: /anabanana/ }).click();
    await expect(page.getByRole('article')).toBeVisible({ timeout: 15_000 });
    await waitForAnimations(page);
    allFindings.push(...await auditTargets(page, 'Admin — ficha'));
    report(allFindings);
  });
});
