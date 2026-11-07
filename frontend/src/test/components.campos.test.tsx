/**
 * 53.13 b (ADR-87 #9): Select e IconInput. Lo que se vigila es lo que un campo
 * no puede perder: la etiqueta está asociada (se llega al campo por su nombre),
 * un error marca el campo `aria-invalid`, se anuncia y queda ligado con
 * `aria-describedby`, y el icono es decoración. El tamaño de letra (≥ 16 px en
 * el móvil) lo vigila `campos16.css.test`, que lee el CSS de estos dos.
 */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { IconInput } from '../components/common/IconInput';
import { Select } from '../components/common/Select';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

afterEach(cleanup);

const OPCIONES = [
  { value: 'recent', label: 'Más recientes' },
  { value: 'name', label: 'Nombre' },
  { value: 'old', label: 'Antiguos', disabled: true },
];

describe('53.13 b: Select', () => {
  it('se llega por su etiqueta y enseña la opción elegida', () => {
    render(<Select label="Ordenar por" value="name" onChange={() => undefined} options={OPCIONES} />);
    expect(screen.getByLabelText('Ordenar por')).toHaveValue('name');
    expect(screen.getAllByRole('option')).toHaveLength(3);
  });

  it('al cambiar avisa con el valor, no con el evento', () => {
    const onChange = vi.fn();
    render(<Select label="Ordenar por" value="recent" onChange={onChange} options={OPCIONES} />);
    fireEvent.change(screen.getByLabelText('Ordenar por'), { target: { value: 'name' } });
    expect(onChange).toHaveBeenCalledWith('name');
  });

  it('una opción desactivada sigue en la lista, desactivada', () => {
    render(<Select label="Ordenar por" value="recent" onChange={() => undefined} options={OPCIONES} />);
    expect(screen.getByRole('option', { name: 'Antiguos' })).toBeDisabled();
  });

  it('con error: aria-invalid, mensaje anunciado y ligado al campo', () => {
    render(<Select label="Ordenar por" value="" onChange={() => undefined} options={OPCIONES} error="Elige una opción" />);
    const campo = screen.getByLabelText('Ordenar por');
    expect(campo).toHaveAttribute('aria-invalid', 'true');
    const alerta = screen.getByRole('alert');
    expect(alerta).toHaveTextContent('Elige una opción');
    expect(campo.getAttribute('aria-describedby')).toBe(alerta.id);
  });

  it('con ayuda y sin error no hay alerta ni aria-invalid, pero la ayuda queda ligada', () => {
    render(<Select label="Ordenar por" value="recent" onChange={() => undefined} options={OPCIONES} hint="Cambia el orden" />);
    const campo = screen.getByLabelText('Ordenar por');
    expect(campo).not.toHaveAttribute('aria-invalid');
    expect(screen.queryByRole('alert')).toBeNull();
    expect(document.getElementById(campo.getAttribute('aria-describedby') as string)).toHaveTextContent('Cambia el orden');
  });

  it('un error manda sobre la ayuda cuando hay los dos', () => {
    render(<Select label="X" value="" onChange={() => undefined} options={OPCIONES} hint="Ayuda" error="Error" />);
    expect(screen.getByRole('alert')).toHaveTextContent('Error');
    expect(screen.queryByText('Ayuda')).toBeNull();
  });

  it('un error vacío (el patrón de los formularios cuando no hay error) no tapa la ayuda', () => {
    render(<Select label="X" value="recent" onChange={() => undefined} options={OPCIONES} hint="Ayuda" error="" />);
    expect(screen.getByText('Ayuda')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).toBeNull();
    expect(screen.getByLabelText('X')).not.toHaveAttribute('aria-invalid');
  });

  it('un aria-describedby del llamador se conserva y se le suma el mensaje, no lo pisa', () => {
    render(<Select label="X" value="recent" onChange={() => undefined} options={OPCIONES} hint="Ayuda" aria-describedby="nota-externa" />);
    const ids = (screen.getByLabelText('X').getAttribute('aria-describedby') ?? '').split(' ');
    expect(ids).toContain('nota-externa');
    expect(ids).toHaveLength(2);
    expect(document.getElementById(ids.find((i) => i !== 'nota-externa') as string)).toHaveTextContent('Ayuda');
  });

  it('dos selectores a la vez no comparten id', () => {
    render(
      <>
        <Select label="Uno" value="recent" onChange={() => undefined} options={OPCIONES} />
        <Select label="Dos" value="recent" onChange={() => undefined} options={OPCIONES} />
      </>,
    );
    expect(screen.getByLabelText('Uno').id).not.toBe(screen.getByLabelText('Dos').id);
  });
});

describe('53.13 b: foco de los campos en alto contraste', () => {
  // El foco de estos campos es un halo (box-shadow) y el alto contraste de Windows quita las sombras:
  // sin un contorno de respaldo, quien lo usa no ve dónde está. `foco.visible.test` se conforma con
  // cualquier señal, así que esto lo fija aparte.
  const css = readFileSync(join(__dirname, '../components/common/Field.module.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');

  it('hay un bloque forced-colors con un contorno para el foco del campo', () => {
    const bloque = css.match(/@media\s*\(forced-colors:\s*active\)\s*\{([\s\S]*?\})\s*\}/)?.[1] ?? '';
    expect(bloque).toMatch(/\.control:focus-visible/);
    expect(bloque).toMatch(/outline:\s*\d+px\s+solid\s+\w+/);
  });
});

describe('53.13 b: IconInput', () => {
  const icono = <svg data-testid="lupa" />;

  it('se llega por su etiqueta y deja escribir', () => {
    render(<IconInput label="Buscar" icon={icono} placeholder="Busca una ruta" />);
    const campo = screen.getByLabelText('Buscar');
    fireEvent.change(campo, { target: { value: 'aws' } });
    expect(campo).toHaveValue('aws');
    expect(campo).toHaveAttribute('placeholder', 'Busca una ruta');
  });

  it('el icono es decoración: su contenedor va aria-hidden', () => {
    render(<IconInput label="Buscar" icon={icono} />);
    expect(screen.getByTestId('lupa').parentElement).toHaveAttribute('aria-hidden', 'true');
  });

  it('con error: aria-invalid y mensaje anunciado ligado al campo', () => {
    render(<IconInput label="Buscar" icon={icono} error="Mínimo tres letras" defaultValue="ab" />);
    const campo = screen.getByLabelText('Buscar');
    expect(campo).toHaveAttribute('aria-invalid', 'true');
    expect(campo.getAttribute('aria-describedby')).toBe(screen.getByRole('alert').id);
  });

  it('reenvía el resto de atributos al input (tipo, desactivado, id propio)', () => {
    render(<IconInput label="Correo" icon={icono} type="email" disabled id="mi-correo" />);
    const campo = screen.getByLabelText('Correo');
    expect(campo).toHaveAttribute('type', 'email');
    expect(campo).toBeDisabled();
    expect(campo.id).toBe('mi-correo');
  });

  it('reenvía la ref al input', () => {
    const ref = { current: null as HTMLInputElement | null };
    render(<IconInput label="Buscar" icon={icono} ref={ref} />);
    expect(ref.current).toBeInstanceOf(HTMLInputElement);
  });

  it('un error vacío no tapa la ayuda y un aria-describedby del llamador no se pierde', () => {
    render(<IconInput label="Buscar" icon={icono} hint="Mínimo tres letras" error="" aria-describedby="nota-externa" />);
    const campo = screen.getByLabelText('Buscar');
    expect(screen.getByText('Mínimo tres letras')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).toBeNull();
    expect(campo).not.toHaveAttribute('aria-invalid');
    expect((campo.getAttribute('aria-describedby') ?? '').split(' ')).toContain('nota-externa');
  });
});
