import { useTranslation } from 'react-i18next';
import { AdminScreen } from './AdminScreen';
import { useAppStore } from '../stores/useAppStore';

/**
 * Client-side boundary for every AdminScreen entry point, including direct
 * navigation to /admin. App only mounts this component after /auth/me succeeds.
 * The API remains authoritative: every admin endpoint still independently
 * requires owner role and two-factor verification.
 */
export function AdminRoute() {
  const isOwner = useAppStore((state) => state.user.isOwner);
  const { t } = useTranslation();

  if (!isOwner) {
    return (
      <main role="alert" data-testid="admin-route-denied">
        <h1>{t('admin.title')}</h1>
        <p>{t('admin.errors.forbidden')}</p>
        <a href="/">{t('admin.errors.backHome')}</a>
      </main>
    );
  }

  return <AdminScreen />;
}
