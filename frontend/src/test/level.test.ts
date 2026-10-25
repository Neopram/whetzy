/**
 * 47.2: el nivel del alumno es el del backend, `total_xp // 500 + 1`
 * (`backend/app/services/quiz.py`, `_level_from_xp`). El store lo calculaba con
 * `1000 × 1,15^n` y subía de nivel en sitios distintos a los del servidor.
 */
import { afterEach, describe, expect, it } from 'vitest';
import { levelFromXp, XP_PER_LEVEL, xpIntoLevel, xpForLevel } from '../lib/level';
import { useAppStore } from '../stores/useAppStore';

const initial = useAppStore.getState().user;
afterEach(() => useAppStore.setState({ user: initial }));

describe('nivel = XP ÷ 500 + 1, como el backend', () => {
  it('cortes exactos', () => {
    expect(XP_PER_LEVEL).toBe(500);
    expect([0, 499, 500, 1240, 1500].map(levelFromXp)).toEqual([1, 1, 2, 3, 4]);
  });

  it('XP dentro del nivel y umbral del siguiente', () => {
    expect(xpIntoLevel(1240)).toBe(240);
    expect(xpForLevel(3)).toBe(1500);
  });

  it('addXp sube de nivel donde lo hace el servidor', () => {
    useAppStore.setState({ user: { ...initial, totalXp: 990, level: 2, xpToNextLevel: 1000 } });
    useAppStore.getState().addXp(20);
    const u = useAppStore.getState().user;
    expect([u.totalXp, u.level, u.xpToNextLevel]).toEqual([1010, 3, 1500]);
  });
});
