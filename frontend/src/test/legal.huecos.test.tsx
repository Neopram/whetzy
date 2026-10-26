/**
 * Huecos legales del 2026-10-26 (ADR-76). Lo que se publica en /terms y /privacy
 * (las claves `legal.*`, ADR-55) tiene que decir:
 *  - qué ley rige (la griega, donde opera el titular) y no remitir a la
 *    plataforma ODR de la UE, cerrada el 20-07-2025 (Reglamento 2024/3228);
 *  - las normas de la comunidad y qué pasa con un reporte (App Store 1.2: «your
 *    terms of service, or your community standards»), ahora que hay reportes;
 *  - que Whetzy no está afiliada a los titulares de las marcas que nombra;
 *  - los dos tratamientos que la privacidad callaba: los hitos de analítica con
 *    el id del alumno y los reportes entre alumnos.
 * Se mira la pantalla, no el JSON: una clave que nadie pinta no protege a nadie.
 */
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { LegalScreen } from '../pages/LegalScreen';
import LandingScreen from '../pages/LandingScreen';

afterEach(async () => {
  cleanup();
  vi.restoreAllMocks();
  await i18n.changeLanguage('es');
});

describe.each([
  ['es', /ley griega/, /tribunales de Grecia/],
  ['en', /Greek law/, /courts of Greece/],
] as const)('Términos (%s)', (lang, law, courts) => {
  it('dicen la ley y los tribunales, y no remiten a la plataforma ODR', async () => {
    await i18n.changeLanguage(lang);
    const { container } = render(<LegalScreen doc="terms" />);
    expect(screen.getByText(law)).toBeTruthy();
    expect(screen.getByText(courts)).toBeTruthy();
    expect(container.textContent).not.toMatch(/ODR/);
  });

  it('recogen las normas de la comunidad y qué se hace con un reporte', async () => {
    await i18n.changeLanguage(lang);
    render(<LegalScreen doc="terms" />);
    for (const k of ['termsL4', 'termsL5', 'termsL6', 'termsP7moderation']) {
      expect(screen.getByText(i18n.t(`legal.${k}`))).toBeTruthy();
    }
  });

  it('dicen que Whetzy no está afiliada a los titulares de las marcas', async () => {
    await i18n.changeLanguage(lang);
    render(<LegalScreen doc="terms" />);
    expect(screen.getByText(i18n.t('legal.termsP8marks'))).toBeTruthy();
  });
});

describe.each(['es', 'en'] as const)('Privacidad (%s)', (lang) => {
  it('cuenta los hitos de analítica y los reportes, para qué y cuánto se guardan', async () => {
    await i18n.changeLanguage(lang);
    render(<LegalScreen doc="privacy" />);
    for (const k of ['privacyL15', 'privacyL16', 'privacyL17', 'privacyL18', 'privacyRetentionMilestones']) {
      expect(screen.getByText(i18n.t(`legal.${k}`))).toBeTruthy();
    }
  });
});

describe.each(['es', 'en'] as const)('Landing (%s)', (lang) => {
  it('el pie lleva el aviso de marcas', async () => {
    await i18n.changeLanguage(lang);
    render(<LandingScreen />);
    expect(screen.getByText(i18n.t('landing.footerMarks'))).toBeTruthy();
  });
});
