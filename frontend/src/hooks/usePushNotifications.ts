/**
 * Web Push subscription management (3.3).
 *
 * Registers the current user for Web Push via VAPID.  The hook:
 *   1. Fetches the VAPID public key from the backend.
 *   2. Calls Notification.requestPermission() if not yet granted.
 *   3. Subscribes via PushManager and POSTs the subscription to /push/subscribe.
 *   4. On unsubscribe, calls DELETE /push/subscribe and removes the local sub.
 *
 * Usage:
 *   const { supported, permission, subscribe, unsubscribe } = usePushNotifications();
 */

import { useCallback, useEffect, useState } from 'react';
import { API_BASE_URL, fetchJsonWithTimeout } from '../services/api';

const API_BASE = `${API_BASE_URL}/push`;
const PUSH_READ_TIMEOUT_MS = 8_000;
const PUSH_MUTATION_TIMEOUT_MS = 12_000;
const BROWSER_PUSH_TIMEOUT_MS = 12_000;
const BROWSER_PERMISSION_TIMEOUT_MS = 60_000;

async function withBrowserTimeout<T>(operation: Promise<T>, timeoutMs = BROWSER_PUSH_TIMEOUT_MS): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  try {
    return await Promise.race([
      operation,
      new Promise<T>((_, reject) => {
        timer = setTimeout(() => reject(new Error('push_browser_operation_timed_out')), timeoutMs);
      }),
    ]);
  } finally {
    if (timer !== undefined) clearTimeout(timer);
  }
}

async function fetchVapidKey(): Promise<string | null> {
  try {
    const { response, data } = await fetchJsonWithTimeout<{ vapid_public_key?: string }>(
      `${API_BASE}/vapid-key`,
      { credentials: 'include' },
      PUSH_READ_TIMEOUT_MS,
    );
    if (!response.ok || typeof data?.vapid_public_key !== 'string') return null;
    return data.vapid_public_key;
  } catch {
    return null;
  }
}

// `<ArrayBuffer>` explícito: desde TypeScript 7 un `Uint8Array` a secas puede ir sobre
// SharedArrayBuffer y `applicationServerKey` lo rechaza (tsc -b rompía el build, 2026-10-02).
function urlBase64ToUint8Array(base64String: string): Uint8Array<ArrayBuffer> {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const raw = atob(base64);
  return Uint8Array.from([...raw].map((c) => c.charCodeAt(0)));
}

async function postSubscription(sub: PushSubscription): Promise<void> {
  const { endpoint, keys } = sub.toJSON() as {
    endpoint: string;
    keys: { p256dh: string; auth: string };
  };
  const { response } = await fetchJsonWithTimeout(
    `${API_BASE}/subscribe`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ endpoint, keys }),
    },
    PUSH_MUTATION_TIMEOUT_MS,
  );
  if (!response.ok) throw new Error(`push_subscribe_failed_${response.status}`);
}

async function deleteSubscription(endpoint: string): Promise<void> {
  const { response } = await fetchJsonWithTimeout(
    `${API_BASE}/subscribe`,
    {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ endpoint }),
    },
    PUSH_MUTATION_TIMEOUT_MS,
  );
  // DELETE is idempotent; 404 means the server already has no matching row.
  if (!response.ok && response.status !== 404) {
    throw new Error(`push_unsubscribe_failed_${response.status}`);
  }
}

export interface PushState {
  supported: boolean;
  permission: NotificationPermission | 'unsupported';
  subscribed: boolean;
  subscribe: () => Promise<boolean>;
  unsubscribe: () => Promise<void>;
}

export function usePushNotifications(): PushState {
  const supported =
    typeof window !== 'undefined' &&
    'serviceWorker' in navigator &&
    'PushManager' in window &&
    'Notification' in window;

  const [permission, setPermission] = useState<NotificationPermission | 'unsupported'>(
    supported ? Notification.permission : 'unsupported',
  );
  const [subscribed, setSubscribed] = useState(false);

  useEffect(() => {
    if (!supported) return;
    let active = true;
    void withBrowserTimeout(navigator.serviceWorker.ready)
      .then((reg) => withBrowserTimeout(reg.pushManager.getSubscription()))
      .then((sub) => { if (active) setSubscribed(sub !== null); })
      .catch(() => undefined);
    return () => { active = false; };
  }, [supported]);

  const subscribe = useCallback(async (): Promise<boolean> => {
    if (!supported) return false;
    const vapidKey = await fetchVapidKey();
    if (!vapidKey) return false;

    let perm = Notification.permission;
    if (perm === 'default') {
      perm = await withBrowserTimeout(Notification.requestPermission(), BROWSER_PERMISSION_TIMEOUT_MS);
      setPermission(perm);
    }
    if (perm !== 'granted') return false;

    try {
      const reg = await withBrowserTimeout(navigator.serviceWorker.ready);
      // Reuse a browser subscription when it already exists; PushManager rejects
      // subscribe() for an existing subscription in several browser engines.
      const existing = await withBrowserTimeout(reg.pushManager.getSubscription());
      let sub = existing;
      if (!sub) {
        const subscribePromise = reg.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlBase64ToUint8Array(vapidKey),
        });
        try {
          sub = await withBrowserTimeout(subscribePromise);
        } catch (error) {
          // PushManager.subscribe() cannot be aborted. If the browser completes
          // after our UI deadline, remove the late local subscription so it
          // cannot outlive an operation the backend never confirmed.
          void subscribePromise
            .then((lateSubscription) => lateSubscription.unsubscribe())
            .catch(() => undefined);
          throw error;
        }
      }
      await postSubscription(sub);
      setSubscribed(true);
      return true;
    } catch {
      return false;
    }
  }, [supported]);

  const unsubscribe = useCallback(async (): Promise<void> => {
    if (!supported) return;
    const reg = await withBrowserTimeout(navigator.serviceWorker.ready);
    const sub = await withBrowserTimeout(reg.pushManager.getSubscription());
    if (!sub) {
      setSubscribed(false);
      return;
    }
    // Do not remove the browser subscription until the server confirms the
    // idempotent DELETE (or 404). On timeout, keep local state for reconciliation.
    await deleteSubscription(sub.endpoint);
    const removed = await withBrowserTimeout(sub.unsubscribe());
    if (!removed) throw new Error('push_local_unsubscribe_failed');
    setSubscribed(false);
  }, [supported]);

  return { supported, permission, subscribed, subscribe, unsubscribe };
}
