/**
 * 52.2a (ADR-82, patrón A): QuestionCard, una pregunta por pantalla con
 * baldosas. Fija las decisiones del prototipo: la barra tiene un segmento por
 * paso y el que aparece entra bajo el dial de efectos; las baldosas son un
 * grupo de radios; las teclas 1–9 eligen y ← o Retroceso vuelven, pero no
 * mientras se escribe en un campo; sin `onBack` las flechas no hacen nada.
 */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { QuestionCard, type QuestionOption } from '../components/common/QuestionCard';

afterEach(cleanup);

const OPTS: QuestionOption[] = [
  { value: 'learn', label: 'Aprender' },
  { value: 'certify', label: 'Certificarme' },
  { value: 'both', label: 'Las dos cosas', sub: 'Añade un paso' },
];

function card(extra: Partial<Parameters<typeof QuestionCard>[0]> = {}) {
  const onSelect = vi.fn();
  const onBack = vi.fn();
  const utils = render(
    <QuestionCard index={1} total={4} counter="Paso 2 de 4" title="¿Qué quieres conseguir?"
      options={OPTS} onSelect={onSelect} onBack={onBack} {...extra} />,
  );
  return { ...utils, onSelect, onBack };
}

describe('52.2a: QuestionCard', () => {
  it('un segmento por paso: hechos, el actual y los que faltan', () => {
    const { container } = card();
    expect(Array.from(container.querySelectorAll('[data-s]')).map((s) => s.getAttribute('data-s')))
      .toEqual(['done', 'now', 'next', 'next']);
  });

  it('el segmento que aparece entra animado y bajo el dial de efectos', () => {
    const { container } = card({ total: 5, grownAt: 2 });
    const nuevos = container.querySelectorAll('[data-new]');
    expect(nuevos).toHaveLength(1);
    expect(nuevos[0].getAttribute('data-fx')).toBe('grow');
    expect(Array.from(container.querySelectorAll('[data-s]')).indexOf(nuevos[0])).toBe(2);
  });

  it('las baldosas son un grupo de radios con el título como nombre', () => {
    card({ value: 'certify' });
    const grupo = screen.getByRole('radiogroup', { name: '¿Qué quieres conseguir?' });
    expect(grupo).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: /Certificarme/ })).toHaveAttribute('aria-checked', 'true');
    expect(screen.getByRole('radio', { name: /Aprender/ })).toHaveAttribute('aria-checked', 'false');
  });

  it('pulsar una baldosa la elige', () => {
    const { onSelect } = card();
    fireEvent.click(screen.getByRole('radio', { name: /Las dos cosas/ }));
    expect(onSelect).toHaveBeenCalledWith('both');
  });

  it('las teclas 1–N eligen; una de más no hace nada ni se la queda', () => {
    const { onSelect } = card();
    fireEvent.keyDown(window, { key: '3' });
    expect(onSelect).toHaveBeenLastCalledWith('both');
    fireEvent.keyDown(window, { key: '1' });
    expect(onSelect).toHaveBeenLastCalledWith('learn');
    // `fireEvent` devuelve false si alguien llamó a preventDefault.
    expect(fireEvent.keyDown(window, { key: '4' })).toBe(true);
    expect(onSelect).toHaveBeenCalledTimes(2);
  });

  it('← y Retroceso vuelven; sin onBack no hacen nada', () => {
    const { onBack, unmount } = card();
    fireEvent.keyDown(window, { key: 'ArrowLeft' });
    fireEvent.keyDown(window, { key: 'Backspace' });
    expect(onBack).toHaveBeenCalledTimes(2);
    unmount();
    const { onSelect } = card({ onBack: undefined });
    // Sin vuelta atrás, ← y Retroceso siguen siendo del navegador.
    expect(fireEvent.keyDown(window, { key: 'ArrowLeft' })).toBe(true);
    expect(fireEvent.keyDown(window, { key: 'Backspace' })).toBe(true);
    expect(onSelect).not.toHaveBeenCalled();
  });

  it('mientras se escribe en un campo, las teclas son del campo', () => {
    const { onSelect, onBack } = card();
    const input = document.createElement('input');
    document.body.appendChild(input);
    fireEvent.keyDown(input, { key: '2' });
    fireEvent.keyDown(input, { key: 'Backspace' });
    expect(onSelect).not.toHaveBeenCalled();
    expect(onBack).not.toHaveBeenCalled();
    input.remove();
  });

  it('con Ctrl o Cmd las teclas no eligen (atajos del navegador)', () => {
    const { onSelect } = card();
    fireEvent.keyDown(window, { key: '1', ctrlKey: true });
    fireEvent.keyDown(window, { key: '1', metaKey: true });
    expect(onSelect).not.toHaveBeenCalled();
  });

  it('al desmontarse deja de escuchar el teclado', () => {
    const { onSelect, unmount } = card();
    unmount();
    fireEvent.keyDown(window, { key: '1' });
    expect(onSelect).not.toHaveBeenCalled();
  });
});
