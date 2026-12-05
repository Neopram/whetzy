/**
 * Informe de dominio público (ECONOMIA §2.3), en `/report/<código>`.
 *
 * Como el certificado, lo abre alguien sin cuenta (un empleador): sin muro de
 * registro. Es una instantánea con fecha; «Guardar como PDF» usa la impresión
 * del navegador, con una hoja de estilos de impresión propia.
 */
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ApiError, masteryReports, type MasteryReport } from '../services/api';
import { StaggerItem, StaggerList } from '../components/common/Stagger';
import styles from './MasteryReportScreen.module.css';
import { GameIcon, TrackIcon } from '../components/common/AppIcon';
import { DecorPiece } from '../components/common/NeonArt';
import { Loading } from '../components/common/Loading';
import { Button } from '../components/common/Button';

type State = { status: 'loading' } | { status: 'found'; report: MasteryReport } | { status: 'missing' } | { status: 'unavailable' };

const pct = (x: number) => Math.round(x * 100);

export function MasteryReportScreen({ code }: { code: string }) {
  const { t, i18n } = useTranslation();
  const [state, setState] = useState<State>({ status: 'loading' });
  const [retryCount, setRetryCount] = useState(0);
  const es = i18n.language.startsWith('es');

  useEffect(() => {
    let cancelled = false;
    masteryReports
      .get(code)
      .then((report) => { if (!cancelled) setState({ status: 'found', report }); })
      // Keep anti-enumeration for 404. Operational failures are not evidence
      // that the report is absent, so surface a neutral temporary-unavailable
      // state without disclosing whether a code exists.
      .catch((error: unknown) => {
        if (!cancelled) {
          setState(error instanceof ApiError && error.status === 404
            ? { status: 'missing' }
            : { status: 'unavailable' });
        }
      });
    return () => { cancelled = true; };
  }, [code, retryCount]);

  if (state.status === 'loading') {
    return <div className={styles.screen}><Loading label={t('loading')} shape="card" /></div>;
  }
  if (state.status === 'unavailable') {
    return (
      <div className={styles.screen}>
        <div className={styles.emptyState}>
          <DecorPiece name="candado_medalla" size={120} />
          <h1 className={styles.title}>{t('report.title')}</h1>
          <p className={styles.muted} role="alert">{t('report.temporarilyUnavailable')}</p>
          <Button type="button" variant="ghost" onClick={() => {
            setState({ status: 'loading' });
            setRetryCount((count) => count + 1);
          }}>{t('report.retry')}</Button>
        </div>
      </div>
    );
  }
  if (state.status === 'missing') {
    return (
      <div className={styles.screen}>
        {/* 53.18 (lenguaje neón): vacío con la pieza 3D centrada. */}
        <div className={styles.emptyState}>
          <DecorPiece name="candado_medalla" size={120} />
          <h1 className={styles.title}>{t('report.title')}</h1>
          <p className={styles.muted} role="alert">{t('report.notFound')}</p>
        </div>
      </div>
    );
  }

  const s = state.report.snapshot;
  const date = new Date(s.generated_at).toLocaleDateString(es ? 'es-ES' : 'en-GB', {
    day: 'numeric', month: 'long', year: 'numeric',
  });

  return (
    <div className={styles.screen}>
      <header className={styles.header}>
        <DecorPiece name="escudo_medalla" size={120} className={styles.piece} />
        <p className={styles.brand}>Whetzy</p>
        <h1 className={styles.title}>{t('report.title')}</h1>
        <p className={styles.who}>{s.display_name} · @{s.username}</p>
        <p className={styles.muted}>{t('report.generatedOn', { date })}</p>
      </header>

      <dl className={styles.stats}>
        <div><span aria-hidden="true"><GameIcon name="diana" size={36} /></span><dt>{t('report.questions')}</dt><dd>{s.total_questions_answered}</dd></div>
        <div><span aria-hidden="true"><GameIcon name="cerebro" size={36} /></span><dt>{t('report.accuracy')}</dt><dd>{pct(s.overall_accuracy)} %</dd></div>
        <div><span aria-hidden="true"><GameIcon name="racha" size={36} /></span><dt>{t('report.maxStreak')}</dt><dd>{s.max_streak}</dd></div>
      </dl>

      {s.tracks.length === 0 ? (
        <p className={styles.muted}>{t('report.noTracks')}</p>
      ) : (
        <StaggerList className={styles.tracks} data-testid="report-tracks">
          {s.tracks.map((tr) => (
            <StaggerItem key={tr.track_id} className={styles.track}>
              <h2 className={styles.trackName}>
                <span aria-hidden="true"><TrackIcon trackId={tr.track_id} fallback={tr.icon} size={24} /> </span>
                {es ? tr.name_es : tr.name_en}
              </h2>
              <p className={styles.trackMeta}>
                {t('report.trackMeta', { mastered: tr.skills_mastered, total: tr.total_skills })}
              </p>
              {tr.mastered_skills.length > 0 && (
                <ul className={styles.skills} aria-label={t('report.masteredSkills')}>
                  {tr.mastered_skills.map((sk) => (
                    <li key={sk.name_en}>{es ? sk.name_es : sk.name_en}</li>
                  ))}
                </ul>
              )}
            </StaggerItem>
          ))}
        </StaggerList>
      )}

      <p className={styles.note}>{t('report.method')}</p>
      <Button type="button" variant="ghost" className={styles.print} onClick={() => window.print()}>{t('report.print')}</Button>
    </div>
  );
}
