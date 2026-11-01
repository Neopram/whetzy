import { useEffect, useId, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '../common/Button';
import { useAppStore } from '../../stores/useAppStore';
import { auth } from '../../services/api';
import { preview } from '../../lib/feedbackFx';
import type { FxLevel } from '../../lib/fxLevel';
import { getThemePreference, setThemePreference, type ThemePreference } from '../../theme';
import styles from './SettingsPopover.module.css';
import { GameIcon } from '../common/AppIcon';

const THEMES: ThemePreference[] = ['system', 'dark', 'light'];
const LEVELS: FxLevel[] = [0, 1, 2, 3, 4];

/** 47.3 (ADR-72 #3): los ajustes que cambian cómo se ve y suena la app, a un
 *  toque desde la barra superior y a cualquier ancho. Perfil sigue teniendo
 *  los suyos; estos son los mismos interruptores (mismo store). */
export function SettingsPopover() {
  const { t, i18n } = useTranslation();
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState<ThemePreference>(getThemePreference());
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
    if (!open) return;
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
          <Group label={t('producto:settings.theme')}>
            {THEMES.map((th) => (
              <button key={th} type="button" className={styles.segBtn} aria-pressed={theme === th} onClick={() => chooseTheme(th)}>
                {t(`producto:settings.themes.${th}`)}
              </button>
            ))}
          </Group>
          <Group label={t('producto:settings.language')}>
            {(['es', 'en'] as const).map((l) => (
              <button key={l} type="button" className={styles.segBtn} aria-pressed={language === l} onClick={() => chooseLanguage(l)}>
                {l.toUpperCase()}
              </button>
            ))}
          </Group>
          <Group label={t('producto:settings.fx')}>
            {LEVELS.map((n) => (
              <button
                key={n}
                type="button"
                className={styles.segBtn}
                aria-pressed={fxLevel === n}
                aria-label={`${n} · ${t(`producto:settings.fxLevels.${n}`)}`}
                onClick={() => setFxLevel(n)}
              >
                {n}
              </button>
            ))}
          </Group>
          <p className={styles.note}>{t('producto:settings.fxNote')}</p>
          <Switch
            label={t('producto:fx.sound')}
            on={soundEnabled}
            onToggle={() => { const was = soundEnabled; toggleSound(); if (!was) preview('sound'); }}
          />
          <Switch
            label={t('producto:fx.haptics')}
            on={hapticEnabled}
            onToggle={() => { const was = hapticEnabled; toggleHaptic(); if (!was) preview('haptic'); }}
          />
          {/* Auditoría del 31-10: salir solo estaba en Perfil. Misma acción y mismo texto. */}
          <Button type="button" variant="ghost" full onClick={signOut}>{t('profile.signOut')}</Button>
        </div>
      )}
    </div>
  );
}

function Group({ label, children }: { label: string; children: React.ReactNode }) {
  const id = useId();
  return (
    <div className={styles.group}>
      <span id={id} className={styles.label}>{label}</span>
      <div className={styles.seg} role="group" aria-labelledby={id}>{children}</div>
    </div>
  );
}

function Switch({ label, on, onToggle }: { label: string; on: boolean; onToggle: () => void }) {
  return (
    <div className={styles.switchRow}>
      <span>{label}</span>
      <button type="button" role="switch" aria-checked={on} aria-label={label} className={styles.toggle} onClick={onToggle}>
        <span className={styles.knob} aria-hidden="true" />
      </button>
    </div>
  );
}
