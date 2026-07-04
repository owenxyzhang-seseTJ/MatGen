/**
 * Document Store — MDI Multi-Tab Management
 *
 * Manages the open document tabs in the main work area.
 * Each tab has an id of the form '<type>:<key>' (e.g. 'agent:main',
 * 'viewer:struct-xxx', 'workflow:wf-xxx').
 */
import { create } from 'zustand';

export type DocumentType = 'agent' | 'viewer' | 'workflow' | 'settings';

export interface DocumentTab {
  id: string;
  type: DocumentType;
  title: string;
  closable: boolean;
  icon?: string;
  data?: Record<string, unknown>;
}

interface DocumentState {
  tabs: DocumentTab[];
  activeTabId: string | null;

  // ─── Actions ───
  /** Open a tab (or activate it if an identical id already exists). Returns the id. */
  openTab: (tab: Omit<DocumentTab, 'id'> & { id?: string }) => string;
  /** Close a tab and auto-activate an adjacent one. */
  closeTab: (id: string) => void;
  /** Close every closable tab except the one with the given id. */
  closeOthers: (id: string) => void;
  /** Close all closable tabs. */
  closeAll: () => void;
  setActiveTab: (id: string) => void;
  reorderTabs: (from: number, to: number) => void;
  updateTab: (id: string, updates: Partial<DocumentTab>) => void;
}

function ensureId(tab: Omit<DocumentTab, 'id'> & { id?: string }): string {
  if (tab.id) return tab.id;
  return `${tab.type}:${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
}

export const useDocumentStore = create<DocumentState>((set, get) => ({
  tabs: [],
  activeTabId: null,

  openTab: (tab) => {
    const id = ensureId(tab);
    const { tabs } = get();
    const existing = tabs.find((t) => t.id === id);
    if (existing) {
      set({ activeTabId: id });
      return id;
    }
    const newTab: DocumentTab = {
      id,
      type: tab.type,
      title: tab.title,
      closable: tab.closable,
      icon: tab.icon,
      data: tab.data,
    };
    set({ tabs: [...tabs, newTab], activeTabId: id });
    return id;
  },

  closeTab: (id) => {
    const { tabs, activeTabId } = get();
    const idx = tabs.findIndex((t) => t.id === id);
    if (idx === -1) return;
    const next = tabs.filter((t) => t.id !== id);
    let nextActive = activeTabId;
    if (activeTabId === id) {
      if (next.length === 0) {
        nextActive = null;
      } else if (idx >= next.length) {
        nextActive = next[next.length - 1].id;
      } else {
        nextActive = next[idx].id;
      }
    }
    set({ tabs: next, activeTabId: nextActive });
  },

  closeOthers: (id) => {
    const { tabs } = get();
    // Keep the target tab + any non-closable tabs (e.g. the persistent agent tab).
    const keep = tabs.filter((t) => t.id === id || !t.closable);
    set({ tabs: keep, activeTabId: id });
  },

  closeAll: () => {
    const { tabs } = get();
    const keep = tabs.filter((t) => !t.closable);
    set({ tabs: keep, activeTabId: keep[0]?.id ?? null });
  },

  setActiveTab: (id) => set({ activeTabId: id }),

  reorderTabs: (from, to) => {
    const { tabs } = get();
    if (from < 0 || from >= tabs.length || to < 0 || to >= tabs.length || from === to) return;
    const next = [...tabs];
    const [moved] = next.splice(from, 1);
    next.splice(to, 0, moved);
    set({ tabs: next });
  },

  updateTab: (id, updates) =>
    set((state) => ({
      tabs: state.tabs.map((t) => (t.id === id ? { ...t, ...updates } : t)),
    })),
}));
