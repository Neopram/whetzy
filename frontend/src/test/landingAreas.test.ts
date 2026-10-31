/**
 * 53.15: las siete áreas de la landing (maqueta v2) agrupan las rutas reales: cada ruta de
 * aprendizaje en un área y solo en una, y todas las certificaciones vigentes de la landing,
 * sin inventar ninguna ni repetirla.
 */
import { describe, expect, it } from 'vitest';
import { LANDING_AREAS } from '../lib/landingAreas';
import { TRACK_GROUPS } from '../lib/trackGroups';
import { LANDING_CERTS } from '../lib/certCatalog';

describe('53.15: áreas de la landing', () => {
  it('son siete, como la maqueta', () => {
    expect(LANDING_AREAS).toHaveLength(7);
  });

  it('cada ruta de aprendizaje está en un área y solo en una', () => {
    const enAreas = LANDING_AREAS.flatMap((a) => a.tracks);
    const deAprendizaje = TRACK_GROUPS.flatMap((g) => g.tracks);
    expect(new Set(enAreas).size).toBe(enAreas.length);
    expect([...enAreas].sort()).toEqual([...deAprendizaje].sort());
  });

  it('las certificaciones son exactamente las vigentes de la landing, una vez cada una', () => {
    const certs = LANDING_AREAS.flatMap((a) => a.certs);
    expect(new Set(certs).size).toBe(certs.length);
    expect([...certs].sort()).toEqual(LANDING_CERTS.map((c) => c.trackId).sort());
  });
});
