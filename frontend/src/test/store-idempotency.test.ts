import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { auth } from '../services/api';
import { useAppStore } from '../stores/useAppStore';

describe('QA-14-002: active-track store mutation idempotency', () => {
  let updateMe: ReturnType<typeof vi.spyOn>;

  beforeEach(() => {
    useAppStore.setState({ activeTrackId: null, selectedTrackId: 'track01' });
    updateMe = vi.spyOn(auth, 'updateMe').mockResolvedValue(
      {} as Awaited<ReturnType<typeof auth.updateMe>>,
    );
  });

  afterEach(() => {
    useAppStore.setState({ activeTrackId: null, selectedTrackId: 'track01' });
    vi.restoreAllMocks();
  });

  it('repeating the same active track sends only one server mutation', () => {
    useAppStore.getState().setActiveTrack('track02');
    useAppStore.getState().setActiveTrack('track02');

    expect(useAppStore.getState().activeTrackId).toBe('track02');
    expect(useAppStore.getState().selectedTrackId).toBe('track02');
    expect(updateMe).toHaveBeenCalledTimes(1);
    expect(updateMe).toHaveBeenCalledWith({ target_track_id: 'track02' });
  });

  it('selecting an already-active track updates browsing state locally without PATCH', () => {
    useAppStore.setState({ activeTrackId: 'track02', selectedTrackId: 'track03' });

    useAppStore.getState().setActiveTrack('track02');

    expect(useAppStore.getState().activeTrackId).toBe('track02');
    expect(useAppStore.getState().selectedTrackId).toBe('track02');
    expect(updateMe).not.toHaveBeenCalled();
  });

  it('switching to a different active track sends one PATCH for the new identity', () => {
    useAppStore.setState({ activeTrackId: 'track02', selectedTrackId: 'track02' });

    useAppStore.getState().setActiveTrack('track03');

    expect(useAppStore.getState().activeTrackId).toBe('track03');
    expect(useAppStore.getState().selectedTrackId).toBe('track03');
    expect(updateMe).toHaveBeenCalledTimes(1);
    expect(updateMe).toHaveBeenCalledWith({ target_track_id: 'track03' });
  });
});
