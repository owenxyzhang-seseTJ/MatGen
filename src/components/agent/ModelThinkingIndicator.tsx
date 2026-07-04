/**
 * ModelThinkingIndicator
 *
 * Cute loading indicator shown while the model (Urania) is generating a response.
 * Cycles through playful Chinese phrases with a bouncing-dots animation.
 *
 * Uses only var(--matgen-*) tokens so it respects the current theme.
 */
import React, { useEffect, useState } from 'react';
import { useT } from '@/i18n';
import type { I18nKey } from '@/i18n/types';

/** Pool of localized "thinking" phrases. */
const PHRASE_KEYS: I18nKey[] = [
  'agent.thinking.1',
  'agent.thinking.2',
  'agent.thinking.3',
  'agent.thinking.4',
  'agent.thinking.5',
  'agent.thinking.6',
  'agent.thinking.7',
  'agent.thinking.8',
  'agent.thinking.9',
  'agent.thinking.10',
  'agent.thinking.11',
  'agent.thinking.12',
];

/** Interval (ms) between phrase changes. */
const CYCLE_MS = 2400;

const ModelThinkingIndicator: React.FC = () => {
  const t = useT();
  const [phraseIndex, setPhraseIndex] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setPhraseIndex(prev => (prev + 1) % PHRASE_KEYS.length);
    }, CYCLE_MS);
    return () => clearInterval(timer);
  }, []);

  return (
    <div
      className="matgen-thinking-indicator"
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 10,
        padding: '12px 16px',
        margin: '8px 16px',
        background: 'var(--matgen-color-bg-elevated)',
        border: '1px solid var(--matgen-color-border)',
        borderRadius: 'var(--matgen-radius-md)',
        fontSize: '13px',
        color: 'var(--matgen-color-text-secondary)',
        fontFamily: 'var(--matgen-font-family)',
        maxWidth: 420,
      }}
    >
      {/* Bouncing dots spinner */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 3, flexShrink: 0 }}>
        {[0, 1, 2].map(i => (
          <span
            key={i}
            style={{
              display: 'inline-block',
              width: 6,
              height: 6,
              background: 'var(--matgen-color-primary)',
              borderRadius: '50%',
              animation: `mg-bounce 1.2s ease-in-out ${i * 0.15}s infinite`,
            }}
          />
        ))}
      </div>

      {/* Cycling phrase */}
      <span
        key={phraseIndex}
        style={{
          animation: 'mg-fade-in 0.4s ease-out',
          whiteSpace: 'nowrap',
          overflow: 'hidden',
          textOverflow: 'ellipsis',
        }}
      >
        {t(PHRASE_KEYS[phraseIndex])}
      </span>
    </div>
  );
};

export default ModelThinkingIndicator;
