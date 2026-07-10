import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { applyAgentEnvelope, resolveTurnConfirmation } from './agentTransport';
import { useAgentSessionStore } from '@/stores/agentSessionStore';

describe('AgentTransport event contract', () => {
  beforeEach(() => {
    useAgentSessionStore.getState().clearSession();
    useAgentSessionStore.getState().startSession('s1');
    useAgentSessionStore.getState().setActiveTurn('t1', 0);
  });

  afterEach(() => vi.unstubAllGlobals());

  it('deduplicates confirmations and rejects stale turn events', () => {
    applyAgentEnvelope({
      sessionId: 's1', turnId: 't1', sequence: 1, type: 'confirmation_required', payload: {
        call_id: 'c1', tool_name: 'danger', description: 'review', risk_level: 'high', params: {},
      },
    });
    applyAgentEnvelope({
      sessionId: 's1', turnId: 't1', sequence: 2, type: 'confirmation_required', payload: {
        call_id: 'c1', tool_name: 'danger', description: 'review again', risk_level: 'high', params: {},
      },
    });
    applyAgentEnvelope({
      sessionId: 's1', turnId: 'stale-turn', sequence: 99, type: 'confirmation_required', payload: {
        call_id: 'stale', tool_name: 'danger', description: 'stale', risk_level: 'high', params: {},
      },
    });

    const state = useAgentSessionStore.getState();
    expect(state.confirmations).toHaveLength(1);
    expect(state.confirmations[0].description).toBe('review again');
    expect(state.lastEventSequence).toBe(2);
  });

  it('does not mark a failed confirmation request as resolved', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(
      JSON.stringify({ detail: 'confirmation_not_pending' }),
      { status: 409, headers: { 'Content-Type': 'application/json' } },
    )));

    await expect(resolveTurnConfirmation({
      sessionId: 's1', turnId: 't1', callId: 'c1', decision: 'approve',
    })).rejects.toThrow('confirmation_not_pending');
  });

  it('clears the active turn only on a backend session-done event', () => {
    applyAgentEnvelope({
      sessionId: 's1', turnId: 't1', sequence: 1, type: 'session_done', payload: {
        session_id: 's1', summary: 'done',
      },
    });
    expect(useAgentSessionStore.getState().activeTurnId).toBeNull();
  });
});
