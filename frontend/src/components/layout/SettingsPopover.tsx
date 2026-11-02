import { useEffect, useId, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import { useAppStore } from '../../stores/useAppStore';
import { auth } from '../../services/api';
import { hapticsSupported, preview } from '../../lib/feedbackFx';
import { DEFAULT_FX_LEVEL, effectiveFxLevel, prefersReducedMotion, type FxLevel } from '../../lib/fxLevel';
import { DEFAULT_THEME_PREFERENCE, getThemePreference, setThemePreference, type ThemePreference } from '../../theme';
import styles from './SettingsPopover.module.css';
import { GameIcon } from '../common/AppIcon';
import { Segmented } from '../common/Segmented';
import { Switch } from '../common/Switch';

const THEMES: ThemePreference[] = ['system', 'dark', 'light'];
const LEVELS: FxLevel[] = [0, 1, 2, 3, 4];
const LANGS = ['es', 'en'] as const;

/** 47.3 (ADR-72 #3): los ajustes que cambian cómo se ve y suena la app, a un
 *  toque desde la barra superior y a cualquier ancho. Perfil sigue teniendo
 *  los suyos; estos son los mismos interruptores (mismo store). Ninguno toca
 *  evaluaciones ni puntuaciones: solo presentación.
 *  Secciones: Apariencia, Experiencia visual, Sonido y vibración, Información. */
export function SettingsPopover() {
  const { t, i18n } = useTranslation();
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState<ThemePreference>(getThemePreference());
  const [confirmingReset, setConfirmingReset] = useState(false);
  const panelId = useId();
  const gearRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  // El idioma de la cuenta es el que App.tsx aplica a i18n; `language` del store
  // se queda en su valor por defecto al entrar en otro dispositivo.
  const language = useAppStore((s) => s.user.language);
  const setLanguage = useAppStore((s) => s.setLanguage);
  const updateUser = useAppStore((s) => s.updateUser);
  const fxLevel = useAppStore((s) => s.fxLevel);
  const setFxLevel = useAppStore((s) => s.setFxLevel);
  const soundEnabled = useAppStore((s) => s.soundEnabled);
  const toggleSound = useAppStore((s) => s.toggleSound);
  const hapticEnabled = useAppStore((s) => s.hapticEnabled);
  const toggleHaptic = useAppStore((s) => s.toggleHaptic);
  const signOut = useAppStore((s) => s.signOut);

  useEffect(() => {
    if (!open) { setConfirmingReset(false); return; }
    panelRef.current?.querySelector<HTMLButtonElement>('button')?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { setOpen(false); gearRef.current?.focus(); }
    };
    const onDown = (e: PointerEvent) => {
      const target = e.target as Node;
      if (!panelRef.current?.contains(target) && !gearRef.current?.contains(target)) setOpen(false);
    };
    document.addEventListener('keydown', onKey);
    document.addEventListener('pointerdown', onDown);
    return () => {
      document.removeEventListener('keydown', onKey);
      document.removeEventListener('pointerdown', onDown);
    };
  }, [open]);

  function chooseTheme(pref: ThemePreference) {
    setThemePreference(pref);
    setTheme(pref);
  }

  // El mismo cambio de idioma que Perfil (ProfileScreen, handleLangChange).
  function chooseLanguage(lang: 'es' | 'en') {
    setLanguage(lang);
    updateUser({ language: lang });
    void auth.updateMe({ language: lang }).catch(() => { /* sin red: se reintenta al volver a cambiarlo */ });
    void i18n.changeLanguage(lang);
  }

  // Valores por defecto reales: tema de theme.ts, dial de fxLevel.ts y el
  // estado inicial del store. El idioma no se restaura (es de la cuenta).
  function resetDefaults() {
    const init = useAppStore.getInitialState();
    useAppStore.setState({
      soundEnabled: init.soundEnabled,
      soundChosen: init.soundChosen,
      hapticEnabled: init.hapticEnabled,
    });
    setFxLevel(DEFAULT_FX_LEVEL);
    chooseTheme(DEFAULT_THEME_PREFERENCE);
    setConfirmingReset(false);
  }

  const reduced = prefersReducedMotion();
  const effectiveLevel = effectiveFxLevel(fxLevel, reduced);
  const sectionId = (k: string) => `${panelId}-${k}`;

  return (
    <div className={styles.wrap}>
      <Button
        ref={gearRef}
        type="button"
        variant="ghost"
        size="md"
        iconOnly
        aria-label={t('producto:settings.open')}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((v) => !v)}
      >
        <GameIcon name="ajustes" size={24} />
      </Button>
      {open && (
        <div ref={panelRef} id={panelId} className={styles.panel} role="region" aria-label={t('producto:settings.open')}>
          <section className={styles.section} aria-labelledby={sectionId('appearance')}>
            <h3 id={sectionId('appearance')} className={styles.title}>{t('producto:settings.sections.appearance')}</h3>
            <div className={styles.group}>
              <span id={sectionId('theme')} className={styles.label}>{t('producto:settings.theme')}</span>
              <Segmented
                labelledBy={sectionId('theme')}
                value={theme}
                onChange={chooseTheme}
                options={THEMES.map((th) => ({ value: th, label: t(`producto:settings.themes.${th}`) }))}
              />
            </div>
            <div className={styles.group}>
              <span id={sectionId('lang')} className={styles.label}>{t('producto:settings.language')}</span>
              <Segmented
                labelledBy={sectionId('lang')}
                value={language}
                onChange={chooseLanguage}
                options={LANGS.map((l) => ({ value: l, label: l.toUpperCase() }))}
              />
            </div>
          </section>
          <section className={styles.section} aria-labelledby={sectionId('visual')}>
            <h3 id={sectionId('visual')} className={styles.title}>{t('producto:settings.sections.visual')}</h3>
            <div className={styles.group}>
              <span id={sectionId('fx')} className={styles.label}>{t('producto:settings.fx')}</span>
              <Segmented
                labelledBy={sectionId('fx')}
                value={fxLevel}
                onChange={setFxLevel}
                options={LEVELS.map((n) => ({ value: n, label: String(n), ariaLabel: `${n} · ${t(`producto:settings.fxLevels.${n}`)}` }))}
              />
            </div>
            <p className={styles.note}>
              <strong>{t(`producto:settings.fxLevels.${effectiveLevel}`)}.</strong> {t(`producto:settings.fxDescriptions.${effectiveLevel}`)}
            </p>
            {reduced && <p className={styles.notice} role="note">{t('producto:settings.reducedMotion')}</p>}
          </section>
          <section className={styles.section} aria-labelledby={sectionId('feedback')}>
            <h3 id={sectionId('feedback')} className={styles.title}>{t('producto:settings.sections.feedback')}</h3>
            <Switch
              label={t('producto:fx.sound')}
              on={soundEnabled}
              onToggle={() => { const was = soundEnabled; toggleSound(); if (!was) preview('sound'); }}
            />
            {hapticsSupported() && (
              <Switch
                label={t('producto:fx.haptics')}
                on={hapticEnabled}
                onToggle={() => { const was = hapticEnabled; toggleHaptic(); if (!was) preview('haptic'); }}
              />
            )}
          </section>
          <section className={styles.section} aria-labelledby={sectionId('info')}>
            <h3 id={sectionId('info')} className={styles.title}>{t('producto:settings.sections.info')}</h3>
            <ul className={styles.links}>
              <li><a className={styles.link} href="/landing#faq">{t('producto:settings.info.faq')}</a></li>
              <li><a className={styles.link} href="/privacy">{t('producto:settings.info.privacy')}</a></li>
              <li><a className={styles.link} href="/terms">{t('producto:settings.info.terms')}</a></li>
            </ul>
          </section>
          <div className={styles.footer}>
            <div className={styles.reset}>
              {confirmingReset ? (
                <div role="alertdialog" aria-labelledby={sectionId('resetMsg')} className={styles.confirm}>
                  <p id={sectionId('resetMsg')} className={styles.note}>{t('producto:settings.reset.confirm')}</p>
                  <div className={styles.confirmActions}>
                    <Button type="button" variant="secondary" size="sm" onClick={() => setConfirmingReset(false)}>
                      {t('producto:settings.reset.cancel')}
                    </Button>
                    <Button type="button" variant="primary" size="sm" onClick={resetDefaults}>
                      {t('producto:settings.reset.yes')}
                    </Button>
                  </div>
                </div>
              ) : (
                <Button type="button" variant="secondary" size="sm" full onClick={() => setConfirmingReset(true)}>
                  {t('producto:settings.reset.action')}
                </Button>
              )}
            </div>
            {/* Salir también está aquí (auditoría del 31-10, #385): misma acción y mismo texto que en Perfil. */}
            <Button type="button" variant="ghost" full onClick={signOut}>{t('profile.signOut')}</Button>
          </div>
        </div>
      )}
    </div>
  );
}
