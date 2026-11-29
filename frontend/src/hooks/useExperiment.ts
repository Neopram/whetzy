import { useEffect, useState } from 'react'
import { API_BASE_URL, fetchJsonWithTimeout } from '../services/api'

interface ExperimentFlags {
  [experimentName: string]: 'A' | 'B'
}

export function useExperimentFlags() {
  const [flags, setFlags] = useState<ExperimentFlags>({})
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const controller = new AbortController();
    const fetchFlags = async () => {
      try {
        const { response, data } = await fetchJsonWithTimeout<{ flags?: ExperimentFlags }>(
          `${API_BASE_URL}/experiments/flags`,
          { credentials: 'include', signal: controller.signal },
          8_000,
        );
        if (!controller.signal.aborted && response.ok) {
          setFlags(data?.flags || {});
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          console.error('Failed to fetch experiment flags:', error);
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };

    void fetchFlags();
    return () => controller.abort();
  }, [])

  return { flags, loading }
}

export function useVariant(experimentName: string, defaultVariant: 'A' | 'B' = 'A') {
  const { flags } = useExperimentFlags()
  return flags[experimentName] || defaultVariant
}
