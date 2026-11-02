export type Theme = 'light' | 'dark';
/** 47.3 (ADR-72): lo que el alumno elige. «system» sigue al aparato; Theme es
 *  lo que se pinta. */
export type ThemePreference = Theme | 'system';

const THEME_KEY = 'whetzy_theme';
const LIGHT_QUERY = '(prefers-color-scheme: light)';

function readPreference(): ThemePreference | null {
  try {
    const v = localStorage.getItem(THEME_KEY);
    if (v === 'light' || v === 'dark' || v === 'system') return v;
  } catch {
    /* storage unavailable */
  }
  return null;
}

function systemTheme(): Theme {
  try {
    return window.matchMedia?.(LIGHT_QUERY).matches ? 'light' : 'dark';
  } catch {
    return 'dark';
  }
}

/** Tema por defecto: oscuro, como la landing. */
export const DEFAULT_THEME_PREFERENCE: ThemePreference = 'dark';

export function getThemePreference(): ThemePreference {
  // Oscuro por defecto, como la landing (serie 34): el claro, o seguir al
  // sistema, solo si el alumno lo elige (Perfil o el engranaje de la barra).
  return readPreference() ?? DEFAULT_THEME_PREFERENCE;
}

/** El tema que se pinta: la preferencia, resuelta si es «system». */
export function getStoredTheme(): Theme {
  const pref = getThemePreference();
  return pref === 'system' ? systemTheme() : pref;
}

function paint(theme: Theme) {
  document.documentElement.setAttribute('data-theme', theme);
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', theme === 'dark' ? '#0A0E1A' : '#F5F7FB');
}

function store(pref: ThemePreference) {
  try {
    localStorage.setItem(THEME_KEY, pref);
  } catch {
    /* ignore */
  }
}

export function applyTheme(theme: Theme) {
  paint(theme);
  store(theme);
}

export function setThemePreference(pref: ThemePreference) {
  store(pref);
  paint(pref === 'system' ? systemTheme() : pref);
}

export function initTheme() {
  paint(getStoredTheme());
  try {
    // Con «system», el cambio de modo del aparato se ve sin recargar.
    window.matchMedia?.(LIGHT_QUERY).addEventListener?.('change', () => {
      if (getThemePreference() === 'system') paint(systemTheme());
    });
  } catch {
    /* matchMedia unavailable */
  }
}

export function toggleTheme(): Theme {
  const next: Theme = getStoredTheme() === 'light' ? 'dark' : 'light';
  applyTheme(next);
  return next;
}
