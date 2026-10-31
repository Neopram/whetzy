import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { CurriculumModule, CurriculumSkill } from '../../services/api';
import { bandForSkill } from '../../lib/evidenceBand';
import { canPractice } from '../../lib/nextStep';
import { BandChip } from '../common/BandChip';
import { Button } from '../common/Button';
import { EvidenceMarks } from '../common/EvidenceMarks';
import { GameIcon } from '../common/AppIcon';
import { SkillNode } from './SkillNode';
import styles from './ProgressMap.module.css';

interface ProgressMapProps {
  modules: CurriculumModule[];
  lang: 'es' | 'en';
  /** Skills que el FSRS da por vencidas hoy (`/progress/decaying`). */
  dueIds: ReadonlySet<string>;
  /** Subieron de banda desde la última visita a Rutas (46.15 B). */
  risen: ReadonlySet<string>;
  onLesson: (skillId: string) => void;
  onPractice: (skillId: string) => void;
  onReview: (skillId: string) => void;
}

/** De entrada, la primera skill sin dominar de un módulo abierto. */
function firstOpen(modules: CurriculumModule[]): string | null {
  for (const m of modules) {
    if (m.status === 'locked') continue;
    const s = m.skills.find((x) => !x.mastered);
    if (s) return s.skill_id;
  }
  return null;
}

/** 47.4 (ADR-72): el camino de una ruta, skill a skill. Cada módulo es un tramo;
 *  tocar una skill abre debajo lo que se puede hacer con ella.
 *
 *  53.5 (ADR-86, lámina 1, decisión del dueño del 2026-10-30): el tramo es una
 *  lista de filas unidas por una línea, como «Camino» de la lámina, en vez del
 *  zigzag de nodos; el detalle es la tarjeta de «Detalle de habilidad». */
export function ProgressMap({ modules, lang, dueIds, risen, onLesson, onPractice, onReview }: ProgressMapProps) {
  const { t } = useTranslation();
  const ordered = [...modules].sort((a, b) => a.order - b.order);
  const [selected, setSelected] = useState<string | null>(() => firstOpen(ordered));
  const name = (x: { name_es: string; name_en: string }) => (lang === 'es' ? x.name_es : x.name_en);
  const current = ordered.flatMap((m) => (m.status === 'locked' ? [] : m.skills)).find((s) => s.skill_id === selected);

  return (
    <div className={styles.path}>
      {/* Una sola región viva, siempre montada: la del detalle se montaba de
          nuevo al cambiar de módulo y los lectores no suelen anunciar una región
          recién creada (verificador §7 de 47.4). */}
      <p className={styles.srOnly} aria-live="polite" data-testid="path-announce">
        {current ? `${name(current)}: ${current.attempts > 0 ? t('bands.evidence', { answers: current.attempts, correct: current.correct_count }) : t('producto:path.noAnswers')}` : ''}
      </p>
      {ordered.map((m) => {
        const locked = m.status === 'locked';
        const prerequisite = ordered.find((p) => p.id === m.prerequisite_id);
        const mastered = m.skills.filter((s) => s.mastered).length;
        // Bloqueado, el tramo es solo su cabecera: con todos los nodos de los
        // módulos cerrados el camino medía 8.300 px a 390 de ancho.
        const sub = locked
          ? `${prerequisite ? t('tracks.unlockWith', { name: name(prerequisite) }) : t('tracks.lockNote')} · ${m.skills.length} ${t('tracks.skills')}`
          : t('tracks.moduleMastered', { mastered, total: m.skills.length });
        const open = m.skills.find((s) => s.skill_id === selected);
        const headId = `path-${m.id}`;
        return (
          <section key={m.id} className={styles.module} data-status={m.status} aria-labelledby={headId}>
            <header className={styles.head}>
              <span className={styles.step} aria-hidden="true">{m.status === 'completed' ? '✓' : locked ? <LockIcon /> : m.order}</span>
              <span className={styles.headText}>
                <h3 id={headId} className={styles.name}>{name(m)}</h3>
                <span className={styles.sub}>{sub}</span>
              </span>
            </header>
            {!locked && (
              <ol className={styles.nodes}>
                {m.skills.map((s) => {
                  return (
                    <li
                      key={s.skill_id}
                      className={styles.slot}
                      data-fx={risen.has(s.skill_id) ? 'band-up' : undefined}
                    >
                      <SkillNode
                        name={name(s)}
                        band={bandForSkill(s)}
                        fresh={s.attempts === 0}
                        due={dueIds.has(s.skill_id)}
                        pressed={selected === s.skill_id}
                        onClick={() => setSelected(s.skill_id)}
                      />
                    </li>
                  );
                })}
              </ol>
            )}
            {open && !locked && (
              <SkillDetail
                skill={open}
                name={name(open)}
                due={dueIds.has(open.skill_id)}
                onLesson={onLesson}
                onPractice={onPractice}
                onReview={onReview}
              />
            )}
          </section>
        );
      })}
    </div>
  );
}

function SkillDetail({ skill: s, name, due, onLesson, onPractice, onReview }: {
  skill: CurriculumSkill;
  name: string;
  due: boolean;
  onLesson: (skillId: string) => void;
  onPractice: (skillId: string) => void;
  onReview: (skillId: string) => void;
}) {
  const { t } = useTranslation();
  // 32.4 / 43.5: el backend responde `needs_lesson` si no se vio la lección
  // (o no se desbloqueó la práctica): el botón lo dice antes de pulsarlo.
  const practicable = canPractice(s);
  return (
    <div className={styles.detail} data-testid="path-detail">
      <div className={styles.detailHead}>
        <span className={styles.detailIcon} aria-hidden="true">
          <GameIcon name={s.attempts > 0 && bandForSkill(s) === 'strong' ? 'estrella' : 'libro'} size={40} />
        </span>
        <p className={styles.detailTitle}>
          <strong className={styles.detailName}>{name}</strong>
          {s.attempts > 0 && <BandChip band={bandForSkill(s)} />}
        </p>
      </div>
      <p className={styles.evidence}>
        {/* ADR-80: la marca de evidencia, la misma pieza que en Hoy y Preparación. */}
        {s.attempts > 0 && <EvidenceMarks attempts={s.attempts} correct={s.correct_count} practice={s.practice_attempts} band={bandForSkill(s)} />}
        {s.attempts > 0
          ? t('bands.evidence', { answers: s.attempts, correct: s.correct_count })
          : t('producto:path.noAnswers')}
      </p>
      <div className={styles.actions}>
        <Button type="button" variant="secondary" onClick={() => onLesson(s.skill_id)}>
          <span aria-hidden="true">▷ </span>{t('producto:path.lesson')}
        </Button>
        {/* 53.5: Practicar es la píldora cian de la lámina (antes, el verde de ADR-72). */}
        <Button type="button" disabled={!practicable} onClick={() => onPractice(s.skill_id)}>
          {t('producto:path.practice')}
        </Button>
        {due && (
          <Button type="button" onClick={() => onReview(s.skill_id)}>
            {t('producto:path.review')}
          </Button>
        )}
      </div>
      {!practicable && <p className={styles.note}>{t('producto:path.needsLesson')}</p>}
    </div>
  );
}

function LockIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round">
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V7a4 4 0 0 1 8 0v4" />
    </svg>
  );
}
