/**
 * 53.13 b (ADR-87 #9): AvatarGroup. Cada Avatar es decorativo, así que el grupo
 * es una imagen con nombre: los nombres que se ven y, si hay más, cuántos
 * faltan (con su plural en los dos idiomas). El «+N» es decoración porque ese
 * dato ya está en el nombre.
 */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import i18n from '../i18n';
import { AvatarGroup } from '../components/common/AvatarGroup';

beforeEach(async () => { await i18n.changeLanguage('es'); });
afterEach(cleanup);

const GENTE = ['Ana', 'Bo', 'Cy', 'Di', 'Ed', 'Flor'].map((name) => ({ name }));

describe('53.13 b: AvatarGroup', () => {
  it('sin miembros no pinta nada', () => {
    const { container } = render(<AvatarGroup members={[]} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('el máximo por defecto es 4: con 6 personas salen 4 avatares y «+2»', () => {
    const { container } = render(<AvatarGroup members={GENTE} />);
    expect(container.querySelectorAll('[data-kind]')).toHaveLength(4);
    expect(container.textContent).toContain('+2');
  });

  it('un miembro con emoji pinta su emoji y uno sin él, sus iniciales', () => {
    const { container } = render(<AvatarGroup members={[{ name: 'Ana García', emoji: '🦊' }, { name: 'Bo Díaz' }]} />);
    const [a, b] = Array.from(container.querySelectorAll('[data-kind]'));
    expect(a).toHaveAttribute('data-kind', 'emoji');
    expect(a.textContent).toBe('🦊');
    expect(b).toHaveAttribute('data-kind', 'initials');
    expect(b.textContent).toBe('BD');
  });

  it('un máximo que no es un número (NaN) vuelve al de siempre y no deja el grupo sin avatares', () => {
    const { container } = render(<AvatarGroup members={GENTE} max={NaN} />);
    expect(container.querySelectorAll('[data-kind]')).toHaveLength(4);
    expect(screen.getByRole('img').getAttribute('aria-label')).toMatch(/^Ana, Bo, Cy, Di /);
  });

  it('sin pasar el máximo, el nombre accesible son los nombres y no hay «+N»', () => {
    const { container } = render(<AvatarGroup members={GENTE.slice(0, 3)} />);
    expect(screen.getByRole('img', { name: 'Ana, Bo, Cy' })).toBeInTheDocument();
    expect(container.textContent).not.toContain('+');
  });

  it('al pasar el máximo pinta solo esos avatares y un «+N» con lo que falta', () => {
    const { container } = render(<AvatarGroup members={GENTE} max={3} />);
    expect(container.querySelectorAll('[data-kind]')).toHaveLength(3);
    expect(container.textContent).toContain('+3');
    expect(screen.getByRole('img', { name: 'Ana, Bo, Cy y 3 personas más' })).toBeInTheDocument();
  });

  it('el plural: una persona más, no «1 personas más»', () => {
    render(<AvatarGroup members={GENTE.slice(0, 4)} max={3} />);
    expect(screen.getByRole('img', { name: 'Ana, Bo, Cy y 1 persona más' })).toBeInTheDocument();
  });

  it('en inglés dice «and N more people»', async () => {
    await i18n.changeLanguage('en');
    render(<AvatarGroup members={GENTE} max={2} />);
    expect(screen.getByRole('img', { name: 'Ana, Bo and 4 more people' })).toBeInTheDocument();
  });

  it('un máximo menor que uno se queda en uno, no rompe', () => {
    const { container } = render(<AvatarGroup members={GENTE} max={0} />);
    expect(container.querySelectorAll('[data-kind]')).toHaveLength(1);
  });

  it('el «+N» es decoración (aria-hidden) y los avatares no se anuncian solos', () => {
    const { container } = render(<AvatarGroup members={GENTE} max={2} />);
    expect(container.querySelector('[aria-hidden="true"]:not([data-kind])')?.textContent).toBe('+4');
    container.querySelectorAll('[data-kind]').forEach((a) => expect(a).toHaveAttribute('aria-hidden', 'true'));
  });
});
