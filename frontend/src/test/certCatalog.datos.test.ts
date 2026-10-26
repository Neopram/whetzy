/**
 * 49.3 (ADR-80 §E): la landing nombra certificaciones, su formato, los pesos de
 * CLF-C02 y una pregunta real. Son afirmaciones públicas: salen de constantes
 * pequeñas (la landing no carga los 226 KB de `tracks.json`) y esta guarda las
 * compara con el contenido. Si alguien cambia un peso, un nombre o la pregunta
 * en `content/`, aquí sale en rojo en vez de quedar desfasado en la portada.
 */
import { describe, expect, it } from 'vitest';
import tracksJson from '../../../content/curriculum/tracks.json';
import mod0801 from '../../../content/questions/track08_aws_cloud_practitioner/mod0801_cloud_concepts.json';
import { CLF_C02_DOMAINS, CLF_C02_GUIDE_URL, LANDING_CERTS, certShortName } from '../lib/certCatalog';
import { DEMO_QUESTION } from '../lib/landingDemo';
import { RETIRED_CERTIFICATIONS } from '../lib/retiredCertifications';

interface Cert {
  provider: string;
  code: string;
  exam_question_count?: number;
  exam_duration_minutes?: number;
  exam_guide_url?: string;
}
interface TrackDef {
  id: string;
  name_es: string;
  name_en: string;
  certification?: Cert;
  modules: { id: string; name_es: string; name_en: string; exam_weight_pct?: number }[];
}
const tracks = (tracksJson as unknown as { tracks: TrackDef[] }).tracks;
const certTracks = tracks.filter((t) => t.certification);

describe('certificaciones de la landing = tracks.json sin las retiradas', () => {
  it('están todas las vigentes y ninguna retirada', () => {
    const expected = certTracks.filter((t) => !RETIRED_CERTIFICATIONS[t.id]).map((t) => t.id).sort();
    expect(LANDING_CERTS.map((c) => c.trackId).sort()).toEqual(expected);
    expect(LANDING_CERTS.map((c) => c.code)).not.toContain('MLA-C01');
  });

  it.each(LANDING_CERTS.map((c) => [c.code, c] as const))('%s: proveedor, código, nombre y formato son los del contenido', (_code, c) => {
    const t = certTracks.find((x) => x.id === c.trackId)!;
    const cert = t.certification!;
    expect(c.provider).toBe(cert.provider);
    expect(c.code).toBe(cert.code);
    expect(c.name_es).toBe(certShortName(t.name_es));
    expect(c.name_en).toBe(certShortName(t.name_en));
    // Solo lo que tiene fuente: sin `exam_question_count` no se publica número de preguntas
    // (AZ-900 y DP-900 traen un rango 40–60 que su propia fuente dice «not published»).
    expect(c.questions).toBe(cert.exam_question_count ?? null);
    expect(c.minutes).toBe(cert.exam_duration_minutes ?? null);
    expect(c.guideUrl).toBe(cert.exam_guide_url ?? null);
  });

  it('el nombre corto quita el paréntesis final y nada más', () => {
    expect(certShortName('Microsoft Azure AI Fundamentals (AI-901; sustituye a AI-900, retirado el 30-06-2026)')).toBe('Microsoft Azure AI Fundamentals');
    expect(certShortName('PCEP – Python Entry-Level Programmer')).toBe('PCEP – Python Entry-Level Programmer');
  });
});

describe('dominios de CLF-C02 = módulos de track08 con su exam_weight_pct', () => {
  const track08 = tracks.find((t) => t.id === 'track08')!;

  it('mismos módulos, nombres y pesos, en el mismo orden', () => {
    expect(CLF_C02_DOMAINS).toEqual(track08.modules.map((m) => ({
      domain_id: m.id, name_es: m.name_es, name_en: m.name_en, weight_pct: m.exam_weight_pct,
    })));
  });

  it('los pesos suman 100 y la guía es la oficial del contenido', () => {
    expect(CLF_C02_DOMAINS.reduce((a, d) => a + d.weight_pct, 0)).toBe(100);
    expect(CLF_C02_GUIDE_URL).toBe(track08.certification!.exam_guide_url);
  });
});

describe('la pregunta de la demo es real y está igual que en el catálogo', () => {
  const q = (mod0801 as unknown as { questions: Record<string, unknown>[] }).questions.find((x) => x.id === DEMO_QUESTION.id)!;

  it('existe en el dominio 1 de CLF-C02', () => {
    expect(q).toBeDefined();
    expect(DEMO_QUESTION.domainId).toBe(CLF_C02_DOMAINS[0].domain_id);
  });

  it('enunciado, opciones, correcta, explicación y fuente coinciden', () => {
    expect(DEMO_QUESTION.question).toEqual({ es: q.question_es, en: q.question_en });
    expect(DEMO_QUESTION.options).toEqual({ es: q.options_es, en: q.options_en });
    expect(DEMO_QUESTION.correctIndex).toBe(q.correct_index);
    expect(DEMO_QUESTION.explanation).toEqual({ es: q.explanation_es, en: q.explanation_en });
    expect(`${DEMO_QUESTION.sourceTitle} (${DEMO_QUESTION.sourceUrl})`).toBe(q.source);
  });
});
