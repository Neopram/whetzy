/**
 * 53.15 (maqueta v2, «Prepara el examen que necesitas»): las siete áreas de la landing.
 * Son las de la maqueta del dueño, rellenas con las rutas reales de
 * `content/curriculum/tracks.json`: cada ruta de aprendizaje está en un área y solo en una,
 * y las certificaciones son las vigentes de `LANDING_CERTS` (lo vigila landingAreas.test.ts).
 * El catálogo de la app sigue con sus cinco campos (`trackGroups.ts`); esto solo agrupa la portada.
 */
import type { IconV2Name } from '../components/common/AppIcon';

export type LandingAreaId = 'dev' | 'cloud' | 'security' | 'aiData' | 'management' | 'databases' | 'systems';

export const LANDING_AREAS: { id: LandingAreaId; icon: IconV2Name; tracks: string[]; certs: string[] }[] = [
  { id: 'dev', icon: 'llaves_codigo', tracks: ['track01', 'track02', 'track03', 'track14', 'track16', 'track26', 'track28'], certs: ['track09', 'track41'] },
  { id: 'cloud', icon: 'nube_hexagono', tracks: ['track18', 'track19', 'track22', 'track23'], certs: ['track08', 'track10', 'track44'] },
  { id: 'security', icon: 'escudo_candado', tracks: ['track13'], certs: ['track42', 'track40'] },
  { id: 'aiData', icon: 'ia_red_neuronal', tracks: ['track06', 'track07', 'track20', 'track21'], certs: ['track11', 'track45', 'track46'] },
  { id: 'management', icon: 'devops_ciclo', tracks: ['track04', 'track05', 'track29', 'track30'], certs: [] },
  { id: 'databases', icon: 'servidor_rayo', tracks: ['track12', 'track27'], certs: [] },
  { id: 'systems', icon: 'terminal', tracks: ['track15', 'track17'], certs: [] },
];
