/**
 * 34.3 (2026-10-24): toda acción es el `Button` común. Un `<button>` hecho a mano
 * solo puede quedar si es una pieza propia de la interfaz —una opción del quiz,
 * una pestaña, un interruptor, una fila o tarjeta pulsable, un icono de cerrar—
 * y está en esta lista con su motivo. Un botón nuevo con su propio CSS de
 * aspecto falla aquí; si de verdad es una pieza propia, se añade con su motivo.
 * Una entrada que ya no aparece también falla: la lista no guarda muertos.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { describe, expect, it } from 'vitest';

const SRC = join(__dirname, '..');

/** fichero → clase del `<button>` → por qué no es el `Button` común. */
const PROPIOS: Record<string, Record<string, string>> = {
  'components/common/QuestionCard.tsx': { tile: 'baldosa de opción del patrón A (aria-pressed, teclas 1–9; 52.2a, 53.4)' },
  'components/landing/HeroQuizDemo.tsx': { demoOption: 'opción de respuesta de la demo del hero (data-state según acierto, ADR-80 §E)' },
  'components/common/Segmented.tsx': { segBtn: 'segmento de un selector (aria-pressed): tema, idioma, efectos' },
  'components/common/Switch.tsx': { toggle: 'interruptor (role=switch)' },
  'components/tracks/SkillNode.tsx': { node: 'nodo de skill del camino (aria-pressed)' },
  'components/admin/AdminTabs.tsx': { tab: 'pestaña del espacio de trabajo', seg: 'segmento de filtro (aria-pressed)' },
  'components/admin/ContentStudio.tsx': { fileRow: 'fila pulsable de un fichero de contenido (aria-current)', itemRow: 'fila pulsable de un elemento del fichero (aria-current)' },
  'components/command/Launcher.tsx': { card: 'tarjeta de módulo del lanzador' },
  'components/command/Dock.tsx': { item: 'ventana abierta en el dock (aria-current)' },
  'pages/PracticeScreen.tsx': { mode: 'tarjeta de modo de práctica, en relieve (Pressable)' },
  'pages/AuthScreen.tsx': {
    tab: 'pestaña Entrar/Registrarse (aria-pressed)',
    socialBtn: 'Apple y Google: botones con la guía de marca de cada uno',
    langBtn: 'interruptor de idioma (aria-pressed)',
  },
  // 53.18 (lenguaje neón): la ✕ de la barra propia del duelo en curso.
  'pages/DuelScreen.tsx': { option: 'opción de respuesta', closeBtn: 'icono de cerrar' },
  'pages/HomeScreen.tsx': { missionsToggle: 'desplegable de misiones de la tira (aria-expanded, ADR-75)' },
  'pages/LandingScreen.tsx': { langBtn: 'bandera de idioma (aria-pressed)' },
  'pages/LessonScreen.tsx': { btnClose: 'icono de cerrar' },
  // 53.18 (lámina 03): la flecha «‹» de la cabecera «Certificación».
  'pages/MockExamScreen.tsx': { back: 'icono de volver' },
  'pages/MarketplaceScreen.tsx': { mktTab: 'pestaña del catálogo' },
  // 53.18 (lenguaje neón): la ✕ de la barra propia de la prueba de nivel.
  'pages/PlacementScreen.tsx': { cls: 'opción de respuesta (clase según acierto)', closeBtn: 'icono de cerrar' },
  // 53.18 (lenguaje neón): la flecha «‹» de la cabecera, como MockExamScreen.
  'pages/TrackExamScreen.tsx': { back: 'icono de volver' },
  'pages/PlaygroundScreen.tsx': {
    backBtn: 'icono de volver',
    tab: 'pestaña de runtime',
    closeBtn: 'icono de cerrar el historial',
    historyRestore: 'fila del historial (runtime + código)',
  },
  'pages/ProfileScreen.tsx': {
    setting: 'fila de ajuste',
    langBtn: 'interruptor de idioma o tema (aria-pressed)',
    toggle: 'interruptor (role=switch)',
    legalLink: 'enlace del pie, en la misma fila que los enlaces legales <a>',
  },
  'pages/ProjectScreen.tsx': {
    backBtn: 'icono de volver',
    projectCard: 'tarjeta de proyecto',
    stepTab: 'pestaña de paso',
  },
  'pages/QuizScreen.tsx': {
    closeBtn: 'icono de cerrar',
    langToggle: 'cambio de idioma del enunciado (ES/EN)',
    cls: 'opción de respuesta (clase según estado)',
  },
  'pages/ReadinessScreen.tsx': { btnClose: 'icono de volver' },
  'pages/StatsScreen.tsx': { row: 'fila de skill' },
  'pages/TracksScreen.tsx': {
    filter: 'filtro del catálogo: Todas, Certificaciones o un campo (chip, 53.18)',
    trackItem: 'fila de ruta del catálogo',
    placement: 'tarjeta de prueba de nivel o de examen de módulo',
    examCard: 'tarjeta de examen',
    viewBtn: 'pestaña de vista (aria-selected)',
    moduleHeader: 'cabecera plegable de módulo',
    skill: 'nodo de skill',
  },
  'pages/marketing/BlogPage.tsx': { langSwitch: 'cambio de idioma del artículo, en línea con el texto' },
  'components/admin/UsersPanel.tsx': { row: 'fila de usuario' },
  'components/common/DistributionBanner.tsx': { closeBtn: 'icono de cerrar' },
  'components/common/Modal.tsx': { closeBtn: 'icono de cerrar' },
  'components/common/TabsNav.tsx': { tabBtn: 'pestaña' },
  'components/common/VerifyEmailBanner.tsx': { close: 'icono de cerrar' },
  'components/exam/ExamSitting.tsx': {
    option: 'opción de respuesta',
    flag: 'marcar para revisar (aria-pressed)',
    cell: 'casilla del navegador de preguntas',
  },
  'components/instructor/InstructorPanel.tsx': { tabButton: 'pestaña' },
  'components/layout/BottomNav.tsx': { item: 'elemento de la barra inferior' },
  'components/layout/RankingTabs.tsx': { tab: 'pestaña Liga/Duelos' },
  'components/quiz/FirstSessionSurvey.tsx': { answer: 'opción de la encuesta' },
  'components/quiz/GlossaryText.tsx': { term: 'término del glosario, en línea con el texto' },
  'components/quiz/TermCard.tsx': { close: 'icono de cerrar' },
  'components/quiz/WhyButton.tsx': {
    toggleBtn: 'abre y cierra el tutor (aria-expanded)',
    closeBtn: 'icono de cerrar',
    modeBtn: 'pestaña de modo del tutor (Por qué / Cómo / A fondo)',
  },
};

function tsx(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) return tsx(p);
    return name.endsWith('.tsx') ? [p] : [];
  });
}

/** Clase de cada `<button>`/`<motion.button>` del fichero, sin contar comentarios. */
export function botones(src: string): string[] {
  const code = src.replace(/\{\/\*[\s\S]*?\*\/\}/g, '').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  return [...code.matchAll(/<(?:motion\.)?button\b([^>]*?)>/gs)].map(([, attrs]) => {
    const m = /className=(?:"([\w-]+)|\{`?\$?\{?(?:styles\.)?(\w+))/.exec(attrs);
    return m ? (m[1] ?? m[2]) : '-';
  });
}

const FILES = [...tsx(join(SRC, 'pages')), ...tsx(join(SRC, 'components'))]
  .map((f) => relative(SRC, f).split(sep).join('/'))
  .filter((f) => f !== 'components/common/Button.tsx');

describe('34.3: los botones hechos a mano son solo piezas propias con motivo', () => {
  for (const file of FILES) {
    const found = botones(readFileSync(join(SRC, file), 'utf8'));
    if (found.length === 0) continue;
    it(file, () => {
      const extra = found.filter((cls) => !PROPIOS[file]?.[cls]);
      expect(extra, 'usa el Button común, o añade la pieza a PROPIOS con su motivo').toEqual([]);
    });
  }

  it('la lista no tiene entradas muertas', () => {
    const dead = Object.entries(PROPIOS).flatMap(([file, classes]) =>
      Object.keys(classes).filter((cls) => !botones(readFileSync(join(SRC, file), 'utf8')).includes(cls)).map((cls) => `${file}#${cls}`),
    );
    expect(dead).toEqual([]);
  });

  it('la guarda distingue: un <button> de acción nuevo no pasa, uno de la lista sí', () => {
    expect(botones('<button type="button" className={styles.btnPrimary}>Ir</button>')).toEqual(['btnPrimary']);
    expect(botones('{/* <button className={styles.x}> */}<motion.button className={`${styles.tab} a`}>')).toEqual(['tab']);
    expect(botones('<button className="option">')).toEqual(['option']);
    expect(PROPIOS['pages/QuizScreen.tsx'].btnPrimary).toBeUndefined();
  });
});
