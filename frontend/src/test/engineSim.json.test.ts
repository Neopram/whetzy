/**
 * 51.7: /evidence no se inventa cifras. Las de `lib/engineSim.ts` son las de
 * `docs/ml/engine-sim.json`, el informe reproducible del simulador (51.3).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ENGINE_SIM } from '../lib/engineSim';

const report = JSON.parse(readFileSync(join(__dirname, '../../../docs/ml/engine-sim.json'), 'utf8'));
const m = report.metricas;

describe('las cifras del simulador en /evidence son las del informe', () => {
  it('misma semilla', () => {
    expect(report.comando).toContain(`--seed ${ENGINE_SIM.seed} `);
  });

  it('mismas cifras', () => {
    expect(ENGINE_SIM.falseStrong).toBe(m.fuerte_falso_total);
    expect(ENGINE_SIM.guesserStableStrong).toBe(m.perfiles.adivinador.skills_fuertes_estables);
    expect(ENGINE_SIM.reviewAccuracy).toBe(m.perfiles.principiante.acierto_en_repaso);
    expect(ENGINE_SIM.placementQuestions).toBe(m.prueba_de_nivel.preguntas_max);
    expect(ENGINE_SIM.placementRmse).toBe(m.prueba_de_nivel.theta_rmse);
    expect(ENGINE_SIM.eloSpearman).toBe(m.elo_spearman);
    expect(ENGINE_SIM.bktEce).toBe(m.ece_bkt);
  });
});
