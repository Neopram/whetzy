import type { SignupAttribution } from '../lib/attribution';
import type { EvidenceBand } from '../lib/evidenceBand';
// Same-origin by default: in dev, Vite proxies /api → backend (see vite.config.ts);
// in production set VITE_API_URL to the deployed backend origin + /api/v1.
/** Error de API que conserva el código HTTP.
 *
 *  Sin esto, quien llama recibe un `Error` con un mensaje y no puede separar
 *  «tus credenciales no valen» (401, hay que cerrar sesión) de «el servidor
 *  está reiniciando» (502, hay que esperar). `status` es `null` cuando la
 *  petición ni siquiera llegó a salir.
 */
/** Forma del `detail` del 429 de cupo Free (`content_quota.quota_detail`, 39.4/39.34). */
export interface QuotaErrorDetail {
  code: 'free_daily_quota';
  kind: 'questions' | 'lessons';
  limit: number;
  resets_at: string;
}

export class ApiError extends Error {
  readonly status: number | null;
  /** El `detail` crudo del backend — string en la mayoría de errores, o un
   *  objeto estructurado como `QuotaErrorDetail` para el cupo Free. `message`
   *  siempre queda como una cadena comparable (el `code` cuando `detail` es
   *  un objeto), así que el patrón `err.message === 'tutor_daily_limit'` que
   *  ya usa WhyButton.tsx sigue funcionando sin cambios. */
  readonly detail: unknown;

  constructor(message: string, status: number | null, detail?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }

  /** Fallo de red o servidor caído: reintentar tiene sentido. */
  get esTransitorio(): boolean {
    return this.status === null || this.status >= 500;
  }
}

/** True si este error es el 429 del cupo diario Free (39.4/39.34), con el
 *  `detail` estructurado (kind, limit, resets_at) ya validado. */
export function isQuotaError(err: unknown): err is ApiError & { detail: QuotaErrorDetail } {
  return (
    err instanceof ApiError &&
    err.status === 429 &&
    typeof err.detail === 'object' &&
    err.detail !== null &&
    (err.detail as { code?: unknown }).code === 'free_daily_quota'
  );
}

const BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

/** Creates a cryptographically random UUIDv4 for an Owner mutation. */
export function createAdminIdempotencyKey(): string {
  return crypto.randomUUID();
}

const ADMIN_ACTION_KEY_PREFIX = 'whetzy:admin-action-key:v2:';
const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function canonicalAdminCommand(value: unknown): string {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(canonicalAdminCommand).join(',')}]`;
  const record = value as Record<string, unknown>;
  return `{${Object.keys(record).sort().map((key) =>
    `${JSON.stringify(key)}:${canonicalAdminCommand(record[key])}`,
  ).join(',')}}`;
}

async function adminActionStorageKey(
  action: string,
  targetRef: string,
  command: unknown,
): Promise<string> {
  const canonical = canonicalAdminCommand({ action, targetRef, command });
  if (!globalThis.crypto?.subtle) {
    throw new Error('owner_action_key_crypto_unavailable');
  }
  const digest = await globalThis.crypto.subtle.digest(
    'SHA-256',
    new TextEncoder().encode(canonical),
  );
  const fingerprint = Array.from(new Uint8Array(digest), (byte) =>
    byte.toString(16).padStart(2, '0'),
  ).join('');
  return ADMIN_ACTION_KEY_PREFIX
    + encodeURIComponent(action)
    + ':'
    + encodeURIComponent(targetRef)
    + ':'
    + fingerprint;
}

/**
 * Reuses an Owner mutation key across retries and page reloads in this tab.
 * Only action/resource + a SHA-256 command fingerprint are stored; reason,
 * request body, recipient address and other payload text never enter storage.
 */
export async function getAdminIdempotencyKey(
  action: string,
  targetRef: string,
  command: unknown,
): Promise<string> {
  const storageKey = await adminActionStorageKey(action, targetRef, command);
  try {
    const stored = sessionStorage.getItem(storageKey);
    if (stored !== null) {
      if (UUID_V4.test(stored)) return stored;
      throw new Error('stored_owner_action_key_invalid');
    }

    const created = createAdminIdempotencyKey();
    sessionStorage.setItem(storageKey, created);
    if (sessionStorage.getItem(storageKey) !== created) {
      throw new Error('owner_action_key_persistence_failed');
    }
    return created;
  } catch {
    // Fail closed: never send a privileged mutation with a newly minted key if
    // this tab cannot guarantee reuse after a lost response/reload.
    throw new Error('owner_action_key_storage_unavailable');
  }
}

/** Removes only the matching command key after the server confirms success. */
export async function clearAdminIdempotencyKey(
  action: string,
  targetRef: string,
  command: unknown,
): Promise<void> {
  const storageKey = await adminActionStorageKey(action, targetRef, command);
  try {
    sessionStorage.removeItem(storageKey);
  } catch {
    // The request already succeeded; stale local storage cannot undo it.
  }
}
// Requests are bounded so a provider/network/database stall cannot leave a
// screen loading forever. A timeout is deliberately NOT retried: for POSTs,
// the server may have committed the operation even when the response was lost.
const DEFAULT_API_TIMEOUT_MS = 30_000;
const TUTOR_API_TIMEOUT_MS = 45_000;
const EXPORT_API_TIMEOUT_MS = 60_000;

function timeoutForPath(path: string): number {
  if (path.startsWith('/tutor/')) return TUTOR_API_TIMEOUT_MS;
  if (path === '/export/data') return EXPORT_API_TIMEOUT_MS;
  return DEFAULT_API_TIMEOUT_MS;
}

function createAbortError(reason?: unknown): Error {
  if (reason instanceof Error) return reason;
  return new DOMException('The operation was aborted by the caller.', 'AbortError');
}

async function withRequestTimeout<T>(
  operation: (signal: AbortSignal) => Promise<T>,
  timeoutMs: number,
  externalSignal?: AbortSignal | null,
): Promise<T> {
  if (externalSignal?.aborted) throw createAbortError(externalSignal.reason);

  const controller = new AbortController();
  let timedOut = false;
  let timeoutHandle: ReturnType<typeof setTimeout> | undefined;
  let rejectTimeout: ((reason: unknown) => void) | undefined;
  let rejectCallerAbort: ((reason: unknown) => void) | undefined;

  const timeoutPromise = new Promise<never>((_resolve, reject) => {
    rejectTimeout = reject;
  });
  const callerAbortPromise = new Promise<never>((_resolve, reject) => {
    rejectCallerAbort = reject;
  });
  const abortFromCaller = () => {
    controller.abort(externalSignal?.reason);
    rejectCallerAbort?.(createAbortError(externalSignal?.reason));
  };

  externalSignal?.addEventListener('abort', abortFromCaller, { once: true });
  timeoutHandle = setTimeout(() => {
    timedOut = true;
    controller.abort();
    rejectTimeout?.(new Error('request_deadline_exceeded'));
  }, timeoutMs);

  try {
    // Race the deadline as well as aborting fetch. This bounds callers even if
    // a mocked/custom transport or a body reader fails to observe AbortSignal.
    const operationPromise = Promise.resolve().then(() => {
      if (controller.signal.aborted) {
        throw createAbortError(externalSignal?.reason);
      }
      return operation(controller.signal);
    });
    return await Promise.race([operationPromise, timeoutPromise, callerAbortPromise]);
  } catch (error) {
    if (timedOut) {
      throw new ApiError(
        'Request timed out. Refresh to confirm the latest state before retrying.',
        408,
        { code: 'request_timeout', outcome: 'unknown', timeout_ms: timeoutMs },
      );
    }
    throw error;
  } finally {
    if (timeoutHandle !== undefined) clearTimeout(timeoutHandle);
    externalSignal?.removeEventListener('abort', abortFromCaller);
  }
}

/** Detects a client timeout where the server-side outcome may be unknown. */
export function isRequestTimeout(err: unknown): err is ApiError {
  return (
    err instanceof ApiError &&
    err.status === 408 &&
    typeof err.detail === 'object' &&
    err.detail !== null &&
    (err.detail as { code?: unknown }).code === 'request_timeout'
  );
}

/** Origen de la API para cualquier `fetch` fuera de este modulo. Una ruta
 *  relativa ('/api/v1/...') en produccion va a Cloudflare, no al backend
 *  (incidente de login 2026-09-24); `test/api.baseUrl.test.ts` lo vigila. */
export const API_BASE_URL = BASE_URL;

/** A bounded JSON request for product surfaces that need a non-standard route.
 *  The deadline covers both response headers and JSON body parsing. For a
 *  mutation timeout, callers must reconcile state before attempting another
 *  submission because the server may already have committed it.
 */
export interface TimedJsonResponse<T> {
  response: Response;
  data: T | null;
}

export async function fetchJsonWithTimeout<T = unknown>(
  input: RequestInfo | URL,
  init: RequestInit = {},
  timeoutMs = DEFAULT_API_TIMEOUT_MS,
): Promise<TimedJsonResponse<T>> {
  const { signal: externalSignal, ...requestInit } = init;
  return withRequestTimeout(async (signal) => {
    const response = await fetch(input, { ...requestInit, signal });
    let data: T | null = null;
    if (response.status !== 204) {
      try {
        data = await response.json() as T;
      } catch (error) {
        // An abort is control flow, not an empty body. In particular, preserve
        // the request deadline so withRequestTimeout can report outcome=unknown.
        if (signal.aborted) throw error;
        // Empty or non-JSON bodies are valid for some side-effect endpoints.
        data = null;
      }
    }
    return { response, data };
  }, timeoutMs, externalSignal);
}

// Migration cleanup: remove legacy localStorage tokens from pre-cookie auth.
// The backend now sets HttpOnly cookies; these keys are no longer written.
(function clearLegacyTokens() {
  try {
    localStorage.removeItem('whetzy_access_token');
    localStorage.removeItem('whetzy_refresh_token');
  } catch {
    /* storage unavailable */
  }
})();

const LOGGED_IN_COOKIE = 'whetzy_logged_in';

function hasCookie(name: string): boolean {
  try {
    return document.cookie.split(';').some((c) => c.trim().startsWith(name + '='));
  } catch {
    return false;
  }
}

/** Solo fiable cuando frontend y backend comparten dominio (desarrollo local):
 *  `whetzy_logged_in` es un cookie host-only del dominio que respondió al
 *  login, así que en producción (`whetzy.com` contra
 *  `api-production-9751.up.railway.app`, dominios distintos) nunca es
 *  visible aquí, entre o no la sesión (30.9). `App.tsx` ya no confía en
 *  esto para decidir el estado inicial: siempre pregunta a `/auth/me`. */
export function isAuthenticated(): boolean {
  return hasCookie(LOGGED_IN_COOKIE);
}

/** Antes no llamaba a nada («el servidor limpia los cookies vía
 *  /auth/logout» era el comentario, pero /auth/logout nunca se invocaba):
 *  cerrar sesión solo borraba el estado local, y las cookies HttpOnly
 *  seguían siendo válidas en el navegador — al recargar, la sesión "cerrada"
 *  volvía. Best-effort: si ya no hay sesión que revocar, el 401 se ignora. */
export async function logout(): Promise<void> {
  try {
    // 0.13 (revisión del dueño): `retry=true` (el valor por defecto) hacía que
    // un 401 aquí mismo disparase tryRefresh() y, al fallar también, volviera
    // a llamar a onSessionExpired() -- que es signOut() en App.tsx, que llama
    // otra vez a logout() sin esperar. Bucle infinito: una sesión caducada de
    // verdad golpeaba /auth/logout y /auth/refresh sin parar mientras la
    // pestaña siguiera abierta. `retry=false` corta la cadena en el origen:
    // esta llamada nunca necesita reintentar un refresh (si la sesión ya no
    // vale, cerrarla "falla" en el sentido de que el servidor ya la dio por
    // cerrada, que es exactamente lo que se quería).
    await request('/auth/logout', { method: 'POST' }, false);
  } catch {
    /* la sesión ya no era válida, o no hay red: no hay nada más que hacer aquí */
  } finally {
    forgetTokens();
  }
}

/** 43.1 (ADR-65 D1; el dueño eligió `sessionStorage` el 2026-10-17). Safari en
 *  iPhone no manda las cookies de la API desde `whetzy.com`, porque para él son
 *  de terceros. Tras el registro, `/auth/me` llegaba sin sesión y la app volvía
 *  a la portada.
 *
 *  Puente hasta que la cookie sea de `.whetzy.com` (H.61; la API ya está en
 *  `api.whetzy.com` desde #228): tras el login,
 *  `bridgeIfCookiesBlocked` prueba `/auth/me` solo con la cookie.
 *  - Si responde, no se guarda nada: la sesión sigue en cookies HttpOnly.
 *  - Si da 401, los tokens que el login ya devuelve en el JSON se guardan en
 *    `sessionStorage` (dura la pestaña y sobrevive a la recarga de página
 *    completa de `App.tsx`) y viajan como `Authorization: Bearer`, que el
 *    backend lee antes que la cookie. Nunca en `localStorage`: ver
 *    `clearLegacyTokens`. */
const BRIDGE_KEY = 'whetzy_session_bridge';
let accessToken: string | null = null;
let refreshToken: string | null = null;

(function loadBridge() {
  try {
    const raw = sessionStorage.getItem(BRIDGE_KEY);
    if (raw) {
      const b = JSON.parse(raw) as { access?: unknown; refresh?: unknown };
      if (typeof b.access === 'string' && typeof b.refresh === 'string') {
        accessToken = b.access;
        refreshToken = b.refresh;
      }
    }
  } catch {
    /* storage unavailable */
  }
})();

function tokensOf(body: unknown): { access: string; refresh: string } | null {
  const b = body as { access_token?: unknown; refresh_token?: unknown } | null;
  return b && typeof b.access_token === 'string' && typeof b.refresh_token === 'string'
    ? { access: b.access_token, refresh: b.refresh_token }
    : null;
}

function storeBridge(t: { access: string; refresh: string }): void {
  accessToken = t.access;
  refreshToken = t.refresh;
  try {
    sessionStorage.setItem(BRIDGE_KEY, JSON.stringify(t));
  } catch {
    /* modo privado: queda en memoria */
  }
}

function forgetTokens(): void {
  accessToken = null;
  refreshToken = null;
  try {
    sessionStorage.removeItem(BRIDGE_KEY);
  } catch {
    /* storage unavailable */
  }
}

/** Tras un login: si la cookie recién puesta no llega a la API, activa el puente. */
async function bridgeIfCookiesBlocked(body: unknown): Promise<void> {
  const t = tokensOf(body);
  if (!t) return;
  forgetTokens();
  try {
    const probe = await withRequestTimeout(
      (signal) => fetch(`${BASE_URL}/auth/me`, {
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        signal,
      }),
      DEFAULT_API_TIMEOUT_MS,
    );
    if (probe.status === 401) storeBridge(t);
  } catch {
    /* sin red: no se sabe; la cookie sigue siendo la vía */
  }
}

function getHeaders(): HeadersInit {
  return accessToken
    ? { 'Content-Type': 'application/json', Authorization: `Bearer ${accessToken}` }
    : { 'Content-Type': 'application/json' };
}

/** 0.13: App.tsx se suscribe aquí una vez, al montar, para enterarse de un
 *  401 definitivo (sesión caducada de verdad, no un fallo de red) pase donde
 *  pase — antes solo el chequeo inicial (`hydrateFromApi` en App.tsx)
 *  reaccionaba a un 401; cualquier otra llamada a mitad de sesión (una
 *  respuesta de quiz, Home recargando sus datos…) dejaba al usuario viendo
 *  un error genérico de ese componente, sin ninguna salida de vuelta al
 *  login — la sesión seguía "cerrada" en el servidor pero la app actuaba
 *  como si siguiera abierta. */
let onSessionExpired: (() => void) | null = null;

export function setOnSessionExpired(cb: (() => void) | null): void {
  onSessionExpired = cb;
}

/** 42.3: el refresh en curso, compartido. Con el access token caducado, Home
 *  pide varias cosas a la vez y cada 401 lanzaba su propio `POST
 *  /auth/refresh` con el mismo refresh token; si el backend lo rota, el
 *  segundo llega con uno gastado, da 401 y `forgetTokens()` tira la sesión que
 *  el primero acababa de renovar. Ahora todas esperan al mismo, y se suelta al
 *  terminar (bien o mal) para que el próximo 401 vuelva a intentarlo. */
type RefreshResult = 'refreshed' | 'unauthorized' | 'unavailable';
let refreshInFlight: Promise<RefreshResult> | null = null;

function tryRefresh(): Promise<RefreshResult> {
  refreshInFlight ??= doRefresh().finally(() => {
    refreshInFlight = null;
  });
  return refreshInFlight;
}

async function doRefresh(): Promise<RefreshResult> {
  try {
    // Sin cookie de refresh (Safari, 43.1) el refresh va en el cuerpo; el
    // backend acepta las dos vías (`auth.py`, `POST /auth/refresh`).
    const { response: res, body } = await withRequestTimeout(async (signal) => {
      const response = await fetch(`${BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        ...(refreshToken ? { body: JSON.stringify({ refresh_token: refreshToken }) } : {}),
        signal,
      });
      const body = await response.json().catch((error: unknown) => {
        if (signal.aborted) throw error;
        return null;
      });
      return { response, body };
    }, DEFAULT_API_TIMEOUT_MS);
    if (res.status === 408 || res.status === 429 || res.status >= 500) return 'unavailable';
    if (!res.ok) {
      forgetTokens();
      return 'unauthorized';
    }

    const fresh = tokensOf(body);
    if (fresh && refreshToken) storeBridge(fresh); // solo si el puente estaba activo
    return 'refreshed';
  } catch {
    return 'unavailable';
  }
}

async function request<T>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  let res: Response;
  let responseBody: unknown;
  try {
    const result = await withRequestTimeout(async (signal) => {
      const response = await fetch(`${BASE_URL}${path}`, {
        ...options,
        headers: { ...getHeaders(), ...options.headers },
        credentials: 'include',
        signal,
      });
      const body = response.status === 204
        ? undefined
        : response.ok
          ? await response.json()
          : await response.json().catch((error: unknown) => {
            if (signal.aborted) throw error;
            return {};
          });
      return { response, body };
    }, timeoutForPath(path), options.signal);
    res = result.response;
    responseBody = result.body;
  } catch (error) {
    // Preserve a bounded-request timeout as a distinct 408. Its server-side
    // outcome may be unknown, so mutations must be reconciled, never retried.
    if (
      error instanceof ApiError ||
      error instanceof SyntaxError ||
      options.signal?.aborted ||
      (error instanceof Error && error.name === 'AbortError')
    ) throw error;
    // `fetch` rejects without a response when the network is unavailable.
    // Keep that distinct from an HTTP 401 so transient loss does not sign out.
    throw new ApiError('Network error', null);
  }

  if (res.status === 401 && retry && path !== '/auth/refresh') {
    const refreshResult = await tryRefresh();
    if (refreshResult === 'refreshed') {
      return request<T>(path, options, false);
    }
    if (refreshResult === 'unavailable') {
      throw new ApiError('Network error', null);
    }
    onSessionExpired?.();
    throw new ApiError('Unauthorized', 401);
  }

  if (!res.ok) {
    const body = (responseBody ?? {}) as { detail?: unknown };
    const detail: unknown = body.detail;
    // `detail` es casi siempre un string (FastAPI HTTPException), pero
    // content_quota.py (39.4) lo manda como objeto {code, kind, limit,
    // resets_at} para que la UI pueda construir el mensaje del cupo (39.34).
    // Antes esta rama descartaba el objeto entero y dejaba `message` como
    // "HTTP 429" sin ningún dato aprovechable.
    const message =
      typeof detail === 'string'
        ? detail
        : detail && typeof detail === 'object' && typeof (detail as { code?: unknown }).code === 'string'
          ? (detail as { code: string }).code
          : `HTTP ${res.status}`;
    // Cuenta desactivada (borrado con 30 días de gracia): el servidor contesta
    // 403 «Inactive user» a todo. Es una sesión terminada, como el 401 de
    // arriba; antes «atrás» tras borrar la cuenta volvía a Hoy (iPhone del
    // dueño, 2026-10-17). /auth/logout se excluye: lo llama signOut() y
    // avisar desde ahí haría un bucle.
    if (res.status === 403 && detail === 'Inactive user' && path !== '/auth/logout') {
      onSessionExpired?.();
    }
    throw new ApiError(message, res.status, detail);
  }

  // 204 sin cuerpo (desbloquear, App Store 1.2): `res.json()` rechazaba y una
  // acción que había salido bien en el servidor se pintaba como fallo.
  if (res.status === 204) return undefined as T;
  return responseBody as T;
}

export interface UserRead {
  id: string;
  email: string;
  username: string;
  display_name: string;
  language: 'es' | 'en';
  avatar_emoji: string;
  level: number;
  total_xp: number;
  current_streak: number;
  max_streak: number;
  streak_freeze_available: number;
  last_active: string | null;
  created_at: string;
  is_premium: boolean;
  /** Plan ganado con referidos (ADR-57), solo mientras está en fecha. */
  granted_tier?: 'plus' | 'pro' | null;
  granted_tier_expires_at?: string | null;
  /** true si se dio de baja de los correos de ofertas. */
  marketing_emails_opt_out?: boolean;
  /** 24.8: la persona publicó su perfil (`/u/<handle>`); privado por defecto. */
  public_profile_opt_in?: boolean;
  /** 24.8: el servidor permite perfiles públicos (flag global); sin esto no se ofrece el interruptor. */
  public_profiles_enabled?: boolean;
  /** «Instructor» en Perfil: plan Creador, o dueño/admin (2026-10-16). */
  can_create_courses?: boolean;
  /** «Admin» en Perfil: el panel es solo del dueño (#202). */
  is_owner?: boolean;
  /** Ola 2: el tutor ofrece «A fondo» (Pro Max o superior). */
  tutor_deep_access?: boolean;
  /** 45.3 (ADR-66 E4): sin verificar, la app muestra la franja «verifica tu correo». */
  email_verified?: boolean;
  /** D-20: la ruta elegida en el onboarding. */
  target_track_id?: string | null;
  /** 43.3 (D2): certificación relacionada elegida en el onboarding. */
  target_certification_id?: string | null;
  /** 43.3 (D2): cuándo terminó el onboarding; null si no lo ha hecho. */
  onboarding_completed_at?: string | null;
  /** Horas por semana (0 <3 h, 1 3-10 h, 2 >10 h); desde 43.3 se elige en Perfil. */
  onboarding_weekly_time?: number | null;
}

/** Respuesta de `/auth/login` cuando la cuenta tiene 2FA: falta el código. */
export interface MfaChallenge {
  mfa_required: true;
  mfa_token: string;
}

export interface RegisterPayload {
  email: string;
  username: string;
  display_name: string;
  password: string;
  language: 'es' | 'en';
  age_confirmed: boolean;
}

export interface UpdateMePayload {
  /** 24.8: publicar (true) o quitar (false) el perfil público. */
  public_profile_opt_in?: boolean;
  display_name?: string;
  avatar_emoji?: string;
  language?: 'es' | 'en';
  /** Índice de la opción elegida en el onboarding (0-2). */
  onboarding_experience?: number;
  /** 0 aprender, 3 certificarme, 4 las dos cosas (43.3; 1-2 eran del onboarding anterior). */
  onboarding_goal?: number;
  onboarding_weekly_time?: number;
  /** D-20: la ruta elegida, guardada en el servidor. */
  target_track_id?: string;
  /** D-23: origen del alta; el servidor solo guarda el primero. */
  signup_attribution?: SignupAttribution;
  /** 43.3 (D2): certificación relacionada, opcional. */
  target_certification_id?: string;
  /** 43.3 (D2): el onboarding terminó; el servidor guarda la primera vez. */
  onboarding_completed?: boolean;
}

export type OAuthProvider = 'github' | 'google' | 'apple';

export const auth = {
  async register(payload: RegisterPayload) {
    const tokens = await request<{ access_token: string; refresh_token: string }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    await bridgeIfCookiesBlocked(tokens);
    return tokens;
  },

  async login(email: string, password: string) {
    const form = new URLSearchParams();
    form.set('username', email);
    form.set('password', password);
    const { response: res, body: responseBody } = await withRequestTimeout(async (signal) => {
      const response = await fetch(`${BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: form.toString(),
        credentials: 'include',
        signal,
      });
      const body = response.ok
        ? await response.json()
        : await response.json().catch((error: unknown) => {
          if (signal.aborted) throw error;
          return {};
        });
      return { response, body };
    }, DEFAULT_API_TIMEOUT_MS);
    if (!res.ok) {
      const body = responseBody as { detail?: unknown };
      throw new ApiError(
        typeof body.detail === 'string' ? body.detail : 'Incorrect email or password',
        res.status,
        body.detail,
      );
    }
    // Con 2FA la contraseña sola no abre sesión: llega el reto del segundo paso.
    const body = responseBody as { access_token: string; refresh_token: string } | MfaChallenge;
    await bridgeIfCookiesBlocked(body);
    return body;
  },

  /** Segundo paso del login con 2FA. Sin `mfaToken` lo toma de la cookie (OAuth). */
  async login2fa(code: string, mfaToken?: string) {
    const tokens = await request<{ access_token: string; refresh_token: string }>('/auth/2fa/login', {
      method: 'POST',
      body: JSON.stringify({ code: code.trim(), mfa_token: mfaToken }),
    });
    await bridgeIfCookiesBlocked(tokens);
    return tokens;
  },

  /** Borrado de cuenta (RGPD). Pasa por `request` para llevar el Bearer del
   *  puente cuando el navegador bloquea las cookies, como el resto de la app. */
  deleteAccount: () => request<unknown>('/auth/me/account', { method: 'DELETE' }),

  twoFactor: {
    status: () => request<{ enabled: boolean; backup_codes_left: number }>('/auth/2fa/status'),
    setup: () =>
      request<{ qr_uri: string; qr_svg: string; secret: string; backup_codes: string[] }>('/auth/2fa/setup', {
        method: 'POST',
      }),
    /** S-4: activar la 2FA corta las demás sesiones y devuelve una nueva para esta; el puente de iOS la guarda como en el login. */
    enable: async (code: string) => {
      const body = await request<{ message: string; access_token?: string; refresh_token?: string }>('/auth/2fa/enable', {
        method: 'POST',
        body: JSON.stringify({ totp_code: code.trim() }),
      });
      await bridgeIfCookiesBlocked(body);
      return body;
    },
    disable: (code: string) =>
      request<{ enabled: boolean }>('/auth/2fa/disable', { method: 'POST', body: JSON.stringify({ code: code.trim() }) }),
  },

  async me() {
    return request<UserRead>('/auth/me');
  },

  /** Portabilidad (RGPD art. 20): todo lo del alumno en un JSON. */
  async exportData() {
    return request<Record<string, unknown>>('/export/data');
  },

  /** Guarda en el servidor lo editable del perfil. Sin esto el idioma elegido
   *  solo vivía en el estado local y al recargar volvía el del registro. */
  async updateMe(patch: UpdateMePayload) {
    return request<UserRead>('/auth/me', { method: 'PATCH', body: JSON.stringify(patch) });
  },

  /** Correos de ofertas (hoy, el de reactivación). Los de la cuenta no se apagan. */
  async setMarketingEmails(marketing: boolean) {
    return request<{ marketing: boolean }>('/email/preferences', {
      method: 'PATCH',
      body: JSON.stringify({ marketing }),
    });
  },

  /** Proveedores OAuth con credenciales en el servidor. Vacío si no hay ninguno. */
  async oauthProviders() {
    return request<{ providers: OAuthProvider[] }>('/auth/oauth/providers');
  },

  /** Navigate the browser to the OAuth provider start URL (full page redirect, no SDK). */
  startOAuth(provider: OAuthProvider, lang?: 'es' | 'en') {
    // 45.1 (ADR-66 E1): una cuenta nueva por OAuth se crea en el idioma de la pantalla.
    const q = lang ? `?lang=${lang}` : '';
    window.location.href = `${BASE_URL}/auth/oauth/${provider}/start${q}`;
  },

  async requestPasswordReset(email: string) {
    return request<{ message: string }>(`/auth/forgot-password`, {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
  },

  async resetPassword(token: string, new_password: string) {
    return request<{ message: string }>(`/auth/reset-password`, {
      method: 'POST',
      body: JSON.stringify({ token, new_password }),
    });
  },

  async verifyEmail(token: string) {
    return request<{ message: string }>(`/auth/verify-email`, {
      method: 'POST',
      body: JSON.stringify({ token }),
    });
  },

  async resendVerification(email: string) {
    return request<{ message: string }>(`/auth/resend-verification`, {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
  },
};

export interface QuestionPublic {
  id: string;
  skill_id: string;
  /** `multiple_choice` es el mismo formato que `mcq`; el banco usa los dos
   *  nombres (1.015 preguntas con el segundo), y faltaba en este union. */
  type:
    | 'mcq'
    | 'multiple_choice'
    | 'true_false'
    | 'code_output'
    | 'fill_blank'
    | 'fill_blank_exec'
    | 'fix_bug'
    | 'sql_exec'
    | 'js_exec'
    | 'interactive';
  difficulty_tier: 'easy' | 'medium' | 'hard' | 'expert';
  question_es: string;
  question_en: string;
  options_es: string[] | null;
  options_en: string[] | null;
  /** Expected stdout for exec types (fill_blank_exec, fix_bug). Used for client-side Pyodide grading. */
  correct_answer_es: string | null;
  correct_answer_en: string | null;
  /** Runnable template for types that don't embed a fenced ``` block in the
   *  prose (sql_exec). `fill_blank_exec`/`fix_bug` carry theirs inside
   *  question_es/question_en instead, so these stay absent for them. */
  code_es?: string | null;
  code_en?: string | null;
  /** `interactive` (40.1): lo que el widget necesita para pintarse. El
   *  `target` no viene: llega en `QuizAnswerResponse.widget_target`. */
  interactive?: InteractivePublic | null;
  expected_time_ms: number;
}

export interface InteractivePublic {
  widget: string;
  params: Record<string, unknown>;
  checker: string;
}

export interface SelectionReason {
  pool: string;
  skill_strategy: string | null;
  difficulty_target: number | null;
  expected_p: number | null;
}

export interface QuizStartResponse {
  session_id: string;
  mode: string;
  question: QuestionPublic | null;
  reviews_due: number;
  selection_reason: SelectionReason | null;
}

/** Hito que cruzó una respuesta (46.1b): el servidor lo calcula y el cliente
 *  lo celebra con `lib/feedbackFx.ts`; no se adivina comparando fotos. */
export type ServerFxEvent =
  | { type: 'level_up'; payload: { level_before: number; level: number } }
  | { type: 'badge_earned'; payload: { badge_id: string } }
  | { type: 'mission_completed'; payload: { mission_id: string } }
  | { type: 'combo_multiplier'; payload: { multiplier: 2 | 3 | 5 } }
  | { type: 'streak_milestone'; payload: { days: 7 | 30 | 100 } }
  // 46.11: el servidor gastó un comodín en esta respuesta (escudo en la TopBar).
  | { type: 'streak_freeze_used'; payload: { days: number } };

export interface QuizAnswerResponse {
  correct: boolean;
  correct_index: number | null;
  explanation_es: string;
  explanation_en: string;
  source: string | null;
  grade: number;
  xp_earned: number;
  combo: number;
  user_elo: number;
  next_review: string | null;
  skill_mastery: Record<string, number>;
  session_accuracy: number;
  next_question: QuestionPublic | null;
  next_selection_reason: SelectionReason | null;
  /** Free daily quota used up (39.4): no next question until the next UTC day. */
  quota_reached?: boolean;
  /** Hitos de esta respuesta, sin repetidos (46.1b). */
  events?: ServerFxEvent[];
  /** `interactive` (40.1): el objetivo, ya respondida, para volver a corregir en el cliente. */
  widget_target?: unknown;
}

export interface QuizEndResponse {
  /** Catalog bank size; null when the user is not entitled to see catalog figures (ADR-98). */
  total_questions: number | null;
  correct: number;
  accuracy: number;
  max_combo: number;
  xp_earned: number;
  duration_seconds: number;
  /** Créditos que dejó la sesión: módulo, racha o diagnóstico (ECONOMIA §2.2). */
  credits_earned?: number;
}

/**
 * Lo que el servidor necesita para corregir sin creer al cliente: la salida que
 * dio el código en los ejecutables, o el texto escrito en `fill_blank`. Sin ella
 * el servidor cuenta la respuesta como incorrecta (2026-10-01).
 */
export interface AnswerEvidence {
  execOutput?: string;
  answerText?: string;
  /** `interactive` (40.1): el estado serializado del widget. */
  widgetState?: unknown;
}

export const quiz = {
  /** Hoy por dominios (2026-10-26): `moduleId` o `domainId` acotan el quiz a un
   *  módulo o a un dominio del examen. Como mucho uno de los tres alcances
   *  (skill, módulo, dominio): el backend responde 422 con dos a la vez. */
  async start(
    mode: string,
    trackId?: string,
    skillId?: string,
    scope: { moduleId?: string; domainId?: string } = {},
    requestOptions: Pick<RequestInit, 'signal'> = {},
  ) {
    return request<QuizStartResponse>('/quiz/start', {
      method: 'POST',
      signal: requestOptions.signal,
      body: JSON.stringify({
        mode,
        track_id: trackId ?? null,
        skill_id: skillId ?? null,
        module_id: scope.moduleId ?? null,
        domain_id: scope.domainId ?? null,
      }),
    });
  },

  async answer(
    sessionId: string,
    questionId: string,
    selectedIndex: number | null,
    responseTimeMs: number,
    declaredUnknown = false,
    eventId?: string,
    evidence: AnswerEvidence = {},
  ) {
    return request<QuizAnswerResponse>('/quiz/answer', {
      method: 'POST',
      body: JSON.stringify({
        session_id: sessionId,
        question_id: questionId,
        selected_index: selectedIndex,
        response_time_ms: responseTimeMs,
        declared_unknown: declaredUnknown,
        ...(eventId ? { event_id: eventId } : {}),
        ...(evidence.execOutput !== undefined ? { exec_output: evidence.execOutput } : {}),
        ...(evidence.answerText !== undefined ? { answer_text: evidence.answerText } : {}),
        ...(evidence.widgetState !== undefined ? { widget_state: evidence.widgetState } : {}),
      }),
    });
  },

  async end(sessionId: string) {
    return request<QuizEndResponse>('/quiz/end', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId }),
    });
  },

  async reviewDue() {
    return request<{ due_count: number }>('/quiz/review-due');
  },
};

export interface TrackMastery {
  track_id: string;
  name_es: string;
  name_en: string;
  icon: string;
  color: string;
  average_mastery: number;
  skills_mastered: number;
  total_skills: number;
}

export interface DashboardResponse {
  level: number;
  total_xp: number;
  current_streak: number;
  max_streak: number;
  streak_freeze_available: number;
  last_active: string | null;
  reviews_due: number;
  tracks: TrackMastery[];
  total_sessions: number;
  total_questions_answered: number;
  overall_accuracy: number;
}

export interface SkillMasteryDetail {
  skill_id: string;
  name_es: string;
  name_en: string;
  module_id: string;
  p_known: number;
  elo_rating: number;
  attempts: number;
  correct_count: number;
  accuracy: number;
  mastered: boolean;
  /** 51.1: respuestas de práctica (las de `attempts` incluyen duelos y pruebas). */
  practice_attempts?: number;
  /** 51.1: la banda la decide el servidor (`core/mastery.evidence_band`). */
  band?: EvidenceBand;
  fsrs_due: string | null;
}

export interface CurriculumSkill {
  skill_id: string;
  name_es: string;
  name_en: string;
  order: number;
  p_known: number;
  mastered: boolean;
  attempts: number;
  /** La banda «Fuerte» exige además precisión (evidenceBand.ts). */
  correct_count: number;
  /** 32.4: si ya abrió la lección de este skill — el backend bloquea el quiz si no. */
  lesson_seen: boolean;
  /** 43.5 (H.60): se puede practicar sin abrir la lección. */
  practice_unlocked?: boolean;
  /** 51.1: como en `SkillMasteryDetail`. */
  practice_attempts?: number;
  band?: EvidenceBand;
}

export interface CurriculumModule {
  id: string;
  name_es: string;
  name_en: string;
  order: number;
  description_es: string;
  description_en: string;
  min_mastery_to_unlock: number;
  level: number;
  average_mastery: number;
  status: 'locked' | 'available' | 'completed';
  prerequisite_id: string | null;
  prerequisite_met: boolean;
  skills: CurriculumSkill[];
}

export interface CurriculumResponse {
  track_id: string;
  name_es: string;
  name_en: string;
  icon: string;
  color: string;
  mastery_threshold: number;
  modules: CurriculumModule[];
}

export interface DecayingSkill {
  skill_id: string;
  name_es: string;
  name_en: string;
  track_id: string;
  p_known: number;
  due_at: string;
  /** Negative when the review is already overdue. */
  days_until_due: number;
}

/** `GET /progress/activity`: tiempo RESPONDIENDO (no tiempo de estudio total; tope 300 s por respuesta). */
export interface ActivityPeriod {
  answers: number;
  correct: number;
  /** null cuando no hubo respuestas: nunca un 0 inventado. */
  accuracy: number | null;
  answering_seconds: number;
  active_days: number;
}
export interface ActivityResponse {
  generated_at: string;
  tz_offset_min: number;
  today: ActivityPeriod;
  week: ActivityPeriod;
  month: ActivityPeriod;
  daily: { date: string; answers: number; correct: number; answering_seconds: number }[];
}

export const progress = {
  /** Actividad propia del alumno; `tz_offset_min` = minutos al este de UTC (lo contrario de getTimezoneOffset). */
  async activity() {
    return request<ActivityResponse>(`/progress/activity?tz_offset_min=${-new Date().getTimezoneOffset()}`);
  },
  async dashboard() {
    return request<DashboardResponse>('/progress/dashboard');
  },
  /** 43.4: con `trackId`, solo las skills de esa ruta. */
  async decaying(withinDays = 7, limit = 5, trackId?: string) {
    const track = trackId ? `&track_id=${encodeURIComponent(trackId)}` : '';
    return request<DecayingSkill[]>(`/progress/decaying?within_days=${withinDays}&limit=${limit}${track}`);
  },
  async skills(trackId?: string, moduleId?: string) {
    const qs = new URLSearchParams();
    if (trackId) qs.set('track_id', trackId);
    if (moduleId) qs.set('module_id', moduleId);
    const suffix = qs.toString() ? `?${qs}` : '';
    return request<SkillMasteryDetail[]>(`/progress/skills${suffix}`);
  },
  async curriculum(trackId: string) {
    return request<CurriculumResponse>(`/progress/curriculum?track_id=${encodeURIComponent(trackId)}`);
  },
};

export interface GlossaryTerm {
  id: string;
  track_id: string;
  skill_id: string | null;
  term_es: string;
  term_en: string;
  definition_es: string;
  definition_en: string;
  source: string | null;
  order: number;
}

export const glossary = {
  async forTrack(trackId: string) {
    return request<GlossaryTerm[]>(`/glossary/${encodeURIComponent(trackId)}`);
  },
};

export interface LessonRead {
  id: string;
  skill_id: string;
  title_es: string;
  title_en: string;
  body_es: string;
  body_en: string;
  example_code: string | null;
  example_output: string | null;
  /** 43.7: runtime del playground para «Probar este código»; null si no se puede. */
  code_runtime?: 'python' | 'sql' | 'js' | null;
  source: string;
  order: number;
}

export const lessonsApi = {
  async forSkill(skillId: string) {
    return request<LessonRead[]>(`/lessons/${encodeURIComponent(skillId)}`);
  },
};

export interface PlacementStartResponse {
  session_id: string;
  track_id: string;
  question: QuestionPublic | null;
  questions_answered: number;
}

export interface PlacementAnswerResponse {
  correct: boolean;
  ability_estimate: number;
  ability_se: number;
  questions_answered: number;
  finished: boolean;
  next_question: QuestionPublic | null;
}

export interface ModuleSkipRecommendation {
  module_id: string;
  module_name_es: string;
  module_name_en: string;
  accuracy: number;
  questions_seen: number;
  can_skip: boolean;
}

export interface PlacementResult {
  session_id: string;
  track_id: string;
  ability_estimate: number;
  ability_se: number;
  total_questions: number;
  correct: number;
  accuracy: number;
  /** 0-1. Baja cuando el motor se quedo sin preguntas antes de estabilizar. */
  reliability: number;
  skill_mastery: Record<string, number>;
  module_recommendations: ModuleSkipRecommendation[];
}

/** Prueba de nivel adaptativa (CAT con IRT) — el motor vive en el servidor.
 *
 *  Las tres funciones tenian una forma que el backend nunca expuso: `start` no
 *  mandaba `track_id`, `answer` mandaba `answer_index` en vez de
 *  `selected_index` y sin el tiempo de respuesta, y `result` pedia
 *  `/placement/{id}/result`, que devolvia 404. Los tests no lo vieron porque
 *  moquean `fetch`; ahora lo cubre `backend/tests/test_contrato_frontend.py`.
 */
export const placement = {
  async start(trackId: string) {
    return request<PlacementStartResponse>('/placement/start', {
      method: 'POST',
      body: JSON.stringify({ track_id: trackId }),
    });
  },

  async answer(sessionId: string, questionId: string, selectedIndex: number, responseTimeMs: number) {
    return request<PlacementAnswerResponse>('/placement/answer', {
      method: 'POST',
      body: JSON.stringify({
        session_id: sessionId,
        question_id: questionId,
        selected_index: selectedIndex,
        // El motor lo guarda con la respuesta; mandar algo negativo es un 422.
        response_time_ms: Math.max(0, Math.round(responseTimeMs)),
      }),
    });
  },

  async result(sessionId: string) {
    const qs = new URLSearchParams({ session_id: sessionId });
    return request<PlacementResult>(`/placement/result?${qs}`);
  },
};

export interface LeagueStandingEntry {
  rank: number;
  user_id: string;
  username: string;
  display_name: string;
  avatar_emoji: string;
  xp_earned: number;
  is_current_user: boolean;
}

export interface LeagueStandingsResponse {
  league: { id: string; name: string; tier: string; min_xp: number };
  week_start: string;
  standings: LeagueStandingEntry[];
  promotion_zone: number;
  demotion_zone: number;
  /** Total real de la liga, incluidos los que `standings` oculta por bloqueo
   *  mutuo (19.11) — el umbral de descenso se compara contra esto, nunca
   *  contra `standings.length`. */
  total_members: number;
  /** false = salió de las ligas (35.4): `standings` viene vacío. */
  participating: boolean;
  /** Cómo acabó la semana pasada (2026-10-21): el servidor ya aplica el ascenso
   *  (top 5) y el descenso (últimos 5) de las ligas de 10 o más. `null` sin
   *  semana inmediatamente anterior. */
  last_week_movement?: 'promoted' | 'demoted' | 'stayed' | null;
}

export interface UserMissionRead {
  mission: { id: string; type: string; target_value: number; xp_reward: number; name_es: string; name_en: string };
  progress: number;
  completed: boolean;
  date: string;
}

export interface UserBadgeWithDetail {
  badge: {
    id: string; name_es: string; name_en: string; icon: string;
    description_es: string; description_en: string; criteria_type: string; criteria_value: number;
  };
  earned_at: string;
}

/** Ola 2: «¿Por qué?», «¿Cómo?» y «A fondo» (este, solo Pro Max). */
export type TutorMode = 'why' | 'how' | 'deep';

export interface TutorSource {
  source: string;
  kind: 'question' | 'glossary';
}

export interface ExplainResponse {
  explanation: string;
  provider: string;
  grounded: boolean;
  times_missed: number;
  mode?: TutorMode;
  sources?: TutorSource[];
}

export const tutor = {
  async explain(questionId: string, mode: TutorMode = 'why') {
    return request<ExplainResponse>('/tutor/explain', {
      method: 'POST',
      body: JSON.stringify({ question_id: questionId, mode }),
    });
  },
};

/** Comodín de racha (35.3). `blocked_by` es un código estable que la UI traduce. */
export type StreakFreezeBlock = 'insufficient_credits' | 'max_held' | 'weekly_limit';

export interface StreakFreezeQuote {
  price: number;
  balance: number;
  held: number;
  max_held: number;
  purchases_this_week: number;
  max_per_week: number;
  can_buy: boolean;
  blocked_by: StreakFreezeBlock | null;
}

export interface CreditBalance {
  balance: number;
  currency: string;
  expires_in_days: number;
}

export interface ReferralCodeInfo {
  code: string;
  share_url: string;
}

export interface PromoRedeemResult {
  credits: number;
  balance: number;
  message: string;
}

export interface CreditPrices {
  credit_value_usd: number;
  /** `milestones`: hitos de la escalera de referidos (ADR-35): n.º de abonados → premio. */
  grifos: { event: string; credits: number; cap: string; milestones?: { at: number; reward: string }[] }[];
  sumideros: { item: string; cost: number }[];
  /** Tope mensual de lo que se gana aprendiendo (los referidos tienen el suyo). */
  learning_monthly_cap?: number;
}

export interface MasteryReportSnapshot {
  generated_at: string;
  display_name: string;
  username: string;
  total_questions_answered: number;
  overall_accuracy: number;
  max_streak: number;
  tracks: {
    track_id: string;
    name_es: string;
    name_en: string;
    icon: string | null;
    average_mastery: number;
    skills_mastered: number;
    total_skills: number;
    mastered_skills: { name_es: string; name_en: string; p_known: number }[];
  }[];
}

export interface MasteryReport {
  code: string;
  created_at: string;
  snapshot: MasteryReportSnapshot;
}

/** Informe de dominio comprado con créditos (ECONOMIA §2.3). */
export const masteryReports = {
  /** `requestId`: uno por intento de compra; reintentar no cobra dos veces. */
  async buy(requestId: string) {
    return request<MasteryReport>('/mastery-reports', { method: 'POST', body: JSON.stringify({ request_id: requestId }) });
  },
  async mine() {
    return request<{ reports: { code: string; created_at: string }[] }>('/mastery-reports');
  },
  /** Pública: sin sesión. */
  async get(code: string) {
    return request<MasteryReport>(`/mastery-reports/${encodeURIComponent(code)}`);
  },
};

export type ClawbackReason = 'refund' | 'ban' | 'fraud';

export interface AdminReferral {
  id: string;
  referrer_id: string;
  referred_id: string;
  status: 'pending' | 'activated' | 'credited' | 'rejected' | 'clawed_back';
  activated_at: string | null;
  credited_at: string | null;
  created_at: string;
}

/** Admin → Economía: referidos y su clawback (ECONOMIA §3.5). */
export const adminEconomy = {
  /** Filtra el servidor, no el cliente (44.3): `total` es el del filtro, para paginar. */
  async referrals(
    statuses: AdminReferral['status'][] | 'all' = 'all',
    { limit = 20, offset = 0, segment = 'all' }: { limit?: number; offset?: number; segment?: AdminSegment } = {},
  ) {
    const status = statuses === 'all' ? 'all' : statuses.join(',');
    // El segmento solo viaja si filtra: con «todos», la URL es la del contrato compartido.
    const seg = segment === 'all' ? '' : `&segment=${segment}`;
    return request<{ referrals: AdminReferral[]; total: number; limit: number; offset: number }>(
      `/admin/economy/referrals?status=${status}&limit=${limit}&offset=${offset}${seg}`,
    );
  },
  async clawback(referralId: string, reason: ClawbackReason, idempotencyKey = getAdminIdempotencyKey('referral_clawback', referralId)) {
    return request<{ recovered_credits: number; unrecovered_credits: number; milestone_revoked: string | null }>(
      `/admin/economy/referrals/${referralId}/clawback`,
      { method: 'POST', headers: { 'Idempotency-Key': idempotencyKey }, body: JSON.stringify({ reason }) },
    );
  },
};

export const economy = {
  async balance() {
    return request<CreditBalance>('/economy/balance');
  },
  async prices() {
    return request<CreditPrices>('/economy/prices');
  },
  async referralCode() {
    return request<ReferralCodeInfo>('/economy/referral/code');
  },
  async redeemPromo(code: string) {
    return request<PromoRedeemResult>('/economy/promo/redeem', {
      method: 'POST',
      body: JSON.stringify({ code }),
    });
  },
  async streakFreeze() {
    return request<StreakFreezeQuote>('/economy/streak-freeze');
  },
  async buyStreakFreeze(requestId: string) {
    return request<StreakFreezeQuote & { replayed: boolean }>('/economy/streak-freeze', {
      method: 'POST',
      body: JSON.stringify({ request_id: requestId }),
    });
  },
  async activateReferral(referralCode: string) {
    return request<{ activated: boolean; message?: string }>('/economy/referral/activate', {
      method: 'POST',
      body: JSON.stringify({ referral_code: referralCode }),
    });
  },
};

/** Motivos de reporte (backend: models/question_report.py VALID_REASONS). */
export type ReportReason = 'wrong_answer' | 'typo' | 'outdated' | 'confusing' | 'other' | 'ai_explanation';

export const reports = {
  /** Reporta una pregunta defectuosa o una explicación del tutor IA (`ai_explanation`). */
  async question(questionId: string, reason: ReportReason, notes?: string) {
    return request<{ id: string; message: string }>('/reports/question', {
      method: 'POST',
      body: JSON.stringify({ question_id: questionId, reason, notes: notes?.trim() || undefined }),
    });
  },
};

export const league = {
  async current() {
    return request<LeagueStandingsResponse>('/league/current');
  },
  /** Entrar o salir de las ligas. Salir no toca XP, nivel ni racha. */
  async setParticipation(participate: boolean) {
    return request<LeagueStandingsResponse>('/league/participation', {
      method: 'PUT',
      body: JSON.stringify({ participate }),
    });
  },
};

export const gamification = {
  async missions() {
    return request<UserMissionRead[]>('/missions');
  },
  async badges() {
    return request<UserBadgeWithDetail[]>('/badges');
  },
};

export interface DuelChallengeRequest {
  opponent_username: string;
  skill_id?: string;
}

export interface DuelChallengeResponse {
  duel_id: string;
  skill_id: string;
  questions: QuestionPublic[];
  opponent_username: string;
  /** App Store 1.2: para reportar o bloquear al rival. */
  opponent_id: string;
  /** 42.5: al volver a un duelo a medias, las ya contestadas. */
  answered_question_ids?: string[];
}

export interface DuelAnswerRequest {
  question_id: string;
  selected_index: number;
  response_time_ms: number;
}

export interface DuelRivalAnswer {
  correct: boolean;
  response_time_ms: number;
}

export interface DuelAnswerResponse {
  duel_id: string;
  answers_so_far: number;
  completed: boolean;
  opponent_completed: boolean;
  /** 42.4: corrección inmediata, como en la práctica. */
  correct: boolean;
  correct_index: number | null;
  explanation_es: string;
  explanation_en: string;
  /** Solo si el rival ya terminó: cómo le fue en esta misma pregunta. */
  rival?: DuelRivalAnswer | null;
}

export interface DuelPlayerResult {
  user_id: string;
  username: string;
  display_name: string;
  avatar_emoji: string;
  correct: number;
  total_time_ms: number;
}

export interface DuelResultResponse {
  duel_id: string;
  status: string;
  skill_id: string;
  challenger: DuelPlayerResult;
  opponent: DuelPlayerResult;
  winner_id: string | null;
  is_draw: boolean;
  created_at: string;
  weak_skill_id: string | null;
}

export interface DuelSummary {
  duel_id: string;
  status: string;
  skill_id: string;
  opponent_username: string;
  opponent_id: string;
  opponent_avatar: string;
  your_correct: number | null;
  opponent_correct: number | null;
  winner_id: string | null;
  is_your_turn: boolean;
  created_at: string;
}

export const duels = {
  async challenge(payload: DuelChallengeRequest) {
    return request<DuelChallengeResponse>('/duels/challenge', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
  async my() {
    return request<DuelSummary[]>('/duels/my');
  },
  async answer(duelId: string, payload: DuelAnswerRequest) {
    return request<DuelAnswerResponse>(`/duels/${duelId}/answer`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
  async join(duelId: string) {
    return request<DuelChallengeResponse>(`/duels/${duelId}/join`);
  },
  /** `null` mientras el rival no termina. El backend contesta 202, que para
   *  `fetch` es `ok`, con un cuerpo `{detail}`: antes ese cuerpo se pintaba como
   *  un resultado sin ganador y salía «Perdiste» (42.4). */
  async result(duelId: string): Promise<DuelResultResponse | null> {
    const body = await request<DuelResultResponse | { detail: unknown }>(`/duels/${duelId}/result`);
    return 'duel_id' in body ? body : null;
  },
};

// ── Tracks (Q.14) ─────────────────────────────────────────────────────────────

export interface TrackRead {
  id: string;
  name_es: string;
  name_en: string;
  order: number;
  icon: string;
  color: string;
  /** Null for Free users: the API deliberately hides the practice-bank size. */
  total_questions: number | null;
  /** Certification tracks only; null on a learning track. The client uses this
   *  to decide whether to offer a mock exam, instead of keeping its own list. */
  is_certification: boolean;
  cert_provider: string | null;
  exam_question_count: number | null;
  exam_duration_minutes: number | null;
}

export const content = {
  async tracks() {
    return request<TrackRead[]>('/content/tracks');
  },
};

// ── Certification mock exam (10.3) ────────────────────────────────────────────

export interface MockExamStartResponse {
  attempt_id: string;
  track_id: string;
  duration_minutes: number;
  started_at: string;
  /** The deadline is the server's, not the browser's: a timed mock whose clock
   *  lives in the client is only timed until someone reloads. */
  expires_at: string;
  questions: QuestionPublic[];
  saved_answers?: Record<string, number>;
  current_index?: number;
  progress_version?: number;
}

export interface MockExamDomainResult {
  domain_id: string;
  name_es: string;
  name_en: string;
  weight_pct: number;
  correct: number;
  total: number;
  pct: number | null;
  /** False when the domain carries too few questions for its percentage to
   *  mean anything — the exam guide asks for caution reading section feedback. */
  enough_questions_to_judge: boolean;
}

export interface MockExamReport {
  track_id: string;
  questions: number;
  answered: number;
  unanswered: number;
  correct: number;
  raw_pct: number;
  per_domain: MockExamDomainResult[];
  elapsed_seconds: number;
  duration_minutes: number;
  scoring_note_es: string;
  scoring_note_en: string;
  per_domain_caveat_es: string;
  per_domain_caveat_en: string;
  /** Only the certifying exam declares a pass; the mock leaves these null. */
  pass_pct?: number | null;
  passed?: boolean | null;
  pass_note_es?: string | null;
  pass_note_en?: string | null;
}

export interface MockExamSubmitResponse {
  attempt_id: string;
  status: string;
  expired: boolean;
  report: MockExamReport;
  /** Set only when a certifying exam was passed on time. */
  certificate?: CertificatePublic | null;
}

// ── Track final exam and module test-out (17.2) ─────────────────────────────

export interface TrackExamBlueprint {
  track_id: string;
  skills: number;
  questions: number;
  duration_minutes: number;
  pass_pct: number;
}

/** Prueba para saltar un módulo; `available` false = faltan preguntas para montarla. */
export interface TestOutBlueprint {
  module_id: string;
  skills: number;
  questions: number;
  duration_minutes: number;
  pass_pct: number;
  available: boolean;
}

export interface TrackExamStartResponse {
  attempt_id: string;
  track_id: string;
  module_id: string | null;
  kind: 'track_final' | 'test_out';
  duration_minutes: number;
  pass_pct: number;
  started_at: string;
  expires_at: string;
  questions: QuestionPublic[];
  saved_answers?: Record<string, number>;
  current_index?: number;
  progress_version?: number;
}

export interface TrackExamSkillResult {
  skill_id: string;
  name_es: string;
  name_en: string;
  correct: number;
  total: number;
  pct: number | null;
}

export interface TrackExamReport {
  track_id: string;
  module_id: string | null;
  kind: string;
  questions: number;
  answered: number;
  unanswered: number;
  correct: number;
  raw_pct: number;
  pass_pct: number;
  passed: boolean;
  per_skill: TrackExamSkillResult[];
  elapsed_seconds: number;
  duration_minutes: number;
  scoring_note_es: string;
  scoring_note_en: string;
}

export interface TrackExamSubmitResponse {
  attempt_id: string;
  status: string;
  expired: boolean;
  report: TrackExamReport;
  /** Only ever set for a passed, on-time track final. */
  certificate: CertificatePublic | null;
  /** Skill id -> mastery after the sitting. Only a passed test-out fills this. */
  mastery_updated: Record<string, number>;
}

export interface ExamProgressResponse {
  answers: Record<string, number>;
  current_index: number;
  progress_version: number;
}

export const exams = {
  async resumeMock(trackId: string, kind: 'certification' | 'certifying' = 'certification') {
    const query = new URLSearchParams({ track_id: trackId, kind });
    return request<MockExamStartResponse>(`/exams/mock/active?${query.toString()}`);
  },

  async resumeTrack(options: { trackId?: string; moduleId?: string; kind: 'track_final' | 'test_out' }) {
    const query = new URLSearchParams({ kind: options.kind });
    if (options.trackId) query.set('track_id', options.trackId);
    if (options.moduleId) query.set('module_id', options.moduleId);
    return request<TrackExamStartResponse>(`/exams/track/active?${query.toString()}`);
  },

  async saveProgress(
    attemptId: string,
    answers: Record<string, number>,
    currentIndex: number,
    expectedVersion: number,
  ) {
    return request<ExamProgressResponse>(`/exams/attempts/${attemptId}/progress`, {
      method: 'PUT',
      body: JSON.stringify({
        answers,
        current_index: currentIndex,
        expected_version: expectedVersion,
      }),
    });
  },

  async startMock(trackId: string) {
    return request<MockExamStartResponse>('/exams/mock/start', {
      method: 'POST',
      body: JSON.stringify({ track_id: trackId }),
    });
  },

  async submitMock(attemptId: string, answers: Record<string, number>) {
    return request<MockExamSubmitResponse>(`/exams/mock/${attemptId}/submit`, {
      method: 'POST',
      body: JSON.stringify({
        answers: Object.entries(answers).map(([question_id, selected_index]) => ({
          question_id,
          selected_index,
        })),
      }),
    });
  },

  async getMock(attemptId: string) {
    return request<MockExamSubmitResponse>(`/exams/mock/${attemptId}`);
  },

  // ── Certifying exam, one-time payment (38.7, ADR-49) ─────────────────────

  async certificationAccess(trackId: string) {
    return request<CertificationAccess>(`/exams/certification/${trackId}/access`);
  },

  /** ADR-83: desbloquea con créditos. Mismo `requestId` = un solo cobro; 409 `insufficient_credits`. */
  async unlockCertificationWithCredits(trackId: string, requestId: string) {
    return request<CertificationAccess>(`/exams/certification/${trackId}/unlock-with-credits`, {
      method: 'POST',
      body: JSON.stringify({ request_id: requestId }),
    });
  },

  /** Same draw and clock as the mock; submit it with `submitMock`. 402 = not bought. */
  async startCertifying(trackId: string) {
    return request<MockExamStartResponse>(`/exams/certification/${trackId}/start`, {
      method: 'POST',
    });
  },

  // ── Track final exam and module test-out (17.2) ───────────────────────────

  /** What the sitting will look like, so the learner can decide before starting. */
  async trackBlueprint(trackId: string) {
    return request<TrackExamBlueprint>(`/exams/track/${trackId}/blueprint`);
  },

  async startTrackExam(trackId: string) {
    return request<TrackExamStartResponse>(`/exams/track/${trackId}/start`, { method: 'POST' });
  },

  async testOutBlueprint(moduleId: string) {
    return request<TestOutBlueprint>(`/exams/module/${moduleId}/test-out/blueprint`);
  },

  async startTestOut(moduleId: string) {
    return request<TrackExamStartResponse>(`/exams/module/${moduleId}/test-out/start`, {
      method: 'POST',
    });
  },

  async certificationReadiness(trackId: string) {
    return request<CertificationReadiness>(`/exams/certification/${trackId}/readiness`);
  },

  /** Submits a sitting — the attempt id, not the track: you can sit a track twice. */
  async submitTrackExam(attemptId: string, answers: Record<string, number>) {
    return request<TrackExamSubmitResponse>(`/exams/track/${attemptId}/submit`, {
      method: 'POST',
      body: JSON.stringify({
        answers: Object.entries(answers).map(([question_id, selected_index]) => ({
          question_id,
          selected_index,
        })),
      }),
    });
  },
};

// ── Certification readiness (18.1) ──────────────────────────────────────────

export interface DomainReadiness {
  domain_id: string;
  name_es: string;
  name_en: string;
  weight_pct: number;
  p_known_mean: number;
  skills_assessed: number;
  skills_total: number;
  ready: boolean;
  /** ADR-60 / D-17: la evidencia observable detrás del estado del dominio. */
  answers?: number;
  correct?: number;
}

export interface CertificationReadiness {
  track_id: string;
  domains: DomainReadiness[];
  overall_p_known: number;
}

// ── Certificates (17.2) ─────────────────────────────────────────────────────

export interface CertificatePublic {
  code: string;
  username: string;
  track_id: string;
  track_name_es: string;
  track_name_en: string;
  score_pct: number;
  questions: number;
  issued_at: string;
  revoked: boolean;
  /** A certification track's certificate is a "Whetzy preparation certificate". */
  is_certification?: boolean;
}

export interface CertificationAccess {
  track_id: string;
  price_usd: number;
  /** ADR-83: el mismo derecho, pagado con créditos, y lo que tiene el alumno. */
  price_credits: number;
  credits_balance: number;
  paywall_enabled: boolean;
  purchased: boolean;
  /** False hasta que exista el banco reservado: ni se presenta ni se vende. */
  available: boolean;
  can_start: boolean;
}

export const certificates = {
  /** Public on purpose — whoever verifies a certificate has no account here.
   *
   * No special "anonymous" path is needed: the endpoint declares no auth
   * dependency, so a visitor with no token is served exactly like one with a
   * token, and the 401-refresh branch above can never fire on it.
   */
  async verify(code: string) {
    return request<CertificatePublic>(`/exams/certificates/${code}`);
  },
};


export interface InstructorCourse {
  id: string;
  instructor_id: string;
  title: string;
  description: string | null;
  price_cents: number;
  video_url: string | null;
  materials_url: string | null;
  enrolled_count: number;
  revenue_cents: number;
  status: string;
  created_at: string;
}

export interface InstructorAnalytics {
  total_earnings_cents: number;
  pending_payout_cents: number;
  active_courses: number;
  total_students: number;
  avg_completion_percent: number;
}

export interface InstructorPayout {
  id: string;
  period_start: string;
  period_end: string;
  earnings_cents: number;
  status: string;
  payout_date: string | null;
}

export interface InstructorProfile {
  display_name: string;
  bio: string | null;
  avatar_url: string | null;
  website: string | null;
}

/** Marketplace de instructores (serie 28).
 *
 *  El reparto es 80/20 (ADR-41) tras la comisión de Paddle y la retención que fija
 *  H.29; ese cálculo vive en el backend a propósito, para que el cliente no
 *  pueda enseñar una cifra que no sea la que se va a pagar.
 */
export const instructor = {
  async courses() {
    return request<InstructorCourse[]>('/instructor/courses');
  },

  async createCourse(payload: {
    title: string;
    description?: string | null;
    price_cents: number;
    video_url?: string | null;
    materials_url?: string | null;
  }) {
    return request<InstructorCourse>('/instructor/courses', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async analytics() {
    return request<InstructorAnalytics>('/instructor/analytics');
  },

  async payouts() {
    return request<InstructorPayout[]>('/instructor/payouts');
  },

  async profile() {
    return request<InstructorProfile>('/instructor/profile');
  },

  async updateProfile(payload: Partial<InstructorProfile>) {
    return request<InstructorProfile>('/instructor/profile', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },
};

// ── Projects (18.8 / 19.6) ────────────────────────────────────────────

export interface ProjectStepRead {
  id: string;
  step_number: number;
  title_es: string;
  title_en: string;
  instructions_es: string;
  instructions_en: string;
  starter_code: string;
  test_code: string;
}

export interface ProjectRead {
  id: string;
  slug: string;
  track_id: string;
  runtime: 'python' | 'sql' | 'js';
  name_es: string;
  name_en: string;
  description_es: string;
  description_en: string;
  difficulty: number;
  source_url: string;
  source_license: string;
  order: number;
}

export interface ProjectDetail extends ProjectRead {
  steps: ProjectStepRead[];
}

export interface ProjectSubmissionRead {
  id: string;
  project_id: string;
  current_step: number;
  completed: boolean;
  started_at: string;
  completed_at: string | null;
  /** 43.6: código guardado por número de paso ("1", "2", …). */
  step_code?: Record<string, string>;
  /** 43.6: todos los pasos validados en el servidor (hoy, solo SQL). */
  verified?: boolean;
}

export interface StepSubmitResult extends ProjectSubmissionRead {
  step_passed: boolean;
  error: string | null;
  timed_out: boolean;
}

export const projects = {
  async list(trackId?: string, runtime?: string) {
    const params = new URLSearchParams();
    if (trackId) params.set('track_id', trackId);
    if (runtime) params.set('runtime', runtime);
    const qs = params.toString();
    const path = '/projects' + (qs ? '?' + qs : '');
    return request<ProjectRead[]>(path);
  },

  async get(slug: string) {
    return request<ProjectDetail>(`/projects/${slug}`);
  },

  async start(slug: string) {
    return request<ProjectSubmissionRead>(`/projects/${slug}/start`, { method: 'POST' });
  },

  async progress(slug: string) {
    return request<ProjectSubmissionRead>(`/projects/${slug}/progress`);
  },

  /** Legacy compatibility: the server ignores client `passed` as evidence.
   *  SQL is verified server-side; Python/JS remain exploratory until a trusted
   *  verifier is available. The submitted code is still persisted. */
  async submitStep(slug: string, stepNumber: number, code: string, passed: boolean) {
    return request<StepSubmitResult>(`/projects/${slug}/submit-step`, {
      method: 'POST',
      body: JSON.stringify({ step_number: stepNumber, code, passed }),
    });
  },
};

export const pushPreferences = {
  get: () => request<{ push_streak_enabled: boolean }>('/push/preferences'),
  update: (streakEnabled: boolean) =>
    request<{ push_streak_enabled: boolean }>('/push/preferences', {
      method: 'PATCH',
      body: JSON.stringify({ streak_enabled: streakEnabled }),
    }),
};

// ── Privacy (21.3) ──────────────────────────────────────────────────────────

export interface CcpaOptOutResponse {
  ccpa_opt_out: boolean;
}

export interface CcpaDisclosure {
  categories_collected: string[];
  categories_shared: string[];
  business_purpose: string[];
  sale_of_data: string;
  right_to_delete: string;
  right_to_know: string;
  right_to_opt_out: string;
  non_discrimination: string;
}

export interface PrivacyRights {
  jurisdiction_note: string;
  rights: string[];
  data_export_url: string;
  delete_account_url: string;
  contact: string;
}

// 46.6a y 46.6 (ADR-68): eventos del cliente. El servidor los guarda sin usuario ni IP.
export type ClientEvent =
  | { type: 'fx_emitted'; tier: 0 | 1 | 2 | 3 | 4; fx: string; sounded: boolean; vibrated: boolean }
  | { type: 'fx_skipped'; tier: 3 | 4; fx: string }
  | { type: 'sound_toggled' | 'haptic_toggled'; enabled: boolean }
  // 46.6: embudo de pago y encuesta de la primera sesión, también sin usuario.
  | { type: 'checkout_viewed' | 'checkout_opened'; plan: 'plus' | 'pro' | 'plus_annual' | 'pro_annual' | 'certification' }
  | { type: 'first_session_survey'; answer: SurveyAnswer };

export type SurveyAnswer = 'a_lot' | 'somewhat' | 'not_really';

export const clientEvents = {
  /** Sin reintento tras un 401: una métrica no debe cerrar la sesión de nadie. */
  send(events: ClientEvent[], keepalive = false) {
    return request<{ accepted: number }>(
      '/analytics/client-events',
      { method: 'POST', body: JSON.stringify({ events }), keepalive },
      false,
    );
  },
};

/** App Store 1.2 (19.11): reportar y bloquear a otro alumno. */
export type UserReportReason = 'inappropriate_name' | 'harassment' | 'spam' | 'other';
export type UserReportContext = 'duel' | 'league' | 'profile' | 'other';

export interface BlockedUser {
  user_id: string;
  username: string;
  display_name: string;
  blocked_at: string;
}

export const moderation = {
  report: (userId: string, reason: UserReportReason, context: UserReportContext) =>
    request<{ id: string }>('/moderation/report', {
      method: 'POST',
      body: JSON.stringify({ reported_user_id: userId, reason, context }),
    }),
  block: (userId: string) =>
    request<BlockedUser>('/moderation/block', { method: 'POST', body: JSON.stringify({ user_id: userId }) }),
  unblock: (userId: string) => request<void>(`/moderation/block/${userId}`, { method: 'DELETE' }),
  blocked: () => request<BlockedUser[]>('/moderation/blocked'),
};

export const privacy = {
  ccpaOptOut: () => request<CcpaOptOutResponse>('/privacy/ccpa-opt-out', { method: 'POST' }),
  ccpaOptIn: () => request<CcpaOptOutResponse>('/privacy/ccpa-opt-out', { method: 'DELETE' }),
  ccpaDisclosure: () => request<CcpaDisclosure>('/privacy/ccpa-disclosure'),
  rights: () => request<PrivacyRights>('/privacy/rights'),
};

export interface CheckoutResponse {
  checkout_url: string;
}

export interface SubscriptionResponse {
  is_premium: boolean;
  subscription_status: string | null;
  subscription_tier: string | null;
  subscription_provider: string | null; // "stripe" | "revenuecat" | "paddle" | null (17.14, H.29)
  stripe_customer_id: string | null;
  stripe_subscription_id: string | null;
}

export const billing = {
  checkout: (priceId: string, euWithdrawalWaiver: boolean = false) =>
    request<CheckoutResponse>('/billing/checkout', {
      method: 'POST',
      body: JSON.stringify({ price_id: priceId, eu_withdrawal_waiver: euWithdrawalWaiver }),
    }),
  subscription: () => request<SubscriptionResponse>('/billing/subscription'),
  /** Público: token de cliente y precios `pri_` para abrir Paddle.js (H.29). */
  paddleConfig: () => request<PaddleConfig>('/billing/paddle/config'),
  /** Cancela al final del periodo pagado; el estado lo actualiza el webhook. */
  cancelPaddle: () =>
    request<{ cancel_requested: boolean; access_until: string | null }>('/billing/paddle/cancel', { method: 'POST' }),
};

export interface PaddleConfig {
  enabled: boolean;
  environment: 'sandbox' | 'production';
  client_token: string | null;
  prices: {
    plus: string | null;
    pro: string | null;
    certification: string | null;
    /** 40.9: solo no-nulo si el dueño encendió `ANNUAL_PLAN_ENABLED`. */
    plus_annual: string | null;
    pro_annual: string | null;
  };
}

export interface PublicCertificate {
  code: string;
  track_name_es: string;
  track_name_en: string;
  issued_at: string;
}

export interface PublicProject {
  slug: string;
  name_es: string;
  name_en: string;
  completed_at: string;
}

export interface PublicProfile {
  username: string;
  display_name: string;
  avatar_emoji: string;
  joined_at: string;
  current_streak: number;
  mastery_avg: number;
  skills_mastered: number;
  certificates: PublicCertificate[];
  projects_completed: PublicProject[];
}

export const profiles = {
  /** Público (0.3): cualquier `username` existente y activo, sin autenticación. */
  get: (username: string) => request<PublicProfile>(`/profiles/${encodeURIComponent(username)}`),
};

// ── Back-office de soporte (serie 44, docs/PLAN_BACKOFFICE.md) ──────────────
// Solo el dueño con la verificación en dos pasos activa: sin ella, 403 con
// `detail: '2fa_required'`.

/** Estado del ciclo de vida de una cuenta (backend `account_lifecycle.StatusLabel`). */
export type AdminAccountStatus = 'active' | 'suspended' | 'deletion_pending' | 'suspended_deletion_pending' | 'purged';

export interface AdminUserListItem {
  id: string;
  username: string;
  email_masked: string;
  created_at: string;
  status: AdminAccountStatus;
}

export interface AdminUserDetail {
  id: string;
  account: {
    username: string;
    display_name: string;
    email: string;
    email_verified: boolean;
    language: string;
    status: AdminAccountStatus;
    /** P0-D: cuenta de pruebas o del equipo, fuera de las cifras de negocio. */
    is_internal?: boolean;
    role: string;
    created_at: string;
    last_active: string | null;
  };
  plan: {
    subscription_tier: string | null;
    subscription_status: string | null;
    subscription_expires_at: string | null;
    subscription_provider: string | null;
    paddle_subscription_id: string | null;
    granted_tier: string | null;
    granted_tier_expires_at: string | null;
    certification_purchases: { track_id: string; source: string; created_at: string }[];
  };
  progress: {
    target_track_id: string | null;
    target_certification_id: string | null;
    skills_practiced: number;
    answers: number;
    level: number;
    current_streak: number;
  };
  security: { recent_events: { action: string; result: string; timestamp: string }[] };
  gdpr: { pending: { type: string; status: string; created_at: string }[] };
}

export type AdminUserAction =
  | 'resend_verification' | 'close_sessions' | 'unlock' | 'grant_plan' | 'suspend' | 'reactivate'
  | 'mark_internal' | 'unmark_internal';

export interface AdminLogItem {
  id: number;
  created_at: string;
  action: string;
  result: string;
  request_id: string | null;
  reason: string | null;
  data: Record<string, unknown> | null;
  actor_username: string | null;
  target_user_id: string | null;
  target_username: string | null;
}

interface Page<T> { items: T[]; page: number; page_size: number; total: number }

// ── 47.9: panel del dueño ─────────────────────────────────────────────────
// Cada tipo lleva solo los campos que el panel lee, y esos campos son los de
// backend/tests/fixtures/admin_contract.json: test_admin_contract.py comprueba
// que el endpoint los devuelve y adminContract.test.ts que este cliente llama a
// cada endpoint del contrato y a ninguno más.

export type AdminSegment = 'all' | 'es' | 'en';
export type AdminRange = 7 | 30 | 90;
// Sin con qué calcularlo, el backend manda null (no un 0 ni una cadena) y el
// panel dice «sin dato» (verificador §7 de 47.9, ronda 2).
export interface AdminKpi { value: number | null; objectives: { m3: number | null; m6: number | null; m12: number | null } }
export interface AdminKpiDashboard {
  generated_at: string;
  kpis: Record<'registered' | 'paying' | 'mrr_usd' | 'retention_d30' | 'k_factor' | 'referral_pct', AdminKpi>;
}
export interface AdminUsersActivity { dau: number; wau: number; mau: number; active_range: number }
export interface AdminFunnel { total_users: number; active_7d: number; active_1d: number; retention_d1: number | null; retention_d7: number | null }
export interface AdminTtfq { p50: number | null; p90: number | null; count: number }
export interface AdminEngagement {
  quiz_sessions: number; total_responses: number; accuracy_pct: number | null; retention_d30: number | null;
  duels_total: number; duels_completed: number;
  top_skills: { skill_id: string; name_es: string; name_en: string; attempts: number }[];
}
export interface AdminMrr {
  month: string; mrr: number; active_subscriptions: number;
  /** P0-D: en prueba no cobran; no cuentan en el MRR y se dicen aparte. */
  trialing_subscriptions: number;
  by_tier: Record<string, number>; source: string; billing_provider: string; billing_mode: string; status: string;
}
/** `conversion_rate` y `churn_rate` son fracciones (0–1), no porcentajes. */
export interface AdminConversions { registered: number; conversions: number; conversion_rate: number | null }
export interface AdminChurn { churn_rate: number | null; cancelled_subscriptions: number; active_subscriptions: number }
export interface AdminKFactor { k_factor: number | null; total_users: number; successful_referrals: number }
export interface AdminScorecard {
  metrics: { key: string; value: number | null; unit: string; status: 'green' | 'yellow' | 'red' | 'no_data' }[];
  targets: Record<string, { m3: number; m6: number; m12: number }>;
}
export interface AdminCredits {
  summary: {
    emitted: number; spent: number; expired: number; net: number; sink_source_ratio: number | null;
    inflation_alert: boolean; by_reason: Record<string, number>;
  };
  entries: { id: string; user_id: string; amount: number; reason: string; created_at: string | null }[];
}
export interface AdminParity { es_count: number; en_count: number; parity_percent: number | null }
export interface AdminGaps { total_skills: number; coverage: Record<string, { name_es: string; name_en: string; question_count: number }> }
export interface AdminReportsSummary { total_reports: number; by_reason: Record<string, number>; most_reported: { question_id: string; reports: number }[] }
export interface AdminRecentReports { reports: { id: string; question_id: string; reason: string; notes: string | null; created_at: string | null }[] }
export interface AdminHealth { status: string; database: string; timestamp: string }
export interface AdminDatabase { tables: { users: number; study_sessions: number; responses: number } }
export interface AdminTutorUsage {
  /** El periodo pedido: la gráfica por día pinta todos sus días (ronda 11). */
  days: number;
  per_user: { user_id: string; email: string; tier: string | null; total_explanations: number; active_days: number }[];
  per_day: { day: string; total: number; users: number }[];
}
export interface StudioIssue { severity: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW'; code: string; message: string }
/** `checked: false` = no hay validador para ese tipo de pregunta; NO significa «correcta». */
export interface StudioValidation { checked: boolean; reason: string | null; issues: StudioIssue[] }
export interface StudioTree {
  files: { path: string; section: 'questions' | 'lessons' | 'glossary'; size: number; items: number }[];
  total_files: number;
  unreadable: number;
}
export interface StudioFile {
  path: string;
  section: 'questions' | 'lessons' | 'glossary';
  validator: string;
  items: { index: number; item: Record<string, unknown>; validation: StudioValidation | null; db: StudioDb | null }[];
}
/** Lo que la base sabe de una pregunta del fichero; `null` = la base no la tiene. */
export interface StudioDb { content_version: number; elo_updates: number; responses: number }
export interface StudioEffects {
  in_database: boolean; from_version: number | null; to_version: number | null;
  responses: number; elo_updates: number; notes: string[];
}
export interface StudioPatch {
  patch: string;
  changes: { index: number; id: string; fields: string[]; bumps_version: boolean; effects: StudioEffects }[];
}
export interface AcademicBin { lo: number; hi: number; n: number; predicted: number; observed: number }
export interface AcademicModel { n: number; users: number; brier: number | null; ece: number | null; auc: number | null; enough: boolean; bins: AcademicBin[] }
export interface AcademicCalibration { min_responses: number; min_users: number; bkt: AcademicModel; elo: AcademicModel }
export interface AcademicQuestion {
  question_id: string; skill_id: string | null; content_version: number | null; elo_rating: number | null; elo_updates: number | null;
  n: number; accuracy: number; expected: number; gap: number; mean_time_ms: number;
  versions: { version: number; n: number; accuracy: number }[];
}
export interface AcademicQuestions {
  min_responses: number; questions_with_responses: number; questions_eligible: number; questions_multi_version: number;
  questions: AcademicQuestion[];
}
export interface AdminDeployInfo { alembic_head: string | null }
export interface AdminAuthEvents { events: { id: string; user_id: string | null; action: string; result: string; ip: string | null; timestamp: string }[] }
export interface AdminLockouts { lockouts: { email: string; ip: string | null; failed_attempts: number }[]; rule: { window_minutes: number; min_failures: number } }
export interface AdminDeletions { deletions: { id: string; user_id: string; status: string; created_at: string | null; completed_at: string | null }[] }
export interface AdminBillingProviderEvent {
  id: string; provider: 'stripe' | 'revenuecat'; event_id: string; event_type: string;
  user_id: string; entity_id: string | null; occurred_at: string; processed_at: string; status: string;
}
export interface AdminBillingProviderEvents {
  events: AdminBillingProviderEvent[]; total: number; limit: number; offset: number;
}

const seg = (s: AdminSegment) => `segment=${s}`;
/** Cálculos sobre un borrador del Content Studio: son POST pero no guardan nada. */
export const adminStudio = {
  validate: (body: { path: string; index: number; fields: Record<string, unknown> }) =>
    request<StudioValidation>('/admin/content/studio/validate', { method: 'POST', body: JSON.stringify(body) }),
  diff: (body: { path: string; edits: { index: number; fields: Record<string, unknown> }[] }) =>
    request<StudioPatch>('/admin/content/studio/diff', { method: 'POST', body: JSON.stringify(body) }),
};
export const adminData = {
  kpi: (s: AdminSegment) => request<AdminKpiDashboard>(`/admin/kpi/dashboard?${seg(s)}`),
  users: (r: AdminRange, s: AdminSegment) => request<AdminUsersActivity>(`/admin/metrics/users?range_days=${r}&${seg(s)}`),
  funnel: (s: AdminSegment) => request<AdminFunnel>(`/admin/metrics/funnel?${seg(s)}`),
  ttfq: (s: AdminSegment) => request<AdminTtfq>(`/admin/metrics/ttfq?${seg(s)}`),
  engagement: (r: AdminRange, s: AdminSegment) => request<AdminEngagement>(`/admin/metrics/engagement?range_days=${r}&${seg(s)}`),
  mrr: (s: AdminSegment) => request<AdminMrr>(`/admin/revenue/mrr?${seg(s)}`),
  conversions: (r: AdminRange, s: AdminSegment) => request<AdminConversions>(`/admin/revenue/conversions?range_days=${r}&${seg(s)}`),
  churn: (r: AdminRange, s: AdminSegment) => request<AdminChurn>(`/admin/revenue/churn?window=${r}d&${seg(s)}`),
  kFactor: (s: AdminSegment) => request<AdminKFactor>(`/admin/economy/k-factor?${seg(s)}`),
  scorecard: (r: AdminRange, s: AdminSegment) => request<AdminScorecard>(`/admin/economy/scorecard?days=${r}&${seg(s)}`),
  credits: (r: AdminRange, s: AdminSegment) => request<AdminCredits>(`/admin/economy/credits?days=${r}&${seg(s)}&limit=20`),
  parity: () => request<AdminParity>('/admin/content/parity'),
  gaps: (lang: 'es' | 'en') => request<AdminGaps>(`/admin/content/gaps?language=${lang}`),
  academicCalibration: () => request<AcademicCalibration>('/admin/academic/calibration'),
  academicQuestions: () => request<AcademicQuestions>('/admin/academic/questions'),
  studioTree: () => request<StudioTree>('/admin/content/studio/tree'),
  studioFile: (path: string) => request<StudioFile>(`/admin/content/studio/file?path=${encodeURIComponent(path)}`),
  reportsSummary: (r: AdminRange, s: AdminSegment) => request<AdminReportsSummary>(`/admin/metrics/reports?range_days=${r}&${seg(s)}`),
  recentReports: () => request<AdminRecentReports>('/admin/reports/recent?limit=50'),
  health: () => request<AdminHealth>('/admin/ops/health'),
  database: () => request<AdminDatabase>('/admin/ops/database'),
  tutorUsage: (r: AdminRange) => request<AdminTutorUsage>(`/admin/ops/tutor-usage?days=${r}`),
  deployInfo: () => request<AdminDeployInfo>('/admin/ops/deploy-info'),
  authEvents: () => request<AdminAuthEvents>('/admin/security/auth-events?limit=50'),
  lockouts: () => request<AdminLockouts>('/admin/security/lockouts'),
  deletions: () => request<AdminDeletions>('/admin/gdpr/deletions?status=pending'),
  providerEvents: () => request<AdminBillingProviderEvents>('/admin/billing/provider-events?event_status=manual_review'),
  actionStatus: (action: string, idempotencyKey: string) =>
    request<{
      status: 'success' | 'failed' | 'pending';
      data: Record<string, unknown>;
      reason: string | null;
      same_session: boolean;
    }>(
      `/admin/actions/${encodeURIComponent(action)}/status?idempotency_key=${encodeURIComponent(idempotencyKey)}`,
    ),
  reviewProviderEvent: (id: string, reason: string, idempotencyKey = getAdminIdempotencyKey('review_billing_provider_event', id)) =>
    request<{ id: string; event_id: string; status: string }>(
      `/admin/billing/provider-events/${id}/review`,
      { method: 'POST', headers: { 'Idempotency-Key': idempotencyKey }, body: JSON.stringify({ reason }) },
    ),
  /** P0-A (2026-11-01): exige 2FA del dueño y un motivo, que queda en el registro. */
  cancelDeletion: (userId: string, reason: string, idempotencyKey = getAdminIdempotencyKey('cancel_deletion', userId)) =>
    request<{ id: string; status: string; reactivated: boolean }>(
      `/admin/gdpr/deletions/${userId}/cancel`,
      { method: 'POST', headers: { 'Idempotency-Key': idempotencyKey }, body: JSON.stringify({ reason }) },
    ),
};

/** Bandeja de reportes entre alumnos (App Store 1.2): solo el dueño, con 2FA. */
export interface AdminReportItem {
  id: string;
  reason: UserReportReason;
  context: UserReportContext;
  created_at: string;
  resolved_at: string | null;
  reporter: { id: string; username: string };
  reported: { id: string; username: string; display_name: string; status: AdminAccountStatus; open_reports: number };
}

export type AdminReportState = 'open' | 'resolved';

export const adminModeration = {
  reports(state: AdminReportState = 'open', page = 1) {
    return request<{ items: AdminReportItem[]; open_count: number; total: number; page: number; page_size: number }>(
      `/admin/moderation/reports?state=${state}&page=${page}`,
    );
  },
  resolve(id: string, reason: string, idempotencyKey = getAdminIdempotencyKey('resolve_report', id)) {
    return request<{ ok: boolean; id: string; resolved_at: string }>(
      `/admin/moderation/reports/${id}/resolve`,
      { method: 'POST', headers: { 'Idempotency-Key': idempotencyKey }, body: JSON.stringify({ reason }) },
    );
  },
};

export const adminUsers = {
  search(q: string, page = 1) {
    return request<Page<AdminUserListItem>>(`/admin/users?q=${encodeURIComponent(q)}&page=${page}`);
  },
  detail(id: string) {
    return request<AdminUserDetail>(`/admin/users/${id}`);
  },
  act(
    id: string,
    action: AdminUserAction,
    body: { reason: string; tier?: 'plus' | 'pro'; days?: number },
    idempotencyKey: string,
  ) {
    return request<{ ok: boolean; action: string; data: Record<string, unknown>; replayed: boolean }>(
      `/admin/users/${id}/actions/${action}`,
      {
        method: 'POST',
        headers: { 'Idempotency-Key': idempotencyKey },
        body: JSON.stringify(body),
      },
    );
  },
  actionStatus(id: string, action: AdminUserAction, idempotencyKey: string) {
    return request<{
      status: 'success' | 'failed' | 'pending';
      data: Record<string, unknown>;
      reason: string | null;
      same_session: boolean;
    }>(
      `/admin/users/${id}/actions/${action}/status?idempotency_key=${encodeURIComponent(idempotencyKey)}`,
    );
  },
  log(page = 1) {
    return request<Page<AdminLogItem>>(`/admin/action-log?page=${page}`);
  },
};
