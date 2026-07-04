/**
 * MatGen Design Tokens
 *
 * Single source of truth for all design values.
 * Consumed via CSS variables (--matgen-*) and Ant Design ConfigProvider.
 *
 * Codex-style color scheme:
 *   - Primary: blue-based (#4a90d9 / #5c99d6), inspired by OpenAI Codex UI
 *   - Light: cool-tone blue-gray backgrounds, professional scientific look
 *   - Dark: deep blue-gray (#1e2530 / #303841), like Codex dark theme
 *   - Clean, high-contrast, IDE-style appearance
 */

export type ThemeMode = 'light' | 'dark' | 'auto';
export type ResolvedTheme = 'light' | 'dark';

// ─── Color Tokens ───

export interface ColorTokens {
  // Brand
  colorPrimary: string;
  colorPrimaryHover: string;
  colorPrimaryActive: string;
  colorSuccess: string;
  colorWarning: string;
  colorError: string;
  colorInfo: string;

  // Backgrounds
  colorBgBase: string;
  colorBgLayout: string;
  colorBgContainer: string;
  colorBgElevated: string;
  colorBgMuted: string;
  colorBgViewer: string;

  // Text
  colorTextBase: string;
  colorTextSecondary: string;
  colorTextTertiary: string;
  colorTextInverse: string;

  // Borders & dividers
  colorBorder: string;
  colorBorderSecondary: string;
  colorSplit: string;

  // Soft backgrounds (for Tag / Alert)
  colorPrimarySoft: string;
  colorBgPrimarySoft: string;
  colorBgSuccessSoft: string;
  colorBgWarningSoft: string;
  colorBgErrorSoft: string;

  // Special effects
  colorBgAcrylic: string;
  shadowPrimary: string;
}

// Codex-style light theme
export const lightColors: ColorTokens = {
  colorPrimary: '#4a90d9',       // Codex-style blue (Blue 600)
  colorPrimaryHover: '#3a7bc8',  // Blue 700
  colorPrimaryActive: '#2a65b8',  // Blue 800
  colorSuccess: '#16a34a',
  colorWarning: '#d97706',
  colorError: '#dc2626',
  colorInfo: '#4a90d9',

  colorBgBase: '#f4f6f9',      // Cool gray-white (like Codex light surface)
  colorBgLayout: '#e9ecf1',    // Slightly deeper gray
  colorBgContainer: '#ffffff',
  colorBgElevated: '#ffffff',
  colorBgMuted: '#eef1f6',
  colorBgViewer: '#f4f6f9',

  colorTextBase: '#1e2a3a',     // Dark blue-gray (like Codex ink)
  colorTextSecondary: '#5a6780',
  colorTextTertiary: '#8a95a8',
  colorTextInverse: '#ffffff',

  colorBorder: '#d8dee9',       // Blue-gray border (like Codex)
  colorBorderSecondary: '#e9ecf1',
  colorSplit: '#e9ecf1',

  colorPrimarySoft: 'rgba(74, 144, 217, 0.08)',
  colorBgPrimarySoft: 'rgba(74, 144, 217, 0.08)',
  colorBgSuccessSoft: '#f0fdf4',
  colorBgWarningSoft: '#fffbeb',
  colorBgErrorSoft: '#fef2f2',

  colorBgAcrylic: 'rgba(255,255,255,0.72)',
  shadowPrimary: '0 0 12px rgba(74, 144, 217, 0.2)',
};

// Codex-style dark theme
export const darkColors: ColorTokens = {
  colorPrimary: '#5c99d6',       // Codex accent blue (brightened for dark)
  colorPrimaryHover: '#7aafde',
  colorPrimaryActive: '#4a90d9',
  colorSuccess: '#22c55e',
  colorWarning: '#f59e0b',
  colorError: '#ef4444',
  colorInfo: '#5c99d6',

  colorBgBase: '#1a1e28',       // Deep blue-black (warmer than pure black)
  colorBgLayout: '#1a1e28',
  colorBgContainer: '#212634',   // Slightly lighter for panels
  colorBgElevated: '#262b3a',
  colorBgMuted: '#212634',
  colorBgViewer: '#151822',     // Slightly darker for 3D viewer

  colorTextBase: '#d8dee9',     // Codex ink color (light blue-gray)
  colorTextSecondary: '#9aa0c0',
  colorTextTertiary: '#6b7199',
  colorTextInverse: '#1a1e28',

  colorBorder: '#2e3548',
  colorBorderSecondary: '#252a3a',
  colorSplit: '#252a3a',

  colorPrimarySoft: 'rgba(92, 153, 214, 0.15)',
  colorBgPrimarySoft: 'rgba(92, 153, 214, 0.15)',
  colorBgSuccessSoft: 'rgba(34, 197, 94, 0.15)',
  colorBgWarningSoft: 'rgba(245, 158, 11, 0.15)',
  colorBgErrorSoft: 'rgba(239, 68, 68, 0.15)',

  colorBgAcrylic: 'rgba(26, 30, 40, 0.72)',
  shadowPrimary: '0 0 12px rgba(92, 153, 214, 0.3)',
};

// ─── Typography ───

export interface TypographyTokens {
  fontSizeXS: string;    // 10px — auxiliary labels, badge numbers
  fontSizeSM: string;    // 12px — tab bar, secondary text, tool block body
  fontSizeBase: string;  // 13px — global baseline body text
  fontSizeLG: string;    // 14px — titles, emphasized text
  fontSizeXL: string;    // 16px — panel headers
  fontSizeXXL: string;   // 20px — page titles
  fontSizeDisplay: string; // 32px — empty state large icons

  fontFamily: string;
  fontFamilyMono: string;
  lineHeight: number;
  lineHeightHeading: number;
}

export const typography: TypographyTokens = {
  fontSizeXS: '10px',
  fontSizeSM: '12px',
  fontSizeBase: '13px',
  fontSizeLG: '14px',
  fontSizeXL: '16px',
  fontSizeXXL: '20px',
  fontSizeDisplay: '32px',

  fontFamily: `-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Helvetica Neue', Helvetica, Arial, sans-serif`,
  fontFamilyMono: `'SF Mono', 'Cascadia Code', 'Fira Code', 'JetBrains Mono', Consolas, 'Liberation Mono', Menlo, Courier, monospace`,
  lineHeight: 1.5,
  lineHeightHeading: 1.4,
};

// ─── Spacing ───

export interface SpacingTokens {
  spacingXXS: string;  // 2px
  spacingXS: string;   // 4px
  spacingSM: string;   // 8px
  spacingBase: string; // 12px
  spacingLG: string;   // 16px
  spacingXL: string;   // 24px
  spacingXXL: string;  // 32px
}

export const spacing: SpacingTokens = {
  spacingXXS: '2px',
  spacingXS: '4px',
  spacingSM: '8px',
  spacingBase: '12px',
  spacingLG: '16px',
  spacingXL: '24px',
  spacingXXL: '32px',
};

// ─── Border Radius ───

export interface RadiusTokens {
  radiusXS: string;    // 4px — small labels, badges
  radiusSM: string;    // 6px — buttons, inputs, cards (global unified)
  radiusLG: string;    // 8px — large panels, modals
  radiusFull: string;  // 9999px — circular avatars, status dots
}

export const radius: RadiusTokens = {
  radiusXS: '4px',
  radiusSM: '6px',
  radiusLG: '8px',
  radiusFull: '9999px',
};

// ─── Shadows ───

export interface ShadowTokens {
  shadowXS: string;
  shadowSM: string;
  shadowMD: string;
  shadowLG: string;
}

export const lightShadows: ShadowTokens = {
  shadowXS: '0 1px 2px rgba(15, 23, 42, 0.05)',
  shadowSM: '0 2px 4px rgba(15, 23, 42, 0.08)',
  shadowMD: '0 4px 12px rgba(15, 23, 42, 0.12)',
  shadowLG: '0 8px 24px rgba(15, 23, 42, 0.16)',
};

export const darkShadows: ShadowTokens = {
  shadowXS: '0 1px 2px rgba(0, 0, 0, 0.3)',
  shadowSM: '0 2px 4px rgba(0, 0, 0, 0.4)',
  shadowMD: '0 4px 12px rgba(0, 0, 0, 0.5)',
  shadowLG: '0 8px 24px rgba(0, 0, 0, 0.6)',
};

// ─── Layout Dimensions ───

export const layout = {
  menuBarHeight: 32,
  toolBarHeight: 40,
  statusBarHeight: 28,
  leftPanelDefaultWidth: 240,
  leftPanelMinWidth: 180,
  leftPanelMaxWidth: 400,
  rightPanelDefaultWidth: 320,
  rightPanelMinWidth: 240,
  rightPanelMaxWidth: 520,
  mdiTabBarHeight: 36,
} as const;

// ─── Full Token Set ───

export interface ThemeTokens extends ColorTokens, TypographyTokens, SpacingTokens, RadiusTokens, ShadowTokens {}

export function getTokens(theme: ResolvedTheme): ThemeTokens {
  const colors = theme === 'dark' ? darkColors : lightColors;
  const shadows = theme === 'dark' ? darkShadows : lightShadows;
  return {
    ...colors,
    ...typography,
    ...spacing,
    ...radius,
    ...shadows,
  };
}

// ─── CSS Variable Injection ───

/** Convert camelCase token key to CSS variable name: colorPrimary → --matgen-color-primary */
function toCssVarName(key: string): string {
  // Insert dash before a lowercase-to-uppercase boundary only
  // Properly handles consecutive uppercase (e.g. fontSizeXS → fontsize-XS → lowercase → --matgen-font-size-xs)
  // Actually: fontSizeXS → font-size-XS → lowercase → --matgen-font-size-xs  ✓
  const withDashes = key.replace(/([a-z0-9])([A-Z])/g, '$1-$2');
  return '--matgen-' + withDashes.toLowerCase();
}

/** Generate CSS variable declarations for a given theme */
export function tokensToCssVars(theme: ResolvedTheme): Record<string, string> {
  const tokens = getTokens(theme);
  const vars: Record<string, string> = {};
  for (const [key, value] of Object.entries(tokens)) {
    vars[toCssVarName(key)] = value;
  }
  return vars;
}
