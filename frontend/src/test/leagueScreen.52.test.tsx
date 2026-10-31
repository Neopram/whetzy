/**
 * 52.3.7 (ADR-82): la Liga en la dirección 52.0. El podio es la única pieza de
 * foco, va como lista ordenada (Podium) y conserva el «⋯» de cada alumno que no
 * es uno mismo. En las filas, el «⋯» ocupa una columna fija: la fila propia
 * lleva el hueco, así las cifras de XP quedan en la misma vertical.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { LeagueScreen } from '../pages/LeagueScreen';
import { useAppStore } from '../stores/useAppStore';
import { league as leagueApi } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, league: { current: vi.fn(), setParticipation: vi.fn() } };
});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

function standings(me: number) {
  return Array.from({ length: 6 }, (_, i) => ({
    rank: i + 1, user_id: `u${i + 1}`, username: `user${i + 1}`, display_name: `Persona ${i + 1}`,
    avatar_emoji: '🦊', xp_earned: 900 - i * 10, is_current_user: i + 1 === me,
  }));
}

function serve(me: number) {
  m(leagueApi.current).mockResolvedValue({
    league: { id: 'l1', name: 'Plata', tier: 'silver', min_xp: 0 }, week_start: '2026-10-19',
    standings: standings(me), promotion_zone: 0, demotion_zone: 0, total_members: 6,
    participating: true, last_week_movement: null,
  });
}

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, id: 'me' } }));
});
afterEach(cleanup);

describe('52.3.7: Liga', () => {
  // 53.18 (lenguaje neón): una sola pieza de foco: el podio si estás en él; si no, tu fila.
  it('una sola pieza de foco (tu fila, fuera del podio) y el podio se lee en orden 1.º, 2.º, 3.º', async () => {
    serve(5);
    const { container } = render(<LeagueScreen />);
    const podium = await screen.findByRole('list', { name: 'Podio de la semana' });
    expect(container.querySelectorAll('[data-focus]')).toHaveLength(1);
    expect(container.querySelector('[data-focus]')).not.toContainElement(podium);
    expect(container.querySelector('[data-focus]')).toHaveAttribute('aria-current', 'true');
    const items = within(podium).getAllByRole('listitem');
    expect(items.map((li) => li.dataset.rank)).toEqual(['1', '2', '3']);
    expect(items[0]).toHaveTextContent('Persona');
    expect(items[0]).toHaveTextContent('900 XP');
  });

  it('en el podio, «⋯» para los demás; en tu escalón, un hueco de la misma altura', async () => {
    serve(2);
    render(<LeagueScreen />);
    const podium = await screen.findByRole('list', { name: 'Podio de la semana' });
    const [first, mine, third] = within(podium).getAllByRole('listitem');
    expect(within(first).getByRole('button', { name: 'Reportar o bloquear a Persona 1' })).toBeInTheDocument();
    expect(within(third).getByRole('button', { name: 'Reportar o bloquear a Persona 3' })).toBeInTheDocument();
    expect(within(mine).queryByRole('button')).toBeNull();
    expect(mine.querySelector('[class*="actionGap"]')).not.toBeNull();
  });

  it('en las filas, la tuya lleva el hueco del «⋯» y la XP va antes de esa columna', async () => {
    serve(5);
    render(<LeagueScreen />);
    await screen.findByText('Persona 6');
    const rows = screen.getByTestId('league-rows');
    const mine = rows.querySelector('[aria-current="true"]')!;
    expect(mine).toHaveTextContent('Persona 5');
    expect(within(mine as HTMLElement).queryByRole('button')).toBeNull();
    expect(mine.lastElementChild?.className).toMatch(/modGap/);
    const other = screen.getByRole('button', { name: 'Reportar o bloquear a Persona 6' });
    expect(other.previousElementSibling?.textContent).toBe('850 XP');
  });
});
