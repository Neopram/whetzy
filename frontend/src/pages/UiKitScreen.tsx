import { useState } from 'react';
import { GameIcon, StateIcon, TrackIcon } from '../components/common/AppIcon';
import { Badge } from '../components/common/Badge';
import { BandBar } from '../components/common/BandBar';
import { EvidenceMarks } from '../components/common/EvidenceMarks';
import { ExamMap } from '../components/readiness/ExamMap';
import { Button } from '../components/common/Button';
import { Card } from '../components/common/Card';
import { fieldColorVar } from '../lib/trackGroups';
import { Avatar } from '../components/common/Avatar';
import { AvatarGroup } from '../components/common/AvatarGroup';
import { BarChart } from '../components/common/BarChart';
import { DonutChart } from '../components/common/DonutChart';
import { IconInput } from '../components/common/IconInput';
import { LineChart } from '../components/common/LineChart';
import { Pagination } from '../components/common/Pagination';
import { Select } from '../components/common/Select';
import { StatusChip } from '../components/common/StatusChip';
import { FocusCard } from '../components/common/FocusCard';
import { IconTile } from '../components/common/IconTile';
import { DecorPiece, TrackCover } from '../components/common/NeonArt';
import { Podium } from '../components/common/Podium';
import { RingGauge } from '../components/common/RingGauge';
import { StatTile } from '../components/common/StatTile';
import { QuestionCard } from '../components/common/QuestionCard';
import { SectionHeader } from '../components/common/SectionHeader';
import { Surface } from '../components/common/Surface';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorState } from '../components/common/ErrorState';
import { LoadingState } from '../components/common/LoadingState';
import { Modal } from '../components/common/Modal';
import { ProgressBar } from '../components/common/ProgressBar';
import { Sheet } from '../components/common/Sheet';
import { Skeleton, SkeletonText } from '../components/common/Skeleton';
import { TabsNav, type TabItem } from '../components/common/TabsNav';
import { SkillNode } from '../components/tracks/SkillNode';
import { showToast, Toast } from '../components/common/Toast';
import { TopBar } from '../components/layout/TopBar';
import { BottomNav } from '../components/layout/BottomNav';
import styles from './UiKitScreen.module.css';

/**
 * `/_ui` (34.3) — cada componente base de `components/common` en sus
 * variantes, para revisar el lenguaje visual de un vistazo sin tener que
 * navegar la app entera hasta encontrar dónde se usa cada uno. Solo en dev:
 * `import.meta.env.DEV` es una constante de compilación, así que Vite/Rollup
 * quita esta rama entera (y con ella el bundle de esta página) del build de
 * producción — no es una comprobación en tiempo de ejecución que alguien
 * pueda saltarse cambiando la URL en producción.
 */

const BUTTON_VARIANTS = ['primary', 'secondary', 'ghost', 'danger', 'success', 'text'] as const;
const BUTTON_SIZES = ['xs', 'sm', 'md', 'lg', 'xl'] as const;
const BADGE_VARIANTS = ['brand', 'green', 'gold', 'orange', 'muted'] as const;

const TABS: TabItem<'a' | 'b' | 'c'>[] = [
  { id: 'a', label: 'Con icono', icon: <GameIcon name="diana" size={20} /> },
  { id: 'b', label: 'Con insignia', badge: 3 },
  { id: 'c', label: 'Sin nada' },
];

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className={styles.section}>
      <h2 className={styles.sectionTitle}>{title}</h2>
      <div className={styles.sectionBody}>{children}</div>
    </section>
  );
}

export function UiKitScreen() {
  const [modalOpen, setModalOpen] = useState(false);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [tab, setTab] = useState<'a' | 'b' | 'c'>('a');
  const [node, setNode] = useState<'a' | 'b' | 'c' | null>(null);
  const [goal, setGoal] = useState<string | undefined>(undefined);
  const [page, setPage] = useState(3);
  const [sort, setSort] = useState('recent');

  return (
    <div className={styles.page}>
      <Toast />
      <h1 className={styles.pageTitle}>/_ui — componentes base (34.3)</h1>
      <p className={styles.pageSub}>Solo en dev (import.meta.env.DEV) — no entra en el build de producción.</p>

      <Section title="Button">
        {BUTTON_VARIANTS.map((v) => (
          <div key={v} className={styles.row}>
            <span className={styles.rowLabel}>{v}</span>
            {BUTTON_SIZES.map((s) => (
              <Button key={s} variant={v} size={s}>{s}</Button>
            ))}
            <Button variant={v} loading>loading</Button>
            <Button variant={v} disabled>disabled</Button>
          </div>
        ))}
        {/* Las dos variantes que no son de color ni tamaño (verificador de 34.3). */}
        <div className={styles.row}>
          <span className={styles.rowLabel}>iconOnly</span>
          {BUTTON_SIZES.map((s) => (
            <Button key={s} variant="ghost" size={s} iconOnly aria-label={`iconOnly ${s}`}>+</Button>
          ))}
        </div>
        <div className={styles.row}>
          <span className={styles.rowLabel}>full</span>
          <Button full>full</Button>
        </div>
      </Section>

      <Section title="Badge">
        <div className={styles.row}>
          {BADGE_VARIANTS.map((v) => (
            <Badge key={v} variant={v}>{v}</Badge>
          ))}
        </div>
        <div className={styles.row}>
          {BADGE_VARIANTS.map((v) => (
            <Badge key={v} variant={v} size="sm">{v} sm</Badge>
          ))}
        </div>
      </Section>

      <Section title="Card">
        <div className={styles.row}>
          <Card><p>Card simple, sin onClick.</p></Card>
          <Card onClick={() => showToast('Card pulsada')}><p>Card con onClick (pulsable).</p></Card>
        </div>
      </Section>

      {/* 52.2a (ADR-82): las superficies de la dirección 52.0. */}
      <Section title="Surface / FocusCard / SectionHeader">
        <SectionHeader eyebrow="52.2a" title="Superficies sin borde" action={<Button variant="text" size="sm">Ver todo</Button>} />
        <div className={styles.row}>
          <Surface tone={1}><p>Surface tono 1: tarjeta.</p></Surface>
          <Surface tone={2}><p>Surface tono 2: mini o dato.</p></Surface>
          <Surface tone={3} pad="sm"><p>Surface tono 3: chip.</p></Surface>
          <Surface onClick={() => showToast('Surface pulsada')}><p>Surface con onClick (pulsable).</p></Surface>
        </div>
        <FocusCard aria-label="Pieza de foco"><p>FocusCard: la única pieza de foco de una pantalla.</p></FocusCard>
        <FocusCard tone="success"><p>FocusCard success: solo para un veredicto o un acierto.</p></FocusCard>
      </Section>

      {/* 52.2b (ADR-82): icono con el color de su campo, dato y avatar. */}
      {/* 53.2 (ADR-86 #6): portadas de ruta (arte en 3 campos, CSS en los otros 2) y piezas 3D. */}
      <Section title="TrackCover / DecorPiece">
        <div className={styles.row}>
          {['track01', 'track08', 'track13', 'track04', 'track06'].map((id) => (
            <div key={id} style={{ width: 120 }}><TrackCover trackId={id} /></div>
          ))}
        </div>
        <div className={styles.row}>
          {(['cubo', 'cristal', 'trio_cubos', 'pedestal_redondo', 'pedestal_cuadrado', 'bloque_cubos', 'escudo', 'calendario', 'halo'] as const).map((n) => (
            <DecorPiece key={n} name={n} size={56} />
          ))}
        </div>
      </Section>

      <Section title="IconTile / StatTile / Avatar">
        <div className={styles.row}>
          {['track01', 'track06', 'track08', 'track13', 'track04'].map((id) => (
            <IconTile key={id} color={fieldColorVar(id)}><TrackIcon trackId={id} size={26} /></IconTile>
          ))}
          <IconTile color={fieldColorVar('track01')} size="sm"><TrackIcon trackId="track01" size={20} /></IconTile>
          <IconTile size="lg"><GameIcon name="trofeo" size={32} /></IconTile>
          {(['acierto', 'fallo', 'reloj', 'empezar', 'salir', 'entregado', 'grafico', 'bandera', 'calendario', 'escudo', 'lupa', 'etiqueta'] as const).map((n) => (
            <StateIcon key={n} name={n} size={28} />
          ))}
        </div>
        <div className={styles.row}>
          <StatTile value="12.037" label="preguntas" />
          <StatTile value="14 de 20" label="aciertos en Seguridad" sub="esta semana" icon={<GameIcon name="diana" size={20} />} />
        </div>
        <div className={styles.row}>
          <Avatar name="Ana García" />
          <Avatar name="Ana" emoji="🦊" highlight />
          <Avatar name="Bo" size="sm" />
          <Avatar name="Ana García" emoji="🦊" size="lg" />
        </div>
      </Section>

      {/* 52.2c (ADR-82): anillo de cuentas (nunca del modelo, ADR-60) y podio. */}
      <Section title="RingGauge / Podium">
        <div className={styles.row}>
          <RingGauge value={2} max={7} band="insufficient" label="2 de 7 respuestas">2/7</RingGauge>
          <RingGauge value={5} max={7} band="developing" label="5 de 7 respuestas">5/7</RingGauge>
          <RingGauge value={7} max={7} band="strong" label="7 de 7 respuestas">7/7</RingGauge>
          <RingGauge value={54} max={100} label="54 de 100 del peso oficial del examen con evidencia" size={120}>54</RingGauge>
        </div>
        <Podium
          label="Podio de la semana"
          entries={[
            { id: 1, name: 'Ana', emoji: '🦊', value: '1.240 XP', you: true },
            { id: 2, name: 'Bo', value: '980 XP' },
            { id: 3, name: 'Cy', emoji: '🐼', value: '700 XP' },
          ]}
        />
      </Section>

      {/* 53.13 b (ADR-87 #9): los componentes globales nuevos. Los gráficos solo dibujan cuentas (ADR-60). */}
      <Section title="StatusChip">
        <div className={styles.row}>
          <StatusChip status="success">Entregado</StatusChip>
          <StatusChip status="progress">En proceso</StatusChip>
          <StatusChip status="warning">Pendiente de pago</StatusChip>
          <StatusChip status="error">Rechazado</StatusChip>
          <StatusChip status="info">Nuevo</StatusChip>
        </div>
      </Section>

      <Section title="Pagination / AvatarGroup">
        <Pagination page={page} pages={12} onPage={setPage} />
        <Pagination page={1} pages={3} onPage={() => undefined} />
        <div className={styles.row}>
          <AvatarGroup members={[{ name: 'Ana', emoji: '🦊' }, { name: 'Bo' }, { name: 'Cy', emoji: '🐼' }]} />
          <AvatarGroup
            members={[{ name: 'Ana' }, { name: 'Bo' }, { name: 'Cy' }, { name: 'Di' }, { name: 'Ed' }, { name: 'Flor' }]}
            max={3}
            size="md"
          />
        </div>
      </Section>

      <Section title="Select / IconInput">
        <Select
          label="Ordenar por"
          value={sort}
          onChange={setSort}
          options={[
            { value: 'recent', label: 'Más recientes' },
            { value: 'weight', label: 'Mayor peso en el examen' },
            { value: 'name', label: 'Nombre' },
          ]}
        />
        <Select
          label="Con error"
          value=""
          onChange={() => undefined}
          error="Elige una opción"
          options={[{ value: '', label: 'Sin elegir' }, { value: 'a', label: 'Opción A' }]}
        />
        <IconInput label="Buscar" icon={<StateIcon name="lupa" size={20} />} placeholder="Busca una ruta" />
        <IconInput label="Con ayuda" icon={<StateIcon name="lupa" size={20} />} hint="Escribe al menos tres letras" />
        <IconInput label="Con error" icon={<StateIcon name="lupa" size={20} />} defaultValue="ab" error="Mínimo tres letras" />
      </Section>

      <Section title="BarChart / DonutChart / LineChart">
        <BarChart
          label="Respuestas por día"
          data={[
            { label: 'Lun', value: 12 },
            { label: 'Mar', value: 18 },
            { label: 'Mié', value: 0 },
            { label: 'Jue', value: 25 },
            { label: 'Vie', value: 9, tone: 'strong' },
          ]}
        />
        <DonutChart
          label="Aciertos y fallos"
          data={[
            { label: 'Aciertos', value: 23, tone: 'strong' },
            { label: 'Fallos', value: 41, tone: 'insufficient' },
          ]}
        >
          64
        </DonutChart>
        <LineChart
          label="Respuestas por día de la semana"
          data={[
            { label: 'L', value: 12 },
            { label: 'M', value: 18 },
            { label: 'X', value: 7 },
            { label: 'J', value: 25 },
            { label: 'V', value: 20 },
            { label: 'S', value: 14 },
            { label: 'D', value: 30 },
          ]}
        />
        <BarChart label="Gráfico con un valor no válido" data={[{ label: 'Lun', value: -1 }]} />
      </Section>

      {/* 52.2a (ADR-82, patrón A): una pregunta por pantalla con baldosas. */}
      <Section title="QuestionCard">
        <QuestionCard
          index={0}
          total={goal === 'both' ? 5 : 4}
          grownAt={goal === 'both' ? 1 : undefined}
          counter={`Paso 1 de ${goal === 'both' ? 5 : 4}`}
          title="¿Qué quieres conseguir?"
          options={[
            { value: 'learn', label: 'Aprender', icon: '📘' },
            { value: 'certify', label: 'Certificarme', icon: '🎓' },
            { value: 'both', label: 'Las dos cosas', sub: 'Añade el paso de certificación', icon: '✨' },
          ]}
          value={goal}
          onSelect={setGoal}
          hint="Elige con 1–3 · ← vuelve"
          footer={<EvidenceMarks attempts={0} correct={0} practice={0} />}
        />
      </Section>

      <Section title="Modal / Sheet">
        <div className={styles.row}>
          <Button onClick={() => setModalOpen(true)}>Abrir Modal</Button>
          <Button onClick={() => setSheetOpen(true)}>Abrir Sheet</Button>
        </div>
        <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Título del modal" footer={<Button onClick={() => setModalOpen(false)}>Cerrar</Button>}>
          <p>Contenido del modal.</p>
        </Modal>
        <Sheet open={sheetOpen} onClose={() => setSheetOpen(false)} title="Título de la sheet">
          <p>Contenido de la sheet.</p>
        </Sheet>
      </Section>

      <Section title="Toast">
        <div className={styles.row}>
          <Button variant="success" onClick={() => showToast('Todo bien', 'success')}>success</Button>
          <Button variant="danger" onClick={() => showToast('Algo falló', 'error')}>error</Button>
          <Button variant="secondary" onClick={() => showToast('Aviso', 'info')}>info</Button>
        </div>
      </Section>

      <Section title="ProgressBar">
        <div className={styles.stack}>
          <ProgressBar value={30} max={100} label="30 de 100" showLabel />
          <ProgressBar value={80} max={100} label="80 de 100, color éxito" color="var(--le-green)" showLabel />
          <ProgressBar value={5} max={100} label="5 de 100, delgada" height={6} />
        </div>
      </Section>

      <Section title="Skeleton">
        <div className={styles.row}>
          <Skeleton width={120} height={16} />
          <Skeleton width={60} height={60} radius={30} />
        </div>
        <SkeletonText lines={3} />
      </Section>

      <Section title="EmptyState">
        <EmptyState icon={<GameIcon name="libro" size={40} />} title="Nada por aquí" description="Descripción opcional del estado vacío." actionLabel="Acción" onAction={() => showToast('Acción de EmptyState')} />
      </Section>

      <Section title="LoadingState">
        {/* width: 100% en .container (LoadingState.module.css) — en fila
            (flex-wrap) cada una ocupa su propia línea entera; en columna se
            ve tal cual se usa en la app (nunca dos a la vez, una detrás de
            otra mientras carga algo). */}
        <div className={styles.stack}>
          <LoadingState size="sm" message="Cargando (sm)…" />
          <LoadingState size="md" message="Cargando (md)…" />
          <LoadingState size="lg" message="Cargando (lg)…" />
        </div>
      </Section>

      <Section title="ErrorState">
        <ErrorState message="Algo salió mal de verdad." onRetry={() => showToast('Reintentando…')} />
      </Section>

      {/* 47.1 (ADR-72): las piezas del lenguaje «estilo Duo». */}
      <Section title="BandBar">
        <div className={styles.stack}>
          <BandBar strong={3} developing={7} insufficient={9} legend />
          <BandBar strong={0} developing={1} insufficient={0} />
        </div>
      </Section>

      {/* ADR-80: la marca de evidencia y el mapa del examen. */}
      <Section title="EvidenceMarks">
        <div className={styles.row}>
          <span className={styles.rowLabel}>2 · 1</span><EvidenceMarks attempts={2} correct={1} band="insufficient" />
          <span className={styles.rowLabel}>5 · 3</span><EvidenceMarks attempts={5} correct={3} band="insufficient" />
          <span className={styles.rowLabel}>7 · 5</span><EvidenceMarks attempts={7} correct={5} band="developing" />
          <span className={styles.rowLabel}>12 · 11</span><EvidenceMarks attempts={12} correct={11} band="strong" />
        </div>
        <div className={styles.row}>
          <span className={styles.rowLabel}>sm / md / lg</span>
          <EvidenceMarks attempts={4} correct={3} size="sm" /><EvidenceMarks attempts={4} correct={3} /><EvidenceMarks attempts={4} correct={3} size="lg" since={{ attempts: 3, correct: 2 }} />
        </div>
      </Section>

      <Section title="ExamMap">
        <div className={styles.stack}>
          <ExamMap
            lang="es"
            domains={[
              { domain_id: 'd1', name_es: 'Conceptos de la nube', name_en: 'Cloud Concepts', weight_pct: 24, p_known_mean: 0.5, skills_assessed: 4, skills_total: 4, ready: false, answers: 43, correct: 17, practice_answers: 43 },
              { domain_id: 'd2', name_es: 'Seguridad y cumplimiento', name_en: 'Security and Compliance', weight_pct: 30, p_known_mean: 0.9, skills_assessed: 4, skills_total: 4, ready: true, answers: 9, correct: 8, practice_answers: 9 },
              { domain_id: 'd3', name_es: 'Tecnología y servicios de la nube', name_en: 'Cloud Technology and Services', weight_pct: 34, p_known_mean: 0.3, skills_assessed: 2, skills_total: 8, ready: false, answers: 4, correct: 1, practice_answers: 4 },
              { domain_id: 'd4', name_es: 'Facturación, precios y soporte', name_en: 'Billing, Pricing, and Support', weight_pct: 12, p_known_mean: 0.3, skills_assessed: 1, skills_total: 3, ready: false, answers: 0, correct: 0, practice_answers: 0 },
            ]}
          />
        </div>
      </Section>

      <Section title="SkillNode">
        <div className={styles.row}>
          <SkillNode name="Fuerte" band="strong" onClick={() => setNode('a')} pressed={node === 'a'} />
          <SkillNode name="En desarrollo, toca repasar" band="developing" due onClick={() => setNode('b')} pressed={node === 'b'} />
          <SkillNode name="Evidencia insuficiente" band="insufficient" onClick={() => setNode('c')} pressed={node === 'c'} />
        </div>
      </Section>

      <Section title="TabsNav">
        <TabsNav tabs={TABS} activeTab={tab} onChange={setTab} />
        <p className={styles.tabResult}>Pestaña activa: {tab}</p>
      </Section>

      {/* Las dos barras son `position: fixed`: el marco lleva `transform`, que lo
          hace bloque contenedor, y así se ven aquí en vez de sobre la página. */}
      <Section title="TopBar">
        <div className={styles.chromeFrame} data-testid="uikit-topbar"><TopBar /></div>
      </Section>

      <Section title="BottomNav">
        <div className={styles.chromeFrame} data-testid="uikit-bottomnav"><BottomNav /></div>
      </Section>
    </div>
  );
}

export default UiKitScreen;
