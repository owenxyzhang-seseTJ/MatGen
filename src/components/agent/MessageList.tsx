/**
 * MatGen — MessageList
 *
 * Renders the agent message stream. Uses MessageBubble (which wraps the
 * Ant Design X Bubble) for each message. Handles:
 *   - Auto-scroll to bottom on new content
 *   - Streaming cursor for the message matching streamingMessageId
 *   - Empty state → AgentWelcome
 *
 * All colors reference --matgen-* CSS variables.
 */
import React, { useEffect, useRef } from 'react';
import { useAgentSessionStore } from '@/stores/agentSessionStore';
import MessageBubble from './MessageBubble';
import AgentWelcome from './AgentWelcome';
import ModelThinkingIndicator from './ModelThinkingIndicator';

export interface MessageListProps {
  /** Called when the user clicks a quick-start prompt in the empty state. */
  onPromptClick?: (text: string) => void;
}

const MessageList: React.FC<MessageListProps> = ({ onPromptClick }) => {
  const messages = useAgentSessionStore((s) => s.messages);
  const streamingMessageId = useAgentSessionStore((s) => s.streamingMessageId);

  const scrollRef = useRef<HTMLDivElement>(null);
  const endRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom whenever messages or streaming content change.
  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    const raf = requestAnimationFrame(() => {
      el.scrollTop = el.scrollHeight;
    });
    return () => cancelAnimationFrame(raf);
  }, [messages, streamingMessageId]);

  // Inject keyframe styles once on mount.
  useEffect(() => {
    if (document.getElementById('mg-thinking-keyframes')) return;
    const style = document.createElement('style');
    style.id = 'mg-thinking-keyframes';
    style.textContent = `
      @keyframes mg-bounce {
        0%, 80%, 100% { transform: translateY(0); }
        40%           { transform: translateY(-8px); }
      }
      @keyframes mg-fade-in {
        from { opacity: 0; transform: translateY(4px); }
        to   { opacity: 1; transform: translateY(0); }
      }
    `;
    document.head.appendChild(style);
  }, []);

  // Empty state — rendered conditionally, NOT an early return,
  // so that both useEffect hooks above always run (hooks rule).
  if (messages.length === 0) {
    return (
      <div
        className="matgen-message-list matgen-message-list-empty"
        style={{
          height: '100%',
          overflow: 'hidden',
          background: 'var(--matgen-color-bg-container)',
        }}
      >
        <AgentWelcome onPromptClick={onPromptClick} />
      </div>
    );
  }

  // Normal (non-empty) render
  return (
    <div
      ref={scrollRef}
      className="matgen-message-list"
      style={{
        height: '100%',
        overflowY: 'auto',
        overflowX: 'hidden',
        background: 'var(--matgen-color-bg-container)',
        padding: '12px 0',
        scrollBehavior: 'smooth',
      }}
    >
      {messages.map((msg) => (
        <MessageBubble
          key={msg.id}
          message={msg}
          isStreaming={msg.id === streamingMessageId}
        />
      ))}

      {/* Show thinking indicator while the model is generating a response */}
      {Boolean(streamingMessageId) && <ModelThinkingIndicator />}

      <div ref={endRef} style={{ height: 1 }} />
    </div>
  );
};

export default MessageList;
