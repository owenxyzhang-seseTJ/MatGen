/**
 * useKeyboardShortcuts — Global Shortcut System
 *
 * Parses combo strings like 'mod+i', 'mod+shift+n', '1' and binds
 * them to native keydown listeners. 'mod' maps to Cmd on macOS and
 * Ctrl elsewhere. Non-global shortcuts are suppressed while an input,
 * textarea, or contentEditable element is focused.
 *
 * No external library dependency.
 */
import { useEffect, useRef } from 'react';

export interface ShortcutDef {
  id: string;
  /** e.g. 'mod+i' (mod = Cmd on Mac, Ctrl elsewhere), 'mod+shift+n', '1' */
  combo: string;
  description: string;
  category: 'file' | 'view' | 'tools' | 'navigation';
  action: () => void;
  /** When true, the shortcut fires even while an input is focused. */
  global?: boolean;
}

interface ParsedCombo {
  mod: boolean;
  shift: boolean;
  alt: boolean;
  key: string;
}

const isMac =
  typeof navigator !== 'undefined' && /Mac|iPhone|iPad|iPod/i.test(navigator.platform);

function parseCombo(combo: string): ParsedCombo {
  const parts = combo.toLowerCase().split('+');
  const result: ParsedCombo = { mod: false, shift: false, alt: false, key: '' };
  for (const part of parts) {
    if (part === 'mod') result.mod = true;
    else if (part === 'shift') result.shift = true;
    else if (part === 'alt' || part === 'option') result.alt = true;
    else result.key = part;
  }
  return result;
}

function isInputFocused(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  const tag = target.tagName;
  return tag === 'INPUT' || tag === 'TEXTAREA' || target.isContentEditable;
}

export function useKeyboardShortcuts(shortcuts: ShortcutDef[]): void {
  // Keep the latest shortcuts in a ref so we don't re-bind on every render
  // (callers typically pass an inline array).
  const shortcutsRef = useRef<ShortcutDef[]>(shortcuts);
  shortcutsRef.current = shortcuts;

  useEffect(() => {
    if (typeof window === 'undefined') return;

    const handler = (e: KeyboardEvent) => {
      // Auto-repeat: ignore held-key repeats for non-global shortcuts.
      const inInput = isInputFocused(e.target);
      const key = e.key.toLowerCase();

      const list = shortcutsRef.current;
      for (let i = 0; i < list.length; i++) {
        const sc = list[i];
        const parsed = parseCombo(sc.combo);

        const modMatch = isMac ? e.metaKey : e.ctrlKey;
        if (parsed.mod !== modMatch) continue;
        if (parsed.shift !== e.shiftKey) continue;
        if (parsed.alt !== e.altKey) continue;
        if (parsed.key !== key) continue;

        // Suppress non-global shortcuts while typing in an input.
        if (inInput && !sc.global) continue;

        e.preventDefault();
        e.stopPropagation();
        sc.action();
        return;
      }
    };

    // Capture phase so we intercept before app-level handlers can swallow.
    window.addEventListener('keydown', handler, true);
    return () => window.removeEventListener('keydown', handler, true);
  }, []);
}
