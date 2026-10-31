/**
 * 53.2 (ADR-86 #6): TrackCover y DecorPiece. La portada de una ruta usa el arte
 * de su campo si la lámina maestra lo trae (programación, nube, seguridad) y, si
 * no, la portada en CSS con el icono de la ruta; el color es siempre el del campo
 * (nunca uno por ruta) y todo es decorativo.
 */
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render } from '@testing-library/react';
import { COVER_ART, DecorPiece, TrackCover } from '../components/common/NeonArt';

afterEach(cleanup);

describe('53.2: TrackCover', () => {
  it.each([
    ['track01', 'programming'],
    ['track08', 'cloudInfra'],
    ['track42', 'security'],
  ])('%s usa la portada dibujada de su campo (%s)', (id, campo) => {
    const { container } = render(<TrackCover trackId={id} />);
    const cover = container.firstElementChild as HTMLElement;
    expect(cover.dataset.cover).toBe(campo);
    expect(cover.getAttribute('aria-hidden')).toBe('true');
    expect(container.querySelector('img')?.getAttribute('src')).toBe(`/arte/portadas/${campo}.webp`);
  });

  it.each(['track04', 'track06', 'track46'])('%s (campo sin arte) compone la portada en CSS con su icono', (id) => {
    const { container } = render(<TrackCover trackId={id} />);
    const cover = container.firstElementChild as HTMLElement;
    expect(cover.dataset.cover).toBe('css');
    const srcs = [...container.querySelectorAll('img')].map((i) => i.getAttribute('src'));
    expect(srcs).toEqual(['/arte/piezas/pedestal_redondo.webp', `/iconos/tracks/${id}.webp`]);
    expect(cover.style.getPropertyValue('--c')).toMatch(/^var\(--le-field-/);
  });

  it('una ruta sin campo cae en CSS con el color de marca, sin inventar uno', () => {
    const { container } = render(<TrackCover trackId="track99" />);
    const cover = container.firstElementChild as HTMLElement;
    expect(cover.dataset.cover).toBe('css');
    expect(cover.style.getPropertyValue('--c')).toBe('var(--le-brand)');
  });

  it('solo tres campos tienen arte: los demás no se inventan portada', () => {
    expect([...COVER_ART].sort()).toEqual(['cloudInfra', 'programming', 'security']);
  });
});

describe('53.2: DecorPiece', () => {
  it('pinta la pieza, decorativa y perezosa', () => {
    const { container } = render(<DecorPiece name="bloque_cubos" size={64} />);
    const img = container.querySelector('img');
    expect(img?.getAttribute('src')).toBe('/arte/piezas/bloque_cubos.webp');
    expect(img?.getAttribute('aria-hidden')).toBe('true');
    expect(img?.getAttribute('alt')).toBe('');
    expect(img?.getAttribute('loading')).toBe('lazy');
    expect(img?.getAttribute('width')).toBe('64');
  });
});
