import { useId } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import { WorkspaceBody } from '../admin/AdminTabs';
import type { Tab } from '../admin/AdminTabs';
import type { AdminRange, AdminSegment } from '../../services/api';
import { WindowIdContext, useDesk } from './deskContext';
import type { Win } from './deskState';
import { workspaceOf } from './registry';
import styles from './CommandCenter.module.css';

/**
 * Una ventana del escritorio. Sigue montada aunque esté minimizada o detrás de
 * otra (solo se oculta): así conserva sus filtros, su pestaña y lo que ya había
 * cargado al volver a ella. Es una región de la página, no un popup.
 */
export function DeskWindow({ win, visible, dirty, guard }: {
  win: Win;
  visible: boolean;
  dirty: boolean;
  guard: <T>(p: Promise<T>) => Promise<T>;
}) {
  const { t } = useTranslation();
  const { dispatch, requestClose } = useDesk();
  const titleId = useId();
  const ws = workspaceOf(win.id)!;
  const name = t(`command.ws.${win.id}.title`);
  const maximized = win.mode === 'maximized';

  return (
    <section className={styles.window} hidden={!visible} data-mode={win.mode} aria-labelledby={titleId}>
      <header className={styles.winHead}>
        <h2 id={titleId} className={styles.winTitle}>{name}</h2>
        {dirty && <span className={styles.dirty} role="img" aria-label={t('command.window.dirty')} title={t('command.window.dirty')}>●</span>}
        <div className={styles.winActions}>
          <Button
            type="button" variant="ghost" size="sm" iconOnly
            aria-label={t('command.window.minimize', { name })}
            onClick={() => dispatch({ type: 'minimize', id: win.id })}
          >–</Button>
          <Button
            type="button" variant="ghost" size="sm" iconOnly
            aria-label={t(maximized ? 'command.window.restore' : 'command.window.maximize', { name })}
            aria-pressed={maximized}
            onClick={() => dispatch({ type: 'toggleMaximize', id: win.id })}
          >{maximized ? '❐' : '□'}</Button>
          <Button
            type="button" variant="ghost" size="sm" iconOnly
            aria-label={t('command.window.close', { name })}
            onClick={() => requestClose(win.id)}
          >✕</Button>
        </div>
      </header>
      <div className={styles.winBody}>
        <WindowIdContext.Provider value={win.id}>
          <WorkspaceBody
            tabs={ws.tabs}
            tab={win.tab}
            label={name}
            range={win.range}
            segment={win.segment}
            guard={guard}
            userToOpen={win.userToOpen}
            onTab={(tab: Tab) => dispatch({ type: 'setTab', id: win.id, tab })}
            onRange={(range: AdminRange) => dispatch({ type: 'setRange', id: win.id, range })}
            onSegment={(segment: AdminSegment) => dispatch({ type: 'setSegment', id: win.id, segment })}
            onOpenUser={(userId: string) => dispatch({ type: 'open', id: 'users', tab: 'users', userToOpen: userId })}
          />
        </WindowIdContext.Provider>
      </div>
    </section>
  );
}
