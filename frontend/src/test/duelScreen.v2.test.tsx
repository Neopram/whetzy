/**
 * Duelos (design/v2): la lista enseña el nombre de la habilidad, no su id
 * («sk010102», auditoría), y el tiempo de respuesta que llega al motor se mide
 * desde que se muestra cada pregunta (antes, desde que se montó la pantalla,
 * así que crecía pregunta a pregunta).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { DuelScreen } from '../pages/DuelScreen';
import { duels, progress, type QuestionPublic } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    duels: { ...actual.duels, my: vi.fn(), challenge: vi.fn(), answer: vi.fn(), join: vi.fn() },
    progress: { ...actual.progress, skills: vi.fn() },
  };
});

const m = (f: unknown) => f as ReturnType<typeof vi.fn>;
const q = (id: string): QuestionPublic => ({
  id, skill_id: 'sk010102', type: 'mcq', difficulty_tier: 'easy', question_es: `Pregunta ${id}`, question_en: id,
  options_es: ['a', 'b'], options_en: ['a', 'b'], correct_answer_es: null, correct_answer_en: null,
} as unknown as QuestionPublic);

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  m(progress.skills).mockResolvedValue([{
    skill_id: 'sk010102', name_es: 'Tipos numéricos', name_en: 'Numeric types', module_id: 'm', p_known: 0.3,
    elo_rating: 1500, attempts: 2, correct_count: 1, accuracy: 0.5, mastered: false, fsrs_due: null,
  }]);
  m(duels.my).mockResolvedValue([{
    duel_id: 'd1', status: 'pending', skill_id: 'sk010102', opponent_username: 'rival', opponent_avatar: '🦊',
    your_correct: null, opponent_correct: null, winner_id: null, is_your_turn: false, created_at: '2026-10-01',
  }]);
  m(duels.challenge).mockResolvedValue({ duel_id: 'd2', opponent_username: 'rival', questions: [q('1'), q('2')] });
  m(duels.answer).mockResolvedValue({});
});
afterEach(() => { cleanup(); vi.useRealTimers(); });

describe('DuelScreen v2', () => {
  it('la lista dice el nombre de la habilidad, no su id', async () => {
    render(<DuelScreen />);
    expect(await screen.findByText(/Tipos numéricos · Pendiente/)).toBeInTheDocument();
    expect(screen.queryByText(/sk010102/)).not.toBeInTheDocument();
  });

  it('no avanza si el servidor no confirma y permite reintentar la misma opción', async () => {
    m(duels.answer)
      .mockRejectedValueOnce(new Error('network unavailable'))
      .mockResolvedValueOnce({
        duel_id: 'd2', answers_so_far: 1, completed: false, opponent_completed: false,
        correct: true, correct_index: 0, explanation_es: 'Bien.', explanation_en: 'Correct.',
        rival: null,
      });
    render(<DuelScreen />);
    await screen.findByText(/Tipos numéricos/);
    fireEvent.click(screen.getByRole('button', { name: 'Retar' }));
    fireEvent.change(screen.getByPlaceholderText('Nombre de usuario'), { target: { value: 'rival' } });
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Retar' })); });
    await screen.findByText('Pregunta 1');

    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'a' })); });
    expect(await screen.findByRole('alert')).toHaveTextContent('No pudimos confirmar que la respuesta se guardara');
    expect(screen.queryByRole('button', { name: 'Siguiente' })).not.toBeInTheDocument();
    const [firstOption, otherOption] = screen.getAllByTestId('duel-option');
    expect(firstOption.className).toMatch(/optionSelected/);
    expect(firstOption).not.toBeDisabled();
    expect(otherOption).toBeDisabled();

    // The failed request keeps the same choice selected and enables only that option again.
    await act(async () => { fireEvent.click(firstOption); });
    expect(await screen.findByRole('button', { name: 'Siguiente' })).toBeInTheDocument();
    expect(m(duels.answer)).toHaveBeenCalledTimes(2);
    expect(m(duels.answer).mock.calls[0][1]).toMatchObject({
      question_id: '1', selected_index: 0,
    });
    expect(m(duels.answer).mock.calls[1][1]).toMatchObject({
      question_id: '1', selected_index: 0,
    });
  });

  it('el tiempo de respuesta empieza en cada pregunta, no al montar', async () => {
    render(<DuelScreen />);
    await screen.findByText(/Tipos numéricos/);
    fireEvent.click(screen.getByRole('button', { name: 'Retar' }));
    fireEvent.change(screen.getByPlaceholderText('Nombre de usuario'), { target: { value: 'rival' } });
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date('2026-10-01T10:00:00Z'));
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Retar' })); });
    await screen.findByText('Pregunta 1');

    vi.setSystemTime(new Date('2026-10-01T10:00:05Z'));
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'a' })); });
    fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }));
    await screen.findByText('Pregunta 2');

    vi.setSystemTime(new Date('2026-10-01T10:00:08Z'));
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'a' })); });

    const times = m(duels.answer).mock.calls.map((c) => (c[1] as { response_time_ms: number }).response_time_ms);
    expect(times).toEqual([5000, 3000]);
  });

  // Verificador §7 de 47.5: la buena se ponía verde, pero la fallada no tenía
  // estado (ni borde rojo ni canto rojo) y una acertada no debe marcarse mal.
  it.each([
    [false, /optionWrong/],
    [true, /^(?!.*optionWrong)/],
  ])('tras contestar (acierto=%s), la elegida lleva su estado y la buena el suyo', async (correct, chosen) => {
    m(duels.answer).mockResolvedValue({
      duel_id: 'd2', answers_so_far: 1, completed: false, opponent_completed: false,
      correct, correct_index: correct ? 0 : 1, explanation_es: '', explanation_en: '',
    });
    render(<DuelScreen />);
    await screen.findByText(/Tipos numéricos/);
    fireEvent.click(screen.getByRole('button', { name: 'Retar' }));
    fireEvent.change(screen.getByPlaceholderText('Nombre de usuario'), { target: { value: 'rival' } });
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Retar' })); });
    await screen.findByText('Pregunta 1');
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'a' })); });
    const [a, b] = screen.getAllByTestId('duel-option');
    expect(a.className).toMatch(chosen);
    expect((correct ? a : b).className).toMatch(/optionCorrect/);
    expect(b.className).not.toMatch(/optionWrong/);
  });
});
