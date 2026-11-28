/**
 * 51.1 (verificador §7): solo la práctica acerca la banda, así que una marca
 * pintada con las respuestas de una skill (`attempts={x.attempts}`) tiene que
 * llevar también sus respuestas de práctica (`practice=`). Sin ellas, la marca
 * dice «3 respuestas de práctica más para obtener banda» a quien ya no le faltan tres. Quitar la prop de
 * cualquiera de las pantallas no lo detectaba ningún test.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { describe, expect, it } from 'vitest';

const SRC = join(__dirname, '..');

function tsxFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) return tsxFiles(full);
    return name.endsWith('.tsx') && !name.includes('.test.') ? [full] : [];
  });
}

/** Cada `<EvidenceMarks …/>` del fichero, de la etiqueta de apertura al cierre. */
function marksTags(source: string): string[] {
  return [...source.matchAll(/<EvidenceMarks\b[\s\S]*?\/>/g)].map((m) => m[0]);
}

const fromSkill = (tag: string) => /attempts=\{[\w?.]+\.attempts\}/.test(tag);

describe('EvidenceMarks con las respuestas de una skill lleva su práctica', () => {
  const tags = tsxFiles(SRC).flatMap((f) =>
    marksTags(readFileSync(f, 'utf8')).filter(fromSkill).map((tag) => ({ file: relative(SRC, f), tag })),
  );

  it('hay marcas de skill que vigilar', () => {
    expect(tags.length).toBeGreaterThanOrEqual(4);
  });

  it('todas pasan `practice`', () => {
    const missing = tags.filter(({ tag }) => !/\bpractice=\{/.test(tag)).map(({ file }) => file);
    expect(missing).toEqual([]);
  });
});
