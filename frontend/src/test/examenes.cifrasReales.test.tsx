/**
 * 34.6 (verificador adversario, 2026-10-25): Simulacro y Examen de ruta pintaban
 * cifras que no eran las del examen. El store traía por defecto 65 preguntas ·
 * 90 min y 20 · 30 min · 70 %, y bastaba con entrar sin ellas (Preparación sin
 * formato del track, o cualquier entrada directa) para que se vieran como si
 * fueran del track: track09 es 30 · 40 y el final de track01, 50 · 75 · 70.
 * Sin cifras del track no se inventa ninguna; el Examen de ruta pide las suyas
 * al backend (`/exams/track/{id}/blueprint`).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { MockExamScreen } from '../pages/MockExamScreen';
import { TrackExamScreen } from '../pages/TrackExamScreen';
import { useAppStore } from '../stores/useAppStore';
import { exams } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    exams: {
      ...actual.exams, certificationAccess: vi.fn(), trackBlueprint: vi.fn(), testOutBlueprint: vi.fn(),
    },
  };
});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

beforeEach(async () => {
  vi.clearAllMocks();
  m(exams.certificationAccess).mockResolvedValue({ available: false, can_start: false });
  await i18n.changeLanguage('es');
});
afterEach(cleanup);

describe('el store no trae cifras de examen inventadas', () => {
  it('por defecto, y al abrir el simulacro sin formato, no hay ni preguntas ni minutos', () => {
    const s = useAppStore.getState();
    expect([s.mockExamQuestionCount, s.mockExamDurationMinutes]).toEqual([null, null]);
    expect([s.trackExamQuestionCount, s.trackExamDurationMinutes, s.trackExamPassPct]).toEqual([null, null, null]);
    s.startMockExam('track09');
    const after = useAppStore.getState();
    expect([after.mockExamQuestionCount, after.mockExamDurationMinutes]).toEqual([null, null]);
  });
});

describe('Simulacro', () => {
  it('sin formato del track no pinta cifras', () => {
    render(<MockExamScreen trackId="track09" questionCount={null} durationMinutes={null} />);
    expect(screen.queryByText(/preguntas ·/)).toBeNull();
    expect(screen.queryByText(/65|null/)).toBeNull();
  });

  it('con el formato del track, pinta ese', () => {
    render(<MockExamScreen trackId="track09" questionCount={30} durationMinutes={40} />);
    expect(screen.getByText(/30 preguntas · 40 minutos/)).toBeInTheDocument();
  });
});

describe('Examen de ruta', () => {
  it('sin cifras, las pide al backend y pinta las suyas', async () => {
    m(exams.trackBlueprint).mockResolvedValue({ track_id: 'track01', skills: 52, questions: 50, duration_minutes: 75, pass_pct: 70 });
    render(<TrackExamScreen kind="track_final" targetId="track01" questionCount={null} durationMinutes={null} passPct={null} />);
    expect(screen.queryByText(/20 preguntas/)).toBeNull();
    expect(await screen.findByText(/50 preguntas · 75 minutos/)).toBeInTheDocument();
    expect(exams.trackBlueprint).toHaveBeenCalledWith('track01');
  });

  it('con cifras ya dadas, no vuelve a pedirlas', () => {
    render(<TrackExamScreen kind="track_final" targetId="track01" questionCount={50} durationMinutes={75} passPct={70} />);
    expect(screen.getByText(/50 preguntas · 75 minutos/)).toBeInTheDocument();
    expect(exams.trackBlueprint).not.toHaveBeenCalled();
  });
});
