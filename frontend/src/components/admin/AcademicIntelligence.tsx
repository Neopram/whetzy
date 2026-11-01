import { useTranslation } from 'react-i18next';
import { Loading } from '../common/Loading';
import { ErrorState } from '../common/ErrorState';
import { Chip, DataTable, Grid, Section, Stat, useFmt } from './AdminWidgets';
import { useApi } from '../../hooks/useApi';
import { adminData, type AcademicModel } from '../../services/api';
import styles from './AcademicIntelligence.module.css';

/**
 * Academic Intelligence (Slice 5, solo lectura): si el motor acierta lo que cree y qué preguntas
 * se apartan de lo esperado, también por versión. Agregados: ningún dato de personas. Una cifra
 * con muestra insuficiente se enseña, pero marcada como no concluyente (ADR-60).
 */
export function AcademicIntelligence({ guard }: { guard: <T>(p: Promise<T>) => Promise<T> }) {
  const { t, i18n } = useTranslation();
  const { num, frac } = useFmt();
  // Brier, ECE y AUC se comparan entre modelos a la tercera cifra (0,214 frente a 0,205); con las
  // dos cifras significativas de `num` los dos saldrían «0,21».
  const nf3 = new Intl.NumberFormat(i18n.language === 'en' ? 'en-US' : 'es-ES', { minimumFractionDigits: 3, maximumFractionDigits: 3 });
  const metric = (v: number | null) => (v === null ? t('producto:adminPanel.noData') : nf3.format(v));
  const s = useApi(() => guard(Promise.all([adminData.academicCalibration(), adminData.academicQuestions()])), []);
  if (s.loading) return <Loading label={t('admin.loading')} shape="list" />;
  if (s.error || !s.data) return <ErrorState message={t('admin.errors.fetchFailed')} onRetry={s.reload} />;
  const [cal, qs] = s.data;

  const signed = (v: number) => `${v > 0 ? '+' : ''}${frac(v)}`;
  const model = (key: 'bkt' | 'elo', m: AcademicModel) => {
    const name = t(`command.academic.model.${key}`);
    return (
      <Section key={key} title={name}>
        <p
          role="status" className={styles.sample} data-enough={m.enough}
        >
          {m.enough
            ? t('command.academic.sufficient', { n: m.n, users: m.users })
            : t('command.academic.insufficient', { n: m.n, minN: cal.min_responses, users: m.users, minUsers: cal.min_users })}
        </p>
        <Grid>
          <Stat label={t('command.academic.brier')} value={metric(m.brier)} />
          <Stat label={t('command.academic.ece')} value={metric(m.ece)} />
          <Stat label={t('command.academic.auc')} value={metric(m.auc)} />
          <Stat label={t('command.academic.responses')} value={num(m.n)} />
          <Stat label={t('command.academic.learners')} value={num(m.users)} />
        </Grid>
        <DataTable
          caption={t('command.academic.reliability', { model: name })}
          columns={[
            { key: 'bin', label: t('command.academic.bin') },
            { key: 'n', label: t('command.academic.responses'), numeric: true },
            { key: 'predicted', label: t('command.academic.predicted'), numeric: true },
            { key: 'observed', label: t('command.academic.observed'), numeric: true },
          ]}
          rows={m.bins.map((b) => ({
            bin: `${frac(b.lo)} – ${frac(b.hi)}`, n: num(b.n), predicted: frac(b.predicted), observed: frac(b.observed),
          }))}
        />
      </Section>
    );
  };

  return (
    <>
      <Section title={t('command.academic.calibrationTitle')} note={t('command.academic.calibrationNote')}>
        <Chip tone={cal.bkt.enough && cal.elo.enough ? 'good' : 'warn'}>
          {cal.bkt.enough && cal.elo.enough ? t('command.academic.sufficient', { n: cal.bkt.n, users: cal.bkt.users }) : t('command.academic.insufficient', { n: cal.bkt.n, minN: cal.min_responses, users: cal.bkt.users, minUsers: cal.min_users })}
        </Chip>
      </Section>
      {model('bkt', cal.bkt)}
      {model('elo', cal.elo)}
      <Section
        title={t('command.academic.questionsTitle')}
        note={t('command.academic.questionsNote', {
          min: qs.min_responses, eligible: qs.questions_eligible, total: qs.questions_with_responses, multi: qs.questions_multi_version,
        })}
      >
        <DataTable
          caption={t('command.academic.questionsTitle')}
          columns={[
            { key: 'question', label: t('command.academic.question') },
            { key: 'skill', label: t('command.academic.skill') },
            { key: 'ver', label: t('command.academic.currentVersion'), numeric: true },
            { key: 'n', label: t('command.academic.responses'), numeric: true },
            { key: 'accuracy', label: t('command.academic.accuracy'), numeric: true },
            { key: 'expected', label: t('command.academic.expected'), numeric: true },
            { key: 'gap', label: t('command.academic.gap'), numeric: true },
            { key: 'time', label: t('command.academic.time'), numeric: true },
            { key: 'versions', label: t('command.academic.byVersion') },
          ]}
          rows={qs.questions.map((q) => ({
            question: q.question_id, skill: q.skill_id ?? '—', ver: num(q.content_version), n: num(q.n),
            accuracy: frac(q.accuracy), expected: frac(q.expected), gap: signed(q.gap), time: num(q.mean_time_ms / 1000),
            versions: q.versions.map((v) => t('command.academic.versionCell', { version: v.version, pct: frac(v.accuracy), n: v.n })).join(' · '),
          }))}
        />
      </Section>
    </>
  );
}
