/**
 * 47.9 (verificador §7, ronda 4): el panel del dueño traduce las acciones de
 * auditoría que escribe el backend (Seguridad y la ficha de Usuarios), pero
 * `2fa_enabled`, `2fa_disabled`, `2fa_backup_code_used` y `session_evoked` no
 * tenían clave y salían en crudo. Esta guarda lee cada `log_audit_event(…, "x")`
 * de backend/app y exige su clave en ES y EN; una llamada con la acción en una
 * variable la haría ciega, así que también se cuentan.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import es from '../i18n/es/producto.json';
import en from '../i18n/en/producto.json';

const APP = join(__dirname, '../../../backend/app');

function pyFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const p = join(dir, n);
    if (statSync(p).isDirectory()) return n === '__pycache__' ? [] : pyFiles(p);
    return n.endsWith('.py') ? [p] : [];
  });
}

const sources = pyFiles(APP).map((p) => readFileSync(p, 'utf8'));
const calls = sources.flatMap((s) => s.match(/(?<!def )log_audit_event\(/g) ?? []).length;
const literal = sources.flatMap((s) => [...s.matchAll(/(?<!def )log_audit_event\(\s*[^,()]+,\s*"([a-z0-9_]+)"/g)].map((m) => m[1]));

describe('acciones de auditoría traducidas en el panel del dueño', () => {
  it('cada llamada del backend lleva la acción como literal (si no, esta guarda no la vería)', () => {
    expect(calls).toBeGreaterThan(0);
    expect(literal).toHaveLength(calls);
  });

  it('cada acción tiene su clave en ES y EN', () => {
    const missing = [...new Set(literal)].flatMap((a) => [
      ...(a in es.adminPanel.enum.authAction ? [] : [`es:${a}`]),
      ...(a in en.adminPanel.enum.authAction ? [] : [`en:${a}`]),
    ]);
    expect(missing).toEqual([]);
  });
});
