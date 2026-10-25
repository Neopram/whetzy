import { createContext, useContext } from 'react';
import { ApiError } from '../../services/api';

/** 47.9: un 401/403 en cualquier lectura del panel lleva a «solo para el dueño».
 *  El 403 `2fa_required` no: ese pide activar la 2FA y lo dice cada panel. */
export function isForbidden(err: unknown): boolean {
  return err instanceof ApiError && (err.status === 401 || (err.status === 403 && err.message !== '2fa_required'));
}

/** Lo da AdminScreen; los paneles de 44.x (Usuarios, Registro, referidos) lo
 *  llaman en su `catch` para que un permiso perdido no quede como «error». */
export const AdminForbiddenContext = createContext<(err: unknown) => void>(() => {});
export const useAdminForbidden = () => useContext(AdminForbiddenContext);
