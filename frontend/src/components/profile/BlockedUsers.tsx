import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { moderation, type BlockedUser } from '../../services/api';
import { Button } from '../common/Button';
import styles from './BlockedUsers.module.css';

/**
 * Usuarios bloqueados (Yo → Ajustes), App Store 1.2. La hoja de reportar o
 * bloquear promete que se deshace desde el perfil: aquí.
 */
export function BlockedUsers() {
  const { t } = useTranslation('producto');
  const [users, setUsers] = useState<BlockedUser[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    moderation.blocked().then(setUsers).catch(() => setFailed(true));
  }, []);

  async function unblock(id: string) {
    await moderation.unblock(id);
    setUsers((list) => (list ?? []).filter((u) => u.user_id !== id));
  }

  return (
    <section className={styles.section} aria-labelledby="blocked-users-title">
      <h3 id="blocked-users-title" className={styles.title}>{t('moderation.blockedList.title')}</h3>
      {failed ? (
        <p className={styles.muted} role="alert">{t('moderation.blockedList.error')}</p>
      ) : users === null ? null : users.length === 0 ? (
        <p className={styles.muted}>{t('moderation.blockedList.empty')}</p>
      ) : (
        <ul className={styles.list}>
          {users.map((u) => (
            <li key={u.user_id} className={styles.item}>
              <span className={styles.name}>{u.display_name}</span>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                aria-label={t('moderation.blockedList.unblockLabel', { name: u.display_name })}
                onClick={() => { void unblock(u.user_id); }}
              >
                {t('moderation.blockedList.unblock')}
              </Button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
