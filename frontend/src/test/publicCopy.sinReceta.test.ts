/**
 * 53.21 (ADR-94): se vende el resultado, no la receta. Lo que ve el alumno o el visitante dice que
 * Whetzy es adaptativo y qué consigue con ello; no nombra los algoritmos del motor, ni su
 * umbral de acierto, ni sus parámetros. Las limitaciones sí se publican (`/evidence`).
 *
 * Alcance: todo el texto de i18n (ES y EN) salvo `admin` y `command` (el Command Center), que son de uso
 * interno y no los ve el público; que `command` siga siéndolo lo vigila el último bloque de este fichero. Los docs y el código del repo (privado) pueden seguir nombrando los modelos.
 */
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import es from '../i18n/es/common.json';
import en from '../i18n/en/common.json';

const RECETA = /\b(BKT|FSRS|Elo|Thompson|Bandit|BanditCAT|IRT|DKT|LSTM|HMM|Bayesian|bayesiano|knowledge[- ]tracing|P\(L\))\b|2-PL/i;

function strings(node: unknown, path = ''): [string, string][] {
  if (typeof node === 'string') return [[path, node]];
  if (Array.isArray(node)) return node.flatMap((v, i) => strings(v, `${path}[${i}]`));
  if (node && typeof node === 'object') {
    return Object.entries(node).flatMap(([k, v]) => strings(v, path ? `${path}.${k}` : k));
  }
  return [];
}

describe.each([['es', es], ['en', en]] as const)('sin receta en lo público (%s)', (_l, bundle) => {
  const { admin: _interno, command: _panel, ...publico } = bundle as Record<string, unknown>;
  void _interno;
  void _panel;

  it('ningún texto del alumno nombra un algoritmo del motor', () => {
    const hits = strings(publico).filter(([, v]) => RECETA.test(v)).map(([k]) => k);
    expect(hits).toEqual([]);
  });

  it('la landing no publica el umbral de acierto del selector', () => {
    const landing = strings((publico as { landing: unknown }).landing).map(([, v]) => v).join('\n');
    expect(landing).not.toMatch(/\b75\s?%/);
    const src = readFileSync(join(process.cwd(), 'src/pages/LandingScreen.tsx'), 'utf8');
    expect(src).not.toContain('<dd>75 %</dd>');
  });

  it('/evidence no publica parámetros, calibración ni benchmarks', () => {
    const ev = strings((publico as { evidence: unknown }).evidence).map(([, v]) => v).join('\n');
    expect(ev).not.toMatch(/\b(AUC|ECE)\b|\bgrid\b|benchmark|calibraci|par[áa]metro|parameter|synthetic|Spearman/i);
    const src = readFileSync(join(process.cwd(), 'src/pages/EvidenceScreen.tsx'), 'utf8');
    expect(src).not.toMatch(/ENGINE_SIM|BKT_PARAM|engineStack/);
  });
});

// El blog también es público (/blog, en el sitemap): ni su texto ni sus URLs nombran la receta.
describe('sin receta en el blog (ADR-94)', () => {
  const dir = join(process.cwd(), '..', 'content', 'blog');
  const posts = ['es', 'en'].flatMap((l) =>
    readdirSync(join(dir, l)).filter((f) => f.endsWith('.md')).map((f) => [`${l}/${f}`, readFileSync(join(dir, l, f), 'utf8')] as const),
  );

  it('ningún artículo nombra un algoritmo del motor ni lo lleva en su slug', () => {
    expect(posts.length).toBeGreaterThan(0);
    const hits = posts.filter(([, raw]) => RECETA.test(raw) || /\n(slug|title): .*(bkt|fsrs|elo)\b/i.test(raw)).map(([f]) => f);
    expect(hits).toEqual([]);
  });
});

// `command` queda fuera del escaneo de arriba porque es el panel del dueño (ADR-94 #6: el panel puede
// nombrar los modelos). Esa exención solo es honesta mientras ninguna pantalla pública use esas claves:
// si una lo hiciera, el texto con la receta pasaría sin que nadie lo viera.
describe('`command` solo lo usa el panel del dueño (ADR-94 #6)', () => {
  const src = join(process.cwd(), 'src');
  const PANEL = [join(src, 'components', 'command'), join(src, 'components', 'admin')];
  const ficheros = (dir: string): string[] =>
    readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
      const p = join(dir, e.name);
      if (e.isDirectory()) return e.name === 'test' || e.name === 'i18n' ? [] : ficheros(p);
      return /\.(ts|tsx)$/.test(e.name) ? [p] : [];
    });

  it('ningún fichero fuera de components/command y components/admin usa claves command.*', () => {
    const todos = ficheros(src);
    expect(todos.length).toBeGreaterThan(50); // el recorrido encuentra el código de verdad
    const fuera = todos
      .filter((f) => !PANEL.some((d) => f.startsWith(d)))
      .filter((f) => /['"`]command\./.test(readFileSync(f, 'utf8')))
      .map((f) => f.slice(src.length + 1));
    expect(fuera).toEqual([]);
  });

  it('y el panel sí las usa (la exención no es sobre claves muertas)', () => {
    const dentro = ficheros(src)
      .filter((f) => PANEL.some((d) => f.startsWith(d)))
      .filter((f) => /['"`]command\./.test(readFileSync(f, 'utf8')));
    expect(dentro.length).toBeGreaterThan(5);
  });
});
