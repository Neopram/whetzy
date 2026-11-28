import type { CertificationReadiness, CurriculumResponse, CurriculumSkill, DomainReadiness } from '../services/api';
import { biggestLever } from './readinessLever';
import { nextLessonSkillId } from './nextStep';

/**
 * ADR-75 (2026-10-26): Hoy enseña una sola acción. El orden es total y no
 * depende de nada más que de lo que Hoy ya pide:
 *
 *  1. repasos vencidos (FSRS): lo que no se repasa hoy se olvida;
 *  2. la palanca de la certificación (gap BKT × peso, `readinessLever.ts`),
 *     solo con actividad observada (46.3c). Esta sugerencia de estudio puede
 *     usar placement; no concede banda de evidencia, que exige práctica (ADR-81);
 *  3. la siguiente lección pendiente de la ruta activa (43.5, `nextStep.ts`);
 *  4. práctica adaptativa.
 */
export type TodayAction =
  | { kind: 'review'; count: number }
  | { kind: 'lever'; trackId: string; domain: DomainReadiness }
  | { kind: 'lesson'; skillId: string; skill: CurriculumSkill }
  | { kind: 'study' };

export interface TodayInput {
  /** `dashboard.reviews_due`; 0 si el panel falló. */
  reviewsDue: number;
  /** La certificación de la que sale la palanca (la ruta activa si lo es, o la elegida en el onboarding). */
  certTrackId: string | null;
  /** La preparación de `certTrackId`; null sin certificación o si falló. */
  readiness: CertificationReadiness | null;
  /** El currículo de la ruta activa; null sin ruta o si falló. */
  curriculum: CurriculumResponse | null;
}

export function todayAction(i: TodayInput): TodayAction {
  if (i.reviewsDue > 0) return { kind: 'review', count: i.reviewsDue };

  if (i.certTrackId && i.readiness) {
    const answers = i.readiness.domains.reduce((sum, d) => sum + (d.answers ?? 0), 0);
    const domain = answers > 0 ? biggestLever(i.readiness.domains) : undefined;
    if (domain) return { kind: 'lever', trackId: i.certTrackId, domain };
  }

  if (i.curriculum) {
    const skillId = nextLessonSkillId(i.curriculum);
    const skill = skillId ? i.curriculum.modules.flatMap((m) => m.skills).find((s) => s.skill_id === skillId) : undefined;
    if (skillId && skill) return { kind: 'lesson', skillId, skill };
  }

  return { kind: 'study' };
}
