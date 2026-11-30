import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import { ProfileScreen } from '../pages/ProfileScreen';
import { pushPreferences } from '../services/api';
import { usePushNotifications } from '../hooks/usePushNotifications';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    auth: { ...actual.auth, updateMe: vi.fn().mockResolvedValue({}) },
    gamification: { ...actual.gamification, badges: vi.fn().mockResolvedValue([]) },
    billing: {
      ...actual.billing,
      subscription: vi.fn().mockResolvedValue({ is_premium: false }),
      paddleConfig: vi.fn().mockResolvedValue({ enabled: false, prices: {} }),
    },
    content: { ...actual.content, tracks: vi.fn().mockResolvedValue([]) },
    pushPreferences: {
      get: vi.fn().mockResolvedValue({ push_streak_enabled: true }),
      update: vi.fn().mockResolvedValue({ push_streak_enabled: false }),
    },
  };
});

vi.mock('../hooks/usePushNotifications', () => ({
  usePushNotifications: vi.fn(),
}));

const preferences = pushPreferences as unknown as {
  get: ReturnType<typeof vi.fn>;
  update: ReturnType<typeof vi.fn>;
};
const pushHook = usePushNotifications as unknown as ReturnType<typeof vi.fn>;

const pushState = {
  supported: true,
  permission: 'granted',
  subscribed: true,
  subscribe: vi.fn().mockResolvedValue(true),
  unsubscribe: vi.fn().mockResolvedValue(undefined),
};

beforeEach(async () => {
  await i18n.changeLanguage('es');
  preferences.get.mockReset().mockResolvedValue({ push_streak_enabled: true });
  preferences.update.mockReset().mockResolvedValue({ push_streak_enabled: false });
  pushState.subscribe.mockReset().mockResolvedValue(true);
  pushState.unsubscribe.mockReset().mockResolvedValue(undefined);
  pushHook.mockReturnValue(pushState);
});

afterEach(cleanup);

describe('Perfil — baja segura de recordatorios push', () => {
  it('no habilita el interruptor ni inventa un valor si no puede cargar la preferencia', async () => {
    preferences.get.mockRejectedValueOnce(new Error('preferences_unavailable'));
    render(<ProfileScreen />);

    const toggle = await screen.findByRole('switch', { name: 'Recordatorios de racha' });
    expect(toggle).toHaveAttribute('aria-busy', 'false');
    expect(toggle).toBeDisabled();
    expect(toggle).toHaveAttribute('aria-checked', 'false');
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'No pudimos consultar o guardar esta preferencia',
    );

    fireEvent.click(toggle);
    expect(pushState.subscribe).not.toHaveBeenCalled();
    expect(pushState.unsubscribe).not.toHaveBeenCalled();
    expect(preferences.update).not.toHaveBeenCalled();
  });

  it('no desactiva la preferencia remota si el DELETE de push no se confirma', async () => {
    pushState.unsubscribe.mockRejectedValue(new Error('push_unsubscribe_failed'));
    render(<ProfileScreen />);

    const toggle = await screen.findByRole('switch', { name: 'Recordatorios de racha' });
    expect(toggle).toHaveAttribute('aria-checked', 'true');

    fireEvent.click(toggle);
    expect(await screen.findByRole('alert')).toBeInTheDocument();

    expect(pushState.unsubscribe).toHaveBeenCalledOnce();
    expect(preferences.update).not.toHaveBeenCalled();
    expect(toggle).toHaveAttribute('aria-checked', 'true');
  });

  it('confirma primero la baja de push y después guarda la preferencia apagada', async () => {
    const order: string[] = [];
    pushState.unsubscribe.mockImplementation(async () => { order.push('unsubscribe'); });
    preferences.update.mockImplementation(async () => {
      order.push('preference');
      return { push_streak_enabled: false };
    });
    render(<ProfileScreen />);

    const toggle = await screen.findByRole('switch', { name: 'Recordatorios de racha' });
    fireEvent.click(toggle);

    await waitFor(() => expect(toggle).toHaveAttribute('aria-checked', 'false'));
    expect(order).toEqual(['unsubscribe', 'preference']);
    expect(preferences.update).toHaveBeenCalledWith(false);
  });
});
