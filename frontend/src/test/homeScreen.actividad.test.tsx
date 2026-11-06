/**
 * Hoy muestra «Tu actividad» (tiempo respondiendo) con lo que devuelve `GET /progress/activity`, y si ese
 * endpoint falla el bloque no aparece pero Hoy sigue funcionando. Hueco señalado por la revisión adversaria
 * del 2026-11-06: `activityTime.test.tsx` prueba el componente suelto, y ningún test de `HomeScreen` lo
 * integraba ni mockeaba `progress.activity` (llamaba al `fetch` real y fallaba en silencio).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { HomeScreen } from '../pages/HomeScreen';
import { useAppStore } from '../stores/useAppStore';
import {
  content as contentApi,
  exams,
  gamification,
  progress as progressApi,
  type ActivityResponse,
} from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    progress: {
      ...actual.progress, dashboard: vi.fn(), decaying: vi.fn(), skills: vi.fn(), curriculum: vi.fn(), activity: vi.fn(),
    },
    gamification: { ...actual.gamification, missions: vi.fn() },
    content: { ...actual.content, tracks: vi.fn() },
    exams: { ...actual.exams, certificationReadiness: vi.fn() },
  };
});

const fn = (f: unknown) => f as ReturnType<typeof vi.fn>;
const P = (answers: number, correct: number, secs: number) => ({
  answers, correct, accuracy: answers ? correct / answers : null, answering_seconds: secs, active_days: answers ? 1 : 0,
});
const activityData: ActivityResponse = {
  generated_at: '2026-11-06T10:00:00Z', tz_offset_min: 0,
  today: P(10, 8, 540), week: P(0, 0, 0), month: P(120, 90, 7500), daily: [],
};

beforeEach(async () => {
  vi.clearAllMocks();
  localStorage.clear();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, language: 'es', targetCertificationId: null }, activeTrackId: 'track_cert' }));
  fn(progressApi.dashboard).mockResolvedValue({
    level: 1, total_xp: 0, current_streak: 4, max_streak: 9, streak_freeze_available: 1, last_active: null,
    reviews_due: 0, total_sessions: 0, total_questions_answered: 0, overall_accuracy: 0,
    tracks: [{ track_id: 'track_cert', name_es: 'Cert', name_en: 'Cert', icon: 'x', color: '#000', average_mastery: 0.4, skills_mastered: 3, total_skills: 10 }],
  });
  fn(progressApi.decaying).mockResolvedValue([]);
  fn(progressApi.skills).mockResolvedValue([]);
  fn(progressApi.curriculum).mockResolvedValue(null);
  fn(gamification.missions).mockResolvedValue([]);
  fn(contentApi.tracks).mockResolvedValue([
    { id: 'track_cert', name_es: 'Cert', name_en: 'Cert', is_certification: true, icon: 'x', color: '#000', order: 1 },
  ]);
  fn(exams.certificationReadiness).mockResolvedValue({ track_id: 'track_cert', domains: [], overall_p_known: 0 });
});
afterEach(() => cleanup());

describe('Hoy — «Tu actividad» integrada en la pantalla', () => {
  it('muestra el tiempo respondiendo que devuelve el endpoint', async () => {
    fn(progressApi.activity).mockResolvedValue(activityData);
    render(<HomeScreen />);
    const block = await screen.findByTestId('home-activity');
    expect(within(block).getByText('9 min')).toBeInTheDocument();
    expect(within(block).getByText('2 h 5 min')).toBeInTheDocument();
    expect(progressApi.activity).toHaveBeenCalledTimes(1);
  });

  it('si el endpoint falla, el bloque no aparece y Hoy sigue en pie', async () => {
    fn(progressApi.activity).mockRejectedValue(new Error('red'));
    render(<HomeScreen />);
    await screen.findByTestId('home-today');
    await waitFor(() => expect(progressApi.activity).toHaveBeenCalled());
    expect(screen.queryByTestId('home-activity')).toBeNull();
  });
});
