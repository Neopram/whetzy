import { forwardRef, useId, type SelectHTMLAttributes } from 'react';
import styles from './Field.module.css';

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

interface Props extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'size' | 'onChange' | 'children'> {
  /** El texto del campo. Siempre visible. */
  label: string;
  options: SelectOption[];
  onChange: (value: string) => void;
  hint?: string;
  error?: string;
}

/**
 * 53.13 b (ADR-87 #9): selector de una opción entre varias. Es el `<select>` del
 * sistema, no un menú a mano: lo abre el teclado y el lector de pantalla, y el
 * móvil enseña su propio selector. Solo cambia el aspecto (la flecha y el campo
 * de la escala neón). Para elegir entre pocas opciones a la vista, `Segmented`.
 */
export const Select = forwardRef<HTMLSelectElement, Props>(function Select(
  { label, options, onChange, hint, error, id, className = '', 'aria-describedby': describedByCaller, ...rest },
  ref,
) {
  const auto = useId();
  const selectId = id ?? auto;
  const messageId = `${selectId}-msg`;
  // `||` y no `??`: un `error=""` (el patrón de los formularios cuando no hay error) no tapa la ayuda.
  const message = error || hint;
  // Lo que ya describía el campo para quien lo usa se conserva y se suma el mensaje.
  const describedBy = [describedByCaller, message ? messageId : undefined].filter(Boolean).join(' ') || undefined;
  return (
    <div className={styles.field}>
      <label htmlFor={selectId} className={styles.label}>{label}</label>
      <div className={`${styles.wrap} ${styles.chevron}`}>
        <select
          ref={ref}
          id={selectId}
          className={`${styles.control} ${className}`}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          onChange={(e) => onChange(e.target.value)}
          {...rest}
        >
          {options.map((o) => (
            <option key={o.value} value={o.value} disabled={o.disabled}>{o.label}</option>
          ))}
        </select>
      </div>
      {message && (
        <p id={messageId} className={error ? styles.error : styles.hint} role={error ? 'alert' : undefined}>
          {message}
        </p>
      )}
    </div>
  );
});
