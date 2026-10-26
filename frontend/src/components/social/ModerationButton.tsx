import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import styles from './ReportUserSheet.module.css';

/** «⋯» para reportar o bloquear a otro alumno (App Store 1.2): 44 × 44, con el nombre en la etiqueta. */
export function ModerationButton({ name, onClick, className = '' }: { name: string; onClick: () => void; className?: string }) {
  const { t } = useTranslation('producto');
  return (
    <Button
      type="button"
      variant="ghost"
      iconOnly
      className={`${styles.moderate} ${className}`}
      aria-label={t('moderation.menuFor', { name })}
      onClick={onClick}
    >
      <span aria-hidden="true">⋯</span>
    </Button>
  );
}
