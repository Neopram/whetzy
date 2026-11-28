import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import type { EvidenceBand } from '../../lib/evidenceBand';
import { useStillMotion } from '../../lib/useStillMotion';
import { IconV3 } from '../common/AppIcon';
import { Button } from '../common/Button';
import { EvidenceMarks } from '../common/EvidenceMarks';
import styles from './GroupSummary.module.css';

export interface GroupRow {
  id: string;
  name: string;
  /** `null`: sin ninguna respuesta; se dice «sin practicar», no una banda inventada. */
  band: EvidenceBand | null;
  answers: number;
  correct: number;
  /** Responses that count toward the evidence-band gate (ADR-81). */
  practice?: number;
  /** Dominios del examen: su peso y cuántas de sus skills tienen respuestas. */
  weight?: number;
  assessed?: number;
  total?: number;
  /** Módulos: bloqueado por el anterior; sin acción y con el requisito. */
  locked?: boolean;
  lockReason?: string;
  /** Subió de banda desde la última visita (lib/homeMoments.ts). */
  justUp?: boolean;
  action: 'practice' | 'lesson' | null;
}

/**
 * Hoy por dominios (2026-10-26). Sustituye a «Tu territorio», que pintaba las 8
 * skills con más dominio en tarjetas iguales. Una skill es un epígrafe (en una
 * certificación) o un tema fino (en aprendizaje), y con menos de 7 respuestas de práctica
 * la evidencia todavía es insuficiente: la altura a la que el alumno decide es el dominio del examen o
 * el módulo. Una fila por grupo, con su banda en palabras (ADR-60), su
 * evidencia y una sola acción. El detalle por skill sigue en Rutas.
 *
 * `variant="card"` (v3, panel 40) es la tarjeta de progreso: icono, banda,
 * peso, skills practicadas con su barra y la acción a todo el ancho. La fila
 * compacta sigue siendo la variante por defecto para no cambiar otros usos.
 */
export function GroupSummary({ kind, rows, onAction, children, variant = 'row' }: {
  kind: 'domain' | 'module';
  rows: GroupRow[];
  onAction: (row: GroupRow) => void;
  /** Cabecera: lo que acompaña al título (el Elo de desarrollo). */
  children?: ReactNode;
  variant?: 'row' | 'card';
}) {
  const { t } = useTranslation();
  const still = useStillMotion();
  const card = variant === 'card';
  const title = t(kind === 'domain' ? 'home.progressByDomain' : 'home.progressByModule');
  return (
    <section
      className={styles.section}
      aria-label={t(kind === 'domain' ? 'home.byDomain' : 'home.byModule')}
      data-variant={variant}
    >
      <div className={styles.header}>
        <h2 className={styles.title}>{title}</h2>
        {children}
      </div>
      {card && <p className={styles.hint}>{t('home.progressHint')}</p>}
      <ul className={styles.list}>
        {rows.map((row) => {
          const meta = (
            <>
              {row.weight !== undefined && <span>{t('readiness.weightOf', { n: row.weight })}</span>}
              {row.assessed !== undefined && row.total !== undefined && (
                <span>{t('readiness.skillsAssessed', { assessed: row.assessed, total: row.total })}</span>
              )}
              {row.lockReason && <span>{row.lockReason}</span>}
            </>
          );
          const action = row.action ? (
            <Button
              type="button"
              variant={card ? 'secondary' : 'ghost'}
              size="sm"
              full={card}
              className={styles.action}
              onClick={() => onAction(row)}
            >
              {t(row.action === 'practice' ? 'home.practiceGroup' : 'home.lessonFirst')}
            </Button>
          ) : null;
          return (
            <li
              key={row.id}
              className={styles.row}
              data-variant={variant}
              data-band={row.band ?? undefined}
              data-locked={row.locked || undefined}
              data-band-up={row.justUp || undefined}
              // La fila que subió de banda late una vez; con efectos ≤ 1 o
              // «reducir movimiento», quieta (47.2).
              data-fx={row.justUp && !still ? 'pulse' : undefined}
            >
              {card ? (
                <>
                  <div className={styles.cardHead}>
                    <span className={styles.icon}>
                      <IconV3 name={kind === 'domain' ? 'ruta_objetivo' : 'contenido_leccion'} size={30} />
                    </span>
                    <div className={styles.cardHeadText}>
                      <div className={styles.top}>
                        <span className={styles.name} data-testid="group-name">{row.name}</span>
                        <span className={styles.badge} data-band={row.band ?? undefined}>
                          {row.band ? t(`bands.${row.band}`) : t('readiness.notPractised')}
                        </span>
                      </div>
                      <p className={styles.meta}>{meta}</p>
                    </div>
                  </div>
                  {row.assessed !== undefined && row.total !== undefined && row.total > 0 && (
                    <div
                      className={styles.progress}
                      role="progressbar"
                      aria-label={t('home.skillsProgress')}
                      aria-valuemin={0}
                      aria-valuemax={row.total}
                      aria-valuenow={row.assessed}
                      aria-valuetext={t('readiness.skillsAssessed', { assessed: row.assessed, total: row.total })}
                    >
                      <span
                        className={styles.progressFill}
                        style={{ inlineSize: `${Math.round((row.assessed / row.total) * 100)}%` }}
                      />
                    </div>
                  )}
                  {row.answers > 0 && (
                    <div className={styles.cardEvidence}>
                      <b>{t('bands.evidence', { answers: row.answers, correct: row.correct })}</b>
                      <EvidenceMarks attempts={row.answers} correct={row.correct} practice={row.practice ?? 0} band={row.band} size="sm" />
                    </div>
                  )}
                  {action}
                </>
              ) : (
                <>
                  <div className={styles.top}>
                    <span className={styles.name} data-testid="group-name">{row.name}</span>
                    <span className={styles.badge} data-band={row.band ?? undefined}>
                      {row.band ? t(`bands.${row.band}`) : t('readiness.notPractised')}
                    </span>
                  </div>
                  <p className={styles.meta}>
                    {meta}
                    {row.answers > 0 && <b>{t('bands.evidence', { answers: row.answers, correct: row.correct })}</b>}
                  </p>
                  {/* ADR-80: la marca de evidencia, la misma pieza que en Preparación y Rutas. */}
                  {row.answers > 0 && <EvidenceMarks attempts={row.answers} correct={row.correct} practice={row.practice ?? 0} band={row.band} size="sm" />}
                  {action}
                </>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}