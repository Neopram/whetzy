/**
 * 53.2 (ADR-86 #6): el arte neón de docs/design/neon/ que no es un icono.
 *
 * - `TrackCover`: la portada de una ruta. Los campos con portada propia en la
 *   lámina maestra (programación, nube, seguridad) usan su arte; los demás, una
 *   portada en CSS con la misma gramática (cuadrícula, halo del color del campo,
 *   pedestal y el icono de la ruta encima). Nunca un color por ruta: el del campo.
 * - `DecorPiece`: una pieza 3D suelta (cubos, pedestales, escudo…) para
 *   acompañar un título o un estado vacío.
 *
 * Todo es decorativo (aria-hidden): el texto de al lado dice lo que es. Los WebP
 * llevan su procedencia en XMP (design/iconos/PROCEDENCIA.md).
 */
import type { CSSProperties } from 'react';
import { TrackIcon } from './AppIcon';
import { fieldColorVar, fieldOf, type TrackGroupId } from '../../lib/trackGroups';
import styles from './NeonArt.module.css';

export type DecorPieceName =
  | 'cubo' | 'cristal' | 'cubo_frontal' | 'cristal_chico' | 'trio_cubos' | 'lluvia_cubos'
  | 'pedestal_redondo' | 'pedestal_cuadrado' | 'bloque_cubos' | 'escudo' | 'calendario' | 'halo'
  // 53.15 (ADR-87 #2): los 18 objetos 3D v2 de docs/design/neon/v2/32-objetos-3d-v2.png
  // (scripts/iconos/extraer_v2.sh).
  | 'nube_cubos_escudo' | 'cubos_cristal' | 'nube_rayo' | 'nube_hexagono_cubos' | 'nube_red_neuronal' | 'nube_libro'
  | 'nube_bombilla' | 'grafico' | 'servidor' | 'escudo_medalla' | 'serpiente_libro_medalla' | 'candado_medalla'
  | 'ia_asistente' | 'documentos_llaves' | 'ramas_nodos' | 'tuberias' | 'engranaje_ciclo' | 'terminal'
  // 53.20 (ADR-93): los 32 objetos 3D nuevos de docs/design/neon/v3/42-biblioteca-iconos-y-objetos-b.png
  // (scripts/iconos/extraer_v3.sh).
  | 'nube_datos' | 'escudo_check' | 'serpiente' | 'libro' | 'medalla' | 'servidor_rack' | 'cilindros' | 'red_neuronal'
  | 'grafico_crecimiento' | 'ia' | 'globo' | 'laptop' | 'pantalla_terminal' | 'documento' | 'codigo' | 'base_datos'
  | 'nodos' | 'engranaje' | 'bombilla' | 'calendario_grafico' | 'calendario_racha' | 'diana' | 'mapa_ruta' | 'torre'
  | 'cubo_holografico' | 'plataforma' | 'chip' | 'lupa' | 'grafico_circular' | 'trofeo' | 'movil' | 'ciberseguridad';

/** Campos con portada dibujada en la lámina maestra; el resto la compone en CSS. */
export const COVER_ART: ReadonlySet<TrackGroupId> = new Set(['programming', 'cloudInfra', 'security']);

export function DecorPiece({ name, size = 96, className }: { name: DecorPieceName; size?: number; className?: string }) {
  return (
    <img
      src={`/arte/piezas/${name}.webp`}
      width={size}
      height={size}
      alt=""
      aria-hidden="true"
      draggable={false}
      loading="lazy"
      className={className}
    />
  );
}

export function TrackCover({ trackId, className }: { trackId: string; className?: string }) {
  const field = fieldOf(trackId);
  const conArte = field !== undefined && COVER_ART.has(field);
  const style = { '--c': fieldColorVar(trackId) } as CSSProperties;
  return (
    <div
      className={`${styles.cover} ${conArte ? '' : styles.css} ${className ?? ''}`}
      style={style}
      data-cover={conArte ? field : 'css'}
      aria-hidden="true"
    >
      {conArte ? (
        <img src={`/arte/portadas/${field}.webp`} alt="" draggable={false} loading="lazy" className={styles.art} />
      ) : (
        <>
          <DecorPiece name="pedestal_redondo" className={styles.pedestal} />
          <span className={styles.icon}><TrackIcon trackId={trackId} size={96} /></span>
        </>
      )}
    </div>
  );
}
