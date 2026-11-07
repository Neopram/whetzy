/**
 * 53.13 b (ADR-87 #9): BarChart, DonutChart y LineChart. ADR-60: un gráfico solo
 * dibuja cuentas observables. Un valor que no sea finito y no negativo invalida
 * el gráfico entero (se pinta vacío y marcado), igual que `RingGauge`; no sale
 * una barra a medias que parezca un dato. Cada gráfico es una imagen con nombre
 * que cita todos sus valores, porque es lo único que oye quien no ve.
 */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { BarChart } from '../components/common/BarChart';
import { DonutChart } from '../components/common/DonutChart';
import { LineChart } from '../components/common/LineChart';
import { chartLabel, chartMax, isCount, validData, type ChartDatum } from '../lib/chartData';

afterEach(cleanup);

const SEMANA: ChartDatum[] = [
  { label: 'Lun', value: 12 },
  { label: 'Mar', value: 25 },
  { label: 'Mié', value: 0 },
];

describe('53.13 b: chartData', () => {
  it('una cuenta es finita y no negativa', () => {
    expect([0, 1, 12.5].every(isCount)).toBe(true);
    expect([-1, NaN, Infinity, -Infinity].some(isCount)).toBe(false);
  });

  it('un solo valor roto invalida todos los datos, y sin datos tampoco vale', () => {
    expect(validData(SEMANA)).toBe(true);
    expect(validData([...SEMANA, { label: 'Jue', value: -2 }])).toBe(false);
    expect(validData([{ label: 'Jue', value: NaN }])).toBe(false);
    expect(validData([])).toBe(false);
  });

  it('el nombre accesible dice qué es y cada valor', () => {
    expect(chartLabel('Respuestas por día', SEMANA)).toBe('Respuestas por día: Lun 12, Mar 25, Mié 0');
  });

  it('el máximo tiene suelo de 1 para no dividir entre cero', () => {
    expect(chartMax([{ label: 'a', value: 0 }])).toBe(1);
    expect(chartMax(SEMANA)).toBe(25);
  });
});

describe('53.13 b: BarChart', () => {
  it('es una imagen con nombre que cita cada valor', () => {
    render(<BarChart label="Respuestas por día" data={SEMANA} />);
    expect(screen.getByRole('img', { name: 'Respuestas por día: Lun 12, Mar 25, Mié 0' })).toBeInTheDocument();
  });

  it('la altura de cada barra es su valor sobre el máximo, y un cero sigue siendo una marca', () => {
    const { container } = render(<BarChart label="x" data={SEMANA} />);
    const alturas = Array.from(container.querySelectorAll<HTMLElement>('[data-tone]'))
      .map((b) => Number(b.style.getPropertyValue('--bar')));
    expect(alturas).toEqual([12 / 25, 1, 0]);
  });

  it('cada barra lleva su valor y su etiqueta escritos: el color no es la única señal', () => {
    const { container } = render(<BarChart label="x" data={SEMANA} />);
    expect(container.textContent).toContain('Lun');
    expect(container.textContent).toContain('25');
  });

  it('el tono sale del dato y por defecto es la marca', () => {
    const { container } = render(
      <BarChart label="x" data={[{ label: 'a', value: 1, tone: 'strong' }, { label: 'b', value: 2 }]} />,
    );
    expect(Array.from(container.querySelectorAll('[data-tone]')).map((b) => b.getAttribute('data-tone')))
      .toEqual(['strong', 'brand']);
  });

  it('con un valor no válido se pinta vacío y marcado, sin barras', () => {
    const { container } = render(<BarChart label="Roto" data={[{ label: 'a', value: 3 }, { label: 'b', value: -1 }]} />);
    expect(container.firstElementChild).toHaveAttribute('data-invalid');
    expect(container.querySelectorAll('[data-tone]')).toHaveLength(0);
    expect(screen.getByRole('img', { name: 'Roto' })).toBeInTheDocument();
  });
});

describe('53.13 b: DonutChart', () => {
  const PARTES: ChartDatum[] = [
    { label: 'Aciertos', value: 23, tone: 'strong' },
    { label: 'Fallos', value: 41, tone: 'insufficient' },
  ];

  it('es una imagen con nombre y la leyenda escribe cada parte con su valor', () => {
    const { container } = render(<DonutChart label="Aciertos y fallos" data={PARTES}>64</DonutChart>);
    expect(screen.getByRole('img', { name: 'Aciertos y fallos: Aciertos 23, Fallos 41' })).toBeInTheDocument();
    expect(container.textContent).toContain('Aciertos');
    expect(container.textContent).toContain('41');
    expect(container.textContent).toContain('64');
  });

  it('un arco por parte con valor, y los arcos reparten toda la circunferencia', () => {
    const { container } = render(<DonutChart label="x" data={PARTES} />);
    const arcos = Array.from(container.querySelectorAll('circle[data-tone]'));
    expect(arcos).toHaveLength(2);
    const largos = arcos.map((c) => Number(c.getAttribute('stroke-dasharray')?.split(' ')[0]));
    const circunferencia = 2 * Math.PI * 42;
    expect(largos[0] + largos[1]).toBeCloseTo(circunferencia, 5);
    expect(largos[0] / circunferencia).toBeCloseTo(23 / 64, 5);
  });

  it('el segundo arco arranca donde acaba el primero', () => {
    const { container } = render(<DonutChart label="x" data={PARTES} />);
    const [a, b] = Array.from(container.querySelectorAll('circle[data-tone]'));
    const circunferencia = 2 * Math.PI * 42;
    expect(Number(a.getAttribute('stroke-dashoffset'))).toBeCloseTo(0, 5);
    expect(Number(b.getAttribute('stroke-dashoffset'))).toBeCloseTo(-circunferencia * (23 / 64), 5);
  });

  it('una parte en cero no pinta arco pero sigue en la leyenda', () => {
    const { container } = render(
      <DonutChart label="x" data={[{ label: 'A', value: 5 }, { label: 'B', value: 0 }]} />,
    );
    expect(container.querySelectorAll('circle[data-tone]')).toHaveLength(1);
    expect(container.textContent).toContain('B');
  });

  it('con total cero no hay arcos, pero tampoco se marca como no válido', () => {
    const { container } = render(<DonutChart label="x" data={[{ label: 'A', value: 0 }]} />);
    expect(container.querySelectorAll('circle[data-tone]')).toHaveLength(0);
    expect(container.firstElementChild).not.toHaveAttribute('data-invalid');
  });

  it('con un valor no válido se marca y no pinta arcos ni leyenda', () => {
    const { container } = render(<DonutChart label="Roto" data={[{ label: 'A', value: NaN }]} />);
    expect(container.firstElementChild).toHaveAttribute('data-invalid');
    expect(container.querySelectorAll('circle[data-tone]')).toHaveLength(0);
    expect(container.querySelector('ul')).toBeNull();
  });
});

describe('53.13 b: LineChart', () => {
  it('es una imagen con nombre, con un punto y una etiqueta por dato', () => {
    const { container } = render(<LineChart label="Respuestas por día" data={SEMANA} />);
    expect(screen.getByRole('img', { name: 'Respuestas por día: Lun 12, Mar 25, Mié 0' })).toBeInTheDocument();
    expect(container.querySelectorAll('circle')).toHaveLength(3);
    expect(container.querySelectorAll('li')).toHaveLength(3);
  });

  it('la línea une todos los puntos; el mayor valor queda arriba y el cero abajo', () => {
    const { container } = render(<LineChart label="x" data={SEMANA} />);
    const puntos = (container.querySelector('polyline')?.getAttribute('points') ?? '').split(' ')
      .map((p) => p.split(',').map(Number));
    expect(puntos).toHaveLength(3);
    const [, y12] = puntos[0];
    const [, y25] = puntos[1];
    const [, y0] = puntos[2];
    expect(y25).toBeLessThan(y12);
    expect(y12).toBeLessThan(y0);
  });

  it('con un solo punto se pinta el punto y no la línea', () => {
    const { container } = render(<LineChart label="x" data={[{ label: 'Lun', value: 7 }]} />);
    expect(container.querySelectorAll('circle')).toHaveLength(1);
    expect(container.querySelector('polyline')).toBeNull();
  });

  it('con un valor no válido se marca y no dibuja nada', () => {
    const { container } = render(<LineChart label="Roto" data={[{ label: 'a', value: 1 }, { label: 'b', value: -5 }]} />);
    expect(container.firstElementChild).toHaveAttribute('data-invalid');
    expect(container.querySelector('polyline')).toBeNull();
    expect(container.querySelectorAll('circle')).toHaveLength(0);
  });
});
