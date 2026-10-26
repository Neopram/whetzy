/**
 * App Store 1.2 en la liga: cada alumno que se ve (podio y filas) se puede
 * reportar o bloquear, salvo uno mismo. Al bloquear desaparece de la liga sin
 * esperar a la próxima carga (el servidor ya no lo manda).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { LeagueScreen } from '../pages/LeagueScreen';
import { useAppStore } from '../stores/useAppStore';
import { league as leagueApi, moderation } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    league: { current: vi.fn(), setParticipation: vi.fn() },
    moderation: { report: vi.fn(), block: vi.fn(), unblock: vi.fn(), blocked: vi.fn() },
  };
});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

const standings = Array.from({ length: 8 }, (_, i) => ({
  rank: i + 1, user_id: `u${i + 1}`, username: `user${i + 1}`, display_name: `Persona ${i + 1}`,
  avatar_emoji: '🦊', xp_earned: 500 - i * 10, is_current_user: i === 6,
}));

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, id: 'me' } }));
  m(leagueApi.current).mockResolvedValue({
    league: { id: 'l1', name: 'Plata', tier: 'silver', min_xp: 0 }, week_start: '2026-10-19', standings,
    promotion_zone: 0, demotion_zone: 0, total_members: 8, participating: true, last_week_movement: null,
  });
});
afterEach(cleanup);

describe('Liga — reportar o bloquear (App Store 1.2)', () => {
  it('cada otro alumno, del podio y de las filas, tiene su botón; uno mismo no', async () => {
    render(<LeagueScreen />);
    await screen.findByText('Persona 8');
    for (const n of [1, 2, 3, 4, 8]) {
      expect(screen.getByRole('button', { name: `Reportar o bloquear a Persona ${n}` })).toBeInTheDocument();
    }
    expect(screen.queryByRole('button', { name: 'Reportar o bloquear a Persona 7' })).toBeNull();
  });

  it('bloquear quita al alumno de la liga y reporta desde la liga', async () => {
    m(moderation.block).mockResolvedValue({ user_id: 'u5' });
    m(moderation.report).mockResolvedValue({ id: 'r1' });
    render(<LeagueScreen />);
    fireEvent.click(await screen.findByRole('button', { name: 'Reportar o bloquear a Persona 5' }));

    fireEvent.click(screen.getByRole('button', { name: 'Enviar reporte' }));
    await screen.findByRole('status');
    expect(moderation.report).toHaveBeenCalledWith('u5', 'inappropriate_name', 'league');

    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Reportar o bloquear a Persona 5' }));
    fireEvent.click(screen.getByRole('button', { name: 'Bloquear a Persona 5' }));
    expect(moderation.block).toHaveBeenCalledWith('u5');
    await waitFor(() => expect(screen.queryByText('Persona 5')).toBeNull());
  });
});
