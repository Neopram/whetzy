/**
 * Admin → Reportes (App Store 1.2: «timely responses to concerns»). Los
 * reportes entre alumnos llegaban a la base de datos y nadie los veía; aquí el
 * dueño los lee, abre la ficha del reportado (para suspenderlo si hace falta) y
 * los marca resueltos con un motivo, que queda en el registro.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { ReportsPanel } from '../components/admin/ReportsPanel';
import { adminModeration, type AdminReportItem } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, adminModeration: { reports: vi.fn(), resolve: vi.fn() } };
});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

const item = (id: string, over: Partial<AdminReportItem> = {}): AdminReportItem => ({
  id, reason: 'harassment', context: 'league', created_at: '2026-10-26T10:00:00Z', resolved_at: null,
  reporter: { id: 'u-ana', username: 'ana' },
  reported: { id: 'u-beto', username: 'beto', display_name: 'Beto', status: 'active', open_reports: 2 },
  ...over,
});

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  m(adminModeration.reports).mockResolvedValue({ items: [item('r1'), item('r2', { reason: 'spam' })], open_count: 2, page: 1, page_size: 20 });
});
afterEach(cleanup);

describe('Admin — reportes', () => {
  it('lista los abiertos con motivo, sitio, quién y a quién', async () => {
    render(<ReportsPanel onOpenUser={vi.fn()} />);
    expect(await screen.findByText('2 abiertos')).toBeInTheDocument();
    const [first] = screen.getAllByRole('listitem');
    expect(first).toHaveTextContent('Acoso');
    expect(first).toHaveTextContent('Liga');
    expect(first).toHaveTextContent('ana → Beto (@beto)');
    expect(first).toHaveTextContent('2 reportes abiertos');
    expect(adminModeration.reports).toHaveBeenCalledWith('open', 1);
  });

  it('resolver pide motivo, lo manda y quita el reporte de la lista', async () => {
    m(adminModeration.resolve).mockResolvedValue({ ok: true, id: 'r1', resolved_at: '2026-10-26T11:00:00Z' });
    render(<ReportsPanel onOpenUser={vi.fn()} />);
    fireEvent.click((await screen.findAllByRole('button', { name: 'Resolver' }))[0]);
    const confirm = screen.getByRole('button', { name: 'Marcar resuelto' });
    expect(confirm).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Motivo'), { target: { value: 'Nombre cambiado' } });
    fireEvent.click(confirm);
    expect(adminModeration.resolve).toHaveBeenCalledWith('r1', 'Nombre cambiado', expect.stringMatching(/^[0-9a-f-]{36}$/i));
    await waitFor(() => expect(screen.getAllByRole('listitem')).toHaveLength(1));
    expect(screen.getByText('1 abierto')).toBeInTheDocument();
  });

  it('«Ver ficha» abre la del reportado', async () => {
    const onOpenUser = vi.fn();
    render(<ReportsPanel onOpenUser={onOpenUser} />);
    fireEvent.click((await screen.findAllByRole('button', { name: 'Ver ficha de beto' }))[0]);
    expect(onOpenUser).toHaveBeenCalledWith('u-beto');
  });

  it('los resueltos se ven aparte y sin botón de resolver', async () => {
    render(<ReportsPanel onOpenUser={vi.fn()} />);
    await screen.findByText('2 abiertos');
    m(adminModeration.reports).mockResolvedValue({ items: [item('r9', { resolved_at: '2026-10-26T11:00:00Z' })], open_count: 0, page: 1, page_size: 20 });
    fireEvent.click(screen.getByRole('radio', { name: 'Resueltos' }));
    await waitFor(() => expect(adminModeration.reports).toHaveBeenLastCalledWith('resolved', 1));
    await screen.findByText(/Resuelto el/);
    expect(screen.queryByRole('button', { name: 'Resolver' })).toBeNull();
  });

  it('sin reportes abiertos lo dice', async () => {
    m(adminModeration.reports).mockResolvedValue({ items: [], open_count: 0, page: 1, page_size: 20 });
    render(<ReportsPanel onOpenUser={vi.fn()} />);
    expect(await screen.findByText('No hay reportes abiertos.')).toBeInTheDocument();
  });
});
