/**
 * 47.6 (ADR-72): gastar o canjear créditos con éxito suena `purchase` una vez
 * (comodín de racha, informe de dominio, código promocional). Un fallo no
 * suena: no hubo compra.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import * as fx from '../lib/feedbackFx';
import { StreakFreezeShop } from '../components/home/StreakFreezeShop';
import WalletScreen from '../pages/WalletScreen';
import { economy, masteryReports } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    economy: {
      ...actual.economy, balance: vi.fn(), prices: vi.fn(), referralCode: vi.fn(),
      redeemPromo: vi.fn(), streakFreeze: vi.fn(), buyStreakFreeze: vi.fn(),
    },
    masteryReports: { ...actual.masteryReports, buy: vi.fn() },
  };
});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

let emit: ReturnType<typeof vi.spyOn>;
const purchases = () => emit.mock.calls.filter(([e]) => (e as { type: string }).type === 'purchase').length;

beforeEach(async () => {
  await i18n.changeLanguage('es');
  emit = vi.spyOn(fx, 'emit');
  m(economy.balance).mockResolvedValue({ balance: 500, currency: 'credits', expires_in_days: 90 });
  m(economy.referralCode).mockResolvedValue({ code: 'ABC', share_url: 'https://whetzy.com/r/ABC' });
  m(economy.prices).mockResolvedValue({
    credit_value_usd: 0.01, grifos: [], sumideros: [{ item: 'mastery_report', cost: 200 }],
  });
  m(economy.streakFreeze).mockResolvedValue({
    price: 150, balance: 500, held: 0, max_held: 3, purchases_this_week: 0, max_per_week: 1,
    can_buy: true, blocked_by: null,
  });
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

describe('purchase (47.6)', () => {
  it('comodín comprado: suena una vez', async () => {
    m(economy.buyStreakFreeze).mockResolvedValue({ held: 1, balance: 350 });
    render(<StreakFreezeShop />);
    fireEvent.click(await screen.findByRole('button', { name: /Comprar un comodín/ }));
    fireEvent.click(screen.getByRole('button', { name: 'Sí, comprar' }));
    await waitFor(() => expect(purchases()).toBe(1));
  });

  it('comodín que falla: no suena', async () => {
    m(economy.buyStreakFreeze).mockRejectedValue(new Error('red'));
    render(<StreakFreezeShop />);
    fireEvent.click(await screen.findByRole('button', { name: /Comprar un comodín/ }));
    fireEvent.click(screen.getByRole('button', { name: 'Sí, comprar' }));
    await screen.findByText(i18n.t('home.freezeShop.retry'));
    expect(purchases()).toBe(0);
  });

  it('código promocional canjeado: suena', async () => {
    m(economy.redeemPromo).mockResolvedValue({ credits: 100, balance: 600 });
    render(<WalletScreen />);
    fireEvent.change(await screen.findByPlaceholderText('Ingresa tu código'), { target: { value: 'HOLA' } });
    fireEvent.click(screen.getByRole('button', { name: 'Canjear' }));
    await waitFor(() => expect(purchases()).toBe(1));
  });

  it('informe comprado: suena', async () => {
    m(masteryReports.buy).mockResolvedValue({ code: 'R1' });
    render(<WalletScreen />);
    fireEvent.click(await screen.findByRole('button', { name: i18n.t('wallet.reportCta') }));
    await waitFor(() => expect(purchases()).toBe(1));
  });
});
