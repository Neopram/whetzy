/**
 * ADR-77 (2026-10-26): Paddle vende solo en la web. En la app de App Store y
 * Google Play (Capacitor) la guía 3.1.1 de Apple y la política de pagos de Play
 * exigen el pago de la tienda: mientras no exista la vía de RevenueCat (ADR-74),
 * la app no vende nada y no enlaza al pago de la web. Y la primera versión de las
 * apps entra solo con email: sin login de terceros no hace falta Sign in with
 * Apple (4.8) y no choca con el bloqueo de Google en los WebView.
 *
 * Todo lo que vende pasa por `lib/billing`; la guarda de abajo impide que una
 * pantalla vuelva a llamar a `checkoutHref` por su cuenta.
 */
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { billingRail, canSell, purchaseHref } from '../lib/billing';
import { ProfileScreen } from '../pages/ProfileScreen';
import { MockExamScreen } from '../pages/MockExamScreen';
import { AuthScreen } from '../pages/AuthScreen';
import { WhyButton } from '../components/quiz/WhyButton';
import { useAppStore } from '../stores/useAppStore';
import { auth, billing, exams } from '../services/api';

const cap = vi.hoisted(() => ({ native: false }));
vi.mock('@capacitor/core', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@capacitor/core')>();
  return {
    ...actual,
    Capacitor: { ...actual.Capacitor, isNativePlatform: () => cap.native, getPlatform: () => (cap.native ? 'android' : 'web') },
  };
});

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    gamification: { ...actual.gamification, badges: vi.fn().mockResolvedValue([]) },
    billing: { ...actual.billing, subscription: vi.fn(), cancelPaddle: vi.fn(), paddleConfig: vi.fn() },
    exams: { ...actual.exams, certificationAccess: vi.fn() },
    auth: { ...actual.auth, oauthProviders: vi.fn(), startOAuth: vi.fn() },
  };
});

const fn = (f: unknown) => f as ReturnType<typeof vi.fn>;

beforeEach(async () => {
  cap.native = false;
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  fn(billing.paddleConfig).mockResolvedValue({
    enabled: true, environment: 'production', client_token: 'live_x',
    prices: { plus: 'pri_plus', pro: 'pri_pro', certification: 'pri_cert', plus_annual: null, pro_annual: null },
  });
  fn(billing.subscription).mockResolvedValue(null);
  fn(exams.certificationAccess).mockResolvedValue({
    track_id: 'track08', price_usd: 39.99, paywall_enabled: true, purchased: false, available: true, can_start: false,
  });
  fn(auth.oauthProviders).mockResolvedValue({ providers: ['apple', 'google'] });
  useAppStore.getState().updateUser({ isPremium: false });
});
afterEach(cleanup);

describe('lib/billing', () => {
  it('en la web vende Paddle por /checkout', () => {
    expect(billingRail()).toBe('web');
    expect(canSell()).toBe(true);
    expect(purchaseHref('plus')).toBe('/checkout?plan=plus');
    expect(purchaseHref('certification', 'track08')).toBe('/checkout?plan=certification&track=track08');
  });

  it('en la app nativa es la tienda, y hasta RevenueCat no vende nada', () => {
    cap.native = true;
    expect(billingRail()).toBe('store');
    expect(canSell()).toBe(false);
    expect(purchaseHref('plus')).toBeNull();
  });
});

describe('App nativa: ni Paddle ni enlaces al pago de la web', () => {
  it('Perfil no ofrece Pro ni Pro Max', async () => {
    cap.native = true;
    const { container } = render(<ProfileScreen />);
    await screen.findByText(i18n.t('profile.streak'));
    expect(container.querySelector('a[href^="/checkout"]')).toBeNull();
    expect(screen.queryByText('Whetzy Pro')).toBeNull();
  });

  it('el Simulacro no vende la certificación ni dice su precio', async () => {
    cap.native = true;
    render(<MockExamScreen trackId="track08" questionCount={65} durationMinutes={90} />);
    const section = await screen.findByTestId('certifying');
    expect(within(section).queryByRole('link')).toBeNull();
    expect(within(section).queryByText(/39,99/)).toBeNull();
    expect(within(section).getByRole('button', { name: /PRESENTAR EXAMEN CERTIFICADOR/ })).toBeDisabled();
  });

  it('el tutor explica que es de Pro, sin botón para comprarlo', () => {
    cap.native = true;
    render(<WhyButton questionId="q1" isPremium={false} />);
    fireEvent.click(screen.getByRole('button', { name: /Por qué/ }));
    expect(screen.getByText(i18n.t('quiz.why.upsellTitle'))).toBeTruthy();
    expect(screen.queryByRole('button', { name: i18n.t('quiz.why.upsellCta') })).toBeNull();
  });

  it('el login es solo con email: sin Apple ni Google aunque el servidor los ofrezca', async () => {
    cap.native = true;
    render(<AuthScreen onAuthed={vi.fn()} />);
    // Lo que el servidor ofrezca llega en una promesa: se deja resolver antes de mirar.
    await act(async () => {});
    await act(async () => {});
    expect(screen.queryByRole('button', { name: 'Continuar con Apple' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Continuar con Google' })).toBeNull();
  });
});

describe('En la web nada cambia', () => {
  it('Perfil sigue llevando a /checkout', () => {
    render(<ProfileScreen />);
    expect(screen.getByRole('link', { name: /^Pro · 14,99/ })).toHaveAttribute('href', '/checkout?plan=plus');
  });

  it('el login sigue ofreciendo Apple y Google', async () => {
    render(<AuthScreen onAuthed={vi.fn()} />);
    expect(await screen.findByRole('button', { name: 'Continuar con Apple' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Continuar con Google' })).toBeTruthy();
  });

  it('el tutor sigue ofreciendo mejorar a Pro', () => {
    const onUpgrade = vi.fn();
    render(<WhyButton questionId="q1" isPremium={false} onUpgrade={onUpgrade} />);
    fireEvent.click(screen.getByRole('button', { name: /Por qué/ }));
    fireEvent.click(screen.getByRole('button', { name: i18n.t('quiz.why.upsellCta') }));
    expect(onUpgrade).toHaveBeenCalled();
  });
});

/** Solo estas pueden armar un enlace a `/checkout`: la vía web de `lib/billing`,
 *  la propia página de pago y la landing (que en la app nativa no se enseña). */
const ALLOWED = new Set(['lib/billing/index.ts', 'lib/paddle.ts', 'pages/CheckoutScreen.tsx', 'pages/LandingScreen.tsx']);

function sources(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) return name === 'test' ? [] : sources(p);
    return /\.(ts|tsx)$/.test(name) ? [p] : [];
  });
}

describe('Guarda: nadie vende con Paddle por fuera de lib/billing', () => {
  it('checkoutHref y los enlaces a /checkout solo en los ficheros permitidos', () => {
    const root = join(__dirname, '..');
    const offenders = sources(root)
      .map((p) => relative(root, p).split('\\').join('/'))
      .filter((rel) => !ALLOWED.has(rel))
      .filter((rel) => {
        const src = readFileSync(join(root, rel), 'utf8');
        return /checkoutHref\s*\(/.test(src) || /href=["'{`]\s*['"`]?\/checkout/.test(src);
      });
    expect(offenders).toEqual([]);
  });
});
