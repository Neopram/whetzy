/**
 * ADR-75 (2026-10-26): Hoy con una sola acción. «Hoy toca» decide (repaso →
 * palanca → lección → práctica), «Tu estado» sale plegado en una línea y el
 * detalle (barra de bandas y filas por dominio) se despliega; racha y misiones
 * van en una tira. Fuera: «Tu mayor palanca» como tarjeta, «Repaso pendiente»,
 * «Otras rutas en curso» y «Herramientas».
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { HomeScreen } from '../pages/HomeScreen';
import { useAppStore } from '../stores/useAppStore';
import {
  content as contentApi,
  exams,
  gamification,
  progress as progressApi,
  type CertificationReadiness,
  type CurriculumResponse,
  type DomainReadiness,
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

const dashboard = progressApi.dashboard as unknown as ReturnType<typeof vi.fn>;
const decaying = progressApi.decaying as unknown as ReturnType<typeof vi.fn>;
const skills = progressApi.skills as unknown as ReturnType<typeof vi.fn>;
const curriculum = progressApi.curriculum as unknown as ReturnType<typeof vi.fn>;
const missions = gamification.missions as unknown as ReturnType<typeof vi.fn>;
const tracks = contentApi.tracks as unknown as ReturnType<typeof vi.fn>;
const readiness = exams.certificationReadiness as unknown as ReturnType<typeof vi.fn>;

const dash = (reviewsDue: number) => ({
  level: 1, total_xp: 0, current_streak: 4, max_streak: 9, streak_freeze_available: 1,
  last_active: null, reviews_due: reviewsDue, total_sessions: 0, total_questions_answered: 0, overall_accuracy: 0,
  tracks: [
    { track_id: 'track_cert', name_es: 'Cert', name_en: 'Cert', icon: 'x', color: '#000', average_mastery: 0.4, skills_mastered: 3, total_skills: 10 },
    { track_id: 'track_py', name_es: 'Python', name_en: 'Python', icon: 'x', color: '#000', average_mastery: 0.2, skills_mastered: 2, total_skills: 32 },
  ],
});

const dom = (id: string, name: string, weight: number, mean: number | null, ready = false, answers = 0): DomainReadiness =>
  ({
    domain_id: id, name_es: name, name_en: name, weight_pct: weight, p_known_mean: mean, ready,
    skills_assessed: 1, skills_total: 3, answers, correct: 0, practice_answers: answers,
  }) as unknown as DomainReadiness;

const track = (id: string, isCert: boolean) =>
  ({ id, name_es: id, name_en: id, is_certification: isCert, icon: 'x', color: '#000', order: 1 });

const readinessWithLever = {
  track_id: 'track_cert',
  domains: [dom('d1', 'Pesado casi listo', 40, 0.7, false, 12), dom('d2', 'Medio a cero', 20, 0), dom('d3', 'Ya listo', 40, 0.9, true)],
  overall_p_known: 0.5,
} as CertificationReadiness;

const skillRow = (id: string, order: number, lessonSeen: boolean, attempts = 0) =>
  ({ skill_id: id, name_es: `Skill ${id}`, name_en: `Skill ${id}`, order, p_known: 0.5, mastered: false, attempts, correct_count: 0, lesson_seen: lessonSeen });

const curriculumFor = (trackId: string, lessonPending: boolean): CurriculumResponse => ({
  track_id: trackId, name_es: trackId, name_en: trackId, icon: 'x', color: '#000', mastery_threshold: 0.7,
  modules: [{
    id: 'mod1', name_es: 'Básico', name_en: 'Basics', order: 1, description_es: '', description_en: '',
    min_mastery_to_unlock: 0, level: 1, average_mastery: 0, status: 'available', prerequisite_id: null, prerequisite_met: true,
    skills: [skillRow('s1', 1, true, 14), skillRow('s2', 2, !lessonPending)],
  }],
});

const practicedSkill = {
  skill_id: 's1', name_es: 'Skill s1', name_en: 'Skill s1', module_id: 'mod1', p_known: 0.96, elo_rating: 1500,
  attempts: 14, correct_count: 13, accuracy: 0.93, mastered: true, fsrs_due: null,
};

beforeEach(async () => {
  vi.clearAllMocks();
  localStorage.clear();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, language: 'es', targetCertificationId: null }, activeTrackId: 'track_cert' }));
  dashboard.mockResolvedValue(dash(0));
  decaying.mockResolvedValue([]);
  skills.mockResolvedValue([practicedSkill]);
  curriculum.mockResolvedValue(curriculumFor('track_cert', false));
  missions.mockResolvedValue([
    { mission: { id: 'm1', type: 'questions_answered', target_value: 10, xp_reward: 20, name_es: 'Responde 10', name_en: 'Answer 10' }, progress: 10, completed: true },
    { mission: { id: 'm2', type: 'questions_answered', target_value: 20, xp_reward: 30, name_es: 'Responde 20', name_en: 'Answer 20' }, progress: 2, completed: false },
  ]);
  tracks.mockResolvedValue([track('track_cert', true), track('track_py', false)]);
  readiness.mockResolvedValue(readinessWithLever);
});
afterEach(() => cleanup());

const today = () => screen.findByTestId('home-today');

describe('Hoy — una sola acción (ADR-75)', () => {
  it('Hoy tiene un solo botón de acción, el de «Hoy toca», y ya no hay palanca ni repaso como tarjetas', async () => {
    render(<HomeScreen />);
    const block = await today();
    await within(block).findByRole('button', { name: /^Practicar / });
    expect(within(block).getAllByRole('button')).toHaveLength(1);
    expect(screen.queryByRole('region', { name: 'Tu mayor palanca' })).toBeNull();
    expect(screen.queryByText('Repaso pendiente')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Practicar esta certificación' })).toBeNull();
  });

  it('con repasos vencidos toca repasar: «Repasar 3» arranca el repaso de la ruta activa', async () => {
    dashboard.mockResolvedValue(dash(3));
    const startQuiz = vi.fn();
    useAppStore.setState({ startQuiz } as never);
    render(<HomeScreen />);
    const block = await today();
    expect(block).toHaveAttribute('data-kind', 'review');
    expect(within(block).getByTestId('home-next')).toHaveTextContent('3 repasos vencidos');
    fireEvent.click(within(block).getByRole('button', { name: 'Repasar 3' }));
    expect(startQuiz).toHaveBeenCalledWith('review', 3, { trackId: 'track_cert' });
  });

  it('con palanca toca practicar ese dominio: el quiz va acotado al dominio', async () => {
    const startQuiz = vi.fn();
    useAppStore.setState({ startQuiz } as never);
    render(<HomeScreen />);
    const block = await today();
    expect(block).toHaveAttribute('data-kind', 'lever');
    expect(within(block).getByText(/Medio a cero: vale el 20 % del examen/)).toBeInTheDocument();
    fireEvent.click(within(block).getByRole('button', { name: 'Practicar Medio a cero' }));
    expect(startQuiz).toHaveBeenCalledWith('study', 10, { trackId: 'track_cert', domainId: 'd2' });
  });

  it('con una lección pendiente y sin palanca, «home-next» dice la lección y ESTUDIAR AHORA la abre', async () => {
    useAppStore.setState((s) => ({ activeTrackId: 'track_py', user: { ...s.user, targetCertificationId: null } }));
    curriculum.mockResolvedValue(curriculumFor('track_py', true));
    const startLesson = vi.fn();
    useAppStore.setState({ startLesson } as never);
    render(<HomeScreen />);
    const block = await today();
    await vi.waitFor(() => expect(block).toHaveAttribute('data-kind', 'lesson'));
    expect(within(block).getByTestId('home-next')).toHaveTextContent('Lección: Skill s2');
    fireEvent.click(within(block).getByRole('button', { name: 'ESTUDIAR AHORA' }));
    expect(startLesson).toHaveBeenCalledWith('s2');
  });

  it('«Tu estado» sale desplegado (2026-11-02): banda, evidencia, barra y filas por dominio', async () => {
    render(<HomeScreen />);
    const state = await screen.findByTestId('home-state');
    expect(await within(state).findByTestId('home-band')).toHaveTextContent('Fuerte');
    expect(within(state).getByText(/14 respuestas · 13 aciertos/)).toBeInTheDocument();
    const toggle = within(state).getByRole('button', { name: 'Ocultar detalle' });
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    expect(await within(state).findByRole('img', { name: /Fuerte 1/ })).toBeInTheDocument();
    const names = (await within(state).findAllByTestId('group-name')).map((n) => n.textContent);
    expect(names).toEqual(['Pesado casi listo', 'Ya listo', 'Medio a cero']);
  });

  it('plegar «Tu estado» oculta la barra y las filas; se puede volver a desplegar', async () => {
    render(<HomeScreen />);
    const state = await screen.findByTestId('home-state');
    fireEvent.click(await within(state).findByRole('button', { name: 'Ocultar detalle' }));
    expect(within(state).getByRole('button', { name: 'Ver detalle' })).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByTestId('group-name')).toBeNull();
    fireEvent.click(within(state).getByRole('button', { name: 'Ver detalle' }));
    expect((await within(state).findAllByTestId('group-name')).length).toBe(3);
  });

  it('no quedan «Herramientas», «Otras rutas en curso», «Ver todas» ni «Paso a paso»', async () => {
    render(<HomeScreen />);
    await today();
    await screen.findByTestId('home-band');
    expect(screen.queryByText('Herramientas')).toBeNull();
    expect(screen.queryByText('Otras rutas en curso')).toBeNull();
    expect(screen.queryByText(/Ver todas/)).toBeNull();
    expect(screen.queryByText('Paso a paso')).toBeNull();
  });

  it('la tira cuenta racha y misiones; las misiones se despliegan', async () => {
    render(<HomeScreen />);
    const count = await screen.findByTestId('missions-count');
    expect(count).toHaveTextContent('1/2');
    expect(screen.getByText(/Tu racha: 4 días/)).toBeInTheDocument();
    expect(screen.queryByText('Responde 20')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /Misiones del día/ }));
    expect(await screen.findByText('Responde 20')).toBeInTheDocument();
  });

  it('si las misiones fallan o no hay ninguna no se pinta nada de misiones', async () => {
    missions.mockRejectedValue(new Error('boom'));
    const { unmount } = render(<HomeScreen />);
    await today();
    await vi.waitFor(() => expect(missions).toHaveBeenCalled());
    await new Promise((r) => setTimeout(r, 0));
    expect(screen.queryByTestId('missions-count')).toBeNull();
    expect(screen.queryByText(/Misiones del día/)).toBeNull();
    unmount();

    missions.mockResolvedValue([]);
    render(<HomeScreen />);
    await today();
    await new Promise((r) => setTimeout(r, 0));
    expect(screen.queryByTestId('missions-count')).toBeNull();
    expect(screen.queryByText(/Misiones del día/)).toBeNull();
  });

  it('no se decide con datos de otra ruta: la primera acción que se pinta ya es la palanca', async () => {
    // `useApi` pinta un render con `loading: false` y los datos de antes cuando
    // cambian sus dependencias (aquí, al saberse cuál es la certificación).
    // Decidir entonces pintaba «lección» o «práctica» y saltaba a «palanca».
    const seen: string[] = [];
    const record = () => {
      const kind = document.querySelector('[data-testid="home-today"]')?.getAttribute('data-kind');
      if (kind && seen[seen.length - 1] !== kind) seen.push(kind);
    };
    const observer = new MutationObserver(record);
    observer.observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['data-kind', 'data-testid'] });
    render(<HomeScreen />);
    await vi.waitFor(() => expect(seen).toContain('lever'));
    observer.disconnect();
    expect(seen).toEqual(['lever']);
  });

  it('si falla el currículo, el repaso y la palanca siguen pudiéndose empezar: no dependen de él', async () => {
    // Verificador §7 de 48.1: «Reintentar» sustituía a cualquier acción, y con
    // repasos vencidos o palanca no había forma de empezar. Solo la lección y la
    // práctica necesitan el currículo (43.5).
    curriculum.mockRejectedValue(new Error('500'));
    dashboard.mockResolvedValue(dash(3));
    const startQuiz = vi.fn();
    useAppStore.setState({ startQuiz } as never);
    const { unmount } = render(<HomeScreen />);
    let block = await today();
    expect(block).toHaveAttribute('data-kind', 'review');
    fireEvent.click(within(block).getByRole('button', { name: 'Repasar 3' }));
    expect(startQuiz).toHaveBeenCalledWith('review', 3, { trackId: 'track_cert' });
    expect(within(block).queryByRole('button', { name: 'Reintentar' })).toBeNull();
    unmount();

    dashboard.mockResolvedValue(dash(0));
    render(<HomeScreen />);
    block = await today();
    expect(block).toHaveAttribute('data-kind', 'lever');
    fireEvent.click(within(block).getByRole('button', { name: 'Practicar Medio a cero' }));
    expect(startQuiz).toHaveBeenCalledWith('study', 10, { trackId: 'track_cert', domainId: 'd2' });
  });

  it('si falla el currículo y tocaba practicar, ofrece reintentar en vez de lanzar un quiz a ciegas (43.5)', async () => {
    curriculum.mockRejectedValue(new Error('500'));
    readiness.mockResolvedValue({ ...readinessWithLever, domains: [dom('d1', 'A', 60, null), dom('d2', 'B', 40, null)] });
    const startQuiz = vi.fn();
    useAppStore.setState({ startQuiz } as never);
    render(<HomeScreen />);
    const block = await today();
    expect(block).toHaveAttribute('data-kind', 'study');
    expect(within(block).getByText('No se pudo cargar tu ruta.')).toBeInTheDocument();
    expect(within(block).getByRole('button', { name: 'Reintentar' })).toBeInTheDocument();
    expect(within(block).queryByRole('button', { name: 'ESTUDIAR AHORA' })).toBeNull();
  });
});


describe('52.3.1 (ADR-82): Hoy en la dirección 52.0', () => {
  it('«Hoy toca» es la pieza de foco, y la única de la pantalla', async () => {
    render(<HomeScreen />);
    const block = await today();
    const focos = document.querySelectorAll('[data-focus]');
    expect(focos).toHaveLength(1);
    expect(focos[0]).toBe(block);
  });

  it('su acción va en el botón primario de marca, no en el verde de acierto', async () => {
    render(<HomeScreen />);
    const block = await today();
    const btn = await within(block).findByRole('button', { name: /^Practicar / });
    expect(btn.className).toMatch(/primary/);
    expect(btn.className).not.toMatch(/success/);
  });
});
