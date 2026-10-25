import { forwardRef } from 'react';
import { emit } from '../../lib/feedbackFx';
import styles from './Button.module.css';

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'success' | 'text';
type Size = 'xs' | 'sm' | 'md' | 'lg' | 'xl';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  full?: boolean;
  loading?: boolean;
  iconOnly?: boolean;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      variant = 'primary',
      size = 'md',
      full = false,
      loading = false,
      iconOnly = false,
      leftIcon,
      rightIcon,
      children,
      disabled,
      className = '',
      onPointerDown,
      ...rest
    },
    ref
  ) => {
    const cls = [
      styles.btn,
      styles[variant],
      styles[size],
      full ? styles.full : '',
      iconOnly ? styles.icon : '',
      className,
    ]
      .filter(Boolean)
      .join(' ');

    // 47.1: un <button> sin framer. El gesto de pulsar es el relieve que se
    // hunde (Button.module.css); encoger además era un gesto doble.
    return (
      <button
        ref={ref}
        className={cls}
        disabled={disabled || loading}
        aria-busy={loading || undefined}
        // 47.2: el toque es nivel 0 del bus: no suena, solo vibra en nativo.
        onPointerDown={(e) => { emit({ type: 'tap' }); onPointerDown?.(e); }}
        {...rest}
      >
        {loading ? (
          <>
            <span className={styles.spinner} aria-hidden="true" />
            {/* El texto se queda para el lector de pantalla: sin él, el botón
                no tenía nombre mientras cargaba (axe button-name, 34.8). */}
            <span className="visually-hidden">{children}</span>
          </>
        ) : (
          <>
            {leftIcon}
            {children}
            {rightIcon}
          </>
        )}
      </button>
    );
  }
);

Button.displayName = 'Button';
