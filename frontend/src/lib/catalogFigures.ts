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

/** Exam format remains visible on Free; only the size of the practice bank is hidden. */
export function catalogMetaVisible(track: {
  total_questions: number | null;
  is_certification: boolean;
  exam_question_count: number | null;
  exam_duration_minutes: number | null;
}): boolean {
  return track.total_questions !== null || (
    track.is_certification &&
    track.exam_question_count !== null &&
    track.exam_duration_minutes !== null
  );
}
