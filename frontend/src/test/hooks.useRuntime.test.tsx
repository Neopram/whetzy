/**
 * Tests for src/hooks/useRuntime.ts
 *
 * The underlying runtimes (usePyodide, useSqlRuntime) are mocked at the
 * module boundary: usePyodide drives a real Pyodide WebWorker (excluded
 * from coverage, see vitest.config.ts) and useSqlRuntime already has its
 * own dedicated worker-level tests. What useRuntime itself is responsible
 * for — routing status/runCode to the right underlying runtime, disabling
 * the inactive one, and dispatching JS to its dedicated Worker — is what these
 * tests exercise. The jsdom doubles provide Worker and MessageChannel; they
 * do not navigate real iframe documents in jsdom. These tests mock the frame
 * and port handshake; CSP and origin isolation belong to browser E2E.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useRuntime, runtimeForQuestion } from '../hooks/useRuntime';

const pyodideMock = vi.fn();
const sqlRuntimeMock = vi.fn();

type RuntimeResult = { output: string; error: string | null; timedOut: boolean };

/**
 * jsdom does not navigate iframe documents or execute their inline bootstrap.
 * Model only the host/frame MessagePort contract here; Playwright verifies
 * the real opaque-origin boundary.
 */
async function withMockedSandboxFrame<T>(
  response: RuntimeResult,
  action: () => Promise<T>,
  inspectFrame?: (frame: HTMLIFrameElement, postMessageArgs?: unknown[]) => void,
): Promise<T> {
  const hostPort = {
    onmessage: null as ((event: MessageEvent<RuntimeResult>) => void) | null,
    onmessageerror: null as (() => void) | null,
    start: vi.fn(),
    close: vi.fn(),
  };
  class MockMessageChannel {
    port1 = hostPort;
    port2 = {} as MessagePort;
  }
  vi.stubGlobal('MessageChannel', MockMessageChannel);
  const append = vi.spyOn(document.body, 'append').mockImplementation((...nodes: (Node | string)[]) => {
    const frame = nodes.find((node) => typeof node !== 'string' && node instanceof HTMLIFrameElement) as HTMLIFrameElement | undefined;
    if (!frame) return;
    inspectFrame?.(frame);
    Object.defineProperty(frame, 'contentWindow', {
      configurable: true,
      value: {
        postMessage: (...args: unknown[]) => {
          inspectFrame?.(frame, args);
          queueMicrotask(() => hostPort.onmessage?.({ data: response } as MessageEvent<RuntimeResult>));
        },
      },
    });
    queueMicrotask(() => frame.onload?.(new Event('load')));
  });
  try {
    return await action();
  } finally {
    append.mockRestore();
    vi.unstubAllGlobals();
  }
}

vi.mock('../hooks/usePyodide', () => ({
  usePyodide: (disabled: boolean) => pyodideMock(disabled),
}));
vi.mock('../hooks/useSqlRuntime', () => ({
  useSqlRuntime: (disabled: boolean) => sqlRuntimeMock(disabled),
}));

describe('useRuntime', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    pyodideMock.mockReturnValue({
      status: 'ready',
      runCode: vi.fn().mockResolvedValue({ output: 'py-out', error: null, timedOut: false }),
    });
    sqlRuntimeMock.mockReturnValue({
      status: 'loading',
      runCode: vi.fn().mockResolvedValue({ output: 'sql-out', error: null, timedOut: false }),
    });
  });

  it('routes to the python runtime and disables sql', () => {
    const { result } = renderHook(() => useRuntime('python'));
    expect(result.current.status).toBe('ready');
    expect(pyodideMock).toHaveBeenCalledWith(false);
    expect(sqlRuntimeMock).toHaveBeenCalledWith(true);
  });

  it('python runCode delegates to usePyodide.runCode', async () => {
    const { result } = renderHook(() => useRuntime('python'));
    await expect(result.current.runCode('print(1)')).resolves.toEqual({
      output: 'py-out',
      error: null,
      timedOut: false,
    });
  });

  it('routes to the sql runtime and disables python', () => {
    const { result } = renderHook(() => useRuntime('sql'));
    expect(result.current.status).toBe('loading');
    expect(pyodideMock).toHaveBeenCalledWith(true);
    expect(sqlRuntimeMock).toHaveBeenCalledWith(false);
  });

  it('sql runCode delegates to useSqlRuntime.runCode', async () => {
    const { result } = renderHook(() => useRuntime('sql'));
    await expect(result.current.runCode('SELECT 1')).resolves.toEqual({
      output: 'sql-out',
      error: null,
      timedOut: false,
    });
  });

  it('js runtime is ready and disables both real runtimes', () => {
    const { result } = renderHook(() => useRuntime('js'));
    expect(result.current.status).toBe('ready');
    expect(pyodideMock).toHaveBeenCalledWith(true);
    expect(sqlRuntimeMock).toHaveBeenCalledWith(true);
  });


  it('creates an opaque sandbox frame and transfers one result port', async () => {
    const { result } = renderHook(() => useRuntime('js'));
    let frame: HTMLIFrameElement | undefined;
    let args: unknown[] | undefined;
    const response = await withMockedSandboxFrame(
      { output: 'isolated', error: null, timedOut: false },
      () => result.current.runCode('console.log("isolated")'),
      (observed, messageArgs) => { frame = observed; if (messageArgs) args = messageArgs; },
    );
    expect(response.output).toBe('isolated');
    expect(frame?.getAttribute('sandbox')).toBe('allow-scripts');
    expect(frame?.getAttribute('sandbox')).not.toContain('allow-same-origin');
    expect(frame?.getAttribute('sandbox')).not.toContain('allow-top-navigation');
    expect(frame?.referrerPolicy).toBe('no-referrer');
    expect(frame?.title).toBe('Isolated JavaScript exercise');
    expect(new URL(frame?.src ?? 'http://localhost/').pathname).toBe('/js-sandbox-frame.html');
    expect(args?.[1]).toBe('*');
    expect(args?.[2]).toHaveLength(1);
  });

  it('js runCode devuelve lo que el codigo imprime por console', async () => {
    const { result } = renderHook(() => useRuntime('js'));
    const response = await withMockedSandboxFrame(
      { output: '1', error: null, timedOut: false },
      () => result.current.runCode('console.log(1)'),
    );
    expect(response).toEqual({ output: '1', error: null, timedOut: false });
  });

  it('js runCode devuelve el mensaje de error sin lanzar', async () => {
    const { result } = renderHook(() => useRuntime('js'));
    const response = await withMockedSandboxFrame(
      { output: '', error: 'boom', timedOut: false },
      () => result.current.runCode('throw new Error("boom")'),
    );
    expect(response.error).toBe('boom');
    expect(response.timedOut).toBe(false);
  });
});

describe('runtimeForQuestion', () => {
  it('maps sql_exec to the sql runtime', () => {
    expect(runtimeForQuestion('sql_exec')).toBe('sql');
  });

  it('maps js_exec to the js runtime', () => {
    expect(runtimeForQuestion('js_exec')).toBe('js');
  });

  it('defaults every other question type to python', () => {
    expect(runtimeForQuestion('fill_blank_exec')).toBe('python');
    expect(runtimeForQuestion('fix_bug')).toBe('python');
    expect(runtimeForQuestion('multiple_choice')).toBe('python');
  });

  it('defaults to python when the question type is undefined', () => {
    expect(runtimeForQuestion(undefined)).toBe('python');
  });
});
