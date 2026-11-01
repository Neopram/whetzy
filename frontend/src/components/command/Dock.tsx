import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import { IconV2 } from '../common/AppIcon';
import { useDesk } from './deskContext';
import type { DeskState } from './deskState';
import { workspaceOf } from './registry';
import styles from './CommandCenter.module.css';

/** La barra de ventanas abiertas: volver al lanzador y cambiar de ventana. */
export function Dock({ state }: { state: DeskState }) {
  const { t } = useTranslation();
  const { dispatch } = useDesk();
  return (
    <nav className={styles.dock} aria-label={t('command.dock.label')}>
      <Button
        type="button"
        size="sm"
        variant={state.active === null ? 'primary' : 'secondary'}
        aria-current={state.active === null ? 'page' : undefined}
        data-cc-home=""
        onClick={() => dispatch({ type: 'home' })}
      >
        {t('command.dock.home')}
      </Button>
      <ul className={styles.dockList}>
        {state.windows.map((w) => {
          const ws = workspaceOf(w.id)!;
          const name = t(`command.ws.${w.id}.title`);
          return (
            <li key={w.id}>
              <button
                type="button"
                className={styles.item}
                data-cc-dock={w.id}
                aria-current={state.active === w.id ? 'page' : undefined}
                data-minimized={w.mode === 'minimized'}
                onClick={() => dispatch({ type: 'focus', id: w.id })}
              >
                <IconV2 name={ws.icon} size={20} />
                <span>{name}</span>
                {state.dirty[w.id] && <span className={styles.dirty} role="img" aria-label={t('command.window.dirty')}>●</span>}
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
