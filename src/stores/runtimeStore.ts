/**
 * Runtime Store — Urania Runtime State (Single Source of Truth)
 *
 * Consolidates Urania agent status + backend status polling so that
 * TopBar / LeftRail / StatusBar all read from one place instead
 * of each spawning their own timers.
 */
import { create } from 'zustand';
import { getAgentStatus } from '@/services/api';
import type { BackendStatus, UraniaStatus } from '@/types';

// ─── Module-level poll timer (avoids closure-in-setInterval issues) ───
let _pollTimer: ReturnType<typeof setInterval> | null = null;
const POLL_MS = 2000; // 2 s

interface RuntimeState {
  // ─── Backend ───
  backendStatus: BackendStatus;

  // ─── Urania agent ───
  uraniaStatus: UraniaStatus;
  uraniaPlanner: 'runtime-rpc' | 'urania-rpc' | 'llm' | 'mock';
  uraniaCommand: string;

  // ─── Models ───
  models: string[];
  activeModel: string;

  // ─── Runtime metrics ───
  uptime: number;
  memoryUsage: number;

  // ─── Bookkeeping ───
  lastRefresh: number;

  // ─── Actions ───
  refresh: () => Promise<void>;
  startPolling: () => void;
  stopPolling: () => void;
  setActiveModel: (name: string) => void;
  setBackendStatus: (status: BackendStatus) => void;
  setModels: (models: string[]) => void;
}

function mapUraniaStatus(status: 'online' | 'offline' | 'error'): UraniaStatus {
  if (status === 'online') return 'online';
  if (status === 'error') return 'error';
  return 'offline';
}

// ─── Polling helpers (module-level, called from App.tsx) ───
function startPolling() {
  if (_pollTimer !== null) return;
  // Fire immediately, then every POLL_MS
  void useRuntimeStore.getState().refresh();
  _pollTimer = setInterval(() => {
    void useRuntimeStore.getState().refresh();
  }, POLL_MS);
}

function stopPolling() {
  if (_pollTimer === null) return;
  clearInterval(_pollTimer);
  _pollTimer = null;
}

export const useRuntimeStore = create<RuntimeState>((set) => ({
  backendStatus: 'stopped',
  uraniaStatus: 'offline',
  uraniaPlanner: 'mock',
  uraniaCommand: '',
  models: [],
  activeModel: '',
  uptime: 0,
  memoryUsage: 0,
  lastRefresh: 0,

  refresh: async () => {
    // Backend status — only available inside Electron.
    if (typeof window !== 'undefined' && window.matgen?.backend) {
      try {
        const bs = await window.matgen.backend.getStatus();
        set({ backendStatus: bs });
      } catch {
        set({ backendStatus: 'error' });
      }
    }

    try {
      const data = await getAgentStatus();
      set({
        backendStatus: 'running',
        uraniaStatus: mapUraniaStatus(data.status),
        uraniaPlanner: data.planner,
        uraniaCommand: data.command,
        lastRefresh: Date.now(),
      });
    } catch {
      set({ uraniaStatus: 'offline', backendStatus: 'stopped', lastRefresh: Date.now() });
    }
  },

  startPolling,
  stopPolling,

  setActiveModel: (name) => set({ activeModel: name }),
  setBackendStatus: (status) => set({ backendStatus: status }),
  setModels: (models) => set({ models }),
}));
