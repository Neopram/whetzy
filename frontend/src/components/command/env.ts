/**
 * En qué entorno corre esta pestaña, sacado del host y nada más: no hay una
 * variable que lo diga y no se inventa. `whetzy.com` es producción, un
 * `*.pages.dev` es una vista previa de Cloudflare y localhost es desarrollo.
 */
export type EnvKind = 'prod' | 'preview' | 'local' | 'unknown';

export function describeEnv(hostname: string): EnvKind {
  const h = hostname.toLowerCase();
  if (h === 'whetzy.com' || h === 'www.whetzy.com') return 'prod';
  if (h.endsWith('.pages.dev')) return 'preview';
  if (h === 'localhost' || h === '127.0.0.1' || h === '[::1]') return 'local';
  return 'unknown';
}

/** ⌘K en Mac, Ctrl K en el resto. Solo es la etiqueta: el atajo acepta las dos. */
export function shortcutLabel(platform: string): string {
  return /mac|iphone|ipad/i.test(platform) ? '⌘K' : 'Ctrl K';
}
