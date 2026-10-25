import { useReducedMotion } from 'framer-motion';
import { useAppStore } from '../stores/useAppStore';

/** ¿Hay que dejar quieta la interfaz? Sí si el aparato pide «reducir
 *  movimiento» o si el dial de efectos está en 0 («nada») o 1 («color»).
 *  El `useReducedMotion` de framer solo mira el aparato, y `MotionConfig`
 *  con 'always' para transformaciones pero deja animar la opacidad: los
 *  escalonados seguían con efectos 0 (verificador §7 de 47.6). */
export function useStillMotion(): boolean {
  const device = useReducedMotion();
  const fxLevel = useAppStore((s) => s.fxLevel);
  return Boolean(device) || fxLevel <= 1;
}
