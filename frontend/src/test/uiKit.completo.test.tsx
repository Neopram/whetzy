/**
 * 34.3 (criterio en docs/archive/LEDGER_HISTORY.md): `/_ui` enseña cada
 * componente base en sus variantes. La lista del criterio tiene 14 piezas; el
 * 2026-10-24 faltaban TopBar y BottomNav. Esta guarda falla si `/_ui` deja de
 * pintar alguna.
 */
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import i18n from '../i18n';
import UiKitScreen from '../pages/UiKitScreen';

const BASE = [
  'Button', 'Card', 'Badge', 'Modal', 'Sheet', 'Toast', 'ProgressBar', 'Skeleton',
  'EmptyState', 'LoadingState', 'ErrorState', 'TopBar', 'BottomNav', 'TabsNav',
  // 47.1 (ADR-72): las piezas del lenguaje «estilo Duo».
  'BandBar', 'SkillNode',
  // 52.2a (ADR-82): las superficies de la dirección 52.0.
  'Surface', 'FocusCard', 'SectionHeader', 'QuestionCard',
  // 52.2b: icono de campo, dato y avatar.
  'IconTile', 'StatTile', 'Avatar',
  // 52.2c: anillo de cuentas y podio.
  'RingGauge', 'Podium',
  // 53.2 (ADR-86 #6): el arte neón que no es icono.
  'TrackCover', 'DecorPiece',
  // 53.13 b (ADR-87 #9): los componentes globales nuevos.
  'StatusChip', 'Pagination', 'AvatarGroup', 'Select', 'IconInput', 'BarChart', 'DonutChart', 'LineChart',
];

afterEach(cleanup);

describe('/_ui enseña los 35 componentes base', () => {
  it('cada uno aparece en el JSX de la página', () => {
    const src = readFileSync(join(__dirname, '../pages/UiKitScreen.tsx'), 'utf8');
    for (const name of BASE) expect(src, name).toMatch(new RegExp(`<${name}\\b`));
  });

  it('la barra superior y la inferior se pintan de verdad', async () => {
    await i18n.changeLanguage('es');
    render(<UiKitScreen />);
    expect(screen.getByRole('navigation', { name: i18n.t('nav.main') })).toBeInTheDocument();
    expect(screen.getByTestId('uikit-topbar').querySelector('header, [class*="bar"]')).not.toBeNull();
  });
});
