/**
 * App Store 1.2 en los duelos: cada duelo de la lista permite reportar o
 * bloquear al rival, y bloquearlo lo quita de la lista. Un reto rechazado por
 * un bloqueo (o por la baja de ligas del rival) se explica en el idioma del
 * alumno, sin decir cuál de los dos fue; antes salía el texto del servidor en
 * inglés, «This challenge isn't allowed».
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { DuelScreen } from '../pages/DuelScreen';
import { Toast } from '../components/common/Toast';
import { useAppStore } from '../stores/useAppStore';
import { ApiError, duels, moderation, progress } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    progress: { ...actual.progress, skills: vi.fn() },
    duels: { ...actual.duels, my: vi.fn(), challenge: vi.fn(), join: vi.fn() },
    moderation: { report: vi.fn(), block: vi.fn(), unblock: vi.fn(), blocked: vi.fn() },
  };
});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

const duel = (id: string, opp: string) => ({
  duel_id: id, status: 'completed', skill_id: 'sk010102', opponent_username: opp, opponent_id: `id-${opp}`,
  opponent_avatar: '🦊', your_correct: 3, opponent_correct: 2, winner_id: 'me', is_your_turn: false, created_at: '2026-10-26',
});

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, id: 'me', language: 'es' } }));
  m(progress.skills).mockResolvedValue([]);
  m(duels.my).mockResolvedValue([duel('d1', 'rival'), duel('d2', 'otro')]);
});
afterEach(cleanup);

describe('Duelos — reportar o bloquear (App Store 1.2)', () => {
  it('cada duelo tiene su botón y bloquear quita al rival de la lista', async () => {
    m(moderation.block).mockResolvedValue({ user_id: 'id-rival' });
    render(<DuelScreen />);
    fireEvent.click(await screen.findByRole('button', { name: 'Reportar o bloquear a rival' }));
    expect(screen.getByRole('button', { name: 'Reportar o bloquear a otro' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Bloquear a rival' }));
    expect(moderation.block).toHaveBeenCalledWith('id-rival');
    await waitFor(() => expect(screen.queryByText('rival', { selector: 'span' })).toBeNull());
    expect(screen.getByText('otro', { selector: 'span' })).toBeInTheDocument();
  });

  it('el reporte sale con contexto «duel»', async () => {
    m(moderation.report).mockResolvedValue({ id: 'r1' });
    render(<DuelScreen />);
    fireEvent.click(await screen.findByRole('button', { name: 'Reportar o bloquear a otro' }));
    fireEvent.click(screen.getByRole('radio', { name: 'Spam' }));
    fireEvent.click(screen.getByRole('button', { name: 'Enviar reporte' }));
    await screen.findByText('Gracias: lo revisaremos.');
    expect(moderation.report).toHaveBeenCalledWith('id-otro', 'spam', 'duel');
  });

  it('un reto rechazado se explica en español, sin el código del servidor', async () => {
    m(duels.challenge).mockRejectedValue(new ApiError('challenge_not_allowed', 403, { code: 'challenge_not_allowed' }));
    render(<><DuelScreen /><Toast /></>);
    fireEvent.click(await screen.findByRole('button', { name: 'Retar' }));
    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'rival' } });
    await act(async () => { fireEvent.click(screen.getAllByRole('button', { name: 'Retar' }).at(-1)!); });
    expect(await screen.findByText('No puedes retar a este usuario.')).toBeInTheDocument();
    expect(screen.queryByText(/challenge_not_allowed/)).toBeNull();
  });
});
