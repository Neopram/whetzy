/**
 * App Store 1.2 en el perfil: bloquear se deshace desde aquí (la hoja lo
 * promete), y el contacto se ve dentro de la app («Published contact
 * information so users can easily reach you»): antes solo estaba en los textos
 * legales y en mensajes de error.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { BlockedUsers } from '../components/profile/BlockedUsers';
import { HelpContact } from '../components/profile/HelpContact';
import { moderation } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, moderation: { report: vi.fn(), block: vi.fn(), unblock: vi.fn(), blocked: vi.fn() } };
});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
});
afterEach(cleanup);

describe('Usuarios bloqueados', () => {
  it('lista a los bloqueados y desbloquear los quita de la lista', async () => {
    m(moderation.blocked).mockResolvedValue([
      { user_id: 'u1', username: 'beto', display_name: 'Beto', blocked_at: '2026-10-26T10:00:00Z' },
      { user_id: 'u2', username: 'caro', display_name: 'Caro', blocked_at: '2026-10-25T10:00:00Z' },
    ]);
    m(moderation.unblock).mockResolvedValue(undefined);
    render(<BlockedUsers />);
    expect(await screen.findByText('Beto')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Desbloquear a Beto' }));
    expect(moderation.unblock).toHaveBeenCalledWith('u1');
    await waitFor(() => expect(screen.queryByText('Beto')).toBeNull());
    expect(screen.getByText('Caro')).toBeInTheDocument();
  });

  it('sin bloqueados lo dice', async () => {
    m(moderation.blocked).mockResolvedValue([]);
    render(<BlockedUsers />);
    expect(await screen.findByText('No has bloqueado a nadie.')).toBeInTheDocument();
  });

  it('si la lista no carga, lo dice', async () => {
    m(moderation.blocked).mockRejectedValue(new Error('HTTP 500'));
    render(<BlockedUsers />);
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo cargar la lista.');
  });
});

describe('Ayuda y contacto', () => {
  it('el correo de soporte se ve y es un enlace', () => {
    render(<HelpContact />);
    expect(screen.getByRole('heading', { name: 'Ayuda y contacto' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'support@whetzy.com' })).toHaveAttribute('href', 'mailto:support@whetzy.com');
  });
});
