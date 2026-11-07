/**
 * 53.13 b (ADR-87 #9): StatusChip, cinco estados. Fija lo que importa de un
 * chip de estado: el texto siempre está (el color no es la única señal), cada
 * estado se distingue por `data-status` y por su clase, y no se confunde con
 * el `BandChip` (ADR-60), que habla de evidencia y no de trámites.
 */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { StatusChip, type ChipStatus } from '../components/common/StatusChip';

afterEach(cleanup);

const STATUSES: ChipStatus[] = ['success', 'progress', 'warning', 'error', 'info'];

describe('53.13 b: StatusChip', () => {
  it('pinta su texto y lo marca con su estado', () => {
    render(<StatusChip status="warning">Pendiente de pago</StatusChip>);
    const chip = screen.getByText('Pendiente de pago');
    expect(chip).toHaveAttribute('data-status', 'warning');
  });

  it('los cinco estados llevan una clase distinta cada uno', () => {
    const classes = STATUSES.map((s) => {
      const { container, unmount } = render(<StatusChip status={s}>{s}</StatusChip>);
      const cls = (container.firstElementChild as HTMLElement).className;
      unmount();
      return cls;
    });
    expect(new Set(classes).size).toBe(STATUSES.length);
  });

  it('sin texto no hay chip con sentido: el contenido es obligatorio por tipo y se pinta tal cual', () => {
    render(<StatusChip status="info"><span data-testid="dentro">Nuevo</span></StatusChip>);
    expect(screen.getByTestId('dentro').parentElement).toHaveAttribute('data-status', 'info');
  });
});
