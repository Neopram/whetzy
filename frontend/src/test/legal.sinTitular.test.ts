/**
 * Dueño, 2026-10-28: los textos legales publicados (las claves `legal.*`,
 * ADR-55) no identifican a una persona. Hablan de Whetzy o de «el equipo de
 * Whetzy» / «the Whetzy team», no de «el titular» / «the owner».
 *
 * Las marcas de terceros siguen siendo «de sus titulares» / «their owners»: el
 * patrón solo caza el singular con artículo, que es el que se refería a Whetzy.
 */
import { describe, expect, it } from 'vitest';
import es from '../i18n/es/common.json';
import en from '../i18n/en/common.json';

const PATRON = {
  es: /\b(el|del|al)\s+titular\b/i,
  en: /\bthe owner\b|\bowner access\b|\bwhetzy owner\b/i,
} as const;

function textos(nodo: unknown, ruta = 'legal'): Array<[string, string]> {
  if (typeof nodo === 'string') return [[ruta, nodo]];
  if (nodo && typeof nodo === 'object') {
    return Object.entries(nodo).flatMap(([k, v]) => textos(v, `${ruta}.${k}`));
  }
  return [];
}

describe.each([
  ['es', es.legal],
  ['en', en.legal],
] as const)('legal.* (%s) sin titular', (lang, legal) => {
  it('ninguna clave nombra al titular de Whetzy', () => {
    const hallados = textos(legal).filter(([, t]) => PATRON[lang].test(t)).map(([k]) => k);
    expect(hallados).toEqual([]);
  });

  it('el patrón no confunde las marcas de terceros con el titular', () => {
    const marcas = textos(legal).filter(([, t]) => /\btitulares\b|\bowners\b/i.test(t));
    for (const [k, t] of marcas) expect(PATRON[lang].test(t), k).toBe(false);
  });
});
