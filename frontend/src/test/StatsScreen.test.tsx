import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import '../i18n';
import i18n from '../i18n';
import { StatsScreen } from '../pages/StatsScreen';
import { useAppStore } from '../stores/useAppStore';
import { progress } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    progress: {
      ...actual.progress,
      dashboard: vi.fn(),
      skills: vi.fn(),
    },
  };
});

const dashboard = progress.dashboard as unknown as ReturnType<typeof vi.fn>;
const skills = progress.skills as unknown as ReturnType<typeof vi.fn>;
const openTrack = vi.fn();

const track = (id: string, name: string, average: number, mastered: number) => ({
  track_id: id,
  name_es: name,
  name_en: `${name} EN`,
  icon: '',
  color: '#000',
  average_mastery: average,
  skills_mastered: mastered,
  total_skills: 10,
});

const skill = (id: string, attempts: number, pKnown: number) => ({
  skill_id: id,
  name_es: `Skill ${id}`,
  name_en: `Skill ${id} EN`,
  module_id: 'mod01',
  p_known: pKnown,
  elo_rating: 1500,
  attempts,
  correct_count: Math.round(attempts * pKnown),
  accuracy: pKnown,
  mastered: pKnown >= 0.9,
  band: 'developing' as const,
  fsrs_due: null,
});

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  useAppStore.setState((state) => ({
    ...state,
    user: { ...state.user, language: 'es', totalXp: 17 },
    openTrack,
  }));
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('StatsScreen', () => {
  it('muestra cifras reales, solo rutas iniciadas y las ordena por progreso', async () => {
    dashboard.mockResolvedValue({
      level: 2,
      total_xp: 840,
      current_streak: 3,
      max_streak: 7,
      streak_freeze_available: 0,
      last_active: null,
      reviews_due: 2,
      tracks: [
        track('track02', 'SQL', 0.25, 1),
        track('track01', 'Python', 0.82, 6),
        track('track03', 'Ciberseguridad', 0, 0),
      ],
      total_sessions: 9,
      total_questions_answered: 126,
      overall_accuracy: 0.78,
    });
    skills.mockResolvedValue([skill('sk01', 10, 0.7), skill('sk02', 0, 0.99), skill('sk03', 6, 0.92)]);

    render(<StatsScreen />);

    expect(await screen.findByText('Python')).toBeInTheDocument();
    expect(screen.getByText('SQL')).toBeInTheDocument();
    expect(screen.queryByText('Ciberseguridad')).toBeNull();
    expect(screen.getByText(/1/)).toBeInTheDocument();
    expect(screen.getByTestId('stats-xp')).toHaveTextContent('840');
    expect(screen.getByTestId('stats-questions')).toHaveTextContent('126');
    expect(screen.getByTestId('stats-skills')).toHaveTextContent('2');

    const rows = screen.getAllByRole('button');
    expect(rows[0]).toHaveAccessibleName(/Python/);
    expect(rows[1]).toHaveAccessibleName(/SQL/);
    expect(screen.getByText('Skill sk03')).toBeInTheDocument();
    expect(screen.getByText('Skill sk01')).toBeInTheDocument();
    expect(screen.queryByText('Skill sk02')).toBeNull();
  });

  it('abre la ruta elegida desde la lista de progreso', async () => {
    dashboard.mockResolvedValue({
      level: 1, total_xp: 0, current_streak: 0, max_streak: 0, streak_freeze_available: 0,
      last_active: null, reviews_due: 0, tracks: [track('track09', 'PCEP', 0.4, 2)],
      total_sessions: 1, total_questions_answered: 4, overall_accuracy: 0.5,
    });
    skills.mockResolvedValue([]);

    render(<StatsScreen />);
    fireEvent.click(await screen.findByRole('button', { name: /PCEP/ }));
    expect(openTrack).toHaveBeenCalledWith('track09');
  });

  it('distingue un fallo de carga de un estado vacío y permite reintentar', async () => {
    dashboard.mockRejectedValueOnce(new Error('offline')).mockResolvedValue({
      level: 1, total_xp: 10, current_streak: 0, max_streak: 0, streak_freeze_available: 0,
      last_active: null, reviews_due: 0, tracks: [], total_sessions: 0,
      total_questions_answered: 0, overall_accuracy: 0,
    });
    skills.mockResolvedValue([]);

    render(<StatsScreen />);
    expect(await screen.findAllByRole('alert')).not.toHaveLength(0);
    fireEvent.click(screen.getAllByRole('button', { name: /reintentar|retry/i })[0]);
    await waitFor(() => expect(dashboard).toHaveBeenCalledTimes(2));
  });

  it('muestra el estado vacío cuando las respuestas sí llegaron y no hay actividad', async () => {
    dashboard.mockResolvedValue({
      level: 1, total_xp: 0, current_streak: 0, max_streak: 0, streak_freeze_available: 0,
      last_active: null, reviews_due: 0, tracks: [], total_sessions: 0,
      total_questions_answered: 0, overall_accuracy: 0,
    });
    skills.mockResolvedValue([]);

    render(<StatsScreen />);
    expect(await screen.findAllByText(/sin datos|aún no|no hay/i)).not.toHaveLength(0);
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('presenta nombres en inglés cuando el usuario tiene ese idioma', async () => {
    await i18n.changeLanguage('en');
    useAppStore.setState((state) => ({ user: { ...state.user, language: 'en' } }));
    dashboard.mockResolvedValue({
      level: 1, total_xp: 5, current_streak: 0, max_streak: 0, streak_freeze_available: 0,
      last_active: null, reviews_due: 0, tracks: [track('track01', 'Python', 0.5, 1)],
      total_sessions: 1, total_questions_answered: 2, overall_accuracy: 0.5,
    });
    skills.mockResolvedValue([skill('sk01', 2, 0.5)]);

    render(<StatsScreen />);
    expect(await screen.findByText('Python EN')).toBeInTheDocument();
    expect(screen.getByText('Skill sk01 EN')).toBeInTheDocument();
  });
});
