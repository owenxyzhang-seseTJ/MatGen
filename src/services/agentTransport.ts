import { apiFetch } from '@/services/api';
import { dispatchUraniaEvent } from '@/utils/dispatchEvent';
import { translateRawUraniaEvent } from '@/utils/events';
import { useAgentSessionStore } from '@/stores/agentSessionStore';
import type { AgentEventEnvelope, UraniaFrontendEvent } from '@/types';

export interface AgentTurnHandle {
  sessionId: string;
  turnId: string;
  status: string;
}

export async function createAgentTurn(request: {
  sessionId: string;
  message: string;
  context: Record<string, unknown>;
}): Promise<AgentTurnHandle> {
  const response = await apiFetch(`/agent/sessions/${encodeURIComponent(request.sessionId)}/turns`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: request.message, context: request.context }),
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || `create turn failed: ${response.status}`);
  return {
    sessionId: String(body.sessionId || request.sessionId),
    turnId: String(body.turnId || ''),
    status: String(body.status || 'running'),
  };
}

export function applyAgentEnvelope(envelope: AgentEventEnvelope): void {
  const store = useAgentSessionStore.getState();
  if (!store.advanceEventSequence(envelope.turnId, Number(envelope.sequence || 0))) return;
  const raw = { ...(envelope.payload || {}), type: envelope.type };
  const event = translateRawUraniaEvent(raw) ?? (raw as unknown as UraniaFrontendEvent);
  dispatchUraniaEvent(event);
}

async function pump(response: Response): Promise<void> {
  if (!response.body) throw new Error('Agent event stream has no body');
  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';
  const consume = (block: string) => {
    const payload = block.split(/\r?\n/).filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trimStart()).join('\n');
    if (!payload) return;
    applyAgentEnvelope(JSON.parse(payload) as AgentEventEnvelope);
  };
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let match: RegExpExecArray | null;
      while ((match = /\r?\n\r?\n/.exec(buffer))) {
        consume(buffer.slice(0, match.index));
        buffer = buffer.slice(match.index + match[0].length);
      }
    }
    buffer += decoder.decode();
    if (buffer.trim()) consume(buffer);
  } finally {
    reader.releaseLock();
  }
}

export async function streamAgentTurn(sessionId: string, turnId: string, signal?: AbortSignal): Promise<void> {
  let retries = 0;
  while (!signal?.aborted) {
    const after = useAgentSessionStore.getState().lastEventSequence;
    try {
      const response = await apiFetch(
        `/agent/sessions/${encodeURIComponent(sessionId)}/turns/${encodeURIComponent(turnId)}/events?after=${after}`,
        { signal },
      );
      if (!response.ok) throw new Error(`event stream failed: ${response.status}`);
      await pump(response);
      return;
    } catch (error) {
      if (signal?.aborted) throw error;
      retries += 1;
      if (retries > 3) throw error;
      await new Promise((resolve) => window.setTimeout(resolve, retries * 300));
    }
  }
}

export async function resolveTurnConfirmation(request: {
  sessionId: string;
  turnId: string;
  callId: string;
  decision: 'approve' | 'reject';
  context?: Record<string, unknown>;
}): Promise<void> {
  const response = await apiFetch(
    `/agent/sessions/${encodeURIComponent(request.sessionId)}/turns/${encodeURIComponent(request.turnId)}`
      + `/confirmations/${encodeURIComponent(request.callId)}`,
    {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision: request.decision, context: request.context || {} }),
    },
  );
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || `confirmation failed: ${response.status}`);
}

export async function cancelAgentTurn(sessionId: string, turnId: string): Promise<void> {
  const response = await apiFetch(
    `/agent/sessions/${encodeURIComponent(sessionId)}/turns/${encodeURIComponent(turnId)}/cancel`,
    { method: 'POST' },
  );
  if (!response.ok) throw new Error(`cancel failed: ${response.status}`);
}
