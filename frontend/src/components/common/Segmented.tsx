import styles from './Segmented.module.css';

export interface SegmentedOption<V extends string | number> {
  value: V;
  label: React.ReactNode;
  /** Nombre accesible si el texto visible no basta (p. ej. «0 · Nada»). */
  ariaLabel?: string;
}

interface SegmentedProps<V extends string | number> {
  options: SegmentedOption<V>[];
  value: V;
  onChange: (value: V) => void;
  /** id del texto visible que nombra el grupo. */
  labelledBy: string;
}

/** Selector de una opción entre pocas (grupo de botones con aria-pressed). La
 *  elegida se marca con fondo, trazo inferior y negrita, no solo con color. */
export function Segmented<V extends string | number>({ options, value, onChange, labelledBy }: SegmentedProps<V>) {
  return (
    <div className={styles.seg} role="group" aria-labelledby={labelledBy}>
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          className={styles.segBtn}
          aria-pressed={value === o.value}
          aria-label={o.ariaLabel}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
