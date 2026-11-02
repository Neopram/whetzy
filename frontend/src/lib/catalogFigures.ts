/**
 * H7 (auditoría 2026-11, ADR-98): las cifras del catálogo no se publican a usuarios sin plan de pago.
 * El servidor es quien decide: manda `total_questions: null` a Free. El cliente solo pinta la cifra si llega,
 * así que no hay una segunda regla de plan en el frontend que pueda desviarse de la del backend.
 */
export function figureOrNull(n: number | null | undefined): number | null {
  return typeof n === 'number' ? n : null;
}

/** Hay cifras del catálogo para este usuario si el servidor mandó alguna. */
export function catalogFiguresVisible(tracks: readonly { total_questions: number | null }[]): boolean {
  return tracks.length > 0 && tracks.every((t) => figureOrNull(t.total_questions) !== null);
}
