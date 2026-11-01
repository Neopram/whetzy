/**
 * Iconos propios de Whetzy, en lugar de los emoji, que cada sistema dibuja
 * distinto. Desde 53.2 (ADR-86 #6) son los neón de docs/design/neon/, generados
 * con IA en ChatGPT y pasados a WebP con transparencia por
 * `scripts/iconos/hoja_a_webp.py`: vectorizados perdían el volumen y el brillo.
 * Cada uno lleva su procedencia en XMP (design/iconos/PROCEDENCIA.md). Son
 * decorativos: el texto de al lado dice lo que significan, así que van con
 * alt="" y aria-hidden.
 */

export type GameIconName =
  | 'racha' | 'rayo' | 'trofeo' | 'oro' | 'plata' | 'bronce' | 'corona' | 'gema'
  | 'estrella' | 'confeti' | 'diana' | 'cerebro' | 'bombilla' | 'musculo'
  | 'graduacion' | 'libro'
  // 47 (2026-10-25): los que faltaban. Los de Canva se sustituyeron en 53.2 por los neón de ChatGPT.
  | 'creditos' | 'duelo' | 'simulacro' | 'comodin' | 'informe' | 'ajustes';

// 53.2: los iconos de estado de la hoja 4 neón, para las pantallas de las
// oleadas 53.3–53.12 (acierto, fallo, tiempo, salir, entregado…).
export type StateIconName =
  | 'acierto' | 'fallo' | 'reloj' | 'empezar' | 'salir' | 'entregado'
  | 'grafico' | 'bandera' | 'calendario' | 'escudo' | 'lupa' | 'etiqueta';

// Los 35 tracks del catálogo con icono propio; uno nuevo usa su emoji hasta
// tener el suyo (lo vigila src/test/iconosPropios.test.tsx).
const TRACKS_CON_ICONO = new Set([
  'track01', 'track02', 'track03', 'track04', 'track05', 'track06', 'track07',
  'track08', 'track09', 'track10', 'track11', 'track12', 'track13', 'track14',
  'track15', 'track16', 'track17', 'track18', 'track19', 'track20', 'track21',
  'track22', 'track23', 'track26', 'track27', 'track28', 'track29', 'track30',
  'track40', 'track41', 'track42', 'track43', 'track44', 'track45', 'track46',
]);

interface IconProps {
  size?: number;
  className?: string;
}

function Img({ src, size = 24, className }: IconProps & { src: string }) {
  return (
    <img
      src={src}
      width={size}
      height={size}
      alt=""
      aria-hidden="true"
      draggable={false}
      className={className}
      style={{ objectFit: 'contain', verticalAlign: 'middle' }}
    />
  );
}

export function GameIcon({ name, ...rest }: IconProps & { name: GameIconName }) {
  return <Img src={`/iconos/gamificacion/${name}.webp`} {...rest} />;
}

// 53.15 (ADR-87 #2): la biblioteca de iconos v2, los 33 de
// docs/design/neon/v2/31-iconos-v2-y-guia-de-estilo.png (scripts/iconos/extraer_v2.sh).
export type IconV2Name =
  | 'python_lapiz' | 'python_engranaje' | 'python_doc' | 'herramientas' | 'plano' | 'red'
  | 'chip_engranaje' | 'nube_cubos_medalla' | 'python_doc_medalla' | 'nube_cubos_estrella' | 'escudo_candado' | 'llaves_codigo'
  | 'terminal' | 'arquitectura' | 'globo_red' | 'contenedores_sync'
  | 'devops_ciclo' | 'tuberias' | 'analitica' | 'nube_rayo' | 'nube_hexagono' | 'ramas'
  | 'docs_codigo' | 'servidor_rayo' | 'auditoria' | 'tablero' | 'seguridad_medalla' | 'aprendizaje_medalla'
  | 'candado_medalla' | 'ia_red_neuronal' | 'base_conocimiento' | 'idea' | 'crecimiento';

export function IconV2({ name, ...rest }: IconProps & { name: IconV2Name }) {
  return <Img src={`/iconos/v2/${name}.webp`} {...rest} />;
}

// 53.20 (ADR-93): los iconos de interfaz v3, en 9 familias (nav_, estado_, cert_, ruta_, quiz_,
// contenido_, plan_, social_, admin_), de docs/design/neon/v3/42-biblioteca-iconos-y-objetos-b.png
// (scripts/iconos/extraer_v3.sh).
export type IconV3Name =
  | 'admin_base_datos' | 'admin_dashboard' | 'admin_eliminar' | 'admin_filtros' | 'admin_logs'
  | 'admin_reportes' | 'admin_seguridad' | 'admin_usuarios' | 'cert_certificacion' | 'cert_certificado'
  | 'cert_compartir' | 'cert_insignia' | 'cert_qr' | 'contenido_codigo' | 'contenido_documento'
  | 'contenido_leccion' | 'contenido_material' | 'contenido_tutor' | 'contenido_video' | 'estado_cargando'
  | 'estado_completado' | 'estado_destacado' | 'estado_en_curso' | 'estado_pendiente' | 'estado_progreso'
  | 'estado_racha' | 'estado_xp' | 'nav_ajustes' | 'nav_avisos' | 'nav_inicio' | 'nav_practicar'
  | 'nav_ranking' | 'nav_rutas' | 'nav_yo' | 'plan_creditos' | 'plan_descuento' | 'plan_pago' | 'plan_plan'
  | 'plan_promax' | 'plan_promocion' | 'plan_seguridad' | 'plan_tarjeta' | 'quiz_correcta'
  | 'quiz_cronometro' | 'quiz_incorrecta' | 'quiz_marcar' | 'quiz_pregunta' | 'quiz_resultados'
  | 'quiz_temporizador' | 'ruta_avance' | 'ruta_bloqueada' | 'ruta_dependencia' | 'ruta_desbloqueada'
  | 'ruta_habilidad' | 'ruta_maestria' | 'ruta_objetivo' | 'ruta_ruta' | 'social_chat' | 'social_compartir'
  | 'social_duelos' | 'social_equipo' | 'social_favorito' | 'social_ranking' | 'social_seguidores'
  | 'social_usuarios';

export function IconV3({ name, ...rest }: IconProps & { name: IconV3Name }) {
  return <Img src={`/iconos/v3/${name}.webp`} {...rest} />;
}

export function StateIcon({ name, ...rest }: IconProps & { name: StateIconName }) {
  return <Img src={`/iconos/estados/${name}.webp`} {...rest} />;
}

export function TrackIcon({
  trackId,
  fallback,
  ...rest
}: IconProps & { trackId: string; fallback?: string | null }) {
  if (!TRACKS_CON_ICONO.has(trackId)) return <>{fallback ?? ''}</>;
  return <Img src={`/iconos/tracks/${trackId}.webp`} {...rest} />;
}
