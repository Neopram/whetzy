/**
 * 46.12 (docs/PLAN_UI_AVANZADA.md §7.3): Hoy cuenta lo que cambió desde la
 * última foto. El «n/m» de misiones cuenta desde su valor anterior y la fila
 * del módulo (o dominio) que subió de banda late una vez (hasta el 2026-10-26,
 * la etiqueta del nodo del territorio). Sin foto previa nada cuenta ni late.
 * Las rutas (skills dominadas por ruta, con su toque) salieron de Hoy con
 * «Otras rutas en curso» (ADR-74).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { HomeScreen } from '../pages/HomeScreen';
import { useAppStore } from '../stores/useAppStore';
import { progress as progressApi, gamification } from '../services/api';

let reduce = false;
vi.mock('framer-motion', async (importOriginal) => {
  const actual = await importOriginal<typeof import('framer-motion')>();
  return { ...actual, useReducedMotion: () => reduce };
});
vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    progress: { ...actual.progress, dashboard: vi.fn(), decaying: vi.fn(), skills: vi.fn(), curriculum: vi.fn() },
    gamification: { ...actual.gamification, missions: vi.fn() },
  };
});

const dashboard = progressApi.dashboard as unknown as ReturnType<typeof vi.fn>;
const decaying = progressApi.decaying as unknown as ReturnType<typeof vi.fn>;
const skills = progressApi.skills as unknown as ReturnType<typeof vi.fn>;
const curriculum = progressApi.curriculum as unknown as ReturnType<typeof vi.fn>;
const missions = gamification.missions as unknown as ReturnType<typeof vi.fn>;

const mission = (id: string, completed: boolean) => ({
  mission: { id, type: 'questions_answered', target_value: 3, xp_reward: 20, name_es: `Misión ${id}`, name_en: `Mission ${id}` },
  progress: completed ? 3 : 1, completed,
});
const today = new Date().toISOString().slice(0, 10);

beforeEach(async () => {
  reduce = false;
  localStorage.clear();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, id: 'u1', language: 'es' }, activeTrackId: null }));
  curriculum.mockReturnValue(new Promise(() => {}));
  dashboard.mockResolvedValue({
    level: 1, total_xp: 0, current_streak: 0, max_streak: 0, streak_freeze_available: 0,
    last_active: null, reviews_due: 0, total_sessions: 3,
    tracks: [{
      track_id: 'track01', name_es: 'Python', name_en: 'Python', icon: '🐍', color: '#000',
      average_mastery: 0.5, skills_mastered: 3, total_skills: 10,
    }],
  });
  decaying.mockReturnValue(new Promise(() => {}));
  skills.mockResolvedValue([]);
  missions.mockResolvedValue([mission('m1', true), mission('m2', false)]);
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

describe('Hoy — contadores (46.12)', () => {
  it('misiones: el «n/m» cuenta desde las que había completas', async () => {
    localStorage.setItem(`whetzy_fx_missions_u1_${today}`, JSON.stringify({ m1: false, m2: false }));
    render(<HomeScreen />);
    // La foto se lee en un efecto, tras el primer pintado.
    await waitFor(() => expect(screen.getByTestId('missions-count')).toHaveAttribute('data-from', '0'));
    expect(screen.getByTestId('missions-count')).toHaveTextContent('1/2');
  });

  it('sin foto previa, nada cuenta ni late', async () => {
    render(<HomeScreen />);
    await screen.findByTestId('missions-count');
    await waitFor(() => expect(localStorage.getItem(`whetzy_fx_missions_u1_${today}`)).not.toBeNull());
    expect(screen.getByTestId('missions-count')).not.toHaveAttribute('data-from');
  });

  it('con movimiento reducido no cuenta ni late, aunque haya foto', async () => {
    reduce = true;
    localStorage.setItem(`whetzy_fx_missions_u1_${today}`, JSON.stringify({ m1: false, m2: false }));
    render(<HomeScreen />);
    // La foto se lee y se reescribe: m1 pasa a completa. Aun así no cuenta.
    await waitFor(() => expect(localStorage.getItem(`whetzy_fx_missions_u1_${today}`)).toContain('"m1":true'));
    expect(screen.getByTestId('missions-count')).not.toHaveAttribute('data-from');
    expect(screen.getByTestId('missions-count')).toHaveTextContent('1/2');
  });

  it('módulo que sube de banda: su fila late una vez con la banda nueva', async () => {
    localStorage.setItem('whetzy_fx_bands_u1', JSON.stringify({ mod01: 'developing' }));
    curriculum.mockResolvedValue({
      track_id: 'track01', name_es: 'Python', name_en: 'Python', icon: '🐍', color: '#000', mastery_threshold: 0.7,
      modules: [{
        id: 'mod01', name_es: 'Bucles', name_en: 'Loops', order: 1, description_es: '', description_en: '',
        min_mastery_to_unlock: 0.7, level: 1, average_mastery: 0.9, status: 'available', prerequisite_id: null, prerequisite_met: true,
        skills: [{ skill_id: 'a', name_es: 'For', name_en: 'For', order: 1, p_known: 0.97, mastered: true, attempts: 12, correct_count: 11, lesson_seen: true }],
      }],
    });
    useAppStore.setState({ activeTrackId: 'track01' });
    render(<HomeScreen />);
    // Las filas van en el detalle de «Tu estado» (ADR-74).
    fireEvent.click(await screen.findByRole('button', { name: 'Ver detalle' }));
    await waitFor(() => expect(document.querySelector('[data-band-up]')).not.toBeNull());
    expect(document.querySelector('[data-band-up]')).toHaveTextContent('Fuerte');
    expect(document.querySelector('[data-band-up]')).toHaveAttribute('data-fx', 'pulse');
  });
});
