/**
 * Agent Session Store — Zustand
 *
 * Manages: messages, Urania session state, tool calls, confirmation queue,
 * workflow timeline, and multi-conversation session list.
 * This is THE core store for the agent workspace.
 */
import { create } from 'zustand';
import { apiUrl } from '@/services/api';
import type {
  AgentMessage,
  ToolCallInfo,
  WorkflowStep,
  ConfirmationItem,
  ArtifactInfo,
  AgentLoopState,
  MemoryWriteInfo,
  ToolCallStatus,
  RiskLevel,
  StepStatus,
} from '@/types';
import type { SubAgentInfo } from '@/types/subagent';

// ─── Session Summary (sidebar list) ───

export interface SessionSummary {
  sessionId: string;
  projectId: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  status: string;
  messageCount: number;
}

// ─── State Interface ───

interface AgentSessionState {
  // Session identity
  sessionId: string | null;
  isActive: boolean;
  activeTurnId: string | null;
  lastEventSequence: number;

  // Multi-conversation support
  sessions: SessionSummary[];
  sessionsLoading: boolean;

  // Messages (agent console)
  messages: AgentMessage[];
  streamingMessageId: string | null;
  streamingText: string;

  // Reasoning/thinking content (streaming)
  streamingReasoningId: string | null;
  streamingReasoningText: string;

  // Tool calls (live + history)
  toolCalls: Record<string, ToolCallInfo>;

  // Workflow timeline
  workflowSteps: WorkflowStep[];
  loopState: AgentLoopState | null;

  // Confirmation queue
  confirmations: ConfirmationItem[];

  // Artifacts generated this session
  artifacts: ArtifactInfo[];
  memoryWrites: MemoryWriteInfo[];

  // Sub-agents dispatched this session (keyed by callId)
  subAgents: Record<string, SubAgentInfo>;

  // ─── Session list actions ───
  loadProjectSessions: (projectId: string) => Promise<void>;
  createNewSession: (projectId: string, title?: string) => Promise<string>;
  switchToSession: (sessionId: string) => Promise<void>;
  deleteSession: (sessionId: string) => Promise<void>;

  // ─── Conversation actions ───
  startSession: (sessionId: string) => void;
  setActiveTurn: (turnId: string | null, sequence?: number) => void;
  advanceEventSequence: (turnId: string, sequence: number) => boolean;
  loadSession: (
    sessionId: string,
    messages: AgentMessage[],
    extras?: {
      toolCalls?: Record<string, ToolCallInfo>;
      workflowSteps?: WorkflowStep[];
      artifacts?: ArtifactInfo[];
    },
  ) => void;
  endSession: () => void;

  addMessage: (msg: AgentMessage) => void;
  startStreaming: (messageId: string) => void;
  appendToStreamingMessage: (text: string) => void;
  updateStreamingText: (text: string) => void;
  finalizeStreaming: () => void;

  startReasoning: (messageId: string) => void;
  appendToStreamingReasoning: (text: string) => void;
  finalizeReasoning: () => void;

  updateToolCall: (callId: string, update: Partial<ToolCallInfo>) => void;
  setToolCall: (callId: string, info: ToolCallInfo) => void;

  updateWorkflowStep: (stepId: string, update: Partial<WorkflowStep>) => void;
  upsertWorkflowStep: (step: WorkflowStep) => void;
  setLoopState: (state: AgentLoopState) => void;

  addConfirmation: (item: ConfirmationItem) => void;
  resolveConfirmation: (callId: string, decision: 'approved' | 'rejected') => void;

  addArtifact: (artifact: ArtifactInfo) => void;
  addMemoryWrite: (memory: MemoryWriteInfo) => void;

  upsertSubAgent: (info: SubAgentInfo) => void;
  clearSubAgents: () => void;

  clearSession: () => void;
}

// ─── Helpers ───

/** Sanitise a raw session row from the backend into SessionSummary */
function normaliseSession(raw: Record<string, unknown>): SessionSummary {
  return {
    sessionId: String(raw.session_id || raw.sessionId || ''),
    projectId: String(raw.project_id || raw.projectId || ''),
    title: String(raw.title || raw.summary || '新对话'),
    createdAt: Number(raw.created_at || raw.createdAt || 0),
    updatedAt: Number(raw.updated_at || raw.updatedAt || 0),
    status: String(raw.status || 'active'),
    messageCount: Number(raw.message_count || raw.messageCount || 0),
  };
}

// ─── Store ───

export const useAgentSessionStore = create<AgentSessionState>((set, get) => ({
  sessionId: null,
  isActive: false,
  activeTurnId: null,
  lastEventSequence: 0,

  sessions: [],
  sessionsLoading: false,

  messages: [],
  streamingMessageId: null,
  streamingText: '',

  streamingReasoningId: null,
  streamingReasoningText: '',

  toolCalls: {},

  workflowSteps: [],
  loopState: null,

  confirmations: [],

  artifacts: [],
  memoryWrites: [],

  subAgents: {},

  // ─── Session List Actions ───

  loadProjectSessions: async (projectId: string) => {
    set({ sessionsLoading: true });
    try {
      const resp = await fetch(apiUrl(`/sessions/${encodeURIComponent(projectId)}`));
      if (!resp.ok) throw new Error(`Failed to load sessions: ${resp.status}`);
      const raw = await resp.json();
      const newSessions: SessionSummary[] = (Array.isArray(raw) ? raw : []).map(normaliseSession);
      set((state) => {
        // Merge: keep existing sessions from other projects, replace for this project
        const existing = state.sessions.filter((s) => s.projectId !== projectId);
        return { sessions: [...existing, ...newSessions], sessionsLoading: false };
      });
    } catch {
      set({ sessionsLoading: false });
    }
  },

  createNewSession: async (projectId: string, title?: string) => {
    try {
      const resp = await fetch(apiUrl('/sessions'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ projectId, title: title || '新对话' }),
      });
      if (!resp.ok) throw new Error(`Failed to create session: ${resp.status}`);
      const created = await resp.json();
      const sessionId = String(created.sessionId);
      const summary: SessionSummary = {
        sessionId,
        projectId: String(created.projectId),
        title: String(created.title || '新对话'),
        createdAt: Number(created.createdAt || Date.now()),
        updatedAt: Number(created.updatedAt || Date.now()),
        status: 'active',
        messageCount: 0,
      };
      set((state) => ({
        sessions: [summary, ...state.sessions],
        sessionId,  // Make this the active session
        isActive: false,
        messages: [],
        toolCalls: {},
        workflowSteps: [],
        loopState: null,
        confirmations: [],
        artifacts: [],
        memoryWrites: [],
        subAgents: {},
        streamingMessageId: null,
        streamingText: '',
        streamingReasoningId: null,
        streamingReasoningText: '',
        activeTurnId: null,
        lastEventSequence: 0,
      }));
      return sessionId;
    } catch {
      // Fallback: generate a local session ID and still update the store
      const fallbackId = `sess-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
      const summary: SessionSummary = {
        sessionId: fallbackId,
        projectId,
        title: title || '新对话',
        createdAt: Date.now(),
        updatedAt: Date.now(),
        status: 'active',
        messageCount: 0,
      };
      set((state) => ({
        sessions: [summary, ...state.sessions],
        sessionId: fallbackId,
        isActive: false,
        messages: [],
        toolCalls: {},
        workflowSteps: [],
        loopState: null,
        confirmations: [],
        artifacts: [],
        memoryWrites: [],
        subAgents: {},
        streamingMessageId: null,
        streamingText: '',
        streamingReasoningId: null,
        streamingReasoningText: '',
        activeTurnId: null,
        lastEventSequence: 0,
      }));
      return fallbackId;
    }
  },

  switchToSession: async (sessionId: string) => {
    if (!sessionId) return;
    // Clear current state first
    set({
      sessionId,
      isActive: false,
      messages: [],
      streamingMessageId: null,
      streamingText: '',
      streamingReasoningId: null,
      streamingReasoningText: '',
      activeTurnId: null,
      lastEventSequence: 0,
      toolCalls: {},
      workflowSteps: [],
      loopState: null,
      confirmations: [],
      artifacts: [],
      memoryWrites: [],
    });

    try {
      // Load messages from backend
      const resp = await fetch(apiUrl(`/sessions/${encodeURIComponent(sessionId)}/messages`));
      if (resp.ok) {
        const raw = await resp.json();
        const messages: AgentMessage[] = (Array.isArray(raw) ? raw : []).map((m: Record<string, unknown>) => ({
          id: String(m.message_id || m.id || ''),
          role: (String(m.role || 'assistant')) as AgentMessage['role'],
          content: String(m.content || ''),
          timestamp: Number(m.timestamp || Date.now()),
          isStreaming: false,
        }));
        set({ messages });
      }
    } catch {
      // Session messages couldn't be loaded; start empty
    }
  },

  deleteSession: async (sessionId: string) => {
    try {
      await fetch(apiUrl(`/sessions/${encodeURIComponent(sessionId)}`), { method: 'DELETE' });
    } catch {
      // Best effort
    }
    const { sessionId: currentId } = get();
    set((state) => ({
      sessions: state.sessions.filter((s) => s.sessionId !== sessionId),
    }));
    // If the deleted session was active, clear
    if (currentId === sessionId) {
      get().clearSession();
    }
  },

  // ─── Conversation Actions ───

  startSession: (sessionId) =>
    set({
      sessionId,
      isActive: true,
    }),

  setActiveTurn: (activeTurnId, sequence = 0) =>
    set({ activeTurnId, lastEventSequence: sequence, isActive: Boolean(activeTurnId) }),

  advanceEventSequence: (turnId, sequence) => {
    const state = get();
    if (state.activeTurnId !== turnId || sequence <= state.lastEventSequence) return false;
    set({ lastEventSequence: sequence });
    return true;
  },

  loadSession: (sessionId, messages, extras) =>
    set({
      sessionId,
      isActive: true,
      messages,
      streamingMessageId: null,
      streamingText: '',
      toolCalls: extras?.toolCalls || {},
      workflowSteps: extras?.workflowSteps || [],
      loopState: null,
      confirmations: [],
      artifacts: extras?.artifacts || [],
      memoryWrites: [],
      activeTurnId: null,
      lastEventSequence: 0,
    }),

  endSession: () =>
    set({ isActive: false }),

  addMessage: (msg) =>
    set((state) => ({
      messages: [...state.messages, msg],
    })),

  updateStreamingText: (text) =>
    set((state) => ({ streamingText: state.streamingText + text })),

  startStreaming: (messageId) =>
    set({ streamingMessageId: messageId, streamingText: '' }),

  /** Directly append text to the streaming message content for real-time display */
  appendToStreamingMessage: (text) =>
    set((state) => ({
      streamingText: state.streamingText + text,
      messages: state.messages.map((m) =>
        m.id === state.streamingMessageId ? { ...m, content: m.content + text } : m
      ),
    })),

  finalizeStreaming: () => {
    const { streamingMessageId } = get();
    if (!streamingMessageId) return;
    set((state) => ({
      messages: state.messages.map((m) =>
        m.id === streamingMessageId ? { ...m, isStreaming: false } : m
      ),
      streamingMessageId: null,
      streamingText: '',
    }));
  },

  startReasoning: (messageId: string) =>
    set({ streamingReasoningId: messageId, streamingReasoningText: '' }),

  appendToStreamingReasoning: (text: string) =>
    set((state) => ({
      streamingReasoningText: state.streamingReasoningText + text,
      messages: state.messages.map((m) =>
        m.id === state.streamingReasoningId
          ? { ...m, reasoningContent: (m.reasoningContent || '') + text, isReasoningStreaming: true }
          : m
      ),
    })),

  finalizeReasoning: () =>
    set((state) => ({
      messages: state.messages.map((m) =>
        m.id === state.streamingReasoningId ? { ...m, isReasoningStreaming: false } : m
      ),
      streamingReasoningId: null,
      streamingReasoningText: '',
    })),

  updateToolCall: (callId, update) =>
    set((state) => ({
      toolCalls: {
        ...state.toolCalls,
        [callId]: { ...state.toolCalls[callId], ...update },
      },
    })),

  setToolCall: (callId, info) =>
    set((state) => ({
      toolCalls: { ...state.toolCalls, [callId]: info },
    })),

  updateWorkflowStep: (stepId, update) =>
    set((state) => ({
      workflowSteps: state.workflowSteps.map((s) =>
        s.stepId === stepId ? { ...s, ...update, timestamp: Date.now() } : s
      ),
    })),

  upsertWorkflowStep: (step) =>
    set((state) => {
      const exists = state.workflowSteps.some((s) => s.stepId === step.stepId);
      return {
        workflowSteps: exists
          ? state.workflowSteps.map((s) => (s.stepId === step.stepId ? { ...step, timestamp: Date.now() } : s))
          : [...state.workflowSteps, { ...step, timestamp: Date.now() }],
      };
    }),

  setLoopState: (loopState) =>
    set({ loopState: { ...loopState, updatedAt: Date.now() } }),

  addConfirmation: (item) =>
    set((state) => {
      const existing = state.confirmations.find((confirmation) => confirmation.callId === item.callId);
      return {
        confirmations: existing
          ? state.confirmations.map((confirmation) => confirmation.callId === item.callId ? { ...confirmation, ...item } : confirmation)
          : [...state.confirmations, item],
      };
    }),

  resolveConfirmation: (callId, decision) =>
    set((state) => ({
      confirmations: state.confirmations.map((c) =>
        c.callId === callId ? { ...c, resolvedAt: Date.now(), decision } : c
      ),
    })),

  addArtifact: (artifact) =>
    set((state) => {
      const key = artifact.id || artifact.path || artifact.name;
      const exists = state.artifacts.some((item) => (item.id || item.path || item.name) === key);
      return {
        artifacts: exists
          ? state.artifacts.map((item) => ((item.id || item.path || item.name) === key ? artifact : item))
          : [...state.artifacts, artifact],
      };
    }),

  addMemoryWrite: (memory) =>
    set((state) => {
      const timestamp = memory.timestamp ?? Date.now();
      const item = { ...memory, timestamp };
      const exists = state.memoryWrites.some((m) => m.memoryId === memory.memoryId);
      return {
        memoryWrites: exists
          ? state.memoryWrites.map((m) => (m.memoryId === memory.memoryId ? item : m))
          : [item, ...state.memoryWrites],
      };
    }),

  upsertSubAgent: (info) =>
    set((state) => ({
      subAgents: { ...state.subAgents, [info.callId]: info },
    })),

  clearSubAgents: () => set({ subAgents: {} }),

  clearSession: () =>
    set({
      sessionId: null,
      isActive: false,
      messages: [],
      toolCalls: {},
      workflowSteps: [],
      loopState: null,
      confirmations: [],
      artifacts: [],
      memoryWrites: [],
      subAgents: {},
      streamingMessageId: null,
      streamingText: '',
      streamingReasoningId: null,
      streamingReasoningText: '',
      activeTurnId: null,
      lastEventSequence: 0,
    }),
}));
