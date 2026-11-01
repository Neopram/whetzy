import { useEffect, useId, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Modal } from '../common/Modal';
import { useDesk } from './deskContext';
import { WORKSPACES } from './registry';
import styles from './CommandCenter.module.css';

interface Entry {
  key: string;
  label: string;
  hint: string;
  run: () => void;
}

/** Sin tildes ni mayúsculas: «seguridad» encuentra «Seguridad y operación». */
export function normalize(s: string): string {
  return s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
}

/**
 * Paleta de comandos (Ctrl/⌘ K): busca entre los módulos que se pueden abrir y
 * las secciones de cada uno. Hoy no busca personas ni preguntas: cuando el
 * Content Studio exista, sus resultados entrarán aquí como filas nuevas.
 */
export function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { t } = useTranslation();
  const { dispatch } = useDesk();
  const [q, setQ] = useState('');
  const [index, setIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const base = useId();
  const inputId = `${base}-q`;
  const listId = `${base}-list`;

  const entries = useMemo<Entry[]>(() => {
    const out: Entry[] = [];
    for (const ws of WORKSPACES) {
      if (ws.status !== 'live') continue;
      const title = t(`command.ws.${ws.id}.title`);
      out.push({ key: ws.id, label: title, hint: t(`command.ws.${ws.id}.desc`), run: () => dispatch({ type: 'open', id: ws.id }) });
      if (ws.tabs.length > 1) {
        for (const tab of ws.tabs) {
          out.push({
            key: `${ws.id}:${tab}`,
            label: `${title} › ${t(`producto:adminPanel.tabs.${tab}`)}`,
            hint: '',
            run: () => dispatch({ type: 'open', id: ws.id, tab }),
          });
        }
      }
    }
    return out;
  }, [t, dispatch]);

  const results = useMemo(() => {
    const nq = normalize(q.trim());
    return nq ? entries.filter((e) => normalize(`${e.label} ${e.hint}`).includes(nq)) : entries;
  }, [entries, q]);

  // Al abrir: vacía y con el cursor en el cuadro. El Modal enfoca su ✕ al montar, así que
  // el foco al cuadro va un instante después.
  useEffect(() => {
    if (!open) return;
    setQ('');
    setIndex(0);
    const id = window.setTimeout(() => inputRef.current?.focus(), 0);
    return () => window.clearTimeout(id);
  }, [open]);

  const pick = (entry: Entry | undefined) => {
    if (!entry) return;
    entry.run();
    onClose();
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setIndex((i) => (results.length ? (i + 1) % results.length : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setIndex((i) => (results.length ? (i - 1 + results.length) % results.length : 0));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      pick(results[Math.min(index, results.length - 1)]);
    }
  };

  const active = results.length ? Math.min(index, results.length - 1) : -1;

  return (
    <Modal open={open} onClose={onClose} title={t('command.palette.title')}>
      <label htmlFor={inputId} className={styles.srOnly}>{t('command.palette.label')}</label>
      <input
        ref={inputRef}
        id={inputId}
        className={styles.paletteInput}
        type="text"
        role="combobox"
        aria-expanded="true"
        aria-autocomplete="list"
        aria-controls={listId}
        aria-activedescendant={active >= 0 ? `${base}-opt-${active}` : undefined}
        autoComplete="off"
        spellCheck={false}
        placeholder={t('command.palette.placeholder')}
        value={q}
        onChange={(e) => { setQ(e.target.value); setIndex(0); }}
        onKeyDown={onKeyDown}
      />
      <ul id={listId} role="listbox" aria-label={t('command.palette.results')} className={styles.options}>
        {results.map((e, i) => (
          <li
            key={e.key}
            id={`${base}-opt-${i}`}
            role="option"
            aria-selected={i === active}
            className={styles.option}
            onMouseEnter={() => setIndex(i)}
            onClick={() => pick(e)}
          >
            <span className={styles.optionLabel}>{e.label}</span>
            {e.hint && <span className={styles.optionHint}>{e.hint}</span>}
          </li>
        ))}
      </ul>
      {results.length === 0 && <p role="status" className={styles.empty}>{t('command.palette.empty')}</p>}
      <p className={styles.paletteHint}>{t('command.palette.hint')}</p>
    </Modal>
  );
}
