/**
 * 53.3 (ADR-86): primer contacto en neón. Fija lo que esta oleada decide y no
 * vigila otra guarda:
 * - el titular de la landing resalta la segunda frase sin cambiar el texto (el
 *   de la app, ADR-86 #4): lo que lee un lector de pantalla es el mismo;
 * - los campos de Acceso (y de Olvidé / Restablecer / Verificar, que comparten
 *   la hoja) llevan la línea neón, el halo al enfocar y un estado de error;
 * - «Cómo funciona» lleva el icono de empezar de la hoja de estados.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render } from '@testing-library/react';
import { HeroTitle } from '../pages/LandingScreen';

afterEach(cleanup);

const comun = (lng: string) =>
  JSON.parse(readFileSync(join(__dirname, '..', 'i18n', lng, 'common.json'), 'utf-8'));
const css = (f: string) =>
  readFileSync(join(__dirname, '..', f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const regla = (c: string, sel: string) =>
  c.match(new RegExp(`\\n${sel.replace(/[.[\]'=]/g, (m) => `\\${m}`)}\\s*\\{([^}]*)\\}`))?.[1] ?? '';

describe('53.3: el titular de la landing', () => {
  it.each(['es', 'en'])('en %s resalta la segunda frase y el texto queda igual', (lng) => {
    const titulo: string = comun(lng).landing.heroTitle;
    const { container } = render(<h1><HeroTitle text={titulo} accentClass="acento" /></h1>);
    const h1 = container.querySelector('h1')!;
    expect(h1.textContent).toBe(titulo);
    const acento = h1.querySelector('.acento');
    expect(acento).not.toBeNull();
    expect(titulo.endsWith(acento!.textContent!)).toBe(true);
    expect(acento!.textContent!.length).toBeGreaterThan(0);
  });

  it('sin «. » no inventa un corte', () => {
    const { container } = render(<h1><HeroTitle text="Un título sin punto" accentClass="acento" /></h1>);
    expect(container.querySelector('.acento')).toBeNull();
    expect(container.textContent).toBe('Un título sin punto');
  });
});

describe('53.3: los campos de Acceso', () => {
  const auth = css('pages/AuthScreen.module.css');

  // 53.18 (lámina D1, aprobada por el dueño): el campo vacío es translúcido sobre el fondo, no s1.
  it('vacíos llevan la línea neón sobre el fondo translúcido', () => {
    const r = regla(auth, '.input');
    expect(r).toContain('border: 1px solid var(--le-neon-line);');
    expect(r).toContain('background: color-mix(in srgb, var(--le-bg) 70%, transparent);');
  });

  it('con foco, cian con el halo fuerte (que apaga el dial de efectos)', () => {
    const r = regla(auth, '.input:focus-visible');
    expect(r).toContain('border-color: var(--le-brand);');
    expect(r).toContain('var(--le-neon-glow-strong)');
  });

  it('con error, en rojo', () => {
    expect(regla(auth, ".input[aria-invalid='true']")).toContain('border-color: var(--le-danger);');
  });

  it('la pestaña activa es la píldora cian y conserva su canto (47.7)', () => {
    const r = regla(auth, '.tabActive');
    expect(r).toContain('background: var(--le-cta-bg);');
    expect(r).toMatch(/box-shadow: 0 var\(--le-depth-pressed\) 0 /);
  });
});

describe('53.3: la landing', () => {
  // 53.15 (maqueta v2): el hero lleva una acción principal, con flecha; «Cómo funciona» sale.
  // 53.21 (ADR-94, texto del dueño): + «Explora las certificaciones», que baja a #certs sin pedir cuenta.
  it('el hero lleva una acción principal con flecha y una secundaria a las certificaciones', () => {
    const src = readFileSync(join(__dirname, '..', 'pages', 'LandingScreen.tsx'), 'utf8');
    const acciones = src.slice(src.indexOf('<div className={styles.heroActions}>'), src.indexOf('{!hasSession && <p className={styles.heroNote}>'));
    expect(acciones.match(/<a /g)).toHaveLength(2);
    expect(acciones).toContain('<Arrow />');
    expect(acciones).toContain('href="#certs"');
    expect(src).not.toContain("landing.heroSecondary");
  });

  it('la cabecera y la cápsula de cifras llevan la línea neón', () => {
    const l = css('pages/LandingScreen.module.css');
    expect(regla(l, '.header')).toContain('border-bottom: 1px solid var(--le-neon-line);');
    expect(regla(l, '.streakBadge')).toContain('border: 1px solid var(--le-neon-line);');
  });
});
