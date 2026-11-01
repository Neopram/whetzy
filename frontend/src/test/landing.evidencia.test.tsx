/**
 * 49.3 (ADR-80 §E, decisión del dueño del 2026-10-26): la landing sobre el
 * sistema Evidencia.
 * - Un solo «Empieza gratis» por pantalla, y ninguno en la barra; el resto de
 *   botones llevan su propia acción.
 * - El botón principal es «Crea tu cuenta y haz la prueba de nivel»: la prueba
 *   pide cuenta (`placement.py:28`) y se ofrece en el onboarding.
 * - La demo es una pregunta real que, al responder, pinta la primera marca
 *   (`EvidenceMarks`) y el mapa del examen (`ExamMap`). No promete que la
 *   respuesta cuente al registrarse: no se traspasa.
 * - El bloque por dominio es `ExamMap` con los pesos de `tracks.json`, rotulado
 *   como ejemplo. La franja de certificaciones, sin logos y sin MLA-C01.
 * - Sin comparativa: ningún competidor se nombra.
 */
import { fireEvent, render, screen, within } from '@testing-library/react';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, describe, expect, it } from 'vitest';
import i18n from '../i18n';
import LandingScreen from '../pages/LandingScreen';
import { CLF_C02_DOMAINS, LANDING_CERTS } from '../lib/certCatalog';
import { DEMO_QUESTION } from '../lib/landingDemo';

const BRANDS = /\b(Boot\.dev|Sololearn|Mimo|Exercism|Platzi|KodeKloud|A Cloud Guru|LeetCode|freeCodeCamp|Codecademy|EDteam|Coursera|Udemy|DataCamp)\b/i;

afterEach(async () => {
  await i18n.changeLanguage('es');
});

describe.each(['es', 'en'] as const)('landing sobre Evidencia (%s)', (lang) => {
  const setup = async () => {
    await i18n.changeLanguage(lang);
    return render(<LandingScreen />);
  };
  const startFree = () => i18n.t('landing.planFree.cta');

  // 53.15 (maqueta v2, decisión A del dueño 2026-10-31: «idéntico a los PNG»): la barra
  // lleva su «Empieza gratis», como la maqueta. Antes (49.3, ADR-80 §E) no lo llevaba.
  // 53.21 (ADR-94): el botón principal del hero pasa a ser «Empieza gratis»: barra, hero, plan Free y cierre.
  it('«Empieza gratis»: uno en la barra, como mucho uno por sección y cuatro en total', async () => {
    const { container } = await setup();
    const label = startFree();
    const count = (root: Element) =>
      [...root.querySelectorAll('a, button')].filter((el) => el.textContent?.trim() === label).length;
    expect(count(container.querySelector('header')!)).toBe(1);
    container.querySelectorAll('section').forEach((s) => expect(count(s)).toBeLessThanOrEqual(1));
    expect(count(container)).toBe(4);
  });

  it('dentro de una sección, cada botón lleva a un sitio distinto', async () => {
    const { container } = await setup();
    // La acción es el destino sin el idioma: `/auth` y `/auth?lang=es` son el mismo registro;
    // `/checkout?plan=plus` y `?plan=pro` son planes distintos.
    const action = (href: string | null) => {
      const u = new URL(href ?? '', 'https://whetzy.com');
      u.searchParams.delete('lang');
      return `${u.pathname}${u.search}${u.hash}`;
    };
    container.querySelectorAll('section').forEach((s) => {
      const actions = [...s.querySelectorAll('a[class*="btn"]')].map((a) => action(a.getAttribute('href')));
      expect(new Set(actions).size, actions.join(', ')).toBe(actions.length);
    });
  });

  it('el botón principal crea la cuenta y la nota anuncia la prueba de nivel', async () => {
    await setup();
    const hero = screen.getByRole('heading', { level: 1 }).closest('section')!;
    const main = within(hero).getByRole('link', { name: i18n.t('landing.heroCta') });
    expect(main.getAttribute('href')).toBe(`/auth?lang=${lang}`);
    // 53.21: el botón dice «Empieza gratis»; la prueba de nivel se anuncia justo debajo, sin prometerla sin cuenta.
    expect(i18n.t('landing.heroNote')).toMatch(lang === 'es' ? /cuenta.*prueba de nivel/i : /account.*placement test/i);
  });

  it('sin comparativa: ni sección, ni enlace, ni competidores con nombre', async () => {
    const { container } = await setup();
    expect(container.querySelector('#compare')).toBeNull();
    expect(container.querySelector('a[href="#compare"]')).toBeNull();
    expect(container.textContent).not.toMatch(BRANDS);
  });

  // 53.15: la franja es la rejilla de campos de la maqueta v2. Sus imágenes son el arte
  // propio de Whetzy (iconos v2 y objetos 3D), nunca un logo de proveedor.
  it('los campos: las certificaciones vigentes con su código, sin logos ni MLA-C01', async () => {
    const { container } = await setup();
    const strip = container.querySelector('#certs')!;
    expect(strip).not.toBeNull();
    LANDING_CERTS.forEach((c) => expect(strip.textContent).toContain(c.code));
    expect(strip.textContent).not.toContain('MLA-C01');
    const srcs = [...strip.querySelectorAll('img')].map((i) => i.getAttribute('src') ?? '');
    expect(srcs.length).toBeGreaterThan(0);
    srcs.forEach((src) => expect(src).toMatch(/^\/(iconos\/v2|arte\/piezas)\//));
    expect(strip.querySelectorAll('svg[aria-label]')).toHaveLength(0);
  });

  // 53.15: sin el bloque de ejemplo (no está en la maqueta v2), el mapa del examen sale en
  // la demo del hero al responder, con los pesos oficiales.
  it('al responder la demo, el mapa del examen lleva los pesos oficiales', async () => {
    await setup();
    const demo = screen.getByRole('figure', { name: i18n.t('landing.demo.label') });
    fireEvent.click(within(demo).getByRole('button', { name: new RegExp(DEMO_QUESTION.options[lang][DEMO_QUESTION.correctIndex]) }));
    fireEvent.click(within(demo).getByRole('button', { name: i18n.t('landing.demo.check') }));
    const map = within(demo).getByTestId('exam-map');
    expect(map.children).toHaveLength(CLF_C02_DOMAINS.length);
    CLF_C02_DOMAINS.forEach((d) => expect(map.textContent).toContain(`${d.weight_pct}%`));
  });

  it('la demo: pregunta real sin marca hasta responder', async () => {
    await setup();
    const demo = screen.getByRole('figure', { name: i18n.t('landing.demo.label') });
    expect(within(demo).getByText(DEMO_QUESTION.question[lang])).toBeTruthy();
    // 53.15: cuatro opciones; «Comprobar» espera a que se elija una y «Anterior» no lleva a ninguna parte.
    expect(within(demo).getAllByRole('listitem')).toHaveLength(4);
    expect(within(demo).getByRole('button', { name: i18n.t('landing.demo.check') })).toBeDisabled();
    expect(within(demo).getByRole('button', { name: i18n.t('landing.demo.previous') })).toBeDisabled();
    expect(within(demo).queryByTestId('evidence-marks')).toBeNull();
  });

  it('elegir no responde: la opción queda marcada hasta pulsar «Comprobar»', async () => {
    await setup();
    const demo = screen.getByRole('figure', { name: i18n.t('landing.demo.label') });
    const opcion = within(demo).getByRole('button', { name: new RegExp(DEMO_QUESTION.options[lang][0]) });
    fireEvent.click(opcion);
    expect(opcion).toHaveAttribute('aria-pressed', 'true');
    expect(within(demo).queryByText(DEMO_QUESTION.explanation[lang])).toBeNull();
    expect(within(demo).getByRole('button', { name: i18n.t('landing.demo.check') })).toBeEnabled();
    fireEvent.click(within(demo).getByRole('checkbox', { name: i18n.t('mockExam.flag') }));
    expect(within(demo).getByRole('checkbox', { name: i18n.t('mockExam.flag') })).toBeChecked();
  });

  it('al acertar: explicación, fuente y la primera marca llena en el mapa', async () => {
    await setup();
    const demo = screen.getByRole('figure', { name: i18n.t('landing.demo.label') });
    fireEvent.click(within(demo).getByRole('button', { name: new RegExp(DEMO_QUESTION.options[lang][DEMO_QUESTION.correctIndex]) }));
    fireEvent.click(within(demo).getByRole('button', { name: i18n.t('landing.demo.check') }));
    expect(within(demo).getByText(DEMO_QUESTION.explanation[lang])).toBeTruthy();
    expect(within(demo).getByRole('link', { name: new RegExp(DEMO_QUESTION.sourceTitle.split(' - ')[0]) }).getAttribute('href')).toBe(DEMO_QUESTION.sourceUrl);
    const marks = within(demo).getByTestId('evidence-marks');
    expect(marks.querySelectorAll('[data-cell="ok"]')).toHaveLength(1);
    expect(marks.querySelectorAll('[data-cell="ko"]')).toHaveLength(0);
    const map = within(demo).getByTestId('exam-map');
    expect(map.querySelector('[data-selected]')).not.toBeNull();
    // Honesta: dice que es una muestra y no promete que se guarde ni que cuente al registrarse.
    expect(demo.textContent).toContain(i18n.t('landing.demo.notSaved'));
    // §7 (49.3): «tu evidencia» sugería que esta respuesta ya es del visitante; se describe la marca.
    expect(demo.textContent).not.toMatch(lang === 'es' ? /\btu evidencia\b/i : /\byour evidence\b/i);
  });

  it('al fallar: la marca es un anillo y se dice cuál era la correcta', async () => {
    await setup();
    const demo = screen.getByRole('figure', { name: i18n.t('landing.demo.label') });
    const wrong = (DEMO_QUESTION.correctIndex + 1) % 4;
    fireEvent.click(within(demo).getByRole('button', { name: new RegExp(DEMO_QUESTION.options[lang][wrong]) }));
    fireEvent.click(within(demo).getByRole('button', { name: i18n.t('landing.demo.check') }));
    const marks = within(demo).getByTestId('evidence-marks');
    expect(marks.querySelectorAll('[data-cell="ko"]')).toHaveLength(1);
    expect(marks.querySelectorAll('[data-cell="ok"]')).toHaveLength(0);
    expect(demo.textContent).toContain(DEMO_QUESTION.options[lang][DEMO_QUESTION.correctIndex]);
  });
});

describe('pre-render (LCP)', () => {
  it('el HTML estático trae el titular y la pregunta de la demo, sin respuesta', async () => {
    await i18n.changeLanguage('es');
    const html = renderToStaticMarkup(<LandingScreen />);
    expect(html).toContain('data-lcp="hero"');
    expect(html).toContain(DEMO_QUESTION.question.es);
    // La demo llega sin responder: la pista sí, la explicación y la nota de muestra no.
    // 53.15: sin el bloque de ejemplo, ninguna marca llega en el HTML estático.
    expect(html).toContain(i18n.t('landing.demo.hint'));
    expect(html).not.toContain('evidence-marks');
    expect(html).not.toContain(DEMO_QUESTION.explanation.es);
    expect(html).not.toContain(i18n.t('landing.demo.notSaved'));
  });
});
