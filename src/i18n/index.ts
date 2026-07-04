import { useUIStore } from '@/stores/uiStore';
import { useMemo } from 'react';
import type { I18nKey, Locale } from './types';
import { renderI18nText } from './renderer';
import zhCN from './zh-CN';
import enUS from './en-US';
import jaJP from './ja-JP';

type Dictionary = Partial<Record<I18nKey, string>>;

const dictionaries: Record<Locale, Dictionary> = {
  'en-US': enUS,
  'zh-CN': zhCN,
  'ja-JP': jaJP,
};

export function getText(locale: Locale, key: I18nKey): string {
  return dictionaries[locale]?.[key] ?? dictionaries['en-US'][key] ?? key;
}

/**
 * React hook — returns a `t(key, params?)` function.
 * Re-creates the function whenever `effectiveLocale` changes,
 * so all UI text updates immediately on language switch.
 */
export function useT(): (key: I18nKey, params?: Record<string, string>) => string {
  const locale = useUIStore((s) => s.effectiveLocale);
  // useMemo ensures the returned function ref only changes when locale changes
  return useMemo(() => {
    return (key: I18nKey, params?: Record<string, string>): string => {
      const template = getText(locale, key);
      return renderI18nText(template, params);
    };
  }, [locale]);
}

export function toggleLocale(): Locale {
  return useUIStore.getState().toggleLocale();
}

export function useLocale(): Locale {
  return useUIStore((s) => s.locale);
}

export default { getText, useT, toggleLocale, useLocale };
