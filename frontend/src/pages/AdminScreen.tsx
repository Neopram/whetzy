import { CommandCenter } from '../components/command/CommandCenter';

/**
 * La entrada administrativa (`/admin` y Perfil → Admin): el Whetzy Command Center.
 * Antes era una pantalla de once pestañas; esas pestañas siguen existiendo, ahora
 * como el contenido de los espacios de trabajo (`components/command/registry.ts`).
 */
export function AdminScreen() {
  return <CommandCenter />;
}
