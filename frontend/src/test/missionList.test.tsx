/**
 * 47.3 (ADR-72): las misiones de Hoy salen a su propio componente con el icono
 * propio (`diana`) y su avance en cifras. Conserva los `data-testid` de 46.12
 * (`missions-count`, `mission-check`) de los que cuelgan los e2e.
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { MissionList } from '../components/home/MissionList';
import type { UserMissionRead } from '../services/api';

const mission = (id: string, progress: number, target: number, completed = false): UserMissionRead => ({
  mission: { id, type: 'answer', name_es: `Misión ${id}`, name_en: `Mission ${id}`, target_value: target, xp_reward: 20 },
  progress, completed, date: '2026-10-25',
});

beforeEach(async () => { await i18n.changeLanguage('es'); });
afterEach(cleanup);

describe('MissionList', () => {
  it('recuento n/m, avance por misión y XP o «Hecho»', () => {
    render(<MissionList missions={[mission('a', 3, 5), mission('b', 5, 5, true)]} lang="es" justDone={[]} />);
    expect(screen.getByTestId('missions-count')).toHaveTextContent('1/2');
    expect(screen.getByText('Misión a')).toBeInTheDocument();
    expect(screen.getByTestId('mission-progress-a')).toHaveTextContent('3/5');
    expect(screen.getByText('+20 XP')).toBeInTheDocument();
    expect(screen.getByText(i18n.t('home.done'))).toBeInTheDocument();
  });

  it('cada misión lleva el icono propio, decorativo', () => {
    const { container } = render(<MissionList missions={[mission('a', 1, 5)]} lang="es" justDone={[]} />);
    const img = container.querySelector('img[src="/iconos/gamificacion/diana.webp"]');
    expect(img).not.toBeNull();
    expect(img).toHaveAttribute('alt', '');
  });

  it('la que se completó desde la última visita dibuja su check', () => {
    render(<MissionList missions={[mission('a', 5, 5, true)]} lang="es" justDone={['a']} />);
    expect(screen.getByTestId('mission-check')).toBeInTheDocument();
  });

  it('nunca pasa del objetivo aunque el backend cuente de más', () => {
    render(<MissionList missions={[mission('a', 9, 5, true)]} lang="es" justDone={[]} />);
    expect(screen.getByTestId('mission-progress-a')).toHaveTextContent('5/5');
  });
});
