/**
 * 52.2b (ADR-82): IconTile, StatTile y Avatar. Lo que fijan: el color de la
 * baldosa llega como `--c` (y por defecto es la marca, nunca un color inventado);
 * el icono y el avatar son decorativos porque el texto de al lado ya lo dice;
 * el avatar enseña el emoji del servidor o, si no hay, hasta dos iniciales.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { Avatar, initialsOf } from '../components/common/Avatar';
import { IconTile } from '../components/common/IconTile';
import { StatTile } from '../components/common/StatTile';
import { TrackIcon } from '../components/common/AppIcon';
import { fieldColorVar } from '../lib/trackGroups';
import tracksJson from '../../../content/curriculum/tracks.json';

afterEach(cleanup);

/** Lo único que cabe en una baldosa: un icono SVG propio que se cierra solo. */
const SOLO_UN_ICONO = /^<(TrackIcon|GameIcon|AppIcon)\b[^<>]*\/>$/;

describe('52.2b: IconTile', () => {
  it('lleva el color de su campo en --c y es decorativa', () => {
    const { container } = render(<IconTile color={fieldColorVar('track13')}>x</IconTile>);
    const el = container.firstElementChild as HTMLElement;
    expect(el.style.getPropertyValue('--c')).toBe('var(--le-field-security)');
    expect(el).toHaveAttribute('aria-hidden', 'true');
  });

  it('sin color, la marca', () => {
    const { container } = render(<IconTile>x</IconTile>);
    expect((container.firstElementChild as HTMLElement).style.getPropertyValue('--c')).toBe('var(--le-brand)');
  });
  // Nivel 2 de 0f119a48: axe marcó «{ }» en /_ui claro (3.32:1). El tinte da 3:1
  // a un icono, no 4.5:1 a un texto: dentro de una baldosa solo va un SVG.
  it('en la app nadie mete texto en una baldosa: solo GameIcon o TrackIcon', () => {
    const src = join(dirname(fileURLToPath(import.meta.url)), '..');
    const tsx = (d: string): string[] => readdirSync(d).flatMap((e) => {
      const f = join(d, e);
      if (statSync(f).isDirectory()) return e === 'test' ? [] : tsx(f);
      return e.endsWith('.tsx') ? [f] : [];
    });
    // §7 de 52.2: la versión anterior saltaba todo lo que empezara por `<`, así
    // que `<IconTile><span>{ }</span></IconTile>` pasaba. Ahora el contenido
    // entero tiene que ser un solo icono que se cierra solo.
    const ajenos = tsx(src).flatMap((f) =>
      [...readFileSync(f, 'utf8').matchAll(/<IconTile\b[^>]*>([\s\S]*?)<\/IconTile>/g)]
        .filter((m) => !SOLO_UN_ICONO.test(m[1].trim()))
        .map((m) => `${relative(src, f)}: ${m[1].trim()}`),
    );
    expect(ajenos).toEqual([]);
    // Tercer §7: una baldosa autocerrada con `children=` no la ve la regex.
    const autocerradas = tsx(src).flatMap((f) =>
      [...readFileSync(f, 'utf8').matchAll(/<IconTile\b[^>]*\bchildren=/g)].map(() => relative(src, f)),
    );
    expect(autocerradas).toEqual([]);
  });

  // Tercer §7 de 52.2: `TrackIcon` pinta su `fallback` como texto si la ruta no
  // tiene SVG, y para la regex eso «es un icono». Lo que se ve, renderizado:
  // cada ruta del catálogo pone en su baldosa una imagen y ni un carácter.
  it('cada ruta de tracks.json se pinta en su baldosa como imagen, sin texto', () => {
    const ids = (tracksJson as { tracks: { id: string }[] }).tracks.map((t) => t.id);
    expect(ids.length).toBeGreaterThan(30);
    const conTexto = ids.filter((id) => {
      const { container } = render(<IconTile><TrackIcon trackId={id} fallback="🎓" size={26} /></IconTile>);
      const malo = !container.querySelector('img') || (container.textContent ?? '').trim() !== '';
      cleanup();
      return malo;
    });
    expect(conTexto).toEqual([]);
  });

  it('la guarda de la baldosa caza texto envuelto en un elemento (§7 de 52.2)', () => {
    expect(SOLO_UN_ICONO.test('<span>{ }</span>')).toBe(false);
    expect(SOLO_UN_ICONO.test('{ }')).toBe(false);
    expect(SOLO_UN_ICONO.test('<TrackIcon trackId="track01" size={20} />x')).toBe(false);
    expect(SOLO_UN_ICONO.test('<TrackIcon trackId={tr.id} fallback={tr.icon || ICON_FALLBACK} size={28} />')).toBe(true);
    expect(SOLO_UN_ICONO.test('<GameIcon name="trofeo" size={32} />')).toBe(true);
  });
});

describe('52.2b: StatTile', () => {
  it('cifra, rótulo y línea opcional, en ese orden', () => {
    const { container } = render(<StatTile value="14 de 20" label="aciertos" sub="esta semana" />);
    expect(container.textContent).toBe('14 de 20aciertosesta semana');
    expect(screen.getByText('14 de 20')).toBeInTheDocument();
  });
});

describe('52.2b: Avatar', () => {
  it('con emoji del servidor, el emoji', () => {
    const { container } = render(<Avatar name="Ana García" emoji="🦊" />);
    const el = container.firstElementChild as HTMLElement;
    expect(el.textContent).toBe('🦊');
    expect(el.dataset.kind).toBe('emoji');
    expect(el).toHaveAttribute('aria-hidden', 'true');
  });

  it('sin emoji, las iniciales', () => {
    const { container } = render(<Avatar name="ana garcía" emoji={null} />);
    expect(container.firstElementChild!.textContent).toBe('AG');
  });

  it('iniciales: una palabra da dos letras, varias la primera y la última, vacío «?»', () => {
    expect(initialsOf('Bo')).toBe('BO');
    expect(initialsOf('Ana')).toBe('AN');
    expect(initialsOf('María José de la Vega')).toBe('MV');
    expect(initialsOf('  ')).toBe('?');
    expect(initialsOf('Ñandú')).toBe('ÑA');
  });
});
