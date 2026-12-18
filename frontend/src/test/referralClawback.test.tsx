/**
 * Admin → Economía → Referidos (ECONOMIA §3.5). Hasta el 2026-10-02 un
 * referido abonado no se podía deshacer: ni endpoint ni pantalla.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { ReferralClawback } from '../components/admin/ReferralClawback';
import { adminEconomy } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, adminEconomy: { referrals: vi.fn(), clawback: vi.fn() } };
});

const referrals = adminEconomy.referrals as unknown as ReturnType<typeof vi.fn>;
const clawback = adminEconomy.clawback as unknown as ReturnType<typeof vi.fn>;

const row = (id: string, status: string) => ({
  id, referrer_id: `ref-${id}-aaaaaaaa`, referred_id: `new-${id}-bbbbbbbb`, status,
  activated_at: null, credited_at: null, created_at: '2026-10-01T00:00:00Z',
});
const page = (rows: ReturnType<typeof row>[], total = rows.length, offset = 0) => ({
  referrals: rows, total, limit: 20, offset, segment: 'all',
});
const ASKED = ['activated', 'credited'];

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  referrals.mockResolvedValue(page([row('1', 'credited'), row('4', 'activated')]));
});
afterEach(cleanup);

describe('ReferralClawback', () => {
  it('pide al servidor solo activados y abonados y pinta lo que devuelve', async () => {
    // 44.3: antes pedía los 100 últimos de cualquier estado y filtraba aquí, así que
    // un abonado con 100 referidos más nuevos detrás no salía nunca.
    render(<ReferralClawback />);
    expect(await screen.findAllByRole('button', { name: 'Clawback' })).toHaveLength(2);
    expect(referrals).toHaveBeenCalledWith(ASKED, { limit: 20, offset: 0, segment: 'all' });
    const items = screen.getAllByRole('listitem').map((li) => li.textContent);
    expect(items[0]).toContain('· abonado');
    expect(items[1]).toContain('· activado');
  });

  it('pagina con el total del servidor', async () => {
    referrals.mockResolvedValue(page([row('1', 'credited')], 45));
    render(<ReferralClawback />);
    expect(await screen.findByText('Página 1 de 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Anterior' })).toBeDisabled();
    referrals.mockResolvedValue(page([row('21', 'activated')], 45, 20));
    fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }));
    expect(await screen.findByText('Página 2 de 3')).toBeInTheDocument();
    expect(referrals).toHaveBeenLastCalledWith(ASKED, { limit: 20, offset: 20, segment: 'all' });
  });

  // Seguimiento de 47.9: la lista ignoraba el idioma elegido en el panel y una
  // nota lo avisaba; ahora lo respeta (el backend ya filtraba por segmento).
  it('con un idioma elegido, pide solo los referidos de ese idioma', async () => {
    render(<ReferralClawback segment="es" />);
    await screen.findAllByRole('button', { name: 'Clawback' });
    expect(referrals).toHaveBeenCalledWith(ASKED, { limit: 20, offset: 0, segment: 'es' });
  });

  it('al cambiar de idioma recarga desde la página 1 con el idioma nuevo', async () => {
    referrals.mockResolvedValue(page([row('1', 'credited')], 21));
    const { rerender } = render(<ReferralClawback segment="es" />);
    await screen.findByText('Página 1 de 2');
    fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }));
    await waitFor(() => expect(referrals).toHaveBeenLastCalledWith(ASKED, { limit: 20, offset: 20, segment: 'es' }));

    rerender(<ReferralClawback segment="en" />);
    await waitFor(() => expect(referrals).toHaveBeenLastCalledWith(ASKED, { limit: 20, offset: 0, segment: 'en' }));
  });

  it('sin más de una página no hay controles', async () => {
    render(<ReferralClawback />);
    await screen.findAllByRole('button', { name: 'Clawback' });
    expect(screen.queryByRole('button', { name: 'Siguiente' })).toBeNull();
  });

  it('si el clawback vacía la última página, vuelve a la anterior', async () => {
    clawback.mockResolvedValue({ recovered_credits: 300, unrecovered_credits: 0, milestone_revoked: null });
    referrals.mockResolvedValue(page([row('1', 'credited')], 21));
    render(<ReferralClawback />);
    await screen.findByText('Página 1 de 2');
    referrals.mockResolvedValue(page([row('21', 'credited')], 21, 20));
    fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }));
    await screen.findByText('Página 2 de 2');

    referrals.mockResolvedValueOnce(page([], 20, 20)).mockResolvedValue(page([row('1', 'credited')], 20));
    fireEvent.click(screen.getByRole('button', { name: 'Clawback' }));
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar clawback' }));
    expect(await screen.findByRole('status')).toHaveTextContent('Hecho: 300 créditos recuperados');
    await waitFor(() => expect(referrals).toHaveBeenLastCalledWith(ASKED, { limit: 20, offset: 0, segment: 'all' }));
    expect(await screen.findAllByRole('button', { name: 'Clawback' })).toHaveLength(1);
    expect(screen.queryByText(/Página/)).toBeNull();
  });

  it('cada estado de un referido tiene nombre en ES y en EN', () => {
    for (const lng of ['es', 'en']) {
      for (const st of ['pending', 'activated', 'credited', 'rejected', 'clawed_back']) {
        expect(i18n.exists(`admin.referrals.status.${st}`, { lng }), `${lng} ${st}`).toBe(true);
      }
    }
  });

  it('el clawback pide confirmación y manda el motivo', async () => {
    clawback.mockResolvedValue({ recovered_credits: 100, unrecovered_credits: 200, milestone_revoked: 'pro_month' });
    render(<ReferralClawback />);
    const buttons = await screen.findAllByRole('button', { name: 'Clawback' });
    expect(buttons).toHaveLength(2);

    fireEvent.change(screen.getAllByLabelText('Motivo')[0], { target: { value: 'refund' } });
    fireEvent.click(buttons[0]);
    expect(clawback).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar clawback' }));

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Hecho: 100 créditos recuperados, 200 ya gastados. Premio retirado: pro_month.',
    );
    expect(clawback).toHaveBeenCalledWith('1', 'refund', expect.stringMatching(/^[0-9a-f-]{36}$/i));
    expect(referrals).toHaveBeenCalledTimes(2);
  });

  it('cancelar no deshace nada', async () => {
    render(<ReferralClawback />);
    fireEvent.click((await screen.findAllByRole('button', { name: 'Clawback' }))[1]);
    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
    expect(screen.queryByRole('button', { name: 'Confirmar clawback' })).toBeNull();
    expect(clawback).not.toHaveBeenCalled();
  });
});
