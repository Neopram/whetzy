import { useTranslation } from 'react-i18next';
import { Button } from './Button';
import styles from './Pagination.module.css';

/** Un hueco entre páginas que no se muestran. */
export const GAP = 'gap' as const;
export type PageItem = number | typeof GAP;

/**
 * Qué páginas se pintan: la primera, la última y las de alrededor de la actual
 * (`siblings` a cada lado). Entre dos números no contiguos va un hueco. Con
 * pocas páginas salen todas. Un hueco que se saltaría una sola página se
 * rellena con esa página. Función pura para probarla sin render.
 */
export function pageWindow(page: number, pages: number, siblings = 1): PageItem[] {
  const total = Math.max(1, Math.floor(pages));
  const current = Math.min(Math.max(1, Math.floor(page)), total);
  const shown = new Set<number>([1, total]);
  for (let p = current - siblings; p <= current + siblings; p += 1) {
    if (p >= 1 && p <= total) shown.add(p);
  }
  const sorted = [...shown].sort((a, b) => a - b);
  const items: PageItem[] = [];
  sorted.forEach((p, i) => {
    if (i > 0) {
      const skipped = p - sorted[i - 1] - 1;
      // Un «…» que esconde una sola página es peor que enseñarla.
      if (skipped === 1) items.push(p - 1);
      else if (skipped > 1) items.push(GAP);
    }
    items.push(p);
  });
  return items;
}

interface Props {
  /** Página actual, desde 1. */
  page: number;
  /** Cuántas páginas hay. Con una o ninguna no se pinta nada. */
  pages: number;
  onPage: (page: number) => void;
  /** Páginas visibles a cada lado de la actual. */
  siblings?: number;
}

/**
 * 53.13 b (ADR-87 #9): paginación con números. Las acciones son el `Button`
 * común (34.3); la página actual lleva `aria-current="page"` y fondo de marca,
 * no solo color. Para el «Anterior · Página X de Y · Siguiente» del panel del
 * dueño sigue el `Pager` propio (terreno de Panel).
 */
export function Pagination({ page, pages, onPage, siblings = 1 }: Props) {
  const { t } = useTranslation();
  const total = Math.max(1, Math.floor(pages));
  if (total <= 1) return null;
  const current = Math.min(Math.max(1, Math.floor(page)), total);
  const items = pageWindow(current, total, siblings);
  return (
    <nav className={styles.nav} aria-label={t('ui.pagination.label')}>
      <Button
        type="button"
        variant="ghost"
        size="md"
        disabled={current <= 1}
        onClick={() => onPage(current - 1)}
      >
        {t('ui.pagination.prev')}
      </Button>
      <ul className={styles.list}>
        {items.map((item, i) =>
          item === GAP ? (
            <li key={`gap-${i}`} className={styles.gap} aria-hidden="true">…</li>
          ) : (
            <li key={item}>
              <Button
                type="button"
                variant={item === current ? 'primary' : 'ghost'}
                size="md"
                className={styles.num}
                aria-label={t('ui.pagination.goTo', { page: item })}
                aria-current={item === current ? 'page' : undefined}
                onClick={() => onPage(item)}
              >
                {item}
              </Button>
            </li>
          ),
        )}
      </ul>
      <Button
        type="button"
        variant="ghost"
        size="md"
        disabled={current >= total}
        onClick={() => onPage(current + 1)}
      >
        {t('ui.pagination.next')}
      </Button>
    </nav>
  );
}
