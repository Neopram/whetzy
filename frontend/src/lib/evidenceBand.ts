// ADR-60 (UX-DEC-01) y D-17 del dueño (2026-10-12): mientras el modelo no esté
// calibrado, la interfaz no enseña «Knowledge 84 %». Enseña un estado
// cualitativo con la evidencia observable que lo sostiene (respuestas y
// aciertos); los umbrales se quedan aquí, internos.

export type EvidenceBand = 'strong' | 'developing' | 'insufficient';

/** ADR-60: «Evidencia insuficiente» por debajo de 7 respuestas. */
export const MIN_EVIDENCE_ANSWERS = 7;

/** Una skill es «Fuerte» cuando el motor la da por dominada (BKT ≥ 0,95)… */
const STRONG_P_KNOWN = 0.95;

/** …y además los aciertos que la tarjeta enseña lo sostienen. BKT pesa lo
 *  último: con los parámetros por defecto, tres aciertos seguidos tras una
 *  racha de fallos llevan p_known de ~0,23 a ~0,97, y en local se midió
 *  «Fuerte — 10 respuestas · 4 aciertos» (2026-10-18). ADR-60 pide que la
 *  banda no contradiga la evidencia que se muestra a su lado. */
const STRONG_MIN_ACCURACY = 0.7;

/** La skill tal como llega de `/progress/skills` o `/progress/curriculum`. */
export interface BandInput {
  attempts: number;
  p_known: number;
  correct_count: number;
  /** 51.1: solo la práctica cuenta para la banda (dueño, 2026-10-28). */
  practice_attempts?: number;
  /** 51.1: la banda del servidor (`core/mastery.evidence_band`), que manda. */
  band?: EvidenceBand;
}

/** 51.1: la banda la decide el servidor. Esta regla es la misma (la tabla de
 *  `evidenceBand.cases.json` la comprueban las dos suites) y solo se usa si la
 *  respuesta no trae `band`: una caché vieja o un test que no la simula. */
export function bandForSkill(s: BandInput): EvidenceBand {
  if (s.band) return s.band;
  // Older payloads without the practice-only counter cannot prove the evidence gate.\n  const practice = s.practice_attempts ?? 0;
  if (practice < MIN_EVIDENCE_ANSWERS) return 'insufficient';
  const accurate = s.attempts > 0 && s.correct_count / s.attempts >= STRONG_MIN_ACCURACY;
  return s.p_known >= STRONG_P_KNOWN && accurate ? 'strong' : 'developing';
}

/** Un dominio del examen: el backend decide `ready`, pero la banda exige práctica (ADR-81). */
export function bandForDomain(d: { answers?: number; practice_answers?: number; ready: boolean }): EvidenceBand {
  // Fail closed when older/malformed API payloads omit this explicit counter.
  if ((d.practice_answers ?? 0) < MIN_EVIDENCE_ANSWERS) return 'insufficient';
  return d.ready ? 'strong' : 'developing';
}

/** Varias piezas a la vez: «Fuerte» solo si todas lo son; sin evidencia en
 *  ninguna, insuficiente; cualquier mezcla, en desarrollo. */
export function overallBand(bands: EvidenceBand[]): EvidenceBand {
  if (bands.every((b) => b === 'insufficient')) return 'insufficient';
  if (bands.every((b) => b === 'strong')) return 'strong';
  return 'developing';
}

/** Para un examen hace falta evidencia en cada dominio: uno sin ella basta para decirlo. */
export function examBand(bands: EvidenceBand[]): EvidenceBand {
  if (bands.length === 0 || bands.some((b) => b === 'insufficient')) return 'insufficient';
  return bands.every((b) => b === 'strong') ? 'strong' : 'developing';
}
