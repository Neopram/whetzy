/**
 * 47.5 (ADR-72): la pestaña «Practicar» abre un centro con los modos que la
 * app tiene de verdad, en vez de lanzar sin más una sesión adaptativa:
 * adaptativa, repaso (con lo que el FSRS tiene pendiente), simulacro (solo si
 * la ruta es una certificación con formato de examen) y duelo.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { PracticeScreen } from '../pages/PracticeScreen';
import { BottomNav } from '../components/layout/BottomNav';
import { useAppStore } from '../stores/useAppStore';
import { content as contentApi, progress as progressApi } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    progress: { ...actual.progress, dashboard: vi.fn() },
    content: { ...actual.content, tracks: vi.fn() },
  };
});
const dashboard = progressApi.dashboard as unknown as ReturnType<typeof vi.fn>;
const tracks = contentApi.tracks as unknown as ReturnType<typeof vi.fn>;

const CERT = {
  id: 'track09', name_es: 'PCEP', name_en: 'PCEP', order: 9, icon: '', color: '#000', total_questions: 267,
  is_certification: true, cert_provider: 'Python Institute', exam_question_count: 30, exam_duration_minutes: 40,
};
const COURSE = { ...CERT, id: 'track01', name_es: 'Python', name_en: 'Python', is_certification: false,
  exam_question_count: null, exam_duration_minutes: null };

const startQuiz = vi.fn();
const startMockExam = vi.fn();
const setScreen = vi.fn();

function dash(reviews: number) {
  dashboard.mockResolvedValue({
    level: 1, total_xp: 0, current_streak: 0, max_streak: 0, streak_freeze_available: 0,
    last_active: null, reviews_due: reviews, total_sessions: 1, tracks: [],
  });
}

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  tracks.mockResolvedValue([CERT, COURSE]);
  dash(3);
  useAppStore.setState((s) => ({
    activeTrackId: 'track09', startQuiz, startMockExam, setScreen,
    user: { ...s.user, language: 'es', targetCertificationId: null },
  }));
});
afterEach(cleanup);

describe('PracticeScreen (47.5)', () => {
  it('52.3.5: la práctica adaptativa es la única pieza de foco, y la flecha es un icono', async () => {
    render(<PracticeScreen />);
    const adaptive = await screen.findByRole('button', { name: /Práctica adaptativa/ });
    const focos = document.querySelectorAll('[data-focus]');
    expect(focos).toHaveLength(1);
    expect(focos[0]).toBe(adaptive);
    // Ningún «→» suelto como texto: la flecha va dibujada (svg).
    expect(document.body.textContent).not.toContain('→');
    expect(adaptive.querySelector('svg')).not.toBeNull();
  });

  it('adaptativa: diez preguntas de la ruta activa', async () => {
    render(<PracticeScreen />);
    fireEvent.click(await screen.findByRole('button', { name: /Práctica adaptativa/ }));
    expect(startQuiz).toHaveBeenCalledWith('study', 10, { trackId: 'track09' });
  });

  it('repaso: dice cuántas tocan y las abre', async () => {
    render(<PracticeScreen />);
    const review = await screen.findByRole('button', { name: /Repaso.*3 pendientes/ });
    fireEvent.click(review);
    expect(startQuiz).toHaveBeenCalledWith('review', 3, { trackId: 'track09' });
  });

  it('repaso sin nada pendiente: desactivado y lo dice', async () => {
    dash(0);
    render(<PracticeScreen />);
    expect(await screen.findByRole('button', { name: /Repaso.*Al día/ })).toBeDisabled();
  });

  // Verificador §7 de 47.5: mientras el panel carga, o si falla, decía «Al día»
  // con 0 pendientes; eso es inventar un estado que no conoce.
  it('repaso mientras carga: desactivado y sin decir «Al día»', async () => {
    dashboard.mockReturnValue(new Promise(() => {}));
    render(<PracticeScreen />);
    const review = await screen.findByRole('button', { name: /Repaso.*Cargando/ });
    expect(review).toBeDisabled();
    expect(review.textContent).not.toMatch(/Al día/);
  });

  it('repaso si el panel no carga: desactivado y lo dice', async () => {
    dashboard.mockRejectedValue(new Error('500'));
    render(<PracticeScreen />);
    const review = await screen.findByRole('button', { name: /Repaso.*No se pudo saber/ });
    expect(review).toBeDisabled();
    expect(review.textContent).not.toMatch(/Al día/);
  });

  it('simulacro con el formato del examen de la certificación', async () => {
    render(<PracticeScreen />);
    fireEvent.click(await screen.findByRole('button', { name: /Simulacro de examen.*30 preguntas · 40 minutos/ }));
    expect(startMockExam).toHaveBeenCalledWith('track09', 30, 40);
  });

  it('en una ruta que no es certificación no hay simulacro', async () => {
    useAppStore.setState({ activeTrackId: 'track01' });
    render(<PracticeScreen />);
    await screen.findByRole('button', { name: /Práctica adaptativa/ });
    // Que el catálogo haya llegado: sin esto, el «no hay» se cumplía antes de saberlo.
    await act(async () => { await tracks.mock.results[0]?.value; });
    expect(screen.queryByRole('button', { name: /Simulacro/ })).toBeNull();
  });

  // Verificador §7 de 47.5, ronda 2: la rama de la certificación del onboarding
  // no tenía test.
  it('con una ruta que no es certificación, el simulacro sale de la certificación del onboarding', async () => {
    useAppStore.setState((st) => ({ activeTrackId: 'track01', user: { ...st.user, targetCertificationId: 'track09' } }));
    render(<PracticeScreen />);
    fireEvent.click(await screen.findByRole('button', { name: /Simulacro de examen.*30 preguntas · 40 minutos/ }));
    expect(startMockExam).toHaveBeenCalledWith('track09', 30, 40);
  });

  it('una certificación sin formato de examen no da simulacro', async () => {
    tracks.mockResolvedValue([{ ...CERT, exam_question_count: null }, COURSE]);
    render(<PracticeScreen />);
    await screen.findByRole('button', { name: /Práctica adaptativa/ });
    await act(async () => { await tracks.mock.results[0]?.value; });
    expect(screen.queryByRole('button', { name: /Simulacro/ })).toBeNull();
  });

  it('duelo lleva a Duelos', async () => {
    render(<PracticeScreen />);
    fireEvent.click(await screen.findByRole('button', { name: /Duelo/ }));
    expect(setScreen).toHaveBeenCalledWith('duels');
  });

  it('la pestaña Practicar abre este centro, no una sesión', () => {
    render(<BottomNav />);
    fireEvent.click(screen.getByRole('button', { name: 'Practicar' }));
    expect(setScreen).toHaveBeenCalledWith('practice');
    expect(startQuiz).not.toHaveBeenCalled();
  });

  it('en inglés', async () => {
    await i18n.changeLanguage('en');
    useAppStore.setState((s) => ({ user: { ...s.user, language: 'en' } }));
    render(<PracticeScreen />);
    expect(await screen.findByRole('button', { name: /Adaptive practice/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Review.*3 due/ })).toBeInTheDocument();
  });
});
