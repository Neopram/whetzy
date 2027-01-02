import { test, expect } from '@playwright/test';

/**
 * Pyodide sandbox hardening tests (task 2.2, repaired by 12.11).
 *
 * Uses a minimal harness page (/pyodide-sandbox-test.html) that drives the
 * worker directly, bypassing the app UI. Three properties are verified:
 *
 * 1. `import os` raises ImportError (blocked).
 * 2. `while True: pass` is interrupted and the WORKER reports timedOut:true.
 * 3. The interpreter survives that interrupt and runs the next snippet.
 *
 * Why (2) is worded that way: the previous version of this file asserted the
 * same DOM node, but the harness itself filled it in — it ran its own kill
 * timer and wrote `timedOut: true` when the worker went quiet. So the test
 * passed against a worker whose timeout could never fire (the timer was set
 * inside the worker, whose event loop is blocked while `runPython` runs), and
 * that is what shipped. The harness now reports only what the worker said, and
 * records an explicit failure if the worker never answers.
 *
 * (3) is not a bonus: interrupting rather than terminating is the entire point
 * of the SharedArrayBuffer, and the only way to tell them apart from outside is
 * that after an interrupt the next run is instant instead of paying a full
 * Pyodide reload.
 */

// Pyodide downloads ~13 MB of WASM on first run — allow generous time.
const PYODIDE_READY_TIMEOUT = 120_000;

async function readResult(page: import('@playwright/test').Page, id: string) {
  const raw = await page.locator(`#result-${id}`).textContent();
  return JSON.parse(raw ?? '{}') as {
    error: string | null;
    output: string;
    timedOut: boolean;
    harnessGaveUp?: boolean;
  };
}

async function waitForInterruptSupport(page: import('@playwright/test').Page) {
  await page.waitForFunction(
    () => {
      const status = document.getElementById('status')?.textContent ?? '';
      return status !== '' && status !== 'loading';
    },
    { timeout: PYODIDE_READY_TIMEOUT + 30_000 },
  );

  const raw = await page.locator('#status').textContent();
  let state: { status?: string; interruptSupported?: boolean; interruptError?: string | null };
  try {
    state = JSON.parse(raw ?? '{}') as {
      status?: string;
      interruptSupported?: boolean;
      interruptError?: string | null;
    };
  } catch {
    throw new Error(`Pyodide worker failed before readiness: ${raw ?? '(empty status)'}`);
  }
  expect(state.status, `worker status: ${raw}`).toBe('ready');
  expect(
    state.interruptSupported,
    `Pyodide must confirm SharedArrayBuffer interruption support: ${state.interruptError ?? raw}`,
  ).toBe(true);
}

test.describe('Pyodide sandbox hardening', () => {
  test.setTimeout(180_000);

  test('import os is blocked', async ({ page }) => {
    await page.goto('/pyodide-sandbox-test.html');
    await waitForInterruptSupport(page);

    await page.waitForFunction(
      () => (document.getElementById('result-import-os')?.textContent ?? '') !== '',
      { timeout: PYODIDE_READY_TIMEOUT + 30_000 },
    );

    const result = await readResult(page, 'import-os');
    expect(
      result.error,
      `import os must raise ImportError; got: ${JSON.stringify(result.error)}`,
    ).toMatch(/ImportError|not allowed/i);
    expect(result.timedOut).toBe(false);
  });

  test('while True: pass is interrupted, and the worker itself says so', async ({ page }) => {
    await page.goto('/pyodide-sandbox-test.html');
    await waitForInterruptSupport(page);

    const start = Date.now();
    await page.waitForFunction(
      () => (document.getElementById('result-timeout')?.textContent ?? '') !== '',
      { timeout: PYODIDE_READY_TIMEOUT + 40_000 },
    );

    const result = await readResult(page, 'timeout');
    const elapsed = (Date.now() - start) / 1000;

    // The harness writes this instead of a fake pass when the worker goes quiet.
    expect(
      result.harnessGaveUp ?? false,
      'the worker never reported back: the interrupt did not land, which is the ' +
        'exact failure this test exists to catch (see task 12.11)',
    ).toBe(false);

    expect(
      result.timedOut,
      `the worker must report timedOut; got: ${JSON.stringify(result)}`,
    ).toBe(true);
    // The interrupt arrives as a KeyboardInterrupt inside Python — evidence that
    // execution was stopped, not that the worker was killed from outside.
    expect(`${result.error ?? ''}${result.output}`).toMatch(/KeyboardInterrupt|TimeoutError/);
    expect(
      elapsed,
      `timeout test completed in ${elapsed.toFixed(1)}s — must finish within 60s of page load`,
    ).toBeLessThan(60);
  });

  test('the interpreter survives the interrupt and runs the next snippet', async ({ page }) => {
    await page.goto('/pyodide-sandbox-test.html');
    await waitForInterruptSupport(page);

    await page.waitForFunction(
      () => (document.getElementById('result-after-timeout')?.textContent ?? '') !== '',
      { timeout: PYODIDE_READY_TIMEOUT + 60_000 },
    );

    const result = await readResult(page, 'after-timeout');
    expect(result.error, `a run after the interrupt must succeed; got: ${result.error}`).toBeNull();
    expect(result.output.trim()).toBe('42');
  });
});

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

    const appResponse = await page.request.get(page.url());
    expect(appResponse.headers()['cross-origin-opener-policy']).toBe('same-origin');
    expect(appResponse.headers()['cross-origin-embedder-policy']).toBe('credentialless');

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
    // The app shell retains COOP/COEP for Pyodide and SharedArrayBuffer.
    // The bounded opaque-origin child does not need either response header.
    expect(response.headers()['cross-origin-opener-policy']).toBeUndefined();
    expect(response.headers()['cross-origin-embedder-policy']).toBeUndefined();

    const result = await runExercise(page, [
      "console.log('origin=' + self.origin);",
      "console.log('document=' + typeof document);",
      "console.log('window=' + typeof window);",
      "console.log('worker=' + typeof Worker);",
      "console.log('sharedWorker=' + typeof SharedWorker);",
      "console.log('localStorage=' + typeof localStorage);",
      "console.log('sessionStorage=' + typeof sessionStorage);",
      "console.log('parent=' + typeof parent);",
      "console.log('top=' + typeof top);",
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
    expect(result.output).toContain('localStorage=undefined');
    expect(result.output).toContain('sessionStorage=undefined');
    expect(result.output).toContain('parent=undefined');
    expect(result.output).toContain('top=undefined');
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

  test('host timeout destroys the execution context and a fresh run recovers', async ({ page }) => {
    await page.goto('/');
    const timedOut = await runExercise(page, 'while (true) {}', 250);
    expect(timedOut.timedOut).toBe(true);

    const recovered = await runExercise(page, "console.log('42');");
    expect(recovered.error).toBeNull();
    expect(recovered.timedOut).toBe(false);
    expect(recovered.output.trim()).toBe('42');
  });

  test('does not traverse learner objects while capturing console output', async ({ page }) => {
    await page.goto('/');
    const result = await runExercise(page, [
      "let getterInvoked = false;",
      "const value = { get payload() { getterInvoked = true; return 'x'.repeat(5 * 1024 * 1024); } };",
      "console.log(value);",
      "console.log(BigInt('9'.repeat(10000)));",
      "console.log('getterInvoked=' + getterInvoked);",
    ].join('\\n'));

    expect(result.error).toBeNull();
    expect(result.timedOut).toBe(false);
    expect(result.output).toContain('[Object]');
    expect(result.output).toContain('[BigInt]');
    expect(result.output).toContain('getterInvoked=false');
    expect(result.output.length).toBeLessThanOrEqual(64 * 1024);
  });

  test('caps empty console calls so they cannot grow the capture buffer', async ({ page }) => {
    await page.goto('/');
    const result = await runExercise(page, 'for (let index = 0; index < 10000; index += 1) console.log();');
    expect(result.error).toBeNull();
    expect(result.timedOut).toBe(false);
    expect(result.output.length).toBeLessThanOrEqual(2048);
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
