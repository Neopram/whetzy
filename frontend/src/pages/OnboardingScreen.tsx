import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { motion } from 'framer-motion'
import { useStillMotion } from '../lib/useStillMotion'
import { DUR } from '../lib/motion'
import { useAppStore } from '../stores/useAppStore'
import { auth, content, economy, type TrackRead } from '../services/api'
import { readAttribution } from '../lib/attribution'
import { retiredCertificationFor } from '../lib/retiredCertifications'
import { TRACK_GROUPS, relatedCerts } from '../lib/trackGroups'
import { GameIcon, StateIcon, TrackIcon } from '../components/common/AppIcon'
import { Loading } from '../components/common/Loading'
import { DecorPiece } from '../components/common/NeonArt'
import { QuestionCard } from '../components/common/QuestionCard'
import styles from './OnboardingScreen.module.css'

/**
 * 43.3 (ADR-65 D2): objetivo → ruta de aprendizaje (agrupadas) → certificación
 * relacionada (opcional) → experiencia → prueba de nivel o «empiezo de cero»
 * → Hoy.
 *
 * Antes: tres preguntas de segmento (experiencia, objetivo, horas), la ruta
 * deducida del objetivo (aprender → Python, trabajo → Ingeniería de Software)
 * y una pregunta de idioma que ya se había contestado al registrarse. Las
 * horas por semana ya no se preguntan aquí.
 *
 * 53.4 (ADR-82 #2, ADR-86): patrón A. Cada paso es una `QuestionCard`: barra
 * por segmentos, baldosas con icono, teclas 1–9 y volver sin perder lo elegido.
 */

/** Valores de `onboarding_goal`. 0 y 3 conservan el significado de antes
 *  (aprender fundamentos, preparar una certificación); 4 es «las dos cosas». */
export const GOAL = { learn: 0, certify: 3, both: 4 } as const
type Goal = (typeof GOAL)[keyof typeof GOAL]

type Step = 'goal' | 'track' | 'cert' | 'experience' | 'start'

/** Valor de la baldosa «Ahora no» del paso de certificación. */
const NO_CERT = 'none'

export default function OnboardingScreen({ onDone }: { onDone: () => void }) {
  const { i18n, t } = useTranslation()
  const reduce = useStillMotion()
  const startPlacement = useAppStore((s) => s.startPlacement)
  const setScreen = useAppStore((s) => s.setScreen)
  const updateUser = useAppStore((s) => s.updateUser)
  const lang = i18n.language === 'en' ? 'en' : 'es'

  const [step, setStep] = useState<Step>('goal')
  const [goal, setGoal] = useState<Goal | null>(null)
  const [trackId, setTrackId] = useState<string | null>(null)
  // La baldosa elegida en el paso de certificación: una ruta o «Ahora no» (NO_CERT).
  const [certPick, setCertPick] = useState<string | null>(null)
  const certId = certPick !== null && certPick !== NO_CERT ? certPick : null
  const [experience, setExperience] = useState<number | null>(null)
  const [tracks, setTracks] = useState<TrackRead[] | null>(null)
  const [tracksFailed, setTracksFailed] = useState(false)

  useEffect(() => {
    let alive = true
    content
      .tracks()
      .then((r) => { if (alive) setTracks(r) })
      .catch(() => { if (alive) setTracksFailed(true) })
    return () => { alive = false }
  }, [])

  const byId = useMemo(() => new Map((tracks ?? []).map((tr) => [tr.id, tr])), [tracks])
  const name = (id: string) => {
    const tr = byId.get(id)
    return tr ? (lang === 'en' ? tr.name_en : tr.name_es) : id
  }
  const certsFor = (id: string) => relatedCerts(id).filter((c) => byId.get(c)?.is_certification)

  const pickTrack = (id: string) => {
    // Otra ruta, otras certificaciones: lo elegido para la anterior ya no vale.
    if (id !== trackId) setCertPick(null)
    setTrackId(id)
    setStep(goal !== GOAL.learn && certsFor(id).length > 0 ? 'cert' : 'experience')
  }

  const finish = (takeTest: boolean) => {
    if (!trackId) return
    useAppStore.setState({ selectedTrackId: trackId, activeTrackId: trackId })
    updateUser({ onboardingCompleted: true, targetCertificationId: certId })
    void auth
      .updateMe({
        onboarding_goal: goal ?? undefined,
        onboarding_experience: experience ?? undefined,
        target_track_id: trackId,
        target_certification_id: certId ?? undefined,
        onboarding_completed: true,
        // D-23: se lee antes de que el referido de abajo borre `whetzy_ref`.
        signup_attribution: readAttribution(),
      })
      .catch(() => { /* sin red: el onboarding no debe bloquear la entrada */ })
    try {
      const ref = localStorage.getItem('whetzy_ref')
      if (ref) {
        void economy.activateReferral(ref)
          .finally(() => { try { localStorage.removeItem('whetzy_ref') } catch { /* ok */ } })
      }
    } catch { /* private mode: no localStorage */ }
    onDone()
    if (takeTest) startPlacement(trackId)
    else setScreen('home')
  }

  const hasCertStep = goal !== GOAL.learn && trackId !== null && certsFor(trackId).length > 0
  const steps: Step[] = ['goal', 'track', ...(hasCertStep ? ['cert' as Step] : []), 'experience', 'start']
  const index = steps.indexOf(step)
  // 53.4: volver no borra lo elegido; la baldosa de antes sale marcada.
  const back = index > 0 ? () => setStep(steps[index - 1]) : undefined

  const card = (() => {
    const common = {
      index,
      total: steps.length,
      // El paso de certificación aparece al elegir ruta: su segmento entra creciendo.
      grownAt: step === 'cert' ? steps.indexOf('cert') : undefined,
      counter: t('onboarding.step', { n: index + 1, total: steps.length }),
      onBack: back,
      backLabel: t('common.back'),
    }
    switch (step) {
      case 'goal':
        return (
          <QuestionCard
            {...common}
            title={t('onboarding.goalTitle')}
            options={([['learn', 'libro'], ['certify', 'graduacion'], ['both', 'estrella']] as const).map(([key, icon]) => ({
              value: key,
              label: t(`onboarding.goal.${key}`),
              icon: <GameIcon name={icon} size={32} />,
            }))}
            value={goal === null ? undefined : (Object.keys(GOAL) as (keyof typeof GOAL)[]).find((k) => GOAL[k] === goal)}
            onSelect={(key) => {
              const g = GOAL[key as keyof typeof GOAL]
              // «Aprender» no lleva certificación: si se vuelve a él, se suelta la elegida.
              if (g === GOAL.learn) setCertPick(null)
              setGoal(g)
              setStep('track')
            }}
          />
        )
      case 'track':
        return (
          <QuestionCard
            {...common}
            title={t('onboarding.trackTitle')}
            groups={tracks ? TRACK_GROUPS
              .map((g) => ({
                id: g.id,
                title: t(`onboarding.groups.${g.id}`),
                options: g.tracks.filter((id) => byId.has(id)).map((id) => ({
                  value: id,
                  label: name(id),
                  icon: <TrackIcon trackId={id} fallback={byId.get(id)?.icon} size={32} />,
                  testId: `track-${id}`,
                })),
              }))
              .filter((g) => g.options.length > 0) : []}
            value={trackId ?? undefined}
            onSelect={pickTrack}
            footer={tracksFailed
              ? <p role="alert" className={styles.alert}>{t('onboarding.tracksFailed')}</p>
              : !tracks && <Loading label={t('common.loading')} shape="line" />}
          />
        )
      case 'cert':
        return trackId && (
          <QuestionCard
            {...common}
            title={t('onboarding.certTitle')}
            options={[
              ...certsFor(trackId).map((id) => ({
                value: id,
                label: name(id),
                sub: retiredCertificationFor(id) ? t('tracks.certRetiredBadge') : undefined,
                icon: <TrackIcon trackId={id} fallback={byId.get(id)?.icon} size={32} />,
                testId: `cert-${id}`,
              })),
              { value: NO_CERT, label: t('onboarding.certNone') },
            ]}
            value={certPick ?? undefined}
            onSelect={(id) => { setCertPick(id); setStep('experience') }}
          />
        )
      case 'experience':
        return (
          <QuestionCard
            {...common}
            title={t('onboarding.expTitle', { track: trackId ? name(trackId) : '' })}
            options={[0, 1, 2].map((i) => ({
              value: String(i),
              label: t(`onboarding.exp.${i}`),
              // El nivel en barras, como en el prototipo del patrón A: una, dos o tres.
              icon: <span className={styles.meter}>{[0, 1, 2].map((k) => <i key={k} data-on={k <= i || undefined} />)}</span>,
            }))}
            value={experience === null ? undefined : String(experience)}
            onSelect={(v) => { setExperience(Number(v)); setStep('start') }}
          />
        )
      case 'start':
        return trackId && (
          <QuestionCard
            {...common}
            title={t('onboarding.startTitle')}
            desc={t('onboarding.startDesc', { track: name(trackId) })}
            options={[
              { value: 'test', label: t('onboarding.startTest'), icon: <GameIcon name="diana" size={32} /> },
              { value: 'zero', label: t('onboarding.startZero'), icon: <StateIcon name="empezar" size={32} /> },
            ]}
            onSelect={(v) => finish(v === 'test')}
          />
        )
    }
  })()

  return (
    <div className={styles.screen} data-testid="onboarding">
      {/* 53.18 (lenguaje neón): la pieza 3D de la pantalla, sobre la tarjeta del primer paso. */}
      {step === 'goal' && <DecorPiece name="nube_libro" size={112} className={styles.piece} />}
      <div className={styles.card}>
        {/* Solo entrada: con salida (`mode="wait"`) el paso nuevo esperaba a que
            el viejo terminase de irse y el toque parecía no responder. */}
        <motion.div
          key={step}
          data-testid="onboarding-step"
          data-fx={reduce ? undefined : 'slide'}
          initial={reduce ? false : { opacity: 0, x: 16 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: DUR.response / 2 }}
        >
          {card}
        </motion.div>
      </div>
    </div>
  )
}
