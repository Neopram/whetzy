import type { Page } from '@playwright/test';
import { expect } from '@playwright/test';

/**
 * Fills the registration form and submits it, then lands on the home screen.
 *
 * A freshly registered user in a fresh browser context always sees the
 * first-run OnboardingScreen first (see `needsOnboarding` in App.tsx — it
 * gates on a per-user `whetzy_onboarded_<uid>` localStorage flag that a new
 * account can't have yet). OnboardingScreen's own CTA doesn't lead to the
 * home screen though: `handleStart` in OnboardingScreen.tsx marks onboarding
 * done and jumps straight into a quiz (`startQuiz('study', 10)`), which is
 * exactly what `e2e/onboarding.spec.ts` covers on its own.
 *
 * This helper is used by specs that are about auth/quiz/duel/offline/pyodide/
 * accessibility, not onboarding, so instead of clicking through onboarding
 * (which would land in a quiz, not home, breaking this helper's contract) it
 * suppresses onboarding deterministically: it waits for the onboarding
 * screen's own headline (unique markup — the register button and the
 * onboarding CTA share the same accessible name "EMPEZAR A APRENDER", so
 * that name alone can't disambiguate the two screens), sets the
 * `whetzy_onboarded_<uid>` flag the same way a returning user would have it
 * set, and reloads. That reproduces real "returning user" behavior and lands
 * on the home screen without exercising the onboarding flow itself.
 */
export async function registerUser(page: Page, opts: { username: string; displayName: string }) {
  const { username, displayName } = opts;
  // NOTE: use a real, deliverable-looking domain — python's email-validator
  // (used by pydantic's EmailStr on the backend) rejects reserved TLDs like
  // .test/.example/.invalid as "special-use" even though RFC 2606 reserves
  // them for exactly this purpose.
  const email = `${username}@example.com`;

  await page.goto('/auth');
  await expect(page.getByRole('button', { name: 'Crear cuenta' })).toBeVisible();

  await page.getByLabel('Nombre').fill(displayName);
  await page.getByLabel('Usuario').fill(username);
  await page.getByLabel('Correo electrónico').fill(email);
  await page.getByLabel('Contraseña').fill('e2e-test-pass-123');
  // Casilla de edad (COPPA, 21.3): sin ella el registro no sale del formulario y
  // todos los specs que registran un usuario se quedaban esperando el onboarding.
  await page.getByLabel('Confirmo que tengo 16 años o más').check();
  await page.getByRole('button', { name: 'EMPEZAR A APRENDER' }).click();

  await suppressOnboarding(page);

  // Successful registration lands on the home screen (bottom nav visible).
  await expect(page.getByRole('button', { name: 'Hoy', exact: true })).toBeVisible({ timeout: 15_000 });
}

/**
 * ADR-75 (2026-10-26): Proyectos ya no se abre desde Hoy («Herramientas» salió);
 * se entra por el detalle de la ruta (ADR-65 D8), que solo enseña la tarjeta si
 * la ruta tiene proyectos. El proyecto sembrado para e2e es de track01.
 */
export async function openTrackProjects(page: Page, trackId = 'track01') {
  await page.evaluate((id) => {
    const w = window as unknown as {
      __whetzyStore: { getState: () => { openTrack: (t: string) => void }; setState: (s: object) => void };
    };
    w.__whetzyStore.setState({ tracksBrowse: false });
    w.__whetzyStore.getState().openTrack(id);
  }, trackId);
  await page.getByTestId('track-projects').click();
}

/**
 * Clears the first-run onboarding gate for whoever just signed in on this page.
 *
 * The gate is a `whetzy_onboarded_<uid>` key in localStorage, so it is per
 * browser *context*, not per account: a user who onboarded in one context still
 * sees onboarding after logging in from a fresh one. That means every entry
 * point into the app from a clean context needs this — registration AND login
 * (see the opponent's second context in duel.spec.ts).
 *
 * It waits for the onboarding screen's own `data-testid="onboarding"` (the
 * redesigned onboarding of 24.3 has no CSS-module headline to key on; the old
 * wait on the module's `headline` class is what turned 27 e2e tests red).
 *
 * 43.3 (D2): once the flag is set here, the app also saves it on the server
 * (`onboarding_completed_at`), so the same account logging in from another
 * context goes straight to Hoy. Pass `{ maybeDone: true }` there: it waits for
 * either screen and only clears onboarding if it shows up. Without it the wait
 * stays strict, so a brand-new account that skips onboarding still fails loudly.
 */
export async function suppressOnboarding(page: Page, opts: { maybeDone?: boolean } = {}): Promise<void> {
  const onboarding = page.getByTestId('onboarding');
  if (opts.maybeDone) {
    const home = page.getByRole('button', { name: /^(Hoy|Today)$/ });
    await expect(onboarding.or(home)).toBeVisible({ timeout: 15_000 });
    if (!(await onboarding.isVisible())) return;
  }
  await expect(onboarding).toBeVisible({ timeout: 15_000 });

  await page.evaluate(() => {
    try {
      const raw = localStorage.getItem('learning-engine-store');
      if (raw) {
        const parsed = JSON.parse(raw) as { state?: { user?: { id?: string } } };
        const uid = parsed.state?.user?.id;
        if (uid) localStorage.setItem(`whetzy_onboarded_${uid}`, '1');
      }
    } catch { /* storage unavailable */ }
  });
  await page.reload();
}

/**
 * 43.3 (D2): walks the onboarding as a new learner would: goal «Aprender»,
 * Python Básico, «Empiezo de cero» as experience, then either the placement
 * test or «Empiezo de cero» again (straight to Hoy).
 */
export async function completeOnboarding(
  page: Page,
  opts: { lang?: 'es' | 'en'; takeTest?: boolean } = {},
): Promise<void> {
  const en = opts.lang === 'en';
  const onboarding = page.getByTestId('onboarding');
  await expect(onboarding).toBeVisible({ timeout: 15_000 });
  await onboarding.getByRole('button', { name: en ? 'Learn' : 'Aprender', exact: true }).click();
  await onboarding.getByTestId('track-track01').click();
  await onboarding.getByRole('button', { name: en ? "I'm starting from zero" : 'Empiezo de cero' }).click();
  if (opts.takeTest) {
    await onboarding.getByRole('button', { name: en ? 'Take the test' : 'Hacer la prueba' }).click();
  } else {
    await onboarding.getByRole('button', { name: en ? "I'm starting from zero" : 'Empiezo de cero' }).click();
  }
  await expect(onboarding).toHaveCount(0);
}

/** Unique-enough username per test run so re-runs don't collide on a shared DB. */
export function uniqueUsername(prefix: string): string {
  return `${prefix}${Date.now().toString(36)}${Math.floor(Math.random() * 1000)}`;
}

type AxeViolation = { id: string; impact?: string | null; description: string; nodes: { html: string }[] };

/** Renders axe-core violations as readable Playwright assertion-failure output
 *  (id + impact + description + offending HTML), instead of the useless
 *  `toHaveLength(0)` default of just printing the count. Shared by
 *  accessibility.spec.ts and tutor.spec.ts, both of which assert zero axe
 *  violations against different scopes. */
export function formatViolations(violations: AxeViolation[]): string {
  if (!violations.length) return '';
  return violations
    .map((v) => `[${v.impact ?? 'unknown'}] ${v.id}: ${v.description}\n  ${v.nodes.map((n) => n.html).join('\n  ')}`)
    .join('\n\n');
}

/**
 * Espera a que no quede ninguna animación finita en curso antes de pasar axe:
 * axe mide el color mezclado con la opacidad del momento, así que un fundido o
 * un escalonado a medias da contrastes falsos (2026-10-24: /checkout en claro,
 * 17; las filas de la Liga al entrar escalonadas, 3,14:1). Las infinitas
 * (pulsos, spinners) no acaban nunca y no cuentan.
 */
export async function waitForAnimations(page: Page) {
  // Si no acaban, el fallo dice cuáles son (capturas-47 en el nivel 2 de
  // cc0d1de: «Received: 3» sin más, y en local no se reproducía).
  const running = () => page.evaluate(() => document.getAnimations().filter((a) => {
    const end = a.effect?.getComputedTiming().endTime;
    return a.playState === 'running' && typeof end === 'number' && Number.isFinite(end);
  }).map((a) => {
    const el = (a.effect as KeyframeEffect | null)?.target as Element | null;
    const name = (a as CSSAnimation).animationName ?? (a as CSSTransition).transitionProperty ?? a.constructor.name;
    const t = a.effect?.getComputedTiming();
    return `${name} on <${el?.tagName.toLowerCase() ?? '?'} class="${el?.getAttribute('class') ?? ''}"> t=${Math.round(Number(a.currentTime))}/${Math.round(Number(t?.endTime))}`;
  }));
  await expect.poll(running, { timeout: 15_000 }).toEqual([]);
  await page.waitForTimeout(300);
}

/**
 * Answers whatever question is currently on screen in QuizScreen and waits
 * for the feedback panel. The answer need not be right: any graded answer
 * reaches the feedback panel, which is all these specs wait for.
 * - MCQ: click the first option.
 * - every other type but fill_blank: «No lo sé». The old path ran
 *   the code up to three times expecting the app to auto-submit on the third;
 *   it no longer does — after a run it shows «Confirmar» with the same
 *   `btnRun_` class, and the locator hit two buttons (2026-10-16).
 * - fill_blank (no «No lo sé»): type something and press Enter; its submit
 *   button stays disabled while the input is empty.
 */
export async function answerCurrentQuestion(page: Page) {
  const options = page.locator('[class*="options_"] button');
  const dontKnow = page.getByRole('button', { name: /^(No lo sé|I don't know)$/ });
  if (await options.count() > 0) {
    await options.first().click();
  } else if (await dontKnow.count() > 0) {
    await dontKnow.click();
  } else {
    const blankInput = page.locator('[class*="blankInput_"]').first();
    await blankInput.fill('42');
    await blankInput.press('Enter');
  }
  await expect(page.locator('[class*="explanation_"]')).toBeVisible({ timeout: 10_000 });
}

/**
 * Marks a skill's lesson as seen for whoever is signed in on this page,
 * without any UI interaction — GET /lessons/{skillId} is what LessonScreen
 * calls to render a lesson, and lessons.py records the view as a side
 * effect (lesson_gate.record_lesson_seen). Since 32.4, "study"/"review" quiz
 * candidates are filtered down to skills whose lesson was opened at least
 * once (lesson_gate.py) — skip this and a fresh account's "ESTUDIAR AHORA"
 * has no candidates at all, which is what broke this suite the first time
 * 32.4 shipped (`sk010101`, track01/mod0101, is the module every new
 * account starts unlocked).
 */
export async function markLessonSeen(page: Page, skillId = 'sk010101'): Promise<void> {
  const res = await page.request.get(`/api/v1/lessons/${skillId}`);
  if (!res.ok()) throw new Error(`GET /lessons/${skillId} → ${res.status()}: ${await res.text()}`);
}

/** Registers a user and completes one 10-question study session so they have
 * skill history — required by the backend before /duels/challenge accepts a
 * challenge ("You haven't studied any skill yet"). */
export async function registerAndCompleteAQuiz(page: Page, opts: { username: string; displayName: string }) {
  await registerUser(page, opts);
  await markLessonSeen(page);
  await page.getByRole('button', { name: 'ESTUDIAR AHORA' }).click();
  await expect(page.locator('[class*="questionCard_"]')).toBeVisible({ timeout: 15_000 });
  for (let i = 0; i < 10; i++) {
    await answerCurrentQuestion(page);
    await page.getByRole('button', { name: /^(SIGUIENTE|VER RESULTADOS)$/ }).click();
  }
  await expect(page.locator('[class*="summaryGrade_"]')).toBeVisible({ timeout: 10_000 });
  await page.getByRole('button', { name: 'CONTINUAR' }).click();
  await expect(page.getByRole('button', { name: 'Hoy', exact: true })).toBeVisible();
}

/**
 * Whetzy Command Center: abre un módulo por su id (`overview`, `business`, `content`,
 * `security`, `users`), sin depender del idioma. Desde el lanzador si se ve; si no,
 * desde el dock (ventana ya abierta) o volviendo a «Módulos» y abriendo su tarjeta.
 */
export async function openAdminModule(page: Page, id: string): Promise<void> {
  const card = page.locator(`[data-cc-card="${id}"]`);
  const dock = page.locator(`[data-cc-dock="${id}"]`);
  if (await card.isVisible()) {
    await card.click();
  } else if (await dock.count()) {
    await dock.click();
  } else {
    await page.locator('[data-cc-home]').click();
    await card.click();
  }
}

/** Qué módulo contiene cada pestaña (nombres en español, como los specs que no cambian de idioma). */
const ADMIN_TAB_MODULE: Record<string, string> = {
  Resumen: 'overview', Crecimiento: 'overview',
  Ingresos: 'business', 'Economía': 'business',
  Contenido: 'content',
  Estudio: 'contentStudio',
  'Inteligencia académica': 'academic',
  'Operación': 'security', Seguridad: 'security',
  Usuarios: 'users', Reportes: 'users', RGPD: 'users', Registro: 'users',
};

/** Abre el módulo de la pestaña y la elige; un módulo de una sola pestaña no la pinta. */
export async function openAdminTab(page: Page, tab: string): Promise<void> {
  await openAdminModule(page, ADMIN_TAB_MODULE[tab]);
  const button = page.getByRole('tab', { name: tab, exact: true });
  if (await button.count()) {
    await button.click();
    await expect(button).toHaveAttribute('aria-selected', 'true');
  }
}
