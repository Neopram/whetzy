/**
 * 47.1 (ADR-60, ADR-72): la barra de bandas cuenta skills, no dibuja un
 * porcentaje. Cada tramo crece en proporción a su recuento (`flex-grow`), sin
 * ningún «%» en el DOM ni en el estilo, y el lector de pantalla oye los tres
 * recuentos en el idioma del alumno.
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { BandBar } from '../components/common/BandBar';

afterEach(cleanup);
beforeEach(async () => { await i18n.changeLanguage('es'); });

describe('BandBar', () => {
  it('un tramo por banda con su recuento, sin porcentajes', () => {
    const { container } = render(<BandBar strong={3} developing={7} insufficient={9} />);
    const bar = screen.getByRole('img');
    expect(bar).toHaveAccessibleName('Fuerte 3 · En desarrollo 7 · Evidencia insuficiente 9');
    const segs = container.querySelectorAll('[data-band]');
    expect([...segs].map((s) => [s.getAttribute('data-band'), (s as HTMLElement).style.flexGrow]))
      .toEqual([['strong', '3'], ['developing', '7'], ['insufficient', '9']]);
    expect(container.innerHTML).not.toMatch(/%/);
  });

  it('una banda vacía no pinta tramo, pero el recuento sí se dice', () => {
    const { container } = render(<BandBar strong={0} developing={2} insufficient={0} />);
    expect(container.querySelectorAll('[data-band]')).toHaveLength(1);
    expect(screen.getByRole('img')).toHaveAccessibleName('Fuerte 0 · En desarrollo 2 · Evidencia insuficiente 0');
  });

  it('con la leyenda, enseña los tres recuentos en texto', () => {
    render(<BandBar strong={1} developing={1} insufficient={4} legend />);
    expect(screen.getByText('Evidencia insuficiente')).toBeInTheDocument();
    expect(screen.getByText('4')).toBeInTheDocument();
  });

  it('en inglés', async () => {
    await i18n.changeLanguage('en');
    render(<BandBar strong={2} developing={0} insufficient={1} />);
    expect(screen.getByRole('img')).toHaveAccessibleName('Strong 2 · Developing 0 · Not enough evidence 1');
  });
});
