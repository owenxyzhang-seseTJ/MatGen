/**
 * dispatchUraniaEvent — Single source of truth for applying a UraniaFrontendEvent
 * to the agentSessionStore + projectStore + structureEdit side-effects.
 *
 * Used by BOTH:
 *  - useUraniaEvents hook (Electron bridge + window CustomEvent fallback)
 *  - AgentConsole pumpSseStream (browser dev SSE fallback)
 *
 * Keeping this in one place prevents the two consumers from drifting.
 */
import { useAgentSessionStore } from '@/stores/agentSessionStore';
import { useProjectStore } from '@/stores/projectStore';
import { applyStructureEditResult } from '@/utils/structureEdit';
import { batchAppendText, flushStreamBuffer } from '@/utils/streamBatcher';
import type { UraniaFrontendEvent } from '@/types';
import type { SubAgentInfo } from '@/types/subagent';

export function dispatchUraniaEvent(event: UraniaFrontendEvent): void {
  const store = useAgentSessionStore.getState();

  switch (event.type) {
    case 'text-delta': {
      const { messageId, text } = event.payload;
      if (store.streamingMessageId !== messageId) {
        store.addMessage({
          id: messageId,
          role: 'assistant',
          content: '',
          timestamp: Date.now(),
          isStreaming: true,
        });
        store.startStreaming(messageId);
      }
      batchAppendText(text);
      break;
    }

    case 'text-done':
      flushStreamBuffer();
      store.finalizeStreaming();
      break;

    case 'reasoning-delta': {
      const { messageId, text } = event.payload;
      if (store.streamingReasoningId !== messageId) {
        const existing = store.messages.find((m) => m.id === messageId);
        if (!existing) {
          store.addMessage({
            id: messageId,
            role: 'assistant',
            content: '',
            reasoningContent: '',
            timestamp: Date.now(),
            isStreaming: false,
            isReasoningStreaming: true,
          });
        }
        store.startReasoning(messageId);
      }
      store.appendToStreamingReasoning(text);
      break;
    }

    case 'reasoning-done':
      store.finalizeReasoning();
      break;

    case 'tool-call': {
      const p = event.payload;
      store.setToolCall(p.callId, {
        callId: p.callId,
        toolName: p.toolName,
        params: p.params,
        status: p.status,
        riskLevel: p.riskLevel,
        requiresConfirmation: p.requiresConfirmation,
      });
      break;
    }

    case 'tool-result': {
      const p = event.payload;
      store.updateToolCall(p.callId, {
        status: p.status,
        result: p.result,
        error: p.error,
        artifact: p.artifact,
        durationMs: p.durationMs,
      });
      if (p.artifact) store.addArtifact(p.artifact);
      void applyStructureEditResult(p.result);
      break;
    }

    case 'workflow-patch': {
      const p = event.payload;
      store.upsertWorkflowStep({
        stepId: p.stepId,
        stepName: p.stepName,
        status: p.status,
        progress: p.progress,
        detail: p.detail,
      });
      break;
    }

    case 'loop-patch': {
      const p = event.payload;
      store.setLoopState({
        sessionId: p.sessionId,
        phase: p.phase,
        iteration: p.iteration,
        cycle: p.cycle,
        budget: p.budget,
        pendingAction: p.pendingAction,
        stopReason: p.stopReason,
        detail: p.detail,
      });
      break;
    }

    case 'memory-write': {
      const p = event.payload;
      store.addMemoryWrite({
        memoryId: p.memoryId,
        memoryType: p.memoryType,
        title: p.title,
        status: p.status,
        reversible: p.reversible,
      });
      break;
    }

    case 'confirmation-required': {
      const p = event.payload;
      store.addConfirmation({
        callId: p.callId,
        toolName: p.toolName,
        description: p.description,
        riskLevel: p.riskLevel,
        params: p.params,
        timestamp: Date.now(),
        timeoutSec: p.timeoutSec,
        sessionId: store.sessionId || undefined,
        turnId: store.activeTurnId || undefined,
      });
      break;
    }

    case 'session-cancelled':
      flushStreamBuffer();
      store.finalizeStreaming();
      store.endSession();
      store.setActiveTurn(null);
      store.addMessage({
        id: 'cancel-' + Date.now(),
        role: 'system',
        content: '[Session cancelled by user]',
        timestamp: Date.now(),
      });
      {
        const pid = useProjectStore.getState().currentProject?.projectId;
        if (pid) store.loadProjectSessions(pid);
      }
      break;

    case 'session-done':
      flushStreamBuffer();
      store.finalizeStreaming();
      store.endSession();
      store.setActiveTurn(null);
      {
        const pid = useProjectStore.getState().currentProject?.projectId;
        if (pid) store.loadProjectSessions(pid);
      }
      break;

    case 'subagent-result': {
      const p = event.payload;
      const info: SubAgentInfo = {
        callId: p.callId,
        name: p.subagentName,
        status: p.status === 'completed' ? 'completed' : 'failed',
        summary: (p.result as Record<string, unknown> | undefined)?.summary as string | undefined,
        result: p.result,
        error: p.error,
        durationMs: p.durationMs,
        dispatchedAt: Date.now() - (p.durationMs ?? 0),
      };
      store.upsertSubAgent(info);
      if (p.callId) {
        store.updateToolCall(p.callId, {
          status: p.status === 'completed' ? 'completed' : 'failed',
          result: p.result,
          error: p.error,
          durationMs: p.durationMs,
        });
      }
      break;
    }

    case 'error': {
      const p = event.payload;
      store.addMessage({
        id: `err-${Date.now()}`,
        role: 'system',
        content: `[${p.code}] ${p.message}`,
        timestamp: Date.now(),
      });
      break;
    }
  }
}
