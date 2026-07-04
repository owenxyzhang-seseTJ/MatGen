const ACTIVE_STATUSES = new Set(['submitted', 'queued', 'running']);

export function normalizeProgressPercent(value: unknown, status = 'unknown'): number {
  const numeric = Number(value);
  const ratio = Number.isFinite(numeric)
    ? (numeric > 1 ? numeric / 100 : numeric)
    : 0;
  const pct = Math.round(Math.max(0, Math.min(1, ratio)) * 100);
  if (pct > 0) return pct;
  if (status === 'running') return 2;
  if (ACTIVE_STATUSES.has(status)) return 1;
  return 0;
}
