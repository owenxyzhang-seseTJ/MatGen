/**
 * Preload — MatGen Urania
 *
 * Exposes a minimal, stable API to the renderer via contextBridge.
 * All IPC calls go through here — renderer never accesses electron directly.
 */
import { contextBridge, ipcRenderer } from 'electron';
import type { IpcRendererEvent } from 'electron';

type DialogOptions = Record<string, unknown>;
type BackendStatus = 'stopped' | 'starting' | 'running' | 'error';
type GenMatViewerPayload = {
  structureId?: string;
  projectId?: string;
  fileName?: string;
  sessionId?: string;
  locale?: 'zh-CN' | 'en-US' | 'ja-JP';
  themeMode?: 'light' | 'dark' | 'auto';
  resolvedTheme?: 'light' | 'dark';
};

const bridge = {
  // ─── File Operations ───
  file: {
    openDialog: (options: DialogOptions) => ipcRenderer.invoke('file:open-dialog', options),
    saveDialog: (options: DialogOptions) => ipcRenderer.invoke('file:save-dialog', options),
    readText: (path: string) => ipcRenderer.invoke('file:read-text', path),
    writeText: (path: string, content: string) => ipcRenderer.invoke('file:write-text', path, content),
  },

  // ─── Backend Lifecycle ───
  backend: {
    getStatus: () => ipcRenderer.invoke('backend:status'),
    start: () => ipcRenderer.invoke('backend:start'),
    stop: () => ipcRenderer.invoke('backend:stop'),
    onStatusChange: (cb: (status: BackendStatus) => void) => {
      const handler = (_e: IpcRendererEvent, status: BackendStatus) => cb(status);
      ipcRenderer.on('backend:status-change', handler);
      return () => ipcRenderer.removeListener('backend:status-change', handler);
    },
  },

  // ─── Urania Agent Runtime ───
  urania: {
    syncModels: (providers: Record<string, unknown>, modelsPath?: string) =>
      ipcRenderer.invoke('urania:sync-models', providers, modelsPath),

    /**
     * Subscribe to stable frontend events from Urania.
     *
     * Events are already translated by main process.
     * Frontend receives: text-delta | text-done | tool-call | tool-result |
     *                     workflow-patch | confirmation-required | session-done | error
     */
    onEvent: (cb: (event: Record<string, unknown>) => void) => {
      const handler = (_e: IpcRendererEvent, event: Record<string, unknown>) => cb(event);
      ipcRenderer.on('urania:event', handler);
      return () => ipcRenderer.removeListener('urania:event', handler);
    },
  },

  // ─── App Info ───
  app: {
    getVersion: () => ipcRenderer.invoke('app:version'),
    quit: () => ipcRenderer.invoke('app:quit'),
  },

  // ─── GenMat Viewer ───
  viewer: {
    openGenMat: (payload?: GenMatViewerPayload) =>
      ipcRenderer.invoke('viewer:open-genmat', payload),
  },

  // ─── Generic Event Bus ───
  events: {
    onEvent: (cb: (event: Record<string, unknown>) => void) => {
      const handler = (_e: IpcRendererEvent, event: Record<string, unknown>) => cb(event);
      ipcRenderer.on('matgen:event', handler);
      return () => ipcRenderer.removeListener('matgen:event', handler);
    },
  },
};

// Desktop clients use matgen. Keep the original Urania bridge for existing extensions.
contextBridge.exposeInMainWorld('urania', bridge);
contextBridge.exposeInMainWorld('matgen', bridge);
