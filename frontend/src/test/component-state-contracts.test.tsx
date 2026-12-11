import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorState } from '../components/common/ErrorState';
import { LoadingState } from '../components/common/LoadingState';
import { StatusChip } from '../components/common/StatusChip';

beforeEach(async () => {
  await i18n.changeLanguage('es');
});

afterEach(cleanup);

describe('QA-14-001: accessible component state contracts', () => {
  it('announces the supplied loading message in a polite, atomic status region', () => {
    render(<LoadingState message="Cargando lecciones del curso" />);

    const status = screen.getByRole('status');
    expect(status).toHaveAttribute('aria-live', 'polite');
    expect(status).toHaveAttribute('aria-atomic', 'true');
    expect(status).toHaveTextContent('Cargando lecciones del curso');
    expect(status.querySelector('[aria-hidden="true"]')).toBeInTheDocument();
  });

  it('presents an empty state with a heading and a keyboard-operable action', () => {
    const onAction = vi.fn();
    const { container } = render(
      <EmptyState
        icon="📁"
        title="Sin proyectos"
        description="Todavía no has creado un proyecto."
        actionLabel="Crear proyecto"
        onAction={onAction}
      />,
    );

    expect(screen.getByRole('heading', { level: 3, name: 'Sin proyectos' })).toBeInTheDocument();
    expect(screen.getByText('Todavía no has creado un proyecto.')).toBeInTheDocument();
    expect(container.querySelector('[aria-hidden="true"]')).toHaveTextContent('📁');

    const action = screen.getByRole('button', { name: 'Crear proyecto' });
    expect(action).toHaveAttribute('type', 'button');
    fireEvent.click(action);
    expect(onAction).toHaveBeenCalledOnce();
  });

  it('does not render a dead empty-state action when no handler exists', () => {
    render(<EmptyState title="Sin resultados" actionLabel="Volver a intentar" />);

    expect(screen.getByRole('heading', { level: 3, name: 'Sin resultados' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Volver a intentar' })).toBeNull();
  });

  it('announces failures as alerts and invokes an explicit retry action', () => {
    const onRetry = vi.fn();
    render(<ErrorState message="No se pudo cargar el progreso" retryLabel="Reintentar" onRetry={onRetry} />);

    const alert = screen.getByRole('alert');
    expect(alert).toHaveTextContent('No se pudo cargar el progreso');
    expect(alert.querySelector('[aria-hidden="true"]')).toBeInTheDocument();
    expect(alert).not.toHaveAttribute('data-status', 'success');

    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));
    expect(onRetry).toHaveBeenCalledOnce();
  });

  it.each(['es', 'en'] as const)('uses a real translated retry name in %s', async (language) => {
    await i18n.changeLanguage(language);
    const retryName = i18n.t('common.retry');
    expect(retryName).not.toBe('common.retry');

    render(<ErrorState message="A recoverable error occurred" onRetry={() => undefined} />);
    expect(screen.getByRole('button', { name: retryName })).toBeInTheDocument();
  });

  it('shows success as text plus an explicit machine-readable state', () => {
    render(<StatusChip status="success">Guardado</StatusChip>);

    const status = screen.getByText('Guardado');
    expect(status).toHaveAttribute('data-status', 'success');
    expect(status).toHaveTextContent('Guardado');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it.each(['progress', 'warning', 'error', 'info'] as const)(
    'does not collapse the %s state into success',
    (state) => {
      render(<StatusChip status={state}>{`Estado ${state}`}</StatusChip>);

      const status = screen.getByText(`Estado ${state}`);
      expect(status).toHaveAttribute('data-status', state);
      expect(status).not.toHaveAttribute('data-status', 'success');
    },
  );
});
