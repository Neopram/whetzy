import styles from './Switch.module.css';

interface SwitchProps {
  /** Nombre visible y accesible del interruptor. */
  label: string;
  on: boolean;
  onToggle: () => void;
}

/** Interruptor con nombre (role="switch"). El estado no depende solo del color:
 *  la perilla cambia de lado y lleva una marca (✓ / –) además del fondo. */
export function Switch({ label, on, onToggle }: SwitchProps) {
  return (
    <div className={styles.row}>
      <span>{label}</span>
      <button type="button" role="switch" aria-checked={on} aria-label={label} className={styles.toggle} onClick={onToggle}>
        <span className={styles.knob} aria-hidden="true">{on ? '✓' : '–'}</span>
      </button>
    </div>
  );
}
