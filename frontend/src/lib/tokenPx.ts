/**
 * ADR-79: algunas APIs piden el tamaño como número en px (Monaco,
 * `IEditorOptions.fontSize`) y no aceptan `var()`. En vez de un literal fuera
 * de la escala, leen el token de `design-tokens.css` en tiempo de ejecución.
 * Sin el token (CSS sin cargar) no se inventa un número: devuelve `undefined`
 * y quien llama usa su valor por defecto. No lanza: la app no tiene
 * ErrorBoundary y un tamaño de letra no puede desmontarla.
 */
export function tokenPx(name: `--le-fs-${string}`): number | undefined {
  const root = document.documentElement;
  const style = getComputedStyle(root);
  const raw = style.getPropertyValue(name).trim();
  const n = parseFloat(raw);
  if (Number.isNaN(n)) return undefined;
  if (raw.endsWith('rem')) return n * (parseFloat(style.fontSize) || 16);
  return n;
}
