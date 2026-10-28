/**
 * 51.1: la banda la decide el servidor (`backend/app/core/mastery.py`,
 * `evidence_band`). La app solo la calcula si la respuesta no la trae, y con la
 * misma regla: esta tabla la lee también `backend/tests/unit/test_evidence_band.py`.
 * Dueño, 2026-10-28: para la banda solo cuenta la práctica.
 */
import { describe, expect, it } from 'vitest';
import tabla from '../lib/evidenceBand.cases.json';
import { bandForSkill, type EvidenceBand } from '../lib/evidenceBand';

type Caso = { why: string; p_known: number; practice_attempts: number; attempts: number; correct_count: number; band: EvidenceBand };
const CASOS = tabla.cases as Caso[];

describe('banda de una skill: la misma regla que el servidor (51.1)', () => {
  it.each(CASOS)('$why', (c) => {
    expect(bandForSkill({ p_known: c.p_known, practice_attempts: c.practice_attempts, attempts: c.attempts, correct_count: c.correct_count })).toBe(c.band);
  });

  it('si el servidor manda la banda, esa es la que vale', () => {
    expect(bandForSkill({ p_known: 0.1, attempts: 0, correct_count: 0, band: 'strong' })).toBe('strong');
  });

  it('nueve aciertos de duelo sin práctica no dan banda', () => {
    expect(bandForSkill({ p_known: 0.99, practice_attempts: 0, attempts: 9, correct_count: 9 })).toBe('insufficient');
  });
});
