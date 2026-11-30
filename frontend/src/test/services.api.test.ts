/**
 * Tests for src/services/api.ts — HttpOnly cookie auth.
 * Uses vi.stubGlobal('fetch', ...) so no real network calls.
 *
 * `isAuthenticated()` reads the `whetzy_logged_in` non-HttpOnly cookie, not
 * localStorage tokens (removed in 22.15) — but only same-site, since it's
 * host-only to whichever domain answered the login. `App.tsx` stopped using
 * it for the initial decision in production, where frontend and backend are
 * different domains and the cookie is never visible there (30.9).
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';

const makeFetch = (status: number, body: unknown, ok = status >= 200 && status < 300) =>
  vi.fn().mockResolvedValue({
    ok,
    status,
    json: () => Promise.resolve(body),
  });

function setLoggedInCookie(value = '1') {
  document.cookie = `whetzy_logged_in=${value}; path=/`;
}

function clearLoggedInCookie() {
  document.cookie = 'whetzy_logged_in=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT';
}

describe('api service — isAuthenticated', () => {
  beforeEach(() => {
    clearLoggedInCookie();
    localStorage.clear();
    vi.resetModules();
  });

  it('returns false when no cookie set', async () => {
    const { isAuthenticated } = await import('../services/api');
    expect(isAuthenticated()).toBe(false);
  });

  it('returns true when whetzy_logged_in cookie is set', async () => {
    setLoggedInCookie();
    const { isAuthenticated } = await import('../services/api');
    expect(isAuthenticated()).toBe(true);
  });

  it('clears legacy localStorage tokens on import', async () => {
    localStorage.setItem('whetzy_access_token', 'old');
    localStorage.setItem('whetzy_refresh_token', 'old');
    await import('../services/api');
    expect(localStorage.getItem('whetzy_access_token')).toBeNull();
    expect(localStorage.getItem('whetzy_refresh_token')).toBeNull();
  });
});

describe('api service — auth.login', () => {
  beforeEach(() => {
    clearLoggedInCookie();
    localStorage.clear();
    vi.resetModules();
  });
  afterEach(() => vi.unstubAllGlobals());

  it('returns tokens on success and sends credentials: include', async () => {
    const mockFetch = makeFetch(200, { access_token: 'at1', refresh_token: 'rt1' });
    vi.stubGlobal('fetch', mockFetch);
    const { auth } = await import('../services/api');
    const result = await auth.login('user@example.com', 'pass');
    expect(result.access_token).toBe('at1');
    expect(mockFetch.mock.calls[0][1].credentials).toBe('include');
  });

  it('throws on 401', async () => {
    vi.stubGlobal('fetch', makeFetch(401, { detail: 'Incorrect email or password' }, false));
    const { auth } = await import('../services/api');
    await expect(auth.login('bad@example.com', 'wrong')).rejects.toThrow(
      'Incorrect email or password',
    );
  });
});

describe('api service — structured detail (ApiError.detail, isQuotaError, 39.34)', () => {
  beforeEach(() => { clearLoggedInCookie(); localStorage.clear(); vi.resetModules(); });
  afterEach(() => vi.unstubAllGlobals());

  it('preserves the structured quota detail instead of collapsing it to "HTTP 429"', async () => {
    const quotaDetail = {
      code: 'free_daily_quota',
      kind: 'questions',
      limit: 30,
      resets_at: '2026-09-28T00:00:00+00:00',
    };
    vi.stubGlobal('fetch', makeFetch(429, { detail: quotaDetail }, false));
    const { quiz, ApiError, isQuotaError } = await import('../services/api');
    try {
      await quiz.start('study');
      expect.unreachable('should have thrown');
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      const apiErr = err as InstanceType<typeof ApiError>;
      // message stays a matchable code, same pattern WhyButton.tsx already uses for tutor_daily_limit
      expect(apiErr.message).toBe('free_daily_quota');
      expect(apiErr.detail).toEqual(quotaDetail);
      expect(isQuotaError(err)).toBe(true);
      if (isQuotaError(err)) {
        expect(err.detail.kind).toBe('questions');
        expect(err.detail.resets_at).toBe('2026-09-28T00:00:00+00:00');
      }
    }
  });

  it('isQuotaError is false for a plain-string 429 detail (e.g. tutor_daily_limit)', async () => {
    vi.stubGlobal('fetch', makeFetch(429, { detail: 'tutor_daily_limit' }, false));
    const { quiz, isQuotaError } = await import('../services/api');
    try {
      await quiz.start('study');
      expect.unreachable('should have thrown');
    } catch (err) {
      expect(isQuotaError(err)).toBe(false);
    }
  });

  it('falls back to "HTTP <status>" when detail is missing entirely', async () => {
    vi.stubGlobal('fetch', makeFetch(500, {}, false));
    const { quiz } = await import('../services/api');
    await expect(quiz.start('study')).rejects.toThrow('HTTP 500');
  });
});

describe('api service — auth.register', () => {
  beforeEach(() => { clearLoggedInCookie(); localStorage.clear(); vi.resetModules(); });
  afterEach(() => vi.unstubAllGlobals());

  it('returns tokens on success with credentials: include', async () => {
    vi.stubGlobal(
      'fetch',
      makeFetch(201, { access_token: 'at2', refresh_token: 'rt2' }),
    );
    const { auth } = await import('../services/api');
    const result = await auth.register({
      email: 'new@example.com',
      username: 'newuser',
      display_name: 'New',
      password: 'securepass',
      language: 'es',
    });
    expect(result.access_token).toBe('at2');
  });
});

describe('api service — logout', () => {
  beforeEach(() => { clearLoggedInCookie(); localStorage.clear(); vi.resetModules(); });
  afterEach(() => vi.unstubAllGlobals());

  it('calls POST /auth/logout with credentials: include', async () => {
    const mockFetch = makeFetch(200, { message: 'Logged out successfully' });
    vi.stubGlobal('fetch', mockFetch);
    const { logout } = await import('../services/api');
    await logout();
    expect(mockFetch).toHaveBeenCalledTimes(1);
    const [url, opts] = mockFetch.mock.calls[0];
    expect(String(url)).toContain('/auth/logout');
    expect(opts.method).toBe('POST');
    expect(opts.credentials).toBe('include');
  });

  it('does not throw when there is no session left to revoke (401)', async () => {
    vi.stubGlobal('fetch', makeFetch(401, {}, false));
    const { logout } = await import('../services/api');
    await expect(logout()).resolves.toBeUndefined();
  });
});

describe('api service — request retries on 401 via cookie refresh', () => {
  beforeEach(() => { clearLoggedInCookie(); localStorage.clear(); vi.resetModules(); });
  afterEach(() => vi.unstubAllGlobals());

  it('refreshes via cookie and retries on 401', async () => {
    setLoggedInCookie();
    let call = 0;
    const mockFetch = vi.fn().mockImplementation((_url: string, _opts: unknown) => {
      call++;
      if (call === 1) {
        return Promise.resolve({ ok: false, status: 401, json: () => Promise.resolve({}) });
      }
      if (call === 2) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve({ access_token: 'new-at', refresh_token: 'new-rt' }),
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ id: 'u1' }) });
    });
    vi.stubGlobal('fetch', mockFetch);
    const { auth } = await import('../services/api');
    const me = await auth.me();
    expect((me as { id: string }).id).toBe('u1');
    expect(call).toBe(3);
    const refreshCall = mockFetch.mock.calls[1];
    expect(refreshCall[1].credentials).toBe('include');
  });
});


describe('api service — bounded request timeouts and ambiguous outcomes', () => {
  beforeEach(() => {
    clearLoggedInCookie();
    localStorage.clear();
    vi.resetModules();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('aborts a pending quiz-start after 30 seconds and never retries the mutation', async () => {
    vi.useFakeTimers();
    let signal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: string, init: RequestInit) =>
      new Promise<Response>((_resolve, reject) => {
        signal = init.signal as AbortSignal;
        signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
      }),
    );
    vi.stubGlobal('fetch', mockFetch);

    const { quiz, isRequestTimeout } = await import('../services/api');
    const pending = quiz.start('study');
    const capturedResult = pending.then(
      () => { throw new Error('Expected the request to time out'); },
      (error: unknown) => error,
    );
    await vi.advanceTimersByTimeAsync(30_000);
    const timeoutError = await capturedResult;
    expect(isRequestTimeout(timeoutError)).toBe(true);
    expect(timeoutError).toMatchObject({
      status: 408,
      detail: { code: 'request_timeout', outcome: 'unknown', timeout_ms: 30_000 },
    });
    expect(signal?.aborted).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });

  it('keeps the timeout active while reading a successful response body', async () => {
    vi.useFakeTimers();
    let signal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: string, init: RequestInit) => Promise.resolve({
      ok: true,
      status: 200,
      json: () => new Promise<unknown>((_resolve, reject) => {
        signal = init.signal as AbortSignal;
        signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
      }),
    }));
    vi.stubGlobal('fetch', mockFetch);

    const { quiz, isRequestTimeout } = await import('../services/api');
    const pending = quiz.start('study');
    const capturedResult = pending.then(
      () => { throw new Error('Expected the response body to time out'); },
      (error: unknown) => error,
    );
    await vi.advanceTimersByTimeAsync(30_000);
    const timeoutError = await capturedResult;
    expect(isRequestTimeout(timeoutError)).toBe(true);
    expect(signal?.aborted).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });

  it('preserves caller cancellation instead of reporting a network failure', async () => {
    const controller = new AbortController();
    controller.abort();
    const mockFetch = vi.fn((_url: string, init: RequestInit) =>
      Promise.reject(init.signal?.reason ?? new DOMException('Aborted', 'AbortError')),
    );
    vi.stubGlobal('fetch', mockFetch);

    const { quiz } = await import('../services/api');
    const pending = quiz.start('study', undefined, undefined, {}, { signal: controller.signal });

    await expect(pending).rejects.toMatchObject({ name: 'AbortError' });
    expect(mockFetch).not.toHaveBeenCalled();
  });

  it('does not expire a session when the refresh endpoint times out', async () => {
    vi.useFakeTimers();
    setLoggedInCookie();
    let calls = 0;
    const mockFetch = vi.fn((_url: string, init: RequestInit) => {
      calls += 1;
      if (calls === 1) {
        return Promise.resolve({
          ok: false,
          status: 401,
          json: () => Promise.resolve({}),
        });
      }
      return new Promise<Response>((_resolve, reject) => {
        init.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
      });
    });
    const onExpired = vi.fn();
    vi.stubGlobal('fetch', mockFetch);

    const { auth, setOnSessionExpired } = await import('../services/api');
    setOnSessionExpired(onExpired);
    const pending = auth.me();
    const rejection = expect(pending).rejects.toMatchObject({ name: 'ApiError', message: 'Network error', status: null });
    await vi.advanceTimersByTimeAsync(30_000);
    await rejection;
    expect(calls).toBe(2);
    expect(onExpired).not.toHaveBeenCalled();
  });
});


describe('fetchJsonWithTimeout body deadline', () => {
  beforeEach(() => {
    clearLoggedInCookie();
    localStorage.clear();
    vi.resetModules();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('surfaces a timeout instead of swallowing an aborted JSON body as null', async () => {
    vi.useFakeTimers();
    let signal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: RequestInfo | URL, init: RequestInit) => Promise.resolve({
      status: 200,
      json: () => new Promise<unknown>((_resolve, reject) => {
        signal = init.signal as AbortSignal;
        signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
      }),
    } as Response));
    vi.stubGlobal('fetch', mockFetch);

    const { fetchJsonWithTimeout, isRequestTimeout } = await import('../services/api');
    const pending = fetchJsonWithTimeout('/experiments/flags', {}, 8_000);
    const capturedResult = pending.then(
      () => { throw new Error('Expected the response body to time out'); },
      (error: unknown) => error,
    );
    await vi.advanceTimersByTimeAsync(8_000);
    const timeoutError = await capturedResult;
    expect(isRequestTimeout(timeoutError)).toBe(true);
    expect(timeoutError).toMatchObject({
      status: 408,
      detail: { code: 'request_timeout', outcome: 'unknown', timeout_ms: 8_000 },
    });
    expect(signal?.aborted).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });
});


describe('API timeout propagation for non-success and refresh bodies', () => {
  beforeEach(() => {
    clearLoggedInCookie();
    localStorage.clear();
    vi.resetModules();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('does not turn a stalled non-2xx error body into an ordinary HTTP error', async () => {
    vi.useFakeTimers();
    let signal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: string, init: RequestInit) => Promise.resolve({
      ok: false,
      status: 503,
      json: () => new Promise<unknown>((_resolve, reject) => {
        signal = init.signal as AbortSignal;
        signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
      }),
    } as Response));
    vi.stubGlobal('fetch', mockFetch);

    const { quiz, isRequestTimeout } = await import('../services/api');
    const pending = quiz.start('study');
    const capturedResult = pending.then(
      () => { throw new Error('Expected the error body to time out'); },
      (reason: unknown) => reason,
    );
    await vi.advanceTimersByTimeAsync(30_000);
    const error = await capturedResult;

    expect(isRequestTimeout(error)).toBe(true);
    expect(signal?.aborted).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });

  it('does not treat a stalled successful refresh body as a refreshed session', async () => {
    vi.useFakeTimers();
    setLoggedInCookie();
    let calls = 0;
    let refreshSignal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: string, init: RequestInit) => {
      calls += 1;
      if (calls === 1) {
        return Promise.resolve({
          ok: false,
          status: 401,
          json: () => Promise.resolve({}),
        } as Response);
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        json: () => new Promise<unknown>((_resolve, reject) => {
          refreshSignal = init.signal as AbortSignal;
          refreshSignal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
        }),
      } as Response);
    });
    const onExpired = vi.fn();
    vi.stubGlobal('fetch', mockFetch);

    const { auth, setOnSessionExpired } = await import('../services/api');
    setOnSessionExpired(onExpired);
    const pending = auth.me();
    const rejection = expect(pending).rejects.toMatchObject({ name: 'ApiError', message: 'Network error', status: null });
    await vi.advanceTimersByTimeAsync(30_000);
    await rejection;
    expect(refreshSignal?.aborted).toBe(true);
    expect(calls).toBe(2);
    expect(onExpired).not.toHaveBeenCalled();
  });
});


describe('request deadline race and caller cancellation', () => {
  beforeEach(() => {
    clearLoggedInCookie();
    localStorage.clear();
    vi.resetModules();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('settles at the deadline even when the transport ignores AbortSignal', async () => {
    vi.useFakeTimers();
    let signal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: string, init: RequestInit) => {
      signal = init.signal as AbortSignal;
      return new Promise<Response>(() => {
        // Deliberately ignore AbortSignal: the wrapper itself must bound time.
      });
    });
    vi.stubGlobal('fetch', mockFetch);

    const { quiz, isRequestTimeout } = await import('../services/api');
    const pending = quiz.start('study');
    const capturedResult = pending.then(
      () => { throw new Error('Expected the request deadline to settle'); },
      (reason: unknown) => reason,
    );
    await vi.advanceTimersByTimeAsync(30_000);
    const error = await capturedResult;

    expect(isRequestTimeout(error)).toBe(true);
    expect(signal?.aborted).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });

  it('preserves caller cancellation separately from a network failure', async () => {
    const caller = new AbortController();
    let internalSignal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: RequestInfo | URL, init: RequestInit) => {
      internalSignal = init.signal as AbortSignal;
      return new Promise<Response>(() => {
        // Deliberately ignore AbortSignal; caller cancellation must still settle.
      });
    });
    vi.stubGlobal('fetch', mockFetch);

    const { fetchJsonWithTimeout } = await import('../services/api');
    const pending = fetchJsonWithTimeout('/experiments/flags', { signal: caller.signal }, 30_000);
    // Let the transport start so this exercises cancellation in-flight.
    await Promise.resolve();
    expect(mockFetch).toHaveBeenCalledTimes(1);
    caller.abort();

    const error = await pending.then(
      () => { throw new Error('Expected caller cancellation'); },
      (reason: unknown) => reason,
    );
    expect(error).toMatchObject({ name: 'AbortError' });
    expect(internalSignal?.aborted).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });
});


describe('pre-cancelled and unresponsive body requests', () => {
  beforeEach(() => {
    clearLoggedInCookie();
    localStorage.clear();
    vi.resetModules();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('does not start a request when the caller signal was already aborted', async () => {
    const caller = new AbortController();
    caller.abort();
    const mockFetch = vi.fn();
    vi.stubGlobal('fetch', mockFetch);

    const { fetchJsonWithTimeout } = await import('../services/api');
    await expect(
      fetchJsonWithTimeout('/mutating-endpoint', { method: 'POST', signal: caller.signal }, 8_000),
    ).rejects.toMatchObject({ name: 'AbortError' });
    expect(mockFetch).not.toHaveBeenCalled();
  });

  it('settles a stalled JSON body even when the body reader ignores AbortSignal', async () => {
    vi.useFakeTimers();
    let signal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: RequestInfo | URL, init: RequestInit) => {
      signal = init.signal as AbortSignal;
      return Promise.resolve({
        status: 200,
        json: () => new Promise<unknown>(() => {
          // Deliberately ignore the signal to verify the wrapper's hard race.
        }),
      } as Response);
    });
    vi.stubGlobal('fetch', mockFetch);

    const { fetchJsonWithTimeout, isRequestTimeout } = await import('../services/api');
    const pending = fetchJsonWithTimeout('/slow-body', {}, 8_000);
    const capturedResult = pending.then(
      () => { throw new Error('Expected the body deadline to settle'); },
      (reason: unknown) => reason,
    );
    await vi.advanceTimersByTimeAsync(8_000);
    const error = await capturedResult;

    expect(isRequestTimeout(error)).toBe(true);
    expect(signal?.aborted).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });
});


describe('login error body timeout propagation', () => {
  beforeEach(() => {
    clearLoggedInCookie();
    localStorage.clear();
    vi.resetModules();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('preserves a timeout while parsing a non-success login body', async () => {
    vi.useFakeTimers();
    let signal: AbortSignal | undefined;
    const mockFetch = vi.fn((_url: RequestInfo | URL, init: RequestInit) => Promise.resolve({
      ok: false,
      status: 401,
      json: () => new Promise<unknown>((_resolve, reject) => {
        signal = init.signal as AbortSignal;
        signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
      }),
    } as Response));
    vi.stubGlobal('fetch', mockFetch);

    const { auth, isRequestTimeout } = await import('../services/api');
    const pending = auth.login('user@example.com', 'password');
    const capturedResult = pending.then(
      () => { throw new Error('Expected the login error body to time out'); },
      (reason: unknown) => reason,
    );
    await vi.advanceTimersByTimeAsync(30_000);
    const error = await capturedResult;

    expect(isRequestTimeout(error)).toBe(true);
    expect(error).toMatchObject({
      status: 408,
      detail: { code: 'request_timeout', outcome: 'unknown', timeout_ms: 30_000 },
    });
    expect(signal?.aborted).toBe(true);
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });
});
