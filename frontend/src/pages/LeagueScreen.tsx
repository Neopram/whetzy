import { Fragment, useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { Surface } from '../components/common/Surface';
import { Avatar } from '../components/common/Avatar';
import { Podium } from '../components/common/Podium';
import { RankingTabs } from '../components/layout/RankingTabs';
import { useApi } from '../hooks/useApi';
import { ApiError, league as leagueApi, type LeagueStandingsResponse } from '../services/api';
import styles from './LeagueScreen.module.css';
import { listItemVariants, listVariants } from '../lib/motion';
import { GameIcon, type GameIconName } from '../components/common/AppIcon';
import { DecorPiece } from '../components/common/NeonArt';
import { Loading } from '../components/common/Loading';
import { staggerFor } from '../components/common/Stagger';
import { Button } from '../components/common/Button';
import { emit as emitFx } from '../lib/feedbackFx';
import { useAppStore } from '../stores/useAppStore';
import { useStillMotion } from '../lib/useStillMotion';
import { ReportUserSheet } from '../components/social/ReportUserSheet';
import { ModerationButton } from '../components/social/ModerationButton';

const TIER_META: Record<string, { icon: GameIconName }> = {
  bronze: { icon: 'bronce' }, silver: { icon: 'plata' }, gold: { icon: 'oro' },
  platinum: { icon: 'gema' }, diamond: { icon: 'corona' },
};

export function LeagueScreen() {
  const { t, i18n } = useTranslation();
  const reduce = useStillMotion();
  // 404 = el servidor no tiene ligas sembradas: no hay liga, no es un fallo.
  // Antes cualquier error (red, 500) decía «la liga se activará cuando ganes
  // XP», que no era verdad en ninguno de los dos casos.
  const fetched = useApi(
    () => leagueApi.current().catch((e: unknown) => {
      if (e instanceof ApiError && e.status === 404) return null;
      throw e;
    }),
    [],
  );
  // Tras cambiar la participación manda la respuesta del PUT, sin recargar.
  const [override, setOverride] = useState<LeagueStandingsResponse | null>(null);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(false);
  // App Store 1.2: a quién se reporta o bloquea, y quién ya no se ve tras
  // bloquearlo (el servidor deja de mandarlo en la próxima carga).
  const [target, setTarget] = useState<{ id: string; name: string } | null>(null);
  const [hidden, setHidden] = useState<ReadonlySet<string>>(new Set());
  const data = override ?? fetched.data;
  const { loading, error } = fetched;
  const userId = useAppStore((s) => s.user.id);
  const movement = data?.last_week_movement;
  // 47.6 (ADR-72): haber subido de liga suena una vez por semana; bajar, no.
  // Sin almacenamiento, el ref lo limita a una vez por montaje: el efecto se
  // repetía con cada `data` nuevo (al cambiar la participación, verificador §7).
  const playedFor = useRef<string | null>(null);
  const weekStart = data?.week_start;
  useEffect(() => {
    if (movement !== 'promoted' || !weekStart) return;
    const key = `whetzy_fx_league_${userId}_${weekStart}`;
    if (playedFor.current === key) return;
    playedFor.current = key;
    try {
      if (localStorage.getItem(key)) return;
      localStorage.setItem(key, '1');
    } catch { /* sin almacenamiento: suena una vez por montaje */ }
    emitFx({ type: 'league_move' });
  }, [movement, weekStart, userId]);

  async function toggleParticipation(next: boolean) {
    setSaving(true);
    setSaveError(false);
    try {
      setOverride(await leagueApi.setParticipation(next));
    } catch {
      setSaveError(true);
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <div className={styles.screen}><RankingTabs /><Loading label={t('league.loading')} shape="list" /></div>;
  if (error) {
    return (
      <div className={styles.screen}>
        <RankingTabs />
        <p className={styles.loading} role="alert">{t('league.loadError')}</p>
        <Button type="button" variant="ghost" className={styles.retry} onClick={fetched.reload}>{t('league.retry')}</Button>
      </div>
    );
  }
  if (!data) return <div className={styles.screen}><RankingTabs /><p className={styles.loading}>{t('league.notOpen')}</p></div>;

  const tier = TIER_META[data.league.tier] ?? { icon: 'trofeo' as const };
  // `data.league.name` is a Spanish-only internal label ("Bronce", "Platino"),
  // so rendering it directly showed "League Platino" to English users. The
  // tier key is language-neutral, so the display name comes from i18n; the
  // server name is only a fallback for a tier the client doesn't know yet.
  const leagueName = i18n.exists(`league.tiers.${data.league.tier}`)
    ? t(`league.tiers.${data.league.tier}`)
    : data.league.name;
  const standings = data.standings.filter((p) => !hidden.has(p.user_id));
  const top3 = standings.slice(0, 3);
  // 53.18: la pieza de foco es el podio si estás en él; si no, tu fila.
  const youOnPodium = top3.some((p) => p.is_current_user);
  // 46.13: podio y filas entran escalonados; la ▲ late una vez. El ascenso lo
  // aplica el servidor al abrir la semana (2026-10-21) y se anuncia arriba (47.6).
  const stagger = reduce
    ? {}
    : { 'data-enter': 'stagger', variants: listVariants, initial: 'initial', animate: 'animate' } as const;
  const rest = standings.slice(3);
  // 47.6: una liga no tiene tope de miembros; con 0,055 s fijos entre filas, la
  // 260.ª aparecía a los 14 s. Las filas recortan el total, como el catálogo.
  const rowsStagger = reduce
    ? {}
    : {
        ...stagger,
        variants: { ...listVariants, animate: { transition: { staggerChildren: staggerFor(rest.length), delayChildren: 0.04 } } },
      };

  return (
    <div className={styles.screen}>
      <RankingTabs />
      {/* 52.3.7 (ADR-82): cabecera a la izquierda; el interruptor, en su fila de tono 1. */}
      <div className={styles.leagueHeader}>
        {/* 53.18 (lenguaje neón): la liga en su baldosa de icono. */}
        <span className={styles.leagueIcon}><GameIcon name={tier.icon} size={76} /></span>
        <div className={styles.leagueTitle}>
          <h1 className={styles.leagueName}>{t('league.league')} {leagueName}</h1>
          {/* Las zonas las pone el servidor (0 con menos de 10 miembros): las reglas dicen esas. */}
          {data.participating && (
            <p className={styles.leagueInfo}>
              {data.promotion_zone > 0
                ? t('league.rules', { up: data.promotion_zone, down: data.demotion_zone })
                : t('league.rulesSmall')}
            </p>
          )}
        </div>
        {/* 53.18: la pieza 3D de la pantalla, arriba a la derecha de la cabecera. */}
        <DecorPiece name="escudo_medalla" size={112} className={styles.piece} />
      </div>
      <div className={styles.optBlock}>
        <label className={styles.optToggle}>
          <input
            type="checkbox"
            role="switch"
            checked={data.participating}
            disabled={saving}
            onChange={(e) => toggleParticipation(e.target.checked)}
          />
          <span>{t('league.participate')}</span>
        </label>
        <p className={styles.optNote}>{t('league.optionalNote')}</p>
        {saveError && <p className={styles.optNote} role="alert">{t('league.participationError')}</p>}
      </div>

      {(movement === 'promoted' || movement === 'demoted') && (
        <p className={`${styles.moved} ${movement === 'promoted' ? styles.movedUp : ''}`} role="status" data-testid="league-moved">
          {movement === 'promoted' && <GameIcon name="trofeo" size={24} />}
          {t(movement === 'promoted' ? 'producto:leagueMove.up' : 'producto:leagueMove.down')}
        </p>
      )}

      {!data.participating && (
        <Surface>
          <p className={styles.loading}>{t('league.optedOut')}</p>
        </Surface>
      )}

      {/* 52.3.7: el podio es la pieza de foco de la pantalla (ADR-82 #3). */}
      {data.participating && top3.length >= 1 && (
        <section className={styles.focus} data-focus={youOnPodium ? 'brand' : undefined}>
          <Podium
            testId="league-podium"
            label={t('producto:leagueMove.podium')}
            motionProps={stagger}
            itemVariants={listItemVariants}
            entries={top3.map((p) => ({
              id: p.user_id,
              name: p.display_name.split(' ')[0],
              emoji: p.avatar_emoji,
              value: `${p.xp_earned.toLocaleString()} XP`,
              you: p.is_current_user,
              action: p.is_current_user
                ? undefined
                : <ModerationButton className={styles.podiumAction} name={p.display_name} onClick={() => setTarget({ id: p.user_id, name: p.display_name })} />,
            }))}
          />
        </section>
      )}

      {data.participating && <div className={styles.rows}>
        {rest.length === 0 && top3.length <= 1 && <p className={styles.loading}>{t('league.soloWeek')}</p>}
        <motion.div data-testid="league-rows" {...rowsStagger}>
        {rest.map((p, i) => {
          // El servidor numera a todos pero no envía a quien está bloqueado: la
          // línea va antes de la primera fila que cruza la frontera, no en un
          // rango exacto que puede faltar (verificador §7 de 47.6).
          const prevRank = i === 0 ? (top3[top3.length - 1]?.rank ?? 0) : rest[i - 1].rank;
          const upEdge = data.promotion_zone;
          const downEdge = data.total_members - data.demotion_zone;
          return (
          <Fragment key={p.user_id}>
          {/* 47.6: dónde acaba el ascenso y dónde empieza el descenso. El
              servidor pone las zonas a 0 por debajo de 10 miembros. */}
          {data.promotion_zone > 0 && prevRank <= upEdge && p.rank > upEdge && (
            <p className={`${styles.zoneLine} ${styles.zoneUp}`} data-testid="zone-line-up">▲ {t('league.promotionZone')}</p>
          )}
          {data.demotion_zone > 0 && prevRank <= downEdge && p.rank > downEdge && (
            <p className={`${styles.zoneLine} ${styles.zoneDown}`} data-testid="zone-line-down">▼ {t('league.demotionZone')}</p>
          )}
          <motion.div
            className={`${styles.row} ${p.is_current_user ? styles.rowUser : ''}`}
            // 53.18 (lenguaje neón): fuera del podio, tu fila es la pieza de foco (una sola por pantalla).
            data-focus={p.is_current_user && !youOnPodium ? 'brand' : undefined}
            aria-current={p.is_current_user ? 'true' : undefined}
            variants={listItemVariants}
          >
            <span className={styles.rowRank}>{p.rank}</span>
            <Avatar name={p.display_name} emoji={p.avatar_emoji} size="sm" />
            <span className={styles.rowName}>{p.display_name}{p.is_current_user ? ` (${t('league.you')})` : ''}</span>
            {data.promotion_zone > 0 && p.rank <= data.promotion_zone && (
              <motion.span
                className={styles.rowPromo}
                data-fx={reduce ? undefined : 'pulse-once'}
                animate={reduce ? undefined : { scale: [1, 1.3, 1] }}
                transition={{ duration: 0.4, delay: 0.5 }}
                role="img"
                aria-label={t('league.promotionZone')}
              >▲</motion.span>
            )}
            {/* Con nombre: el lector decía «triángulo negro hacia abajo» (34.6). */}
            {data.demotion_zone > 0 && p.rank > data.total_members - data.demotion_zone && (
              <span className={styles.rowDemote} role="img" aria-label={t('league.demotionZone')}>▼</span>
            )}
            <span className={styles.rowXp}>{p.xp_earned.toLocaleString()} XP</span>
            {/* 52.3.7: el «⋯» en una columna fija de 44 px; en tu fila, el hueco. */}
            {p.is_current_user
              ? <span className={styles.modGap} aria-hidden="true" />
              : <ModerationButton name={p.display_name} onClick={() => setTarget({ id: p.user_id, name: p.display_name })} />}
          </motion.div>
          </Fragment>
          );
        })}
        </motion.div>
      </div>}
      <ReportUserSheet
        key={target?.id ?? 'none'}
        open={target !== null}
        user={target ?? { id: '', name: '' }}
        context="league"
        onClose={() => setTarget(null)}
        onBlocked={(id) => setHidden((h) => new Set(h).add(id))}
      />
    </div>
  );
}
