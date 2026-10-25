import { useTranslation } from 'react-i18next';
import type { EvidenceBand } from '../../lib/evidenceBand';
import styles from './BandBar.module.css';

const ORDER: EvidenceBand[] = ['strong', 'developing', 'insufficient'];

interface BandBarProps {
  strong: number;
  developing: number;
  insufficient: number;
  /** Debajo de la barra, cada banda con su recuento en texto. */
  legend?: boolean;
  className?: string;
}

/** 47.1 (ADR-60, ADR-72): cuántas skills hay en cada banda. Cada tramo crece en
 *  proporción a su recuento (`flex-grow`), así que no hay ningún porcentaje que
 *  leer ni que dibujar; el lector de pantalla oye los tres recuentos. */
export function BandBar({ strong, developing, insufficient, legend = false, className = '' }: BandBarProps) {
  const { t } = useTranslation();
  const counts: Record<EvidenceBand, number> = { strong, developing, insufficient };
  const label = ORDER.map((b) => `${t(`bands.${b}`)} ${counts[b]}`).join(' · ');

  return (
    <div className={`${styles.wrap} ${className}`}>
      <div className={styles.bar} role="img" aria-label={label}>
        {ORDER.filter((b) => counts[b] > 0).map((b) => (
          <span key={b} className={styles.seg} data-band={b} style={{ flexGrow: counts[b] }} />
        ))}
      </div>
      {legend && (
        <ul className={styles.legend}>
          {ORDER.map((b) => (
            <li key={b} className={styles.item}>
              <span className={styles.swatch} data-band={b} aria-hidden="true" />
              <span>{t(`bands.${b}`)}</span>
              <span className={styles.count}>{counts[b]}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
