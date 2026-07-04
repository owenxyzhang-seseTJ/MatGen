/**
 * MatGen — AgentConsole
 *
 * Container component that combines MessageList + AgentSender and owns
 * the message-send pipeline:
 *
 *   1. Append the user message via agentSessionStore.addMessage
 *   2. Build a UraniaRunRequest with the current project / structure / autonomy
 *      / locale / model context
 *   3. In Electron: call window.matgen.urania.run(request) — the Urania event
 *      subscription in useUraniaEvents feeds streaming text / tool calls /
 *      workflow patches back into the store.
 *   4. In browser dev (no window.matgen): fall back to aurania.runAgentSession
 *      and pump the SSE stream into the same store actions.
 *
 * Layout: flex column — MessageList grows, AgentSender pinned to bottom.
 *
 * Event → store mapping lives in utils/dispatchEvent.ts (shared with
 * useUraniaEvents) so the Electron bridge and SSE fallback stay in sync.
 */
import React, { useCallback, useRef, useState } from 'react';
import { useAgentSessionStore } from '@/stores/agentSessionStore';
import { useProjectStore } from '@/stores/projectStore';
import { useUIStore } from '@/stores/uiStore';
import { useDocumentStore } from '@/stores/documentStore';
import { resumeAgentSession, runAgentSession } from '@/services/api';
import { translateRawUraniaEvent } from '@/utils/events';
import { dispatchUraniaEvent } from '@/utils/dispatchEvent';
import type { UraniaFrontendEvent, UraniaRunRequest } from '@/types';
import MessageList from './MessageList';
import AgentSender from './AgentSender';

// ─── SSE stream parser (dev fallback) ───
// Reads a fetch Response body as a stream of SSE-style `data: {...}` lines
// and dispatches each parsed UraniaFrontendEvent into the agent session store.

async function pumpSseStream(response: Response): Promise<void> {
  if (!response.body) return;
  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';

  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      // SSE events are separated by double newlines.
      let sepIdx: number;
      while ((sepIdx = buffer.indexOf('\n\n')) !== -1) {
        const rawEvent = buffer.slice(0, sepIdx);
        buffer = buffer.slice(sepIdx + 2);
        // Each event may have multiple lines; we only care about `data:` lines.
        const dataLines = rawEvent
          .split('\n')
          .filter((l) => l.startsWith('data:'))
          .map((l) => l.slice(5).trimStart());
        if (dataLines.length === 0) continue;
        const payload = dataLines.join('\n');
        if (!payload) continue;
        try {
          const raw = JSON.parse(payload) as Record<string, unknown>;
          const event = translateRawUraniaEvent(raw) ?? (raw as unknown as UraniaFrontendEvent);
          dispatchUraniaEvent(event);
        } catch {
          // Malformed JSON — skip. Don't crash the stream.
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}

// ─── Component ───

const AgentConsole: React.FC = () => {
  const streamingMessageId = useAgentSessionStore((s) => s.streamingMessageId);
  const streamingReasoningId = useAgentSessionStore((s) => s.streamingReasoningId);
  const sessionId = useAgentSessionStore((s) => s.sessionId);
  const addMessage = useAgentSessionStore((s) => s.addMessage);
  const startSession = useAgentSessionStore((s) => s.startSession);
  const finalizeStreaming = useAgentSessionStore((s) => s.finalizeStreaming);
  const finalizeReasoning = useAgentSessionStore((s) => s.finalizeReasoning);

  const currentProject = useProjectStore((s) => s.currentProject);
  const currentStructure = useProjectStore((s) => s.currentStructure);

  const autonomyLevel = useUIStore((s) => s.autonomyLevel);
  const selectedModelName = useUIStore((s) => s.selectedModelName);
  const locale = useUIStore((s) => s.effectiveLocale);
  const availableModels = useUIStore((s) => s.availableModels);

  const [localSelectedModel, setLocalSelectedModel] = useState(selectedModelName || '');

  const tabs = useDocumentStore((s) => s.tabs);
  const activeTabId = useDocumentStore((s) => s.activeTabId);

  // Track the in-flight SSE reader so the Stop button can cancel it.
  const abortRef = useRef<AbortController | null>(null);

  // Derive a sessionId: prefer document tab data, else store, else generate.
  const resolveSessionId = useCallback((): string => {
    if (activeTabId) {
      const tab = tabs.find((t) => t.id === activeTabId);
      const tabSession = tab?.data?.sessionId;
      if (typeof tabSession === 'string' && tabSession) return tabSession;
    }
    if (sessionId) return sessionId;
    const generated = `sess-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;
    startSession(generated);
    return generated;
  }, [activeTabId, tabs, sessionId, startSession]);

  const handleSend = useCallback(
    async (text: string, options?: { thinking: boolean; thinkingIntensity: string; webSearch: boolean }) => {
      if (!text.trim()) return;
      const isElectron = typeof window !== 'undefined' && Boolean(window.matgen);

      // 1. Append the user message immediately.
      addMessage({
        id: `user-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`,
        role: 'user',
        content: text,
        timestamp: Date.now(),
      });

      // 2. Build the UraniaRunRequest.
      const resolvedSessionId = resolveSessionId();
      const lowerText = text.trim().toLowerCase();
      const isResearchRequest = lowerText.startsWith('/research') || lowerText.startsWith('/arbor') || lowerText.includes('arbor') || lowerText.includes('优化');
      if (isResearchRequest) {
        useUIStore.getState().setInspectorTab('research');
      }
      const request: UraniaRunRequest = {
        sessionId: resolvedSessionId,
        message: text,
        context: {
          projectId: currentProject?.projectId ?? 'default',
          structureId: currentStructure?.structureId,
          autonomyLevel,
          locale,
          model: selectedModelName || undefined,
          // Sender options
          thinking: options?.thinking,
          thinkingIntensity: options?.thinkingIntensity as 'low' | 'medium' | 'high' | undefined,
          webSearch: options?.webSearch,
          // Reply settings from localStorage
          replyStyle: (() => { try { return localStorage.getItem('matgen.replyStyle') || 'professional'; } catch { return 'professional'; } })(),
          creativity: (() => { try { return parseFloat(localStorage.getItem('matgen.creativity') || '0.3'); } catch { return 0.3; } })(),
          ...(isResearchRequest ? { activeSkill: 'research', researchMode: 'smoke', useResearchMemory: true } : {}),
        },
      };

      // 3. Dispatch to the runtime.
      if (isElectron && window.matgen?.urania?.run) {
        // Electron — Urania events arrive via useUraniaEvents subscription.
        try {
          await window.matgen.urania.run(request);
        } catch (err) {
          addMessage({
            id: `err-${Date.now()}`,
            role: 'system',
            content: `[agent.run] ${err instanceof Error ? err.message : String(err)}`,
            timestamp: Date.now(),
          });
        }
      } else {
        // Browser dev fallback — pump SSE stream into the store.
        const controller = new AbortController();
        abortRef.current = controller;
        try {
          const response = await runAgentSession({
            sessionId: request.sessionId,
            message: request.message,
            context: request.context as Record<string, unknown>,
            signal: controller.signal,
          });
          if (!response.ok) {
            const body = await response.json().catch(() => ({}));
            throw new Error(body.detail || `agent.run failed: ${response.status} ${response.statusText}`);
          }
          await pumpSseStream(response);
        } catch (err) {
          if (controller.signal.aborted) {
            // User pressed Stop — finalize whatever was streaming.
            finalizeStreaming();
          } else {
            addMessage({
              id: `err-${Date.now()}`,
              role: 'system',
              content: `[agent.run] ${err instanceof Error ? err.message : String(err)}`,
              timestamp: Date.now(),
            });
          }
        } finally {
          abortRef.current = null;
        }
      }
    },
    [
      addMessage,
      autonomyLevel,
      currentProject,
      currentStructure,
      finalizeStreaming,
      locale,
      resolveSessionId,
      selectedModelName,
    ],
  );

  const handleStop = useCallback(() => {
    // Cancel any in-flight SSE fetch.
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
    // Notify backend to cancel
    const sid = useAgentSessionStore.getState().sessionId;
    if (sid) {
      fetch('/api/agent/cancel/' + encodeURIComponent(sid), { method: 'POST' }).catch(() => {});
    }
    // Finalize both streaming text and reasoning.
    finalizeStreaming();
    finalizeReasoning();
  }, [finalizeStreaming, finalizeReasoning]);

  const handleResumeAfterConfirmation = useCallback(
    async (callId?: string) => {
      const sid = useAgentSessionStore.getState().sessionId;
      if (!sid) return;
      const controller = new AbortController();
      abortRef.current = controller;
      try {
        const response = await resumeAgentSession({
          sessionId: sid,
          callId,
          context: {
            projectId: currentProject?.projectId ?? 'default',
            structureId: currentStructure?.structureId,
            autonomyLevel,
            locale,
            model: selectedModelName || undefined,
          },
          signal: controller.signal,
        });
        if (!response.ok) {
          const body = await response.json().catch(() => ({}));
          throw new Error(body.detail || `agent.resume failed: ${response.status} ${response.statusText}`);
        }
        await pumpSseStream(response);
      } catch (err) {
        if (!controller.signal.aborted) {
          addMessage({
            id: `resume-err-${Date.now()}`,
            role: 'system',
            content: `[agent.resume] ${err instanceof Error ? err.message : String(err)}`,
            timestamp: Date.now(),
          });
        }
      } finally {
        abortRef.current = null;
      }
    },
    [addMessage, autonomyLevel, currentProject, currentStructure, locale, selectedModelName],
  );

  // Resume the paused backend loop after confirmation approval.
  React.useEffect(() => {
    const handler = (event: Event) => {
      const detail = (event as CustomEvent<{ action?: string; callId?: string }>).detail;
      if (detail?.action !== 'approved') return;
      void handleResumeAfterConfirmation(detail.callId);
    };
    window.addEventListener('matgen:confirmation-resolved', handler);
    return () => window.removeEventListener('matgen:confirmation-resolved', handler);
  }, [handleResumeAfterConfirmation]);

  const handlePromptClick = useCallback(
    (text: string) => {
      void handleSend(text);
    },
    [handleSend],
  );

  return (
    <div
      className="matgen-agent-console"
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        width: '100%',
        background: 'var(--matgen-color-bg-container)',
        padding: '0 24px 24px',
      }}
    >
      {/* MessageList eats all remaining space, scrolls internally */}
      <div style={{ flex: 1, minHeight: 0 }}>
        <MessageList onPromptClick={handlePromptClick} />
      </div>
      {/* AgentSender pinned to bottom — height determined by content */}
      <AgentSender
        loading={Boolean(streamingMessageId || streamingReasoningId)}
        onSend={handleSend}
        onStop={handleStop}
        onPromptClick={handlePromptClick}
        availableModels={availableModels}
        selectedModel={localSelectedModel || selectedModelName || ''}
        onModelChange={(m) => {
          setLocalSelectedModel(m);
          useUIStore.getState().setSelectedModelName(m);
        }}
      />
    </div>
  );
};

export default AgentConsole;
