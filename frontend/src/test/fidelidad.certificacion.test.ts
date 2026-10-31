/**
 * 53.18 (ADR-88): Certificación con la lámina 03 y las decisiones del dueño del
 * 2026-10-31. Fija lo que ninguna otra guarda vigila:
 * - la entrada: «‹ Certificación» y dos tarjetas compactas, sin pestañas; lo largo,
 *   tras «Más información»;
 * - el examen en curso: barra propia y la cuadrícula siempre a la vista (antes,
 *   plegada en un <details>); la confirmación sustituye a la pregunta;
 * - el resultado: «X de Y aciertos» grande con el check y el aviso de pocas
 *   preguntas una sola vez encima de la lista.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');
const mock = src('pages/MockExamScreen.tsx');
const sit = src('components/exam/ExamSitting.tsx');
const e = css('components/exam/ExamSitting.module.css');

describe('53.18: certificación con la lámina 03', () => {
  it('entrada: dos tarjetas de examen, la del simulacro destacada, y «Más información»', () => {
    expect(mock.match(/className=\{(`\$\{)?styles\.examCard/g)).toHaveLength(2);
    expect(mock).toMatch(/<section className=\{styles\.examCard\} data-focus="brand"/);
    expect(mock.match(/t\('mockExam\.moreInfo'\)/g)).toHaveLength(2);
    expect(mock).not.toMatch(/role="tablist"/);
  });

  it('en curso: barra propia y la cuadrícula a la vista, sin <details>', () => {
    expect(sit).toContain('useOwnBar(true);');
    expect(sit).not.toContain('<details');
    expect(sit).toMatch(/<nav className=\{styles\.navigator\}/);
  });

  it('la confirmación sustituye a la pregunta sin desmontarla', () => {
    expect(e).toContain('.sitting[data-confirming] > :not(.bar):not(.confirm) { display: none; }');
    expect(sit).toContain('data-confirming={confirming || undefined}');
  });

  it('resultado: «X de Y aciertos» grande con el check; el aviso, una vez', () => {
    const hero = mock.slice(mock.indexOf('className={styles.scoreHero}'), mock.indexOf('className={styles.pct}'));
    expect(hero).toContain('<StateIcon name="acierto"');
    expect(hero).toContain("t('mockExam.rawScore'");
    expect(mock.match(/t\('mockExam\.tooFewToJudge'\)/g)).toHaveLength(1);
    expect(mock).toMatch(/report\.per_domain\.some\(\(d\) => !d\.enough_questions_to_judge\)/);
  });
});
