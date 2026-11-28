import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { TrackExamScreen } from '../pages/TrackExamScreen';
import { exams } from '../services/api';
import { useTimedExam } from '../hooks/useTimedExam';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    exams: {
      ...actual.exams,
      trackBlueprint: vi.fn(),
      testOutBlueprint: vi.fn(),
      startTrackExam: vi.fn(),
      startTestOut: vi.fn(),
      submitTrackExam: vi.fn(),
    },
  };
});

vi.mock('../hooks/useTimedExam', () => ({ useTimedExam: vi.fn() }));
vi.mock('../lib/screenHistory', () => ({ useBackGuard: vi.fn() }));
vi.mock('../lib/useStillMotion', () => ({ useStillMotion: () => true }));
vi.mock('../lib/feedbackFx', () => ({ emit: vi.fn() }));
vi.mock('../components/certificate/CertificateCard', () => ({
  CertificateCard: () => <div data-testid="certificate-card">Whetzy certificate</div>,
}));

const timed = useTimedExam as unknown as ReturnType<typeof vi.fn>;
const api = exams as unknown as Record<string, ReturnType<typeof vi.fn>>;
const start = vi.fn();

const CERTIFICATE = {
  code: 'cert-123',
  username: 'ana',
  track_id: 'track01',
  track_name_es: 'Python básico',
  track_name_en: 'Python basics',
  score_pct: 100,
  questions: 2,
  issued_at: '2026-11-28T10:00:00Z',
  revoked: false,
  is_certification: false,
};

const PASSED = {
  attempt_id: 'attempt-1',
  status: 'submitted',
  expired: false,
  report: {
    track_id: 'track01',
    module_id: null,
    kind: 'track_final',
    questions: 2,
    answered: 2,
    unanswered: 0,
    correct: 2,
    raw_pct: 100,
    pass_pct: 70,
    passed: true,
    per_skill: [
      { skill_id: 'sk01', name_es: 'Funciones', name_en: 'Functions', correct: 2, total: 2, pct: 100 },
    ],
    elapsed_seconds: 600,
    duration_minutes: 60,
    scoring_note_es: 'Resultado calculado con el criterio de Whetzy.',
    scoring_note_en: 'Scored using Whetzy criteria.',
  },
  certificate: CERTIFICATE,
  mastery_updated: {},
};

const FAILED_TEST_OUT = {
  ...PASSED,
  report: {
    ...PASSED.report,
    kind: 'test_out',
    passed: false,
    raw_pct: 40,
    correct: 1,
    scoring_note_es: 'Sigue practicando.',
    scoring_note_en: 'Keep practising.',
  },
  certificate: null,
  mastery_updated: {},
};

const intro = () => ({
  phase: 'intro',
  error: null,
  sitting: null,
  start,
  current: null,
  report: null,
  expired: false,
});

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  timed.mockReturnValue(intro());
  api.trackBlueprint.mockResolvedValue({
    track_id: 'track01', skills: 10, questions: 65, duration_minutes: 90, pass_pct: 70,
  });
  api.testOutBlueprint.mockResolvedValue({
    module_id: 'mod01', skills: 4, questions: 30, duration_minutes: 40, pass_pct: 80, available: true,
  });
  api.startTrackExam.mockResolvedValue({ attempt_id: 'attempt-1' });
  api.startTestOut.mockResolvedValue({ attempt_id: 'attempt-2' });
  api.submitTrackExam.mockResolvedValue(PASSED);
});
afterEach(cleanup);

describe('TrackExamScreen', () => {
  it('presenta los datos confirmados y delega el inicio del examen final al servidor', async () => {
    render(
      <TrackExamScreen
        kind="track_final"
        targetId="track01"
        questionCount={65}
        durationMinutes={90}
        passPct={70}
      />,
    );

    expect(await screen.findByRole('heading', { name: 'Examen final del curso' })).toBeInTheDocument();
    expect(screen.getByText('65 preguntas · 90 minutos · se aprueba con 70 %')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /EMPEZAR EXAMEN/ }));
    expect(start).toHaveBeenCalledOnce();

    const config = timed.mock.calls[0][0] as { start: () => Promise<unknown>; submit: (id: string, answers: Record<string, number>) => Promise<unknown> };
    await config.start();
    expect(api.startTrackExam).toHaveBeenCalledWith('track01');

    const submitted = await config.submit('attempt-1', { q1: 1 });
    expect(api.submitTrackExam).toHaveBeenCalledWith('attempt-1', { q1: 1 });
    expect(submitted).toEqual({ report: PASSED, expired: false });
  });

  it('consulta el blueprint de test-out cuando la pantalla no recibe cifras', async () => {
    render(
      <TrackExamScreen
        kind="test_out"
        targetId="mod01"
        questionCount={null}
        durationMinutes={null}
        passPct={null}
      />,
    );

    expect(await screen.findByRole('heading', { name: 'Saltarte este módulo' })).toBeInTheDocument();
    expect(await screen.findByText('30 preguntas · 40 minutos · se aprueba con 80 %')).toBeInTheDocument();
    expect(api.testOutBlueprint).toHaveBeenCalledWith('mod01');
    expect(api.trackBlueprint).not.toHaveBeenCalled();

    const config = timed.mock.calls[0][0] as { start: () => Promise<unknown> };
    await config.start();
    expect(api.startTestOut).toHaveBeenCalledWith('mod01');
  });

  it('presenta el resultado aprobado del examen final y su certificado', async () => {
    timed.mockReturnValue({
      ...intro(),
      phase: 'result',
      report: PASSED,
      expired: false,
    });

    render(
      <TrackExamScreen
        kind="track_final"
        targetId="track01"
        questionCount={65}
        durationMinutes={90}
        passPct={70}
        onExit={vi.fn()}
      />,
    );

    expect(await screen.findByRole('heading', { name: 'Aprobado' })).toBeInTheDocument();
    expect(screen.getByText('Tu resultado: 100 %')).toBeInTheDocument();
    expect(screen.getByText('Funciones')).toBeInTheDocument();
    expect(screen.getByTestId('certificate-card')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /VOLVER A INTENTARLO/ })).toBeInTheDocument();
  });

  it('un test-out no aprobado muestra ayuda y no emite certificado', async () => {
    timed.mockReturnValue({
      ...intro(),
      phase: 'result',
      report: FAILED_TEST_OUT,
      expired: false,
    });

    render(
      <TrackExamScreen
        kind="test_out"
        targetId="mod01"
        questionCount={30}
        durationMinutes={40}
        passPct={80}
      />,
    );

    expect(await screen.findByRole('heading', { name: 'Todavía no' })).toBeInTheDocument();
    expect(screen.getByText('No pasa nada: tu progreso se queda como estaba. Puedes cursar el módulo y volver cuando quieras.')).toBeInTheDocument();
    expect(screen.getByText('Saltarte un módulo no da certificado. El certificado es del examen final del curso.')).toBeInTheDocument();
    expect(screen.queryByTestId('certificate-card')).not.toBeInTheDocument();
  });

  it('marca con claridad un resultado entregado fuera de plazo', async () => {
    timed.mockReturnValue({
      ...intro(),
      phase: 'result',
      report: PASSED,
      expired: true,
    });

    render(
      <TrackExamScreen
        kind="track_final"
        targetId="track01"
        questionCount={65}
        durationMinutes={90}
        passPct={70}
      />,
    );

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Entregado fuera de plazo. Lo hemos corregido igual para que veas cómo te fue, pero no cuenta para el certificado.',
    );
  });
});
