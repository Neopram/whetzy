/**
 * ADR-75 (2026-10-26): Hoy enseña una sola acción. La regla es una función
 * pura con orden total: repaso vencido → palanca de la certificación →
 * siguiente lección → práctica adaptativa. No hay empates ni azar.
 */
import { describe, expect, it } from 'vitest';
import { todayAction } from '../lib/todayAction';
import { bandForDomain } from '../lib/evidenceBand';
import type { CertificationReadiness, CurriculumResponse, DomainReadiness } from '../services/api';

const dom = (id: string, name: string, weight: number, mean: number | null, ready = false, answers = 0): DomainReadiness =>
  ({
    domain_id: id, name_es: name, name_en: name, weight_pct: weight, p_known_mean: mean, ready,
    skills_assessed: 1, skills_total: 3, answers, correct: 0, practice_answers: answers,
  }) as unknown as DomainReadiness;

// Mismo reparto que homeScreen.lever46.test.tsx: d2 (20 × 0,75 = 15) gana a d1 (40 × 0,05 = 2).
const readinessWithLever = {
  track_id: 'track_cert',
  domains: [dom('d1', 'Pesado casi listo', 40, 0.7, false, 12), dom('d2', 'Medio a cero', 20, 0), dom('d3', 'Ya listo', 40, 0.9, true)],
  overall_p_known: 0.5,
} as CertificationReadiness;

const skill = (id: string, order: number, lessonSeen: boolean) =>
  ({ skill_id: id, name_es: id, name_en: id, order, p_known: 0, mastered: false, attempts: 0, correct_count: 0, lesson_seen: lessonSeen });

const curriculumWithLesson: CurriculumResponse = {
  track_id: 'track_py', name_es: 'Python', name_en: 'Python', icon: 'x', color: '#000', mastery_threshold: 0.7,
  modules: [{
    id: 'mod1', name_es: 'Básico', name_en: 'Basics', order: 1, description_es: '', description_en: '',
    min_mastery_to_unlock: 0, level: 1, average_mastery: 0, status: 'available', prerequisite_id: null, prerequisite_met: true,
    skills: [skill('s1', 1, true), skill('s2', 2, false)],
  }],
};

const curriculumAllSeen: CurriculumResponse = {
  ...curriculumWithLesson,
  modules: [{ ...curriculumWithLesson.modules[0], skills: [skill('s1', 1, true), skill('s2', 2, true)] }],
};

describe('todayAction (ADR-75): una sola acción, en orden', () => {
  it('con repasos vencidos gana el repaso aunque haya palanca y lección', () => {
    expect(todayAction({ reviewsDue: 3, certTrackId: 'track_cert', readiness: readinessWithLever, curriculum: curriculumWithLesson }))
      .toEqual({ kind: 'review', count: 3 });
  });

  it('sin repasos, con certificación y respuestas, la palanca es la misma que biggestLever', () => {
    const action = todayAction({ reviewsDue: 0, certTrackId: 'track_cert', readiness: readinessWithLever, curriculum: curriculumWithLesson });
    expect(action.kind).toBe('lever');
    if (action.kind === 'lever') {
      expect(action.trackId).toBe('track_cert');
      expect(action.domain.domain_id).toBe('d2');
    }
  });

  it('placement puede sugerir una palanca BKT sin desbloquear evidencia de práctica', () => {
    const placementOnly = {
      ...readinessWithLever,
      domains: [
        { ...dom('d1', 'Placement bajo', 60, 0.2, false, 20), practice_answers: 0 },
        { ...dom('d2', 'Placement alto', 40, 0.8, false, 0), practice_answers: 0 },
      ],
    };
    expect(bandForDomain(placementOnly.domains[0])).toBe('insufficient');
    expect(todayAction({
      reviewsDue: 0,
      certTrackId: 'track_cert',
      readiness: placementOnly,
      curriculum: curriculumWithLesson,
    })).toMatchObject({ kind: 'lever', domain: { domain_id: 'd1' } });
  });

  it('sin ninguna respuesta en la certificación no hay palanca: toca la lección', () => {
    const noAnswers = { ...readinessWithLever, domains: [dom('d1', 'A', 60, null), dom('d2', 'B', 40, null)] };
    expect(todayAction({ reviewsDue: 0, certTrackId: 'track_cert', readiness: noAnswers, curriculum: curriculumWithLesson }))
      .toMatchObject({ kind: 'lesson', skillId: 's2' });
  });

  it('con todos los dominios listos no hay palanca: toca la lección', () => {
    const allReady = { ...readinessWithLever, domains: [dom('d1', 'A', 50, 0.9, true, 20), dom('d2', 'B', 50, 0.8, true, 5)] };
    expect(todayAction({ reviewsDue: 0, certTrackId: 'track_cert', readiness: allReady, curriculum: curriculumWithLesson }))
      .toMatchObject({ kind: 'lesson', skillId: 's2' });
  });

  it('sin certificación y con lección pendiente: la primera skill sin lección de un módulo abierto', () => {
    const action = todayAction({ reviewsDue: 0, certTrackId: null, readiness: null, curriculum: curriculumWithLesson });
    expect(action).toMatchObject({ kind: 'lesson', skillId: 's2' });
    if (action.kind === 'lesson') expect(action.skill.skill_id).toBe('s2');
  });

  it('con todas las lecciones vistas toca practicar', () => {
    expect(todayAction({ reviewsDue: 0, certTrackId: null, readiness: null, curriculum: curriculumAllSeen }))
      .toEqual({ kind: 'study' });
  });

  it('sin ruta activa toca practicar', () => {
    expect(todayAction({ reviewsDue: 0, certTrackId: null, readiness: null, curriculum: null }))
      .toEqual({ kind: 'study' });
  });
});
