/** Certificaciones y pesos de CLF-C02 para la landing (49.3, ADR-80 §E).
 *
 *  Afirmaciones públicas, en el molde de `lib/catalog.ts`: la landing no carga
 *  `content/curriculum/tracks.json` (226 KB), así que el dato vive aquí y
 *  `test/certCatalog.datos.test.ts` lo compara con el contenido. Si cambia un
 *  peso, un nombre o el formato en `content/`, esa guarda falla: no lo
 *  corrijas aquí a mano sin mirar por qué.
 *
 *  Formato: solo lo que tiene fuente. `questions` es `exam_question_count`;
 *  AZ-900 y DP-900 traen un rango 40–60 que su propio `format_source` dice que
 *  no está publicado, y AI-901 no trae ni duración. MLA-C01 no está: retirada
 *  en inglés el 28-09-2026 (`lib/retiredCertifications.ts`). */

export interface LandingCert {
  trackId: string;
  provider: string;
  code: string;
  name_es: string;
  name_en: string;
  questions: number | null;
  minutes: number | null;
  guideUrl: string | null;
}

/** El nombre del track sin el paréntesis final, que repite el código o trae notas internas. */
export function certShortName(name: string): string {
  return name.replace(/\s*\([^()]*\)\s*$/, '');
}

export const LANDING_CERTS: LandingCert[] = [
  {
    trackId: 'track08', provider: 'AWS', code: 'CLF-C02',
    name_es: 'AWS Certified Cloud Practitioner', name_en: 'AWS Certified Cloud Practitioner',
    questions: 65, minutes: 90,
    guideUrl: 'https://d1.awsstatic.com/training-and-certification/docs-cloud-practitioner/AWS-Certified-Cloud-Practitioner_Exam-Guide.pdf',
  },
  {
    trackId: 'track10', provider: 'AWS', code: 'SAA-C03',
    name_es: 'AWS Solutions Architect Associate', name_en: 'AWS Solutions Architect Associate',
    questions: 65, minutes: 130,
    guideUrl: 'https://d1.awsstatic.com/training-and-certification/docs-sa-assoc/AWS-Certified-Solutions-Architect-Associate_Exam-Guide_C03.pdf',
  },
  {
    trackId: 'track11', provider: 'AWS', code: 'AIF-C01',
    name_es: 'AWS AI Practitioner', name_en: 'AWS AI Practitioner',
    questions: 65, minutes: 90,
    guideUrl: 'https://d1.awsstatic.com/training-and-certification/docs-ai-practitioner/AWS-Certified-AI-Practitioner_Exam-Guide.pdf',
  },
  {
    trackId: 'track44', provider: 'Microsoft', code: 'AZ-900',
    name_es: 'Microsoft Azure Fundamentals', name_en: 'Microsoft Azure Fundamentals',
    questions: null, minutes: 45, guideUrl: null,
  },
  {
    trackId: 'track45', provider: 'Microsoft', code: 'AI-901',
    name_es: 'Microsoft Azure AI Fundamentals', name_en: 'Microsoft Azure AI Fundamentals',
    questions: null, minutes: null,
    guideUrl: 'https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-901',
  },
  {
    trackId: 'track46', provider: 'Microsoft', code: 'DP-900',
    name_es: 'Microsoft Azure Data Fundamentals', name_en: 'Microsoft Azure Data Fundamentals',
    questions: null, minutes: 45, guideUrl: null,
  },
  {
    trackId: 'track42', provider: 'CompTIA', code: 'SY0-701',
    name_es: 'CompTIA Security+', name_en: 'CompTIA Security+',
    questions: 90, minutes: 90, guideUrl: 'https://www.comptia.org/certifications/security',
  },
  {
    trackId: 'track40', provider: 'ISC2', code: 'CC',
    name_es: 'ISC2 CC — Certified in Cybersecurity', name_en: 'ISC2 CC — Certified in Cybersecurity',
    questions: 100, minutes: 120, guideUrl: 'https://www.isc2.org/certifications/cc/cc-certification-exam-outline',
  },
  {
    trackId: 'track09', provider: 'Python Institute', code: 'PCEP-30-02',
    name_es: 'PCEP – Python Entry-Level Programmer', name_en: 'PCEP – Python Entry-Level Programmer',
    questions: 30, minutes: 40, guideUrl: 'https://pythoninstitute.org/pcep-exam-syllabus',
  },
  {
    trackId: 'track41', provider: 'Python Institute', code: 'PCAP-31-03',
    name_es: 'PCAP — Python Certified Associate Programmer', name_en: 'PCAP — Python Certified Associate Programmer',
    questions: 40, minutes: 65, guideUrl: 'https://pythoninstitute.org/pcap-exam-syllabus',
  },
];

/** Los cuatro dominios de CLF-C02: los módulos de track08 con su `exam_weight_pct`
 *  (24/30/34/12, como la guía oficial v1.0: «Domain 1: Cloud Concepts (24% of scored content)»…). */
export const CLF_C02_DOMAINS: { domain_id: string; name_es: string; name_en: string; weight_pct: number }[] = [
  { domain_id: 'mod0801', name_es: 'Conceptos de la nube', name_en: 'Cloud Concepts', weight_pct: 24 },
  { domain_id: 'mod0802', name_es: 'Seguridad y cumplimiento', name_en: 'Security and Compliance', weight_pct: 30 },
  { domain_id: 'mod0803', name_es: 'Tecnología y servicios de la nube', name_en: 'Cloud Technology and Services', weight_pct: 34 },
  { domain_id: 'mod0804', name_es: 'Facturación, precios y soporte', name_en: 'Billing, Pricing, and Support', weight_pct: 12 },
];

export const CLF_C02_GUIDE_URL = LANDING_CERTS[0].guideUrl!;
