import { readFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { test, expect, type Page, type Route } from '@playwright/test';

/**
 * Capturas para las fichas de App Store y Google Play (ADR-77). Se lanzan con
 * `playwright.store.config.ts`; ni la puerta ni el CI las corren.
 *
 * Son la app de verdad (el mismo JSX y CSS que se publica) con la API simulada,
 * como en `visual.spec.ts`, pero con contenido real del catálogo: la ruta, los
 * módulos y las habilidades de Python Básico, una pregunta real del banco y los
 * dominios oficiales de CompTIA Security+ (SY0-701) de `content/curriculum`.
 * El alumno y sus cifras son de demostración.
 *
 * Se simula la app nativa (`CapacitorCustomPlatform`) sobre la build de
 * producción (nada de lo que solo existe en desarrollo, como la insignia Elo),
 * así que se ve lo mismo que en el teléfono: sin pago de la web ni login social
 * (ADR-77).
 *
 * Tamaños (leídos el 2026-10-26):
 * - App Store: iPhone con Dynamic Island 1179×2556 (obligatorio) y 1320×2868
 *   (sustituye al de 6,5"); iPad 13" 2064×2752 (la app declara iPad). Sin canal
 *   alfa: van en JPEG.
 * - Google Play: teléfono 1080×1920 (9:16; 4 o más para optar a recomendaciones)
 *   y el gráfico destacado de 1024×500.
 */

const CONTENT = (rel: string) => fileURLToPath(new URL(`../../content/${rel}`, import.meta.url));
const OUT = (rel: string) => fileURLToPath(new URL(`../../docs/store/screenshots/${rel}`, import.meta.url));

type Skill = { id: string; name_es: string; name_en: string };
type Mod = { id: string; name_es: string; name_en: string; order: number; level?: number; skills: Skill[] };
type Track = { id: string; name_es: string; name_en: string; order: number; icon: string; color: string; is_certification?: boolean; certification?: { provider?: string; exam_question_count?: number; exam_duration_minutes?: number } | null; modules?: Mod[] };

const CATALOG: Track[] = JSON.parse(readFileSync(CONTENT('curriculum/tracks.json'), 'utf8')).tracks;
const byId = (id: string) => CATALOG.find((t) => t.id === id)!;

/** Los dominios del examen de una certificación, tal como están en el catálogo. */
function domainsOf(trackId: string): { id: string; name_es: string; name_en: string; weight_pct: number }[] {
  const out: { id: string; name_es: string; name_en: string; weight_pct: number }[] = [];
  const walk = (o: unknown) => {
    if (Array.isArray(o)) o.forEach(walk);
    else if (o && typeof o === 'object') {
      const r = o as Record<string, unknown>;
      if (typeof r.id === 'string' && r.id.startsWith(`dom${trackId.slice(5)}`) && typeof r.weight_pct === 'number') {
        out.push({ id: r.id, name_es: String(r.name_es), name_en: String(r.name_en), weight_pct: r.weight_pct });
      }
      Object.values(r).forEach(walk);
    }
  };
  walk(byId(trackId));
  return out;
}

const PY = byId('track01');
const CERT = byId('track42'); // CompTIA Security+ (SY0-701)
const SHOWN = ['track01', 'track02', 'track03', 'track08', 'track09', 'track42', 'track44', 'track40'].map(byId);

const TRACKS = SHOWN.map((t) => ({
  id: t.id, name_es: t.name_es, name_en: t.name_en, order: t.order, icon: t.icon, color: t.color, total_questions: 320,
  is_certification: Boolean(t.is_certification), cert_provider: t.certification?.provider ?? null,
  exam_question_count: t.certification?.exam_question_count ?? null, exam_duration_minutes: t.certification?.exam_duration_minutes ?? null,
}));
const MASTERY = SHOWN.map((t, i) => ({
  track_id: t.id, name_es: t.name_es, name_en: t.name_en, icon: t.icon, color: t.color,
  average_mastery: [0.46, 0.18, 0, 0.22, 0.31, 0.12, 0, 0][i], skills_mastered: [9, 3, 0, 4, 5, 2, 0, 0][i], total_skills: 32,
}));

const QUESTIONS = JSON.parse(readFileSync(CONTENT('questions/track01_python_basics/mod0101_variables.json'), 'utf8'));
const QLIST: Record<string, unknown>[] = Array.isArray(QUESTIONS) ? QUESTIONS : QUESTIONS.questions;
const Q = QLIST.find((q) => q.id === 'q010102001')!;
const QUESTION = {
  id: Q.id, skill_id: Q.skill_id, type: 'mcq', difficulty_tier: 'easy',
  question_es: Q.question_es, question_en: Q.question_en, options_es: Q.options_es, options_en: Q.options_en,
  correct_answer_es: null, correct_answer_en: null, expected_time_ms: 20000,
};

const USER = {
  id: 'u-demo', email: 'lucia@example.com', username: 'lucia', display_name: 'Lucía',
  language: 'es', avatar_emoji: '🦊', level: 7, total_xp: 4820, current_streak: 12, max_streak: 21,
  streak_freeze_available: 1, last_active: null, created_at: '2026-08-01T00:00:00Z',
  is_premium: false, email_verified: true, onboarding_completed_at: '2026-08-02T00:00:00Z',
  target_track_id: 'track01',
};

const mods = (PY.modules ?? []).slice(0, 4);
const P = [[0.96, 0.92, 0.88, 0.97, 0.9], [0.91, 0.72, 0.55, 0.3, 0.12], [0.4, 0.1, 0, 0, 0, 0], [0, 0, 0, 0]];
const CURRICULUM = {
  track_id: PY.id, name_es: PY.name_es, name_en: PY.name_en, icon: PY.icon, color: PY.color, mastery_threshold: 0.8,
  modules: mods.map((m, mi) => ({
    id: m.id, name_es: m.name_es, name_en: m.name_en, order: m.order, description_es: '', description_en: '',
    min_mastery_to_unlock: 0, level: m.level ?? 1, average_mastery: [0.93, 0.52, 0.08, 0][mi],
    status: mi < 3 ? 'available' : 'locked', prerequisite_id: mi ? mods[mi - 1].id : null, prerequisite_met: mi < 3,
    skills: m.skills.map((s, si) => {
      const p = P[mi][si] ?? 0;
      return { skill_id: s.id, name_es: s.name_es, name_en: s.name_en, order: si + 1, p_known: p, mastered: p >= 0.8,
        attempts: p ? 12 : 0, correct_count: p ? Math.round(12 * p) : 0, lesson_seen: p > 0, practice_unlocked: true };
    }),
  })),
};

const EVIDENCE = [[38, 35], [41, 29], [22, 12], [45, 31], [9, 4]];
const READINESS = {
  track_id: CERT.id, overall_p_known: 0.62,
  domains: domainsOf(CERT.id).map((d, i) => ({
    domain_id: d.id, name_es: d.name_es, name_en: d.name_en, weight_pct: d.weight_pct,
    p_known_mean: [0.93, 0.7, 0.55, 0.71, 0.3][i] ?? 0.4, skills_assessed: [6, 7, 4, 8, 1][i] ?? 1, skills_total: 8,
    ready: i === 0, answers: EVIDENCE[i]?.[0] ?? 0, correct: EVIDENCE[i]?.[1] ?? 0,
    practice_answers: EVIDENCE[i]?.[0] ?? 0,
  })),
};

const LEAGUE = {
  league: { id: 'l3', name: 'Oro', tier: 'gold', min_xp: 0 }, week_start: '2026-10-19',
  standings: ['Marta', 'Lucía', 'Diego', 'Aisha', 'Tomás', 'Valentina', 'Kenji'].map((n, i) => ({
    rank: i + 1, user_id: n === 'Lucía' ? 'u-demo' : `u${i}`, username: n.toLowerCase(), display_name: n,
    avatar_emoji: ['🦉', '🦊', '🐼', '🐯', '🐸', '🐙', '🐧'][i], xp_earned: 1340 - i * 140, is_current_user: n === 'Lucía',
  })),
  promotion_zone: 3, demotion_zone: 2, total_members: 7, participating: true,
};

const json = (route: Route, body: unknown, status = 200) =>
  route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) });

async function mockApi(page: Page, lang: 'es' | 'en') {
  const user = { ...USER, language: lang };
  await page.route('**/api/v1/**', (route) => {
    const { pathname: p } = new URL(route.request().url());
    const m = route.request().method();
    if (p.endsWith('/auth/me')) return json(route, user);
    if (p.endsWith('/auth/refresh')) return json(route, { detail: 'no' }, 401);
    if (p.endsWith('/economy/streak-freeze')) return json(route, { price: 50, balance: 340, held: 1, max_held: 2, purchases_this_week: 0, max_per_week: 2, can_buy: true, blocked_by: null });
    if (p.endsWith('/progress/dashboard')) return json(route, { level: 7, total_xp: 4820, current_streak: 12, max_streak: 21, streak_freeze_available: 1, last_active: null, reviews_due: 0, tracks: MASTERY, total_sessions: 46, total_questions_answered: 612, overall_accuracy: 0.81 });
    if (p.endsWith('/missions')) return json(route, [
      { mission: { id: 'm1', type: 'questions_answered', target_value: 10, xp_reward: 20, name_es: 'Responde 10 preguntas', name_en: 'Answer 10 questions' }, progress: 10, completed: true, date: '2026-10-21' },
      { mission: { id: 'm2', type: 'questions_answered', target_value: 20, xp_reward: 30, name_es: 'Responde 20 preguntas', name_en: 'Answer 20 questions' }, progress: 14, completed: false, date: '2026-10-21' },
    ]);
    if (p.endsWith('/progress/decaying')) return json(route, []);
    if (p.endsWith('/progress/skills')) return json(route, CURRICULUM.modules.flatMap((mo) => mo.skills.map((s) => ({
      skill_id: s.skill_id, name_es: s.name_es, name_en: s.name_en, module_id: mo.id, p_known: s.p_known, elo_rating: 1200,
      attempts: s.attempts, correct_count: s.correct_count, accuracy: s.attempts ? s.correct_count / s.attempts : 0, mastered: s.mastered, fsrs_due: null,
    }))));
    if (p.endsWith('/progress/curriculum')) return json(route, CURRICULUM);
    if (p.endsWith('/content/tracks')) return json(route, TRACKS);
    if (p.endsWith(`/exams/certification/${CERT.id}/readiness`)) return json(route, READINESS);
    if (p.endsWith('/league/current')) return json(route, LEAGUE);
    if (p.endsWith('/badges')) return json(route, []);
    if (p.endsWith('/quiz/start') && m === 'POST') return json(route, { session_id: 's1', mode: 'study', question: QUESTION, reviews_due: 0, selection_reason: null });
    if (p.endsWith('/quiz/answer') && m === 'POST') return json(route, {
      correct: true, correct_index: Q.correct_index, explanation_es: Q.explanation_es, explanation_en: Q.explanation_en,
      source: null, grade: 4, xp_earned: 10, combo: 3, user_elo: 1240, next_review: null, skill_mastery: {}, session_accuracy: 1,
      next_question: null, next_selection_reason: null,
    });
    if (m === 'POST') return json(route, {});
    return json(route, { detail: 'not mocked' }, 404);
  });
}

/** Etiquetas de la interfaz, del mismo i18n que publica la app. */
const UI = (lang: 'es' | 'en') => {
  const c = JSON.parse(readFileSync(fileURLToPath(new URL(`../src/i18n/${lang}/common.json`, import.meta.url)), 'utf8'));
  return { nav: c.nav.main as string, tracks: c.nav.tracks as string, ranking: c.nav.ranking as string, study: c.home.studyNow as string, readiness: c.readiness.title as string, allTracks: c.tracks.allTracks as string };
};
type Labels = ReturnType<typeof UI>;
const nav = (page: Page, l: Labels, name: string) =>
  page.getByRole('navigation', { name: l.nav }).getByRole('button', { name }).click();

/** Se llega a cada pantalla tocando la interfaz, como en el teléfono: la build de
 *  producción no expone atajos al estado (`__whetzyStore` es solo de desarrollo). */
type Pantalla = { id: string; abre: (page: Page, l: Labels) => Promise<void>; listo: string };
const empezar = async (page: Page, l: Labels) => {
  await page.getByRole('button', { name: l.study }).click();
  await expect(page.locator('[class*="questionCard_"]').first()).toBeVisible({ timeout: 15_000 });
};
const PANTALLAS: Pantalla[] = [
  { id: '01-hoy', abre: async () => {}, listo: '[data-testid="home-next"]' },
  { id: '02-pregunta', abre: empezar, listo: '[class*="questionCard_"]' },
  {
    id: '03-explicacion',
    abre: async (p, l) => {
      await empezar(p, l);
      await p.locator('[class*="options_"] button').nth(Number(Q.correct_index)).click();
    },
    listo: '[class*="feedback"]',
  },
  {
    id: '04-preparacion',
    abre: async (p, l) => {
      await nav(p, l, l.tracks);
      // Rutas abre el detalle de la ruta activa: primero, la lista de todas.
      await p.getByRole('button', { name: new RegExp(l.allTracks) }).click();
      await p.getByRole('button', { name: new RegExp(CERT.name_es.split(' (')[0].replace(/[+]/g, '\\+')) }).first().click();
      await p.getByRole('button', { name: new RegExp(l.readiness, 'i') }).click();
    },
    listo: '[data-testid="readiness-band"]',
  },
  { id: '05-rutas', abre: (p, l) => nav(p, l, l.tracks), listo: '[data-testid="path-node"]' }, // 53.18: sin barra en la cabecera
  { id: '06-liga', abre: (p, l) => nav(p, l, l.ranking), listo: '[data-testid="league-rows"]' },
];

const DEVICES = [
  { dir: 'ios-iphone-6.1', platform: 'ios', viewport: { width: 393, height: 852 }, scale: 3 },   // 1179×2556
  { dir: 'ios-iphone-6.9', platform: 'ios', viewport: { width: 440, height: 956 }, scale: 3 },   // 1320×2868
  { dir: 'ios-ipad-13', platform: 'ios', viewport: { width: 1032, height: 1376 }, scale: 2 },    // 2064×2752
  { dir: 'android-phone', platform: 'android', viewport: { width: 360, height: 640 }, scale: 3 }, // 1080×1920
] as const;

for (const d of DEVICES) {
  for (const lang of ['es', 'en'] as const) {
    test.describe(`${d.dir} · ${lang}`, () => {
      test.use({ locale: lang === 'es' ? 'es-ES' : 'en-US', viewport: d.viewport, deviceScaleFactor: d.scale, isMobile: d.dir !== 'ios-ipad-13', hasTouch: true });

      for (const s of PANTALLAS) {
        test(s.id, async ({ page }) => {
          await page.clock.setFixedTime(new Date('2026-10-21T10:00:00Z'));
          await page.addInitScript(([lg, plat]) => {
            (window as unknown as { CapacitorCustomPlatform: unknown }).CapacitorCustomPlatform = { name: plat, plugins: {} };
            try { localStorage.setItem('whetzy_theme', 'dark'); localStorage.setItem('whetzy_lang', lg); } catch { /* sin storage */ }
          }, [lang, d.platform] as const);
          const errores: string[] = [];
          page.on('pageerror', (e) => errores.push(e.message));
          await mockApi(page, lang);
          await page.goto('/');
          await expect(page.getByTestId('home-next')).toBeVisible({ timeout: 20_000 });
          await s.abre(page, UI(lang));
          await expect(page.locator(s.listo).first()).toBeVisible({ timeout: 15_000 });
          await page.evaluate(() => document.fonts.ready);
          await page.waitForTimeout(1200);
          expect(errores, 'la pantalla lanzó una excepción').toEqual([]);
          // ADR-77: en la app no puede verse un enlace al pago de la web.
          expect(await page.locator('a[href^="/checkout"]').count()).toBe(0);
          mkdirSync(OUT(`${d.dir}/${lang}`), { recursive: true });
          await page.screenshot({ path: OUT(`${d.dir}/${lang}/${s.id}.jpg`), type: 'jpeg', quality: 88, animations: 'disabled', caret: 'hide' });
        });
      }
    });
  }
}

/** Gráfico destacado de Google Play (1024×500), con la marca y el titular de la portada. */
for (const lang of ['es', 'en'] as const) {
  test(`play-feature-graphic · ${lang}`, async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 500 });
    const mark = readFileSync(fileURLToPath(new URL('../public/favicon.svg', import.meta.url)), 'utf8');
    const i18n = JSON.parse(readFileSync(fileURLToPath(new URL(`../src/i18n/${lang}/common.json`, import.meta.url)), 'utf8'));
    const headline: string = i18n.landing.heroTitle;
    await page.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>
      html,body{margin:0;width:1024px;height:500px;background:#0A0E1A;color:#F5F7FB;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
      .wrap{display:flex;align-items:center;gap:48px;height:100%;padding:0 72px;box-sizing:border-box}
      .mark{width:180px;height:180px;flex:none}.mark svg{width:100%;height:100%}
      .brand{font-size:72px;font-weight:800;letter-spacing:-1px;margin:0}
      .tag{font-size:30px;line-height:1.25;margin:16px 0 0;color:#C9D1E3;max-width:640px}
    </style></head><body><div class="wrap"><div class="mark">${mark}</div><div><p class="brand">Whetzy</p><p class="tag">${headline}</p></div></div></body></html>`);
    mkdirSync(OUT('android-feature-graphic'), { recursive: true });
    await page.screenshot({ path: OUT(`android-feature-graphic/${lang}.jpg`), type: 'jpeg', quality: 92 });
  });
}
