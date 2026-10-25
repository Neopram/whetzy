/**
 * 47.6 (ADR-72): la liga en el lenguaje «estilo Duo».
 * - Una línea marca dónde acaba la zona de ascenso y otra dónde empieza la de
 *   descenso; el servidor las pone a 0 por debajo de 10 miembros
 *   (MIN_LEAGUE_SIZE_FOR_ZONES) y entonces no hay líneas.
 * - La fila propia se distingue (aria-current).
 * - Si la semana pasada subió de liga (`last_week_movement`), un aviso y el
 *   momento `league_move` suenan una vez por semana; si bajó, solo texto.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { LeagueScreen } from '../pages/LeagueScreen';
import { useAppStore } from '../stores/useAppStore';
import * as fx from '../lib/feedbackFx';
import { league as leagueApi } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, league: { current: vi.fn(), setParticipation: vi.fn() } };
});
const current = leagueApi.current as unknown as ReturnType<typeof vi.fn>;

function data(over: Record<string, unknown> = {}, members = 12) {
  return {
    league: { id: 'l1', name: 'Plata', tier: 'silver', min_xp: 0 },
    week_start: '2026-10-19',
    standings: Array.from({ length: members }, (_, i) => ({
      rank: i + 1, user_id: `u${i + 1}`, username: `user${i + 1}`, display_name: `Persona ${i + 1}`,
      avatar_emoji: '🦊', xp_earned: 500 - i * 10, is_current_user: i === 6,
    })),
    promotion_zone: 5, demotion_zone: 3, total_members: members, participating: true,
    last_week_movement: null,
    ...over,
  };
}

beforeEach(async () => {
  localStorage.clear();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, id: 'me' } }));
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

describe('Liga — zonas y movimiento (47.6)', () => {
  it('una línea tras el último que asciende y otra antes del primero que desciende', async () => {
    current.mockResolvedValue(data());
    render(<LeagueScreen />);
    const up = await screen.findByTestId('zone-line-up');
    const down = screen.getByTestId('zone-line-down');
    expect(up).toHaveTextContent('Zona de ascenso');
    expect(down).toHaveTextContent('Zona de descenso');
    // La de ascenso va justo antes de la fila 6; la de descenso, antes de la 10.
    expect(up.nextElementSibling).toHaveTextContent('Persona 6');
    expect(down.nextElementSibling).toHaveTextContent('Persona 10');
  });

  it('sin zonas (liga de menos de 10) no hay líneas', async () => {
    current.mockResolvedValue(data({ promotion_zone: 0, demotion_zone: 0 }, 6));
    render(<LeagueScreen />);
    await screen.findByText(/Persona 6/);
    expect(screen.queryByTestId('zone-line-up')).toBeNull();
    expect(screen.queryByTestId('zone-line-down')).toBeNull();
  });

  it('la fila propia se distingue', async () => {
    current.mockResolvedValue(data());
    render(<LeagueScreen />);
    const mine = (await screen.findByText(/Persona 7/)).closest('[aria-current]');
    expect(mine).toHaveAttribute('aria-current', 'true');
  });

  it('subió la semana pasada: aviso y league_move una sola vez por semana', async () => {
    const emit = vi.spyOn(fx, 'emit');
    current.mockResolvedValue(data({ last_week_movement: 'promoted' }));
    render(<LeagueScreen />);
    expect(await screen.findByTestId('league-moved')).toHaveTextContent(i18n.t('producto:leagueMove.up'));
    await waitFor(() => expect(emit).toHaveBeenCalledWith({ type: 'league_move' }));
    cleanup();
    render(<LeagueScreen />);
    await screen.findByTestId('league-moved');
    expect(emit.mock.calls.filter(([e]) => e.type === 'league_move')).toHaveLength(1);
  });

  it('bajó: solo el aviso, sin sonido', async () => {
    const emit = vi.spyOn(fx, 'emit');
    current.mockResolvedValue(data({ last_week_movement: 'demoted' }));
    render(<LeagueScreen />);
    expect(await screen.findByTestId('league-moved')).toHaveTextContent(i18n.t('producto:leagueMove.down'));
    expect(emit.mock.calls.some(([e]) => e.type === 'league_move')).toBe(false);
  });

  it('se quedó o es su primera semana: ningún aviso', async () => {
    current.mockResolvedValue(data({ last_week_movement: 'stayed' }));
    render(<LeagueScreen />);
    await screen.findByText(/Persona 7/);
    expect(screen.queryByTestId('league-moved')).toBeNull();
  });
});
