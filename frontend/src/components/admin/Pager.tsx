import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import styles from './UsersPanel.module.css';

/**
 * Anterior · «Página X de Y» · Siguiente de las listas del panel del dueño
 * (Registro, Usuarios, Referidos: 44.3). Con una sola página no se pinta.
 */
export function Pager({ page, total, pageSize, onPage }: {
  page: number;
  total: number;
  pageSize: number;
  onPage: (page: number) => void;
}) {
  const { t } = useTranslation();
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  return (
    <div className={styles.actions}>
      <Button type="button" variant="ghost" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>{t('admin.pager.prev')}</Button>
      <span className={styles.muted}>{t('admin.pager.page', { page, pages })}</span>
      <Button type="button" variant="ghost" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>{t('admin.pager.next')}</Button>
    </div>
  );
}
