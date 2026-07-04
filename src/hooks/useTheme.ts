/**
 * useTheme — Theme Mode Hook
 *
 * Reads themeMode from uiStore and resolves 'auto' against the
 * system prefers-color-scheme media query, subscribing to changes.
 * toggle cycles light → dark → auto → light.
 */
import { useCallback, useEffect, useState } from 'react';
import { useUIStore } from '@/stores/uiStore';
import type { ThemeMode, ResolvedTheme } from '@/theme/tokens';

function resolveTheme(mode: ThemeMode): ResolvedTheme {
  if (mode !== 'auto') return mode;
  if (typeof window !== 'undefined' && window.matchMedia) {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  return 'light';
}

export interface UseThemeResult {
  mode: ThemeMode;
  resolved: ResolvedTheme;
  setMode: (mode: ThemeMode) => void;
  toggle: () => void;
  isDark: boolean;
}

export function useTheme(): UseThemeResult {
  const themeMode = useUIStore((s) => s.themeMode);
  const setThemeMode = useUIStore((s) => s.setThemeMode);
  const [resolved, setResolved] = useState<ResolvedTheme>(() => resolveTheme(themeMode));

  useEffect(() => {
    if (themeMode !== 'auto') {
      setResolved(themeMode);
      return;
    }
    if (typeof window === 'undefined' || !window.matchMedia) return;
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const update = () => setResolved(mq.matches ? 'dark' : 'light');
    update();
    mq.addEventListener('change', update);
    return () => mq.removeEventListener('change', update);
  }, [themeMode]);

  const setMode = useCallback((mode: ThemeMode) => setThemeMode(mode), [setThemeMode]);

  const toggle = useCallback(() => {
    const next: ThemeMode =
      themeMode === 'light' ? 'dark' : themeMode === 'dark' ? 'auto' : 'light';
    setThemeMode(next);
  }, [themeMode, setThemeMode]);

  return { mode: themeMode, resolved, setMode, toggle, isDark: resolved === 'dark' };
}
