/**
 * 53.18 (ADR-88): la lección, con el panel 7 de la lámina 02. Fija lo que ninguna
 * otra guarda vigila:
 * - barra propia (✕, racha, XP y ⚙) con la de la app oculta (`useOwnBar`);
 * - en el ejemplo, sin tarjeta envolvente: el código es su propia tarjeta neón;
 * - «Copiar» dentro de esa tarjeta y «Probar este código» como enlace.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');
const tsx = src('pages/LessonScreen.tsx');
const l = css('pages/LessonScreen.module.css');

describe('53.18: lección con el panel 7', () => {
  it('barra propia con la racha, el XP y ⚙; la de la app se oculta', () => {
    expect(tsx).toContain('useOwnBar(!loading && !error && steps.length > 0);');
    const bar = tsx.slice(tsx.indexOf('className={styles.barTop}'), tsx.indexOf('className={styles.barProgress}'));
    expect(bar).toContain('<TopBarStats />');
    expect(bar).toContain('<SettingsPopover />');
    expect(l).toMatch(/\.header \{[^}]*top: env\(safe-area-inset-top, 0px\);/);
  });

  it('el ejemplo sin tarjeta envolvente; el código, su propia tarjeta con «Copiar» dentro', () => {
    expect(l).toMatch(/\.card\[data-kind='example'\] \{[^}]*border: 0;/);
    expect(l).toMatch(/\.codeCard \{[^}]*border: 1px solid var\(--le-neon-line-strong\);/);
    expect(tsx).toMatch(/className=\{styles\.codeCard\}>[\s\S]*?<CopyCode[\s\S]*?<\/div>/);
  });

  it('«Probar este código», un enlace pequeño', () => {
    const probar = tsx.slice(tsx.indexOf('styles.tryLink') - 120, tsx.indexOf("t('lesson.tryCode')"));
    expect(probar).toContain('variant="text"');
  });
});
