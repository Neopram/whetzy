/**
 * 47.3 (ADR-72): Hoy en el lenguaje «estilo Duo». La banda trae su barra de
 * recuentos (sin porcentajes, ADR-60); un módulo o dominio que subió de banda
 * desde la última visita suena una vez (`unlock`; por skill hasta el 2026-10-26); las misiones salen por `MissionList`.
 * Los hitos de racha y la tienda de comodines se fueron a Cartera (ADR-75).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { HomeScreen } from '../pages/HomeScreen';
import { useAppStore } from '../stores/useAppStore';
import * as fx from '../lib/feedbackFx';
import { economy, gamification, progress as progressApi, type SkillMasteryDetail } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    progress: { ...actual.progress, dashboard: vi.fn(), decaying: vi.fn(), skills: vi.fn(), curriculum: vi.fn() },
    gamification: { ...actual.gamification, missions: vi.fn() },
    economy: { ...actual.economy, prices: vi.fn(), streakFreeze: vi.fn() },
  };
});

const dashboard = progressApi.dashboard as unknown as ReturnType<typeof vi.fn>;
const decaying = progressApi.decaying as unknown as ReturnType<typeof vi.fn>;
const skills = progressApi.skills as unknown as ReturnType<typeof vi.fn>;
const curriculum = progressApi.curriculum as unknown as ReturnType<typeof vi.fn>;
const missions = gamification.missions as unknown as ReturnType<typeof vi.fn>;
const prices = economy.prices as unknown as ReturnType<typeof vi.fn>;
const streakFreeze = economy.streakFreeze as unknown as ReturnType<typeof vi.fn>;

const skill = (over: Partial<SkillMasteryDetail>): SkillMasteryDetail => ({
  skill_id: 'sk1', name_es: 'Bucles', name_en: 'Loops', module_id: 'mod01',
  p_known: 0.5, elo_rating: 1500, attempts: 0, correct_count: 0,
  accuracy: 0, mastered: false, fsrs_due: null,
  ...over,
});

beforeEach(async () => {
  localStorage.clear();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, id: 'u1', language: 'es' }, activeTrackId: null }));
  curriculum.mockReturnValue(new Promise(() => {}));
  dashboard.mockResolvedValue({
    level: 1, total_xp: 0, current_streak: 5, max_streak: 5, streak_freeze_available: 0,
    last_active: null, reviews_due: 0, total_sessions: 3, tracks: [],
  });
  decaying.mockReturnValue(new Promise(() => {}));
  missions.mockResolvedValue([]);
  skills.mockResolvedValue([]);
  streakFreeze.mockReturnValue(new Promise(() => {}));
  prices.mockResolvedValue({
    credit_value_usd: 0.01,
    grifos: [{ event: 'streak_7', credits: 70, cap: 'per_week' }, { event: 'streak_30', credits: 300, cap: 'per_month' }],
    sumideros: [],
  });
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

describe('Hoy — estilo Duo (47.3)', () => {
  it('la banda trae la barra de recuentos, sin porcentajes', async () => {
    skills.mockResolvedValue([
      skill({ skill_id: 'a', attempts: 12, correct_count: 11, p_known: 0.97 }),
      skill({ skill_id: 'b', attempts: 2, correct_count: 1, p_known: 0.4 }),
    ]);
    render(<HomeScreen />);
    // La barra va en el detalle plegado de «Tu estado» (ADR-75).
    fireEvent.click(await screen.findByRole('button', { name: 'Ver detalle' }));
    const bar = await screen.findByRole('img', { name: /Fuerte 1 · .* · .*1/ });
    expect(bar).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/\d ?%/);
  });

  it('sin skills practicadas no hay barra', async () => {
    render(<HomeScreen />);
    await screen.findByTestId('home-band');
    fireEvent.click(screen.getByRole('button', { name: 'Ver detalle' }));
    expect(screen.queryByRole('img', { name: /Fuerte/ })).toBeNull();
  });

  it('un módulo que subió de banda suena «unlock» una vez', async () => {
    const emit = vi.spyOn(fx, 'emit');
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
    await waitFor(() => expect(emit).toHaveBeenCalledWith({ type: 'unlock' }));
    expect(emit.mock.calls.filter(([e]) => e.type === 'unlock')).toHaveLength(1);
  });

  it('sin foto previa no suena nada', async () => {
    const emit = vi.spyOn(fx, 'emit');
    skills.mockResolvedValue([skill({ skill_id: 'a', attempts: 12, correct_count: 11, p_known: 0.97 })]);
    render(<HomeScreen />);
    await screen.findByTestId('home-band');
    expect(emit.mock.calls.some(([e]) => e.type === 'unlock')).toBe(false);
  });

  it('los hitos de racha y la compra de comodines ya no están en Hoy (ADR-75: van en Cartera)', async () => {
    render(<HomeScreen />);
    await screen.findByTestId('home-band');
    expect(screen.getByText(/Tu racha: 5 días/)).toBeInTheDocument();
    expect(screen.queryByTestId('streak-milestone-7')).toBeNull();
    expect(prices).not.toHaveBeenCalled();
    expect(streakFreeze).not.toHaveBeenCalled();
  });
});
