// 47.2: el nivel del alumno es el del backend (`backend/app/services/quiz.py`,
// `_level_from_xp`): un nivel cada 500 XP, empezando en 1.

export const XP_PER_LEVEL = 500;

export function levelFromXp(totalXp: number): number {
  return Math.floor(Math.max(0, totalXp) / XP_PER_LEVEL) + 1;
}

/** XP acumulada dentro del nivel actual (0–499). */
export function xpIntoLevel(totalXp: number): number {
  return Math.max(0, totalXp) % XP_PER_LEVEL;
}

/** XP total a la que se llega al nivel siguiente a `level`. */
export function xpForLevel(level: number): number {
  return Math.max(1, level) * XP_PER_LEVEL;
}
