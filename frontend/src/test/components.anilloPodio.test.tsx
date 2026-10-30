/**
 * 52.2c (ADR-82): RingGauge y Podium. El anillo pinta una cuenta (value de
 * max) y solo enteros: un 0,84 de 1 es un porcentaje del modelo disfrazado y
 * sale vacío y marcado (ADR-60). El podio es una lista ordenada de verdad que
 * el CSS coloca 2-1-3.
 */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { Podium } from '../components/common/Podium';
import { RingGauge } from '../components/common/RingGauge';

afterEach(cleanup);

const arco = (c: HTMLElement) => c.querySelectorAll('circle')[1].getAttribute('stroke-dasharray')!;
const relleno = (c: HTMLElement) => {
  const [a, total] = arco(c).split(' ').map(Number);
  return a / total;
};

describe('52.2c: RingGauge', () => {
  it('pinta la cuenta: 5 de 7 llena 5/7 del anillo, con su etiqueta', () => {
    render(<RingGauge value={5} max={7} band="developing" label="5 de 7 respuestas">5/7</RingGauge>);
    const ring = screen.getByRole('img', { name: '5 de 7 respuestas' });
    expect(relleno(ring)).toBeCloseTo(5 / 7, 5);
    expect(ring.dataset.band).toBe('developing');
    expect(ring).not.toHaveAttribute('data-invalid');
  });

  it('más de max se queda lleno, no se sale', () => {
    render(<RingGauge value={9} max={7} label="9 de 7" />);
    expect(relleno(screen.getByRole('img'))).toBeCloseTo(1, 5);
  });

  it('una probabilidad (0,84 de 1) no se pinta: vacío y marcado', () => {
    render(<RingGauge value={0.84} max={1} label="no" />);
    const ring = screen.getByRole('img');
    expect(relleno(ring)).toBe(0);
    expect(ring).toHaveAttribute('data-invalid');
  });

  it('max 0 o negativos tampoco', () => {
    const { container } = render(<><RingGauge value={0} max={0} label="a" /><RingGauge value={-1} max={7} label="b" /></>);
    for (const r of Array.from(container.querySelectorAll('[role="img"]'))) expect(r).toHaveAttribute('data-invalid');
  });

  it('el arco va bajo el dial de efectos', () => {
    render(<RingGauge value={3} max={7} label="x" />);
    expect(screen.getByRole('img').querySelectorAll('circle')[1]).toHaveAttribute('data-fx', 'grow');
  });
});

describe('52.2c: Podium', () => {
  const E = [
    { id: 1, name: 'Ana', value: '1.240 XP', you: true },
    { id: 2, name: 'Bo', value: '980 XP' },
    { id: 3, name: 'Cy', value: '700 XP' },
    { id: 4, name: 'Di', value: '500 XP' },
  ];

  it('lista ordenada 1-2-3 para el lector, colocada 2-1-3, y solo tres', () => {
    render(<Podium entries={E} label="Podio de la semana" />);
    const items = screen.getAllByRole('listitem');
    expect(items.map((li) => li.dataset.rank)).toEqual(['1', '2', '3']);
    expect(items.map((li) => li.style.order)).toEqual(['1', '0', '2']);
    expect(screen.getByRole('list', { name: 'Podio de la semana' }).tagName).toBe('OL');
    expect(screen.queryByText('Di')).toBeNull();
  });

  it('«tú» lleva el anillo', () => {
    const { container } = render(<Podium entries={E} label="p" />);
    expect(container.querySelectorAll('[data-kind]')[0].className).toMatch(/highlight/);
  });
});
