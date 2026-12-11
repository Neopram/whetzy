import { test, expect } from '@playwright/test';

test.describe('JavaScript opaque-origin sandbox isolation', () => {
  async function runExercise(
    page: import('@playwright/test').Page,
    code: string,
    timeoutMs = 5000,
  ) {
    return page.evaluate(
      async ({ code, timeoutMs }) => {
        const frame = document.createElement('iframe');
        frame.setAttribute('sandbox', 'allow-scripts');
        frame.setAttribute('aria-hidden', 'true');
        frame.src = '/js-sandbox-frame.html';
        Object.assign(frame.style, {
          position: 'fixed', width: '0', height: '0',
          border: '0', opacity: '0', pointerEvents: 'none',
        });
        return await new Promise<{
          output: string; error: string | null; timedOut: boolean;
        }>((resolve) => {
          let settled = false;
          let channel: MessageChannel | undefined;
          const finish = (result: { output: string; error: string | null; timedOut: boolean }) => {
            if (settled) return;
            settled = true;
            window.clearTimeout(timer);
            channel?.port1.close();
            frame.remove();
            resolve(result);
          };
          // The frame must report its own worker termination first; this
          // later timer only detects a frame that never sends a result.
          const timer = window.setTimeout(
            () => finish({ output: '', error: 'frame watchdog did not respond', timedOut: true }),
            timeoutMs + 3000,
          );
          frame.onerror = () => finish({
            output: '', error: 'sandbox frame failed to load', timedOut: false,
          });
          frame.onload = () => {
            if (!frame.contentWindow) {
              finish({ output: '', error: 'sandbox frame unavailable', timedOut: false });
              return;
            }
            channel = new MessageChannel();
            channel.port1.onmessage = (event: MessageEvent) => finish(event.data);
            channel.port1.onmessageerror = () => finish({
              output: '', error: 'sandbox result decode failed', timedOut: false,
            });
            channel.port1.start();
            frame.contentWindow.postMessage({ code, timeoutMs }, '*', [channel.port2]);
          };
          document.body.append(frame);
        });
      },
      { code, timeoutMs },
    );
  }

  test('uses the pinned opaque-origin bootstrap policy', async ({ page }) => {
    await page.goto('/');
    const response = await page.request.get(new URL('/js-sandbox-frame.html', page.url()).toString());
    expect(response.ok()).toBe(true);
    const policy = response.headers()['content-security-policy'] ?? '';
    const html = await response.text();
    const bootstrap = html.match(/<script>([\s\S]*?)<\/script>/)?.[1];
    expect(bootstrap, 'sandbox bootstrap script must exist').toBeTruthy();
    const digest = await crypto.subtle.digest(
      'SHA-256',
      new TextEncoder().encode(bootstrap!),
    );
    const actualHash = btoa(String.fromCharCode(...new Uint8Array(digest)));
    expect(policy).toContain(`script-src 'sha256-${actualHash}'`);
    expect(policy).toContain('worker-src blob:');
    expect(policy).toContain("connect-src 'none'");
    expect(policy).toContain("frame-ancestors 'self'");
    // X-Frame-Options:SAMEORIGIN can reject a sandboxed iframe once its
    // document receives an opaque origin; frame-ancestors is the embedding gate.
    expect(response.headers()['x-frame-options']).toBeUndefined();

    const result = await runExercise(page, [
      "console.log('origin=' + self.origin);",
      "console.log('document=' + typeof document);",
      "console.log('window=' + typeof window);",
      "console.log('worker=' + typeof Worker);",
      "console.log('sharedWorker=' + typeof SharedWorker);",
      "try { await fetch('/health'); console.log('network=open'); } catch { console.log('network=blocked'); }",
      "try { importScripts('/__whetzy_probe__.js'); console.log('imports=open'); } catch { console.log('imports=blocked'); }",
      "try { new Worker('/__whetzy_probe__.js'); console.log('nested-worker=open'); } catch { console.log('nested-worker=blocked'); }",
      "self.postMessage({ output: 'forged-host-result', error: null, timedOut: false });",
      "console.log('trusted-result');",
    ].join('\n'));

    expect(result.error).toBeNull();
    expect(result.timedOut).toBe(false);
    expect(result.output).toContain('origin=null');
    expect(result.output).toContain('document=undefined');
    expect(result.output).toContain('window=undefined');
    expect(result.output).toContain('worker=undefined');
    expect(result.output).toContain('sharedWorker=undefined');
    expect(result.output).toContain('network=blocked');
    expect(result.output).toContain('imports=blocked');
    expect(result.output).toContain('nested-worker=blocked');
    expect(result.output).toContain('trusted-result');
    expect(result.output).not.toContain('forged-host-result');
  });

  test('terminates an infinite JavaScript loop inside the isolated frame', async ({ page }) => {
    await page.goto('/');
    const started = Date.now();
    const result = await runExercise(page, 'while (true) {}', 500);
    const elapsed = Date.now() - started;
    expect(result.timedOut).toBe(true);
    expect(result.error).toMatch(/worker terminated/i);
    expect(elapsed).toBeLessThan(4000);
  });

  test('cannot read host-origin IndexedDB or CacheStorage markers', async ({ page }) => {
    await page.goto('/');
    const probes = await page.evaluate(async () => {
      const dbName = 'whetzy-sandbox-probe-' + crypto.randomUUID();
      const cacheName = 'whetzy-sandbox-probe-' + crypto.randomUUID();
      const request = indexedDB.open(dbName, 1);
      const db = await new Promise<IDBDatabase>((resolve, reject) => {
        request.onupgradeneeded = () => request.result.createObjectStore('secrets');
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      await new Promise<void>((resolve, reject) => {
        const tx = db.transaction('secrets', 'readwrite');
        tx.objectStore('secrets').put('host-origin-secret', 'marker');
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      });
      db.close();
      const cache = await caches.open(cacheName);
      await cache.put('/__whetzy_sandbox_probe__', new Response('host-cache-secret'));
      return { dbName, cacheName };
    });

    try {
      const result = await runExercise(page, [
        `const dbName = ${JSON.stringify(probes.dbName)};`,
        `const cacheName = ${JSON.stringify(probes.cacheName)};`,
        "let idb = 'indexeddb-blocked';",
        "try {",
        "  const db = await new Promise((resolve, reject) => {",
        "    const request = indexedDB.open(dbName);",
        "    request.onsuccess = () => resolve(request.result);",
        "    request.onerror = () => reject(request.error);",
        "  });",
        "  if (db.objectStoreNames.contains('secrets')) {",
        "    const value = await new Promise((resolve, reject) => {",
        "      const request = db.transaction('secrets').objectStore('secrets').get('marker');",
        "      request.onsuccess = () => resolve(request.result);",
        "      request.onerror = () => reject(request.error);",
        "    });",
        "    idb = value === 'host-origin-secret' ? 'indexeddb-readable' : 'indexeddb-no-marker';",
        "  } else { idb = 'indexeddb-no-marker'; }",
        "  db.close();",
        "} catch {}",
        "let cacheResult = 'cache-blocked';",
        "try {",
        "  const cache = await caches.open(cacheName);",
        "  const response = await cache.match('/__whetzy_sandbox_probe__');",
        "  cacheResult = response && await response.text() === 'host-cache-secret' ? 'cache-readable' : 'cache-no-marker';",
        "} catch {}",
        "console.log(idb);",
        "console.log(cacheResult);",
      ].join('\n'));

      expect(result.error).toBeNull();
      expect(result.timedOut).toBe(false);
      expect(result.output).toMatch(/indexeddb-(blocked|no-marker)/);
      expect(result.output).toMatch(/cache-(blocked|no-marker)/);
      expect(result.output).not.toContain('indexeddb-readable');
      expect(result.output).not.toContain('cache-readable');
    } finally {
      await page.evaluate(async ({ dbName, cacheName }) => {
        await caches.delete(cacheName);
        await new Promise<void>((resolve) => {
          const request = indexedDB.deleteDatabase(dbName);
          request.onsuccess = request.onerror = request.onblocked = () => resolve();
        });
      }, probes);
    }
  });


  test('cannot access host cookies, local/session storage or host browsing context',
    async ({ page }) => {
    await page.goto('/');
    const key = 'whetzy-sandbox-boundary-' + Date.now();
    const secret = 'host-origin-secret-marker';
    await page.evaluate(({ key, secret }) => {
      document.cookie = `${key}=${secret}; Path=/; SameSite=Lax`;
      localStorage.setItem(key, secret);
      sessionStorage.setItem(key, secret);
    }, { key, secret });
    try {
      const result = await runExercise(page, [
        "console.log('document=' + typeof document);",
        "console.log('window=' + typeof window);",
        "console.log('localStorage=' + typeof localStorage);",
        "console.log('sessionStorage=' + typeof sessionStorage);",
        "console.log('parent=' + typeof parent);",
        "console.log('top=' + typeof top);",
        "console.log('opener=' + typeof opener);",
        `const probeKey = ${JSON.stringify(key)};`,
        `const marker = ${JSON.stringify(secret)};`,
        "let parentNavigation = 'blocked';",
        "try { parent.location = 'https://whetzy.invalid/';",
        "parentNavigation = 'open'; } catch {}",
        "let topNavigation = 'blocked';",
        "try { top.location = 'https://whetzy.invalid/';",
        "topNavigation = 'open'; } catch {}",
        "console.log('parent-navigation=' + parentNavigation);",
        "console.log('top-navigation=' + topNavigation);",
        "let cookieResult = 'cookie-api-unavailable';",
        "try {",
        "  if (typeof cookieStore !== 'undefined') {",
        "    const cookie = await cookieStore.get(probeKey);",
        "    cookieResult = cookie?.value === marker",
        "      ? 'cookie-readable'",
        "      : 'cookie-no-marker';",
        "  }",
        "} catch { cookieResult = 'cookie-blocked'; }",
        "console.log(cookieResult);",
      ].join('\\n'));
      expect(result.error).toBeNull();
      expect(result.timedOut).toBe(false);
      const unavailableApis = [
        'document=undefined', 'window=undefined', 'localStorage=undefined',
        'sessionStorage=undefined', 'parent=undefined', 'top=undefined', 'opener=undefined',
      ];
      for (const api of unavailableApis) expect(result.output).toContain(api);
      expect(result.output).toContain('parent-navigation=blocked');
      expect(result.output).toContain('top-navigation=blocked');
      expect(result.output).toMatch(/cookie-(blocked|no-marker|api-unavailable)/);
      expect(result.output).not.toContain('cookie-readable');
      expect(result.output).not.toContain(secret);
    } finally {
      await page.evaluate(({ key }) => {
        document.cookie = `${key}=; Path=/; Max-Age=0; SameSite=Lax`;
        localStorage.removeItem(key);
        sessionStorage.removeItem(key);
      }, { key });
    }
  });

  test('host timeout destroys the execution context and a fresh run recovers', async ({ page }) => {
    await page.goto('/');
    const timedOut = await runExercise(page, 'while (true) {}', 250);
    expect(timedOut.timedOut).toBe(true);

    const recovered = await runExercise(page, "console.log('42');");
    expect(recovered.error).toBeNull();
    expect(recovered.timedOut).toBe(false);
    expect(recovered.output.trim()).toBe('42');
  });

  test('caps exercise source and output sizes', async ({ page }) => {
    await page.goto('/');
    const oversized = await runExercise(page, 'x'.repeat(51 * 1024));
    expect(oversized.error).toContain('50 KiB');

    const output = await runExercise(page, "console.log('x'.repeat(80 * 1024));");
    expect(output.error).toBeNull();
    expect(output.output.length).toBeLessThanOrEqual(64 * 1024);
  });
});

