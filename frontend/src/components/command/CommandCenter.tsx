import { useCallback, useEffect, useMemo, useReducer, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import { Modal } from '../common/Modal';
import { Chip } from '../admin/AdminWidgets';
import { AdminForbiddenContext, isForbidden, isTwoFactorRequired } from '../admin/forbidden';
import { useApi } from '../../hooks/useApi';
import { adminData } from '../../services/api';
import { CommandPalette } from './CommandPalette';
import { DeskWindow } from './DeskWindow';
import { Dock } from './Dock';
import { Launcher } from './Launcher';
import { DeskContext, type DeskApi } from './deskContext';
import {
  DESK_STORAGE_KEY,
  deskReducer,
  formatDeepLink,
  initialDesk,
  serializeDesk,
} from './deskState';
import { describeEnv, shortcutLabel } from './env';
import type { WorkspaceId } from './registry';
import styles from './CommandCenter.module.css';

const ADMIN_PATH = '/admin';

function readStored(): string | null {
  try {
    return window.sessionStorage.getItem(DESK_STORAGE_KEY);
  } catch {
    return null; // modo privado o almacenamiento bloqueado: el escritorio arranca vacío
  }
}

function onAdminUrl(): boolean {
  return window.location.pathname.replace(/\/$/, '') === ADMIN_PATH;
}

/**
 * Whetzy Command Center: la única entrada administrativa. Un escritorio con un
 * lanzador de módulos, ventanas internas que conservan su estado, un dock, una
 * paleta Ctrl/⌘ K y enlaces profundos (`/admin?w=users&t=log`). Los permisos no
 * se deciden aquí: cada endpoint exige dueño y 2FA en el backend; esto solo
 * explica el 401/403 (`isForbidden`) y el `2fa_required` cuando llegan.
 */
export function CommandCenter() {
  const { t } = useTranslation();
  const [state, dispatch] = useReducer(deskReducer, undefined, () =>
    initialDesk(onAdminUrl() ? window.location.search : '', readStored()),
  );
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [closing, setClosing] = useState<WorkspaceId | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [needsTwoFactor, setNeedsTwoFactor] = useState(false);

  // Un 401/403 no es un fallo de red: el panel es solo del dueño (#202), y
  // «Reintentar» no lo arregla (axe por ruta, 34.8, 2026-10-24). El `2fa_required`
  // tampoco: lo da todo `/admin/*` y se explica una vez, arriba, no en cada panel.
  const onError = useCallback((e: unknown) => {
    if (isForbidden(e)) setForbidden(true);
    else if (isTwoFactorRequired(e)) setNeedsTwoFactor(true);
  }, []);
  const guard = useCallback(<T,>(p: Promise<T>) => p.catch((e: unknown) => {
    onError(e);
    throw e;
  }), [onError]);

  const requestClose = useCallback((id: WorkspaceId) => {
    setClosing((current) => current ?? id);
  }, []);
  // `requestClose` decide con el estado de ese instante: se resuelve en el efecto de abajo.
  useEffect(() => {
    if (!closing) return;
    if (state.dirty[closing]) return; // espera la confirmación del diálogo
    dispatch({ type: 'close', id: closing });
    setClosing(null);
  }, [closing, state.dirty]);

  const api = useMemo<DeskApi>(
    () => ({ dispatch, requestClose, openPalette: () => setPaletteOpen(true) }),
    [requestClose],
  );

  // Ctrl/⌘ K en cualquier punto del escritorio.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setPaletteOpen((open) => !open);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  // Recordar qué hay abierto (sin datos de personas) y reflejar la ventana activa en la URL.
  useEffect(() => {
    try {
      window.sessionStorage.setItem(DESK_STORAGE_KEY, serializeDesk(state));
    } catch {
      /* sin almacenamiento: no se recuerda */
    }
    if (onAdminUrl()) {
      const next = `${ADMIN_PATH}${formatDeepLink(state)}`;
      if (window.location.pathname + window.location.search !== next) {
        window.history.replaceState(window.history.state, '', next);
      }
    }
  }, [state]);

  // Cerrar la pestaña del navegador con cambios sin guardar.
  const anyDirty = Object.keys(state.dirty).length > 0;
  useEffect(() => {
    if (!anyDirty) return;
    const warn = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = ''; };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [anyDirty]);

  const health = useApi(() => guard(adminData.health()), []);

  if (forbidden) {
    return (
      <div className={styles.forbidden}>
        <h1 className={styles.title}>{t('admin.title')}</h1>
        <p className={styles.lead}>{t('admin.errors.forbidden')}</p>
        <a href="/" className={styles.back}>{t('admin.errors.backHome')}</a>
      </div>
    );
  }

  const env = describeEnv(window.location.hostname);
  const activeWin = state.windows.find((w) => w.id === state.active);
  const healthy = health.data && (health.data.status === 'healthy' || health.data.status === 'ok');
  const closingName = closing ? t(`command.ws.${closing}.title`) : '';

  return (
    <AdminForbiddenContext.Provider value={onError}>
      <DeskContext.Provider value={api}>
        <div className={styles.shell} data-maximized={activeWin?.mode === 'maximized'}>
          <header className={styles.top}>
            <div className={styles.brand}>
              <h1 className={styles.title}>{t('command.title')}</h1>
              <span className={styles.env} data-env={env}>{t('command.env.label', { env: t(`command.env.${env}`) })}</span>
            </div>
            <div className={styles.topActions}>
              <span className={styles.health} aria-label={t('command.health.label')}>
                {health.data ? (
                  <Chip tone={healthy ? 'good' : 'bad'}>{t(healthy ? 'command.health.ok' : 'command.health.bad')}</Chip>
                ) : health.loading ? null : (
                  <Chip>{t('command.health.unknown')}</Chip>
                )}
              </span>
              <Button
                type="button" variant="secondary" size="sm"
                aria-keyshortcuts="Control+K Meta+K"
                onClick={() => setPaletteOpen(true)}
              >
                {t('command.search')} <kbd className={styles.kbd}>{shortcutLabel(typeof navigator === 'undefined' ? '' : navigator.platform)}</kbd>
              </Button>
              <a href="/" className={styles.back}>{t('command.backToApp')}</a>
            </div>
          </header>

          {needsTwoFactor && <p role="alert" className={styles.banner}>{t('admin.users.errors.twoFactor')}</p>}

          <main className={styles.stage}>
            {state.active === null && (
              <Launcher
                open={new Set(state.windows.map((w) => w.id))}
                onOpen={(id) => dispatch({ type: 'open', id })}
              />
            )}
            {state.windows.map((w) => (
              <DeskWindow key={w.id} win={w} visible={w.id === state.active} dirty={Boolean(state.dirty[w.id])} guard={guard} />
            ))}
          </main>

          <Dock state={state} />
        </div>

        <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />

        <Modal
          open={closing !== null && Boolean(state.dirty[closing])}
          onClose={() => setClosing(null)}
          title={t('command.confirm.title')}
          footer={
            <>
              <Button type="button" variant="ghost" onClick={() => setClosing(null)}>{t('command.confirm.keep')}</Button>
              <Button
                type="button" variant="danger"
                onClick={() => { if (closing) dispatch({ type: 'close', id: closing }); setClosing(null); }}
              >
                {t('command.confirm.discard')}
              </Button>
            </>
          }
        >
          <p>{t('command.confirm.body', { name: closingName })}</p>
        </Modal>
      </DeskContext.Provider>
    </AdminForbiddenContext.Provider>
  );
}
