/**
 * Piezas comunes de Ajustes: Switch (role="switch") y Segmented (grupo con
 * aria-pressed). El estado se dice con atributos, no solo con color.
 */
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { Switch } from '../components/common/Switch';
import { Segmented } from '../components/common/Segmented';

afterEach(cleanup);

describe('Switch', () => {
  it('es un switch con nombre y aria-checked; un clic avisa', () => {
    const onToggle = vi.fn();
    const { rerender } = render(<Switch label="Sonidos" on={false} onToggle={onToggle} />);
    const sw = screen.getByRole('switch', { name: 'Sonidos' });
    expect(sw).toHaveAttribute('aria-checked', 'false');
    fireEvent.click(sw);
    expect(onToggle).toHaveBeenCalledTimes(1);
    rerender(<Switch label="Sonidos" on onToggle={onToggle} />);
    expect(screen.getByRole('switch', { name: 'Sonidos' })).toHaveAttribute('aria-checked', 'true');
  });

  it('el estado lleva una marca de texto además del color', () => {
    const { container, rerender } = render(<Switch label="x" on={false} onToggle={() => {}} />);
    expect(container.querySelector('[aria-hidden="true"]')?.textContent).toBe('–');
    rerender(<Switch label="x" on onToggle={() => {}} />);
    expect(container.querySelector('[aria-hidden="true"]')?.textContent).toBe('✓');
  });
});

describe('Segmented', () => {
  function Demo({ onChange }: { onChange: (v: string) => void }) {
    return (
      <>
        <span id="lbl">Tema</span>
        <Segmented labelledBy="lbl" value="b" onChange={onChange} options={[{ value: 'a', label: 'A' }, { value: 'b', label: 'B', ariaLabel: 'Bé' }]} />
      </>
    );
  }

  it('grupo con nombre; la elegida aria-pressed; el nombre accesible puede diferir del texto', () => {
    render(<Demo onChange={() => {}} />);
    expect(screen.getByRole('group', { name: 'Tema' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'A' })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByRole('button', { name: 'Bé' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('pulsar una opción da su valor', () => {
    const onChange = vi.fn();
    render(<Demo onChange={onChange} />);
    fireEvent.click(screen.getByRole('button', { name: 'A' }));
    expect(onChange).toHaveBeenCalledWith('a');
  });
});
