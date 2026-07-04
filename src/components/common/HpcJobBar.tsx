/**
 * HpcJobBar — Compact HPC job progress strip for the left sidebar.
 *
 * Shows polished mini cards for each running/submitted/queued HPC job.
 */
import React, { useEffect, useState, useCallback, useMemo } from 'react';
import { Tooltip } from 'antd';
import {
  CloudServerOutlined,
  LoadingOutlined,
  CheckCircleFilled,
  ClockCircleOutlined,
} from '@ant-design/icons';
import { listHpcJobs, getHpcJobHeartbeat, getHpcPollingConfig, type HpcJobRecord, type HpcPollingConfig } from '@/services/api';
import { normalizeProgressPercent } from '@/utils/hpcProgress';

interface HeartbeatData {
  progress: number;
  convergence_status: string;
  elapsed_seconds: number;
  estimated_remaining_seconds: number;
  convergence_metrics?: {
    criterion_description: string;
    convergence_criterion_met: boolean;
  };
}

const JOB_ICONS: Record<string, { icon: string; color: string; label: string }> = {
  vasp:   { icon: '⚛️', color: '#2563eb', label: 'VASP' },
  raspa:  { icon: '🧪', color: '#0891b2', label: 'RASPA' },
  cp2k:   { icon: '🧬', color: '#9333ea', label: 'CP2K' },
  lammps: { icon: '🔬', color: '#059669', label: 'LAMMPS' },
  gaussian: { icon: '🎯', color: '#db2777', label: 'Gaussian' },
};

const DEFAULT_POLLING_CONFIG: HpcPollingConfig = { running: 15, submitted: 30, queued: 60 };

function pollingMsForJobs(jobs: HpcJobRecord[], config: HpcPollingConfig): number {
  const active = jobs.filter((job) => ['submitted', 'queued', 'running'].includes(job.status));
  const seconds = active.length
    ? Math.min(...active.map((job) => {
        if (job.status === 'queued') return config.queued;
        if (job.status === 'submitted') return config.submitted;
        return config.running;
      }))
    : config.running;
  return Math.max(5000, seconds * 1000);
}

function detectJobIcon(calcType: string): { icon: string; color: string; label: string } {
  const lower = (calcType || '').toLowerCase();
  for (const [key, val] of Object.entries(JOB_ICONS)) {
    if (lower.includes(key)) return val;
  }
  return { icon: '☁️', color: '#6b7280', label: calcType || 'HPC' };
}

const HpcJobBar: React.FC = () => {
  const [jobs, setJobs] = useState<HpcJobRecord[]>([]);
  const [heartbeats, setHeartbeats] = useState<Record<string, HeartbeatData>>({});
  const [expanded, setExpanded] = useState(true);
  const [pollingConfig, setPollingConfig] = useState<HpcPollingConfig>(DEFAULT_POLLING_CONFIG);

  const refresh = useCallback(async () => {
    try {
      const all = await listHpcJobs();
      const active = all.filter((j) => ['submitted', 'queued', 'running'].includes(j.status));
      setJobs(active);
      if (active.length === 0) return;

      const hbMap: Record<string, HeartbeatData> = {};
      await Promise.all(active.map(async (job) => {
        try { const hb = await getHpcJobHeartbeat(job.jobId); hbMap[job.jobId] = hb; } catch {}
      }));
      setHeartbeats((prev) => ({ ...prev, ...hbMap }));
    } catch {}
  }, []);

  useEffect(() => {
    let cancelled = false;
    const loadConfig = async () => {
      try {
        const cfg = await getHpcPollingConfig();
        if (!cancelled) setPollingConfig(cfg);
      } catch {}
    };
    const onConfigChanged = (event: Event) => {
      const next = (event as CustomEvent<HpcPollingConfig>).detail;
      if (next) setPollingConfig(next);
      else void loadConfig();
    };

    void loadConfig();
    window.addEventListener('matgen:hpc-polling-changed', onConfigChanged);
    return () => {
      cancelled = true;
      window.removeEventListener('matgen:hpc-polling-changed', onConfigChanged);
    };
  }, []);

  const pollingMs = useMemo(() => pollingMsForJobs(jobs, pollingConfig), [jobs, pollingConfig]);

  useEffect(() => {
    let cancelled = false;
    let intervalId: ReturnType<typeof setInterval> | null = null;

    const start = async () => {
      if (cancelled) return;
      await refresh();

      if (cancelled) return;
      intervalId = setInterval(refresh, pollingMs);
    };

    void start();

    return () => {
      cancelled = true;
      if (intervalId) clearInterval(intervalId);
    };
  }, [refresh, pollingMs]);

  if (jobs.length === 0) {
    return (
      <div style={{
        padding: '6px 10px 8px',
        borderTop: '1px solid var(--matgen-color-border-secondary)',
        background: 'var(--matgen-color-bg-container)',
      }}>
        <div style={{
          display: 'flex', alignItems: 'center', gap: 6,
          padding: '6px 2px', fontSize: 11, fontWeight: 600,
          color: 'var(--matgen-color-text-tertiary)',
        }}>
          <CloudServerOutlined style={{ fontSize: 12 }} />
          <span style={{ flex: 1 }}>HPC Jobs</span>
          <span style={{
            fontSize: 10, color: 'var(--matgen-color-text-quaternary)',
            background: 'var(--matgen-color-bg-muted)',
            borderRadius: 8, padding: '1px 7px',
          }}>idle</span>
        </div>
      </div>
    );
  }

  const jobColors = ['#2563eb', '#0891b2', '#9333ea', '#059669', '#db2777', '#d97706'];

  return (
    <div style={{
      padding: '6px 10px 8px',
      borderTop: '1px solid var(--matgen-color-border-secondary)',
      background: 'var(--matgen-color-bg-container)',
    }}>
      {/* Section header */}
      <button
        onClick={() => setExpanded((v) => !v)}
        style={{
          width: '100%', display: 'flex', alignItems: 'center', gap: 5,
          background: 'none', border: 'none', cursor: 'pointer',
          padding: '4px 2px 6px', textAlign: 'left',
        }}
      >
        <span style={{
          width: 6, height: 6, borderRadius: '50%',
          background: '#22c55e', display: 'inline-block',
          animation: jobs.some(j => j.status === 'running') ? 'matgen-progress-pulse 1.8s ease-in-out infinite' : 'none',
        }} />
        <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--matgen-color-text-secondary)', flex: 1 }}>
          Jobs
        </span>
        <span style={{
          fontSize: 10, color: 'var(--matgen-color-text-tertiary)',
          background: 'var(--matgen-color-bg-muted)',
          borderRadius: 8, padding: '0 6px', lineHeight: '16px',
        }}>
          {jobs.length}
        </span>
        <span style={{
          fontSize: 9, color: 'var(--matgen-color-text-quaternary)',
          transition: 'transform 0.2s',
          transform: expanded ? 'rotate(0deg)' : 'rotate(-90deg)',
        }}>▼</span>
      </button>

      {/* Job cards */}
      {expanded && jobs.map((job, idx) => {
        const hb = heartbeats[job.jobId];
        const metadata = (job.metadata || {}) as Record<string, unknown>;
        const pct = normalizeProgressPercent(hb?.progress ?? metadata.progress, job.status);
        const meta = detectJobIcon(job.calcType || '');
        const elapsed = hb?.elapsed_seconds ?? 0;
        const remaining = hb?.estimated_remaining_seconds ?? 0;
        const eta = remaining > 0 ? `~${Math.round(remaining / 60)}m` : '';
        const converged = hb?.convergence_metrics?.convergence_criterion_met;
        const statusText = hb?.convergence_status || job.status;
        const barColor = converged ? '#22c55e' : jobColors[idx % jobColors.length];

        return (
          <Tooltip
            key={job.jobId}
            placement="right"
            color="rgba(0,0,0,0.85)"
            title={
              <div style={{ fontSize: 11, lineHeight: 1.7 }}>
                <div><b>{meta.label}</b> #{job.jobId}</div>
                <div>{statusText}</div>
                <div>⏱ {Math.floor(elapsed / 60)}m {elapsed % 60}s</div>
                {eta ? <div>⏳ ETA {eta}</div> : null}
                {hb?.convergence_metrics?.criterion_description ?
                  <div style={{ color: converged ? '#86efac' : '#fde68a', marginTop: 2 }}>
                    {converged ? '✓ ' : ''}{hb.convergence_metrics.criterion_description}
                  </div> : null}
              </div>
            }
          >
            <div style={{
              display: 'flex', alignItems: 'center', gap: 6,
              padding: '5px 6px', marginBottom: 3,
              borderRadius: 6,
              background: 'var(--matgen-color-bg-muted)',
              border: '1px solid var(--matgen-color-border-secondary)',
              cursor: 'pointer',
              transition: 'border-color 0.2s, box-shadow 0.2s',
            }}
              onMouseEnter={(e) => { e.currentTarget.style.borderColor = barColor; e.currentTarget.style.boxShadow = `0 0 0 1px ${barColor}20`; }}
              onMouseLeave={(e) => { e.currentTarget.style.borderColor = 'var(--matgen-color-border-secondary)'; e.currentTarget.style.boxShadow = 'none'; }}
            >
              {/* Icon badge */}
              <span style={{ fontSize: 14, lineHeight: 1, flexShrink: 0 }}>{meta.icon}</span>

              {/* Text area */}
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 2 }}>
                  <span style={{
                    fontSize: 10, fontWeight: 600,
                    color: 'var(--matgen-color-text-base)',
                    overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                  }}>
                    {meta.label}
                  </span>
                  <span style={{
                    fontSize: 9, fontWeight: 700,
                    color: barColor,
                    fontVariantNumeric: 'tabular-nums',
                  }}>
                    {pct}%
                  </span>
                </div>

                {/* Progress bar rail */}
                <div style={{
                  height: 3, borderRadius: 2,
                  background: 'var(--matgen-color-border-secondary)',
                  overflow: 'hidden', position: 'relative',
                }}>
                  <div style={{
                    width: `${pct}%`, height: '100%',
                    borderRadius: 2,
                    background: `linear-gradient(90deg, ${barColor}88, ${barColor})`,
                    transition: 'width 1.2s cubic-bezier(0.4, 0, 0.2, 1)',
                  }} />
                  {pct > 0 && pct < 98 && !converged && (
                    <div style={{
                      position: 'absolute', top: 0, left: `${pct}%`,
                      width: 3, height: 3, borderRadius: 1,
                      background: '#fff',
                      transform: 'translateX(-50%)',
                      animation: 'matgen-progress-pulse 1.8s ease-in-out infinite',
                    }} />
                  )}
                </div>
              </div>

              {/* Animated spinner for running */}
              {job.status === 'running' && !converged && (
                <span style={{ flexShrink: 0, color: barColor, fontSize: 10, display: 'flex' }}>
                  <LoadingOutlined />
                </span>
              )}
              {converged && (
                <span style={{ flexShrink: 0, color: '#22c55e', fontSize: 12, display: 'flex' }}>
                  <CheckCircleFilled />
                </span>
              )}
              {job.status === 'queued' && (
                <span style={{ flexShrink: 0, color: '#faad14', fontSize: 11, display: 'flex' }}>
                  <ClockCircleOutlined />
                </span>
              )}
            </div>
          </Tooltip>
        );
      })}
    </div>
  );
};

export default HpcJobBar;
