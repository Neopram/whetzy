import { render, screen, within } from '@testing-library/react';
import { beforeEach, describe, expect, it } from 'vitest';
import i18n from '../i18n';
import { ActivityTime, formatAnswering } from '../components/home/ActivityTime';
import type { ActivityResponse } from '../services/api';

const P = (answers: number, correct: number, secs: number) => ({
  answers, correct, accuracy: answers ? correct / answers : null, answering_seconds: secs, active_days: answers ? 1 : 0,
});
const data: ActivityResponse = {
  generated_at: '2026-11-02T10:00:00Z', tz_offset_min: 0,
  today: P(10, 8, 540), week: P(0, 0, 0), month: P(120, 90, 7500), daily: [],
};

describe('Hoy — tu actividad (tiempo respondiendo)', () => {
  beforeEach(async () => { await i18n.changeLanguage('es'); });
  it('formatea segundos, minutos y horas', () => {
    expect(formatAnswering(45)).toBe('45 s');
    expect(formatAnswering(540)).toBe('9 min');
    expect(formatAnswering(7500)).toBe('2 h 5 min');
    expect(formatAnswering(7200)).toBe('2 h');
  });

  it('hoy, 7 días y 30 días; sin respuestas no inventa un 0 % y no promete «tiempo de estudio»', () => {
    render(<ActivityTime data={data} />);
    const today = screen.getByTestId('activity-today');
    expect(within(today).getByText('9 min')).toBeInTheDocument();
    expect(within(today).getByText('80 % acertadas')).toBeInTheDocument();
    const week = screen.getByTestId('activity-week');
    expect(within(week).getByText('Sin respuestas')).toBeInTheDocument();
    expect(within(week).queryByText(/0 %/)).toBeNull();
    expect(within(screen.getByTestId('activity-month')).getByText('2 h 5 min')).toBeInTheDocument();
    expect(screen.getByTestId('home-activity').textContent).not.toMatch(/tiempo de estudio/i);
  });
});
