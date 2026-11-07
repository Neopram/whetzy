/**
 * 53.13 b (ADR-87 #9): BarChart, DonutChart y LineChart. ADR-60: un gráfico solo
 * dibuja cuentas observables, es decir, enteros no negativos (la misma regla que
 * `RingGauge`). Un valor que no lo sea invalida el gráfico entero (se pinta vacío
 * y marcado); no sale una barra a medias que parezca un dato. Un 0,73 es lo que
 * sale de un modelo, no de contar, y esta guarda lo rechaza. Cada gráfico es una
 * imagen con nombre que cita todos sus valores, porque es lo único que oye quien
 * no ve.
 */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import i18n from '../i18n';
import { BarChart, DENSE_FROM } from '../components/common/BarChart';
import { ARC_GAP, DonutChart } from '../components/common/DonutChart';
import { LineChart } from '../components/common/LineChart';
import { chartLabel, chartMax, isCount, validData, type ChartDatum } from '../lib/chartData';

beforeEach(async () => { await i18n.changeLanguage('es'); });
afterEach(cleanup);

const SEMANA: ChartDatum[] = [
  { label: 'Lun', value: 12 },
  { label: 'Mar', value: 25 },
  { label: 'Mié', value: 0 },
];

const CIRCUNFERENCIA = 2 * Math.PI * 42;

describe('53.13 b: chartData', () => {
  it('una cuenta es un entero no negativo', () => {
    expect([0, 1, 12, 1000].every(isCount)).toBe(true);
    expect([-1, NaN, Infinity, -Infinity].some(isCount)).toBe(false);
  });

  it('ADR-60: una fracción, como la estimación 0,73 del modelo, no es una cuenta', () => {
    expect([0.73, 12.5, 0.1 + 0.2, 1e-9].some(isCount)).toBe(false);
    expect(validData([{ label: 'Dominio', value: 0.73 }])).toBe(false);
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

  it('cada barra escribe su valor y su etiqueta, también el cero: el color no es la única señal', () => {
    const { container } = render(<BarChart label="x" data={SEMANA} />);
    const columnas = Array.from(container.querySelectorAll('[aria-hidden="true"]')).map((c) => c.textContent);
    expect(columnas).toEqual(['12Lun', '25Mar', '0Mié']);
  });

  it('el tono sale del dato y por defecto es la marca', () => {
    const { container } = render(
      <BarChart label="x" data={[{ label: 'a', value: 1, tone: 'strong' }, { label: 'b', value: 2 }]} />,
    );
    expect(Array.from(container.querySelectorAll('[data-tone]')).map((b) => b.getAttribute('data-tone')))
      .toEqual(['strong', 'brand']);
  });

  it('con un valor no válido se pinta vacío y marcado, lo dice en palabras y no hay barras', () => {
    const { container } = render(<BarChart label="Roto" data={[{ label: 'a', value: 3 }, { label: 'b', value: -1 }]} />);
    expect(container.firstElementChild).toHaveAttribute('data-invalid');
    expect(container.querySelectorAll('[data-tone]')).toHaveLength(0);
    expect(screen.getByRole('img', { name: 'Roto: sin datos válidos' })).toBeInTheDocument();
    expect(container.textContent).toContain('sin datos válidos');
  });

  it('una estimación fraccionaria (0,73) también lo invalida', () => {
    const { container } = render(<BarChart label="Dominio" data={[{ label: 'Seguridad', value: 0.73 }]} />);
    expect(container.firstElementChild).toHaveAttribute('data-invalid');
    expect(container.querySelectorAll('[data-tone]')).toHaveLength(0);
  });

  it('en inglés dice «no valid data»', async () => {
    await i18n.changeLanguage('en');
    render(<BarChart label="Broken" data={[{ label: 'a', value: -1 }]} />);
    expect(screen.getByRole('img', { name: 'Broken: no valid data' })).toBeInTheDocument();
  });

  it('con más de DENSE_FROM barras oculta el valor de encima; hasta ese número, no', () => {
    const serie = (n: number): ChartDatum[] => Array.from({ length: n }, (_, i) => ({ label: `d${i}`, value: i }));
    const justo = render(<BarChart label="x" data={serie(DENSE_FROM)} />);
    expect(justo.container.firstElementChild).not.toHaveAttribute('data-dense');
    justo.unmount();
    const denso = render(<BarChart label="x" data={serie(DENSE_FROM + 1)} />);
    expect(denso.container.firstElementChild).toHaveAttribute('data-dense');
    // El dato sigue entero en el nombre accesible.
    expect(denso.container.firstElementChild?.getAttribute('aria-label')).toContain(`d${DENSE_FROM} ${DENSE_FROM}`);
  });
});

describe('53.13 b: DonutChart', () => {
  const PARTES: ChartDatum[] = [
    { label: 'Aciertos', value: 23, tone: 'strong' },
    { label: 'Fallos', value: 41, tone: 'insufficient' },
  ];
  const largos = (container: HTMLElement) => Array.from(container.querySelectorAll('circle[data-tone]'))
    .map((c) => Number(c.getAttribute('stroke-dasharray')?.split(' ')[0]));

  it('es una imagen con nombre y la leyenda escribe cada parte con su valor', () => {
    const { container } = render(<DonutChart label="Aciertos y fallos" data={PARTES}>64</DonutChart>);
    expect(screen.getByRole('img', { name: 'Aciertos y fallos: Aciertos 23, Fallos 41' })).toBeInTheDocument();
    expect(container.textContent).toContain('Aciertos');
    expect(container.textContent).toContain('41');
    expect(container.textContent).toContain('64');
  });

  it('el centro es decoración: va aria-hidden y no entra en el nombre accesible', () => {
    const { container } = render(<DonutChart label="Aciertos y fallos" data={PARTES}>64 respuestas</DonutChart>);
    const centro = Array.from(container.querySelectorAll('span')).find((s) => s.textContent === '64 respuestas');
    expect(centro).toHaveAttribute('aria-hidden', 'true');
    expect(screen.getByRole('img', { name: /Aciertos y fallos/ }).getAttribute('aria-label')).not.toContain('64 respuestas');
  });

  it('un arco por parte con valor, cada uno con su fracción menos el hueco que los separa', () => {
    const { container } = render(<DonutChart label="x" data={PARTES} />);
    const [a, b] = largos(container);
    expect(largos(container)).toHaveLength(2);
    expect(a).toBeCloseTo(CIRCUNFERENCIA * (23 / 64) - ARC_GAP, 5);
    expect(b).toBeCloseTo(CIRCUNFERENCIA * (41 / 64) - ARC_GAP, 5);
    // Los dos arcos y sus dos huecos reparten toda la circunferencia.
    expect(a + b + 2 * ARC_GAP).toBeCloseTo(CIRCUNFERENCIA, 5);
  });

  it('el segundo arco arranca donde acaba el primero', () => {
    const { container } = render(<DonutChart label="x" data={PARTES} />);
    const [a, b] = Array.from(container.querySelectorAll('circle[data-tone]'));
    expect(Number(a.getAttribute('stroke-dashoffset'))).toBeCloseTo(0, 5);
    expect(Number(b.getAttribute('stroke-dashoffset'))).toBeCloseTo(-CIRCUNFERENCIA * (23 / 64), 5);
  });

  it('con una sola parte no hay hueco: el arco cierra la circunferencia entera', () => {
    const { container } = render(<DonutChart label="x" data={[{ label: 'A', value: 5 }, { label: 'B', value: 0 }]} />);
    expect(largos(container)).toHaveLength(1);
    expect(largos(container)[0]).toBeCloseTo(CIRCUNFERENCIA, 5);
    // La parte en cero no pinta arco, pero sigue en la leyenda.
    expect(container.textContent).toContain('B');
  });

  it('con total cero no hay arcos, pero tampoco se marca como no válido', () => {
    const { container } = render(<DonutChart label="x" data={[{ label: 'A', value: 0 }]} />);
    expect(container.querySelectorAll('circle[data-tone]')).toHaveLength(0);
    expect(container.firstElementChild).not.toHaveAttribute('data-invalid');
  });

  it('con un valor no válido se marca, lo dice en palabras y no pinta arcos ni leyenda', () => {
    const { container } = render(<DonutChart label="Roto" data={[{ label: 'A', value: NaN }]} />);
    expect(container.firstElementChild).toHaveAttribute('data-invalid');
    expect(container.querySelectorAll('circle[data-tone]')).toHaveLength(0);
    expect(container.querySelector('ul')).toBeNull();
    expect(screen.getByRole('img', { name: 'Roto: sin datos válidos' })).toBeInTheDocument();
  });
});

describe('53.13 b: LineChart', () => {
  const xs = (container: HTMLElement) => Array.from(container.querySelectorAll('circle')).map((c) => Number(c.getAttribute('cx')));

  it('es una imagen con nombre, con un punto y una etiqueta por dato', () => {
    const { container } = render(<LineChart label="Respuestas por día" data={SEMANA} />);
    expect(screen.getByRole('img', { name: 'Respuestas por día: Lun 12, Mar 25, Mié 0' })).toBeInTheDocument();
    expect(container.querySelectorAll('circle')).toHaveLength(3);
    expect(container.querySelectorAll('li')).toHaveLength(3);
  });

  it('cada punto cae en el centro de su columna, y el eje tiene esas mismas columnas', () => {
    const { container } = render(<LineChart label="x" data={SEMANA} />);
    const esperado = [0, 1, 2].map((i) => ((i + 0.5) / 3) * 100);
    xs(container).forEach((x, i) => expect(x).toBeCloseTo(esperado[i], 5));
    expect((container.querySelector('ul') as HTMLElement).style.getPropertyValue('--cols')).toBe('3');
  });

  it('con muchos puntos, el último no se sale por la derecha', () => {
    const { container } = render(<LineChart label="x" data={Array.from({ length: 30 }, (_, i) => ({ label: `${i}`, value: i }))} />);
    const x = xs(container);
    expect(Math.min(...x)).toBeGreaterThan(0);
    expect(Math.max(...x)).toBeLessThan(100);
    expect(x[29] - x[28]).toBeCloseTo(x[1] - x[0], 5);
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

  it('con un solo punto se pinta el punto, en el centro, y no la línea', () => {
    const { container } = render(<LineChart label="x" data={[{ label: 'Lun', value: 7 }]} />);
    expect(xs(container)).toEqual([50]);
    expect(container.querySelector('polyline')).toBeNull();
  });

  it('con un valor no válido se marca, lo dice en palabras y no dibuja nada', () => {
    const { container } = render(<LineChart label="Roto" data={[{ label: 'a', value: 1 }, { label: 'b', value: -5 }]} />);
    expect(container.firstElementChild).toHaveAttribute('data-invalid');
    expect(container.querySelector('polyline')).toBeNull();
    expect(container.querySelectorAll('circle')).toHaveLength(0);
    expect(screen.getByRole('img', { name: 'Roto: sin datos válidos' })).toBeInTheDocument();
  });
});
