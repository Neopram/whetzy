/**
 * ADR-98: catalog figures are displayed only when the server includes them.
 * The frontend does not duplicate plan/entitlement rules.
 */
export function figureOrNull(value: number | null | undefined): number | null {
  return typeof value === 'number' ? value : null;
}

export function catalogFiguresVisible(
  tracks: readonly { total_questions: number | null }[],
): boolean {
  return tracks.length > 0 && tracks.every((track) => figureOrNull(track.total_questions) !== null);
}
