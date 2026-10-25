/**
 * 34.3 (segundo verificador adversario, 2026-10-24): el Sheet se abría sin mover
 * el foco, así que con teclado se seguía en el botón de detrás del fondo, y el
 * diálogo no tenía nombre. Al abrir, el foco entra en el panel; al cerrar, vuelve
 * a quien lo abrió; el panel se llama como su título.
 */
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { useState } from 'react';
import { Sheet } from '../components/common/Sheet';

afterEach(cleanup);

function Demo() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>Abrir</button>
      <Sheet open={open} onClose={() => setOpen(false)} title="Filtros">
        <p>Contenido</p>
      </Sheet>
    </>
  );
}

describe('Sheet: foco y nombre', () => {
  it('al abrir el foco entra en el panel, que se llama como su título', async () => {
    render(<Demo />);
    const trigger = screen.getByRole('button', { name: 'Abrir' });
    trigger.focus();
    trigger.click();
    const dialog = await screen.findByRole('dialog', { name: 'Filtros' });
    expect(dialog.contains(document.activeElement)).toBe(true);
  });

  it('al cerrar con Escape el foco vuelve al botón que lo abrió', async () => {
    render(<Demo />);
    const trigger = screen.getByRole('button', { name: 'Abrir' });
    trigger.focus();
    trigger.click();
    await screen.findByRole('dialog');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
    await new Promise((r) => setTimeout(r, 400));
    expect(document.activeElement).toBe(trigger);
  });
});
