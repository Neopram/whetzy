/**
 * Hoy por dominios (2026-10-26). «Tu territorio» pintaba las 8 skills con más
 * dominio en tarjetas iguales: no distinguía bandas, no decía cuánto quedaba y
 * repetía Rutas. En su lugar, un resumen a la altura a la que el alumno decide:
 * los dominios del examen (certificación) o los módulos (aprendizaje), cada uno
 * con su banda en palabras (ADR-60), su evidencia y una sola acción. Desde
 * ADR-75 van en el detalle plegado de «Tu estado»: se despliega antes de mirar.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { HomeScreen } from '../pages/HomeScreen';
import { useAppStore } from '../stores/useAppStore';
import {
  content as contentApi, exams, gamification, progress as progressApi,
  type CurriculumModule, type CurriculumSkill, type DomainReadiness, type TrackRead,
} from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    progress: { ...actual.progress, dashboard: vi.fn(), decaying: vi.fn(), skills: vi.fn(), curriculum: vi.fn() },
    gamification: { ...actual.gamification, missions: vi.fn() },
    content: { ...actual.content, tracks: vi.fn() },
    exams: { ...actual.exams, certificationReadiness: vi.fn() },
  };
});

const mock = (fn: unknown) => fn as ReturnType<typeof vi.fn>;
const api = {
  dashboard: mock(progressApi.dashboard), decaying: mock(progressApi.decaying), skills: mock(progressApi.skills),
  curriculum: mock(progressApi.curriculum), missions: mock(gamification.missions),
  tracks: mock(contentApi.tracks), readiness: mock(exams.certificationReadiness),
};

const track = (over: Partial<TrackRead>): TrackRead => ({
  id: 'track01', name_es: 'Python Básico', name_en: 'Python Basics', order: 1, icon: '🐍', color: '#000',
  total_questions: 100, is_certification: false, cert_provider: null, exam_question_count: null, exam_duration_minutes: null,
  ...over,
});
const domain = (over: Partial<DomainReadiness>): DomainReadiness => ({
  domain_id: 'dom', name_es: 'Dominio', name_en: 'Domain', weight_pct: 50, p_known_mean: null,
  skills_assessed: 0, skills_total: 4, ready: false, answers: 0, correct: 0, practice_answers: 0, ...over,
});
const skill = (over: Partial<CurriculumSkill>): CurriculumSkill => ({
  skill_id: 's', name_es: 'Skill', name_en: 'Skill', order: 1, p_known: 0.3, mastered: false,
  attempts: 0, correct_count: 0, lesson_seen: false, ...over,
});
const mod = (over: Partial<CurriculumModule>): CurriculumModule => ({
  id: 'm', name_es: 'Módulo', name_en: 'Module', order: 1, description_es: '', description_en: '',
  min_mastery_to_unlock: 0.7, level: 1, average_mastery: 0, status: 'available', prerequisite_id: null,
  prerequisite_met: true, skills: [], ...over,
});

const startQuiz = vi.fn();
const startLesson = vi.fn();
const openDetail = async (_name?: string) => { await screen.findByRole('button', { name: /(Ocultar detalle|Hide detail)/ }); }; // desde 2026-11-02 «Tu estado» sale desplegado

beforeEach(async () => {
  vi.clearAllMocks();
  localStorage.clear();
  await i18n.changeLanguage('es');
  api.dashboard.mockReturnValue(new Promise(() => {}));
  api.decaying.mockReturnValue(new Promise(() => {}));
  api.missions.mockReturnValue(new Promise(() => {}));
  api.skills.mockResolvedValue([]);
  api.curriculum.mockReturnValue(new Promise(() => {}));
  api.readiness.mockReturnValue(new Promise(() => {}));
  useAppStore.setState((s) => ({ user: { ...s.user, language: 'es', targetCertificationId: null }, fxLevel: 3, startQuiz, startLesson }));
});
afterEach(cleanup);

describe('Hoy — por dominio (certificación activa)', () => {
  beforeEach(() => {
    useAppStore.setState({ activeTrackId: 'track08' });
    api.tracks.mockResolvedValue([track({ id: 'track08', name_es: 'AWS CLF', name_en: 'AWS CLF', is_certification: true, exam_question_count: 65, exam_duration_minutes: 90 })]);
    api.readiness.mockResolvedValue({
      track_id: 'track08', overall_p_known: 0.2,
      domains: [
        domain({ domain_id: 'd-light', name_es: 'Facturación', name_en: 'Billing', weight_pct: 12, answers: 20, correct: 15, practice_answers: 20, skills_assessed: 2, skills_total: 3 }),
        domain({ domain_id: 'd-heavy', name_es: 'Tecnología', name_en: 'Technology', weight_pct: 34 }),
      ],
    });
  });

  it('una fila por dominio, ordenada por peso, con banda, evidencia y peso; sin «Tu territorio»', async () => {
    render(<HomeScreen />);
    await openDetail();
    const section = await screen.findByRole('region', { name: 'Por dominio' });
    const rows = within(section).getAllByRole('listitem');
    expect(rows.map((r) => within(r).getByTestId('group-name').textContent)).toEqual(['Tecnología', 'Facturación']);
    expect(rows[0]).toHaveTextContent('34 % del examen');
    expect(rows[0]).toHaveTextContent('sin practicar');
    expect(rows[1]).toHaveTextContent('En desarrollo');
    expect(rows[1]).toHaveTextContent('20 respuestas · 15 aciertos');
    expect(rows[1]).toHaveTextContent('2 de 3 skills practicadas');
    expect(screen.queryByText('Tu territorio')).toBeNull();
    expect(screen.getByText('Tu estado')).toBeInTheDocument();
  });

  it('no eleva la banda ni la marca con respuestas de duelos sin práctica', async () => {
    api.readiness.mockResolvedValue({
      track_id: 'track08',
      overall_p_known: 0.9,
      domains: [
        domain({
          domain_id: 'd-duel', name_es: 'Dominio de duelos', name_en: 'Duel domain',
          weight_pct: 100, answers: 20, correct: 19, practice_answers: 0,
          skills_assessed: 1, skills_total: 1, ready: true,
        }),
      ],
    });
    render(<HomeScreen />);
    await openDetail();
    const section = await screen.findByRole('region', { name: 'Por dominio' });
    const row = within(section).getByRole('listitem');
    expect(row).toHaveAttribute('data-band', 'insufficient');
    expect(within(row).getByRole('img', {
      name: '20 respuestas · 19 aciertos · 7 respuestas de práctica más para obtener banda',
    })).toBeInTheDocument();
  });

  it('«Practicar» acota el quiz a ese dominio', async () => {
    render(<HomeScreen />);
    await openDetail();
    const section = await screen.findByRole('region', { name: 'Por dominio' });
    const heavy = within(section).getAllByRole('listitem')[0];
    fireEvent.click(within(heavy).getByRole('button', { name: 'Practicar' }));
    expect(startQuiz).toHaveBeenCalledWith('study', 10, { trackId: 'track08', domainId: 'd-heavy' });
  });

  it('la fila que subió de banda desde la última visita late una vez; con efectos 0, quieta', async () => {
    const userId = useAppStore.getState().user.id;
    localStorage.setItem(`whetzy_fx_bands_${userId}`, JSON.stringify({ 'd-light': 'insufficient' }));
    render(<HomeScreen />);
    await openDetail();
    let section = await screen.findByRole('region', { name: 'Por dominio' });
    let light = within(section).getAllByRole('listitem')[1];
    // La foto se compara en un efecto tras pintar las filas: se espera a él.
    await waitFor(() => expect(light).toHaveAttribute('data-band-up', 'true'));
    expect(light).toHaveAttribute('data-fx', 'pulse');
    cleanup();

    localStorage.setItem(`whetzy_fx_bands_${userId}`, JSON.stringify({ 'd-light': 'insufficient' }));
    useAppStore.setState({ fxLevel: 0 });
    render(<HomeScreen />);
    await openDetail();
    section = await screen.findByRole('region', { name: 'Por dominio' });
    light = within(section).getAllByRole('listitem')[1];
    await waitFor(() => expect(light).toHaveAttribute('data-band-up', 'true'));
    expect(light).not.toHaveAttribute('data-fx');
  });

  it('EN: rótulo y textos traducidos', async () => {
    await i18n.changeLanguage('en');
    useAppStore.setState((s) => ({ user: { ...s.user, language: 'en' } }));
    render(<HomeScreen />);
    await openDetail('Show detail');
    const section = await screen.findByRole('region', { name: 'By domain' });
    expect(within(section).getAllByRole('listitem')[0]).toHaveTextContent('Technology');
    expect(within(section).getAllByRole('button', { name: 'Practise' })).toHaveLength(2);
  });
});

describe('Hoy — por módulo (ruta de aprendizaje activa)', () => {
  beforeEach(() => {
    useAppStore.setState({ activeTrackId: 'track01' });
    api.tracks.mockResolvedValue([track({ id: 'track01' })]);
    api.curriculum.mockResolvedValue({
      track_id: 'track01', name_es: 'Python Básico', name_en: 'Python Basics', icon: '🐍', color: '#000', mastery_threshold: 0.7,
      modules: [
        mod({ id: 'm1', name_es: 'Variables', name_en: 'Variables', order: 1, skills: [
          skill({ skill_id: 's1', attempts: 10, correct_count: 8, lesson_seen: true }),
          skill({ skill_id: 's2', order: 2 }),
        ] }),
        mod({ id: 'm2', name_es: 'Bucles', name_en: 'Loops', order: 2, skills: [skill({ skill_id: 's3' })] }),
        mod({ id: 'm3', name_es: 'Funciones', name_en: 'Functions', order: 3, status: 'locked', prerequisite_id: 'm2', prerequisite_met: false, skills: [skill({ skill_id: 's4' })] }),
      ],
    });
  });

  it('una fila por módulo en su orden; el bloqueado dice su requisito y no tiene botón', async () => {
    render(<HomeScreen />);
    await openDetail();
    const section = await screen.findByRole('region', { name: 'Por módulo' });
    const rows = within(section).getAllByRole('listitem');
    expect(rows.map((r) => within(r).getByTestId('group-name').textContent)).toEqual(['Variables', 'Bucles', 'Funciones']);
    expect(rows[0]).toHaveTextContent('En desarrollo');
    expect(rows[0]).toHaveTextContent('10 respuestas · 8 aciertos');
    expect(rows[1]).toHaveTextContent('sin practicar');
    expect(rows[2]).toHaveTextContent('Se desbloquea al avanzar en Bucles');
    expect(within(rows[2]).queryByRole('button')).toBeNull();
  });

  it('«Practicar» acota al módulo; sin ninguna lección vista, «Empezar por la lección» abre la primera', async () => {
    render(<HomeScreen />);
    await openDetail();
    const section = await screen.findByRole('region', { name: 'Por módulo' });
    const rows = within(section).getAllByRole('listitem');
    fireEvent.click(within(rows[0]).getByRole('button', { name: 'Practicar' }));
    expect(startQuiz).toHaveBeenCalledWith('study', 10, { trackId: 'track01', moduleId: 'm1' });
    fireEvent.click(within(rows[1]).getByRole('button', { name: 'Empezar por la lección' }));
    expect(startLesson).toHaveBeenCalledWith('s3');
  });
});
