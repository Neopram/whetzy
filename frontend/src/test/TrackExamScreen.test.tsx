import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ComponentProps } from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import '../i18n';
import i18n from '../i18n';
import { TrackExamScreen } from '../pages/TrackExamScreen';
import { exams } from '../services/api';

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

vi.mock('../components/certificate/CertificateCard', () => ({
  CertificateCard: ({ certificate }: { certificate: { code: string } }) =>
    <section aria-label="certificate">Certificate {certificate.code}</section>,
}));

vi.mock('../lib/screenHistory', () => ({ useBackGuard: vi.fn() }));
vi.mock('../lib/useStillMotion', () => ({ useStillMotion: () => true }));
vi.mock('../lib/feedbackFx', () => ({ emit: vi.fn() }));

const api = exams as unknown as Record<string, ReturnType<typeof vi.fn>>;
const question = {
  id: 'q1',
  skill_id: 'sk090101',
  type: 'mcq' as const,
  difficulty_tier: 'easy' as const,
  correct_answer_es: null,
  correct_answer_en: null,
  expected_time_ms: 30000,
  question_es: '¿Qué instrucción crea una lista?',
  question_en: 'Which statement creates a list?',
  options_es: ['list()', 'dict()', 'set()'],
  options_en: ['list()', 'dict()', 'set()'],
};

const started = {
  attempt_id: 'attempt-123',
  track_id: 'track09',
  module_id: null,
  kind: 'track_final' as const,
  duration_minutes: 45,
  pass_pct: 70,
  started_at: new Date().toISOString(),
  expires_at: new Date(Date.now() + 45 * 60_000).toISOString(),
  questions: [question],
};

const certificate = {
  code: 'WHT-ABC123',
  username: 'ana',
  track_id: 'track09',
  track_name_es: 'Python Institute PCEP',
  track_name_en: 'Python Institute PCEP',
  score_pct: 90,
  questions: 10,
  issued_at: '2026-11-28T10:00:00Z',
  revoked: false,
  is_certification: false,
};

const report = (passed: boolean) => ({
  track_id: 'track09',
  module_id: null,
  kind: 'track_final',
  questions: 10,
  answered: 9,
  unanswered: 1,
  correct: passed ? 9 : 5,
  raw_pct: passed ? 90 : 50,
  pass_pct: 70,
  passed,
  per_skill: [{
    skill_id: 'sk090101',
    name_es: 'Tipos de datos',
    name_en: 'Data types',
    correct: passed ? 4 : 2,
    total: 5,
    pct: passed ? 80 : 40,
  }],
  elapsed_seconds: 185,
  duration_minutes: 45,
  scoring_note_es: 'La puntuación refleja las respuestas registradas.',
  scoring_note_en: 'The score reflects recorded answers.',
});

function renderFinal(overrides: Partial<ComponentProps<typeof TrackExamScreen>> = {}) {
  return render(
    <TrackExamScreen
      kind="track_final"
      targetId="track09"
      questionCount={10}
      durationMinutes={45}
      passPct={70}
      onExit={vi.fn()}
      {...overrides}
    />,
  );
}

async function startSitting(startName: RegExp = /EMPEZAR EXAMEN/i) {
  fireEvent.click(screen.getByRole('button', { name: startName }));
  await screen.findByText('¿Qué instrucción crea una lista?');
}

async function answerAndSubmit() {
  fireEvent.click(screen.getByRole('radio', { name: /list\(\)/ }));
  fireEvent.click(screen.getByRole('button', { name: /entregar|finalizar|finish|submit/i }));
}

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
});
afterEach(cleanup);

describe('TrackExamScreen — examen final y test-out', () => {
  it('pide el blueprint cuando no recibe cifras y usa el endpoint del track', async () => {
    api.trackBlueprint.mockResolvedValue({
      track_id: 'track09', skills: 8, questions: 10, duration_minutes: 45, pass_pct: 70,
    });
    api.startTrackExam.mockRejectedValue(new Error('offline'));

    renderFinal({ questionCount: null, durationMinutes: null, passPct: null });
    await waitFor(() => expect(api.trackBlueprint).toHaveBeenCalledWith('track09'));
    fireEvent.click(screen.getByRole('button', { name: /EMPEZAR EXAMEN/i }));
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(api.startTrackExam).toHaveBeenCalledWith('track09');
  });

  it('un examen final aprobado muestra habilidades y el certificado devuelto por el servidor', async () => {
    api.startTrackExam.mockResolvedValue(started);
    api.submitTrackExam.mockResolvedValue({
      attempt_id: 'attempt-123',
      status: 'submitted',
      expired: false,
      report: report(true),
      certificate,
      mastery_updated: {},
    });

    renderFinal();
    await startSitting();
    await answerAndSubmit();

    expect(await screen.findByText(/APROBADO|Aprobado/i)).toBeInTheDocument();
    expect(screen.getByText('Tipos de datos')).toBeInTheDocument();
    expect(screen.getByRole('progressbar', { name: 'Tipos de datos' })).toHaveAttribute('aria-valuenow', '80');
    expect(screen.getByRole('region', { name: 'certificate' })).toHaveTextContent('WHT-ABC123');
    expect(api.startTrackExam).toHaveBeenCalledWith('track09');
    expect(api.startTestOut).not.toHaveBeenCalled();
    expect(api.submitTrackExam).toHaveBeenCalledWith('attempt-123', { q1: 0 });
  });

  it('un examen final suspendido no muestra un certificado aunque la API no devolviera uno', async () => {
    api.startTrackExam.mockResolvedValue(started);
    api.submitTrackExam.mockResolvedValue({
      attempt_id: 'attempt-123',
      status: 'submitted',
      expired: false,
      report: report(false),
      certificate: null,
      mastery_updated: {},
    });

    renderFinal();
    await startSitting();
    await answerAndSubmit();

    expect(await screen.findByText(/NO APROBADO|Suspendido|No aprobado/i)).toBeInTheDocument();
    expect(screen.getByText('Tipos de datos')).toBeInTheDocument();
    expect(screen.queryByRole('region', { name: 'certificate' })).toBeNull();
    expect(screen.getByRole('button', { name: /VOLVER A INTENTARLO|reintentar|retry/i })).toBeInTheDocument();
  });

  it('un test-out usa sus endpoints, mueve solo la evidencia devuelta y no emite certificado', async () => {
    api.testOutBlueprint.mockResolvedValue({
      module_id: 'mod0901', skills: 3, questions: 8, duration_minutes: 20, pass_pct: 80, available: true,
    });
    api.startTestOut.mockResolvedValue({
      ...started,
      kind: 'test_out',
      module_id: 'mod0901',
    });
    api.submitTrackExam.mockResolvedValue({
      attempt_id: 'attempt-123',
      status: 'submitted',
      expired: false,
      report: { ...report(true), kind: 'test_out', module_id: 'mod0901' },
      certificate: null,
      mastery_updated: { sk090101: 0.91, sk090102: 0.88 },
    });

    render(
      <TrackExamScreen
        kind="test_out"
        targetId="mod0901"
        questionCount={null}
        durationMinutes={null}
        passPct={null}
      />,
    );
    await waitFor(() => expect(api.testOutBlueprint).toHaveBeenCalledWith('mod0901'));
    fireEvent.click(screen.getByRole('button', { name: /INTENTAR LA PRUEBA/i }));
    await screen.findByText('¿Qué instrucción crea una lista?');
    await answerAndSubmit();

    expect(await screen.findByText(/Módulo superado/i)).toBeInTheDocument();
    expect(api.startTestOut).toHaveBeenCalledWith('mod0901');
    expect(api.startTrackExam).not.toHaveBeenCalled();
    expect(screen.getByText(/2 habilidades|2 skills/i)).toBeInTheDocument();
    expect(screen.queryByRole('region', { name: 'certificate' })).toBeNull();
  });

  it('un test-out expirado muestra el estado de plazo y no emite certificado', async () => {
    api.startTestOut.mockResolvedValue({ ...started, kind: 'test_out', module_id: 'mod0901' });
    api.submitTrackExam.mockResolvedValue({
      attempt_id: 'attempt-123',
      status: 'submitted',
      expired: true,
      report: { ...report(false), kind: 'test_out', module_id: 'mod0901' },
      certificate: null,
      mastery_updated: {},
    });

    render(
      <TrackExamScreen
        kind="test_out"
        targetId="mod0901"
        questionCount={8}
        durationMinutes={20}
        passPct={80}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: /INTENTAR LA PRUEBA/i }));
    await screen.findByText('¿Qué instrucción crea una lista?');
    await answerAndSubmit();

    expect(await screen.findByRole('status')).toBeInTheDocument();
    expect(screen.queryByRole('region', { name: 'certificate' })).toBeNull();
    expect(screen.getByText('Tipos de datos')).toBeInTheDocument();
  });

  it('no inventa formato si falla la consulta del blueprint', async () => {
    api.testOutBlueprint.mockRejectedValue(new Error('offline'));
    render(
      <TrackExamScreen
        kind="test_out"
        targetId="mod0901"
        questionCount={null}
        durationMinutes={null}
        passPct={null}
      />,
    );
    await waitFor(() => expect(api.testOutBlueprint).toHaveBeenCalledWith('mod0901'));
    expect(screen.queryByText(/8 preguntas|20 minutos|80 %/i)).toBeNull();
  });

  it('muestra la pregunta en el idioma seleccionado', async () => {
    await i18n.changeLanguage('en');
    api.startTrackExam.mockResolvedValue(started);
    renderFinal();
    await startSitting(/START EXAM/i);
    expect(screen.getByText('Which statement creates a list?')).toBeInTheDocument();
    expect(screen.queryByText('¿Qué instrucción crea una lista?')).toBeNull();
  });
});
