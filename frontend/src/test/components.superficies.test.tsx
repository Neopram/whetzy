/**
 * 52.2a (ADR-82): Surface, FocusCard y SectionHeader, las piezas de la
 * dirección 52.0. Lo que fijan es la decisión, no el marcado: la superficie no
 * lleva borde y se pinta con los tonos s1–s3; con `onClick` es un botón; la
 * pieza de foco se deja contar (`data-focus`) para que cada pantalla de la
 * serie 52.3 pueda comprobar que tiene una sola.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { FocusCard } from '../components/common/FocusCard';
import { SectionHeader } from '../components/common/SectionHeader';
import { Surface } from '../components/common/Surface';

afterEach(cleanup);

const css = (f: string) =>
  readFileSync(join(__dirname, '../components/common', f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');

describe('52.2a: Surface', () => {
  // 53.1 (ADR-86 #3 sustituye a ADR-82 #4): la superficie lleva la línea neón y su
  // halo, los dos por tokens; el tono sigue decidiendo el fondo.
  it('línea neón, brillo superior y halo por tokens, y un tono por cada nivel', () => {
    const c = css('Surface.module.css');
    expect(c).toMatch(/\.surface\s*{[^}]*border:\s*1px solid var\(--le-neon-line\);/);
    expect(c).toMatch(/\.surface\s*{[^}]*box-shadow:\s*var\(--le-shadow-inset\), var\(--le-neon-glow\);/);
    expect(c).not.toMatch(/border:\s*\d+px\s+solid\s+#/);
    for (const n of [1, 2, 3]) expect(c).toContain(`.t${n} { background: var(--le-s${n}); }`);
  });

  it('pinta su tono (1 por defecto) y es un div si no se pulsa', () => {
    const { container } = render(<><Surface>a</Surface><Surface tone={3}>b</Surface></>);
    const [a, b] = Array.from(container.children) as HTMLElement[];
    expect(a.tagName).toBe('DIV');
    expect(a.dataset.tone).toBe('1');
    expect(b.dataset.tone).toBe('3');
  });

  it('con onClick es un botón que se pulsa', () => {
    const onClick = vi.fn();
    render(<Surface onClick={onClick} aria-label="Abrir ruta">x</Surface>);
    const b = screen.getByRole('button', { name: 'Abrir ruta' });
    expect(b).toHaveAttribute('type', 'button');
    fireEvent.click(b);
    expect(onClick).toHaveBeenCalledOnce();
  });
});

describe('52.2a: FocusCard', () => {
  it('se deja contar con data-focus y lleva el degradado y el resplandor', () => {
    const { container } = render(<><FocusCard>a</FocusCard><FocusCard tone="success">b</FocusCard></>);
    expect(Array.from(container.querySelectorAll('[data-focus]')).map((e) => e.getAttribute('data-focus')))
      .toEqual(['brand', 'success']);
    const c = css('FocusCard.module.css');
    expect(c).toContain('background: var(--le-gradient-focus);');
    expect(c).toContain('var(--le-glow-brand)');
    expect(c).toContain('var(--le-glow-success)');
    expect(c).toContain('background: var(--le-gradient-success);');
  });
});

describe('52.2a: SectionHeader', () => {
  it('rótulo, título con su nivel y acción opcional', () => {
    render(<SectionHeader eyebrow="Certificaciones" title="Prepara el examen" as="h3" action={<a href="#x">Ver</a>} />);
    expect(screen.getByRole('heading', { level: 3, name: 'Prepara el examen' })).toBeInTheDocument();
    expect(screen.getByText('Certificaciones')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Ver' })).toBeInTheDocument();
  });

  it('sin acción ni rótulo, solo el título (h2 por defecto)', () => {
    const { container } = render(<SectionHeader title="Hoy" />);
    expect(screen.getByRole('heading', { level: 2, name: 'Hoy' })).toBeInTheDocument();
    expect(container.querySelectorAll('a, button')).toHaveLength(0);
  });
});
