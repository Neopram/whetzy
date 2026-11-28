/**
 * Preparación (design/v2, brief-msg2 §E): dominios ordenados por peso, la
 * «mayor palanca» es el dominio no listo con más peso × lo que le falta al
 * 75 %, y el simulacro sale con el formato de la ruta (antes caía en 65
 * preguntas / 90 min también en PCEP, que son 30 / 40).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { ReadinessScreen } from '../pages/ReadinessScreen';
import { useAppStore } from '../stores/useAppStore';
import { exams, content } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    exams: { ...actual.exams, certificationReadiness: vi.fn() },
    content: { ...actual.content, tracks: vi.fn() },
  };
});

const readiness = exams.certificationReadiness as unknown as ReturnType<typeof vi.fn>;
const tracks = content.tracks as unknown as ReturnType<typeof vi.fn>;

const dom = (id: string, name: string, weight: number, p: number, ready = false) => ({
  domain_id: id, name_es: name, name_en: name, weight_pct: weight, p_known_mean: p,
  skills_assessed: 1, skills_total: 3, ready, answers: 0, correct: 0, practice_answers: 0,
});

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  readiness.mockResolvedValue({
    track_id: 'track09',
    overall_p_known: 0.42,
    domains: [
      dom('d1', 'Ligero a cero', 10, 0.0),       // 10 × 0.75 = 7.5
      dom('d2', 'Pesado casi listo', 40, 0.7),   // 40 × 0.05 = 2   (el más pesado, no la palanca)
      dom('d3', 'Medio y listo', 30, 0.9, true), // listo: no cuenta
      dom('d4', 'Medio a cero', 20, 0.0),        // 20 × 0.75 = 15  ← palanca
    ],
  });
  tracks.mockResolvedValue([{
    id: 'track09', name_es: 'PCEP', name_en: 'PCEP', order: 9, icon: '🐍', color: '#000', total_questions: 267,
    is_certification: true, cert_provider: 'Python Institute', exam_question_count: 30, exam_duration_minutes: 40,
  }]);
});
afterEach(cleanup);

describe('ReadinessScreen v2', () => {
  it('ADR-80: el mapa del examen dice cada dominio con su peso oficial y su estado, sin porcentajes del modelo', async () => {
    readiness.mockResolvedValue({
      track_id: 'track09', overall_p_known: 0.42,
      domains: [
        { ...dom('d1', 'Uno', 35, 0.9, true), answers: 12, correct: 11, practice_answers: 12 },
        { ...dom('d2', 'Dos', 30, 0.5), answers: 9, correct: 5, practice_answers: 9 },
        { ...dom('d3', 'Tres', 25, 0.4), answers: 8, correct: 4, practice_answers: 8 },
        { ...dom('d4', 'Cuatro', 10, 0.0), answers: 2, correct: 1, practice_answers: 2 },
      ],
    });
    render(<ReadinessScreen trackId="track09" onExit={() => {}} />);
    // Ordenados por peso, como la lista: el mapa y las filas dicen lo mismo.
    const map = await screen.findByRole('img', {
      name: 'Uno 35 % del examen · Fuerte · Dos 30 % del examen · En desarrollo · Tres 25 % del examen · En desarrollo · Cuatro 10 % del examen · Evidencia insuficiente',
    });
    expect(map.closest('section')).toHaveTextContent(i18n.t('producto:readiness.domainsByBand'));
    expect(screen.queryByText(/\b(90|50|40) ?%/)).toBeNull();
    // Faltan 5 respuestas de práctica en «Cuatro» (2 de 7) para que todos tengan banda.
    expect(screen.getByTestId('readiness-unlock')).toHaveTextContent('5 respuestas de práctica más en los dominios sin banda');
    // 52.6a: el anillo es una cuenta (23 de 28 respuestas hacia banda), con su nombre.
    const ring = screen.getByRole('img', { name: 'Desbloquea tu banda: 5 respuestas de práctica más en los dominios sin banda' });
    const [hecho, total] = ring.querySelectorAll('circle')[1].getAttribute('stroke-dasharray')!.split(' ').map(Number);
    expect(hecho / total).toBeCloseTo(23 / 28, 5);
    // 52.3.4: el veredicto es la única pieza de foco; el mapa queda fuera de ella.
    const focos = document.querySelectorAll('[data-focus]');
    expect(focos).toHaveLength(1);
    expect(focos[0]).toContainElement(screen.getByTestId('readiness-band'));
    expect(focos[0]).not.toContainElement(map);
  });

  it('duelos y placement no desbloquean la banda ni rellenan el mapa de práctica', async () => {
    readiness.mockResolvedValue({
      track_id: 'track09',
      overall_p_known: 0.9,
      domains: [
        { ...dom('d1', 'Dominio con solo duelos', 60, 0.9, true), answers: 20, correct: 19, practice_answers: 0 },
        { ...dom('d2', 'Dominio practicado', 40, 0.9, true), answers: 7, correct: 6, practice_answers: 7 },
      ],
    });
    render(<ReadinessScreen trackId="track09" onExit={() => {}} />);
    expect(await screen.findByTestId('readiness-band')).toHaveTextContent('Evidencia insuficiente');
    expect(screen.getByTestId('readiness-unlock')).toHaveTextContent('7 respuestas de práctica más');
    const map = await screen.findByTestId('exam-map');
    const segments = [...map.children] as HTMLElement[];
    expect(segments[0].dataset.band).toBe('insufficient');
    expect(segments[0].dataset.empty).toBe('');
    expect(segments[0].querySelector('[class*="fill"]')).toHaveStyle({ height: '0%' });
    expect(segments[1].dataset.band).toBe('strong');
    expect(segments[1].querySelector('[class*="fill"]')).toHaveStyle({ height: '100%' });
    // The visible marks still include every source, as requested by H.65.
    expect(document.body).toHaveTextContent('20 respuestas · 19 aciertos');
    expect(screen.getByRole('img', { name: '20 respuestas · 19 aciertos · 7 respuestas de práctica más para obtener banda' })).toBeInTheDocument();
  });

  it('ordena por peso y elige como palanca el dominio con más peso × lo que falta', async () => {
    render(<ReadinessScreen trackId="track09" onExit={() => {}} />);
    const lever = await screen.findByRole('region', { name: 'Tu mayor palanca' });
    expect(within(lever).getByText(/Medio a cero: vale el 20 % del examen y su estado es «Evidencia insuficiente»/)).toBeInTheDocument();

    const names = screen.getAllByRole('listitem').map((li) => li.querySelector('span')?.textContent);
    expect(names).toEqual(['Pesado casi listo', 'Medio y listo', 'Medio a cero', 'Ligero a cero']);
  });

  it('ADR-60: sin nada practicado dice «Evidencia insuficiente», nunca un % del modelo', async () => {
    readiness.mockResolvedValue({
      track_id: 'track09', overall_p_known: 0.1,
      domains: [{ ...dom('d1', 'Uno', 60, 0.1), skills_assessed: 0 }, { ...dom('d2', 'Dos', 40, 0.1), skills_assessed: 0 }],
    });
    render(<ReadinessScreen trackId="track09" onExit={() => {}} />);
    expect(await screen.findByTestId('readiness-band')).toHaveTextContent('Evidencia insuficiente');
    expect(screen.getAllByText('sin practicar')).toHaveLength(2);
    expect(document.body.textContent).not.toMatch(/10 ?%/);
  });

  it('ADR-60: con evidencia en todos los dominios y todos listos dice «Fuerte», con sus cifras', async () => {
    readiness.mockResolvedValue({
      track_id: 'track09', overall_p_known: 0.84,
      domains: [
        { ...dom('d1', 'Uno', 60, 0.84, true), answers: 12, correct: 10, practice_answers: 12 },
        { ...dom('d2', 'Dos', 40, 0.84, true), answers: 8, correct: 7, practice_answers: 8 },
      ],
    });
    render(<ReadinessScreen trackId="track09" onExit={() => {}} />);
    expect(await screen.findByTestId('readiness-band')).toHaveTextContent('Fuerte');
    expect(screen.getByText(/20 respuestas · 17 aciertos/)).toBeInTheDocument();
    // «Knowledge 84 %» es justo lo que ADR-60 prohíbe.
    expect(document.body.textContent).not.toMatch(/84 ?%/);
  });

  it('ADR-60: un dominio con menos de 7 respuestas basta para pedir más evidencia', async () => {
    readiness.mockResolvedValue({
      track_id: 'track09', overall_p_known: 0.9,
      domains: [
        { ...dom('d1', 'Uno', 60, 0.9, true), answers: 30, correct: 28, practice_answers: 30 },
        { ...dom('d2', 'Dos', 40, 0.9, true), answers: 6, correct: 6, practice_answers: 6 },
      ],
    });
    render(<ReadinessScreen trackId="track09" onExit={() => {}} />);
    expect(await screen.findByTestId('readiness-band')).toHaveTextContent('Evidencia insuficiente');
  });

  it('el simulacro usa el formato de la ruta, no 65 / 90', async () => {
    const startMockExam = vi.fn();
    useAppStore.setState({ startMockExam });
    render(<ReadinessScreen trackId="track09" onExit={() => {}} />);
    const btn = await screen.findByRole('button', { name: /Hacer simulacro ahora/ });
    await within(btn).findByText('30 preguntas · 40 minutos');
    fireEvent.click(btn);
    expect(startMockExam).toHaveBeenCalledWith('track09', 30, 40);
  });

  // ADR-76: el nombre de la certificación es de su titular y Whetzy no la emite.
  it('dice que PCEP es marca de su titular y que Whetzy no está afiliada a Python Institute', async () => {
    render(<ReadinessScreen trackId="track09" onExit={() => {}} />);
    expect(await screen.findByText(
      'PCEP es una marca de su titular. Whetzy no está afiliada a Python Institute ni emite la certificación oficial: solo la emite Python Institute, con su propio examen.',
    )).toBeInTheDocument();
  });
});
