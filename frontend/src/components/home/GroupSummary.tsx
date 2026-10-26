import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import type { EvidenceBand } from '../../lib/evidenceBand';
import { useStillMotion } from '../../lib/useStillMotion';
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
 * certificación) o un tema fino (en aprendizaje), y con menos de 7 respuestas
 * no dice nada: la altura a la que el alumno decide es el dominio del examen o
 * el módulo. Una fila por grupo, con su banda en palabras (ADR-60), su
 * evidencia y una sola acción. El detalle por skill sigue en Rutas.
 */
export function GroupSummary({ kind, rows, onAction, children }: {
  kind: 'domain' | 'module';
  rows: GroupRow[];
  onAction: (row: GroupRow) => void;
  /** Cabecera: lo que acompaña al título (el Elo de desarrollo). */
  children?: ReactNode;
}) {
  const { t } = useTranslation();
  const still = useStillMotion();
  const titleId = `home-by-${kind}`;
  return (
    <section className={styles.section} aria-labelledby={titleId}>
      <div className={styles.header}>
        <h2 id={titleId} className={styles.title}>{t(kind === 'domain' ? 'home.byDomain' : 'home.byModule')}</h2>
        {children}
      </div>
      <ul className={styles.list}>
        {rows.map((row) => (
          <li
            key={row.id}
            className={styles.row}
            data-band={row.band ?? undefined}
            data-locked={row.locked || undefined}
            data-band-up={row.justUp || undefined}
            // La fila que subió de banda late una vez; con efectos ≤ 1 o
            // «reducir movimiento», quieta (47.2).
            data-fx={row.justUp && !still ? 'pulse' : undefined}
          >
            <div className={styles.top}>
              <span className={styles.name} data-testid="group-name">{row.name}</span>
              <span className={styles.badge} data-band={row.band ?? undefined}>
                {row.band ? t(`bands.${row.band}`) : t('readiness.notPractised')}
              </span>
            </div>
            <p className={styles.meta}>
              {row.weight !== undefined && <span>{t('readiness.weightOf', { n: row.weight })}</span>}
              {row.assessed !== undefined && row.total !== undefined && (
                <span>{t('readiness.skillsAssessed', { assessed: row.assessed, total: row.total })}</span>
              )}
              {row.lockReason && <span>{row.lockReason}</span>}
              {row.answers > 0 && <b>{t('bands.evidence', { answers: row.answers, correct: row.correct })}</b>}
            </p>
            {/* ADR-80: la marca de evidencia, la misma pieza que en Preparación y Rutas. */}
            {row.answers > 0 && <EvidenceMarks attempts={row.answers} correct={row.correct} band={row.band} size="sm" />}
            {row.action && (
              <Button type="button" variant="ghost" size="sm" className={styles.action} onClick={() => onAction(row)}>
                {t(row.action === 'practice' ? 'home.practiceGroup' : 'home.lessonFirst')}
              </Button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
