import { useEffect, useState } from 'react';
import { useStillMotion } from '../lib/useStillMotion';
import { XP_PER_LEVEL, xpIntoLevel } from '../lib/level';
import { useTranslation } from 'react-i18next';
import { useAppStore } from '../stores/useAppStore';
import { Button } from '../components/common/Button';
import btn from '../components/common/Button.module.css';
import { Card } from '../components/common/Card';
import { GameIcon } from '../components/common/AppIcon';
import { DecorPiece } from '../components/common/NeonArt';
import { TwoFactorSettings } from '../components/profile/TwoFactorSettings';
import { BlockedUsers } from '../components/profile/BlockedUsers';
import { HelpContact } from '../components/profile/HelpContact';
import { ProgressBar } from '../components/common/ProgressBar';
import { useApi } from '../hooks/useApi';
import { usePushNotifications } from '../hooks/usePushNotifications';
import { auth, billing, content, gamification, pushPreferences } from '../services/api';
import { getStoredTheme, toggleTheme, type Theme } from '../theme';
import { canSell, purchaseHref } from '../lib/billing';
import { preview } from '../lib/feedbackFx';
import { badgeMoments } from '../lib/homeMoments';
import { StaggerItem, StaggerList } from '../components/common/Stagger';
import styles from './ProfileScreen.module.css';
import { Loading } from '../components/common/Loading';
import { ErrorState } from '../components/common/ErrorState';

// Los enlaces de compra llevan el aspecto del Button común (serie 34).
const LINK_PRIMARY = `${btn.btn} ${btn.primary} ${btn.md} ${btn.full}`;
const LINK_SECONDARY = `${btn.btn} ${btn.secondary} ${btn.md} ${btn.full}`;

export function ProfileScreen() {
  const user = useAppStore((s) => s.user);
  const language = useAppStore((s) => s.user.language);
  const setScreen = useAppStore((s) => s.setScreen);
  const setLanguage = useAppStore((s) => s.setLanguage);
  const updateUser = useAppStore((s) => s.updateUser);
  const aiExplanations = useAppStore((s) => s.aiExplanations);
  const toggleAiExplanations = useAppStore((s) => s.toggleAiExplanations);
  const soundEnabled = useAppStore((s) => s.soundEnabled);
  const toggleSound = useAppStore((s) => s.toggleSound);
  const hapticEnabled = useAppStore((s) => s.hapticEnabled);
  const toggleHaptic = useAppStore((s) => s.toggleHaptic);
  const signOut = useAppStore((s) => s.signOut);
  const [theme, setTheme] = useState<Theme>(getStoredTheme());
  const { t, i18n: i18nInst } = useTranslation();

  const badges = useApi(() => gamification.badges(), []);
  // 46.15 D: la insignia ganada desde la última visita brilla una vez.
  const reduceMotion = useStillMotion();
  const [newBadges, setNewBadges] = useState<ReadonlySet<string>>(new Set());
  useEffect(() => {
    if (!badges.data) return;
    setNewBadges(new Set(badgeMoments(user.id, badges.data.map((b) => b.badge.id))));
  }, [badges.data, user.id]);
  // 43.4 (D5): la ruta activa también se cambia desde Yo.
  const activeTrackId = useAppStore((s) => s.activeTrackId);
  const browseTracks = useAppStore((s) => s.browseTracks);
  const tracksList = useApi(() => content.tracks(), []);
  const activeTrack = tracksList.data?.find((tr) => tr.id === activeTrackId);
  // Solo quien paga por la web (Paddle) cancela aquí; App Store y Google Play
  // se cancelan desde la tienda.
  const subscription = useApi(
    () => (user.isPremium ? billing.subscription() : Promise.resolve(null)),
    [user.isPremium],
  );
  // 40.9: el plan anual solo se ofrece si el dueño encendió `ANNUAL_PLAN_ENABLED`
  // y puso el id de precio — `prices.plus_annual`/`pro_annual` vienen null si no.
  const paddleCfg = useApi(
    () => (user.isPremium ? Promise.resolve(null) : billing.paddleConfig()),
    [user.isPremium],
  );
  const [exportState, setExportState] = useState<'idle' | 'busy' | 'error'>('idle');
  const exportData = async () => {
    setExportState('busy');
    try {
      const data = await auth.exportData();
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
      );
      const a = document.createElement('a');
      a.href = url;
      a.download = `whetzy-${user.username}-datos.json`;
      a.click();
      URL.revokeObjectURL(url);
      setExportState('idle');
    } catch {
      setExportState('error');
    }
  };
  const [cancelState, setCancelState] = useState<'idle' | 'confirm' | 'busy' | 'done' | 'error'>('idle');

  // Se aplica al momento y se deshace si el servidor falla: un interruptor
  // que miente sobre la baja es peor que uno lento.
  async function handleMarketingToggle() {
    const next = !user.marketingEmails;
    updateUser({ marketingEmails: next });
    try {
      await auth.setMarketingEmails(next);
    } catch {
      updateUser({ marketingEmails: !next });
    }
  }

  // 24.8: igual que el de ofertas: se aplica al momento y se deshace si falla.
  async function handlePublicProfileToggle() {
    const next = !user.publicProfileOptIn;
    updateUser({ publicProfileOptIn: next });
    try {
      await auth.updateMe({ public_profile_opt_in: next });
    } catch {
      updateUser({ publicProfileOptIn: !next });
    }
  }

  async function handleCancel() {
    setCancelState('busy');
    try {
      await billing.cancelPaddle();
      setCancelState('done');
    } catch {
      setCancelState('error');
    }
  }
  const earnedIds = new Set((badges.data ?? []).map((b) => b.badge.id));
  const push = usePushNotifications();
  const [streakPushOn, setStreakPushOn] = useState(false);
  const [streakPushLoading, setStreakPushLoading] = useState(true);
  const [streakPushSaving, setStreakPushSaving] = useState(false);
  const [streakPushError, setStreakPushError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setStreakPushLoading(true);
    pushPreferences.get()
      .then((preferences) => {
        if (!cancelled) {
          setStreakPushOn(preferences.push_streak_enabled);
          setStreakPushError(false);
        }
      })
      .catch(() => {
        if (!cancelled) setStreakPushError(true);
      })
      .finally(() => {
        if (!cancelled) setStreakPushLoading(false);
      });
    return () => { cancelled = true; };
  }, []);

  async function handleStreakPushToggle() {
    if (streakPushLoading || streakPushSaving || streakPushError) return;
    const next = !streakPushOn;
    setStreakPushSaving(true);
    try {
      if (next) {
        const subscribed = await push.subscribe();
        if (!subscribed) throw new Error('push_subscription_failed');
      }
      // When disabling, delete the remote/browser subscription first. If that
      // fails, keep the server preference enabled so the user can retry safely.
      if (!next) await push.unsubscribe();
      const saved = await pushPreferences.update(next);
      setStreakPushOn(saved.push_streak_enabled);
      setStreakPushError(false);
    } catch {
      // The visible preference changes only after the backend confirms it.
      // If enabling failed after browser subscription, clean up best-effort.
      if (next) {
        try {
          await push.unsubscribe();
        } catch {
          // The server preference has not been enabled; retain the local
          // subscription so a later retry can reconcile it safely.
        }
      }
      setStreakPushError(true);
    } finally {
      setStreakPushSaving(false);
    }
  }

  function handleLangChange(lang: 'es' | 'en') {
    setLanguage(lang);
    updateUser({ language: lang });
    void auth.updateMe({ language: lang }).catch(() => { /* sin red: se reintenta al volver a cambiarlo */ });
    void i18nInst.changeLanguage(lang);
  }
  // 43.3 (D2): las horas por semana salieron del onboarding y viven aquí.
  function handleWeeklyTime(value: number) {
    updateUser({ weeklyTime: value });
    void auth.updateMe({ onboarding_weekly_time: value }).catch(() => { /* sin red: se reintenta al volver a cambiarlo */ });
  }


  const allBadges = badges.data ?? [];

  // La dirección la decide el dueño (frontend/.env.production); sin ella no hay botón.
  const feedbackEmail = import.meta.env.VITE_FEEDBACK_EMAIL as string | undefined;
  const feedbackHref = feedbackEmail
    ? `mailto:${feedbackEmail}?${new URLSearchParams({
        subject: t('profile.feedbackSubject'),
        body: t('profile.feedbackBody', { username: user.username }),
      }).toString().replace(/\+/g, '%20')}`
    : null;

  return (
    <div className={styles.screen}>
      {/* 52.3.6: avatar, nombre y nivel, la pieza de foco del perfil. */}
      <div className={styles.profileHeader} data-focus="brand">
        {/* 53.18 (lenguaje neón): avatar en baldosa, nombre a 40 px y la pieza 3D a la derecha. */}
        <div className={styles.identity}>
          <div className={styles.avatar}>{user.avatarEmoji}</div>
          <div className={styles.who}>
            <h1 className={styles.name}>{user.displayName}</h1>
            <p className={styles.username}>@{user.username}</p>
          </div>
          <DecorPiece name="trio_cubos" size={104} className={styles.headArt} />
        </div>
        <div className={styles.levelWrap}>
          <span className={styles.levelBadge}>{t('profile.level')} {user.level}</span>
          <div className={styles.xpBar}>
            <ProgressBar value={xpIntoLevel(user.totalXp)} max={XP_PER_LEVEL} label={t('a11y.progressXp')} color="var(--le-cta-bg)" height={8} />
            <span className={styles.xpText}>{user.totalXp.toLocaleString()} XP · {t('profile.nextLevel')} {XP_PER_LEVEL - xpIntoLevel(user.totalXp)} XP</span>
          </div>
        </div>
      </div>

      <div className={styles.statsRow}>
        <div className={styles.statBox}><GameIcon name="racha" size={40} /><span className={styles.statVal}>{user.currentStreak}</span><span className={styles.statLabel}>{t('profile.streak')}</span></div>
        <div className={styles.statBox}><GameIcon name="trofeo" size={40} /><span className={styles.statVal}>{user.maxStreak}</span><span className={styles.statLabel}>{t('profile.best')}</span></div>
        <div className={styles.statBox}><GameIcon name="rayo" size={40} /><span className={styles.statVal}>{user.totalXp.toLocaleString()}</span><span className={styles.statLabel}>{t('profile.totalXp')}</span></div>
      </div>

      {/* 52.3.6 (ADR-82): los logros, antes que la venta de Pro. */}
      <Card>
        <div className={styles.cardHeader}>
          <h2 className={styles.cardTitle}>{t('profile.badges')}</h2>
          <span className={styles.badgeCount}>{earnedIds.size}</span>
        </div>
        {badges.loading && <Loading label={t('profile.loading')} shape="line" />}
        {/* Revisión de UI del 2026-10-23: un fallo de red salía como «sin insignias». */}
        {badges.error !== null && <ErrorState message={t('common.loadError')} onRetry={badges.reload} />}
        {!badges.loading && badges.error === null && allBadges.length === 0 && (
          <p className={styles.muted}>{t('profile.noBadges')}</p>
        )}
        <StaggerList as="div" className={styles.achievements} data-testid="badges-grid">
          {allBadges.map((b) => {
            const fresh = newBadges.has(b.badge.id) && !reduceMotion;
            return (
              <StaggerItem
                as="div"
                key={b.badge.id}
                className={fresh ? `${styles.achievement} ${styles.achievementNew}` : styles.achievement}
                data-fx={fresh ? 'new' : undefined}
              >
                <span className={styles.achIcon}>{b.badge.icon}</span>
                <span className={styles.achName}>{language === 'es' ? b.badge.name_es : b.badge.name_en}</span>
              </StaggerItem>
            );
          })}
        </StaggerList>
      </Card>

      {/* ADR-77: en la app nativa no se vende hasta tener el pago de la tienda. */}
      {!user.isPremium && canSell() && (
        <Card className={styles.proCard}>
          <h2 className={styles.proTitle}>Whetzy Pro</h2>
          <p className={styles.proDesc}>{t('profile.proDesc')}</p>
          <div className={styles.proActions}>
            <a className={LINK_PRIMARY} href={purchaseHref('plus') ?? undefined}>{t('profile.proBuy')}</a>
            <a className={LINK_SECONDARY} href={purchaseHref('pro') ?? undefined}>{t('profile.proMaxBuy')}</a>
          </div>
          {paddleCfg.data?.prices.plus_annual && (
            <div className={styles.proActions}>
              <a className={LINK_PRIMARY} href={purchaseHref('plus_annual') ?? undefined}>{t('profile.proBuyAnnual')}</a>
              {paddleCfg.data.prices.pro_annual && (
                <a className={LINK_SECONDARY} href={purchaseHref('pro_annual') ?? undefined}>{t('profile.proMaxBuyAnnual')}</a>
              )}
            </div>
          )}
        </Card>
      )}

      {user.grantedTier && user.grantedUntil && (
        <Card className={styles.proCard}>
          <p className={styles.proDesc}>
            {t('profile.grantedPlan', {
              plan: user.grantedTier === 'pro' ? 'Pro Max' : 'Pro',
              date: new Date(user.grantedUntil).toLocaleDateString(i18nInst.language, { day: 'numeric', month: 'long', year: 'numeric' }),
            })}
          </p>
        </Card>
      )}

      {user.isPremium && subscription.data?.subscription_provider === 'paddle' && (
        <Card>
          <h2 className={styles.cardTitle}>{t('profile.subscriptionTitle')}</h2>
          {subscription.data.subscription_status === 'canceled' || cancelState === 'done' ? (
            <p className={styles.muted}>{t('profile.cancelDone')}</p>
          ) : cancelState === 'confirm' || cancelState === 'busy' ? (
            <>
              <p className={styles.muted}>{t('profile.cancelConfirm')}</p>
              <div className={styles.proActions}>
                <Button type="button" variant="danger" full disabled={cancelState === 'busy'} onClick={() => void handleCancel()}>
                  {t('profile.cancelYes')}
                </Button>
                <Button type="button" variant="ghost" full disabled={cancelState === 'busy'} onClick={() => setCancelState('idle')}>
                  {t('profile.cancelNo')}
                </Button>
              </div>
            </>
          ) : (
            <>
              {cancelState === 'error' && <p className={styles.muted} role="alert">{t('profile.cancelError')}</p>}
              <Button type="button" variant="ghost" full onClick={() => setCancelState('confirm')}>
                {t('profile.cancel')}
              </Button>
            </>
          )}
        </Card>
      )}

      {/* 53.18: las filas son las tarjetas; el grupo ya no lleva otra tarjeta alrededor. */}
      <section className={styles.group}>
        <h2 className={styles.cardTitle}>{t('profile.explore')}</h2>
        <div className={styles.settings}>
          {feedbackHref && (
            <a className={styles.setting} href={feedbackHref}>
              <span className={styles.settingLabel}>{t('profile.feedback')}</span>
              <span className={styles.chev} aria-hidden="true">›</span>
            </a>
          )}
          <button
            type="button"
            className={styles.setting}
            onClick={() => setScreen('stats')}
          >
            <span className={styles.settingLabel}>{t('nav.stats')}</span>
            <span className={styles.chev} aria-hidden="true">›</span>
          </button>
          <button
            type="button"
            className={styles.setting}
            onClick={() => setScreen('wallet')}
          >
            <span className={styles.settingLabel}>{t('wallet.title')}</span>
            <span className={styles.chev} aria-hidden="true">›</span>
          </button>
          <button
            type="button"
            className={styles.setting}
            onClick={() => setScreen('marketplace')}
          >
            <span className={styles.settingLabel}>{t('profile.goCatalog')}</span>
            <span className={styles.chev} aria-hidden="true">›</span>
          </button>
          {/* «Instructor» es para creadores, no para suscripciones regulares
              (dueño, 2026-10-16); «Admin», solo para el dueño (#202). */}
          {user.canCreateCourses && (
            <button
              type="button"
              className={styles.setting}
              onClick={() => setScreen('instructor')}
            >
              <span className={styles.settingLabel}>{t('profile.goInstructor')}</span>
              <span className={styles.chev} aria-hidden="true">›</span>
            </button>
          )}
          {user.isOwner && (
            <button
              type="button"
              className={styles.setting}
              onClick={() => setScreen('admin')}
            >
              <span className={styles.settingLabel}>{t('profile.goAdmin')}</span>
              <span className={styles.chev} aria-hidden="true">›</span>
            </button>
          )}
        </div>
      </section>

      <section className={styles.group}>
        <h2 className={styles.cardTitle}>{t('profile.settings')}</h2>
        <div className={styles.settings}>
          <div className={styles.setting}>
            <span className={styles.settingLabel}>{t('profile.langLabel')}</span>
            <div className={styles.langToggle}>
              <button type="button" aria-pressed={language === 'es'} className={`${styles.langBtn} ${language === 'es' ? styles.langActive : ''}`} onClick={() => handleLangChange('es')}>ES</button>
              <button type="button" aria-pressed={language === 'en'} className={`${styles.langBtn} ${language === 'en' ? styles.langActive : ''}`} onClick={() => handleLangChange('en')}>EN</button>
            </div>
          </div>
          <div className={styles.setting}>
            <span className={styles.settingLabel}>
              {t('profile.activeTrack')}
              {': '}
              <strong data-testid="profile-active-track">
                {activeTrack ? (language === 'es' ? activeTrack.name_es : activeTrack.name_en) : (activeTrackId ?? t('profile.noActiveTrack'))}
              </strong>
            </span>
            <button
              type="button"
              className={styles.langBtn}
              onClick={browseTracks}
            >
              {activeTrackId ? t('profile.changeTrack') : t('profile.chooseTrack')}
            </button>
          </div>
          <div className={styles.setting}>
            <span className={styles.settingLabel} id="weekly-time-label">{t('profile.weeklyTime')}</span>
            <div className={styles.langToggle} role="group" aria-labelledby="weekly-time-label">
              {[0, 1, 2].map((v) => (
                <button key={v} type="button" aria-pressed={user.weeklyTime === v} className={`${styles.langBtn} ${user.weeklyTime === v ? styles.langActive : ''}`} onClick={() => handleWeeklyTime(v)}>
                  {t(`profile.weeklyTimeOptions.${v}`)}
                </button>
              ))}
            </div>
          </div>
          <div className={styles.setting}>
            <span className={styles.settingLabel}>{t('profile.darkMode')}</span>
            <button type="button" className={`${styles.toggle} ${theme === 'dark' ? styles.toggleOn : ''}`} onClick={() => setTheme(toggleTheme())} role="switch" aria-checked={theme === 'dark'} aria-label={t('profile.darkMode')}>
              <span className={styles.track}><span className={styles.toggleThumb} /></span>
            </button>
          </div>
          <div className={styles.setting}>
            <span className={styles.settingLabel}>{t('profile.aiExplanations')}</span>
            <button
              className={`${styles.toggle} ${aiExplanations ? styles.toggleOn : ''}`}
              type="button"
              onClick={toggleAiExplanations}
              role="switch"
              aria-checked={aiExplanations}
              aria-label={t('profile.aiExplanations')}
            >
              <span className={styles.track}><span className={styles.toggleThumb} /></span>
            </button>
          </div>
          <div className={styles.setting}>
            <span className={styles.settingLabel}>{t('producto:fx.sound')}</span>
            <button
              className={`${styles.toggle} ${soundEnabled ? styles.toggleOn : ''}`}
              type="button"
              onClick={() => { toggleSound(); preview('sound'); }}
              role="switch"
              aria-checked={soundEnabled}
              aria-label={t('producto:fx.sound')}
            >
              <span className={styles.track}><span className={styles.toggleThumb} /></span>
            </button>
          </div>
          <div className={styles.setting}>
            <span className={styles.settingLabel}>{t('producto:fx.haptics')}</span>
            <button
              className={`${styles.toggle} ${hapticEnabled ? styles.toggleOn : ''}`}
              type="button"
              onClick={() => { toggleHaptic(); preview('haptic'); }}
              role="switch"
              aria-checked={hapticEnabled}
              aria-label={t('producto:fx.haptics')}
            >
              <span className={styles.track}><span className={styles.toggleThumb} /></span>
            </button>
          </div>
          <div className={styles.setting}>
            <span className={styles.settingLabel}>{t('profile.marketingEmails')}</span>
            <button
              className={`${styles.toggle} ${user.marketingEmails ? styles.toggleOn : ''}`}
              type="button"
              onClick={() => void handleMarketingToggle()}
              role="switch"
              aria-checked={user.marketingEmails}
              aria-label={t('profile.marketingEmails')}
            >
              <span className={styles.track}><span className={styles.toggleThumb} /></span>
            </button>
          </div>
          {user.publicProfilesEnabled && (
            <div className={styles.setting}>
              <div>
                <span className={styles.settingLabel}>{t('profile.publicProfile')}</span>
                <p className={styles.settingHint} id="public-profile-hint">{t('profile.publicProfileHint', { handle: user.username })}</p>
              </div>
              <button
                className={`${styles.toggle} ${user.publicProfileOptIn ? styles.toggleOn : ''}`}
                type="button"
                onClick={() => void handlePublicProfileToggle()}
                role="switch"
                aria-checked={user.publicProfileOptIn}
                aria-label={t('profile.publicProfile')}
                aria-describedby="public-profile-hint"
              >
                <span className={styles.track}><span className={styles.toggleThumb} /></span>
              </button>
            </div>
          )}
          {push.supported && (
            <div className={styles.setting}>
              <span className={styles.settingLabel}>{t('profile.streakReminders')}</span>
              <button
                className={`${styles.toggle} ${streakPushOn ? styles.toggleOn : ''}`}
                type="button"
                onClick={handleStreakPushToggle}
                role="switch"
                aria-checked={streakPushOn}
                aria-label={t('profile.streakReminders')}
                aria-busy={streakPushLoading || streakPushSaving}
                disabled={streakPushLoading || streakPushSaving || streakPushError}
              >
                <span className={styles.track}><span className={styles.toggleThumb} /></span>
              </button>
              {streakPushLoading && <p className={styles.settingHint}>{t('profile.pushPrefsLoading')}</p>}
              {streakPushError && <p className={styles.settingHint} role="alert">{t('profile.pushPrefsError')}</p>}
            </div>
          )}
          <TwoFactorSettings />
          {/* App Store 1.2: deshacer un bloqueo y escribir al soporte, sin salir de la app. */}
          <BlockedUsers />
          <HelpContact />
        </div>
      </section>

      <Button type="button" variant="ghost" full onClick={signOut}>{t('profile.signOut')}</Button>

      <div className={styles.legalLinks}>
        <a href="/privacy" className={styles.legalLink}>{t('profile.privacy')}</a>
        <span className={styles.legalSep}>·</span>
        <a href="/terms" className={styles.legalLink}>{t('profile.terms')}</a>
        <span className={styles.legalSep}>·</span>
        <button
          type="button"
          className={styles.legalLink}
          onClick={exportData}
          disabled={exportState === 'busy'}
        >
          {exportState === 'busy' ? t('profile.exporting') : t('profile.exportData')}
        </button>
        <span className={styles.legalSep}>·</span>
        <a href="/delete-account" className={styles.deleteLink}>{t('profile.deleteAccount')}</a>
      </div>
      {exportState === 'error' && <p role="alert" className={styles.exportError}>{t('profile.exportError')}</p>}
    </div>
  );
}
