/**
 * 53.13 b (ADR-87 #9): lo común a los tres gráficos (barras, donut y línea).
 *
 * ADR-60: mientras el modelo no esté calibrado, un gráfico solo dibuja **cuentas
 * observables** (respuestas, aciertos, días, dominios con evidencia), nunca la
 * estimación de dominio del motor. Por eso un valor que no sea un **entero** no
 * negativo invalida el gráfico entero: se pinta vacío y marcado (`data-invalid`),
 * igual que `RingGauge`, y no una barra a medias. Un 0,73 es justo lo que sale
 * de un modelo, y una cuenta nunca es fraccionaria. (Una tasa de aciertos que
 * ADR-60 sí permite se dibuja con los aciertos y los intentos como dos cuentas.)
 */

/** Los colores del gráfico son los de las bandas de evidencia y la marca. */
export type ChartTone = 'brand' | 'strong' | 'developing' | 'insufficient' | 'unpracticed';

export interface ChartDatum {
  /** Lo que mide este punto, ya traducido («Seguridad», «lun»). */
  label: string;
  /** Una cuenta: un entero no negativo. */
  value: number;
  tone?: ChartTone;
}

/** Una cuenta observable: un entero no negativo (la misma regla que `RingGauge`). */
export function isCount(value: number): boolean {
  return Number.isInteger(value) && value >= 0;
}

/** Con datos y todos válidos. Un solo valor roto invalida el gráfico. */
export function validData(data: readonly ChartDatum[]): boolean {
  return data.length > 0 && data.every((d) => isCount(d.value));
}

/**
 * El nombre accesible: lo que es el gráfico y cada valor en palabras. El gráfico
 * entero es una imagen (`role="img"`), así que este texto es lo único que oye
 * quien usa un lector de pantalla.
 */
export function chartLabel(label: string, data: readonly ChartDatum[]): string {
  return `${label}: ${data.map((d) => `${d.label} ${d.value}`).join(', ')}`;
}

/** El mayor valor, con un suelo de 1 para no dividir entre cero. */
export function chartMax(data: readonly ChartDatum[]): number {
  return Math.max(1, ...data.map((d) => d.value));
}
