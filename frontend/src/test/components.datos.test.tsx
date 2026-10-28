/**
 * 52.2b (ADR-82): IconTile, StatTile y Avatar. Lo que fijan: el color de la
 * baldosa llega como `--c` (y por defecto es la marca, nunca un color inventado);
 * el icono y el avatar son decorativos porque el texto de al lado ya lo dice;
 * el avatar enseña el emoji del servidor o, si no hay, hasta dos iniciales.
 */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { Avatar, initialsOf } from '../components/common/Avatar';
import { IconTile } from '../components/common/IconTile';
import { StatTile } from '../components/common/StatTile';
import { fieldColorVar } from '../lib/trackGroups';

afterEach(cleanup);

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
