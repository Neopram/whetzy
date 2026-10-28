import { MIN_EVIDENCE_ANSWERS } from './evidenceBand';

/**
 * La marca de evidencia (ADR-80): siete celdas, una por respuesta hasta las
 * `MIN_EVIDENCE_ANSWERS` que piden las bandas (ADR-60). Un acierto llena una
 * celda y un fallo la deja en anillo; las que faltan van vacías y la séptima,
 * mientras falte, es la puerta a la banda. Es un resumen, no una cronología:
 * las respuestas no vienen ordenadas, así que los fallos van al final. Por
 * encima de siete, las celdas reparten aciertos y fallos en proporción (43
 * respuestas y 17 aciertos: 3 llenas y 4 anillos) y `extra` cuenta el resto;
 * la cifra exacta la dice siempre el texto de al lado (ADR-60).
 */
export type MarkCell = 'ok' | 'ko' | 'empty';

export interface Marks {
  cells: MarkCell[];
  /** Respuestas por encima de las siete: se dicen como «+N». */
  extra: number;
  /** Las que faltan para la banda. 0 en cuanto hay siete. */
  missing: number;
}

/** Un recuento que no es un número (un campo que falta, NaN) cuenta como 0. */
const count = (n: number) => (Number.isFinite(n) ? Math.max(0, Math.floor(n)) : 0);

/** `practice` (51.1): las respuestas de práctica, las únicas que acercan la
 *  banda (dueño, 2026-10-28). Las celdas cuentan todas; lo que falta, solo práctica. */
export function marksFor(attempts: number, correct: number, practice?: number): Marks {
  const a = count(attempts);
  const c = Math.min(count(correct), a);
  const shown = Math.min(a, MIN_EVIDENCE_ANSWERS);
  const wrongShown = a <= MIN_EVIDENCE_ANSWERS ? a - c : MIN_EVIDENCE_ANSWERS - Math.round((MIN_EVIDENCE_ANSWERS * c) / a);
  const cells: MarkCell[] = Array.from({ length: MIN_EVIDENCE_ANSWERS }, (_, i) =>
    i >= shown ? 'empty' : i >= shown - wrongShown ? 'ko' : 'ok');
  return { cells, extra: Math.max(0, a - MIN_EVIDENCE_ANSWERS), missing: Math.max(0, MIN_EVIDENCE_ANSWERS - (practice === undefined ? a : count(practice))) };
}

/**
 * Qué celdas son de ahora (resumen del quiz): las respuestas entre `since` y
 * ahora. Como los fallos van al final, no son «las últimas N»: los aciertos
 * nuevos son los últimos llenos y los fallos nuevos, los últimos anillos (un
 * acierto nuevo con fallos previos animaba un anillo; verificador §7 de 49.2).
 * Por encima de siete las celdas son proporción, no respuestas: entran las que
 * cambiaron respecto a la marca de antes, que pueden ser ninguna; lo que crece
 * seguro es el «+N» (`freshExtra`).
 */
export function freshCells(attempts: number, correct: number, since: { attempts: number; correct: number }): boolean[] {
  const now = marksFor(attempts, correct);
  const a = now.cells.filter((x) => x !== 'empty').length;
  if (now.extra > 0) {
    const before = marksFor(since.attempts, since.correct).cells;
    return now.cells.map((x, i) => x !== 'empty' && x !== before[i]);
  }
  const c = now.cells.filter((x) => x === 'ok').length;
  const newAnswers = Math.max(0, Math.min(a, attempts - since.attempts));
  const newOk = Math.max(0, Math.min(c, correct - Math.min(since.correct, since.attempts), newAnswers));
  const newKo = Math.min(a - c, newAnswers - newOk);
  return now.cells.map((x, i) => (x === 'ok' ? i >= c - newOk : x === 'ko' ? i >= a - newKo : false));
}

/**
 * ¿Creció el «+N» desde `since`? Por encima de siete, las respuestas de la
 * sesión no siempre mueven la proporción de las celdas (40 y 24 → 50 y 30 son
 * las mismas siete), y sin esto no entraba nada (verificador §7 de 49.2, ronda 2).
 */
export function freshExtra(attempts: number, since: { attempts: number }): boolean {
  return marksFor(attempts, 0).extra > marksFor(since.attempts, 0).extra;
}
