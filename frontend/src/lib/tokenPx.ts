/**
 * ADR-79: algunas APIs piden el tamaño como número en px (Monaco,
 * `IEditorOptions.fontSize`) y no aceptan `var()`. En vez de un literal fuera
 * de la escala, leen el token de `design-tokens.css` en tiempo de ejecución.
 * Un token sin definir es un error de verdad: se lanza, no se inventa un tamaño.
 */
export function tokenPx(name: `--le-fs-${string}`): number {
  const root = document.documentElement;
  const style = getComputedStyle(root);
  const raw = style.getPropertyValue(name).trim();
  const n = parseFloat(raw);
  if (Number.isNaN(n)) throw new Error(`tokenPx: ${name} no está definido`);
  if (raw.endsWith('rem')) return n * (parseFloat(style.fontSize) || 16);
  return n;
}
