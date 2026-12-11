import { useEffect, useState, lazy, Suspense, useRef } from 'react';
import { AnimatePresence, motion, MotionConfig } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { Capacitor } from '@capacitor/core';
import { canSell } from './lib/billing';
import i18n from './i18n';
import { useAppStore, DEFAULT_USER_ID } from './stores/useAppStore';
import { ApiError, auth, logout, setOnSessionExpired } from './services/api';
import { TopBar } from './components/layout/TopBar';
import { BottomNav } from './components/layout/BottomNav';
import { Toast } from './components/common/Toast';
import { FxCanvas } from './components/common/FxCanvas';
import { applyFxLevel } from './lib/fxLevel';
import { BrandMark } from './components/common/BrandMark';
import './styles/global.css';
import { OfflineIndicator } from './components/common/OfflineIndicator';
import { VerifyEmailBanner } from './components/common/VerifyEmailBanner';
import { useGestures } from './hooks/useGestures';
import { safeNext } from './lib/paddle';
import { useRedirectIfSignedIn } from './lib/authRedirect';
import { IMMERSIVE_SCREENS, navigationTargetForSwipe } from './lib/immersiveScreens';
import { useScreenHistory } from './lib/screenHistory';
import { PageEnter } from './components/common/PageEnter';
import { useStandaloneLanguage } from './lib/standaloneLanguage';

// Every screen is loaded on demand. Statically importing them put the whole
// app — quiz, Pyodide, Lottie, duels — into the landing page's first bundle,
// which is the page most likely to be opened cold on a mid-range phone over
// 4G. Each entry below is its own chunk; a visitor downloads the one screen
// they are actually looking at.
const HomeScreen = lazy(() => import('./pages/HomeScreen').then((m) => ({ default: m.HomeScreen })));
const QuizScreen = lazy(() => import('./pages/QuizScreen').then((m) => ({ default: m.QuizScreen })));
const StatsScreen = lazy(() => import('./pages/StatsScreen').then((m) => ({ default: m.StatsScreen })));
const LeagueScreen = lazy(() => import('./pages/LeagueScreen').then((m) => ({ default: m.LeagueScreen })));
const ProfileScreen = lazy(() => import('./pages/ProfileScreen').then((m) => ({ default: m.ProfileScreen })));
const PlacementScreen = lazy(() => import('./pages/PlacementScreen').then((m) => ({ default: m.PlacementScreen })));
const TracksScreen = lazy(() => import('./pages/TracksScreen').then((m) => ({ default: m.TracksScreen })));
const DuelScreen = lazy(() => import('./pages/DuelScreen').then((m) => ({ default: m.DuelScreen })));
const AuthScreen = lazy(() => import('./pages/AuthScreen').then((m) => ({ default: m.AuthScreen })));
const ResetPasswordPage = lazy(() =>
  import('./pages/ResetPasswordPage').then((m) => ({ default: m.ResetPasswordPage }))
);
const VerifyEmailPage = lazy(() =>
  import('./pages/VerifyEmailPage').then((m) => ({ default: m.VerifyEmailPage }))
);
const DeleteAccountScreen = lazy(() =>
  import('./pages/DeleteAccountScreen').then((m) => ({ default: m.DeleteAccountScreen }))
);
const LegalScreen = lazy(() => import('./pages/LegalScreen').then((m) => ({ default: m.LegalScreen })));
const OnboardingScreen = lazy(() =>
  import('./pages/OnboardingScreen')
);
const LandingScreen = lazy(() => import('./pages/LandingScreen'));
const CheckoutScreen = lazy(() => import('./pages/CheckoutScreen'));
const TrackExamScreen = lazy(() =>
  import('./pages/TrackExamScreen').then((m) => ({ default: m.TrackExamScreen }))
);
// Lazy like the other standalone pages: a visitor checking somebody else's
// certificate should not download the quiz engine to read one card.
const CertificateScreen = lazy(() =>
  import('./pages/CertificateScreen').then((m) => ({ default: m.CertificateScreen }))
);
const MasteryReportScreen = lazy(() =>
  import('./pages/MasteryReportScreen').then((m) => ({ default: m.MasteryReportScreen }))
);
const PublicProfileScreen = lazy(() =>
  import('./pages/PublicProfileScreen').then((m) => ({ default: m.default }))
);
const MockExamScreen = lazy(() =>
  import('./pages/MockExamScreen').then((m) => ({ default: m.MockExamScreen }))
);
const LessonScreen = lazy(() =>
  import('./pages/LessonScreen').then((m) => ({ default: m.LessonScreen }))
);
const EvidenceScreen = lazy(() =>
  import('./pages/EvidenceScreen').then((m) => ({ default: m.EvidenceScreen }))
);
const ReadinessScreen = lazy(() =>
  import('./pages/ReadinessScreen').then((m) => ({ default: m.ReadinessScreen }))
);
const AdminRoute = lazy(() => import('./pages/AdminRoute').then((m) => ({ default: m.AdminRoute })));
const InstructorScreen = lazy(() => import('./pages/InstructorScreen'));
const MarketplaceScreen = lazy(() => import('./pages/MarketplaceScreen').then((m) => ({ default: m.MarketplaceScreen })));
const WalletScreen = lazy(() => import('./pages/WalletScreen'));
const PlaygroundScreen = lazy(() =>
  import('./pages/PlaygroundScreen').then((m) => ({ default: m.PlaygroundScreen }))
);
const ProjectScreen = lazy(() =>
  import('./pages/ProjectScreen').then((m) => ({ default: m.ProjectScreen }))
);
const PracticeScreen = lazy(() =>
  import('./pages/PracticeScreen').then((m) => ({ default: m.PracticeScreen }))
);
// Public, unauthenticated status page — checked before any auth machinery so
// it stays reachable even when the backend is down.
const StatusPage = lazy(() => import('./pages/StatusPage'));

/** Landing con la transición de eje, solo con transform: no oculta el hero prerenderizado (LCP; ver PageEnter). */
function LandingPage() {
  return <PageEnter fade={false}><LandingScreen /></PageEnter>;
}
// Rutas de marketing reservadas en la fase 0 (docs/SESIONES.md): las rellena
// S6 (marketing); hasta entonces sus componentes estan vacios.
const CareerPage = lazy(() => import('./pages/marketing/CareerPage'));
const EnterprisePage = lazy(() => import('./pages/marketing/EnterprisePage'));
const BlogPage = lazy(() => import('./pages/marketing/BlogPage'));
// Dev-only showcase (34.3). `import.meta.env.DEV` is a compile-time
// constant Vite/Rollup evaluates during the build, so this whole branch —
// including the dynamic import below — is dead-code-eliminated out of the
// production bundle, not just hidden behind a runtime check someone could
// defeat by typing the URL.
const UiKitScreen = import.meta.env.DEV
  ? lazy(() => import('./pages/UiKitScreen'))
  : null;

// URL-based routing for standalone pages (no React Router needed)
const STANDALONE_DOC: Record<string, string> = {
  '/delete-account': 'deleteAccount',
  '/privacy': 'privacy',
  '/terms': 'terms',
  '/refund': 'refund',
  '/landing': 'landing',
  '/evidence': 'evidence',
};

type AuthState = 'checking' | 'retrying' | 'unauthed' | 'authed';

/**
 * These pages used to be returned straight out of `App`, above the effect that
 * calls `i18n.changeLanguage`. That effect therefore never ran for them, so the
 * privacy policy, the terms, the deletion flow and the landing always rendered
 * in the fallback language whatever the user had chosen — and `<html lang>`
 * stayed wrong with it. Giving them their own component means the language is
 * applied before anything is painted.
 */
function StandalonePage({ path }: { path: string }) {
  // Sin cuenta, el del navegador o lo elegido en la portada (lib/standaloneLanguage).
  const userLanguage = useStandaloneLanguage();
  const { t } = useTranslation();

  useEffect(() => {
    const doc = STANDALONE_DOC[path];
    if (doc) document.title = t(`docTitle.${doc}`);
  }, [path, t, userLanguage]);

  if (path === '/delete-account') return <Screen><DeleteAccountScreen /></Screen>;
  if (path === '/privacy') return <Screen><LegalScreen doc="privacy" /></Screen>;
  if (path === '/terms') return <Screen><LegalScreen doc="terms" /></Screen>;
  if (path === '/refund') return <Screen><LegalScreen doc="refund" /></Screen>;
  if (path === '/evidence') return <Screen><EvidenceScreen /></Screen>;
  if (path === '/landing') return <Screen><LandingPage /></Screen>;

  return <Screen><LandingPage /></Screen>;
}

/** `/certificate/<code>` — the public verification page (17.2).
 *
 *  Separate from `STANDALONE_DOC` because it is a prefix route rather than an
 *  exact path, and separate from `StandalonePage` because it takes the code out
 *  of the URL. It is standalone for the same reason the legal pages are: it has
 *  to render for a visitor with no account and no session.
 */
const CERTIFICATE_PATH = '/certificate/';

function StandaloneCertificate({ code }: { code: string }) {
  // Lo abre alguien sin cuenta: su navegador, no el 'es' por defecto del store.
  useStandaloneLanguage();

  return <Screen><CertificateScreen code={code} /></Screen>;
}

/** `/report/<code>` — informe de dominio público (ECONOMIA §2.3). Standalone por
 *  lo mismo que el certificado: lo abre alguien sin cuenta. */
const REPORT_PATH = '/report/';

function StandaloneReport({ code }: { code: string }) {
  // Lo abre alguien sin cuenta: su navegador, no el 'es' por defecto del store.
  useStandaloneLanguage();

  return <Screen><MasteryReportScreen code={code} /></Screen>;
}

// 43.3 (ADR-65 D2): el onboarding hecho vive en el servidor
// (`onboarding_completed_at`), así que otro navegador no lo repite. La marca
// antigua del localStorage sigue valiendo para quien lo terminó sin red: se
// sube al servidor la primera vez que se ve.
function needsOnboarding(userId: string, completedOnServer: boolean): boolean {
  if (completedOnServer) return false;
  let local = false;
  try {
    local = Boolean(localStorage.getItem(`whetzy_onboarded_${userId}`));
  } catch {
    return false;
  }
  if (local) void auth.updateMe({ onboarding_completed: true }).catch(() => { /* se reintenta en el próximo arranque */ });
  return !local;
}

function normalizePath(pathname: string): string {
  if (pathname.endsWith('/') && pathname !== '/') return pathname.slice(0, -1);
  return pathname;
}

const NEXT_KEY = 'whetzy_next';

function AuthRoute() {
  // El login con Google/GitHub vuelve a `/` desde el backend y pierde `?next=`:
  // se guarda aquí y la app lo recoge al entrar (ver `hydrateFromApi` abajo).
  const next = safeNext(new URLSearchParams(window.location.search).get('next'));
  if (next !== '/') {
    try { sessionStorage.setItem(NEXT_KEY, next); } catch { /* modo privado */ }
  }
  // Con la sesión abierta no hay nada que hacer aquí: a la app, sin dejar
  // el formulario en el historial (2026-10-16).
  useRedirectIfSignedIn(next);
  return (
    <>
      <Screen>
        <PageEnter>
          <AuthScreen
            onAuthed={() => {
              try { sessionStorage.removeItem(NEXT_KEY); } catch { /* modo privado */ }
              // `replace`: con `assign`, «atrás» desde el panel volvía al formulario.
              window.location.replace(safeNext(new URLSearchParams(window.location.search).get('next')));
            }}
          />
        </PageEnter>
      </Screen>
      <Toast />
    </>
  );
}

function App() {
  // Standalone pages routed by URL path
  const path = normalizePath(window.location.pathname);
  // ADR-77: la app de App Store y Google Play no enseña la portada de marketing
  // (precios y pago de la web) ni el pago con Paddle; sin sesión va al login.
  const native = Capacitor.isNativePlatform();
  // Public marketing + auth sit above every hook: a visitor on /landing must
  // never enter the session machine, and Cloudflare's 308 to /landing/ used
  // to miss the exact-match and hydrate the register form instead.
  if (path === '/landing' && !native) return <Screen><LandingPage /></Screen>;

  // Pago con Paddle (H.29): página aparte con sus propias cabeceras
  // (public/_headers), porque el iframe de Paddle no carga bajo el COEP que el
  // resto de la app necesita para Pyodide. Pide sesión por su cuenta.
  if (path === '/checkout' && canSell()) return <Screen><CheckoutScreen /></Screen>;

  // Public status page: no auth, no store, reachable even if the backend
  // that the rest of the app depends on is the very thing that's down.
  if (path === '/status') return <Screen><PageEnter><StatusPage /></PageEnter></Screen>;

  // Marketing publico, sin sesion (reservado en la fase 0; docs/SESIONES.md).
  if (path === '/es/carrera') return <Screen><CareerPage lang="es" /></Screen>;
  if (path === '/en/career') return <Screen><CareerPage lang="en" /></Screen>;
  if (path === '/es/empresas') return <Screen><EnterprisePage lang="es" /></Screen>;
  if (path === '/en/enterprise') return <Screen><EnterprisePage lang="en" /></Screen>;
  if (path === '/blog') return <Screen><BlogPage /></Screen>;

  if (path === '/_ui' && UiKitScreen) return <Screen><UiKitScreen /></Screen>;

  if (path.startsWith('/r/')) {
    const code = path.slice(3);
    if (code) {
      try { localStorage.setItem('whetzy_ref', code); } catch { /* private mode */ }
      const lang = navigator.language?.startsWith('es') ? 'es' : 'en';
      i18n.changeLanguage(lang);
    }
    // `replace`: con `assign`, «atrás» volvía a /r/… y esta misma línea lo
    // mandaba otra vez a /register; quien llegaba por invitación no podía salir.
    window.location.replace('/register');
    return null;
  }

  if (path === '/auth' || path === '/login' || path === '/register') return <AuthRoute />;
  if (path === '/reset-password') {
    const token = new URLSearchParams(window.location.search).get('token') || '';
    return (
      <Screen>
        <PageEnter><ResetPasswordPage token={token} onSuccess={() => { window.location.replace('/login'); }} /></PageEnter>
      </Screen>
    );
  }
  if (path === '/verify-email') {
    const params = new URLSearchParams(window.location.search);
    const token = params.get('token') || '';
    return (
      <Screen>
        <PageEnter><VerifyEmailPage token={token} lang={params.get('lang')} /></PageEnter>
      </Screen>
    );
  }
  if (path in STANDALONE_DOC && !(native && path === '/landing')) return <StandalonePage path={path} />;
  // Both returns sit above every hook in this component, which is the only
  // arrangement React allows: an early return *between* hooks is what blanked
  // the screen for every signed-in user in 16.8.
  if (path.startsWith(CERTIFICATE_PATH)) {
    return <StandaloneCertificate code={path.slice(CERTIFICATE_PATH.length)} />;
  }
  if (path.startsWith('/verify/')) {
    return <StandaloneCertificate code={path.slice(8)} />;
  }
  if (path.startsWith(REPORT_PATH)) {
    return <StandaloneReport code={path.slice(REPORT_PATH.length)} />;
  }
  if (path.startsWith('/u/')) {
    return <Screen><PublicProfileScreen handle={path.slice(3)} /></Screen>;
  }

  const currentScreen = useAppStore((s) => s.currentScreen);
  const quizRun = useAppStore((s) => s.quizRun);
  const placementTrackId = useAppStore((s) => s.placementTrackId);
  const setScreen = useAppStore((s) => s.setScreen);
  const mockExamTrackId = useAppStore((s) => s.mockExamTrackId);
  const mockExamQuestionCount = useAppStore((s) => s.mockExamQuestionCount);
  const mockExamDurationMinutes = useAppStore((s) => s.mockExamDurationMinutes);
  const trackExamKind = useAppStore((s) => s.trackExamKind);
  const trackExamTargetId = useAppStore((s) => s.trackExamTargetId);
  const trackExamQuestionCount = useAppStore((s) => s.trackExamQuestionCount);
  const trackExamDurationMinutes = useAppStore((s) => s.trackExamDurationMinutes);
  const trackExamPassPct = useAppStore((s) => s.trackExamPassPct);
  const lessonSkillId = useAppStore((s) => s.lessonSkillId);
  const readinessTrackId = useAppStore((s) => s.readinessTrackId);
  const startQuiz = useAppStore((s) => s.startQuiz);
  const hydrateFromApi = useAppStore((s) => s.hydrateFromApi);
  const userLanguage = useAppStore((s) => s.user.language);
  const userId = useAppStore((s) => s.user.id);
  const signOut = useAppStore((s) => s.signOut);

  useEffect(() => {
    void i18n.changeLanguage(userLanguage);
    document.documentElement.lang = userLanguage;
  }, [userLanguage]);

  // Tracks the previous screen so the transition below knows which way to
  // slide. These two hooks must stay ABOVE the early returns for `unauthed` /
  // `checking` / `showOnboarding`: they used to sit next to the markup that
  // consumes them, which meant the authenticated render called two more hooks
  // than the unauthenticated one. React aborts that render with "Rendered more
  // hooks than during the previous render", so the whole tree blanked the
  // moment anyone signed in and the bottom nav never appeared.
  const prevScreenRef = useRef(currentScreen);
  useEffect(() => { prevScreenRef.current = currentScreen; }, [currentScreen]);

  // 47.2 (ADR-72 #3): el dial de efectos. Con 0 o 1, framer no anima nada
  // («always»); con más, sigue a «reducir movimiento» del sistema («user»).
  // El CSS lee el mismo dial en <html data-fx> (global.css). Arriba de los
  // `return` por sesión por la misma razón que los dos de encima
  // (app.hooksOrden.test.ts): debajo, la pantalla se quedaba en blanco al entrar.
  const fxLevel = useAppStore((s) => s.fxLevel);
  useEffect(() => { applyFxLevel(fxLevel); }, [fxLevel]);

  // En una pantalla inmersiva (examen, duelo, lección…) un swipe de sobra
  // saltaba a casa sin avisar — ni siquiera QuizScreen se salvaba: su propio
  // diálogo de «¿seguro que quieres salir?» (requestClose/confirmExit) solo
  // protegía el botón ✕; un gesto llegaba directo a setScreen('home') por
  // detrás (0.9). navigationTargetForSwipe devuelve null en esas pantallas —
  // el gesto simplemente no navega, igual que ya no se ve la barra inferior.
  useGestures({
    onSwipeRight: () => {
      const target = navigationTargetForSwipe('right', currentScreen);
      if (target) setScreen(target);
    },
    onSwipeLeft: () => {
      const target = navigationTargetForSwipe('left', currentScreen);
      if (target) setScreen(target);
    },
  });

  // Siempre se pregunta al servidor: la cookie `whetzy_logged_in` es
  // host-only del dominio que respondió al login, así que en producción
  // (whetzy.com contra api-production-9751.up.railway.app, dominios
  // distintos) nunca es visible aquí, haya o no sesión — decidir
  // 'unauthed' a partir de esa cookie mandaba a cualquier login real de
  // vuelta al landing (30.9). `/auth/me` es la única fuente fiable.
  const [authState, setAuthState] = useState<AuthState>('checking');
  const [showOnboarding, setShowOnboarding] = useState(false);
  const reintentos = useRef(0);

  useEffect(() => {
    if (authState !== 'checking') return;
    hydrateFromApi()
      .then(() => {
        let pending = '/';
        try {
          pending = safeNext(sessionStorage.getItem(NEXT_KEY));
          sessionStorage.removeItem(NEXT_KEY);
        } catch { /* modo privado */ }
        if (pending !== '/') {
          window.location.replace(pending);
          return;
        }
        const { id: userId, onboardingCompleted } = useAppStore.getState().user;
        setShowOnboarding(needsOnboarding(userId, onboardingCompleted));
        setAuthState('authed');
      })
      .catch((err: unknown) => {
        // Un 401 significa que el token ya no vale: ahí sí hay que salir. Un
        // fallo de red o un 5xx significa que el servidor no está, y tirar el
        // refresh token por eso obliga a volver a entrar por algo que se
        // arregla solo en treinta segundos.
        const transitorio = err instanceof ApiError && err.esTransitorio;
        if (transitorio && reintentos.current < 3) {
          reintentos.current += 1;
          setTimeout(() => setAuthState('checking'), 1500 * reintentos.current);
          setAuthState('retrying');
          return;
        }
        if (!transitorio) logout();
        setAuthState('unauthed');
      });
  }, [authState, hydrateFromApi]);

  // 0.13: lo anterior solo reacciona al 401 del chequeo inicial. Un 401
  // definitivo en cualquier otra llamada — Home recargando datos, una
  // respuesta de quiz, lo que sea, en cualquier pantalla — antes se quedaba
  // en el error genérico de ese componente, sin ninguna salida de vuelta al
  // login: el servidor ya había cerrado la sesión pero la app seguía
  // actuando como si siguiera abierta. api.ts avisa aquí con el mismo
  // `signOut()` que ya usa el botón de Perfil — el efecto de abajo recoge el
  // cambio de usuario y manda a la pantalla de login, sin duplicar esa
  // lógica.
  useEffect(() => {
    setOnSessionExpired(signOut);
    return () => setOnSessionExpired(null);
  }, [signOut]);

  // `signOut` (useAppStore) clears the stored tokens and resets the store, but
  // it has no way to reach this component's local `authState`, so without this
  // the app kept rendering the authenticated shell around a reset placeholder
  // user until the next reload. Watch the store's user instead: whenever it
  // resets to the anonymous default while we believe we are authed, fall back
  // to the auth screen. (Used to re-check the `whetzy_logged_in` cookie
  // instead, which is invisible cross-domain in production — 30.9 — so this
  // never actually fired there.)
  useEffect(() => {
    if (authState === 'authed' && userId === DEFAULT_USER_ID) {
      setShowOnboarding(false);
      setAuthState('unauthed');
    }
  }, [userId, authState]);

  // «Atrás» y recarga dentro de la app: cada pantalla principal tiene su URL
  // (lib/screenHistory.ts). Va aquí, encima de los returns, como el resto.
  // /admin is a standalone protected URL, not a SCREEN_PATHS entry; do not let
  // the in-app screen history replace it with '/' during auth hydration.
  useScreenHistory(authState === 'authed' && !showOnboarding && path !== '/admin');

  function finishOnboarding() {
    try {
      localStorage.setItem(`whetzy_onboarded_${userId}`, '1');
    } catch {
      // Modo privado o almacenamiento bloqueado: se sigue adelante. Volver a
      // ver el onboarding molesta; quedarse encallado en el, no se puede.
    }
    setShowOnboarding(false);
  }

  function handleAuthed() {
    setAuthState('checking');
  }

  if (authState === 'unauthed') {
    const oauthError = new URLSearchParams(window.location.search).get('oauth_error');
    // `/` is the public home. Login/register live at `/auth` so the marketing
    // page is what an anonymous visitor actually sees. OAuth error returns
    // still land on `/` with a query flag and must show the form.
    if (path === '/' && !oauthError && !native) {
      return <Screen><LandingPage /></Screen>;
    }
    return (
      <>
        <Screen><AuthScreen onAuthed={handleAuthed} /></Screen>
        <Toast />
      </>
    );
  }

  if (authState === 'checking' || authState === 'retrying') {
    return <BootSplash />;
  }

  if (path === '/admin') {
    // Admin deep links must pass the same server-hydrated session check as the app.
    // The AdminRoute then applies the client owner boundary; backend endpoints
    // independently continue to enforce owner + 2FA.
    return (
      <Screen>
        <Suspense fallback={<BootSplash />}>
          <AdminRoute />
        </Suspense>
      </Screen>
    );
  }

  if (showOnboarding) {
    return (
      <>
        <Screen><OnboardingScreen onDone={finishOnboarding} /></Screen>
        <Toast />
      </>
    );
  }

  const renderScreen = () => {
    switch (currentScreen) {
      case 'home': return <HomeScreen />;
      case 'quiz': return <QuizScreen key={quizRun} />;
      case 'tracks': return <TracksScreen />;
      case 'stats': return <StatsScreen />;
      case 'league': return <LeagueScreen />;
      case 'profile': return <ProfileScreen />;
      case 'placement':
        // El motor CAT es por ruta: sin `track_id` no hay pool que elegir.
        if (!placementTrackId) return <HomeScreen />;
        return <PlacementScreen trackId={placementTrackId} />;
      case 'duels': return <DuelScreen />;
      case 'mockexam':
        if (!mockExamTrackId) return null;
        return <MockExamScreen trackId={mockExamTrackId} questionCount={mockExamQuestionCount} durationMinutes={mockExamDurationMinutes} onExit={() => setScreen('tracks')} />;
      case 'trackexam':
        // Without a target there is nothing to sit; bouncing to the catalogue
        // beats rendering an exam screen that can only fail on start.
        return trackExamTargetId ? (
          <TrackExamScreen
            kind={trackExamKind}
            targetId={trackExamTargetId}
            questionCount={trackExamQuestionCount}
            durationMinutes={trackExamDurationMinutes}
            passPct={trackExamPassPct}
            onExit={() => setScreen('tracks')}
          />
        ) : (
          <TracksScreen />
        );
      case 'lesson':
        return (
          <LessonScreen
            skillId={lessonSkillId ?? ''}
            onExit={() => setScreen('tracks')}
            onStartQuiz={() => {
              startQuiz('study', 10, { skillId: lessonSkillId ?? undefined });
              setScreen('quiz');
            }}
          />
        );
      case 'readiness':
        return readinessTrackId ? (
          <ReadinessScreen trackId={readinessTrackId} onExit={() => setScreen('tracks')} />
        ) : (
          <TracksScreen />
        );
      case 'admin': return <AdminRoute />;
      case 'instructor': return <InstructorScreen />;
      case 'marketplace': return <MarketplaceScreen />;
      case 'wallet': return <WalletScreen />;
      case 'playground': return <PlaygroundScreen />;
      case 'projects': return <ProjectScreen />;
      case 'practice': return <PracticeScreen />;
      default: return <HomeScreen />;
    }
  };

  const dir = screenOrder(currentScreen) >= screenOrder(prevScreenRef.current) ? 1 : -1;

  return (
    // `reducedMotion="user"` es lo unico que hace que framer-motion respete
    // prefers-reduced-motion. El bloque de global.css solo apaga animaciones y
    // transiciones CSS; framer escribe transforms en linea desde JS, asi que
    // sin esto los `repeat: Infinity` de lib/motion.ts (pulso del nodo actual)
    // siguen moviendose para quien pidio que no.
    <MotionConfig reducedMotion={fxLevel <= 1 ? 'always' : 'user'}>
      <TopBar />
      <main className="app-content" data-bottom-nav={IMMERSIVE_SCREENS.has(currentScreen) ? undefined : ''}>
        {/* 45.3: dentro de <main>, que ya deja sitio a la TopBar fija; fuera de
            él quedaba debajo de la barra y no se podía pulsar. */}
        <VerifyEmailBanner />
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={currentScreen}
            initial={{ opacity: 0, x: dir * 24, scale: 0.985 }}
            animate={{ opacity: 1, x: 0, scale: 1 }}
            exit={{ opacity: 0, x: dir * -16, scale: 0.99 }}
            transition={{ duration: 0.2, ease: [0.4, 0, 0.2, 1] }}
            style={{ height: '100%' }}
          >
            <Screen>{renderScreen()}</Screen>
          </motion.div>
        </AnimatePresence>
      </main>
      {!IMMERSIVE_SCREENS.has(currentScreen) && <BottomNav />}
      <Toast />
      <OfflineIndicator />
      <FxCanvas />
    </MotionConfig>
  );
}

const SCREEN_ORDER: Record<string, number> = {
  home: 0, tracks: 1, stats: 2, league: 3, profile: 4, marketplace: 14,
  quiz: 5, placement: 6, duels: 7, mockexam: 8, lesson: 9, trackexam: 10, readiness: 11, admin: 12, instructor: 13, playground: 15, projects: 16, practice: 1.5,
};
function screenOrder(s: string) { return SCREEN_ORDER[s] ?? 0; }

/** Suspense boundary for a lazily loaded screen. */
function Screen({ children }: { children: React.ReactNode }) {
  return <Suspense fallback={<BootSplash />}>{children}</Suspense>;
}

function BootSplash() {
  return (
    <div data-boot-splash style={{
      minHeight: '100dvh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      flexDirection: 'column',
      gap: 16,
      background: 'var(--le-bg)',
    }}>
      <div style={{
        width: 64, height: 64, borderRadius: 20,
        background: 'var(--le-icon-bg)', border: '1px solid var(--le-border)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        animation: 'pulse 1.2s ease-in-out infinite',
      }}><BrandMark height={34} /></div>
      <span style={{ color: 'var(--le-text-muted)', fontWeight: 700, fontSize: 'var(--le-fs-sm)' }}>Whetzy</span>
    </div>
  );
}

export default App;




