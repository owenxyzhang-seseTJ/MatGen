/**
 * MatGen — Theme Provider
 *
 * Three-layer theme implementation:
 *   Layer 1: Ant Design 5 ConfigProvider (token mapping)
 *   Layer 2: CSS variables injection (--matgen-*)
 *   Layer 3: data-theme attribute on <html> for non-AntD CSS
 */
import React, { useEffect, useMemo } from 'react';
import { App, ConfigProvider } from 'antd';
import { useUIStore } from '@/stores/uiStore';
import { getTokens, tokensToCssVars } from './tokens';
import type { ResolvedTheme } from './tokens';
import { buildAntdTheme, getAntdLocale } from './antdTheme';

function getSystemTheme(): ResolvedTheme {
  if (typeof window === 'undefined') return 'light';
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function resolveTheme(mode: 'light' | 'dark' | 'auto'): ResolvedTheme {
  return mode === 'auto' ? getSystemTheme() : mode;
}

// Font-size token raw values (px) — source of truth
// These MUST match typography.* in tokens.ts
const FONT_SIZE_RAW: Record<string, number> = {
  '--matgen-font-size-xs':     10,
  '--matgen-font-size-sm':     12,
  '--matgen-font-size-base':   13,
  '--matgen-font-size-lg':     14,
  '--matgen-font-size-xl':     16,
  '--matgen-font-size-xxl':    20,
  '--matgen-font-size-display': 32,
};

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const themeMode     = useUIStore((s) => s.themeMode);
  const locale        = useUIStore((s) => s.locale);
  const fontSizeScale = useUIStore((s) => s.fontSizeScale);

  const resolved = useMemo(() => resolveTheme(themeMode), [themeMode]);

  // Build AntD theme WITH fontSizeScale so all AntD components respond
  const antdTheme = useMemo(
    () => buildAntdTheme(resolved, locale, fontSizeScale),
    [resolved, locale, fontSizeScale],
  );

  // Inject CSS variables and data-theme attribute
  useEffect(() => {
    const cssVars = tokensToCssVars(resolved) as Record<string, string>;
    const root = document.documentElement;
    for (const [key, value] of Object.entries(cssVars)) {
      root.style.setProperty(key, value);
    }
    root.dataset.theme = resolved;

    // Font-size scale: override only the font-size CSS vars with scaled values
    for (const [cssVar, rawPx] of Object.entries(FONT_SIZE_RAW)) {
      root.style.setProperty(cssVar, `${rawPx * fontSizeScale}px`);
    }
    root.style.setProperty('--matgen-font-size-scale', String(fontSizeScale));
  }, [resolved, fontSizeScale]);

  // Listen for system theme changes when in auto mode
  useEffect(() => {
    if (themeMode !== 'auto') return;
    const mql = window.matchMedia('(prefers-color-scheme: dark)');
    const handler = () => {
      const cssVars = tokensToCssVars(getSystemTheme());
      const root = document.documentElement;
      for (const [key, value] of Object.entries(cssVars)) {
        root.style.setProperty(key, value);
      }
      root.dataset.theme = getSystemTheme();
      // Re-apply font scale after theme switch
      for (const [cssVar, rawPx] of Object.entries(FONT_SIZE_RAW)) {
        root.style.setProperty(cssVar, `${rawPx * fontSizeScale}px`);
      }
    };
    mql.addEventListener('change', handler);
    return () => mql.removeEventListener('change', handler);
  }, [themeMode, fontSizeScale]);

  const antdLocale = useMemo(() => getAntdLocale(locale), [locale]);

  return (
    <ConfigProvider theme={antdTheme} locale={antdLocale}>
      <App>
        {children}
      </App>
    </ConfigProvider>
  );
};
