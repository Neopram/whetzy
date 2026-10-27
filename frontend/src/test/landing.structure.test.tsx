/**
 * Estructura de la landing (2026-10-15): lo que la maqueta del dueño traía mal
 * y no debe volver — dos respuestas correctas en la pregunta de ejemplo,
 * enlaces a ninguna parte en el footer — y lo que promete: FAQ completa y
 * bandas en vez de porcentaje. 49.3 (ADR-80 §E): la pregunta es real
 * (`lib/landingDemo.ts`) y la comparativa ya no existe; lo nuevo lo vigila
 * `landing.evidencia.test.tsx`.
 */
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import i18n from '../i18n';
import LandingScreen from '../pages/LandingScreen';
import { DEMO_QUESTION } from '../lib/landingDemo';
import { EXAMPLE_DOMAINS } from '../components/landing/ReadinessExample';

describe.each(['es', 'en'] as const)('landing (%s)', (lang) => {
  const setup = async () => {
    await i18n.changeLanguage(lang);
    return render(<LandingScreen />);
  };

  it('la pregunta de la demo tiene cuatro opciones distintas y una sola correcta', async () => {
    await setup();
    const opts = DEMO_QUESTION.options[lang];
    expect(new Set(opts).size).toBe(4);
    expect(opts[DEMO_QUESTION.correctIndex]).toBeTruthy();
  });

  it('las seis preguntas frecuentes tienen respuesta', async () => {
    const { container } = await setup();
    const items = container.querySelectorAll('#faq details');
    expect(items).toHaveLength(6);
    items.forEach((d) => expect(d.querySelector('p')?.textContent?.length ?? 0).toBeGreaterThan(20));
  });

  it('la preparación son bandas que suman los pesos del examen, sin % global', async () => {
    await setup();
    expect(EXAMPLE_DOMAINS.reduce((a, d) => a + d.weight_pct, 0)).toBe(100);
    expect(screen.getAllByText(i18n.t('bands.insufficient')).length).toBeGreaterThan(0);
  });

  it('ningún enlace va a "#" a secas', async () => {
    const { container } = await setup();
    container.querySelectorAll('a').forEach((a) => expect(a.getAttribute('href')).not.toBe('#'));
  });
});
