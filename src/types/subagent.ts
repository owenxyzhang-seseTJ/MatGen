/**
 * Sub-agent client-side types and metadata.
 *
 * Mirrors the backend SUB_AGENT_REGISTRY (backend/app/services/subagent/__init__.py)
 * so the UI can render a friendly label + icon before the result event arrives.
 */
export type SubAgentStatus = 'dispatched' | 'running' | 'completed' | 'failed';

export interface SubAgentInfo {
  callId: string;
  name: string;
  status: SubAgentStatus;
  summary?: string;
  result?: Record<string, unknown>;
  error?: string;
  durationMs?: number;
  dispatchedAt: number;
}

export const SUB_AGENT_META: Record<string, { label: string; emoji: string; color: string }> = {
  'literature-researcher': { label: 'Literature Researcher', emoji: '📚', color: '#7c3aed' },
  'vasp-preparer':         { label: 'VASP Preparer',        emoji: '⚛️', color: '#2563eb' },
  'raspa-preparer':        { label: 'RASPA Preparer',       emoji: '🧪', color: '#0891b2' },
  'lammps-preparer':       { label: 'LAMMPS Preparer',      emoji: '🔬', color: '#059669' },
  'gaussian-preparer':     { label: 'Gaussian Preparer',    emoji: '🎯', color: '#db2777' },
  'cp2k-preparer':         { label: 'CP2K Preparer',        emoji: '🧬', color: '#9333ea' },
  'cif-editor':            { label: 'CIF Editor',           emoji: '✏️', color: '#d97706' },
  'amorphous-builder':     { label: 'Amorphous Builder',    emoji: '🫧', color: '#dc2626' },
  'crystal-builder':       { label: 'Crystal Builder',      emoji: '💎', color: '#0d9488' },
  'slab-builder':          { label: 'Slab Builder',         emoji: '🪟', color: '#65a30d' },
  'interface-builder':     { label: 'Interface Builder',    emoji: '🔗', color: '#ca8a04' },
  'molecule-builder':      { label: 'Molecule Builder',     emoji: '🧵', color: '#7c2d12' },
  'packer':                { label: 'Packer',               emoji: '📦', color: '#1d4ed8' },
  'results-analyzer':      { label: 'Results Analyzer',     emoji: '📊', color: '#be185d' },
  'hpc-operator':          { label: 'HPC Operator',         emoji: '🖥️', color: '#b91c1c' },
};

export function subAgentMeta(name: string): { label: string; emoji: string; color: string } {
  return SUB_AGENT_META[name] ?? { label: name, emoji: '🤖', color: '#6b7280' };
}
