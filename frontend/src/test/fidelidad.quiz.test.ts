/**
 * 53.18 (ADR-88): el quiz, idéntico a la lámina 02 (paneles 8, 9, 10 y 13), con las
 * cuatro decisiones del dueño del 2026-10-31:
 * 1. la barra del quiz sustituye a la de la app mientras hay pregunta;
 * 2. solo la píldora de XP fuera; la dificultad y la racha, en el rótulo de la tarjeta;
 * 3. la respuesta, tarjeta compacta con cubos 3D y dos enlaces; sin aviso «Incorrecto»;
 * 4. el recuento con la forma del panel 13: sin tarjeta grande y la encuesta al final.
 * Fija lo que ninguna otra guarda vigila.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');
const tsx = src('pages/QuizScreen.tsx');
const q = css('pages/QuizScreen.module.css');

describe('53.18: quiz con la lámina 02', () => {
  it('la barra de la app se oculta con data-own-bar, y solo con pregunta en pantalla', () => {
    expect(css('components/layout/TopBar.module.css')).toMatch(/:global\(:root\[data-own-bar\]\) \.topbar \{ display: none; \}/);
    expect(css('styles/global.css')).toContain(':root[data-own-bar] .app-content { padding-top: env(safe-area-inset-top, 0px); }');
    expect(tsx).toContain('const ownBar = !loading && !error && !summary && Boolean(question);');
    const bar = tsx.slice(tsx.indexOf('className={styles.barTop}'), tsx.indexOf('className={styles.progressWrap}'));
    expect(bar).toContain('<SettingsPopover />');
    expect(bar).toContain('styles.modeLabel');
  });

  it('las opciones, dentro de la tarjeta de la pregunta', () => {
    expect(tsx).toMatch(/\{questionCard\(\s*<div className=\{styles\.options\}>/);
  });

  it('la dificultad y la racha, en el rótulo; fuera, solo la píldora de XP', () => {
    const card = tsx.slice(tsx.indexOf('const questionCard'), tsx.indexOf('className={styles.langToggle}'));
    expect(card).toContain("t('quiz.questionEyebrow')");
    expect(card).toContain('styles.diffBadge');
    expect(card).toContain('<ComboRing');
    const stats = tsx.slice(tsx.indexOf('const statsBar'), tsx.indexOf('const masteryBar'));
    expect(stats).not.toContain('diffBadge');
    expect(stats).not.toContain('ComboRing');
  });

  it('la respuesta: role=status, cubos teñidos, dos enlaces y sin aviso «Incorrecto»', () => {
    expect(tsx).not.toContain("showToast(t('quiz.incorrect')");
    const panel = tsx.slice(tsx.indexOf('const feedbackPanel'), tsx.indexOf('// ── interactive'));
    expect(panel).toContain('role="status"');
    expect(panel).toContain('<DecorPiece name="trio_cubos"');
    expect(panel).toMatch(/className=\{styles\.feedbackLinks\}>[\s\S]*<WhyButton[\s\S]*<ReportQuestion/);
    expect(q).toMatch(/\.explanationOk \.verdictCubes \{ filter: hue-rotate\(/);
    expect(q).toMatch(/\.explanationKo \.verdictCubes \{ filter: hue-rotate\(/);
  });

  it('«¿Salir?» sustituye a la pregunta sin desmontarla', () => {
    expect(q).toContain('.screen[data-exit] > :not(.header):not(.exitConfirm) { display: none; }');
    expect(tsx.match(/data-exit=\{confirmExit \|\| undefined\}/g)).toHaveLength(3);
  });

  it('el recuento: sin tarjeta grande, acciones en fila y la encuesta al final', () => {
    expect(tsx).not.toContain('styles.summaryFocus');
    const fin = tsx.slice(tsx.indexOf('className={styles.summaryActions}'));
    expect(fin).toContain('<FirstSessionSurvey />');
    expect(q).toMatch(/\.summaryActions \{[^}]*grid-template-columns: repeat\(2, minmax\(0, 1fr\)\);/);
  });
});
