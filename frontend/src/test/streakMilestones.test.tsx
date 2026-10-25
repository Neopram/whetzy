/**
 * 47.3 (ADR-72): los hitos de racha de Hoy enseñan lo que el backend paga de
 * verdad (`learning_rewards.py`: 7 días → créditos por semana, 30 → por mes),
 * con la cifra de `/economy/prices`. Sin precios no se promete nada.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { StreakMilestones } from '../components/home/StreakMilestones';
import { economy } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, economy: { ...actual.economy, prices: vi.fn() } };
});
const prices = economy.prices as unknown as ReturnType<typeof vi.fn>;

const PRICES = {
  credit_value_usd: 0.01,
  grifos: [
    { event: 'module_done', credits: 25, cap: 'per_module' },
    { event: 'streak_7', credits: 70, cap: 'per_week' },
    { event: 'streak_30', credits: 300, cap: 'per_month' },
  ],
  sumideros: [],
  learning_monthly_cap: 1000,
};

beforeEach(async () => { await i18n.changeLanguage('es'); });
afterEach(() => { cleanup(); prices.mockReset(); });

describe('StreakMilestones', () => {
  it('dos hitos con la recompensa del backend', async () => {
    prices.mockResolvedValue(PRICES);
    render(<StreakMilestones streak={3} />);
    const seven = await screen.findByTestId('streak-milestone-7');
    expect(seven).toHaveTextContent('+70 créditos por semana');
    expect(seven).toHaveTextContent('Te faltan 4 días');
    expect(screen.getByTestId('streak-milestone-30')).toHaveTextContent('+300 créditos al mes');
    expect(screen.getByText(/tope mensual de 1000 créditos/)).toBeInTheDocument();
  });

  it('un hito alcanzado se marca y deja de contar lo que falta', async () => {
    prices.mockResolvedValue(PRICES);
    render(<StreakMilestones streak={9} />);
    const seven = await screen.findByTestId('streak-milestone-7');
    expect(seven).toHaveAttribute('data-reached', 'true');
    expect(seven).toHaveTextContent('Conseguido');
    expect(screen.getByTestId('streak-milestone-30')).toHaveTextContent('Te faltan 21 días');
  });

  it('un día que falta va en singular', async () => {
    prices.mockResolvedValue(PRICES);
    render(<StreakMilestones streak={6} />);
    expect(await screen.findByTestId('streak-milestone-7')).toHaveTextContent('Te falta 1 día');
  });

  it('la cifra sale del backend, no del código', async () => {
    prices.mockResolvedValue({ ...PRICES, grifos: [{ event: 'streak_7', credits: 55, cap: 'per_week' }] });
    render(<StreakMilestones streak={0} />);
    expect(await screen.findByTestId('streak-milestone-7')).toHaveTextContent('+55 créditos');
    // Un hito que el backend no paga no se enseña.
    expect(screen.queryByTestId('streak-milestone-30')).toBeNull();
  });

  it('sin precios no pinta nada', async () => {
    prices.mockRejectedValue(new Error('offline'));
    const { container } = render(<StreakMilestones streak={3} />);
    await act(async () => { await new Promise((r) => setTimeout(r, 20)); });
    expect(container).toBeEmptyDOMElement();
  });

  it('una respuesta con otra forma (sin `grifos`) no tumba Hoy: no pinta nada', async () => {
    // CI de df4a56f: tutor.spec responde `{}` a todo lo que no conoce y Hoy
    // entera se caía en `grifos.find`.
    prices.mockResolvedValue({});
    const { container } = render(<StreakMilestones streak={3} />);
    // Dejar que useApi entregue los datos y React vuelva a pintar con ellos.
    await act(async () => { await new Promise((r) => setTimeout(r, 20)); });
    expect(prices).toHaveBeenCalled();
    expect(container).toBeEmptyDOMElement();
  });

  it('en inglés', async () => {
    await i18n.changeLanguage('en');
    prices.mockResolvedValue(PRICES);
    render(<StreakMilestones streak={3} />);
    const seven = await screen.findByTestId('streak-milestone-7');
    expect(seven).toHaveTextContent('+70 credits a week');
    expect(seven).toHaveTextContent('4 days to go');
  });
});
