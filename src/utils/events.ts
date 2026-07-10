/**
 * Shared event translation — Unified Urania Event Layer
 *
 * Converts raw backend SSE events (snake_case) to stable
 * frontend UraniaFrontendEvent (camelCase).
 *
 * Used by BOTH:
 * - Electron main process (translatePiEvent in electron-app/main/index.ts)
 * - Browser dev fallback (AgentConsole direct SSE)
 *
 * THIS IS THE SINGLE SOURCE OF TRUTH for event shape translation.
 */
import type { UraniaFrontendEvent, ArtifactInfo } from '@/types';

/**
 * Translate a raw backend event into a stable UraniaFrontendEvent.
 * Accepts both snake_case (from backend SSE) and camelCase (from electron bridge).
 */
export function translateRawUraniaEvent(raw: Record<string, unknown>): UraniaFrontendEvent | null {
  const eventType = raw.type as string;

  switch (eventType) {
    case 'text_delta':
      return {
        type: 'text-delta',
        payload: {
          text: (raw.text as string) || '',
          messageId: (raw.message_id || raw.messageId) as string || '',
        },
      };

    case 'text_done':
      return {
        type: 'text-done',
        payload: { messageId: (raw.message_id || raw.messageId) as string || '' },
      };

    case 'reasoning_delta':
      return {
        type: 'reasoning-delta',
        payload: {
          text: (raw.text as string) || '',
          messageId: (raw.message_id || raw.messageId) as string || '',
        },
      };

    case 'reasoning_done':
      return {
        type: 'reasoning-done',
        payload: { messageId: (raw.message_id || raw.messageId) as string || '' },
      };

    case 'tool_call':
      return {
        type: 'tool-call',
        payload: {
          callId: (raw.call_id || raw.callId) as string || '',
          toolName: (raw.tool_name || raw.toolName) as string || 'unknown',
          params: (raw.params as Record<string, unknown>) || {},
          status: ((raw.status as string) || 'preparing') as 'preparing' | 'waiting_confirmation' | 'running',
          riskLevel: ((raw.risk_level || raw.riskLevel) as string || 'safe') as 'safe' | 'medium' | 'high' | 'unknown',
          requiresConfirmation: Boolean(raw.requires_confirmation || raw.requiresConfirmation),
        },
      };

    case 'tool_result':
      return {
        type: 'tool-result',
        payload: {
          callId: (raw.call_id || raw.callId) as string || '',
          toolName: (raw.tool_name || raw.toolName) as string || '',
          status: ((raw.status as string) || 'completed') as 'completed' | 'failed' | 'rejected',
          result: raw.result,
          error: (raw.error as string) || undefined,
          artifact: raw.artifact as ArtifactInfo | undefined,
          durationMs: (raw.duration_ms || raw.durationMs) as number || 0,
        },
      };

    case 'workflow_patch':
    case 'workflow_step':
      return {
        type: 'workflow-patch',
        payload: {
          workflowId: (raw.workflow_id || raw.workflowId) as string || '',
          stepId: (raw.step_id || raw.stepId) as string || '',
          stepName: (raw.step_name || raw.stepName) as string || '',
          status: ((raw.status as string) || 'waiting') as 'waiting' | 'running' | 'completed' | 'needs_confirmation' | 'failed',
          progress: (raw.progress as number) ?? undefined,
          detail: (raw.detail as string) || undefined,
        },
      };

    case 'loop_patch':
      return {
        type: 'loop-patch',
        payload: {
          sessionId: (raw.session_id || raw.sessionId) as string || '',
          phase: (raw.phase as string) || 'plan',
          iteration: Number(raw.iteration ?? 0),
          cycle: raw.cycle === undefined || raw.cycle === null ? undefined : Number(raw.cycle),
          budget: (raw.budget as Record<string, unknown>) || {},
          pendingAction: (raw.pending_action || raw.pendingAction) as string || undefined,
          stopReason: (raw.stop_reason || raw.stopReason) as string || undefined,
          detail: (raw.detail as string) || undefined,
        },
      };

    case 'memory_write':
      return {
        type: 'memory-write',
        payload: {
          memoryId: (raw.memory_id || raw.memoryId) as string || '',
          memoryType: (raw.memory_type || raw.memoryType) as string || '',
          title: (raw.title as string) || '',
          status: (raw.status as string) || 'created',
          reversible: raw.reversible !== false,
        },
      };

    case 'confirmation_required':
      return {
        type: 'confirmation-required',
        payload: {
          callId: (raw.call_id || raw.callId) as string || '',
          toolName: (raw.tool_name || raw.toolName) as string || '',
          description: (raw.description as string) || '',
          riskLevel: ((raw.risk_level || raw.riskLevel) as string || 'medium') as 'medium' | 'high' | 'unknown',
          params: (raw.params as Record<string, unknown>) || {},
          timeoutSec: (raw.timeout_sec || raw.timeoutSec) as number | undefined,
        },
      };

    case 'session_cancelled':
      return {
        type: 'session-cancelled',
        payload: {},
      };

    case 'subagent_result':
      return {
        type: 'subagent-result',
        payload: {
          callId: (raw.call_id || raw.callId) as string || '',
          subagentName: (raw.subagent_name || raw.subagentName) as string || '',
          status: ((raw.status as string) || 'completed') as 'completed' | 'failed',
          result: raw.result as Record<string, unknown> | undefined,
          error: (raw.error as string) || undefined,
          durationMs: (raw.duration_ms || raw.durationMs) as number || 0,
        },
      };

    case 'session_done':
      return {
        type: 'session-done',
        payload: {
          sessionId: (raw.session_id || raw.sessionId) as string || '',
          summary: (raw.summary as string) || '',
        },
      };

    case 'error':
      return {
        type: 'error',
        payload: {
          code: (raw.code as string) || 'UNKNOWN',
          message: (raw.message as string) || 'Unknown error',
        },
      };

    default:
      return null;
  }
}
