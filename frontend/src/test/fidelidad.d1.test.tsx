/**
 * 53.18 (ADR-88 #4): el primer contacto, idéntico a la lámina derivada D1 que aprobó el dueño
 * (`docs/design/neon/derivadas/d1-primer-contacto.png`). Fija lo que la lámina decide y nadie
 * más vigila: el rótulo y la pieza 3D de cada vista, las pestañas en píldora y el botón de
 * Google en su versión clara.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { AuthScreen } from '../pages/AuthScreen';
import { ForgotPasswordPage } from '../pages/ForgotPasswordPage';
import { ResetPasswordPage } from '../pages/ResetPasswordPage';
import { auth } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, auth: { ...actual.auth, oauthProviders: vi.fn(), requestPasswordReset: vi.fn() } };
});

const providers = auth.oauthProviders as unknown as ReturnType<typeof vi.fn>;
const forgot = auth.requestPasswordReset as unknown as ReturnType<typeof vi.fn>;
const pieza = (c: HTMLElement) => [...c.querySelectorAll('img')].map((i) => i.getAttribute('src')).filter((s) => s?.startsWith('/arte/piezas/'));
const css = (f: string) => readFileSync(join(process.cwd(), 'src', f), 'utf8');

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  providers.mockResolvedValue({ providers: ['google'] });
  forgot.mockResolvedValue({ message: 'ok' });
});
afterEach(cleanup);

describe('53.18: lámina D1 · Primer contacto', () => {
  it('acceso: rótulo «Bienvenida», la tagline como título y la nube con cubos y escudo', async () => {
    const { container } = render(<AuthScreen onAuthed={() => {}} />);
    await screen.findByRole('button', { name: i18n.t('auth.continueWithEmail') });
    expect(screen.getByText(i18n.t('auth.eyebrow'))).toBeInTheDocument();
    expect(screen.getByText(i18n.t('auth.tagline'))).toBeInTheDocument();
    expect(pieza(container)).toEqual(['/arte/piezas/nube_cubos_escudo.webp']);
  });

  it('subvista de correo: «Otras opciones» arriba, antes de las pestañas, y sin la tarjeta', async () => {
    const { container } = render(<AuthScreen onAuthed={() => {}} />);
    fireEvent.click(await screen.findByRole('button', { name: i18n.t('auth.continueWithEmail') }));
    const otras = screen.getByRole('button', { name: i18n.t('auth.otherOptions') });
    const pestana = screen.getByRole('button', { name: i18n.t('auth.register') });
    expect(otras.compareDocumentPosition(pestana) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(pieza(container)).toEqual([]);
  });

  it('olvidé: tarjeta con el candado; enviado: la nube con el libro', async () => {
    const { container } = render(<ForgotPasswordPage onBack={() => {}} />);
    expect(screen.getByText(i18n.t('forgotPassword.eyebrow'))).toBeInTheDocument();
    expect(pieza(container)).toEqual(['/arte/piezas/candado_medalla.webp']);
    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'ana@correo.com' } });
    fireEvent.submit(screen.getByRole('textbox').closest('form')!);
    expect(await screen.findByText(i18n.t('forgotPassword.sentEyebrow'))).toBeInTheDocument();
    expect(pieza(container)).toEqual(['/arte/piezas/nube_libro.webp']);
  });

  it('contraseña nueva: tarjeta «Seguridad» con el escudo', () => {
    const { container } = render(<ResetPasswordPage token="t" />);
    expect(screen.getByText(i18n.t('resetPassword.eyebrow'))).toBeInTheDocument();
    expect(pieza(container)).toEqual(['/arte/piezas/escudo_medalla.webp']);
  });

  it('pestañas en píldora y Google en su versión clara en los dos temas', () => {
    const a = css('pages/AuthScreen.module.css');
    const tabs = a.slice(a.indexOf('.tabs {'), a.indexOf('}', a.indexOf('.tabs {')));
    expect(tabs).toContain('border-radius: var(--le-radius-full);');
    const tokens = css('styles/design-tokens.css');
    expect(tokens.match(/--le-oauth-google-bg: #FFFFFF;/g)).toHaveLength(2);
  });
});
