/**
 * MatGen — UI Store
 *
 * Manages layout dimensions, panel visibility, theme mode, locale,
 * active MDI document, and keyboard shortcut state.
 */
import { create } from 'zustand';
import type { ActiveTab, InspectorTab, AutonomyLevel, Locale } from '@/types';
import type { ThemeMode } from '@/theme/tokens';

const LOCALE_STORAGE_KEY = 'matgen-locale';
const MODEL_STORAGE_KEY = 'matgen.selectedModel';
const THEME_STORAGE_KEY = 'matgen.themeMode';
const FONT_SIZE_STORAGE_KEY = 'matgen.fontSizeScale';

function initialFontSizeScale(): number {
  if (typeof window !== 'undefined') {
    const stored = window.localStorage.getItem(FONT_SIZE_STORAGE_KEY);
    if (stored) { const n = parseFloat(stored); if (!isNaN(n) && n >= 0.7 && n <= 1.6) return n; }
  }
  return 1.0;
}

function initialLocale(): Locale {
  if (typeof window !== 'undefined') {
    const stored = window.localStorage.getItem(LOCALE_STORAGE_KEY);
    if (stored === 'zh-CN' || stored === 'en-US' || stored === 'ja-JP') return stored;
    const browserLocale = (window.navigator.language || '').toLowerCase();
    if (browserLocale.startsWith('ja')) return 'ja-JP';
    if (browserLocale.startsWith('en')) return 'en-US';
    if (browserLocale.startsWith('zh')) return 'zh-CN';
  }
  return 'zh-CN';
}

function initialSelectedModel(): string {
  if (typeof window !== 'undefined') {
    return window.localStorage.getItem(MODEL_STORAGE_KEY) || '';
  }
  return '';
}

function initialThemeMode(): ThemeMode {
  if (typeof window !== 'undefined') {
    const stored = window.localStorage.getItem(THEME_STORAGE_KEY) as ThemeMode | null;
    if (stored === 'light' || stored === 'dark' || stored === 'auto') return stored;
  }
  return 'light';
}

interface UIState {
  // ─── Layout dimensions ───
  leftWidth: number;
  rightWidth: number;

  // ─── Panel visibility ───
  showLeftPanel: boolean;
  showRightPanel: boolean;

  // ─── Active tabs (legacy compat, will be superseded by documentStore) ───
  activeTab: ActiveTab;
  inspectorTab: InspectorTab;

  // ─── Selected tool call ───
  selectedToolCallId: string | null;

  // ─── Urania autonomy ───
  autonomyLevel: AutonomyLevel;

  // ─── Locale ───
  locale: Locale;
  effectiveLocale: Locale;

  // ─── Model selection ───
  selectedModelName: string;
  availableModels: string[];

  // ─── Theme ───
  themeMode: ThemeMode;

  // ─── Font size scale ───
  fontSizeScale: number;

  // ─── Active MDI document ───
  activeDocumentId: string | null;

  // ─── Actions ───
  setLeftWidth: (w: number) => void;
  setRightWidth: (w: number) => void;
  toggleLeftPanel: () => void;
  toggleRightPanel: () => void;
  setActiveTab: (tab: ActiveTab) => void;
  setInspectorTab: (tab: InspectorTab) => void;
  setSelectedToolCallId: (id: string | null) => void;
  setAutonomyLevel: (level: AutonomyLevel) => void;
  setLocale: (locale: Locale) => void;
  toggleLocale: () => Locale;
  setSelectedModelName: (name: string) => void;
  setAvailableModels: (names: string[]) => void;
  setThemeMode: (mode: ThemeMode) => void;
  setFontSizeScale: (scale: number) => void;
  setActiveDocumentId: (id: string | null) => void;
}

export const useUIStore = create<UIState>((set, get) => ({
  leftWidth: 240,
  rightWidth: 320,

  showLeftPanel: true,
  showRightPanel: true,

  activeTab: 'agent' as ActiveTab,
  inspectorTab: 'structure' as InspectorTab,

  selectedToolCallId: null,
  autonomyLevel: 'high' as AutonomyLevel,
  locale: initialLocale(),
  effectiveLocale: initialLocale(),
  selectedModelName: initialSelectedModel(),
  availableModels: [],

  themeMode: initialThemeMode(),

  fontSizeScale: initialFontSizeScale(),

  activeDocumentId: null,

  setLeftWidth: (w) => set({ leftWidth: w }),
  setRightWidth: (w) => set({ rightWidth: w }),
  toggleLeftPanel: () => set((s) => ({ showLeftPanel: !s.showLeftPanel })),
  toggleRightPanel: () => set((s) => ({ showRightPanel: !s.showRightPanel })),
  setActiveTab: (tab) => set({ activeTab: tab }),
  setInspectorTab: (tab) => set({ inspectorTab: tab }),
  setSelectedToolCallId: (id) => set({ selectedToolCallId: id }),
  setAutonomyLevel: (level) => set({ autonomyLevel: level }),
  setLocale: (locale) => {
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
    }
    set({ locale, effectiveLocale: locale });
  },
  toggleLocale: () => {
    const current = get().locale;
    const cycle: Locale[] = ['zh-CN', 'en-US', 'ja-JP'];
    const next: Locale = cycle[(cycle.indexOf(current) + 1) % cycle.length];
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(LOCALE_STORAGE_KEY, next);
    }
    set({ locale: next, effectiveLocale: next });
    return next;
  },
  setSelectedModelName: (name) => {
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(MODEL_STORAGE_KEY, name);
    }
    set({ selectedModelName: name });
  },
  setAvailableModels: (names) => set({ availableModels: names }),
  setThemeMode: (mode) => {
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(THEME_STORAGE_KEY, mode);
    }
    set({ themeMode: mode });
  },
  setFontSizeScale: (scale) => {
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(FONT_SIZE_STORAGE_KEY, String(scale));
    }
    set({ fontSizeScale: scale });
  },
  setActiveDocumentId: (id) => set({ activeDocumentId: id }),
}));
