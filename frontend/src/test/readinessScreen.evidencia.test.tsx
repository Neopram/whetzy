/**
 * ADR-80 (decisión B): Preparación con el mapa del examen (ancho = peso
 * oficial, relleno = respuestas de práctica hacia 7, color = banda), el anillo «Desbloquea
 * tu banda» y la marca de evidencia en cada dominio, con la palanca señalada.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { ReadinessScreen } from '../pages/ReadinessScreen';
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

// CLF-C02 (pesos de tracks.json) con las respuestas de la captura del dueño.
const dom = (id: string, name: string, weight: number, p: number, answers: number, correct: number) => ({
  domain_id: id, name_es: name, name_en: `${name} EN`, weight_pct: weight, p_known_mean: p,
  skills_assessed: 1, skills_total: 3, ready: false, answers, correct, practice_answers: answers,
});

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  readiness.mockResolvedValue({
    track_id: 'track08', overall_p_known: 0.4,
    domains: [
      dom('d1', 'Conceptos de la nube', 24, 0.52, 43, 17),
      dom('d2', 'Seguridad y cumplimiento', 30, 0.31, 4, 2),
      dom('d3', 'Tecnología y servicios de la nube', 34, 0.24, 4, 1), // 34 × 0,51 = 17,3 ← palanca
      dom('d4', 'Facturación, precios y soporte', 12, 0.3, 3, 1),
    ],
  });
  tracks.mockResolvedValue([{
    id: 'track08', name_es: 'AWS Cloud Practitioner', name_en: 'AWS Cloud Practitioner', order: 8, icon: 'x', color: '#000', total_questions: 400,
    is_certification: true, cert_provider: 'AWS', exam_question_count: 65, exam_duration_minutes: 90,
  }]);
});
afterEach(cleanup);

describe('Preparación con evidencia (ADR-80)', () => {
  it('el mapa va por peso, el relleno por respuestas y el color por banda; el anillo cuenta lo que falta', async () => {
    render(<ReadinessScreen trackId="track08" onExit={() => {}} />);
    const map = await screen.findByTestId('exam-map');
    const segs = [...map.children] as HTMLElement[];
    // Ordenados por peso, como la lista.
    expect(segs.map((s) => s.style.flexGrow)).toEqual(['34', '30', '24', '12']);
    expect(segs.map((s) => s.dataset.band)).toEqual(['insufficient', 'insufficient', 'developing', 'insufficient']);
    // 3 + 3 + 4 = 10 respuestas de práctica faltan en los tres dominios sin banda.
    expect(screen.getByTestId('readiness-unlock')).toHaveTextContent('10 respuestas de práctica más en los dominios sin banda');
    // Ningún número del modelo (0,52 → «52 %») a la vista; los pesos sí.
    expect(document.body.textContent).not.toMatch(/\b(52|31|24|30) ?% del modelo|\b52 ?%/);
    expect(screen.getByText('34 % del examen')).toBeInTheDocument();
  });

  it('cada dominio lleva su marca; la palanca lleva su etiqueta', async () => {
    render(<ReadinessScreen trackId="track08" onExit={() => {}} />);
    const rows = await screen.findAllByRole('listitem');
    expect(within(rows[0]).getByRole('img', { name: '4 respuestas · 1 acierto · 3 respuestas de práctica más para obtener banda' })).toBeInTheDocument();
    expect(within(rows[0]).getByTestId('lever-tag')).toHaveTextContent('Palanca');
    expect(within(rows[2]).getByRole('img', { name: '43 respuestas · 17 aciertos' })).toHaveAttribute('data-band', 'developing');
    expect(screen.getAllByTestId('lever-tag')).toHaveLength(1);
  });

  it('con banda en todos los dominios el anillo lo dice', async () => {
    readiness.mockResolvedValue({
      track_id: 'track08', overall_p_known: 0.8,
      domains: [{ ...dom('d1', 'Uno', 60, 0.9, 12, 10), ready: true }, { ...dom('d2', 'Dos', 40, 0.8, 7, 5) }],
    });
    render(<ReadinessScreen trackId="track08" onExit={() => {}} />);
    expect(await screen.findByTestId('readiness-unlock')).toHaveTextContent('Todos los dominios tienen banda');
  });
});
