/**
 * 53.3 (ADR-82 #2, patrón B): «primero el método, luego el detalle».
 * - Sin proveedores (app nativa, CI, /providers caído) el formulario sale directo,
 *   como siempre: de eso dependen la app nativa (ADR-77) y las e2e (helpers.ts).
 * - Con proveedores, la primera vista son solo botones de la misma forma: Apple
 *   (ADR-13, primero), Google, GitHub y «Continuar con correo»; ningún campo.
 * - El correo abre su vista con «← Otras opciones», que vuelve sin perder lo escrito.
 * - Las pestañas no reinician la vista; un ?oauth_error se ve en la de métodos.
 * - Si la persona ya entró en el formulario mientras cargaban los proveedores, no
 *   se le quita de debajo.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { AuthScreen } from '../pages/AuthScreen';
import { auth } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, auth: { ...actual.auth, oauthProviders: vi.fn(), startOAuth: vi.fn() } };
});

const providers = auth.oauthProviders as unknown as ReturnType<typeof vi.fn>;

beforeEach(async () => {
  vi.clearAllMocks();
  window.history.replaceState(null, '', '/auth');
  await i18n.changeLanguage('es');
});
afterEach(cleanup);

const correo = () => screen.queryByLabelText('Correo electrónico');

describe('53.3: patrón B en Acceso', () => {
  it('sin proveedores, el formulario sale directo y no hay «Otras opciones»', async () => {
    providers.mockResolvedValue({ providers: [] });
    render(<AuthScreen onAuthed={vi.fn()} />);
    await act(async () => {});
    expect(correo()).not.toBeNull();
    expect(screen.queryByRole('button', { name: /Otras opciones/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Continuar con correo' })).toBeNull();
  });

  it('si /providers falla, también formulario directo', async () => {
    providers.mockRejectedValue(new Error('caído'));
    render(<AuthScreen onAuthed={vi.fn()} />);
    await act(async () => {});
    expect(correo()).not.toBeNull();
  });

  it('con proveedores, solo botones en orden: Apple, Google, GitHub y correo; ningún campo', async () => {
    providers.mockResolvedValue({ providers: ['github', 'google', 'apple'] });
    render(<AuthScreen onAuthed={vi.fn()} />);
    await screen.findByRole('button', { name: 'Continuar con correo' });
    expect(correo()).toBeNull();
    const nombres = ['Continuar con Apple', 'Continuar con Google', 'Continuar con GitHub', 'Continuar con correo'];
    const botones = nombres.map((name) => screen.getByRole('button', { name }));
    for (let i = 1; i < botones.length; i++) {
      expect(botones[i - 1].compareDocumentPosition(botones[i]) & Node.DOCUMENT_POSITION_FOLLOWING, nombres[i]).toBeTruthy();
    }
  });

  it('correo → campos; «Otras opciones» → botones, sin perder lo escrito', async () => {
    providers.mockResolvedValue({ providers: ['google'] });
    render(<AuthScreen onAuthed={vi.fn()} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Continuar con correo' }));
    fireEvent.change(correo()!, { target: { value: 'ana@example.com' } });
    fireEvent.click(screen.getByRole('button', { name: /Otras opciones/ }));
    expect(correo()).toBeNull();
    expect(screen.getByRole('button', { name: 'Continuar con Google' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Continuar con correo' }));
    expect((correo() as HTMLInputElement).value).toBe('ana@example.com');
  });

  it('cambiar de pestaña no reinicia la vista del correo', async () => {
    providers.mockResolvedValue({ providers: ['google'] });
    render(<AuthScreen onAuthed={vi.fn()} />);
    fireEvent.click(await screen.findByRole('button', { name: 'Continuar con correo' }));
    fireEvent.click(screen.getByRole('button', { name: 'Iniciar sesión' }));
    expect(correo()).not.toBeNull();
    expect(screen.getByRole('button', { name: '¿Olvidaste tu contraseña?' })).toBeInTheDocument();
  });

  it('un ?oauth_error se ve en la vista de métodos', async () => {
    window.history.replaceState(null, '', '/auth?oauth_error=cancelled');
    providers.mockResolvedValue({ providers: ['google'] });
    render(<AuthScreen onAuthed={vi.fn()} />);
    await screen.findByRole('button', { name: 'Continuar con correo' });
    expect(correo()).toBeNull();
    expect(screen.getByText(/⚠️/)).toBeInTheDocument();
  });

  it('si ya entró en el formulario mientras cargaban los proveedores, se queda en él', async () => {
    let resolver: (v: { providers: string[] }) => void = () => {};
    providers.mockReturnValue(new Promise((r) => { resolver = r; }));
    render(<AuthScreen onAuthed={vi.fn()} />);
    fireEvent.focus(correo()!);
    await act(async () => { resolver({ providers: ['google'] }); });
    expect(correo()).not.toBeNull();
    expect(screen.getByRole('button', { name: /Otras opciones/ })).toBeInTheDocument();
  });
});
