/**
 * API Service — Backend HTTP Client
 *
 * Thin wrapper over fetch() with request caching.
 * All backend communication goes through here.
 * In Electron, requests are proxied by Vite to localhost:8000.
 * In production, hits the same-origin FastAPI server.
 */
import type {
  AgentWorkflowState,
  ComputeRecipe,
  LiteratureItem,
  Project,
  ProjectMemory,
  ResearchExperiment,
  ResearchIdeaNode,
  ResearchRun,
  ResearchTreeBundle,
  Structure,
  ArtifactInfo,
  RiskLevel,
  StepStatus,
  ToolCallInfo,
  ToolCallStatus,
  WorkflowStep,
} from '@/types';

const configuredApiBase = import.meta.env.VITE_MATGEN_API_BASE as string | undefined;

export const API_BASE = configuredApiBase
  ? configuredApiBase.replace(/\/+$/, '')
  : typeof window !== 'undefined' && window.matgen
    ? 'http://127.0.0.1:8000/api'
    : '/api';

export function apiUrl(path: string): string {
  return `${API_BASE}${path.startsWith('/') ? path : `/${path}`}`;
}

const isElectron = () => typeof window !== 'undefined' && Boolean(window.matgen);

const sleep = (ms: number) => new Promise((resolve) => window.setTimeout(resolve, ms));

async function ensureBackendReady(): Promise<void> {
  if (!isElectron() || !window.matgen?.backend) return;
  const status = await window.matgen.backend.getStatus().catch(() => 'error');
  if (status === 'running') return;
  await window.matgen.backend.start().catch(() => {});
  const deadline = Date.now() + 20000;
  while (Date.now() < deadline) {
    const next = await window.matgen.backend.getStatus().catch(() => 'error');
    if (next === 'running') return;
    await sleep(350);
  }
}

export async function apiFetch(path: string, options?: RequestInit): Promise<Response> {
  await ensureBackendReady();
  return fetch(apiUrl(path), options);
}

// ─── Generic fetch with error handling ───

async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  await ensureBackendReady();
  let res: Response;
  try {
    res = await fetch(url, {
      headers: { 'Content-Type': 'application/json', ...options?.headers },
      ...options,
    });
  } catch (error) {
    if (!isElectron()) throw error;
    await sleep(700);
    await ensureBackendReady();
    res = await fetch(url, {
      headers: { 'Content-Type': 'application/json', ...options?.headers },
      ...options,
    });
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `API ${res.status}: ${res.statusText}`);
  }
  return res.json();
}

function normalizeProject(raw: any): Project {
  const now = Date.now();
  return {
    projectId: String(raw.projectId || raw.project_id || raw.id || 'default'),
    name: String(raw.name || 'Untitled Project'),
    createdAt: Number(raw.createdAt || raw.created_at || now),
    updatedAt: Number(raw.updatedAt || raw.updated_at || raw.createdAt || raw.created_at || now),
    metadata: typeof raw.metadata === 'object' && raw.metadata !== null ? raw.metadata : {},
  };
}

function normalizeStructure(raw: any): Structure {
  return {
    structureId: String(raw.structureId || raw.structure_id || ''),
    projectId: String(raw.projectId || raw.project_id || 'default'),
    name: String(raw.name || 'structure'),
    version: Number(raw.version || 1),
    sourceFormat: String(raw.sourceFormat || raw.source_format || raw.metadata?.sourceFormat || 'unknown'),
    sourceText: raw.sourceText || raw.source_text || undefined,
    lattice: raw.lattice || undefined,
    atoms: Array.isArray(raw.atoms) ? raw.atoms : [],
    bonds: Array.isArray(raw.bonds) ? raw.bonds : [],
    metadata: {
      sourceFormat: String(raw.metadata?.sourceFormat || raw.sourceFormat || raw.source_format || 'unknown'),
      sourceFileName: String(raw.metadata?.sourceFileName || raw.name || 'structure'),
      spaceGroup: raw.metadata?.spaceGroup,
      formula: String(raw.metadata?.formula || ''),
      density: Number(raw.metadata?.density || 0),
      volume: Number(raw.metadata?.volume || 0),
      importTime: Number(raw.metadata?.importTime || raw.importedAt || raw.imported_at || 0),
      ...(typeof raw.metadata === 'object' && raw.metadata !== null ? raw.metadata : {}),
    },
  };
}

// ─── Health ───

export async function checkHealth(): Promise<{ status: string }> {
  return api('/health');
}

export async function getAgentStatus(): Promise<{
  runtime: 'real' | 'mock';
  planner: 'urania-rpc' | 'llm' | 'mock';
  status: 'online' | 'offline' | 'error';
  command: string;
  modelsPath: string;
}> {
  return api('/agent/status');
}

// ─── HPC Polling Config ───

export interface HpcPollingConfig {
  running: number;
  submitted: number;
  queued: number;
}

export async function getHpcPollingConfig(): Promise<HpcPollingConfig> {
  return api('/settings/hpc-polling');
}

export async function updateHpcPollingConfig(config: Partial<HpcPollingConfig>): Promise<HpcPollingConfig> {
  return api('/settings/hpc-polling', { method: 'PUT', body: JSON.stringify(config) });
}

// ─── Projects ───

export async function createProject(name: string = 'Untitled Project'): Promise<Project> {
  return normalizeProject(await api('/projects', { method: 'POST', body: JSON.stringify({ name }) }));
}

export async function listProjects(): Promise<Project[]> {
  const rows = await api<any[]>('/projects');
  return rows.map(normalizeProject);
}

export async function getProject(projectId: string): Promise<Project> {
  return normalizeProject(await api(`/projects/${projectId}`));
}

// ─── Structures ───

export async function importStructure(
  content: string,
  filename: string,
  projectId: string = 'default',
): Promise<Structure> {
  return normalizeStructure(await api('/structures/import', {
    method: 'POST',
    body: JSON.stringify({ content, filename, projectId }),
  }));
}

export async function getStructure(structureId: string): Promise<Structure> {
  return normalizeStructure(await api(`/structures/${structureId}`));
}

export async function listProjectStructures(projectId: string): Promise<Structure[]> {
  const rows = await api<any[]>(`/projects/${encodeURIComponent(projectId)}/structures`);
  return rows.map(normalizeStructure).filter((structure) => structure.structureId);
}

export async function deleteStructure(structureId: string): Promise<void> {
  await api(`/structures/${structureId}`, { method: 'DELETE' });
}

export async function deleteSession(sessionId: string): Promise<void> {
  await api(`/sessions/${sessionId}`, { method: 'DELETE' });
}

export async function deleteProject(projectId: string): Promise<void> {
  await api(`/projects/${projectId}`, { method: 'DELETE' });
}

// ─── Tools ───

export interface ToolSchemaItem {
  type: string;
  function: {
    name: string;
    description: string;
    parameters: Record<string, unknown>;
  };
}

export async function getToolSchemas(): Promise<{ tools: ToolSchemaItem[]; count: number }> {
  return api('/tools/schema');
}

// ─── Agent (Urania) ───

/**
 * Start a Urania agent session. Returns a ReadableStream of SSE events
 * that should be fed into the event handler pipeline.
 */
export async function runAgentSession(request: {
  sessionId: string;
  message: string;
  context: Record<string, unknown>;
  signal?: AbortSignal;
}): Promise<Response> {
  return apiFetch('/agent/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    signal: request.signal,
    body: JSON.stringify(request),
  });
}

export async function resumeAgentSession(request: {
  sessionId: string;
  callId?: string;
  context?: Record<string, unknown>;
  signal?: AbortSignal;
}): Promise<Response> {
  return apiFetch('/agent/resume', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    signal: request.signal,
    body: JSON.stringify(request),
  });
}

// ─── Workflows ───

export interface WorkflowEventRecord {
  eventId: string;
  workflowId: string;
  stepId: string;
  stepName: string;
  status: string;
  progress?: number;
  detail?: string;
  createdAt: number;
}

export interface AgentSessionSummary {
  sessionId: string;
  projectId: string | null;
  structureId: string | null;
  model: string;
  autonomyLevel: string;
  createdAt: number;
  updatedAt: number;
  status: string;
  summary: string;
}

export interface AgentSessionMessageRecord {
  messageId: string;
  sessionId: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: number;
}

export async function getWorkflowEvents(projectId: string): Promise<WorkflowEventRecord[]> {
  return api(`/workflows/${projectId}`);
}

export async function getAgentWorkflowState(sessionId: string): Promise<{
  sessionId: string;
  projectId?: string;
  state: AgentWorkflowState;
  updatedAt?: number;
}> {
  const raw = await api<any>(`/agent/workflow/${encodeURIComponent(sessionId)}`);
  return {
    sessionId: String(raw.sessionId || raw.session_id || sessionId),
    projectId: raw.projectId || raw.project_id,
    state: raw.state || {},
    updatedAt: raw.updatedAt || raw.updated_at,
  };
}

function normalizeRecipe(raw: any): ComputeRecipe {
  return {
    recipeId: String(raw.recipeId || raw.recipe_id || ''),
    projectId: String(raw.projectId || raw.project_id || ''),
    literatureId: raw.literatureId || raw.literature_id || undefined,
    name: String(raw.name || 'Recipe'),
    workflowType: String(raw.workflowType || raw.workflow_type || ''),
    parameters: typeof raw.parameters === 'object' && raw.parameters !== null ? raw.parameters : {},
    missingFields: Array.isArray(raw.missingFields || raw.missing_fields) ? (raw.missingFields || raw.missing_fields).map(String) : [],
    citations: Array.isArray(raw.citations) ? raw.citations : [],
    confidence: Number(raw.confidence || 0),
    status: String(raw.status || 'draft'),
    createdAt: Number(raw.createdAt || raw.created_at || 0),
    updatedAt: Number(raw.updatedAt || raw.updated_at || 0),
  };
}

function normalizeLiterature(raw: any): LiteratureItem {
  return {
    literatureId: String(raw.literatureId || raw.literature_id || ''),
    projectId: String(raw.projectId || raw.project_id || ''),
    filename: String(raw.filename || ''),
    title: String(raw.title || raw.filename || 'Literature'),
    path: String(raw.path || ''),
    textExcerpt: String(raw.textExcerpt || raw.text_excerpt || ''),
    textPath: String(raw.textPath || raw.text_path || ''),
    status: String(raw.status || 'imported'),
    metadata: typeof raw.metadata === 'object' && raw.metadata !== null ? raw.metadata : {},
    createdAt: Number(raw.createdAt || raw.created_at || 0),
    updatedAt: Number(raw.updatedAt || raw.updated_at || 0),
  };
}

export async function listProjectRecipes(projectId: string): Promise<ComputeRecipe[]> {
  const rows = await api<any[]>(`/projects/${encodeURIComponent(projectId)}/recipes`);
  return rows.map(normalizeRecipe);
}

export async function listProjectLiterature(projectId: string): Promise<LiteratureItem[]> {
  const rows = await api<any[]>(`/projects/${encodeURIComponent(projectId)}/literature`);
  return rows.map(normalizeLiterature);
}

export async function listProjectMemories(projectId: string): Promise<ProjectMemory[]> {
  const rows = await api<any[]>(`/projects/${encodeURIComponent(projectId)}/memories`);
  return rows.map((row) => ({
    memoryId: String(row.memoryId || row.memory_id || ''),
    projectId: String(row.projectId || row.project_id || projectId),
    memoryType: String(row.memoryType || row.memory_type || 'research'),
    title: String(row.title || ''),
    content: String(row.content || ''),
    metadata: typeof row.metadata === 'object' && row.metadata !== null ? row.metadata : {},
    updatedAt: Number(row.updatedAt || row.updated_at || 0),
  }));
}

export async function listFilteredProjectMemories(
  projectId: string,
  filters: { memoryType?: string; source?: string; status?: string; evidenceKind?: string; limit?: number } = {},
): Promise<ProjectMemory[]> {
  const query = new URLSearchParams();
  if (filters.memoryType) query.set('memoryType', filters.memoryType);
  if (filters.source) query.set('source', filters.source);
  if (filters.status) query.set('status', filters.status);
  if (filters.evidenceKind) query.set('evidenceKind', filters.evidenceKind);
  if (filters.limit) query.set('limit', String(filters.limit));
  const suffix = query.toString() ? `?${query}` : '';
  const rows = await api<any[]>(`/projects/${encodeURIComponent(projectId)}/memories${suffix}`);
  return rows.map((row) => ({
    memoryId: String(row.memoryId || row.memory_id || ''),
    projectId: String(row.projectId || row.project_id || projectId),
    memoryType: String(row.memoryType || row.memory_type || 'research'),
    title: String(row.title || ''),
    content: String(row.content || ''),
    metadata: typeof row.metadata === 'object' && row.metadata !== null ? row.metadata : {},
    updatedAt: Number(row.updatedAt || row.updated_at || 0),
  }));
}

function normalizeResearchRun(raw: any): ResearchRun {
  return {
    runId: String(raw.runId || raw.run_id || ''),
    projectId: String(raw.projectId || raw.project_id || ''),
    sessionId: raw.sessionId || raw.session_id || undefined,
    structureId: raw.structureId || raw.structure_id || undefined,
    title: String(raw.title || 'Research run'),
    objective: String(raw.objective || ''),
    metric: String(raw.metric || ''),
    mode: String(raw.mode || 'smoke'),
    budget: typeof raw.budget === 'object' && raw.budget !== null ? raw.budget : {},
    validationPolicy: typeof raw.validationPolicy === 'object' && raw.validationPolicy !== null ? raw.validationPolicy : {},
    status: String(raw.status || 'active'),
    bestNodeId: raw.bestNodeId || raw.best_node_id || undefined,
    metadata: typeof raw.metadata === 'object' && raw.metadata !== null ? raw.metadata : {},
    createdAt: Number(raw.createdAt || raw.created_at || 0),
    updatedAt: Number(raw.updatedAt || raw.updated_at || 0),
  };
}

function normalizeResearchNode(raw: any): ResearchIdeaNode {
  return {
    nodeId: String(raw.nodeId || raw.node_id || ''),
    runId: String(raw.runId || raw.run_id || ''),
    projectId: String(raw.projectId || raw.project_id || ''),
    parentId: raw.parentId || raw.parent_id || undefined,
    title: String(raw.title || ''),
    mechanism: String(raw.mechanism || ''),
    hypothesis: String(raw.hypothesis || ''),
    observable: String(raw.observable || ''),
    conflicts: String(raw.conflicts || ''),
    status: String(raw.status || 'pending'),
    score: Number(raw.score || 0),
    evidence: typeof raw.evidence === 'object' && raw.evidence !== null ? raw.evidence : {},
    artifactIds: Array.isArray(raw.artifactIds || raw.artifact_ids) ? (raw.artifactIds || raw.artifact_ids).map(String) : [],
    memoryIds: Array.isArray(raw.memoryIds || raw.memory_ids) ? (raw.memoryIds || raw.memory_ids).map(String) : [],
    metadata: typeof raw.metadata === 'object' && raw.metadata !== null ? raw.metadata : {},
    createdAt: Number(raw.createdAt || raw.created_at || 0),
    updatedAt: Number(raw.updatedAt || raw.updated_at || 0),
  };
}

function normalizeResearchExperiment(raw: any): ResearchExperiment {
  return {
    experimentId: String(raw.experimentId || raw.experiment_id || ''),
    runId: String(raw.runId || raw.run_id || ''),
    nodeId: String(raw.nodeId || raw.node_id || ''),
    projectId: String(raw.projectId || raw.project_id || ''),
    status: String(raw.status || 'pending'),
    toolCalls: Array.isArray(raw.toolCalls || raw.tool_calls) ? (raw.toolCalls || raw.tool_calls) : [],
    metrics: typeof raw.metrics === 'object' && raw.metrics !== null ? raw.metrics : {},
    artifactIds: Array.isArray(raw.artifactIds || raw.artifact_ids) ? (raw.artifactIds || raw.artifact_ids).map(String) : [],
    insight: String(raw.insight || ''),
    error: raw.error || undefined,
    metadata: typeof raw.metadata === 'object' && raw.metadata !== null ? raw.metadata : {},
    createdAt: Number(raw.createdAt || raw.created_at || 0),
    updatedAt: Number(raw.updatedAt || raw.updated_at || 0),
  };
}

function normalizeResearchBundle(raw: any): ResearchTreeBundle {
  return {
    run: normalizeResearchRun(raw.run || {}),
    nodes: Array.isArray(raw.nodes) ? raw.nodes.map(normalizeResearchNode) : [],
    experiments: Array.isArray(raw.experiments) ? raw.experiments.map(normalizeResearchExperiment) : [],
    memories: Array.isArray(raw.memories)
      ? raw.memories.map((row: any) => ({
          memoryId: String(row.memoryId || row.memory_id || ''),
          projectId: String(row.projectId || row.project_id || ''),
          memoryType: String(row.memoryType || row.memory_type || 'research'),
          title: String(row.title || ''),
          content: String(row.content || ''),
          metadata: typeof row.metadata === 'object' && row.metadata !== null ? row.metadata : {},
          updatedAt: Number(row.updatedAt || row.updated_at || 0),
        }))
      : [],
  };
}

export async function createResearchRun(request: Record<string, unknown>): Promise<ResearchTreeBundle> {
  const raw = await api<any>('/research/runs', { method: 'POST', body: JSON.stringify(request) });
  return normalizeResearchBundle({
    run: raw.run,
    nodes: raw.rootNode ? [raw.rootNode] : [],
    experiments: [],
    memories: raw.memories || [],
  });
}

export async function getResearchTree(runId: string): Promise<ResearchTreeBundle> {
  return normalizeResearchBundle(await api<any>(`/research/runs/${encodeURIComponent(runId)}/tree`));
}

export async function runResearchCycle(runId: string): Promise<ResearchTreeBundle> {
  const raw = await api<any>(`/research/runs/${encodeURIComponent(runId)}/cycle`, { method: 'POST' });
  return normalizeResearchBundle({
    run: raw.run,
    nodes: raw.createdNodes || [],
    experiments: [],
    memories: raw.memories || [],
  });
}

export async function dispatchResearchNode(runId: string, nodeId: string, request: Record<string, unknown> = {}): Promise<Record<string, unknown>> {
  return api(`/research/runs/${encodeURIComponent(runId)}/ideas/${encodeURIComponent(nodeId)}/dispatch`, {
    method: 'POST',
    body: JSON.stringify(request),
  });
}

export async function generateResearchReport(runId: string): Promise<Record<string, unknown>> {
  return api(`/research/runs/${encodeURIComponent(runId)}/report`, { method: 'POST' });
}

export async function applyProjectRecipe(projectId: string, recipeId: string, context: Record<string, unknown> = {}): Promise<Record<string, unknown>> {
  return api(`/projects/${encodeURIComponent(projectId)}/recipes/${encodeURIComponent(recipeId)}/apply`, {
    method: 'POST',
    body: JSON.stringify(context),
  });
}

export async function getProjectSessions(projectId: string): Promise<AgentSessionSummary[]> {
  const sessions = await api<any[]>(`/sessions/${projectId}`);
  return sessions.map((session) => ({
    sessionId: String(session.session_id || session.sessionId || ''),
    projectId: session.project_id ?? session.projectId ?? null,
    structureId: session.structure_id ?? session.structureId ?? null,
    model: String(session.model || ''),
    autonomyLevel: String(session.autonomy_level || session.autonomyLevel || 'medium'),
    createdAt: Number(session.created_at || session.createdAt || 0),
    updatedAt: Number(session.updated_at || session.updatedAt || 0),
    status: String(session.status || 'active'),
    summary: String(session.summary || ''),
  }));
}

export async function getSessionMessages(sessionId: string): Promise<AgentSessionMessageRecord[]> {
  const messages = await api<any[]>(`/sessions/${sessionId}/messages`);
  return messages.map((message) => ({
    messageId: String(message.message_id || message.messageId || ''),
    sessionId: String(message.session_id || message.sessionId || sessionId),
    role: (message.role || 'assistant') as 'user' | 'assistant' | 'system',
    content: String(message.content || ''),
    timestamp: Number(message.timestamp || 0),
  }));
}

export async function getSessionToolCalls(sessionId: string): Promise<Record<string, ToolCallInfo>> {
  const calls = await api<any[]>(`/sessions/${sessionId}/tool-calls`);
  return Object.fromEntries(calls.map((call) => [
    String(call.callId || ''),
    {
      callId: String(call.callId || ''),
      toolName: String(call.toolName || ''),
      params: call.params || {},
      status: (call.status || 'completed') as ToolCallStatus,
      riskLevel: (call.riskLevel || 'safe') as RiskLevel,
      requiresConfirmation: Boolean(call.requiresConfirmation),
      result: call.result,
      error: call.error || undefined,
      durationMs: Number(call.durationMs || 0),
    },
  ]));
}

export async function getSessionWorkflowSteps(sessionId: string): Promise<WorkflowStep[]> {
  const rows = await api<any[]>(`/sessions/${sessionId}/workflow-events`);
  return rows.map((row) => ({
    stepId: String(row.stepId || ''),
    stepName: String(row.stepName || ''),
    status: (row.status || 'waiting') as StepStatus,
    progress: row.progress == null ? undefined : Number(row.progress),
    detail: row.detail || undefined,
    timestamp: Number(row.createdAt || 0),
  }));
}

export async function getSessionArtifacts(sessionId: string): Promise<ArtifactInfo[]> {
  const rows = await api<any[]>(`/sessions/${sessionId}/artifacts`);
  return rows.map((row) => ({
    id: String(row.id || ''),
    name: String(row.name || ''),
    type: String(row.type || 'unknown'),
    size: Number(row.size || 0),
    path: String(row.path || ''),
    modifiedAt: Number(row.modifiedAt || 0),
  }));
}

// ─── LLM Model Configs ───

export interface ModelConfig {
  id: string;
  name: string;
  /** 'openai' | 'deepseek' | 'openai-compatible' */
  provider: string;
  baseUrl: string;
  apiKey: string;
  modelId: string;
  /** Subset of 'streaming' | 'chat' | 'completion' */
  capabilities: string[];
}

function normalizeModelConfig(raw: any): ModelConfig {
  return {
    id: String(raw.id ?? raw.modelId ?? ''),
    name: String(raw.name ?? ''),
    provider: String(raw.provider ?? 'openai-compatible'),
    baseUrl: String(raw.baseUrl ?? raw.base_url ?? ''),
    apiKey: String(raw.apiKey ?? raw.api_key ?? ''),
    modelId: String(raw.modelId ?? raw.model ?? ''),
    capabilities: Array.isArray(raw.capabilities)
      ? raw.capabilities.map((c: any) => String(c))
      : [],
  };
}

export async function getModelConfigs(): Promise<ModelConfig[]> {
  const data = await api<any>('/agent/models');
  const list: any[] = Array.isArray(data) ? data : (data.models ?? []);
  return list.map(normalizeModelConfig);
}

export async function saveModelConfig(
  config: Partial<ModelConfig> & { name: string },
): Promise<ModelConfig> {
  const path = '/agent/models/add';
  const body = {
    id: config.id || undefined,
    name: config.name,
    provider: config.provider ?? 'openai-compatible',
    baseUrl: config.baseUrl ?? '',
    apiKey: config.apiKey ?? '',
    model: config.modelId ?? config.name,
    maxTokens: 4096,
    temperature: 0.4,
  };
  const raw = await api<any>(path, { method: 'POST', body: JSON.stringify(body) });
  return normalizeModelConfig(raw ?? body);
}

export async function deleteModelConfig(modelId: string): Promise<void> {
  const res = await apiFetch(`/agent/models/${modelId}`, { method: 'DELETE' });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Failed to delete model: ${res.status}`);
  }
}

// ─── SSH / HPC Hosts ───

export type SshHostStatus = 'connected' | 'disconnected' | 'testing';

export interface SshHost {
  hostId: string;
  alias: string;
  host: string;
  port: number;
  user: string;
  authMethod: 'password' | 'key';
  password?: string;
  privateKeyPath?: string;
  bastionHost?: string;
  slurmPartition?: string;
  status: SshHostStatus;
}

function normalizeSshHost(raw: any): SshHost {
  const statusRaw = String(raw.status ?? '').toLowerCase();
  let status: SshHostStatus = 'disconnected';
  if (statusRaw === 'connected' || statusRaw === 'online') status = 'connected';
  else if (statusRaw === 'testing' || statusRaw === 'starting') status = 'testing';
  return {
    hostId: String(raw.hostId ?? raw.host_id ?? raw.id ?? ''),
    alias: String(raw.alias ?? raw.name ?? ''),
    host: String(raw.host ?? raw.hostname ?? ''),
    port: Number(raw.port ?? 22),
    user: String(raw.user ?? raw.username ?? ''),
    authMethod: (raw.authMethod ?? raw.auth_method ?? 'key') === 'password' ? 'password' : 'key',
    password: raw.password ? String(raw.password) : undefined,
    privateKeyPath: raw.privateKeyPath ? String(raw.privateKeyPath) : undefined,
    bastionHost: raw.bastionHost ? String(raw.bastionHost) : (raw.jumpHostId ? String(raw.jumpHostId) : undefined),
    slurmPartition: raw.slurmPartition ? String(raw.slurmPartition) : undefined,
    status,
  };
}

export async function getSshHosts(): Promise<SshHost[]> {
  const data = await api<any>('/ssh/hosts');
  const list: any[] = Array.isArray(data) ? data : (data.hosts ?? []);
  return list.map(normalizeSshHost);
}

export async function saveSshHost(
  host: Partial<SshHost> & { alias: string; host: string },
): Promise<SshHost> {
  const path = host.hostId ? `/ssh/hosts/${host.hostId}` : '/ssh/hosts';
  const method = host.hostId ? 'PUT' : 'POST';
  const body: Record<string, unknown> = {
    name: host.alias,
    hostname: host.host,
    port: host.port ?? 22,
    username: host.user ?? '',
    auth_method: host.authMethod ?? 'key',
    jump_host_id: host.bastionHost ?? '',
    slurm_partition: host.slurmPartition ?? '',
  };
  if (host.authMethod === 'password' && host.password) body.password = host.password;
  if (host.authMethod === 'key' && host.privateKeyPath) body.private_key = host.privateKeyPath;
  const raw = await api<any>(path, { method, body: JSON.stringify(body) });
  return normalizeSshHost(raw ?? { ...body, hostId: host.hostId ?? '' });
}

export async function deleteSshHost(hostId: string): Promise<void> {
  const res = await apiFetch(`/ssh/hosts/${hostId}`, { method: 'DELETE' });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Failed to delete host: ${res.status}`);
  }
}

export interface SshTestResult {
  success: boolean;
  message?: string;
  hostname?: string;
}

export async function testSshHost(hostId: string): Promise<SshTestResult> {
  const raw = await api<any>(`/ssh/hosts/${hostId}/test`, { method: 'POST' });
  return {
    success: Boolean(raw.success ?? raw.ok),
    message: raw.message ? String(raw.message) : undefined,
    hostname: raw.hostname ? String(raw.hostname) : undefined,
  };
}

export async function preconnectSshHosts(scope: 'tongji' | 'all' = 'tongji'): Promise<{
  ok: boolean;
  scope: string;
  results: Array<{
    hostId: string;
    name?: string;
    success: boolean;
    message?: string;
    elapsedMs?: number;
    jumpHostId?: string;
    reusedPool?: boolean;
  }>;
}> {
  return api('/ssh/hosts/preconnect', {
    method: 'POST',
    body: JSON.stringify({ scope }),
  });
}

// ─── HPC Jobs ───

export interface HpcJobRecord {
  jobId: string;
  hostId: string;
  projectId: string;
  sessionId: string;
  remoteDir: string;
  calcType: string;
  status: string;
  submittedAt: number;
  updatedAt: number;
  notes?: string;
  metadata?: Record<string, unknown>;
}

function normalizeHpcJob(raw: any): HpcJobRecord {
  return {
    jobId: String(raw.jobId ?? raw.job_id ?? ''),
    hostId: String(raw.hostId ?? raw.host_id ?? ''),
    projectId: String(raw.projectId ?? raw.project_id ?? ''),
    sessionId: String(raw.sessionId ?? raw.session_id ?? ''),
    remoteDir: String(raw.remoteDir ?? raw.remote_dir ?? ''),
    calcType: String(raw.calcType ?? raw.calc_type ?? ''),
    status: String(raw.status ?? 'unknown'),
    submittedAt: Number(raw.submittedAt ?? raw.submitted_at ?? 0),
    updatedAt: Number(raw.updatedAt ?? raw.updated_at ?? 0),
    notes: raw.notes ? String(raw.notes) : undefined,
    metadata: typeof raw.metadata === 'object' && raw.metadata !== null ? raw.metadata : {},
  };
}

export async function listHpcJobs(projectId?: string, sessionId?: string): Promise<HpcJobRecord[]> {
  const query = new URLSearchParams();
  if (projectId) query.set('projectId', projectId);
  if (sessionId) query.set('sessionId', sessionId);
  const suffix = query.toString() ? `?${query.toString()}` : '';
  const rows = await api<any[]>(`/hpc/jobs${suffix}`);
  return rows.map(normalizeHpcJob);
}

export async function getHpcJobHeartbeat(jobId: string): Promise<{
  job_id: string;
  status: string;
  calc_type: string;
  progress: number;
  convergence_status: string;
  current_step: number;
  total_steps: number;
  elapsed_seconds: number;
  estimated_remaining_seconds: number;
  convergence_metrics: {
    energy_change_ev: number | null;
    force_max_eva: number | null;
    scf_iters: number;
    ionic_steps: number;
    convergence_criterion_met: boolean;
    criterion_description: string;
  };
}> {
  return api<any>(`/hpc/jobs/${encodeURIComponent(jobId)}/heartbeat`);
}

export async function getHpcJob(jobId: string): Promise<HpcJobRecord> {
  return normalizeHpcJob(await api<any>(`/hpc/jobs/${encodeURIComponent(jobId)}`));
}

// ─── Export Structure CIF ───

export interface ExportCifResult {
  cifContent: string;
  filename: string;
}

/** Fetch CIF content for a structure and trigger browser download. */
export async function exportStructureCif(structureId: string): Promise<ExportCifResult> {
  return api<ExportCifResult>(`/structures/${encodeURIComponent(structureId)}/cif`);
}

// ─── Sub-Agent Child Sessions ───

export interface ChildSessionInfo {
  sessionId: string;
  projectId: string | null;
  subagentName: string;
  createdAt: number;
  status: string;
}

export async function getChildSessions(sessionId: string): Promise<ChildSessionInfo[]> {
  return api<any[]>(`/agent/sessions/${encodeURIComponent(sessionId)}/children`);
}
