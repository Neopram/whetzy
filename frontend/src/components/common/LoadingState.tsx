import React from 'react';
import styles from './LoadingState.module.css';

interface LoadingStateProps {
  message?: string;
  size?: 'sm' | 'md' | 'lg';
  fullScreen?: boolean;
}

export const LoadingState: React.FC<LoadingStateProps> = ({
  message = 'Cargando contenido...',
  size = 'md',
  fullScreen = false,
}) => {
  return (
    <div
      className={`${styles.container} ${fullScreen ? styles.fullScreen : ''} ${styles[size]}`}
      role="status"
      aria-live="polite"
      aria-atomic="true"
    >
      <div className={styles.spinner} aria-hidden="true">
        <div className={styles.glowRing} />
        <div className={styles.innerCore} />
      </div>
      {message && <p className={styles.message}>{message}</p>}
    </div>
  );
};
