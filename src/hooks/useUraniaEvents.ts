/**
 * useUraniaEvents — Urania Agent Event Subscription
 *
 * Subscribes to Urania frontend events from the Electron bridge
 * (window.matgen.urania.onEvent) and dispatches them into agentSessionStore.
 * Falls back to window 'urania:event' CustomEvents in pure browser dev mode.
 *
 * Event → store mapping lives in utils/dispatchEvent.ts (shared with
 * AgentConsole's SSE fallback) to keep the two consumers in sync.
 */
import { useEffect } from 'react';
import { translateRawUraniaEvent } from '@/utils/events';
import { dispatchUraniaEvent } from '@/utils/dispatchEvent';
import type { UraniaFrontendEvent } from '@/types';

export function useUraniaEvents(): void {
  useEffect(() => {
    if (typeof window === 'undefined') return;

    const cleanups: Array<() => void> = [];

    // Primary: event channel from the Electron bridge.
    if (window.matgen?.urania?.onEvent) {
      const off = window.matgen.urania.onEvent(dispatchUraniaEvent);
      if (typeof off === 'function') cleanups.push(off);
    }

    // Secondary: generic event channel — route anything that looks like a Urania event.
    if (window.matgen?.events?.onEvent) {
      const off = window.matgen.events.onEvent((evt) => {
        if (
          evt &&
          typeof evt === 'object' &&
          'type' in evt &&
          'payload' in evt
        ) {
          dispatchUraniaEvent(translateRawUraniaEvent(evt) ?? (evt as unknown as UraniaFrontendEvent));
        }
      });
      if (typeof off === 'function') cleanups.push(off);
    }

    // Dev fallback: when running outside Electron (pure browser), listen
    // for window 'urania:event' CustomEvents dispatched by dev tooling / mocks.
    if (!window.matgen) {
      const onPiEvent = (e: Event) => {
        const custom = e as CustomEvent<UraniaFrontendEvent>;
        if (custom.detail) dispatchUraniaEvent(custom.detail);
      };
      window.addEventListener('urania:event', onPiEvent);
      cleanups.push(() => window.removeEventListener('urania:event', onPiEvent));
    }

    return () => {
      cleanups.forEach((fn) => {
        try {
          fn();
        } catch {
          /* noop */
        }
      });
    };
  }, []);
}
