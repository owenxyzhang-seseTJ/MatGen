/**
 * StreamBatcher — rAF-based text-delta batching
 *
 * During LLM streaming, text-delta events fire 20-50× per second.
 * Without batching, each delta triggers a full Zustand store update +
 * React re-render of MessageList and all MessageBubble children.
 *
 * This module buffers text across deltas and flushes once per
 * animation frame (~16 ms), cutting store updates ~30-50×.
 */
import { useAgentSessionStore } from '@/stores/agentSessionStore';

let _buffer = '';
let _rafId: number | null = null;

function flush(): void {
  const text = _buffer;
  _buffer = '';
  _rafId = null;
  if (!text) return;

  if (import.meta.env.DEV) {
    console.debug('[streamBatcher] Flushing', text.length, 'chars');
  }
  useAgentSessionStore.setState((state) => ({
    streamingText: state.streamingText + text,
    messages: state.messages.map((m) =>
      m.id === state.streamingMessageId ? { ...m, content: m.content + text } : m
    ),
  }));
}

/** Buffer a text-delta; flush will happen on the next animation frame. */
export function batchAppendText(text: string): void {
  _buffer += text;
  if (_rafId === null) {
    _rafId = requestAnimationFrame(flush);
  }
}

/**
 * Flush any pending buffer immediately. Call this on 'text-done'
 * so the final characters render before the streaming indicator disappears.
 */
export function flushStreamBuffer(): void {
  if (_rafId !== null) {
    cancelAnimationFrame(_rafId);
    _rafId = null;
  }
  if (_buffer) {
    flush();
  }
}
