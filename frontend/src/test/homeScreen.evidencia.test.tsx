/**
 * ADR-80 (decisión A): con repasos vencidos, Hoy enseña la pila (qué vence y
 * cuándo, con la marca de evidencia de cada skill) y la recompensa; la llama
 * de la racha se enciende cuando la actividad de hoy ya cuenta; «Después»
 * nombra lo que sigue. Todo sin añadir botones: Hoy sigue con uno (ADR-75).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { HomeScreen } from '../pages/HomeScreen';
import { useAppStore } from '../stores/useAppStore';
import { content as contentApi, exams, gamification, progress as progressApi } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    progress: { ...actual.progress, dashboard: vi.fn(), decaying: vi.fn(), skills: vi.fn(), curriculum: vi.fn() },
    gamification: { ...actual.gamification, missions: vi.fn() },
    content: { ...actual.content, tracks: vi.fn() },
    exams: { ...actual.exams, certificationReadiness: vi.fn() },
  };
});

const dashboard = progressApi.dashboard as unknown as ReturnType<typeof vi.fn>;
const decaying = progressApi.decaying as unknown as ReturnType<typeof vi.fn>;
const skills = progressApi.skills as unknown as ReturnType<typeof vi.fn>;
const curriculum = progressApi.curriculum as unknown as ReturnType<typeof vi.fn>;
const missions = gamification.missions as unknown as ReturnType<typeof vi.fn>;
const tracks = contentApi.tracks as unknown as ReturnType<typeof vi.fn>;
const readiness = exams.certificationReadiness as unknown as ReturnType<typeof vi.fn>;

const dash = (reviewsDue: number, lastActive: string | null) => ({
  level: 3, total_xp: 4820, current_streak: 12, max_streak: 21, streak_freeze_available: 1,
  last_active: lastActive, reviews_due: reviewsDue, total_sessions: 9, total_questions_answered: 90, overall_accuracy: 0.7,
  tracks: [{ track_id: 'track01', name_es: 'Python Básico', name_en: 'Python Basics', icon: 'x', color: '#000', average_mastery: 0.4, skills_mastered: 3, total_skills: 52 }],
});
const skill = (id: string, name: string, attempts: number, correct: number, p = 0.6) => ({
  skill_id: id, name_es: name, name_en: `${name} EN`, module_id: 'mod0101', p_known: p, elo_rating: 1500,
  attempts, correct_count: correct, accuracy: attempts ? correct / attempts : 0, mastered: false, fsrs_due: null,
});
const due = (id: string, name: string, days: number) => ({
  skill_id: id, name_es: name, name_en: `${name} EN`, track_id: 'track01', p_known: 0.5, due_at: '2026-10-24T00:00:00Z', days_until_due: days,
});

beforeEach(async () => {
  vi.clearAllMocks();
  localStorage.clear();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, language: 'es', targetCertificationId: null, streakFreezeAvailable: 1 }, activeTrackId: 'track01' }));
  dashboard.mockResolvedValue(dash(3, null));
  decaying.mockResolvedValue([due('sk1', 'Strings', -2), due('sk2', 'Bucle for', 0), due('sk3', 'Slicing', 0)]);
  skills.mockResolvedValue([skill('sk1', 'Strings', 5, 3), skill('sk2', 'Bucle for', 7, 6, 0.93), skill('sk3', 'Slicing', 2, 1)]);
  curriculum.mockResolvedValue(null);
  missions.mockResolvedValue([]);
  tracks.mockResolvedValue([{ id: 'track01', name_es: 'Python Básico', name_en: 'Python Basics', is_certification: false, icon: 'x', color: '#000', order: 1 }]);
  readiness.mockResolvedValue(null);
});
afterEach(cleanup);

describe('Hoy con evidencia (ADR-80)', () => {
  it('la pila dice qué vence y cuándo, con la marca de cada skill, y sigue habiendo un solo botón', async () => {
    render(<HomeScreen />);
    const block = await screen.findByTestId('home-today');
    const stack = await within(block).findByRole('list', { name: 'Tu pila de repasos' });
    const items = within(stack).getAllByRole('listitem');
    expect(items.map((li) => li.textContent)).toEqual([
      expect.stringContaining('Strings'), expect.stringContaining('Bucle for'), expect.stringContaining('Slicing'),
    ]);
    expect(items[0]).toHaveTextContent('Vencido hace 2 días');
    expect(items[0]).toHaveAttribute('data-overdue');
    expect(items[1]).toHaveTextContent('Vence hoy');
    expect(items[1]).not.toHaveAttribute('data-overdue');
    // La marca sale de las skills ya cargadas (respuestas y aciertos), no del endpoint de repasos.
    expect(within(items[0]).getByRole('img', { name: '5 respuestas · 3 aciertos · 2 más y recibe banda' })).toBeInTheDocument();
    expect(within(items[1]).getByRole('img', { name: '7 respuestas · 6 aciertos' })).toHaveAttribute('data-band', 'developing');
    // 53.18 (lámina 00, decisión del dueño): sin la línea de XP de la tarjeta.
    expect(block.textContent).not.toContain('+10 XP por acierto');
    expect(within(block).getAllByRole('button')).toHaveLength(1);
    // Lo que la API no da no se dice (6.1 de la revisión del prototipo).
    expect(block.textContent).not.toMatch(/repasaste hace/);
    expect(decaying).toHaveBeenCalledWith(0, 10, 'track01');
  });

  it('sin repasos no se pide la pila', async () => {
    dashboard.mockResolvedValue(dash(0, null));
    render(<HomeScreen />);
    const block = await screen.findByTestId('home-today');
    await vi.waitFor(() => expect(block).toHaveAttribute('data-kind', 'study'));
    expect(decaying).not.toHaveBeenCalled();
    expect(screen.queryByTestId('home-review-stack')).toBeNull();
  });

  it('la llama está apagada hasta que la actividad de hoy cuenta, y encendida después', async () => {
    render(<HomeScreen />);
    const flame = await screen.findByTestId('home-flame');
    await within(flame).findByText('Hoy aún no cuenta: una respuesta la mantiene.');
    expect(flame).not.toHaveAttribute('data-lit');
    expect(flame).toHaveTextContent('Tu racha: 12 días');
    cleanup();

    dashboard.mockResolvedValue(dash(3, new Date().toISOString()));
    render(<HomeScreen />);
    const lit = await screen.findByTestId('home-flame');
    await within(lit).findByText('Hoy ya cuenta.');
    expect(lit).toHaveAttribute('data-lit');
  });

  // 53.18 (lámina 00, decisión del dueño): «Hoy toca» ya no nombra lo que sigue (antes «Después», ADR-80).
  it('«Hoy toca» no lleva la línea «Después»', async () => {
    render(<HomeScreen />);
    const block = await screen.findByTestId('home-today');
    expect(within(block).queryByTestId('home-after')).toBeNull();
    expect(block.textContent).not.toMatch(/Después:/);
  });
});
