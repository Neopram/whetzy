/**
 * 51.7: las cifras del motor con alumnos simulados que enseña /evidence.
 * Salen de `docs/ml/engine-sim.json` (51.3, `python scripts/simulate_engine.py
 * --report`); `test/engineSim.json.test.ts` las compara con ese fichero y
 * falla si alguien cambia una a mano o regenera el informe sin traerlas.
 */
export const ENGINE_SIM = {
  seed: 20261028,
  /** De las veces que el motor dijo «Fuerte», las que el alumno no recordaba. */
  falseStrong: 0.0071,
  /** Skills del adivinador que se quedan en «Fuerte» (5 respuestas seguidas). */
  guesserStableStrong: 0,
  /** Acierto cuando FSRS manda repasar (FSRS apunta al 90 %). */
  reviewAccuracy: 0.892,
  /** Prueba de nivel de producción: preguntas y error de θ (RMSE). */
  placementQuestions: 20,
  placementRmse: 0.582,
  /** Lo que aún no está bien: Elo de las preguntas frente a su dificultad real, y ECE de BKT. */
  eloSpearman: 0.116,
  bktEce: 0.1116,
} as const;
