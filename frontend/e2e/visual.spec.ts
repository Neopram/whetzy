import { test, expect, type Page, type Route } from '@playwright/test';
import { AxeBuilder } from '@axe-core/playwright';

/**
 * 46.5 (docs/PLAN_UI_AVANZADA.md §7): regresión visual. 11 pantallas × 390/1280 ×
 * ES/EN × oscuro/claro = 88 capturas contra baselines en `e2e/__screenshots__/`.
 *
 * Sin backend: toda la API se simula aquí con `page.route`, con cifras fijas y el
 * reloj congelado, así que el resultado depende solo del CSS y del JSX. Se corre
 * con `playwright.visual.config.ts` (su propio servidor, :5197) desde el nivel 2
 * de `scripts/ci_local.sh`; nunca desde el hook de push.
 *
 * Las 8 pantallas son las que un alumno ve cada día más las dos puertas de
 * entrada, y juntas pisan casi todo el sistema de tokens: portada y acceso (la
 * primera impresión, con sus superficies propias), Hoy (tarjetas, banda de
 * marca, misiones), pregunta y resumen del quiz (la pieza central: opciones,
 * botones, recuento), Rutas (rejilla de tarjetas con color por ruta), Perfil
 * (formularios, interruptores, insignias) y Liga (lista y podio). Se capta el
 * viewport (no la página entera): el pliegue es donde un cambio de token se ve
 * y mantiene las imágenes pequeñas.
 *
 * 52.3 (§7) añade Preparación, Práctica y Catálogo, que la serie 52 rediseñó
 * sin baseline: 11 pantallas, 88 capturas.
 *
 * 53.4 añade el primer día: el onboarding (objetivo y rutas), una pregunta de la
 * prueba de nivel y Hoy de un alumno nuevo. 15 pantallas, 120 capturas.
 *
 * 53.5 añade el catálogo de rutas (con su buscador) y el ejemplo de una lección
 * con la salida a la vista: 17 pantallas, 136 capturas.
 *
 * 53.6 añade el acierto, el fallo y el «¿Salir?» del quiz: 20 pantallas, 160
 * capturas.
 *
 * 53.7 añade Hoy con las misiones del día desplegadas: 21 pantallas, 168 capturas.
 *
 * 53.8 añade el simulacro: intro (con el examen certificador), en curso,
 * confirmar la entrega y resultado por dominio. 25 pantallas, 200 capturas.
 *
 * Con `WHETZY_VISUAL_AXE=1` cada pantalla pasa además axe (WCAG 2.2 AA) sobre la
 * misma API simulada: `e2e/accessibility.spec.ts` necesita backend y base de
 * datos, y así se puede comprobar una oleada de UI sin ellos.
 */

const json = (route: Route, body: unknown, status = 200) =>
  route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) });

const USER = {
  id: 'u-visual', email: 'ana@example.com', username: 'ana', display_name: 'Ana',
  language: 'es', avatar_emoji: '🦊', level: 3, total_xp: 1240, current_streak: 4, max_streak: 9,
  streak_freeze_available: 1, last_active: null, created_at: '2026-01-01T00:00:00Z',
  is_premium: false, email_verified: true, onboarding_completed_at: '2026-01-02T00:00:00Z' as string | null,
  target_track_id: 'track01',
};

const TRACKS = [
  { id: 'track01', name_es: 'Python', name_en: 'Python', order: 1, icon: '🐍', color: '#3776AB', total_questions: 320, is_certification: false, cert_provider: null, exam_question_count: null, exam_duration_minutes: null },
  { id: 'track02', name_es: 'JavaScript', name_en: 'JavaScript', order: 2, icon: '⚡', color: '#B8A600', total_questions: 320, is_certification: false, cert_provider: null, exam_question_count: null, exam_duration_minutes: null },
  { id: 'track03', name_es: 'SQL', name_en: 'SQL', order: 3, icon: '🗄️', color: '#E48916', total_questions: 320, is_certification: false, cert_provider: null, exam_question_count: null, exam_duration_minutes: null },
  { id: 'track04', name_es: 'Git', name_en: 'Git', order: 4, icon: '🌿', color: '#3DD68C', total_questions: 320, is_certification: false, cert_provider: null, exam_question_count: null, exam_duration_minutes: null },
];

const MASTERY = TRACKS.map((t, i) => ({
  track_id: t.id, name_es: t.name_es, name_en: t.name_en, icon: t.icon, color: t.color,
  average_mastery: [0.42, 0.2, 0.05, 0][i], skills_mastered: [6, 2, 0, 0][i], total_skills: 32,
}));

const skill = (n: number, p: number, mastered = false) => ({
  skill_id: `sk0101${String(n).padStart(2, '0')}`, name_es: `Habilidad ${n}`, name_en: `Skill ${n}`, order: n,
  p_known: p, mastered, attempts: 10, correct_count: 8, lesson_seen: true, practice_unlocked: true,
});

const QUESTION = {
  id: 'q-visual', skill_id: 'sk010101', type: 'mcq', difficulty_tier: 'easy',
  question_es: '¿Qué imprime `print(2 + 3)`?', question_en: 'What does `print(2 + 3)` print?',
  options_es: ['5', '23', '2 + 3', 'Error'], options_en: ['5', '23', '2 + 3', 'Error'],
  correct_answer_es: null, correct_answer_en: null, expected_time_ms: 20000,
};

const LEAGUE = {
  league: { id: 'l2', name: 'Plata', tier: 'silver', min_xp: 0 }, week_start: '2026-10-19',
  standings: ['Lucía', 'Marco', 'Ana', 'Iván', 'Sofía', 'Hugo'].map((n, i) => ({
    rank: i + 1, user_id: n === 'Ana' ? 'u-visual' : `u${i}`, username: n.toLowerCase(), display_name: n,
    avatar_emoji: ['🦉', '🐼', '🦊', '🐯', '🐸', '🐙'][i], xp_earned: 900 - i * 120, is_current_user: n === 'Ana',
  })),
  promotion_zone: 3, demotion_zone: 5, total_members: 6, participating: true,
};

/** Toda la API que tocan estas pantallas; lo que no esté aquí devuelve 404. */
async function mockApi(page: Page, opts: { signedIn: boolean; lang: 'es' | 'en'; user?: Partial<typeof USER> }) {
  const user = { ...USER, ...opts.user, language: opts.lang };
  await page.route('**/api/v1/**', (route) => {
    const { pathname: p } = new URL(route.request().url());
    const m = route.request().method();
    if (p.endsWith('/auth/me')) return opts.signedIn ? json(route, user) : json(route, { detail: 'Not authenticated' }, 401);
    if (p.endsWith('/auth/refresh')) return json(route, { detail: 'no' }, 401);
    if (p.endsWith('/auth/oauth/providers')) return json(route, { providers: [] });
    if (p.endsWith('/economy/streak-freeze')) return json(route, { price: 50, balance: 120, held: 1, max_held: 2, purchases_this_week: 0, max_per_week: 2, can_buy: true, blocked_by: null });
    if (p.endsWith('/progress/dashboard')) return json(route, { level: 3, total_xp: 1240, current_streak: 4, max_streak: 9, streak_freeze_available: 1, last_active: null, reviews_due: 3, tracks: MASTERY, total_sessions: 12, total_questions_answered: 140, overall_accuracy: 0.78 });
    if (p.endsWith('/missions')) return json(route, [
      { mission: { id: 'm1', type: 'questions_answered', target_value: 10, xp_reward: 20, name_es: 'Responde 10 preguntas', name_en: 'Answer 10 questions' }, progress: 10, completed: true, date: '2026-10-21' },
      { mission: { id: 'm2', type: 'questions_answered', target_value: 20, xp_reward: 30, name_es: 'Responde 20 preguntas', name_en: 'Answer 20 questions' }, progress: 12, completed: false, date: '2026-10-21' },
    ]);
    if (p.endsWith('/progress/decaying')) return json(route, []);
    if (p.endsWith('/progress/skills')) return json(route, [1, 2, 3].map((n) => ({
      skill_id: `sk0101${String(n).padStart(2, '0')}`, name_es: `Habilidad ${n}`, name_en: `Skill ${n}`, module_id: 'mod0101',
      p_known: [0.9, 0.5, 0.1][n - 1], elo_rating: 1200, attempts: 10, correct_count: 8, accuracy: 0.8, mastered: n === 1, fsrs_due: null,
    })));
    if (p.endsWith('/progress/curriculum')) return json(route, {
      track_id: 'track01', name_es: 'Python', name_en: 'Python', icon: '🐍', color: '#3776AB', mastery_threshold: 0.8,
      modules: [{
        id: 'mod0101', name_es: 'Fundamentos', name_en: 'Basics', order: 1, description_es: 'Variables y tipos', description_en: 'Variables and types',
        min_mastery_to_unlock: 0, level: 1, average_mastery: 0.5, status: 'available', prerequisite_id: null, prerequisite_met: true,
        skills: [skill(1, 0.9, true), skill(2, 0.5), skill(3, 0.1)],
      }],
    });
    if (p.endsWith('/content/tracks')) return json(route, TRACKS);
    if (p.endsWith('/league/current')) return json(route, LEAGUE);
    if (p.endsWith('/badges')) return json(route, []);
    if (p.endsWith('/auth/2fa/status')) return json(route, { enabled: false, backup_codes_left: 0 });
    if (p.endsWith('/billing/paddle/config')) return json(route, { enabled: false, environment: 'sandbox', client_token: null, prices: { plus: null, pro: null, certification: null, plus_annual: null, pro_annual: null } });
    if (p.endsWith('/quiz/start') && m === 'POST') return json(route, { session_id: 's1', mode: 'study', question: QUESTION, reviews_due: 0, selection_reason: null });
    if (p.endsWith('/quiz/answer') && m === 'POST') return json(route, {
      correct: true, correct_index: 0, explanation_es: 'La suma se evalúa antes de imprimir.', explanation_en: 'The sum is evaluated before printing.',
      source: null, grade: 4, xp_earned: 10, combo: 1, user_elo: 1200, next_review: null, skill_mastery: {}, session_accuracy: 1,
      next_question: null, next_selection_reason: null,
    });
    if (p.endsWith('/quiz/end') && m === 'POST') return json(route, { total_questions: 10, correct: 8, accuracy: 0.8, max_combo: 5, xp_earned: 80, duration_seconds: 240 });
    if (m === 'POST') return json(route, {});
    return json(route, { detail: 'not mocked' }, 404);
  });
}

const goto = (page: Page, screen: string) =>
  page.evaluate((s) => (window as unknown as { __whetzyStore: { getState: () => { setScreen: (x: string) => void } } }).__whetzyStore.getState().setScreen(s), screen);

type Pantalla = {
  id: string; signedIn: boolean; url: string; abre: (page: Page) => Promise<void>; listo: RegExp | string;
  /** Rutas de API propias de esta pantalla, encima de `mockApi` (las últimas mandan). */
  extra?: (page: Page) => Promise<void>;
  /** Campos de `/auth/me` propios de esta pantalla (un alumno sin onboarding, uno nuevo). */
  user?: Partial<typeof USER>;
};

// 53.5: la lección de la habilidad 1, con su ejemplo y su salida.
const LECCION = {
  id: 'l1', skill_id: 'sk010101', title_es: 'Variables', title_en: 'Variables',
  body_es: 'Una variable es un nombre que apunta a un valor guardado en memoria.',
  body_en: 'A variable is a name that points to a value stored in memory.',
  example_code: 'age = 25\nname = "Alice"\nprint(age)\nprint(name)', example_output: '25\nAlice',
  code_runtime: 'python', source: 'Python Docs — https://docs.python.org/3/tutorial/', order: 1,
};

// 53.6: abre el quiz de una pregunta (el mismo de «quiz-pregunta»).
const startQuiz1 = (page: Page) =>
  page.evaluate(() => (window as unknown as { __whetzyStore: { getState: () => { startQuiz: (m: string, n: number) => void } } }).__whetzyStore.getState().startQuiz('study', 1));

// 53.4: el alumno del primer día. Sin onboarding hecho, o recién terminado: sin
// racha, sin XP y sin ninguna respuesta; la primera lección sin ver.
const NUEVO = { level: 1, total_xp: 0, current_streak: 0, max_streak: 0, streak_freeze_available: 0, onboarding_completed_at: '2026-10-21T09:55:00Z' };
const sinVer = (n: number) => ({ ...skill(n, 0), attempts: 0, correct_count: 0, lesson_seen: false, practice_unlocked: false });
const startPlacement = (page: Page, trackId: string) =>
  page.evaluate((id) => (window as unknown as { __whetzyStore: { getState: () => { startPlacement: (x: string) => void } } }).__whetzyStore.getState().startPlacement(id), trackId);

// 52.3 (§7): Preparación necesita una certificación con formato de examen y su
// preparación por dominios. Solo para esa pantalla: con la certificación en
// TRACKS cambiarían Rutas y Hoy.
const CERT = { id: 'track90', name_es: 'PCEP', name_en: 'PCEP', order: 90, icon: '🎓', color: '#3776AB', total_questions: 400, is_certification: true, cert_provider: 'Python Institute', exam_question_count: 30, exam_duration_minutes: 40 };
const READINESS = {
  track_id: 'track90', overall_p_known: 0.4,
  domains: [
    { domain_id: 'd1', name_es: 'Fundamentos', name_en: 'Fundamentals', weight_pct: 18, p_known_mean: 0.6, skills_assessed: 4, skills_total: 6, ready: true, answers: 22, correct: 18, practice_answers: 22 },
    { domain_id: 'd2', name_es: 'Control de flujo', name_en: 'Control flow', weight_pct: 29, p_known_mean: 0.4, skills_assessed: 3, skills_total: 7, ready: false, answers: 12, correct: 7, practice_answers: 12 },
    { domain_id: 'd3', name_es: 'Colecciones', name_en: 'Collections', weight_pct: 25, p_known_mean: 0.2, skills_assessed: 1, skills_total: 6, ready: false, answers: 4, correct: 2, practice_answers: 4 },
    { domain_id: 'd4', name_es: 'Funciones y excepciones', name_en: 'Functions and exceptions', weight_pct: 28, p_known_mean: 0, skills_assessed: 0, skills_total: 8, ready: false, answers: 0, correct: 0, practice_answers: 0 },
  ],
};
// 53.8: el simulacro de PCEP, con tres preguntas y el resultado de sus cuatro dominios.
const SIM_Q = (n: number) => ({ ...QUESTION, id: `q-sim-${n}`, question_es: `Pregunta ${n} del simulacro`, question_en: `Mock question ${n}` });
const SIM_START = {
  attempt_id: 'a-sim', track_id: 'track90', duration_minutes: 40,
  started_at: '2026-10-21T10:00:00Z', expires_at: '2026-10-21T10:40:00Z',
  questions: [SIM_Q(1), SIM_Q(2), SIM_Q(3)],
};
const SIM_REPORT = {
  attempt_id: 'a-sim', status: 'submitted', expired: false, certificate: null,
  report: {
    track_id: 'track90', questions: 3, answered: 2, unanswered: 1, correct: 2, raw_pct: 67,
    per_domain: READINESS.domains.map((d, i) => ({
      domain_id: d.domain_id, name_es: d.name_es, name_en: d.name_en, weight_pct: d.weight_pct,
      correct: [1, 1, 0, 0][i], total: [1, 1, 1, 0][i], pct: [100, 100, 0, null][i], enough_questions_to_judge: false,
    })),
    elapsed_seconds: 312, duration_minutes: 40,
    scoring_note_es: 'Es tu porcentaje de aciertos, no la nota oficial.', scoring_note_en: 'This is your share of correct answers, not the official score.',
    per_domain_caveat_es: 'Con tan pocas preguntas por dominio, tómalo como orientación.', per_domain_caveat_en: 'With so few questions per domain, take it as a pointer.',
    pass_pct: null, passed: null,
  },
};
const ACCESS = { track_id: 'track90', price_usd: 39.99, price_credits: 3000, credits_balance: 120, paywall_enabled: true, purchased: false, available: true, can_start: false };
const startMock = (page: Page) =>
  page.evaluate(() => (window as unknown as { __whetzyStore: { getState: () => { startMockExam: (x: string, q: number, m: number) => void } } }).__whetzyStore.getState().startMockExam('track90', 30, 40));
const simulacro = async (p: Page) => {
  await p.route('**/api/v1/content/tracks', (r) => json(r, [...TRACKS, CERT]));
  await p.route('**/api/v1/exams/certification/*/access', (r) => json(r, ACCESS));
  await p.route('**/api/v1/exams/mock/start', (r) => json(r, SIM_START));
  await p.route('**/api/v1/exams/mock/*/submit', (r) => json(r, SIM_REPORT));
};
const empezarSimulacro = async (p: Page) => {
  await expect(p.getByTestId('home-next')).toBeVisible();
  await startMock(p);
  await p.getByRole('button', { name: /^(EMPEZAR SIMULACRO|START MOCK EXAM)$/ }).click();
  await expect(p.getByRole('timer')).toBeVisible();
};

const startReadiness = (page: Page, trackId: string) =>
  page.evaluate((id) => (window as unknown as { __whetzyStore: { getState: () => { startReadiness: (x: string) => void } } }).__whetzyStore.getState().startReadiness(id), trackId);

const PANTALLAS: Pantalla[] = [
  { id: 'landing', signedIn: false, url: '/landing', abre: async () => {}, listo: 'h1' },
  { id: 'auth', signedIn: false, url: '/auth', abre: async () => {}, listo: 'form' },
  // 53.18 (lámina derivada D1, ADR-88): el resto del primer contacto.
  {
    id: 'acceso-metodos', signedIn: false, url: '/auth', listo: '[class*="socialEmail"]', abre: async () => {},
    extra: async (p) => { await p.route('**/api/v1/auth/oauth/providers', (r) => json(r, { providers: ['google'] })); },
  },
  {
    id: 'correo-verificado', signedIn: false, url: '/verify-email?token=demo', listo: 'h1', abre: async () => {},
    extra: async (p) => { await p.route('**/api/v1/auth/verify-email', (r) => json(r, { message: 'ok' })); },
  },
  {
    id: 'olvide', signedIn: false, url: '/login', listo: 'form input[type="email"]',
    abre: async (p) => { await p.getByRole('button', { name: /^(¿Olvidaste tu contraseña\?|Forgot your password\?)$/ }).click(); },
  },
  {
    id: 'olvide-enviado', signedIn: false, url: '/login', listo: 'h1',
    extra: async (p) => { await p.route('**/api/v1/auth/forgot-password', (r) => json(r, { message: 'ok' })); },
    abre: async (p) => {
      await p.getByRole('button', { name: /^(¿Olvidaste tu contraseña\?|Forgot your password\?)$/ }).click();
      await p.locator('form input[type="email"]').fill('ana@correo.com');
      await p.locator('form input[type="email"]').press('Enter');
      await expect(p.getByRole('heading', { name: /^(Revisa tu correo|Check your email)$/ })).toBeVisible();
    },
  },
  { id: 'contrasena-nueva', signedIn: false, url: '/reset-password?token=demo', listo: 'form', abre: async () => {} },
  { id: 'hoy', signedIn: true, url: '/', abre: async (p) => { await expect(p.getByTestId('home-next')).toBeVisible(); }, listo: '[data-testid="home-next"]' },
  {
    id: 'quiz-pregunta', signedIn: true, url: '/',
    abre: async (p) => {
      await p.evaluate(() => (window as unknown as { __whetzyStore: { getState: () => { startQuiz: (m: string, n: number) => void } } }).__whetzyStore.getState().startQuiz('study', 1));
    },
    listo: '[class*="questionCard_"]',
  },
  {
    id: 'quiz-resumen', signedIn: true, url: '/',
    abre: async (p) => {
      await p.evaluate(() => (window as unknown as { __whetzyStore: { getState: () => { startQuiz: (m: string, n: number) => void } } }).__whetzyStore.getState().startQuiz('study', 1));
      await p.locator('[class*="options_"] button').first().click();
      await p.getByRole('button', { name: /^(SIGUIENTE|VER RESULTADOS|NEXT|SEE RESULTS|VIEW RESULTS)$/ }).click();
      await p.getByRole('button', { name: /^(Saltar recuento|Skip count)/ }).click({ timeout: 5000 }).catch(() => {});
    },
    listo: '[data-testid="summary-grade"]',
  },
  // 53.18: la cabecera de la lámina ya no lleva barra; la pantalla está lista cuando sale el camino.
  { id: 'rutas', signedIn: true, url: '/', abre: async (p) => { await goto(p, 'tracks'); }, listo: '[data-testid="path-node"]' },
  { id: 'perfil', signedIn: true, url: '/', abre: async (p) => { await goto(p, 'profile'); }, listo: 'h1:has-text("Ana")' },
  { id: 'liga', signedIn: true, url: '/', abre: async (p) => { await goto(p, 'league'); }, listo: '[data-testid="league-rows"]' },
  // 52.3 (§7): las tres pantallas de la serie que no tenían baseline.
  {
    id: 'preparacion', signedIn: true, url: '/',
    extra: async (p) => {
      await p.route('**/api/v1/content/tracks', (r) => json(r, [...TRACKS, CERT]));
      await p.route('**/api/v1/exams/certification/*/readiness', (r) => json(r, READINESS));
    },
    abre: async (p) => { await expect(p.getByTestId('home-next')).toBeVisible(); await startReadiness(p, 'track90'); },
    listo: 'text=PCEP',
  },
  { id: 'practica', signedIn: true, url: '/', abre: async (p) => { await expect(p.getByTestId('home-next')).toBeVisible(); await goto(p, 'practice'); }, listo: 'text=/Práctica adaptativa|Adaptive practice/' },
  { id: 'catalogo', signedIn: true, url: '/', abre: async (p) => { await expect(p.getByTestId('home-next')).toBeVisible(); await goto(p, 'marketplace'); }, listo: 'text=/Ver temario|View syllabus|See syllabus/' },
  // 53.8: certificarse.
  {
    id: 'simulacro-intro', signedIn: true, url: '/', extra: simulacro,
    abre: async (p) => { await expect(p.getByTestId('home-next')).toBeVisible(); await startMock(p); },
    listo: '[data-testid="certifying"]',
  },
  {
    id: 'simulacro-curso', signedIn: true, url: '/', extra: simulacro,
    abre: async (p) => { await empezarSimulacro(p); await p.getByRole('radio').first().click(); },
    listo: '[role="timer"]',
  },
  {
    id: 'simulacro-confirmar', signedIn: true, url: '/', extra: simulacro,
    abre: async (p) => {
      await empezarSimulacro(p);
      await p.getByRole('radio').first().click();
      await p.getByRole('button', { name: /^(Siguiente|Next)$/ }).click();
      await p.getByRole('button', { name: /^(Siguiente|Next)$/ }).click();
      await p.getByRole('button', { name: /^(ENTREGAR|SUBMIT)$/ }).click();
    },
    listo: '[role="alertdialog"]',
  },
  {
    id: 'simulacro-resultado', signedIn: true, url: '/', extra: simulacro,
    abre: async (p) => {
      await empezarSimulacro(p);
      await p.getByRole('radio').first().click();
      await p.getByRole('button', { name: /^(Siguiente|Next)$/ }).click();
      await p.getByRole('button', { name: /^(Siguiente|Next)$/ }).click();
      await p.getByRole('button', { name: /^(ENTREGAR|SUBMIT)$/ }).click();
      await p.getByRole('button', { name: /^(Entregar igualmente|Submit anyway)$/ }).click();
    },
    listo: '[class*="domains_"]',
  },
  // 53.7: volver mañana.
  {
    id: 'hoy-misiones', signedIn: true, url: '/',
    abre: async (p) => {
      await expect(p.getByTestId('home-next')).toBeVisible();
      // A 390 px la barra inferior (fija) tapa el botón y el clic no llega: se pulsa con el teclado.
      await p.getByRole('button', { name: /^(Misiones del día|Daily missions)/ }).focus();
      await p.keyboard.press('Enter');
      // Sin el anillo de foco del teclado en la captura.
      await p.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
      await p.locator('#home-missions').scrollIntoViewIfNeeded();
    },
    listo: '#home-missions',
  },
  // 53.6: practicar.
  {
    id: 'quiz-acierto', signedIn: true, url: '/',
    abre: async (p) => { await startQuiz1(p); await p.locator('[class*="options_"] button').first().click(); },
    listo: '[data-testid="feedback-panel"]',
  },
  {
    id: 'quiz-fallo', signedIn: true, url: '/',
    extra: async (p) => {
      await p.route('**/api/v1/quiz/answer', (r) => json(r, {
        correct: false, correct_index: 0, explanation_es: 'La suma se evalúa antes de imprimir.', explanation_en: 'The sum is evaluated before printing.',
        source: null, grade: 1, xp_earned: 0, combo: 0, user_elo: 1200, next_review: null, skill_mastery: {}, session_accuracy: 0,
        next_question: null, next_selection_reason: null,
      }));
    },
    abre: async (p) => { await startQuiz1(p); await p.locator('[class*="options_"] button').nth(1).click(); },
    listo: '[data-testid="feedback-panel"]',
  },
  {
    id: 'quiz-salir', signedIn: true, url: '/',
    abre: async (p) => {
      await startQuiz1(p);
      await p.locator('[class*="options_"] button').first().click();
      await expect(p.getByTestId('feedback-panel')).toBeVisible();
      await p.getByRole('button', { name: /^(Cerrar|Close)$/ }).click();
    },
    listo: '[role="alertdialog"]',
  },
  // 53.5: elegir y aprender.
  {
    id: 'catalogo-rutas', signedIn: true, url: '/',
    abre: async (p) => {
      await expect(p.getByTestId('home-next')).toBeVisible();
      await p.evaluate(() => (window as unknown as { __whetzyStore: { setState: (s: object) => void } }).__whetzyStore.setState({ tracksBrowse: true }));
      await goto(p, 'tracks');
    },
    listo: '[data-testid="tracks-search"]',
  },
  {
    id: 'leccion', signedIn: true, url: '/',
    extra: async (p) => { await p.route('**/api/v1/lessons/**', (r) => json(r, [LECCION])); },
    abre: async (p) => {
      await expect(p.getByTestId('home-next')).toBeVisible();
      await p.evaluate(() => (window as unknown as { __whetzyStore: { getState: () => { startLesson: (x: string) => void } } }).__whetzyStore.getState().startLesson('sk010101'));
      await expect(p.getByRole('progressbar')).toBeVisible();
      for (let i = 0; i < 6; i++) await p.keyboard.press('ArrowRight');
      await p.getByRole('button', { name: /Ver la salida|Show the output/ }).click();
      // 53.8: pulsar «Ver la salida» a veces desplaza la página y a veces no, y la
      // captura salía distinta al azar. Arriba del todo, siempre igual.
      await p.evaluate(() => window.scrollTo(0, 0));
    },
    listo: 'text=Alice',
  },
  // 53.4: el primer día.
  { id: 'onboarding', signedIn: true, url: '/', user: { ...NUEVO, onboarding_completed_at: null }, abre: async () => {}, listo: '[data-testid="onboarding-step"]' },
  {
    id: 'onboarding-rutas', signedIn: true, url: '/', user: { ...NUEVO, onboarding_completed_at: null },
    abre: async (p) => { await p.getByRole('button', { name: /^(Aprender|Learn)$/ }).click(); },
    listo: '[data-testid="track-track01"]',
  },
  {
    id: 'prueba-nivel', signedIn: true, url: '/',
    extra: async (p) => {
      await p.route('**/api/v1/placement/start', (r) => json(r, { session_id: 'p1', track_id: 'track01', question: QUESTION, questions_answered: 3 }));
    },
    abre: async (p) => {
      await expect(p.getByTestId('home-next')).toBeVisible();
      await startPlacement(p, 'track01');
      await p.getByRole('button', { name: /^(COMENZAR EXAMEN|START EXAM)$/ }).click();
    },
    listo: '[data-testid="placement-option"]',
  },
  {
    id: 'hoy-nuevo', signedIn: true, url: '/', user: NUEVO,
    extra: async (p) => {
      await p.route('**/api/v1/progress/dashboard', (r) => json(r, { level: 1, total_xp: 0, current_streak: 0, max_streak: 0, streak_freeze_available: 0, last_active: null, reviews_due: 0, tracks: MASTERY.map((m) => ({ ...m, average_mastery: 0, skills_mastered: 0 })), total_sessions: 0, total_questions_answered: 0, overall_accuracy: 0 }));
      await p.route('**/api/v1/progress/skills**', (r) => json(r, []));
      await p.route('**/api/v1/missions', (r) => json(r, [
        { mission: { id: 'm1', type: 'questions_answered', target_value: 10, xp_reward: 20, name_es: 'Responde 10 preguntas', name_en: 'Answer 10 questions' }, progress: 0, completed: false, date: '2026-10-21' },
      ]));
      await p.route('**/api/v1/progress/curriculum**', (r) => json(r, {
        track_id: 'track01', name_es: 'Python', name_en: 'Python', icon: '🐍', color: '#3776AB', mastery_threshold: 0.8,
        modules: [{
          id: 'mod0101', name_es: 'Fundamentos', name_en: 'Basics', order: 1, description_es: 'Variables y tipos', description_en: 'Variables and types',
          min_mastery_to_unlock: 0, level: 1, average_mastery: 0, status: 'available', prerequisite_id: null, prerequisite_met: true,
          skills: [sinVer(1), sinVer(2), sinVer(3)],
        }],
      }));
    },
    abre: async (p) => { await expect(p.getByTestId('home-next')).toBeVisible(); },
    listo: '[data-testid="home-next"]',
  },
  // 53.18 (ADR-89): las pantallas sin maqueta que no tenían captura, con el lenguaje neón.
  { id: 'estadisticas', signedIn: true, url: '/', abre: async (p) => { await expect(p.getByTestId('home-next')).toBeVisible(); await goto(p, 'stats'); }, listo: 'h1' },
  {
    id: 'cartera', signedIn: true, url: '/',
    extra: async (p) => {
      await p.route('**/api/v1/economy/balance', (r) => json(r, { balance: 120, currency: 'credits', expires_in_days: 365 }));
      await p.route('**/api/v1/economy/prices', (r) => json(r, {
        credit_value_usd: 0.01, learning_monthly_cap: 500,
        grifos: [{ event: 'lesson_completed', credits: 5, cap: 'daily' }],
        sumideros: [{ item: 'streak_freeze', cost: 50 }],
      }));
      await p.route('**/api/v1/economy/referral/code', (r) => json(r, { code: 'ANA-1234', share_url: 'https://whetzy.com/r/ANA-1234' }));
    },
    abre: async (p) => { await expect(p.getByTestId('home-next')).toBeVisible(); await goto(p, 'wallet'); },
    listo: '[data-testid="wallet-balance"]',
  },
  { id: 'legal', signedIn: false, url: '/privacy', abre: async () => {}, listo: 'h1' },
  {
    id: 'estado', signedIn: false, url: '/status',
    extra: async (p) => { await p.route('**/health/**', (r) => json(r, { status: 'ready' })); },
    abre: async () => {}, listo: 'h1',
  },
  { id: 'evidencia', signedIn: false, url: '/evidence', abre: async () => {}, listo: 'h1' },
  { id: 'borrar-cuenta', signedIn: true, url: '/delete-account', abre: async () => {}, listo: 'h1' },
];

for (const lang of ['es', 'en'] as const) {
  for (const theme of ['dark', 'light'] as const) {
    for (const width of [390, 1280]) {
      test.describe(`${lang} · ${theme} · ${width}`, () => {
        test.use({ locale: lang === 'es' ? 'es-ES' : 'en-US', viewport: { width, height: width === 390 ? 844 : 800 } });

        for (const s of PANTALLAS) {
          test(s.id, async ({ page }) => {
            await page.clock.setFixedTime(new Date('2026-10-21T10:00:00Z'));
            await page.addInitScript(([th, lg]) => {
              try { localStorage.setItem('whetzy_theme', th); localStorage.setItem('whetzy_lang', lg); } catch { /* sin storage */ }
            }, [theme, lang] as const);
            // Una pantalla que revienta deja el lienzo en blanco y la captura «cuadra»
            // con una baseline en blanco: los errores de página fallan el test.
            const errores: string[] = [];
            page.on('pageerror', (e) => errores.push(e.message));
            await mockApi(page, { signedIn: s.signedIn, lang, user: s.user });
            await s.extra?.(page);
            await page.goto(s.url);
            await s.abre(page);
            await expect(page.locator(String(s.listo)).first()).toBeVisible({ timeout: 15_000 });
            await page.evaluate(() => document.fonts.ready);
            // 53.18: el puntero fuera de la pantalla. Tras un clic se quedaba encima de lo que
            // apareciera en su sitio («Probar este código» en `leccion`) y la captura salía con
            // o sin hover según el reparto: un intermitente, no un cambio de la app.
            // Borde derecho a media altura: a 390 y a 1280 cae en el margen vacío, fuera de la
            // barra superior y de la inferior (en (0, 0) rozaba la cabecera).
            const vp = page.viewportSize()!;
            await page.mouse.move(vp.width - 1, Math.round(vp.height / 2));
            await page.waitForTimeout(500);
            // Cifras vivas (racha, XP, contadores, puestos): fijas por el mock, pero
            // enmascaradas igual para que un reparto nuevo de la liga no ensucie el diff.
            const mask = [
              page.locator('[class*="topbar_"] [class*="stat"]'),
              page.getByTestId('missions-count'),
              page.getByTestId('summary-grade'),
            ];
            expect(errores, 'la pantalla lanzó una excepción').toEqual([]);
            await expect(page).toHaveScreenshot(`${s.id}-${lang}-${theme}-${width}.png`, { mask });
            if (process.env.WHETZY_VISUAL_AXE) {
              const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
              expect(r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([]);
            }
          });
        }
      });
    }
  }
}
