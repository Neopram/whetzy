import { useTranslation } from 'react-i18next';
import type { EvidenceBand } from '../../lib/evidenceBand';
import { GameIcon } from '../common/AppIcon';
import styles from './SkillNode.module.css';

interface SkillNodeProps {
  name: string;
  band: EvidenceBand;
  /** El repaso espaciado dice que toca hoy. */
  due?: boolean;
  /** Es el nodo abierto en el detalle. */
  pressed?: boolean;
  /** 47.4: sin ninguna respuesta todavía; la etiqueta no habla de evidencia. */
  fresh?: boolean;
  onClick: () => void;
}

/** 47.1 (ADR-72): una skill en el camino de Rutas. La banda va en palabras en
 *  la etiqueta (ADR-60) y en `data-band` para el color; el nombre se ve debajo. */
export function SkillNode({ name, band, due = false, pressed = false, fresh = false, onClick }: SkillNodeProps) {
  const { t } = useTranslation();
  const state = fresh ? t('producto:path.new') : t(`bands.${band}`);
  const label = [name, state, due ? t('producto:path.due') : null].filter(Boolean).join(' · ');
  return (
    <div className={styles.wrap}>
      <button
        type="button"
        className={styles.node}
        data-band={band}
        data-state={fresh ? 'new' : undefined}
        data-due={due ? 'true' : undefined}
        data-fx={due ? 'pulse' : undefined}
        aria-pressed={pressed}
        aria-label={label}
        onClick={onClick}
      >
        <GameIcon name={band === 'strong' ? 'estrella' : 'libro'} size={28} />
      </button>
      <span className={styles.label} aria-hidden="true">{name}</span>
    </div>
  );
}
