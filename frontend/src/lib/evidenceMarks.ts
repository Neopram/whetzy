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

export function marksFor(attempts: number, correct: number): Marks {
  const a = Math.max(0, Math.floor(attempts));
  const c = Math.min(Math.max(0, Math.floor(correct)), a);
  const shown = Math.min(a, MIN_EVIDENCE_ANSWERS);
  const wrongShown = a <= MIN_EVIDENCE_ANSWERS ? a - c : MIN_EVIDENCE_ANSWERS - Math.round((MIN_EVIDENCE_ANSWERS * c) / a);
  const cells: MarkCell[] = Array.from({ length: MIN_EVIDENCE_ANSWERS }, (_, i) =>
    i >= shown ? 'empty' : i >= shown - wrongShown ? 'ko' : 'ok');
  return { cells, extra: Math.max(0, a - MIN_EVIDENCE_ANSWERS), missing: Math.max(0, MIN_EVIDENCE_ANSWERS - a) };
}
