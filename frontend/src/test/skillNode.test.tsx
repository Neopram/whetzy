/**
 * 47.1 (ADR-72): el nodo de una skill en el camino de Rutas. Dice su banda en
 * palabras (ADR-60), avisa si toca repasar, y es un botón que se puede pulsar
 * con teclado y que marca cuál está abierto (`aria-pressed`).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { SkillNode } from '../components/tracks/SkillNode';

afterEach(cleanup);
beforeEach(async () => { await i18n.changeLanguage('es'); });

describe('SkillNode', () => {
  it('nombre y banda en la etiqueta; data-band para los estilos', () => {
    render(<SkillNode name="Servicios de red" band="insufficient" onClick={() => {}} />);
    const node = screen.getByRole('button', { name: 'Servicios de red · Evidencia insuficiente' });
    expect(node).toHaveAttribute('data-band', 'insufficient');
    expect(node).toHaveAttribute('aria-pressed', 'false');
    expect(node).not.toHaveAttribute('data-due');
  });

  it('si toca repasar lo dice y lo marca', () => {
    render(<SkillNode name="IAM" band="developing" due pressed onClick={() => {}} />);
    const node = screen.getByRole('button', { name: 'IAM · En desarrollo · Toca repasar' });
    expect(node).toHaveAttribute('data-due', 'true');
    expect(node).toHaveAttribute('aria-pressed', 'true');
  });

  it('el nombre también se ve debajo, y pulsar avisa', () => {
    const onClick = vi.fn();
    render(<SkillNode name="Servicios de cómputo" band="strong" onClick={onClick} />);
    expect(screen.getByText('Servicios de cómputo')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button'));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('sin respuestas todavía dice «Sin empezar», no una banda', () => {
    render(<SkillNode name="VPC" band="insufficient" fresh onClick={() => {}} />);
    const node = screen.getByRole('button', { name: 'VPC · Sin empezar' });
    expect(node).toHaveAttribute('data-state', 'new');
  });

  it('en inglés', async () => {
    await i18n.changeLanguage('en');
    render(<SkillNode name="IAM" band="strong" due onClick={() => {}} />);
    expect(screen.getByRole('button', { name: 'IAM · Strong · Due for review' })).toBeInTheDocument();
  });
});
