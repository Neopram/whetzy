/**
 * 53.13 b (ADR-87 #9): Pagination. La ventana de páginas es una función pura y
 * se prueba sola (los bordes son donde se rompe: primera, última, una sola
 * página, una página fuera de rango). Después, lo que ve y hace el componente:
 * la actual lleva `aria-current`, Anterior y Siguiente se apagan en los
 * extremos y con una sola página no se pinta nada.
 */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import i18n from '../i18n';
import { GAP, Pagination, pageWindow } from '../components/common/Pagination';

beforeEach(async () => { await i18n.changeLanguage('es'); });
afterEach(cleanup);

describe('53.13 b: pageWindow', () => {
  it('con pocas páginas salen todas, sin huecos', () => {
    expect(pageWindow(1, 1)).toEqual([1]);
    expect(pageWindow(2, 5)).toEqual([1, 2, 3, 4, 5]);
  });

  it('la primera y la última siempre están, con un hueco donde se saltan páginas', () => {
    expect(pageWindow(1, 12)).toEqual([1, 2, GAP, 12]);
    expect(pageWindow(6, 12)).toEqual([1, GAP, 5, 6, 7, GAP, 12]);
    expect(pageWindow(12, 12)).toEqual([1, GAP, 11, 12]);
  });

  it('no pone hueco entre números contiguos', () => {
    expect(pageWindow(3, 12)).toEqual([1, 2, 3, 4, GAP, 12]);
  });

  it('un hueco que escondería una sola página enseña esa página', () => {
    expect(pageWindow(4, 6)).toEqual([1, 2, 3, 4, 5, 6]);
    expect(pageWindow(5, 8)).toEqual([1, GAP, 4, 5, 6, 7, 8]);
    // Con dos páginas escondidas sí hay hueco.
    expect(pageWindow(6, 12)).toEqual([1, GAP, 5, 6, 7, GAP, 12]);
  });

  it('una página fuera de rango o decimal se ajusta, no rompe', () => {
    expect(pageWindow(99, 5)).toEqual(pageWindow(5, 5));
    expect(pageWindow(-3, 5)).toEqual(pageWindow(1, 5));
    expect(pageWindow(2.9, 5)).toEqual(pageWindow(2, 5));
    expect(pageWindow(1, 0)).toEqual([1]);
  });

  it('`siblings` ensancha la ventana', () => {
    expect(pageWindow(6, 12, 2)).toEqual([1, GAP, 4, 5, 6, 7, 8, GAP, 12]);
  });

  it('un valor que no es un número finito no cuela páginas «NaN» ni «Infinity»', () => {
    expect(pageWindow(5, NaN)).toEqual([1]);
    expect(pageWindow(5, Infinity)).toEqual([1]);
    expect(pageWindow(NaN, 5)).toEqual(pageWindow(1, 5));
    expect(pageWindow(Infinity, 5)).toEqual(pageWindow(1, 5));
    expect(pageWindow(5, 10, NaN)).toEqual(pageWindow(5, 10, 1));
  });

  it('`siblings` decimal o negativo se queda en un entero y la página actual no desaparece', () => {
    expect(pageWindow(5, 10, 1.5)).toEqual(pageWindow(5, 10, 1));
    expect(pageWindow(5, 10, -2)).toEqual([1, GAP, 5, GAP, 10]);
    for (const w of [pageWindow(5, 10, 1.5), pageWindow(5, 10, -2), pageWindow(5, 10, 0)]) {
      expect(w.every((p) => p === GAP || Number.isInteger(p))).toBe(true);
      expect(w).toContain(5);
    }
  });

  it('un `siblings` enorme o infinito termina y enseña todas las páginas', () => {
    const todas = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
    expect(pageWindow(5, 10, Infinity)).toEqual(pageWindow(5, 10, 1));
    expect(pageWindow(5, 10, 1e9)).toEqual(todas);
  });
});

describe('53.13 b: Pagination', () => {
  it('con una sola página, o ninguna, no se pinta', () => {
    const a = render(<Pagination page={1} pages={1} onPage={() => undefined} />);
    expect(a.container).toBeEmptyDOMElement();
    a.unmount();
    const b = render(<Pagination page={1} pages={0} onPage={() => undefined} />);
    expect(b.container).toBeEmptyDOMElement();
  });

  it('es una navegación con nombre y la página actual lo dice con aria-current', () => {
    render(<Pagination page={3} pages={8} onPage={() => undefined} />);
    expect(screen.getByRole('navigation', { name: 'Paginación' })).toBeInTheDocument();
    const current = screen.getByRole('button', { name: 'Ir a la página 3' });
    expect(current).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('button', { name: 'Ir a la página 4' })).not.toHaveAttribute('aria-current');
  });

  it('pulsar un número o Siguiente / Anterior pide esa página', () => {
    const onPage = vi.fn();
    render(<Pagination page={3} pages={8} onPage={onPage} />);
    fireEvent.click(screen.getByRole('button', { name: 'Ir a la página 4' }));
    expect(onPage).toHaveBeenLastCalledWith(4);
    fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }));
    expect(onPage).toHaveBeenLastCalledWith(4);
    fireEvent.click(screen.getByRole('button', { name: 'Anterior' }));
    expect(onPage).toHaveBeenLastCalledWith(2);
  });

  it('Anterior se apaga en la primera y Siguiente en la última', () => {
    const first = render(<Pagination page={1} pages={4} onPage={() => undefined} />);
    expect(screen.getByRole('button', { name: 'Anterior' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Siguiente' })).toBeEnabled();
    first.unmount();
    render(<Pagination page={4} pages={4} onPage={() => undefined} />);
    expect(screen.getByRole('button', { name: 'Siguiente' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Anterior' })).toBeEnabled();
  });

  it('los huecos son decoración: no son botones ni los lee el lector de pantalla', () => {
    const { container } = render(<Pagination page={6} pages={12} onPage={() => undefined} />);
    const gaps = container.querySelectorAll('li[aria-hidden="true"]');
    expect(gaps).toHaveLength(2);
    gaps.forEach((g) => expect(g.querySelector('button')).toBeNull());
  });

  it('la página actual es la de marca y las demás no: no depende solo de aria-current', () => {
    render(<Pagination page={3} pages={8} onPage={() => undefined} />);
    expect(screen.getByRole('button', { name: 'Ir a la página 3' }).className).toMatch(/primary/);
    expect(screen.getByRole('button', { name: 'Ir a la página 4' }).className).not.toMatch(/primary/);
    expect(screen.getByRole('button', { name: 'Ir a la página 4' }).className).toMatch(/ghost/);
  });

  it('una página fuera de rango se recorta al renderizar: la última, no un botón inexistente', () => {
    const onPage = vi.fn();
    render(<Pagination page={99} pages={5} onPage={onPage} />);
    expect(screen.getByRole('button', { name: 'Ir a la página 5' })).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('button', { name: 'Siguiente' })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Anterior' }));
    expect(onPage).toHaveBeenCalledWith(4);
  });

  it('una página que no es un número no manda NaN a quien escucha ni pinta «NaN»', () => {
    const onPage = vi.fn();
    const { container } = render(<Pagination page={NaN} pages={4} onPage={onPage} />);
    expect(container.textContent).not.toMatch(/NaN|Infinity/);
    expect(screen.getByRole('button', { name: 'Ir a la página 1' })).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('button', { name: 'Anterior' })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }));
    expect(onPage).toHaveBeenCalledWith(2);
  });

  it('un total que no es un número (pages = ceil(total / 0)) no pinta nada ni revienta', () => {
    for (const pages of [NaN, Infinity, -Infinity]) {
      const { container, unmount } = render(<Pagination page={1} pages={pages} onPage={() => undefined} />);
      expect(container).toBeEmptyDOMElement();
      unmount();
    }
  });

  it('la lista lleva role="list" explícito: con `list-style: none`, Safari con VoiceOver deja de anunciarla', () => {
    // `getByRole('list')` no sirve aquí: jsdom da a un <ul> su rol implícito aunque el atributo falte.
    const { container } = render(<Pagination page={2} pages={5} onPage={() => undefined} />);
    expect(container.querySelector('ul')).toHaveAttribute('role', 'list');
  });

  it('habla en inglés cuando el idioma es inglés', async () => {
    await i18n.changeLanguage('en');
    render(<Pagination page={2} pages={5} onPage={() => undefined} />);
    expect(screen.getByRole('navigation', { name: 'Pagination' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Go to page 2' })).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('button', { name: 'Next' })).toBeInTheDocument();
  });
});
