import { create } from 'zustand';
import { clampFxLevel, DEFAULT_FX_LEVEL, type FxLevel } from '../lib/fxLevel';
import { levelFromXp, xpForLevel } from '../lib/level';
import { persist } from 'zustand/middleware';
import { auth, logout as apiLogout, type UserRead } from '../services/api';

type Language = 'es' | 'en';
export type Screen = 'home' | 'quiz' | 'stats' | 'league' | 'profile' | 'placement' | 'tracks' | 'duels' | 'mockexam' | 'lesson' | 'trackexam' | 'readiness' | 'admin' | 'instructor' | 'marketplace' | 'wallet' | 'playground' | 'projects' | 'practice';
type LeagueTier = 'bronze' | 'silver' | 'gold' | 'platinum' | 'diamond';

interface UserProfile {
  id: string;
  username: string;
  displayName: string;
  avatarEmoji: string;
  email: string;
  level: number;
  totalXp: number;
  xpToNextLevel: number;
  currentStreak: number;
  maxStreak: number;
  streakFreezeAvailable: number;
  lastActive: string;
  /** Desbloquea funciones: plan de pago o plan ganado con referidos. El
   *  checkout no lo usa: pregunta a `/auth/me` por el de pago. */
  isPremium: boolean;
  /** Plan ganado con referidos y hasta cuándo (ADR-57); null si no hay. */
  grantedTier: 'plus' | 'pro' | null;
  grantedUntil: string | null;
  /** Recibir correos de ofertas (la baja se hace desde Ajustes o desde el correo). */
  marketingEmails: boolean;
  /** 24.8: perfil público activado por la persona (privado por defecto). */
  publicProfileOptIn: boolean;
  /** 24.8: el servidor permite perfiles públicos; sin esto no se ve el interruptor. */
  publicProfilesEnabled: boolean;
  /** «Instructor» en Perfil: solo creadores (plan Creador, dueño o admin). */
  canCreateCourses: boolean;
  /** «Admin» en Perfil: solo el dueño. `/auth/me` no mandaba `is_admin`, así
   *  que el enlace no se veía nunca (auditoría de pantallas, 2026-10-16). */
  isOwner: boolean;
  /** Ola 2: «A fondo» del tutor (Pro Max o superior), lo decide el servidor. */
  tutorDeepAccess: boolean;
  /** 45.3 (ADR-66 E4): false → franja «verifica tu correo» (`VerifyEmailBanner`). */
  emailVerified: boolean;
  /** 43.3 (D2): el servidor guarda que terminó el onboarding (`onboarding_completed_at`). */
  onboardingCompleted: boolean;
  /** 43.3 (D2): horas por semana (0 <3 h, 1 3-10 h, 2 >10 h); se elige en Perfil. */
  weeklyTime: number | null;
  /** 43.3 (D2): la certificación elegida en el onboarding. Hoy enseña su «mayor palanca» (46.3c). */
  targetCertificationId: string | null;
  language: Language;
  league: LeagueTier;
}

interface QuizState {
  currentQuestion: number;
  totalQuestions: number;
  score: number;
  combo: number;
  maxCombo: number;
  xpEarned: number;
  answered: boolean;
  timerValue: number;
  mode: 'study' | 'review' | 'placement' | 'exam';
  recentAccuracy: boolean[];
  trackId: string | null;
  skillId: string | null;
  /** Hoy por dominios (2026-10-26): el quiz acotado a un módulo o a un dominio del examen. */
  moduleId: string | null;
  domainId: string | null;
}

interface Mission {
  id: string;
  type: string;
  targetValue: number;
  progress: number;
  xpReward: number;
  completed: boolean;
}

interface AppState {
  // Navigation
  currentScreen: Screen;
  previousScreen: Screen;
  setScreen: (screen: Screen) => void;

  // User
  user: UserProfile;
  updateUser: (updates: Partial<UserProfile>) => void;
  addXp: (amount: number) => void;
  hydrateFromApi: () => Promise<void>;
  signOut: () => void;

  // Quiz
  quiz: QuizState;
  startQuiz: (
    mode: QuizState['mode'],
    totalQuestions: number,
    opts?: { trackId?: string; skillId?: string; moduleId?: string; domainId?: string },
  ) => void;
  /** Sube con cada startQuiz: la pantalla se monta de nuevo aunque ya estés en
   *  'quiz' (p. ej. «Otra sesión» desde el resumen), en vez de quedarse en él. */
  quizRun: number;
  answerQuestion: (correct: boolean, xp: number) => void;
  nextQuestion: () => void;
  resetQuiz: () => void;

  // Mock exam
  mockExamTrackId: string | null;
  /** Formato del track; null = desconocido, y entonces no se pinta ninguna cifra. */
  mockExamQuestionCount: number | null;
  mockExamDurationMinutes: number | null;
  startMockExam: (trackId: string, questionCount?: number | null, durationMinutes?: number | null) => void;

  // Track final exam / module test-out (17.2). One slice for both: they are the
  // same sitting with a different blueprint, and `trackExamKind` is what the
  // screen switches on.
  trackExamKind: 'track_final' | 'test_out';
  trackExamTargetId: string | null;
  trackExamQuestionCount: number | null;
  trackExamDurationMinutes: number | null;
  trackExamPassPct: number | null;
  startTrackExam: (
    kind: 'track_final' | 'test_out',
    targetId: string,
    blueprint: { questions: number; durationMinutes: number; passPct: number },
  ) => void;

  // Lesson
  lessonSkillId: string | null;
  startLesson: (skillId: string) => void;

  // Certification readiness (18.1)
  readinessTrackId: string | null;
  startReadiness: (trackId: string) => void;
  /** Track sobre el que corre la prueba de nivel; el motor CAT es por track. */
  placementTrackId: string | null;
  startPlacement: (trackId: string) => void;
  /** Ruta abierta en «Rutas». Vive aquí y no en la pantalla: al volver de un
   *  simulacro o de una lección, la pantalla se monta de nuevo y antes caía
   *  siempre en track01, aunque vinieras de AWS. */
  selectedTrackId: string;
  /** 43.4 (ADR-65 D5): la ruta activa, la de `target_track_id` en el servidor.
   *  Distinta de `selectedTrackId`, que es la que se está mirando en Rutas:
   *  abrir una ruta para verla no la hace tuya. null hasta que se elige. */
  activeTrackId: string | null;
  /** Hace de `trackId` la ruta activa y la guarda en el servidor. */
  setActiveTrack: (trackId: string) => void;
  /** Abre Rutas en el catálogo (para cambiar de ruta), no en el detalle. */
  browseTracks: () => void;
  tracksBrowse: boolean;
  /** 43.6 (ADR-65 D8): Proyectos abierto desde el detalle de una ruta enseña
   *  solo los de esa ruta; sin ruta (null), todos. Hoy ya no lo abre (ADR-75). */
  projectsTrackId: string | null;
  openProjects: (trackId: string | null) => void;
  /** 43.7 (ADR-65 D9): ejemplo con el que se abre el playground desde una
   *  lección; null desde Rutas (playground libre). */
  playgroundSeed: { runtime: 'python' | 'sql' | 'js'; code: string; skillId: string } | null;
  openPlayground: (seed: { runtime: 'python' | 'sql' | 'js'; code: string; skillId: string } | null) => void;
  /** 43.7: paso de la lección desde el que se abrió el playground, para volver a él. */
  lessonReturn: { skillId: string; step: number } | null;
  openTrack: (trackId: string) => void;

  // Missions
  missions: Mission[];
  updateMission: (id: string, progress: number) => void;

  // Settings
  language: Language;
  setLanguage: (lang: Language) => void;
  soundEnabled: boolean;
  /** 46.9: true en cuanto el alumno toca el interruptor; un cambio futuro del
   *  valor por defecto no pisa una elección. */
  soundChosen: boolean;
  toggleSound: () => void;
  /** Mostrar el «¿Por qué?» del tutor IA (Ajustes). Solo afecta a este dispositivo. */
  aiExplanations: boolean;
  toggleAiExplanations: () => void;
  hapticEnabled: boolean;
  toggleHaptic: () => void;
  /** 47.2 (ADR-72 #3): dial de efectos visuales 0–4, por defecto 3. */
  fxLevel: FxLevel;
  setFxLevel: (level: FxLevel) => void;
  /** 46.11: cuándo gastó el servidor un comodín (escudo en la TopBar). No se guarda. */
  streakShieldAt: number | null;
  showStreakShield: () => void;
}


function mapApiUser(u: UserRead): UserProfile {
  return {
    id: u.id,
    username: u.username,
    displayName: u.display_name,
    avatarEmoji: u.avatar_emoji || '🧠',
    email: u.email,
    level: u.level,
    totalXp: u.total_xp,
    xpToNextLevel: xpForLevel(u.level),
    currentStreak: u.current_streak,
    maxStreak: u.max_streak,
    streakFreezeAvailable: u.streak_freeze_available,
    lastActive: u.last_active ?? new Date().toISOString(),
    isPremium: u.is_premium || Boolean(u.granted_tier),
    grantedTier: u.granted_tier ?? null,
    grantedUntil: u.granted_tier_expires_at ?? null,
    marketingEmails: !u.marketing_emails_opt_out,
    publicProfileOptIn: u.public_profile_opt_in ?? false,
    publicProfilesEnabled: u.public_profiles_enabled ?? false,
    canCreateCourses: u.can_create_courses ?? false,
    isOwner: u.is_owner ?? false,
    tutorDeepAccess: u.tutor_deep_access ?? false,
    emailVerified: u.email_verified ?? true,
    onboardingCompleted: Boolean(u.onboarding_completed_at),
    weeklyTime: u.onboarding_weekly_time ?? null,
    targetCertificationId: u.target_certification_id ?? null,
    language: u.language,
    league: 'bronze',
  };
}

/** El id del perfil de muestra antes de hidratar contra `/auth/me` y después
 *  de `signOut()`. `App.tsx` lo usa para saber que la sesión real terminó,
 *  en vez de la cookie `whetzy_logged_in` (invisible entre dominios en
 *  producción — 30.9). */
export const DEFAULT_USER_ID = 'demo-user';

const defaultUser: UserProfile = {
  id: DEFAULT_USER_ID,
  username: 'federico',
  displayName: 'Federico G.',
  avatarEmoji: '🧠',
  email: '',
  // 47.6: el nivel del marcador de posición sale de la misma regla que el backend.
  level: levelFromXp(4320),
  totalXp: 4320,
  xpToNextLevel: xpForLevel(levelFromXp(4320)),
  currentStreak: 14,
  maxStreak: 23,
  streakFreezeAvailable: 1,
  lastActive: new Date().toISOString(),
  isPremium: false,
  grantedTier: null,
  grantedUntil: null,
  marketingEmails: true,
  publicProfileOptIn: false,
  publicProfilesEnabled: false,
  canCreateCourses: false,
  isOwner: false,
  tutorDeepAccess: false,
  emailVerified: true,
  onboardingCompleted: false,
  weeklyTime: null,
  targetCertificationId: null,
  language: 'es',
  league: 'gold',
};

const defaultQuiz: QuizState = {
  currentQuestion: 0,
  totalQuestions: 10,
  score: 0,
  combo: 0,
  maxCombo: 0,
  xpEarned: 0,
  answered: false,
  timerValue: 30,
  mode: 'study',
  recentAccuracy: [],
  trackId: null,
  skillId: null,
  moduleId: null,
  domainId: null,
};

const defaultMissions: Mission[] = [
  { id: 'm1', type: 'answer_questions', targetValue: 10, progress: 7, xpReward: 30, completed: false },
  { id: 'm2', type: 'get_combo', targetValue: 5, progress: 5, xpReward: 20, completed: true },
  { id: 'm3', type: 'review_due', targetValue: 3, progress: 1, xpReward: 20, completed: false },
];

export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      currentScreen: 'home',
      previousScreen: 'home',
      setScreen: (screen) =>
        set((s) => ({ previousScreen: s.currentScreen, currentScreen: screen })),

      user: defaultUser,
      updateUser: (updates) =>
        set((s) => ({ user: { ...s.user, ...updates } })),
      hydrateFromApi: async () => {
        const apiUser = await auth.me();
        // D-20: la ruta elegida vive en el servidor; el localStorage solo la recuerda.
        set(apiUser.target_track_id
          ? { user: mapApiUser(apiUser), selectedTrackId: apiUser.target_track_id, activeTrackId: apiUser.target_track_id }
          : { user: mapApiUser(apiUser), activeTrackId: null });
      },
      signOut: () => {
        apiLogout();
        set({ user: defaultUser, currentScreen: 'home', activeTrackId: null });
      },
      // 47.2: el nivel sale de la XP como en el backend (lib/level), no de una
      // curva propia que subía de nivel en sitios distintos.
      addXp: (amount) =>
        set((s) => {
          const totalXp = s.user.totalXp + amount;
          const level = levelFromXp(totalXp);
          return { user: { ...s.user, totalXp, level, xpToNextLevel: xpForLevel(level) } };
        }),

      quiz: defaultQuiz,
      quizRun: 0,
      startQuiz: (mode, totalQuestions, opts) =>
        set((s) => ({
          quizRun: s.quizRun + 1,
          quiz: {
            ...defaultQuiz,
            mode,
            totalQuestions,
            trackId: opts?.trackId ?? null,
            skillId: opts?.skillId ?? null,
            moduleId: opts?.moduleId ?? null,
            domainId: opts?.domainId ?? null,
          },
          currentScreen: 'quiz',
        })),
      answerQuestion: (correct, xp) =>
        set((s) => ({
          quiz: {
            ...s.quiz,
            answered: true,
            score: correct ? s.quiz.score + 1 : s.quiz.score,
            combo: correct ? s.quiz.combo + 1 : 0,
            maxCombo: correct
              ? Math.max(s.quiz.maxCombo, s.quiz.combo + 1)
              : s.quiz.maxCombo,
            xpEarned: s.quiz.xpEarned + xp,
            recentAccuracy: [...s.quiz.recentAccuracy, correct],
          },
        })),
      nextQuestion: () =>
        set((s) => ({
          quiz: {
            ...s.quiz,
            currentQuestion: s.quiz.currentQuestion + 1,
            answered: false,
            timerValue: 30,
          },
        })),
      resetQuiz: () => set({ quiz: defaultQuiz }),

      mockExamTrackId: null,
      // Sin cifras por defecto (34.6, 2026-10-25): 65 · 90 eran las de AWS y se
      // pintaban en cualquier track al que se entrara sin su formato.
      mockExamQuestionCount: null,
      mockExamDurationMinutes: null,
      startMockExam: (trackId, questionCount = null, durationMinutes = null) =>
        set((s) => ({ mockExamTrackId: trackId, mockExamQuestionCount: questionCount, mockExamDurationMinutes: durationMinutes, previousScreen: s.currentScreen, currentScreen: 'mockexam' })),

      trackExamKind: 'track_final',
      trackExamTargetId: null,
      // Sin cifras por defecto (34.6, 2026-10-25): 20 · 30 · 70 eran los mínimos
      // del servicio y se veían como si fueran las del examen. Sin cifras, la
      // pantalla las pide a /exams/.../blueprint.
      trackExamQuestionCount: null,
      trackExamDurationMinutes: null,
      trackExamPassPct: null,
      startTrackExam: (kind, targetId, blueprint) =>
        set((s) => ({
          trackExamKind: kind,
          trackExamTargetId: targetId,
          trackExamQuestionCount: blueprint.questions,
          trackExamDurationMinutes: blueprint.durationMinutes,
          trackExamPassPct: blueprint.passPct,
          previousScreen: s.currentScreen,
          currentScreen: 'trackexam',
        })),

      lessonSkillId: null,
      startLesson: (skillId) =>
        set((s) => ({ lessonSkillId: skillId, previousScreen: s.currentScreen, currentScreen: 'lesson' })),

      readinessTrackId: null,
      startReadiness: (trackId) =>
        set((s) => ({ readinessTrackId: trackId, previousScreen: s.currentScreen, currentScreen: 'readiness' })),

      placementTrackId: null,
      startPlacement: (trackId) =>
        set((s) => ({ placementTrackId: trackId, previousScreen: s.currentScreen, currentScreen: 'placement' })),

      selectedTrackId: 'track01',
      activeTrackId: null,
      tracksBrowse: false,
      projectsTrackId: null,
      playgroundSeed: null,
      lessonReturn: null,
      openPlayground: (seed) =>
        set((s) => ({ playgroundSeed: seed, previousScreen: s.currentScreen, currentScreen: 'playground' })),
      openProjects: (trackId) =>
        set((s) => ({ projectsTrackId: trackId, previousScreen: s.currentScreen, currentScreen: 'projects' })),
      browseTracks: () =>
        set((s) => ({ tracksBrowse: true, previousScreen: s.currentScreen, currentScreen: 'tracks' })),
      setActiveTrack: (trackId) => {
        const current = get();
        if (current.activeTrackId === trackId) {
          // Reabrir la ruta activa puede cambiar la selección local, pero no
          // requiere repetir el PATCH que ya estableció el mismo target.
          if (current.selectedTrackId !== trackId) set({ selectedTrackId: trackId });
          return;
        }
        set({ activeTrackId: trackId, selectedTrackId: trackId });
        // Nunca se borra progreso al cambiar: todo vive por skill y por track.
        void auth.updateMe({ target_track_id: trackId }).catch(() => { /* sin red: vale en este dispositivo */ });
      },
      openTrack: (trackId) =>
        set((s) => ({ selectedTrackId: trackId, previousScreen: s.currentScreen, currentScreen: 'tracks' })),

      missions: defaultMissions,
      updateMission: (id, progress) =>
        set((s) => ({
          missions: s.missions.map((m) =>
            m.id === id
              ? { ...m, progress, completed: progress >= m.targetValue }
              : m
          ),
        })),

      language: 'es',
      setLanguage: (lang) => set({ language: lang }),
      // Encendido por defecto (46.9, ADR-67 D3); aun así no suena antes del
      // primer gesto (`lib/feedbackFx`).
      soundEnabled: true,
      soundChosen: false,
      toggleSound: () => set((s) => ({ soundEnabled: !s.soundEnabled, soundChosen: true })),
      aiExplanations: true,
      toggleAiExplanations: () => set((s) => ({ aiExplanations: !s.aiExplanations })),
      hapticEnabled: true,
      toggleHaptic: () => set((s) => ({ hapticEnabled: !s.hapticEnabled })),
      fxLevel: DEFAULT_FX_LEVEL,
      setFxLevel: (level) => set({ fxLevel: clampFxLevel(level) }),
      streakShieldAt: null,
      showStreakShield: () => set({ streakShieldAt: Date.now() }),
    }),
    {
      name: 'learning-engine-store',
      // v1 (46.2): el `soundEnabled` guardado se forzó a false (nadie lo había
      // elegido). v2 (46.9, ADR-67 D3): encendido por defecto. Un false de v1
      // no distingue elección de valor forzado, así que pasa a encendido; un
      // true solo pudo ser elección y se queda. Desde v2, `soundChosen` lo dice.
      // v3 (47.2, ADR-72 #3): el dial de efectos, por defecto 3.
      version: 3,
      migrate: (persisted, version) => {
        const state = (persisted ?? {}) as Record<string, unknown>;
        if (version < 2) {
          state.soundEnabled = true;
          state.soundChosen = false;
        }
        if (version < 3) state.fxLevel = DEFAULT_FX_LEVEL;
        return state as unknown as AppState;
      },
      partialize: (state) => ({
        user: state.user,
        language: state.language,
        soundEnabled: state.soundEnabled,
        soundChosen: state.soundChosen,
        aiExplanations: state.aiExplanations,
        hapticEnabled: state.hapticEnabled,
        fxLevel: state.fxLevel,
        missions: state.missions,
        selectedTrackId: state.selectedTrackId,
        activeTrackId: state.activeTrackId,
      }),
    }
  )
);
