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
 *  la etiqueta (ADR-60) y en `data-band` para el color.
 *
 *  53.5 (ADR-86, lámina 1 «Camino»): es una fila, no un nodo del zigzag. El
 *  círculo con el icono a la izquierda (sobre la línea del camino), el nombre y
 *  su estado en palabras, y la flecha. La etiqueta accesible no cambia. */
export function SkillNode({ name, band, due = false, pressed = false, fresh = false, onClick }: SkillNodeProps) {
  const { t } = useTranslation();
  const state = fresh ? t('producto:path.new') : t(`bands.${band}`);
  const label = [name, state, due ? t('producto:path.due') : null].filter(Boolean).join(' · ');
  return (
    <button
      type="button"
      className={styles.node}
      data-testid="path-node"
      data-band={band}
      data-state={fresh ? 'new' : undefined}
      data-due={due ? 'true' : undefined}
      data-fx={due ? 'pulse' : undefined}
      aria-pressed={pressed}
      aria-label={label}
      onClick={onClick}
    >
      <span className={styles.dot} aria-hidden="true">
        <GameIcon name={band === 'strong' ? 'estrella' : 'libro'} size={22} />
      </span>
      <span className={styles.text} aria-hidden="true">
        <span className={styles.label}>{name}</span>
        <span className={styles.state}>{due ? `${state} · ${t('producto:path.due')}` : state}</span>
      </span>
      <span className={styles.chev} aria-hidden="true">›</span>
    </button>
  );
}
