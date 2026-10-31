/**
 * 53.6 (ADR-86, lámina 2): practicar en neón. Fija lo que esta oleada decide y
 * no vigila otra guarda:
 * - la cabecera del quiz se pega bajo la barra superior (con `top: 0` quedaba
 *   debajo al bajar) y la ✕ va en su círculo;
 * - la pregunta en la tarjeta neón; cada opción con la línea neón en reposo y la
 *   letra en un círculo; el fallo, en rojo con su tinte;
 * - la explicación entera en verde (acierto) o en rojo (fallo), con su icono;
 * - «¿Salir?» es una tarjeta con icono: «Seguir» principal, «Salir» secundario;
 * - el recuento: tres fichas neón con su icono;
 * - la ceremonia: la tarjeta destacada con el icono sobre su pedestal.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');
const regla = (c: string, sel: string) =>
  c.match(new RegExp(`\\n${sel.replace(/[.[\]'=:()>]/g, (m) => `\\${m}`)}\\s*\\{([^}]*)\\}`))?.[1] ?? '';

const q = css('pages/QuizScreen.module.css');
const tsx = src('pages/QuizScreen.tsx');

describe('53.6: quiz', () => {
  // 53.18 (lámina 02): la barra del quiz es la única; la de la app se oculta con
  // `data-own-bar`, así que la cabecera se pega arriba del todo.
  it('la cabecera se pega arriba, en cristal', () => {
    const r = regla(q, '.header');
    expect(r).toContain('top: env(safe-area-inset-top, 0px);');
    expect(r).toContain('backdrop-filter: var(--le-glass-filter);');
    expect(regla(q, '.closeBtn')).toContain('border-radius: var(--le-radius-full);');
  });

  it('la pregunta y las opciones llevan la línea neón; la letra, en su círculo', () => {
    expect(regla(q, '.questionCard')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(q, '.option')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(q, '.optionLetter')).toContain('border-radius: var(--le-radius-full);');
    expect(regla(q, '.wrong')).toContain('background: var(--le-red-light);');
  });

  it('la explicación, en verde o en rojo entera, con su icono', () => {
    expect(regla(q, '.explanationOk')).toContain('border-color: var(--le-green);');
    expect(regla(q, '.explanationKo')).toContain('border-color: var(--le-red);');
    expect(tsx).toMatch(/feedback\.correct \? styles\.explanationOk : styles\.explanationKo/);
    expect(tsx).toMatch(/<StateIcon name=\{feedback\.correct \? 'acierto' : 'fallo'\}/);
  });

  it('«¿Salir?»: icono, «Seguir» principal y «Salir» secundario', () => {
    const bloque = tsx.slice(tsx.indexOf('styles.exitConfirm'), tsx.indexOf("t('quiz.exitLeave')"));
    expect(bloque).toContain('<StateIcon name="salir"');
    expect(bloque).toMatch(/<Button type="button" className=\{styles\.exitBtn\} onClick=\{\(\) => setConfirmExit\(false\)\} autoFocus>\s*\{t\('quiz\.exitStay'\)\}/);
    expect(bloque).toMatch(/variant="secondary" className=\{styles\.exitBtn\} onClick=\{handleClose\}/);
  });

  it('el recuento: tres fichas neón con su icono', () => {
    expect(regla(q, '.summaryStat')).toContain('border: 1px solid var(--le-neon-line);');
    const stats = tsx.slice(tsx.indexOf('className={styles.summaryStats}'), tsx.indexOf("t('quiz.xpEarned')"));
    expect(stats.match(/<(StateIcon|GameIcon) name=/g)).toHaveLength(3);
  });
});

describe('53.6: ceremonia', () => {
  it('la tarjeta destacada, con el icono sobre su pedestal', () => {
    const c = css('components/quiz/Ceremony.module.css');
    expect(regla(c, '.card')).toContain('var(--le-neon-glow-strong)');
    expect(src('components/quiz/Ceremony.tsx')).toMatch(/<DecorPiece name="pedestal_redondo"/);
  });
});
