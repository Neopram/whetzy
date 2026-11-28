import { useTranslation } from 'react-i18next';
import { bandForDomain, MIN_EVIDENCE_ANSWERS } from '../../lib/evidenceBand';
import type { DomainReadiness } from '../../services/api';
import styles from './ExamMap.module.css';

/**
 * El mapa del examen (ADR-80, decisión B): un tramo por dominio oficial. El
 * ancho es su peso en el examen (dato del proveedor, permitido por ADR-60); el
 * relleno sube con las respuestas de práctica hasta las siete de la banda; el color es la
 * banda. Es un resumen que se mira, no un control: la lista de dominios de
 * debajo es lo que se toca (un tramo del 12 % no llega a 44 px a 360 px de
 * ancho). El lector de pantalla oye cada dominio con su peso y su estado.
 */
export function ExamMap({
  domains,
  lang,
  selectedId,
  legend = true,
  className = '',
}: {
  domains: DomainReadiness[];
  lang: 'es' | 'en';
  selectedId?: string | null;
  legend?: boolean;
  className?: string;
}) {
  const { t } = useTranslation();
  const name = (d: DomainReadiness) => (lang === 'en' ? d.name_en : d.name_es);
  const label = domains
    .map((d) => `${name(d)} ${t('readiness.weightOf', { n: d.weight_pct })} · ${t(`bands.${bandForDomain(d)}`)}`)
    .join(' · ');
  return (
    <div className={`${styles.wrap} ${className}`}>
      <div className={styles.map} role="img" aria-label={label} data-testid="exam-map">
        {domains.map((d) => {
          const practiceAnswers = d.practice_answers ?? 0;
          return (
            <span
              key={d.domain_id}
              className={styles.seg}
              style={{ flexGrow: d.weight_pct }}
              data-band={bandForDomain(d)}
              data-empty={practiceAnswers === 0 ? '' : undefined}
              data-selected={selectedId === d.domain_id ? '' : undefined}
            >
              <span className={styles.fill} style={{ height: `${(Math.min(practiceAnswers, MIN_EVIDENCE_ANSWERS) / MIN_EVIDENCE_ANSWERS) * 100}%` }} />
              <span className={styles.weight}><b>{d.weight_pct}%</b></span>
            </span>
          );
        })}
      </div>
      {legend && (
        <p className={styles.legend}>
          <span><i className={styles.swatch} data-band="strong" aria-hidden="true" />{t('bands.strong')}</span>
          <span><i className={styles.swatch} data-band="developing" aria-hidden="true" />{t('bands.developing')}</span>
          <span><i className={styles.swatch} data-band="insufficient" aria-hidden="true" />{t('bands.insufficient')}</span>
          <span className={styles.note}>{t('readiness.mapLegend')}</span>
        </p>
      )}
    </div>
  );
}
