import { useId, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import { Loading } from '../common/Loading';
import { ErrorState } from '../common/ErrorState';
import { SourceLine } from '../quiz/SourceLine';
import { Chip } from './AdminWidgets';
import { useApi } from '../../hooks/useApi';
import { adminData, type StudioFile, type StudioTree, type StudioValidation } from '../../services/api';
import styles from './ContentStudio.module.css';

type Section = StudioTree['files'][number]['section'];
const SECTIONS: Section[] = ['questions', 'lessons', 'glossary'];
type Row = StudioFile['items'][number];
type Lang = 'es' | 'en';

const CHOICE_TYPES = new Set(['mcq', 'multiple_choice']);

function str(v: unknown): string {
  return typeof v === 'string' ? v : '';
}

function itemLabel(row: Row): string {
  const it = row.item;
  return str(it.id) || str(it.term_es) || str(it.title_es) || `#${row.index + 1}`;
}

/** `questions/track01_x/mod.json` → carpeta `track01_x` y nombre `mod.json`. */
function split(path: string): { dir: string; name: string } {
  const parts = path.split('/');
  return { dir: parts.slice(1, -1).join('/') || '·', name: parts[parts.length - 1] };
}

function tone(v: StudioValidation | null): 'good' | 'warn' | 'bad' | undefined {
  if (!v || !v.checked) return undefined;
  if (v.issues.some((i) => i.severity === 'CRITICAL')) return 'bad';
  return v.issues.length ? 'warn' : 'good';
}

/**
 * Content Studio, lado lectura (Slice 2, `docs/COMMAND_CENTER.md` §6, modelo A):
 * explorar `content/`, ver cada elemento y su validación estructural, y verlo como lo
 * vería el alumno. No hay nada que guarde: el contenido cambia por PR.
 */
export function ContentStudio({ guard }: { guard: <T>(p: Promise<T>) => Promise<T> }) {
  const { t } = useTranslation();
  const filterId = useId();
  const tree = useApi(() => guard(adminData.studioTree()), []);
  const [section, setSection] = useState<Section>('questions');
  const [filter, setFilter] = useState('');
  const [path, setPath] = useState<string | null>(null);
  const [index, setIndex] = useState<number | null>(null);

  const file = useApi<StudioFile | null>(() => (path ? guard(adminData.studioFile(path)) : Promise.resolve(null)), [path]);

  const groups = useMemo(() => {
    const q = filter.trim().toLowerCase();
    const byDir = new Map<string, NonNullable<typeof tree.data>['files']>();
    for (const f of tree.data?.files ?? []) {
      if (f.section !== section || (q && !f.path.toLowerCase().includes(q))) continue;
      const { dir } = split(f.path);
      byDir.set(dir, [...(byDir.get(dir) ?? []), f]);
    }
    return [...byDir.entries()];
  }, [tree.data, section, filter]);

  if (tree.loading) return <Loading label={t('admin.loading')} shape="list" />;
  if (tree.error || !tree.data) return <ErrorState message={t('admin.errors.fetchFailed')} onRetry={tree.reload} />;

  const selected = file.data?.items.find((r) => r.index === index) ?? null;

  return (
    <div className={styles.studio}>
      <p className={styles.readOnly}>{t('command.studio.readOnly')}</p>
      {tree.data.unreadable > 0 && (
        <p role="alert" className={styles.warn}>{t('command.studio.unreadable', { count: tree.data.unreadable })}</p>
      )}

      <div className={styles.cols}>
        <section className={styles.files} aria-label={t('command.studio.filesTitle')}>
          <div className={styles.seg} role="group" aria-label={t('command.studio.filesTitle')}>
            {SECTIONS.map((s) => (
              <Button
                key={s} type="button" size="sm"
                variant={section === s ? 'primary' : 'secondary'}
                aria-pressed={section === s}
                onClick={() => { setSection(s); setPath(null); setIndex(null); }}
              >{t(`command.studio.section.${s}`)}</Button>
            ))}
          </div>
          <label htmlFor={filterId} className={styles.srOnly}>{t('command.studio.filter')}</label>
          <input
            id={filterId} className={styles.input} type="search" value={filter}
            placeholder={t('command.studio.filter')}
            onChange={(e) => setFilter(e.target.value)}
          />
          {groups.length === 0 && <p className={styles.muted}>{t('command.studio.noFiles')}</p>}
          {groups.map(([dir, list]) => (
            <div key={dir} className={styles.group}>
              <h3 className={styles.dir}>{dir}</h3>
              <ul className={styles.list}>
                {list.map((f) => (
                  <li key={f.path}>
                    <button
                      type="button" className={styles.fileRow} data-studio-file={f.path}
                      aria-current={path === f.path ? 'true' : undefined}
                      onClick={() => { setPath(f.path); setIndex(null); }}
                    >
                      <span className={styles.name}>{split(f.path).name}</span>
                      <span className={styles.count}>{f.items < 0 ? '⚠' : t('command.studio.itemsCount', { count: f.items })}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>

        <section className={styles.items} aria-live="polite">
          {!path && <p className={styles.muted}>{t('command.studio.pickFile')}</p>}
          {path && file.loading && <Loading label={t('admin.loading')} shape="list" />}
          {path && file.error && <ErrorState message={t('admin.errors.fetchFailed')} onRetry={file.reload} />}
          {file.data && (
            <>
              <h3 className={styles.dir}>{t('command.studio.itemsTitle', { path: file.data.path })}</h3>
              <ul className={styles.list}>
                {file.data.items.map((r) => (
                  <li key={r.index}>
                    <button
                      type="button" className={styles.itemRow} data-studio-item={itemLabel(r)}
                      aria-current={index === r.index ? 'true' : undefined}
                      onClick={() => setIndex(r.index)}
                    >
                      <span className={styles.name}>{itemLabel(r)}</span>
                      <span className={styles.count}>{str(r.item.type)}</span>
                      {r.validation && (r.validation.checked ? (
                        <Chip tone={tone(r.validation)}>{t('command.studio.warnings', { count: r.validation.issues.length })}</Chip>
                      ) : (
                        <Chip>{t('command.studio.notChecked')}</Chip>
                      ))}
                    </button>
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>

        <section className={styles.inspector}>
          {file.data && !selected && <p className={styles.muted}>{t('command.studio.pickItem')}</p>}
          {file.data && selected && <Inspector row={selected} validator={file.data.validator} section={file.data.section} />}
        </section>
      </div>
    </div>
  );
}

function Inspector({ row, validator, section }: { row: Row; validator: string; section: Section }) {
  const { t, i18n } = useTranslation();
  const [lang, setLang] = useState<Lang>(i18n.language === 'en' ? 'en' : 'es');
  const v = row.validation;
  return (
    <div className={styles.detail}>
      {section === 'questions' && (
        <>
          <div className={styles.validation}>
            <h3 className={styles.dir}>{t('command.studio.validation.title')}</h3>
            {v && !v.checked && <p className={styles.muted}>{t('command.studio.validation.notChecked', { type: str(row.item.type) })}</p>}
            {v?.checked && v.issues.length === 0 && <p>{t('command.studio.validation.none')}</p>}
            {v?.checked && v.issues.length > 0 && (
              <ul className={styles.issues}>
                {v.issues.map((i, n) => (
                  <li key={`${i.code}-${n}`} data-severity={i.severity}>
                    <strong>{i.severity}</strong> <code>{i.code}</code> — {i.message}
                  </li>
                ))}
              </ul>
            )}
            <p className={styles.caveat}>{t('command.studio.validation.caveat', { validator })}</p>
          </div>

          <div className={styles.previewHead}>
            <h3 className={styles.dir}>{t('command.studio.preview.title')}</h3>
            <div className={styles.seg} role="group" aria-label={t('command.studio.preview.lang')}>
              {(['es', 'en'] as const).map((l) => (
                <Button
                  key={l} type="button" size="sm"
                  variant={lang === l ? 'primary' : 'secondary'}
                  aria-pressed={lang === l}
                  onClick={() => setLang(l)}
                >{l.toUpperCase()}</Button>
              ))}
            </div>
          </div>
          <QuestionPreview item={row.item} lang={lang} />
        </>
      )}
      <details className={styles.raw}>
        <summary>{t('command.studio.raw')}</summary>
        <pre>{JSON.stringify(row.item, null, 2)}</pre>
      </details>
    </div>
  );
}

/**
 * La pregunta como la lee el alumno, sin red y sin responder. Solo las de elección
 * múltiple tienen una forma conocida aquí; para el resto se enseñan los campos tal cual
 * y se dice, en lugar de dibujar algo que el alumno no vería así.
 */
function QuestionPreview({ item, lang }: { item: Record<string, unknown>; lang: Lang }) {
  const { t } = useTranslation();
  const options = item[`options_${lang}`];
  const stem = str(item[`question_${lang}`]);
  const correct = typeof item.correct_index === 'number' ? item.correct_index : -1;
  if (!CHOICE_TYPES.has(str(item.type)) || !Array.isArray(options)) {
    return (
      <div className={styles.preview} data-preview="unsupported">
        <p className={styles.muted}>{t('command.studio.preview.unsupported', { type: str(item.type) || '?' })}</p>
        {stem && <p className={styles.stem}>{stem}</p>}
      </div>
    );
  }
  const explanation = str(item[`explanation_${lang}`]);
  const source = str(item.source);
  return (
    <div className={styles.preview} data-preview="choice" lang={lang}>
      <p className={styles.stem}>{stem}</p>
      <ol className={styles.options}>
        {options.map((o, n) => (
          <li key={n} data-correct={n === correct ? 'true' : undefined}>
            <span>{String(o)}</span>
            {n === correct && <span className={styles.correct}> ✓ {t('command.studio.preview.correct')}</span>}
          </li>
        ))}
      </ol>
      {explanation && (
        <p className={styles.explanation}><strong>{t('command.studio.preview.explanation')}.</strong> {explanation}</p>
      )}
      {source && <SourceLine source={source} />}
    </div>
  );
}
