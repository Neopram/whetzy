import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { AdminRoute } from '../pages/AdminRoute';
import InstructorScreen from '../pages/InstructorScreen';
import { useAppStore } from '../stores/useAppStore';

vi.mock('../pages/AdminScreen', () => ({
  AdminScreen: () => <div data-testid="admin-screen">Command Center</div>,
}));

vi.mock('../components/instructor/InstructorPanel', () => ({
  default: () => <div data-testid="instructor-panel">Instructor workspace</div>,
}));

vi.mock('../components/common/NeonArt', () => ({
  DecorPiece: () => null,
}));

const initialUser = useAppStore.getInitialState().user;

beforeEach(async () => {
  await i18n.changeLanguage('es');
  useAppStore.setState((state) => ({
    user: {
      ...state.user,
      id: 'route-authz-user',
      isOwner: false,
      canCreateCourses: false,
    },
  }));
});

afterEach(() => {
  cleanup();
  useAppStore.setState((state) => ({
    user: { ...state.user, ...initialUser },
    currentScreen: 'home',
  }));
});

describe('autorización de rutas y pantallas protegidas', () => {
  it('un usuario normal no puede montar el Command Center al abrir /admin directamente', () => {
    render(<AdminRoute />);

    expect(screen.getByTestId('admin-route-denied')).toHaveTextContent(
      'Este panel es solo para la cuenta del dueño.',
    );
    expect(screen.queryByTestId('admin-screen')).not.toBeInTheDocument();
  });

  it('el límite de Admin solo permite montar el Command Center cuando /auth/me ha confirmado isOwner', () => {
    useAppStore.getState().updateUser({ isOwner: true });

    render(<AdminRoute />);

    expect(screen.getByTestId('admin-screen')).toBeInTheDocument();
    expect(screen.queryByTestId('admin-route-denied')).not.toBeInTheDocument();
  });

  it('retira inmediatamente Admin cuando el estado de propietario cambia durante la sesión', async () => {
    useAppStore.getState().updateUser({ isOwner: true });
    render(<AdminRoute />);
    expect(screen.getByTestId('admin-screen')).toBeInTheDocument();

    useAppStore.getState().updateUser({ isOwner: false });

    await waitFor(() => {
      expect(screen.queryByTestId('admin-screen')).not.toBeInTheDocument();
      expect(screen.getByTestId('admin-route-denied')).toBeInTheDocument();
    });
  });

  it('un creador sin rol Owner no puede entrar en Admin aunque sí pueda usar Instructor', () => {
    useAppStore.getState().updateUser({ canCreateCourses: true, isOwner: false });

    render(<AdminRoute />);

    expect(screen.queryByTestId('admin-screen')).not.toBeInTheDocument();
    expect(screen.getByTestId('admin-route-denied')).toBeInTheDocument();
  });

  it('Instructor bloquea el deep-link interno si canCreateCourses es falso', () => {
    render(<InstructorScreen />);

    expect(screen.getByRole('alert')).toHaveTextContent(
      'Esta sección es solo para creadores de cursos y tu cuenta aún no tiene ese permiso.',
    );
    expect(screen.queryByTestId('instructor-panel')).not.toBeInTheDocument();
  });

  it('Instructor solo monta el panel cuando canCreateCourses está concedido', () => {
    useAppStore.getState().updateUser({ canCreateCourses: true });

    render(<InstructorScreen />);

    expect(screen.getByTestId('instructor-panel')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });
});
