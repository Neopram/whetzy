/** La pregunta de la demo del hero (49.3, ADR-80 §E): una pregunta real del
 *  catálogo, copiada aquí para que la landing no cargue el banco entero.
 *  `test/certCatalog.datos.test.ts` la compara con
 *  `content/questions/track08_aws_cloud_practitioner/mod0801_cloud_concepts.json`.
 *  Se eligió por estar limpia en los dos idiomas (sin tildes perdidas ni
 *  distractores rellenados) y por tener la fuente oficial de AWS. */

export interface DemoQuestion {
  id: string;
  /** Dominio de CLF-C02 al que suma la marca (`CLF_C02_DOMAINS`). */
  domainId: string;
  question: { es: string; en: string };
  options: { es: string[]; en: string[] };
  correctIndex: number;
  explanation: { es: string; en: string };
  sourceTitle: string;
  sourceUrl: string;
}

export const DEMO_QUESTION: DemoQuestion = {
  id: 'q080102004',
  domainId: 'mod0801',
  question: {
    es: '¿Qué pilar del Well-Architected Framework se ocupa de que un sistema se recupere de fallos y siga cumpliendo su función?',
    en: 'Which Well-Architected pillar deals with a system recovering from failures and continuing to perform its function?',
  },
  options: {
    es: ['Excelencia operativa', 'Seguridad', 'Fiabilidad', 'Eficiencia del rendimiento'],
    en: ['Operational excellence', 'Security', 'Reliability', 'Performance efficiency'],
  },
  correctIndex: 2,
  explanation: {
    es: 'Es el pilar de fiabilidad. La excelencia operativa trata de ejecutar y monitorizar sistemas para aportar valor de negocio y mejorar procesos; la eficiencia del rendimiento, de usar los recursos de cómputo de forma eficiente al cambiar la demanda.',
    en: 'That is the reliability pillar. Operational excellence is about running and monitoring systems to deliver business value and improve processes; performance efficiency is about using computing resources efficiently as demand changes.',
  },
  sourceTitle: 'AWS Well-Architected Framework - The pillars of the framework',
  sourceUrl: 'https://docs.aws.amazon.com/wellarchitected/latest/framework/the-pillars-of-the-framework.html',
};
