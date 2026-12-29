/**
 * MatGen — Ant Design 5 Theme Mapping
 *
 * Maps MatGen design tokens to Ant Design ConfigProvider theme format.
 * This is the single bridge between MatGen tokens and AntD component styling.
 */
import type { ThemeConfig } from 'antd';
import { theme as antdTheme } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import enUS from 'antd/locale/en_US';
import jaJP from 'antd/locale/ja_JP';
import { getTokens } from './tokens';
import type { ResolvedTheme } from './tokens';
import type { Locale } from '@/types';

export function buildAntdTheme(themeMode: ResolvedTheme, _locale: Locale, fontSizeScale = 1): ThemeConfig {
  const t = getTokens(themeMode);

  const s = fontSizeScale; // shorthand
  return {
    token: {
      // Colors
      colorPrimary: t.colorPrimary,
      colorSuccess: t.colorSuccess,
      colorWarning: t.colorWarning,
      colorError: t.colorError,
      colorInfo: t.colorInfo,

      colorBgBase: t.colorBgBase,
      colorBgLayout: t.colorBgLayout,
      colorBgContainer: t.colorBgContainer,
      colorBgElevated: t.colorBgElevated,
      colorBgSpotLight: t.colorBgMuted,

      colorText: t.colorTextBase,
      colorTextSecondary: t.colorTextSecondary,
      colorTextTertiary: t.colorTextTertiary,
      colorTextDescription: t.colorTextSecondary,

      colorBorder: t.colorBorder,
      colorBorderSecondary: t.colorBorderSecondary,
      colorSplit: t.colorSplit,

      // Typography — multiply by fontSizeScale for global scaling
      fontSize:         Math.round(13 * s),
      fontSizeSM:       Math.round(12 * s),
      fontSizeLG:       Math.round(14 * s),
      fontSizeXL:       Math.round(16 * s),
      fontSizeHeading1: Math.round(32 * s),
      fontSizeHeading2: Math.round(24 * s),
      fontSizeHeading3: Math.round(20 * s),
      fontSizeHeading4: Math.round(16 * s),
      fontSizeHeading5: Math.round(14 * s),

      fontFamily: t.fontFamily,
      fontFamilyCode: t.fontFamilyMono,
      lineHeight: t.lineHeight,
      lineHeightHeading: t.lineHeightHeading,

      // Spacing
      marginXS: 4,
      marginSM: 8,
      margin: 12,
      marginLG: 16,
      marginXL: 24,
      marginXXL: 32,
      paddingXXS: 4,
      paddingXS: 8,
      paddingSM: 12,
      padding: 16,
      paddingLG: 24,

      // Border radius — unified to 6px (replaces 4/5/6/10 chaos)
      borderRadius: 6,
      borderRadiusLG: 8,
      borderRadiusSM: 4,
      borderRadiusXS: 2,

      // Shadows
      boxShadow: t.shadowMD,
      boxShadowSecondary: t.shadowSM,
      boxShadowTertiary: t.shadowXS,

      // Control sizes
      controlHeight: 28,
      controlHeightSM: 24,
      controlHeightLG: 36,
    },
    components: {
      Layout: {
        bodyBg: t.colorBgLayout,
        headerBg: t.colorBgContainer,
        siderBg: t.colorBgContainer,
        footerBg: t.colorBgContainer,
        headerHeight: 32,
        footerHeight: 28,
      },
      Menu: {
        itemHeight: 28,
        itemBg: 'transparent',
        subMenuItemBg: 'transparent',
        itemSelectedBg: t.colorBgPrimarySoft,
        itemSelectedColor: t.colorPrimary,
        itemHoverBg: t.colorBgMuted,
        activeBarHeight: 0,
        activeBarBorderWidth: 0,
      },
      Tabs: {
        cardBg: t.colorBgContainer,
        cardPadding: '6px 12px',
        horizontalItemPadding: '6px 12px',
        titleFontSize: Math.round(12 * s),
        titleFontSizeSM: Math.round(12 * s),
        horizontalMargin: '0 0 0 0',
      },
      Card: {
        headerBg: 'transparent',
        headerFontSize: Math.round(14 * s),
        paddingLG: Math.round(16 * s),
      },
      Button: {
        controlHeight: 28,
        controlHeightSM: 24,
        controlHeightLG: 36,
        paddingInline: 12,
        paddingInlineSM: 8,
        paddingInlineLG: 16,
        fontWeight: 500,
      },
      Input: {
        controlHeight: 28,
        controlHeightSM: 24,
        activeShadow: `0 0 0 2px ${t.colorBgPrimarySoft}`,
      },
      Select: {
        controlHeight: 28,
        controlHeightSM: 24,
        optionSelectedBg: t.colorBgPrimarySoft,
        optionSelectedFontWeight: 500,
      },
      Tag: {
        defaultBg: t.colorBgMuted,
        defaultColor: t.colorTextSecondary,
        fontSizeSM: Math.round(11 * s),
      },
      Table: {
        headerBg: t.colorBgMuted,
        headerColor: t.colorTextSecondary,
        rowHoverBg: t.colorBgMuted,
        cellPaddingBlock: 8,
        cellPaddingInline: 12,
      },
      Tooltip: {
        fontSize: Math.round(12 * s),
        paddingXS: Math.round(6 * s),
        paddingSM: Math.round(8 * s),
      },
      Timeline: {
        dotBg: t.colorPrimary,
        itemPaddingBottom: 12,
      },
      Badge: {
        fontSizeSM: Math.round(10 * s),
      },
      Tree: {
        itemHeight: 26,
        titleHeight: 26,
        directoryNodeSelectedBg: t.colorBgPrimarySoft,
        directoryNodeSelectedColor: t.colorPrimary,
        nodeHoverBg: t.colorBgMuted,
      },
      Dropdown: {
        controlItemBgHover: t.colorBgMuted,
        controlItemBgActive: t.colorBgPrimarySoft,
        controlItemBgActiveHover: t.colorBgPrimarySoft,
      },
      Modal: {
        contentBg: t.colorBgContainer,
        headerBg: t.colorBgContainer,
        headerFontSize: Math.round(16 * s),
      },
      Form: {
        itemMarginBottom: 16,
      },
      Segmented: {
        itemSelectedBg: t.colorBgContainer,
        itemSelectedColor: t.colorTextBase,
        trackBg: t.colorBgMuted,
        controlHeight: 28,
        controlHeightSM: 24,
        controlItemBg: t.colorBgMuted,
      },
      Spin: {
        colorPrimary: t.colorPrimary,
      },
      Divider: {
        colorSplit: t.colorSplit,
      },
    },
    algorithm: themeMode === 'dark' ? antdTheme.darkAlgorithm : undefined,
  } as ThemeConfig;
}

export function getAntdLocale(locale: Locale) {
  if (locale === 'zh-CN') return zhCN;
  if (locale === 'ja-JP') return jaJP;
  return enUS;
}
