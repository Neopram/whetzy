/**
 * Dueño, 2026-10-28: la privacidad dice la verdad sobre los correos. Solo el
 * marketing (boletín, reactivación, caducidad de créditos) lleva baja, de un
 * clic (backend `email._unsubscribe_headers`); el de servicio no. Y las
 * respuestas llegan a support@whetzy.com (`EMAIL_REPLY_TO`), no a noreply@.
 * Antes decía «Todos los correos incluyen mecanismo de cancelación».
 */
import { describe, expect, it } from 'vitest';
import es from '../i18n/es/common.json';
import en from '../i18n/en/common.json';

describe.each([
  ['es', es.legal.privacyCanSpam, /todos los correos/i, /un clic/i, /servicio/i],
  ['en', en.legal.privacyCanSpam, /all emails/i, /one click/i, /service/i],
] as const)('legal.privacyCanSpam (%s)', (_lang, texto, todos, unClic, servicio) => {
  it('no promete baja en todos los correos: la de un clic es del marketing', () => {
    expect(texto).not.toMatch(todos);
    expect(texto).toMatch(unClic);
    expect(texto).toMatch(servicio);
  });

  it('dice adónde llegan las respuestas, y no es noreply@', () => {
    expect(texto).toContain('support@whetzy.com');
    expect(texto).not.toContain('noreply@');
  });
});
