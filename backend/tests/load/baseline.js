// Compatibility entry point: the legacy 1,000-VU mixed workload was stale,
// malformed and included live tutor calls. Reuse the guarded read-only workload.
export { default, options, setup, handleSummary } from './api_latency.js';
