/**
 * Quiz (design/v2): teclas 1–4 / A–D para responder e Intro para seguir,
 * confirmación al salir cuando ya hay algo respondido, y un resumen que enseña
 * el dominio de cada habilidad antes → después de la sesión con el mismo dato
 * (/progress/skills al empezar y al terminar), no con una estimación.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { QuizScreen } from '../pages/QuizScreen';
import { useAppStore } from '../stores/useAppStore';
import { quiz as quizApi, progress as progressApi, type QuestionPublic } from '../services/api';

// 46.7b: el número del resumen cuenta hacia arriba en una parte decorativa
// (`aria-hidden`) y el valor final va aparte para el lector de pantalla. Se
// comprueba lo que lee el lector: el párrafo sin la parte decorativa.
function readable(el: Element): string {
  const clone = el.cloneNode(true) as Element;
  clone.querySelectorAll('[aria-hidden="true"]').forEach((n) => n.remove());
  return (clone.textContent ?? '').replace(/\s+/g, ' ').trim();
}
const accuracyText = (text: string) => (_: string, el: Element | null) => el?.tagName === 'P' && readable(el) === text;

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    quiz: { ...actual.quiz, start: vi.fn(), answer: vi.fn(), end: vi.fn() },
    progress: { ...actual.progress, skills: vi.fn() },
  };
});
vi.mock('@lottiefiles/react-lottie-player', () => ({ Player: () => null }));

const start = quizApi.start as unknown as ReturnType<typeof vi.fn>;
const answer = quizApi.answer as unknown as ReturnType<typeof vi.fn>;
const end = quizApi.end as unknown as ReturnType<typeof vi.fn>;
const skills = progressApi.skills as unknown as ReturnType<typeof vi.fn>;

const Q = {
  id: 'q1', skill_id: 'sk1', type: 'mcq', difficulty_tier: 'easy',
  question_es: '¿Cuánto es 1 + 1?', question_en: 'What is 1 + 1?',
  options_es: ['1', '2', '3', '4'], options_en: ['1', '2', '3', '4'],
  correct_answer_es: null, correct_answer_en: null, code_es: null, code_en: null,
} as unknown as QuestionPublic;

const skill = (p: number) => ({
  skill_id: 'sk1', name_es: 'Sumas', name_en: 'Sums', module_id: 'm1', p_known: p,
  elo_rating: 1500, attempts: 1, correct_count: 1, accuracy: 1, mastered: false, fsrs_due: null,
});

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  useAppStore.getState().startQuiz('study', 10);
  // Al terminar, la pantalla refresca el usuario; aquí no hay backend.
  useAppStore.setState({ hydrateFromApi: vi.fn().mockResolvedValue(undefined) });
  start.mockResolvedValue({ session_id: 's1', question: Q, selection_reason: null });
  answer.mockResolvedValue({
    correct: true, correct_index: 1, explanation_es: 'Uno más uno es dos.', explanation_en: 'One plus one is two.',
    source: null, grade: 4, xp_earned: 10, combo: 1, user_elo: 1500, next_review: null,
    skill_mastery: { sk1: 0.45 }, session_accuracy: 1, next_question: null, next_selection_reason: null,
  });
  end.mockResolvedValue({ total_questions: 1, correct: 1, accuracy: 1, max_combo: 1, xp_earned: 10, duration_seconds: 5 });
  // `clearAllMocks` no vacía la cola de `…Once`: si un test se corta antes de
  // consumir las suyas, el siguiente las heredaba (fallo en cascada).
  skills.mockReset();
  skills.mockResolvedValueOnce([skill(0.2)]).mockResolvedValueOnce([skill(0.45)]);
});
afterEach(cleanup);

// El atajo de teclado se engancha en un useEffect, que React ejecuta después de
// pintar: `findBy*` puede volver justo entre medias y la tecla se pierde. Con
// carga pasaba 1 de cada ~5 corridas. Una persona no teclea en ese microsegundo.
const effectsRun = () => act(async () => {});

describe('QuizScreen v2', () => {
  it('52.3.3: si la banda cambió en la sesión, antes → después con dos chips', async () => {
    skills.mockReset();
    skills
      .mockResolvedValueOnce([{ ...skill(0.2), band: 'insufficient' }])
      .mockResolvedValueOnce([{ ...skill(0.6), band: 'developing' }]);
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    // Contención (ADR-82): mientras se responde, ninguna pieza de foco.
    expect(document.querySelectorAll('[data-focus]')).toHaveLength(0);
    // 53.18 (lámina 02): con la pregunta en pantalla, el quiz lleva su barra y
    // la de la app se oculta; en el recuento (panel 13) vuelve.
    // El atributo lo pone un efecto: se espera a que se aplique (bajo carga, `findByText`
    // puede resolver antes de que se vacíen los efectos y el test fallaba al azar).
    await waitFor(() => expect(document.documentElement).toHaveAttribute('data-own-bar'));
    await effectsRun();
    fireEvent.keyDown(window, { key: '2' });
    await screen.findByText('Uno más uno es dos.');
    fireEvent.keyDown(window, { key: 'Enter' });
    const moved = await screen.findByRole('region', { name: i18n.t('quiz.skillsMoved') });
    await waitFor(() => expect(document.documentElement).not.toHaveAttribute('data-own-bar'));
    expect([...moved.querySelectorAll('[data-band]:not([data-testid="evidence-marks"])')].map((e) => e.getAttribute('data-band')))
      .toEqual(['insufficient', 'developing']);
    expect(moved.textContent).toContain('→');
    // 53.18 (lámina 02, panel 13; decisión del dueño): el recuento ya no tiene
    // pieza de foco; la nota va pequeña en la cabecera, junto al título.
    expect(document.querySelectorAll('[data-focus]')).toHaveLength(0);
    expect(screen.getByRole('heading', { level: 1 }).closest('header')).toContainElement(screen.getByTestId('summary-grade'));
  });

  it('responde con la tecla «2», pide confirmación al salir y resume antes → después', async () => {
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();

    fireEvent.keyDown(window, { key: '2' });
    await waitFor(() => expect(answer).toHaveBeenCalledWith('s1', 'q1', 1, expect.any(Number), false, undefined, {}));
    await screen.findByText('Uno más uno es dos.');

    // Ya hay algo respondido: cerrar pregunta antes de salir, y «Seguir» lo cancela.
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    expect(screen.getByRole('alertdialog')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Seguir' }));
    expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument();

    fireEvent.keyDown(window, { key: 'Enter' });
    expect(await screen.findByText('Habilidades de esta sesión')).toBeInTheDocument();
    // ADR-60: antes → después en bandas, no «20% → 45%».
    const moved = await screen.findByRole('region', { name: i18n.t('quiz.skillsMoved') });
    // 52.3.3: la banda no cambió (insuficiente antes y después) → un solo chip, sin
    // «X → X». La marca de ADR-80 lleva su propio `data-band`.
    expect([...moved.querySelectorAll('[data-band]:not([data-testid="evidence-marks"])')].map((e) => e.getAttribute('data-band'))).toEqual(['insufficient']);
    expect(moved.textContent).not.toContain('→');
    expect(moved.textContent).not.toMatch(/%/);
    expect(screen.getByText(accuracyText('100% de precisión'))).toBeInTheDocument();
    // ADR-80 (oleada 2): la marca de la skill tras la sesión; con un intento
    // antes y uno después no hay respuesta nueva que animar.
    const marks = within(moved).getByRole('img', { name: '1 respuesta · 1 acierto · 6 más y recibe banda' });
    expect(marks.querySelectorAll('[data-new]')).toHaveLength(0);
  });

  it('el resumen dice los créditos ganados en la sesión, y nada si no hay', async () => {
    end.mockResolvedValueOnce({ total_questions: 1, correct: 1, accuracy: 1, max_combo: 1, xp_earned: 10, duration_seconds: 5, credits_earned: 170 });
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.keyDown(window, { key: '2' });
    await screen.findByText('Uno más uno es dos.');
    fireEvent.keyDown(window, { key: 'Enter' });
    expect(await screen.findByText('+170 créditos por lo que has logrado')).toBeInTheDocument();
    cleanup();

    skills.mockResolvedValueOnce([skill(0.2)]).mockResolvedValueOnce([skill(0.45)]);
    useAppStore.getState().startQuiz('study', 10);
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.keyDown(window, { key: '2' });
    await screen.findByText('Uno más uno es dos.');
    fireEvent.keyDown(window, { key: 'Enter' });
    await screen.findByText(accuracyText('100% de precisión'));
    // Ni el texto ni la clave cruda de i18n («quiz.creditsEarned»).
    expect(screen.queryByText(/cr[eé]dit/i)).toBeNull();
  });

  it('una habilidad sin intentos previos sale como «nueva», no como 0 %', async () => {
    skills.mockReset();
    skills.mockResolvedValueOnce([{ ...skill(0), attempts: 0 }]).mockResolvedValueOnce([skill(0.45)]);
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.keyDown(window, { key: '2' });
    await screen.findByText('Uno más uno es dos.');
    fireEvent.keyDown(window, { key: 'Enter' });
    const moved = await screen.findByRole('region', { name: i18n.t('quiz.skillsMoved') });
    expect(moved.textContent).toMatch(/nueva →/);
    expect(moved.textContent).not.toMatch(/%/);
    // ADR-80 (oleada 2): de 0 a 1 intento, la celda de esta sesión entra animada.
    const marks = within(moved).getByRole('img', { name: '1 respuesta · 1 acierto · 6 más y recibe banda' });
    const fresh = [...marks.querySelectorAll('[data-new]')];
    expect(fresh).toHaveLength(1);
    expect((fresh[0] as HTMLElement).dataset.cell).toBe('ok');
  });

  it('ADR-80: con un fallo previo, el acierto de la sesión anima un lleno, no el anillo (§7 de 49.2)', async () => {
    skills.mockReset();
    skills
      .mockResolvedValueOnce([{ ...skill(0.2), attempts: 2, correct_count: 1 }])
      .mockResolvedValueOnce([{ ...skill(0.45), attempts: 3, correct_count: 2 }]);
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.keyDown(window, { key: '2' });
    await screen.findByText('Uno más uno es dos.');
    fireEvent.keyDown(window, { key: 'Enter' });
    const moved = await screen.findByRole('region', { name: i18n.t('quiz.skillsMoved') });
    const marks = within(moved).getByRole('img', { name: '3 respuestas · 2 aciertos · 4 más y recibe banda' });
    const cells = [...marks.querySelectorAll('i')];
    expect(cells.map((c) => c.hasAttribute('data-new'))).toEqual([false, true, false, false, false, false, false]);
    expect(cells[1].dataset.cell).toBe('ok');
  });

  it('ADR-80: sin «antes» (falló /progress/skills) no se anima el historial entero', async () => {
    skills.mockReset();
    skills.mockRejectedValueOnce(new Error('red')).mockResolvedValueOnce([{ ...skill(0.45), attempts: 3, correct_count: 2 }]);
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.keyDown(window, { key: '2' });
    await screen.findByText('Uno más uno es dos.');
    fireEvent.keyDown(window, { key: 'Enter' });
    const moved = await screen.findByRole('region', { name: i18n.t('quiz.skillsMoved') });
    const marks = within(moved).getByRole('img', { name: '3 respuestas · 2 aciertos · 4 más y recibe banda' });
    expect(marks.querySelectorAll('[data-new]')).toHaveLength(0);
  });

  it('las letras también eligen opción (c = tercera)', async () => {
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.keyDown(window, { key: 'c' });
    await waitFor(() => expect(answer).toHaveBeenCalledWith('s1', 'q1', 2, expect.any(Number), false, undefined, {}));
  });

  it('el contador de 30 s se para mientras se decide si salir', async () => {
    const Q2 = { ...Q, id: 'q2', question_es: '¿Cuánto es 2 + 2?' };
    answer.mockResolvedValue({
      correct: true, correct_index: 1, explanation_es: 'Uno más uno es dos.', explanation_en: '',
      source: null, grade: 4, xp_earned: 10, combo: 1, user_elo: 1500, next_review: null,
      skill_mastery: { sk1: 0.45 }, session_accuracy: 1, next_question: Q2, next_selection_reason: null,
    });
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.keyDown(window, { key: '2' });
    await screen.findByText('Uno más uno es dos.');
    fireEvent.keyDown(window, { key: 'Enter' });
    await screen.findByText('¿Cuánto es 2 + 2?');
    expect(answer).toHaveBeenCalledTimes(1);

    vi.useFakeTimers();
    try {
      fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
      expect(screen.getByRole('alertdialog')).toBeInTheDocument();
      // 40 s con la confirmación abierta: sin pausa, el contador mandaría la
      // pregunta 2 en blanco a los 30.
      for (let i = 0; i < 40; i++) await act(async () => { vi.advanceTimersByTime(1000); });
      expect(answer).toHaveBeenCalledTimes(1);
    } finally {
      vi.useRealTimers();
    }
  });

  it('con las explicaciones de IA apagadas en Ajustes no aparece «¿Por qué?», y reportar sí', async () => {
    useAppStore.setState({ aiExplanations: false });
    try {
      render(<QuizScreen />);
      await screen.findByText('¿Cuánto es 1 + 1?');
      await effectsRun();
      fireEvent.keyDown(window, { key: '2' });
      await screen.findByText('Uno más uno es dos.');
      expect(screen.queryByRole('button', { name: '¿Por qué?' })).not.toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Reportar un problema con esta pregunta' })).toBeInTheDocument();
    } finally {
      useAppStore.setState({ aiExplanations: true });
    }
  });

  it('sin nada respondido, cerrar sale sin preguntar', async () => {
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument();
    expect(useAppStore.getState().currentScreen).toBe('home');
    expect(useAppStore.getState().hydrateFromApi).not.toHaveBeenCalled();
  });

  it('salir a mitad refresca el usuario: el XP ya está sumado en el servidor', async () => {
    const hydrate = useAppStore.getState().hydrateFromApi;
    render(<QuizScreen />);
    await screen.findByText('¿Cuánto es 1 + 1?');
    await effectsRun();
    fireEvent.keyDown(window, { key: '2' });
    await screen.findByText('Uno más uno es dos.');
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: 'Salir' }));
    expect(useAppStore.getState().currentScreen).toBe('home');
    expect(hydrate).toHaveBeenCalledTimes(1);
  });
});
