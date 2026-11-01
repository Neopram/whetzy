import { useTranslation } from 'react-i18next';
import { IconV2 } from '../common/AppIcon';
import { WORKSPACES, type WorkspaceId } from './registry';
import styles from './CommandCenter.module.css';

/**
 * El lanzador: una tarjeta por módulo registrado. Lo que todavía no existe
 * sale como «en construcción» y no se puede abrir: una tarjeta que lleva a una
 * pantalla vacía sería una función simulada (spec §9).
 */
export function Launcher({ open, onOpen }: { open: ReadonlySet<WorkspaceId>; onOpen: (id: WorkspaceId) => void }) {
  const { t } = useTranslation();
  return (
    <section className={styles.launcher} aria-labelledby="cc-launcher-title">
      <div className={styles.launcherHead}>
        <h2 id="cc-launcher-title" className={styles.h2}>{t('command.launcher.title')}</h2>
        <p className={styles.lead}>{t('command.launcher.lead')}</p>
      </div>
      <ul className={styles.grid}>
        {WORKSPACES.map((ws) => {
          const planned = ws.status === 'planned';
          const title = t(`command.ws.${ws.id}.title`);
          return (
            <li key={ws.id}>
              <button
                type="button"
                className={styles.card}
                data-cc-card={ws.id}
                disabled={planned}
                aria-describedby={`cc-ws-${ws.id}-desc`}
                onClick={() => onOpen(ws.id)}
              >
                <span className={styles.cardTop}>
                  <IconV2 name={ws.icon} size={48} className={styles.cardIcon} />
                  {planned ? (
                    <span className={styles.status} data-state="planned">{t('command.launcher.planned')}</span>
                  ) : open.has(ws.id) ? (
                    <span className={styles.status} data-state="open">{t('command.launcher.open')}</span>
                  ) : null}
                </span>
                <span className={styles.cardTitle}>{title}</span>
                <span id={`cc-ws-${ws.id}-desc`} className={styles.cardDesc}>{t(`command.ws.${ws.id}.desc`)}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
