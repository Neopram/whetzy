/**
 * ADR-98: Pro Max includes certifying exams; an entitled student must not see
 * a misleading one-time purchase price or purchase action.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const screen = readFileSync(join(__dirname, '..', 'pages/MockExamScreen.tsx'), 'utf-8');

describe('ADR-98 Pro Max certification presentation', () => {
  it('only displays the one-time price when the server says payment is required', () => {
    expect(screen).toMatch(
      /access\.available\s*&&\s*!access\.can_start\s*&&\s*access\.paywall_enabled\s*&&\s*canSell\(\)\s*&&\s*\(\s*<p className=\{styles\.format\}>\s*\{t\('mockExam\.certPrice'/s,
    );
  });

  it('only exposes the purchase CTA when the server says payment is required', () => {
    expect(screen).toMatch(
      /access\.available\s*&&\s*!access\.can_start\s*&&\s*access\.paywall_enabled\s*&&\s*canSell\(\)\s*&&\s*\(\s*<a className=\{.*?certBuy/s,
    );
  });

  it('keeps the certifying start action gated by server access', () => {
    expect(screen).toMatch(/disabled=\{phase === 'grading' \|\| !access\.can_start\}/);
  });
});
