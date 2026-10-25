/** 47.9 (verificador §7, ronda 12): con `signed`, un cero salía «+0». */
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { BarList } from '../components/admin/AdminWidgets';

afterEach(cleanup);

describe('BarList con signo', () => {
  it('entra con +, sale con −, y el cero va sin signo', () => {
    render(<BarList label="motivos" signed items={[
      { key: 'a', label: 'Entra', value: 900 }, { key: 'b', label: 'Sale', value: -300 }, { key: 'c', label: 'Nada', value: 0 },
    ]} />);
    const list = screen.getByRole('list', { name: 'motivos' });
    expect(list).toHaveTextContent(/Entra\s*\+900/);
    expect(list).toHaveTextContent(/Sale\s*−300/);
    expect(list).toHaveTextContent(/Nada\s*0(?!\d)/);
    expect(list).not.toHaveTextContent(/[+−]0(?!\d)/);
  });
});
