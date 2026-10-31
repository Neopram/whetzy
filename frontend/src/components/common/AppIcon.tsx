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
