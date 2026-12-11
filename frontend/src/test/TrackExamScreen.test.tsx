import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import type { ComponentProps } from 'react';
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
  question_es: '¿Qué instrucción crea una lista?',
  question_en: 'Which statement creates a list?',
  options_es: ['list()', 'dict()', 'set()'],
  options_en: ['list()', 'dict()', 'set()'],
  correct_answer_es: null,
  correct_answer_en: null,
  expected_time_ms: 30_000,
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

async function startSitting(kind: 'track_final' | 'test_out' = 'track_final') {
  fireEvent.click(screen.getByRole('button', {
    name: kind === 'test_out' ? 'INTENTAR LA PRUEBA' : 'EMPEZAR EXAMEN',
  }));
  await screen.findByText('¿Qué instrucción crea una lista?');
}

async function answerAndSubmit() {
  fireEvent.click(screen.getByRole('radio', { name: /list\(\)/ }));
  fireEvent.click(screen.getByRole('button', { name: 'ENTREGAR' }));
}

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
});
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

describe('TrackExamScreen — examen final y test-out', () => {
  it('consulta el blueprint si no recibe cifras y no inventa el formato', async () => {
    api.trackBlueprint.mockResolvedValue({
      track_id: 'track09',
      skills: 8,
      questions: 10,
      duration_minutes: 45,
      pass_pct: 70,
    });
    api.startTrackExam.mockRejectedValue(new Error('offline'));

    renderFinal({ questionCount: null, durationMinutes: null, passPct: null });
    await waitFor(() => expect(api.trackBlueprint).toHaveBeenCalledWith('track09'));
    expect(await screen.findByText(/10 preguntas · 45 minutos/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EMPEZAR EXAMEN' }));
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(api.startTrackExam).toHaveBeenCalledWith('track09');
  });

  it('un examen final aprobado muestra skill report y el certificado devuelto por el servidor', async () => {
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

    expect(await screen.findByText('Aprobado')).toBeInTheDocument();
    expect(screen.getByText('Tipos de datos')).toBeInTheDocument();
    expect(screen.getByRole('progressbar', { name: 'Tipos de datos' })).toHaveAttribute('aria-valuenow', '80');
    expect(screen.getByRole('region', { name: 'certificate' })).toHaveTextContent('WHT-ABC123');
    expect(api.startTrackExam).toHaveBeenCalledWith('track09');
    expect(api.startTestOut).not.toHaveBeenCalled();
    expect(api.submitTrackExam).toHaveBeenCalledWith('attempt-123', { q1: 0 });
  });

  it('un examen final no aprobado no enseña certificado y permite repetir', async () => {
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

    expect(await screen.findByText('No aprobado')).toBeInTheDocument();
    expect(screen.queryByRole('region', { name: 'certificate' })).toBeNull();
    expect(screen.getByRole('button', { name: 'VOLVER A INTENTARLO' })).toBeInTheDocument();
  });

  it('un test-out usa sus endpoints, actualiza solo las skills devueltas y no emite certificado', async () => {
    api.testOutBlueprint.mockResolvedValue({
      module_id: 'mod0901',
      skills: 3,
      questions: 8,
      duration_minutes: 20,
      pass_pct: 80,
      available: true,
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
    await startSitting('test_out');
    await answerAndSubmit();

    expect(await screen.findByText('Módulo superado')).toBeInTheDocument();
    expect(screen.getByText('Dominio actualizado en 2 skills')).toBeInTheDocument();
    expect(screen.getByText(/no da certificado/i)).toBeInTheDocument();
    expect(api.startTestOut).toHaveBeenCalledWith('mod0901');
    expect(api.startTrackExam).not.toHaveBeenCalled();
    expect(screen.queryByRole('region', { name: 'certificate' })).toBeNull();
  });

  it('un test-out fallido y expirado informa del plazo sin certificar', async () => {
    api.startTestOut.mockResolvedValue({
      ...started,
      kind: 'test_out',
      module_id: 'mod0901',
    });
    api.submitTrackExam.mockResolvedValue({
      attempt_id: 'attempt-123',
      status: 'submitted',
      expired: true,
      report: {
        ...report(false),
        kind: 'test_out',
        module_id: 'mod0901',
      },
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
    await startSitting('test_out');
    await answerAndSubmit();

    expect(await screen.findByText('Todavía no')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(/Entregado fuera de plazo/);
    expect(screen.queryByRole('region', { name: 'certificate' })).toBeNull();
    expect(screen.getByText('Tipos de datos')).toBeInTheDocument();
  });

  it('si falla el blueprint no muestra cifras inventadas', async () => {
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
    expect(screen.queryByText(/8 preguntas · 20 minutos/)).toBeNull();
    expect(screen.queryByText(/80 %/)).toBeNull();
  });

  it('muestra la pregunta en el idioma seleccionado', async () => {
    await i18n.changeLanguage('en');
    api.startTrackExam.mockResolvedValue(started);
    renderFinal();
    fireEvent.click(screen.getByRole('button', { name: 'START EXAM' }));
    await screen.findByText('Which statement creates a list?');
    expect(screen.queryByText('¿Qué instrucción crea una lista?')).toBeNull();
  });
});
