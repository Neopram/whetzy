import { forwardRef, useId, type InputHTMLAttributes, type ReactNode } from 'react';
import styles from './Field.module.css';

interface Props extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  /** El texto del campo. Siempre visible: el placeholder no lo sustituye. */
  label: string;
  /** El icono de la izquierda, decorativo (`aria-hidden`): el nombre lo da `label`. */
  icon: ReactNode;
  hint?: string;
  /** Si hay error, el campo se marca `aria-invalid` y el mensaje se anuncia. */
  error?: string;
}

/**
 * 53.13 b (ADR-87 #9): campo de texto con icono. Tamaño de campo de la escala
 * (`--le-fs-field`, ≥ 16 px en el móvil: 50.1) y los estados del registro. La
 * etiqueta y la ayuda o el error van asociados con `htmlFor` y `aria-describedby`.
 */
export const IconInput = forwardRef<HTMLInputElement, Props>(function IconInput(
  { label, icon, hint, error, id, className = '', ...rest },
  ref,
) {
  const auto = useId();
  const inputId = id ?? auto;
  const messageId = `${inputId}-msg`;
  const message = error ?? hint;
  return (
    <div className={styles.field}>
      <label htmlFor={inputId} className={styles.label}>{label}</label>
      <div className={styles.wrap}>
        <input
          ref={ref}
          id={inputId}
          className={`${styles.control} ${styles.withIcon} ${className}`}
          aria-invalid={error ? true : undefined}
          aria-describedby={message ? messageId : undefined}
          {...rest}
        />
        <span className={styles.icon} aria-hidden="true">{icon}</span>
      </div>
      {message && (
        <p id={messageId} className={error ? styles.error : styles.hint} role={error ? 'alert' : undefined}>
          {message}
        </p>
      )}
    </div>
  );
});
