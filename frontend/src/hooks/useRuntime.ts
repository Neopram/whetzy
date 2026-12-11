// Unified runtime abstraction over Python (Pyodide), SQL (sql.js), and JS.
//
// JavaScript exercises run in a Blob Worker created by a sandboxed iframe with
// an opaque origin. The host can terminate the entire frame on timeout; student
// code never runs in the app origin or has access to the host DOM.

import { usePyodide } from './usePyodide';
import { useSqlRuntime } from './useSqlRuntime';
import type { RunResult } from './usePyodide';

export type RuntimeType = 'python' | 'sql' | 'js';

function runJs(code: string, timeoutMs = 5000): Promise<RunResult> {
  const effectiveTimeoutMs = Number.isFinite(timeoutMs)
    ? Math.min(30_000, Math.max(100, Math.floor(timeoutMs)))
    : 5000;
  return new Promise<RunResult>((resolve) => {
    const frame = document.createElement('iframe');
    frame.setAttribute('sandbox', 'allow-scripts');
    frame.setAttribute('aria-hidden', 'true');
    frame.setAttribute('title', 'Isolated JavaScript exercise');
    frame.tabIndex = -1;
    frame.referrerPolicy = 'no-referrer';
    Object.assign(frame.style, {
      position: 'fixed',
      width: '0',
      height: '0',
      border: '0',
      opacity: '0',
      pointerEvents: 'none',
    });

    let settled = false;
    let channel: MessageChannel | undefined;
    let timer: ReturnType<typeof setTimeout>;
    const settle = (result: RunResult) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      frame.onload = null;
      frame.onerror = null;
      channel?.port1.close();
      frame.remove();
      resolve(result);
    };

    // The iframe's own watchdog terminates the worker at effectiveTimeoutMs.
    // This later timer is only a fail-safe for a frame that never responds.
    timer = setTimeout(() => {
      settle({ output: '', error: 'Isolated runtime watchdog did not respond', timedOut: true });
    }, effectiveTimeoutMs + 3000);

    frame.onerror = () => settle({
      output: '',
      error: 'Isolated JavaScript frame could not be loaded',
      timedOut: false,
    });
    frame.onload = () => {
      if (!frame.contentWindow) {
        settle({ output: '', error: 'Isolated JavaScript frame is unavailable', timedOut: false });
        return;
      }
      channel = new MessageChannel();
      channel.port1.onmessage = (event: MessageEvent<RunResult>) => {
        const value = event.data;
        if (
          !value ||
          typeof value.output !== 'string' ||
          typeof value.timedOut !== 'boolean'
        ) {
          settle({ output: '', error: 'Invalid isolated runtime result', timedOut: false });
          return;
        }
        settle({
          output: value.output.slice(0, 64 * 1024),
          error: value.error == null ? null : String(value.error).slice(0, 2048),
          timedOut: value.timedOut,
        });
      };
      channel.port1.onmessageerror = () => settle({
        output: '',
        error: 'Isolated runtime result could not be decoded',
        timedOut: false,
      });
      channel.port1.start();
      // The frame has an opaque origin, so "*" is required. The transferred
      // MessagePort is the only return path; window messages are not trusted.
      frame.contentWindow.postMessage(
        { code, timeoutMs: effectiveTimeoutMs }, '*', [channel.port2],
      );
    };

    frame.src = '/js-sandbox-frame.html';
    document.body.append(frame);
  });
}

export function useRuntime(type: RuntimeType) {
  const python = usePyodide(type !== 'python');
  const sql = useSqlRuntime(type !== 'sql');

  if (type === 'sql') return { status: sql.status, runCode: sql.runCode };
  if (type === 'js') {
    return {
      status: 'ready' as const,
      runCode: runJs,
    };
  }
  return { status: python.status, runCode: python.runCode };
}

/** Derive the runtime type from a question type string. */
export function runtimeForQuestion(questionType?: string): RuntimeType {
  if (questionType === 'sql_exec') return 'sql';
  if (questionType === 'js_exec') return 'js';
  return 'python';
}
