/**
 * ADR-84 (dueño, 2026-10-29): Privacidad, Términos y Reembolso dicen quién
 * presta Whetzy. El RGPD (art. 13.1.a) pide «la identidad y los datos de
 * contacto del responsable», y /privacy no nombraba a nadie; Paddle revisa que
 * el vendedor de los Términos sea el de la cuenta. El nombre sale de una sola
 * constante y solo en ese bloque: el resto sigue diciendo «el equipo de Whetzy».
 */
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render } from '@testing-library/react';
import i18n from '../i18n';
import { LEGAL_OPERATOR_NAME } from '../lib/legalOperator';
import { LegalScreen } from '../pages/LegalScreen';

afterEach(async () => {
  cleanup();
  await i18n.changeLanguage('es');
});

const CASOS = [
  { doc: 'privacy', mail: 'privacy@whetzy.com', es: /Responsable del tratamiento/, en: /Data controller/ },
  { doc: 'terms', mail: 'support@whetzy.com', es: /contratas/, en: /contract with/ },
  { doc: 'refund', mail: 'support@whetzy.com', es: /contratas/, en: /contract with/ },
] as const;

describe('Responsable y vendedor (ADR-84)', () => {
  it('el nombre es el de la cuenta de Paddle', () => {
    expect(LEGAL_OPERATOR_NAME).toBe('Federico Galindez Tarricone');
  });

  for (const c of CASOS) {
    it.each(['es', 'en'] as const)(`${c.doc} (%s): nombre, papel y contacto en un solo bloque`, async (lang) => {
      await i18n.changeLanguage(lang);
      const { container } = render(<LegalScreen doc={c.doc} />);
      const bloque = container.querySelector('[data-testid="legal-operator"]');
      expect(bloque, 'falta el bloque').not.toBeNull();
      const texto = bloque?.textContent ?? '';
      expect(texto).toContain(LEGAL_OPERATOR_NAME);
      expect(texto).toMatch(lang === 'es' ? c.es : c.en);
      expect(bloque?.querySelector(`a[href="mailto:${c.mail}"]`)).not.toBeNull();
      // El nombre, una sola vez en la página: no se repite fuera del bloque.
      expect(container.textContent?.split(LEGAL_OPERATOR_NAME).length).toBe(2);
    });
  }
});
