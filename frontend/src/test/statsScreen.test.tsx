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

vi.mock('../lib/useStillMotion', () => ({ useStillMotion: () => true }));

const dashboard = progress.dashboard as unknown as ReturnType<typeof vi.fn>;
const skills = progress.skills as unknown as ReturnType<typeof vi.fn>;
const openTrack = vi.fn();

const DASHBOARD = {
  level: 4,
  total_xp: 1450,
  current_streak: 3,
  max_streak: 8,
  streak_freeze_available: 0,
  last_active: null,
  reviews_due: 2,
  total_sessions: 12,
  total_questions_answered: 96,
  overall_accuracy: 0.78,
  tracks: [
    {
      track_id: 'track01',
      name_es: 'Python básico',
      name_en: 'Python basics',
      icon: '🐍',
      color: '#000',
      average_mastery: 0.4,
      skills_mastered: 2,
      total_skills: 10,
    },
    {
      track_id: 'track02',
      name_es: 'Ingeniería de software',
      name_en: 'Software engineering',
      icon: '🧩',
      color: '#000',
      average_mastery: 0.8,
      skills_mastered: 1,
      total_skills: 8,
    },
    {
      track_id: 'track03',
      name_es: 'Sin empezar',
      name_en: 'Not started',
      icon: '☁️',
      color: '#000',
      average_mastery: 0,
      skills_mastered: 0,
      total_skills: 12,
    },
  ],
};

const SKILLS = [
  {
    skill_id: 'sk01',
    name_es: 'Funciones',
    name_en: 'Functions',
    module_id: 'mod01',
    p_known: 0.9,
    elo_rating: 1200,
    attempts: 8,
    correct_count: 7,
    accuracy: 0.875,
    mastered: true,
    band: 'strong',
    fsrs_due: null,
  },
  {
    skill_id: 'sk02',
    name_es: 'Variables',
    name_en: 'Variables',
    module_id: 'mod01',
    p_known: 0.5,
    elo_rating: 1050,
    attempts: 3,
    correct_count: 2,
    accuracy: 0.66,
    mastered: false,
    band: 'developing',
    fsrs_due: null,
  },
  {
    skill_id: 'sk03',
    name_es: 'Nunca practicada',
    name_en: 'Never practised',
    module_id: 'mod01',
    p_known: 0.99,
    elo_rating: 1300,
    attempts: 0,
    correct_count: 0,
    accuracy: 0,
    mastered: false,
    band: 'insufficient',
    fsrs_due: null,
  },
];

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  useAppStore.setState((state) => ({
    user: { ...state.user, language: 'es', totalXp: 1200 },
    openTrack,
  }));
  dashboard.mockResolvedValue(DASHBOARD);
  skills.mockResolvedValue(SKILLS);
});

afterEach(() => {
  cleanup();
  useAppStore.setState({ openTrack: vi.fn() });
});

describe('StatsScreen', () => {
  it('muestra el resumen y solo las rutas y skills con actividad, en el orden de dominio', async () => {
    render(<StatsScreen />);

    expect(await screen.findByTestId('stats-xp')).toHaveTextContent('1,450');
    expect(screen.getByTestId('stats-questions')).toHaveTextContent('96');
    expect(screen.getByTestId('stats-skills')).toHaveTextContent('2');

    const rows = await screen.findAllByRole('button');
    const trackRows = rows.filter((button) => /Python básico|Ingeniería de software/.test(button.textContent ?? ''));
    expect(trackRows).toHaveLength(2);
    expect(trackRows[0]).toHaveTextContent('Ingeniería de software');
    expect(trackRows[1]).toHaveTextContent('Python básico');
    expect(screen.queryByText('Sin empezar')).not.toBeInTheDocument();
    expect(screen.getByText('1 ruta sin empezar: está en Rutas.')).toBeInTheDocument();

    expect(screen.getByText('Funciones')).toBeInTheDocument();
    expect(screen.getByText('Variables')).toBeInTheDocument();
    expect(screen.queryByText('Nunca practicada')).not.toBeInTheDocument();
    expect(dashboard).toHaveBeenCalledOnce();
    expect(skills).toHaveBeenCalledOnce();
  });

  it('abre la ruta seleccionada desde el panel de dominio', async () => {
    render(<StatsScreen />);
    fireEvent.click(await screen.findByRole('button', { name: /Python básico/ }));
    expect(openTrack).toHaveBeenCalledWith('track01');
  });

  it('muestra estados vacíos honestos cuando aún no hay actividad', async () => {
    dashboard.mockResolvedValue({ ...DASHBOARD, tracks: [] });
    skills.mockResolvedValue([]);
    render(<StatsScreen />);

    expect(await screen.findAllByText('Responde preguntas para ver tu progreso aquí.')).toHaveLength(2);
    expect(screen.getByTestId('stats-skills')).toHaveTextContent('0');
  });

  it('muestra el error de carga y permite volver a intentarlo', async () => {
    dashboard.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce(DASHBOARD);
    render(<StatsScreen />);

    const alerts = await screen.findAllByRole('alert');
    expect(alerts.length).toBeGreaterThan(0);
    const retry = screen.getAllByRole('button').find((button) => /reintentar|retry/i.test(button.textContent ?? ''));
    expect(retry).toBeDefined();
    fireEvent.click(retry!);
    await waitFor(() => expect(dashboard).toHaveBeenCalledTimes(2));
  });
});
