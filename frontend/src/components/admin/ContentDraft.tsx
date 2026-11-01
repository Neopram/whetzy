import { useEffect, useId, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import { ApiError, adminStudio, type StudioEffects, type StudioPatch, type StudioValidation } from '../../services/api';
import styles from './ContentStudio.module.css';

/** Solo los campos que el borrador cambia respecto al fichero. Vive en memoria: nada se guarda. */
export type Draft = Record<string, unknown>;

const CHOICE_TYPES = new Set(['mcq', 'multiple_choice']);
const TEXT_AREAS = ['question_es', 'question_en', 'explanation_es', 'explanation_en'] as const;

export const isEditable = (item: Record<string, unknown>): boolean =>
  typeof item.type === 'string' && CHOICE_TYPES.has(item.type);

const strings = (v: unknown): string[] => (Array.isArray(v) ? v.map(String) : []);

/** Aplica un cambio al borrador; si deja el campo igual que el fichero, lo quita. */
export function withField(draft: Draft, item: Record<string, unknown>, field: string, value: unknown): Draft {
  const next = { ...draft };
  if (JSON.stringify(value) === JSON.stringify(item[field])) delete next[field];
  else next[field] = value;
  return next;
}

export function DraftForm({ item, draft, onField }: {
  item: Record<string, unknown>;
  draft: Draft;
  onField: (field: string, value: unknown) => void;
}) {
  const { t } = useTranslation();
  const uid = useId();
  const val = (f: string) => (f in draft ? draft[f] : item[f]);
  const options = (lang: 'es' | 'en') => strings(val(`options_${lang}`));
  const correct = Number(val('correct_index'));
  return (
    <div className={styles.form} data-draft-form="">
      {TEXT_AREAS.map((f) => (
        <div key={f} className={styles.field}>
          <label htmlFor={`${uid}-${f}`}>{t(`command.studio.draft.${f}`)}</label>
          <textarea id={`${uid}-${f}`} className={styles.input} rows={3} value={String(val(f) ?? '')} onChange={(e) => onField(f, e.target.value)} />
        </div>
      ))}
      {(['es', 'en'] as const).map((lang) =>
        options(lang).map((text, n) => (
          <div key={`${lang}${n}`} className={styles.field}>
            <label htmlFor={`${uid}-o${lang}${n}`}>{t('command.studio.draft.option', { n: n + 1, lang: lang.toUpperCase() })}</label>
            <input
              id={`${uid}-o${lang}${n}`} className={styles.input} value={text}
              onChange={(e) => onField(`options_${lang}`, options(lang).map((o, i) => (i === n ? e.target.value : o)))}
            />
          </div>
        )),
      )}
      <div className={styles.field}>
        <label htmlFor={`${uid}-ci`}>{t('command.studio.draft.correctIndex')}</label>
        <select id={`${uid}-ci`} className={styles.input} value={correct} onChange={(e) => onField('correct_index', Number(e.target.value))}>
          {options('es').map((text, n) => <option key={n} value={n}>{`${n + 1}. ${text.slice(0, 60)}`}</option>)}
        </select>
      </div>
      <div className={styles.field}>
        <label htmlFor={`${uid}-src`}>{t('command.studio.draft.source')}</label>
        <input id={`${uid}-src`} className={styles.input} value={String(val('source') ?? '')} onChange={(e) => onField('source', e.target.value)} />
      </div>
    </div>
  );
}

/** Validación del borrador tal como quedaría, con un pequeño retardo para no preguntar en cada tecla. */
export function useLiveValidation(path: string, index: number, draft: Draft): { value: StudioValidation | null; error: string | null } {
  const [state, setState] = useState<{ value: StudioValidation | null; error: string | null }>({ value: null, error: null });
  const key = JSON.stringify(draft);
  useEffect(() => {
    if (Object.keys(draft).length === 0) {
      setState({ value: null, error: null });
      return;
    }
    let stale = false;
    const timer = setTimeout(() => {
      adminStudio.validate({ path, index, fields: draft }).then(
        (value) => { if (!stale) setState({ value, error: null }); },
        (e: unknown) => { if (!stale) setState({ value: null, error: e instanceof ApiError ? e.message : 'unknown' }); },
      );
    }, 400);
    return () => { stale = true; clearTimeout(timer); };
    // `key` resume `draft`: se pregunta cuando cambia el contenido, no la identidad del objeto.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, index, key]);
  return state;
}

function Effects({ id, effects }: { id: string; effects: StudioEffects }) {
  const { t } = useTranslation();
  const note = (code: string) => {
    if (code === 'version_bump') {
      return effects.from_version === null
        ? t('command.studio.draft.notes.version_bump_new')
        : t('command.studio.draft.notes.version_bump', { from: effects.from_version, to: effects.to_version });
    }
    return t(`command.studio.draft.notes.${code}`, { n: code === 'calibration_not_reseeded' ? effects.elo_updates : effects.responses, defaultValue: code });
  };
  return (
    <li data-effects={id}>
      <strong>{id}</strong>
      <ul className={styles.issues}>
        {!effects.in_database && <li>{t('command.studio.draft.notInDb')}</li>}
        {effects.notes.length === 0 && <li>{t('command.studio.draft.noEffect')}</li>}
        {effects.notes.map((c) => <li key={c} data-note={c}>{note(c)}</li>)}
      </ul>
    </li>
  );
}

export function PatchPanel({ path, drafts, onDiscard }: {
  path: string;
  drafts: Record<number, Draft>;
  onDiscard: () => void;
}) {
  const { t } = useTranslation();
  const [patch, setPatch] = useState<StudioPatch | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const key = JSON.stringify(drafts);
  // Un parche de un borrador viejo no se enseña: se pide otra vez.
  useEffect(() => { setPatch(null); setError(null); setCopied(false); }, [key, path]);

  const prepare = () => {
    setError(null);
    adminStudio
      .diff({ path, edits: Object.entries(drafts).map(([i, fields]) => ({ index: Number(i), fields })) })
      .then(setPatch, (e: unknown) => setError(e instanceof ApiError ? e.message : 'unknown'));
  };
  const download = () => {
    if (!patch) return;
    const url = URL.createObjectURL(new Blob([patch.patch], { type: 'text/x-diff' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = `${path.split('/').pop()?.replace(/\.json$/, '') ?? 'contenido'}.patch`;
    a.click();
    URL.revokeObjectURL(url);
  };
  const copy = () => {
    if (!patch || !navigator.clipboard) return;
    void navigator.clipboard.writeText(patch.patch).then(() => setCopied(true));
  };

  return (
    <div className={styles.patch} data-patch-panel="">
      <h3 className={styles.dir}>{t('command.studio.draft.patchTitle')}</h3>
      <p role="status" className={styles.warn}>{t('command.studio.draft.unsaved')}</p>
      <div className={styles.seg}>
        <Button type="button" size="sm" onClick={prepare}>{t('command.studio.draft.prepare')}</Button>
        <Button type="button" size="sm" variant="ghost" onClick={onDiscard}>{t('command.studio.draft.discard')}</Button>
      </div>
      {error && (
        <p role="alert" className={styles.warn}>
          {t(`command.studio.draft.errors.${error}`, { defaultValue: t('command.studio.draft.errors.generic', { code: error }) })}
        </p>
      )}
      {patch && patch.changes.length === 0 && <p className={styles.muted}>{t('command.studio.draft.noChanges')}</p>}
      {patch && patch.changes.length > 0 && (
        <>
          <h3 className={styles.dir}>{t('command.studio.draft.effectsTitle')}</h3>
          <ul className={styles.issues}>
            {patch.changes.map((c) => <Effects key={c.id} id={c.id} effects={c.effects} />)}
          </ul>
          <textarea readOnly className={styles.input} rows={10} value={patch.patch} aria-label={t('command.studio.draft.patchTitle')} data-patch-text="" />
          <p className={styles.caveat}>{t('command.studio.draft.howTo')}</p>
          <div className={styles.seg}>
            <Button type="button" size="sm" variant="secondary" onClick={download}>{t('command.studio.draft.download')}</Button>
            <Button type="button" size="sm" variant="secondary" onClick={copy}>{copied ? t('command.studio.draft.copied') : t('command.studio.draft.copy')}</Button>
          </div>
        </>
      )}
    </div>
  );
}
