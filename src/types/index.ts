/**
 * MatGen Urania Agent — Core TypeScript Types
 *
 * These types define the data model shared across stores, services,
 * and components. They mirror the backend schema and Electron IPC contract.
 */
import type { SubAgentInfo } from './subagent';

// ─── Project & Structure ───

export interface Project {
  projectId: string;
  name: string;
  createdAt: number;
  updatedAt: number;
  metadata?: Record<string, unknown>;
}

export interface Structure {
  structureId: string;
  projectId: string;
  name: string;
  version: number;
  sourceFormat: string;
  sourceText?: string;
  lattice?: Lattice;
  atoms: Atom[];
  bonds?: Bond[];
  metadata: StructureMetadata;
}

export interface Lattice {
  a: number; b: number; c: number;
  alpha: number; beta: number; gamma: number;
  vectors: [number[], number[], number[]];
}

export interface Atom {
  index: number;
  element: string;
  label?: string;
  cartesian: [number, number, number];
  fractional: [number, number, number];
  charge: number;
  mass: number;
  fixed: [boolean, boolean, boolean];
  tag: string;
}

export interface Bond {
  atom1: number;
  atom2: number;
  order: 1 | 2 | 3;
}

export interface StructureMetadata {
  sourceFormat: string;
  sourceFileName: string;
  spaceGroup?: string;
  formula: string;
  density: number;
  volume: number;
  importTime: number;
}

// ─── Agent Session & Messages ───

export type MessageRole = 'user' | 'assistant' | 'system';

export interface AgentMessage {
  id: string;
  role: MessageRole;
  content: string;
  timestamp: number;
  toolCalls?: ToolCallInfo[];
  /** Sub-agents dispatched from this message. */
  subAgents?: SubAgentInfo[];
  isStreaming?: boolean;
  /** LLM reasoning/thinking content (DeepSeek-R1, QwQ, etc.) */
  reasoningContent?: string;
  isReasoningStreaming?: boolean;
}

export interface ToolCallInfo {
  callId: string;
  toolName: string;
  params: Record<string, unknown>;
  status: ToolCallStatus;
  riskLevel: RiskLevel;
  requiresConfirmation?: boolean;
  result?: unknown;
  error?: string;
  artifact?: ArtifactInfo;
  durationMs?: number;
}

export type ToolCallStatus = 'pending' | 'preparing' | 'waiting_confirmation' | 'running' | 'completed' | 'failed' | 'rejected';
export type RiskLevel = 'safe' | 'medium' | 'high' | 'unknown';

// ─── Workflow ───

export type StepStatus = 'waiting' | 'running' | 'completed' | 'needs_confirmation' | 'failed';

export interface WorkflowStep {
  stepId: string;
  stepName: string;
  status: StepStatus;
  progress?: number;
  detail?: string;
  timestamp?: number;
}

export interface AgentWorkflowState {
  intent?: string;
  activeSkill?: string;
  activeStructureId?: string;
  activeLiteratureId?: string;
  activeRecipeId?: string;
  completedSteps?: string[];
  missingParameters?: string[];
  pendingConfirmations?: Array<Record<string, unknown>>;
  lastArtifacts?: ArtifactInfo[];
  hpcJobs?: Array<Record<string, unknown>>;
  updatedAt?: number;
}

export interface AgentLoopState {
  sessionId?: string;
  phase: 'plan' | 'act' | 'observe' | 'summarize' | 'pause' | 'done' | 'error' | string;
  iteration: number;
  cycle?: number;
  budget?: Record<string, unknown>;
  pendingAction?: string;
  stopReason?: string;
  detail?: string;
  updatedAt?: number;
}

export interface MemoryWriteInfo {
  memoryId: string;
  memoryType: string;
  title: string;
  status: 'created' | 'updated' | string;
  reversible: boolean;
  timestamp?: number;
}

export interface LiteratureItem {
  literatureId: string;
  projectId: string;
  filename: string;
  title: string;
  path: string;
  textExcerpt: string;
  textPath: string;
  status: string;
  metadata?: Record<string, unknown>;
  createdAt: number;
  updatedAt: number;
}

export interface ComputeRecipe {
  recipeId: string;
  projectId: string;
  literatureId?: string;
  name: string;
  workflowType: string;
  parameters: Record<string, unknown>;
  missingFields: string[];
  citations: Array<Record<string, unknown>>;
  confidence: number;
  status: string;
  createdAt: number;
  updatedAt: number;
}

export interface ProjectMemory {
  memoryId: string;
  projectId: string;
  memoryType: string;
  title: string;
  content: string;
  metadata?: Record<string, unknown>;
  updatedAt: number;
}

export interface ResearchContract {
  objective: string;
  metric: string;
  mode: 'smoke' | 'interactive' | 'real' | string;
  budget?: Record<string, unknown>;
  validationPolicy?: Record<string, unknown>;
}

export interface ResearchRun {
  runId: string;
  projectId: string;
  sessionId?: string;
  structureId?: string;
  title: string;
  objective: string;
  metric: string;
  mode: string;
  budget: Record<string, unknown>;
  validationPolicy: Record<string, unknown>;
  status: string;
  bestNodeId?: string;
  metadata?: Record<string, unknown>;
  createdAt: number;
  updatedAt: number;
}

export interface ResearchIdeaNode {
  nodeId: string;
  runId: string;
  projectId: string;
  parentId?: string;
  title: string;
  mechanism: string;
  hypothesis: string;
  observable: string;
  conflicts: string;
  status: string;
  score: number;
  evidence?: Record<string, unknown>;
  artifactIds: string[];
  memoryIds: string[];
  metadata?: Record<string, unknown>;
  createdAt: number;
  updatedAt: number;
}

export interface ResearchExperiment {
  experimentId: string;
  runId: string;
  nodeId: string;
  projectId: string;
  status: string;
  toolCalls: Array<Record<string, unknown>>;
  metrics: Record<string, unknown>;
  artifactIds: string[];
  insight: string;
  error?: string;
  metadata?: Record<string, unknown>;
  createdAt: number;
  updatedAt: number;
}

export interface ResearchTreeBundle {
  run: ResearchRun;
  nodes: ResearchIdeaNode[];
  experiments: ResearchExperiment[];
  memories: ProjectMemory[];
}

// ─── Artifacts ───

export interface ArtifactInfo {
  content?: string;
  id: string;
  name: string;
  type: string;
  size: number;
  path: string;
  modifiedAt: number;
}

// ─── Confirmations ───

export interface ConfirmationItem {
  callId: string;
  toolName: string;
  description: string;
  riskLevel: 'medium' | 'high' | 'unknown';
  params: Record<string, unknown>;
  timestamp: number;
  timeoutSec?: number;
  resolvedAt?: number;
  decision?: 'approved' | 'rejected';
  sessionId?: string;
  turnId?: string;
}

// ─── Urania Runtime ───

export type UraniaStatus = 'offline' | 'starting' | 'online' | 'error';
export type Locale = 'zh-CN' | 'en-US' | 'ja-JP';

export interface ModelInfo {
  id: string;
  name: string;
  provider: string;
}

export type AutonomyLevel = 'low' | 'medium' | 'high';

export interface UraniaRuntimeState {
  uraniaStatus: UraniaStatus;
  models: ModelInfo[];
  activeModelId?: string;
  autonomyLevel: AutonomyLevel;
  contextWindow: number;
  uptime: number;
  memoryUsage: number;
}

// ─── UI State ───

export type ActiveTab = 'agent' | 'workflow';
export type InspectorTab = 'structure' | 'tools' | 'artifacts' | 'workflow' | 'research' | 'confirmations' | 'subagents';

export interface UIPanelConfig {
  leftWidth: number;
  rightWidth: number;
  activeTab: ActiveTab;
  inspectorTab: InspectorTab;
  showLeftRail: boolean;
  showRightInspector: boolean;
}

// ─── Electron Bridge / Urania Frontend Events ───
// (Single source of truth — vite-env.d.ts re-uses these via global declaration)

export type BackendStatus = 'stopped' | 'starting' | 'running' | 'error';

export interface ElectronOpenDialogOptions {
  title?: string;
  filters?: Array<{ name: string; extensions: string[] }>;
  properties?: ('openFile' | 'openDirectory' | 'multiSelections')[];
}

export interface ElectronSaveDialogOptions {
  title?: string;
  defaultPath?: string;
  filters?: Array<{ name: string; extensions: string[] }>;
}

export interface UraniaRunRequest {
  sessionId: string;
  message: string;
  context: {
    projectId: string;
    structureId?: string;
    autonomyLevel: AutonomyLevel;
    locale?: Locale;
    provider?: string;
    model?: string;
    // Sender options
    thinking?: boolean;
    thinkingIntensity?: 'low' | 'medium' | 'high';
    webSearch?: boolean;
    // Reply settings
    replyStyle?: string;
    creativity?: number;
    activeSkill?: string;
    researchRunId?: string;
    researchMode?: 'smoke' | 'interactive' | 'real';
    useResearchMemory?: boolean;
    memoryFilters?: Record<string, unknown>;
    metric?: string;
    budget?: Record<string, unknown>;
  };
}

export interface ToolCallEvent {
  callId: string;
  toolName: string;
  params: Record<string, unknown>;
  status: 'preparing' | 'waiting_confirmation' | 'running';
  riskLevel: RiskLevel;
  requiresConfirmation: boolean;
}

export interface ToolResultEvent {
  callId: string;
  toolName: string;
  status: 'completed' | 'failed' | 'rejected';
  result?: unknown;
  error?: string;
  artifact?: ArtifactInfo;
  durationMs: number;
}

export interface WorkflowPatchEvent {
  workflowId: string;
  stepId: string;
  stepName: string;
  status: StepStatus;
  progress?: number;
  detail?: string;
}

export interface ConfirmationEvent {
  callId: string;
  toolName: string;
  description: string;
  riskLevel: 'medium' | 'high' | 'unknown';
  params: Record<string, unknown>;
  timeoutSec?: number;
}

export interface LoopPatchEvent {
  sessionId: string;
  phase: AgentLoopState['phase'];
  iteration: number;
  cycle?: number;
  budget?: Record<string, unknown>;
  pendingAction?: string;
  stopReason?: string;
  detail?: string;
}

export interface MemoryWriteEvent {
  memoryId: string;
  memoryType: string;
  title: string;
  status: 'created' | 'updated' | string;
  reversible: boolean;
}

export type UraniaFrontendEvent =
  | { type: 'text-delta'; payload: { text: string; messageId: string } }
  | { type: 'text-done'; payload: { messageId: string } }
  | { type: 'reasoning-delta'; payload: { text: string; messageId: string } }
  | { type: 'reasoning-done'; payload: { messageId: string } }
  | { type: 'tool-call'; payload: ToolCallEvent }
  | { type: 'tool-result'; payload: ToolResultEvent }
  | { type: 'workflow-patch'; payload: WorkflowPatchEvent }
  | { type: 'loop-patch'; payload: LoopPatchEvent }
  | { type: 'memory-write'; payload: MemoryWriteEvent }
  | { type: 'confirmation-required'; payload: ConfirmationEvent }
  | { type: 'session-cancelled'; payload: NonNullable<unknown> }
  | { type: 'session-done'; payload: { sessionId: string; summary: string } }
  | { type: 'subagent-result'; payload: { callId: string; subagentName: string; status: 'completed' | 'failed'; result?: Record<string, unknown>; error?: string; durationMs?: number } }
  | { type: 'error'; payload: { code: string; message: string } };

export interface AgentEventEnvelope {
  eventId?: string;
  sessionId: string;
  turnId: string;
  sequence: number;
  type: string;
  payload: Record<string, unknown>;
  createdAt?: number;
}

export interface UraniaAPI {
  file: {
    openDialog: (options: ElectronOpenDialogOptions) => Promise<string | null>;
    saveDialog: (options: ElectronSaveDialogOptions) => Promise<string | null>;
    readText: (path: string) => Promise<string>;
    writeText: (path: string, content: string) => Promise<void>;
  };
  backend: {
    getStatus: () => Promise<BackendStatus>;
    start: () => Promise<void>;
    stop: () => Promise<void>;
    onStatusChange: (cb: (status: BackendStatus) => void) => () => void;
  };
  urania: {
    syncModels: (providers: Record<string, unknown>, modelsPath?: string) => Promise<void>;
    onEvent: (cb: (event: UraniaFrontendEvent) => void) => () => void;
  };
  events: {
    onEvent: (cb: (event: Record<string, unknown>) => void) => () => void;
  };
  app: {
    getVersion: () => Promise<string>;
    quit: () => Promise<void>;
  };
  viewer: {
    openGenMat: (payload?: {
      structureId?: string;
      projectId?: string;
      fileName?: string;
      sessionId?: string;
      locale?: 'zh-CN' | 'en-US' | 'ja-JP';
      themeMode?: 'light' | 'dark' | 'auto';
      resolvedTheme?: 'light' | 'dark';
    }) => Promise<boolean>;
  };
}

declare global {
  interface Window {
    urania?: UraniaAPI;
    matgen?: UraniaAPI;
  }
}

export {};
