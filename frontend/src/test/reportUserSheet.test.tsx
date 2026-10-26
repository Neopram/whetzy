/**
 * App Store 1.2: «Reportar o bloquear» a otro alumno desde un duelo o una liga.
 * Apple pide un mecanismo para reportar y la capacidad de bloquear; el backend
 * los tenía desde 19.11 sin ninguna pantalla que los llamara.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { ReportUserSheet } from '../components/social/ReportUserSheet';
import { moderation } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, moderation: { report: vi.fn(), block: vi.fn(), unblock: vi.fn(), blocked: vi.fn() } };
});

const m = (f: unknown) => f as ReturnType<typeof vi.fn>;
const BETO = { id: 'u-beto', name: 'beto' };

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
});
afterEach(cleanup);

describe('ReportUserSheet', () => {
  it('reporta con el motivo elegido y dónde se vio', async () => {
    m(moderation.report).mockResolvedValue({ id: 'r1' });
    render(<ReportUserSheet open user={BETO} context="league" onClose={vi.fn()} />);
    expect(screen.getByRole('dialog', { name: 'Reportar o bloquear a beto' })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('radio', { name: 'Acoso' }));
    fireEvent.click(screen.getByRole('button', { name: 'Enviar reporte' }));

    expect(await screen.findByRole('status')).toHaveTextContent('Gracias: lo revisaremos');
    expect(moderation.report).toHaveBeenCalledWith('u-beto', 'harassment', 'league');
    expect(moderation.block).not.toHaveBeenCalled();
  });

  it('bloquear avisa al padre para que deje de mostrarlo', async () => {
    m(moderation.block).mockResolvedValue({ user_id: 'u-beto' });
    const onBlocked = vi.fn();
    render(<ReportUserSheet open user={BETO} context="duel" onClose={vi.fn()} onBlocked={onBlocked} />);

    fireEvent.click(screen.getByRole('button', { name: 'Bloquear a beto' }));

    expect(await screen.findByRole('status')).toHaveTextContent('Has bloqueado a beto');
    expect(moderation.block).toHaveBeenCalledWith('u-beto');
    expect(onBlocked).toHaveBeenCalledWith('u-beto');
  });

  it('después de reportar se puede bloquear también', async () => {
    m(moderation.report).mockResolvedValue({ id: 'r1' });
    m(moderation.block).mockResolvedValue({ user_id: 'u-beto' });
    render(<ReportUserSheet open user={BETO} context="duel" onClose={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: 'Enviar reporte' }));
    await screen.findByText('Gracias: lo revisaremos.');
    fireEvent.click(screen.getByRole('button', { name: 'Bloquear a beto' }));
    expect(await screen.findByText('Has bloqueado a beto.')).toBeInTheDocument();
    expect(moderation.block).toHaveBeenCalledWith('u-beto');
  });

  it('si falla, lo dice y no da las gracias', async () => {
    m(moderation.report).mockRejectedValue(new Error('HTTP 500'));
    render(<ReportUserSheet open user={BETO} context="duel" onClose={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: 'Enviar reporte' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo enviar');
    expect(screen.queryByRole('status')).toBeNull();
  });

  it('en inglés también', async () => {
    await i18n.changeLanguage('en');
    render(<ReportUserSheet open user={BETO} context="duel" onClose={vi.fn()} />);
    expect(screen.getByRole('dialog', { name: 'Report or block beto' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Inappropriate name' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Block beto' })).toBeInTheDocument();
  });
});
