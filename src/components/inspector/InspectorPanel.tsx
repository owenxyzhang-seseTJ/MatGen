import React from 'react';
import { Button, Divider, Empty, List, Space, Tabs, Tag, Typography, message } from 'antd';
import {
  ApartmentOutlined,
  CheckOutlined,
  CodeOutlined,
  DeleteOutlined,
  FileTextOutlined,
  ReloadOutlined,
  CloudServerOutlined,
  ToolOutlined,
  BranchesOutlined,
} from '@ant-design/icons';
import {
  apiFetch,
  applyProjectRecipe,
  createResearchRun,
  dispatchResearchNode,
  generateResearchReport,
  getAgentWorkflowState,
  getResearchTree,
  listHpcJobs,
  listProjectLiterature,
  listProjectMemories,
  listProjectRecipes,
  runResearchCycle,
  type HpcJobRecord,
} from '@/services/api';
import { useAgentSessionStore } from '@/stores/agentSessionStore';
import { useProjectStore } from '@/stores/projectStore';
import { useUIStore } from '@/stores/uiStore';
import { useT } from '@/i18n';
import { getHpcJobHeartbeat, getChildSessions, getHpcPollingConfig, type ChildSessionInfo } from '@/services/api';
import { applyStructureEditResult } from '@/utils/structureEdit';
import { normalizeProgressPercent } from '@/utils/hpcProgress';
import { subAgentMeta } from '@/types/subagent';
import type { AgentWorkflowState, ArtifactInfo, ComputeRecipe, InspectorTab, LiteratureItem, ProjectMemory, ResearchIdeaNode, ResearchTreeBundle, ToolCallInfo, ToolCallStatus } from '@/types';

const { Text } = Typography;

function statusColor(status?: string): string {
  if (status === 'completed') return 'success';
  if (status === 'failed' || status === 'rejected') return 'error';
  if (status === 'waiting_confirmation') return 'warning';
  if (status === 'running' || status === 'preparing') return 'processing';
  return 'default';
}

function riskColor(risk?: string): string {
  if (risk === 'high') return 'error';
  if (risk === 'medium') return 'warning';
  return 'success';
}

function researchStatusColor(status?: string): string {
  if (status === 'validated' || status === 'completed') return 'success';
  if (status === 'failed' || status === 'pruned') return 'error';
  if (status === 'running') return 'processing';
  if (status === 'pending') return 'warning';
  return 'default';
}

function memoryGroup(memories: ProjectMemory[], predicate: (item: ProjectMemory) => boolean): ProjectMemory[] {
  return memories.filter(predicate).slice(0, 6);
}

function formatBytes(size: number): string {
  if (!Number.isFinite(size) || size <= 0) return '0 B';
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / 1024 / 1024).toFixed(1)} MB`;
}

const PanelEmpty: React.FC<{ text: string }> = ({ text }) => (
  <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={text} style={{ marginTop: 48 }} />
);

const StructurePane: React.FC = () => {
  const t = useT();
  const structure = useProjectStore((s) => s.currentStructure);
  const selected = useProjectStore((s) => s.selectedAtomIndices);
  const clearSelectedAtoms = useProjectStore((s) => s.clearSelectedAtoms);

  if (!structure) return <PanelEmpty text={t('left.noStructure')} />;
  const first = structure.atoms.find((atom) => selected.includes(atom.index));

  return (
    <Space direction="vertical" size={10} style={{ width: '100%' }}>
      <div>
        <Text strong>{structure.name}</Text>
        <br />
        <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>
          {structure.metadata?.formula || '-'} · {structure.sourceFormat?.toUpperCase()} · v{structure.version}
        </Text>
      </div>
      <div className="matgen-inspector-kv">
        <span>{t('viewer.atoms')}</span><b>{structure.atoms.length}</b>
        <span>{t('viewer.selected')}</span><b>{selected.length}</b>
        <span>{t('left.spaceGroup')}</span><b>{structure.metadata?.spaceGroup || '-'}</b>
      </div>
      {structure.lattice && (
        <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>
          a {structure.lattice.a.toFixed(3)} · b {structure.lattice.b.toFixed(3)} · c {structure.lattice.c.toFixed(3)}
        </Text>
      )}
      <div>
        <Text strong>{t('viewer.selectedAtoms')}</Text>
        <div style={{ marginTop: 6 }}>
          {!first ? (
            <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-sm)' }}>{t('viewer.noSelectedAtoms')}</Text>
          ) : (
            <Space direction="vertical" size={2}>
              <Text>#{first.index} <Tag>{first.element}</Tag> {first.label || ''}</Text>
              <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>
                frac {first.fractional.map((v) => v.toFixed(4)).join(', ')}
              </Text>
              <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>
                cart {first.cartesian.map((v) => v.toFixed(4)).join(', ')}
              </Text>
            </Space>
          )}
        </div>
      </div>
      <Button size="small" onClick={clearSelectedAtoms} disabled={selected.length === 0}>
        {t('viewer.clearSelection')}
      </Button>
    </Space>
  );
};

const ToolsPane: React.FC = () => {
  const t = useT();
  const calls = Object.values(useAgentSessionStore((s) => s.toolCalls)).reverse();
  if (calls.length === 0) return <PanelEmpty text={t('inspector.noTools')} />;
  return (
    <List
      size="small"
      dataSource={calls}
      renderItem={(call: ToolCallInfo) => (
        <List.Item className="matgen-inspector-list-item">
          <Space direction="vertical" size={4} style={{ width: '100%' }}>
            <Space size={6} wrap>
              <Text strong>{call.toolName}</Text>
              <Tag color={statusColor(call.status)}>{call.status}</Tag>
              <Tag color={riskColor(call.riskLevel)}>{call.riskLevel}</Tag>
            </Space>
            {call.error && <Text type="danger" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{call.error}</Text>}
            <Text type="secondary" ellipsis style={{ fontSize: 'var(--matgen-font-size-xs)' }}>
              {JSON.stringify(call.result ?? call.params)}
            </Text>
          </Space>
        </List.Item>
      )}
    />
  );
};

const ArtifactsPane: React.FC = () => {
  const t = useT();
  const artifacts = [...useAgentSessionStore((s) => s.artifacts)].reverse();
  const sessionId = useAgentSessionStore((s) => s.sessionId);
  const loopState = useAgentSessionStore((s) => s.loopState);
  const memoryWrites = useAgentSessionStore((s) => s.memoryWrites);
  const projectId = useProjectStore((s) => s.currentProject?.projectId);
  const [jobs, setJobs] = React.useState<HpcJobRecord[]>([]);
  const [loadingJobs, setLoadingJobs] = React.useState(false);

  const refreshJobs = React.useCallback(async () => {
    if (!projectId && !sessionId) {
      setJobs([]);
      return;
    }
    setLoadingJobs(true);
    try {
      setJobs(await listHpcJobs(projectId, sessionId ?? undefined));
    } catch (error) {
      message.error(error instanceof Error ? error.message : String(error));
    } finally {
      setLoadingJobs(false);
    }
  }, [projectId, sessionId]);

  React.useEffect(() => {
    void refreshJobs();
  }, [refreshJobs, artifacts.length]);

  if (artifacts.length === 0 && jobs.length === 0) return <PanelEmpty text={t('inspector.noArtifacts')} />;
  return (
    <Space direction="vertical" size={12} style={{ width: '100%' }}>
      {artifacts.length > 0 && (
        <List
          size="small"
          dataSource={artifacts}
          renderItem={(artifact: ArtifactInfo) => (
            <List.Item className="matgen-inspector-list-item">
              <List.Item.Meta
                avatar={<FileTextOutlined style={{ color: 'var(--matgen-color-primary)' }} />}
                title={<Text className="matgen-truncate">{artifact.name}</Text>}
                description={<Text type="secondary">{artifact.type} · {formatBytes(artifact.size)}</Text>}
              />
            </List.Item>
          )}
        />
      )}
      <div className="matgen-hpc-jobs">
        <Space style={{ width: '100%', justifyContent: 'space-between' }}>
          <Text strong>{t('hpc.jobs')}</Text>
          <Button size="small" type="text" icon={<ReloadOutlined />} loading={loadingJobs} onClick={() => void refreshJobs()}>
            {t('hpc.refresh')}
          </Button>
        </Space>
        {jobs.length === 0 ? (
          <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{t('hpc.noJobs')}</Text>
        ) : (
          <List
            size="small"
            dataSource={jobs}
            renderItem={(job) => (
              <List.Item className="matgen-inspector-list-item">
                <List.Item.Meta
                  avatar={<CloudServerOutlined style={{ color: 'var(--matgen-color-primary)' }} />}
                  title={(
                    <Space size={6} wrap>
                      <Text className="matgen-truncate">{job.calcType || 'hpc_job'}</Text>
                      <Tag color={statusColor(job.status)}>{job.status}</Tag>
                    </Space>
                  )}
                  description={(
                    <Space direction="vertical" size={2} style={{ width: '100%' }}>
                      <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>#{job.jobId} · {job.hostId}</Text>
                      <Text type="secondary" ellipsis style={{ fontSize: 'var(--matgen-font-size-xs)' }}>
                        {t('hpc.remoteDir')}: {job.remoteDir || '-'}
                      </Text>
                    </Space>
                  )}
                />
              </List.Item>
            )}
          />
        )}
      </div>
    </Space>
  );
};
const WorkflowPane: React.FC = () => {
  const t = useT();
  const sessionId = useAgentSessionStore((s) => s.sessionId);
  const projectId = useProjectStore((s) => s.currentProject?.projectId);
  const structureId = useProjectStore((s) => s.currentStructure?.structureId);
  const [workflow, setWorkflow] = React.useState<AgentWorkflowState | null>(null);
  const [recipes, setRecipes] = React.useState<ComputeRecipe[]>([]);
  const [literature, setLiterature] = React.useState<LiteratureItem[]>([]);
  const [memories, setMemories] = React.useState<ProjectMemory[]>([]);
  const [loading, setLoading] = React.useState(false);

  const refresh = React.useCallback(async () => {
    setLoading(true);
    try {
      const [workflowResp, recipeRows, literatureRows, memoryRows] = await Promise.all([
        sessionId ? getAgentWorkflowState(sessionId).catch(() => null) : Promise.resolve(null),
        projectId ? listProjectRecipes(projectId).catch(() => []) : Promise.resolve([]),
        projectId ? listProjectLiterature(projectId).catch(() => []) : Promise.resolve([]),
        projectId ? listProjectMemories(projectId).catch(() => []) : Promise.resolve([]),
      ]);
      setWorkflow(workflowResp?.state ?? null);
      setRecipes(recipeRows);
      setLiterature(literatureRows);
      setMemories(memoryRows);
    } catch (error) {
      message.error(error instanceof Error ? error.message : String(error));
    } finally {
      setLoading(false);
    }
  }, [projectId, sessionId]);

  React.useEffect(() => {
    void refresh();
  }, [refresh]);

  const applyRecipe = async (recipe: ComputeRecipe) => {
    if (!projectId) return;
    try {
      const draft = await applyProjectRecipe(projectId, recipe.recipeId, { structureId });
      message.success(t('workflow.draftCreated', { name: String(draft.toolName || recipe.workflowType || '') }));
    } catch (error) {
      message.error(error instanceof Error ? error.message : String(error));
    }
  };

  if (!loopState && !workflow && recipes.length === 0 && literature.length === 0 && memories.length === 0 && memoryWrites.length === 0) {
    return (
      <Space direction="vertical" style={{ width: '100%' }}>
        <Button size="small" type="text" icon={<ReloadOutlined />} loading={loading} onClick={() => void refresh()}>
          {t('hpc.refresh')}
        </Button>
        <PanelEmpty text={t('workflow.noState')} />
      </Space>
    );
  }

  return (
    <Space direction="vertical" size={12} style={{ width: '100%' }}>
      <Space style={{ width: '100%', justifyContent: 'space-between' }}>
        <Text strong>{t('workflow.title')}</Text>
        <Button size="small" type="text" icon={<ReloadOutlined />} loading={loading} onClick={() => void refresh()}>
          {t('hpc.refresh')}
        </Button>
      </Space>
      {loopState && (
        <div className="matgen-inspector-kv">
          <span>Loop</span><b>{loopState.phase}</b>
          <span>Iteration</span><b>{loopState.iteration}</b>
          <span>Action</span><b>{loopState.pendingAction || '-'}</b>
          <span>Stop</span><b>{loopState.stopReason || '-'}</b>
        </div>
      )}
      {workflow && (
        <div className="matgen-inspector-kv">
          <span>{t('workflow.skill')}</span><b>{workflow.activeSkill || '-'}</b>
          <span>{t('workflow.intent')}</span><b>{workflow.intent || '-'}</b>
          <span>{t('workflow.missing')}</span><b>{workflow.missingParameters?.length || 0}</b>
          <span>{t('workflow.done')}</span><b>{workflow.completedSteps?.length || 0}</b>
        </div>
      )}
      {workflow?.missingParameters?.length ? (
        <Space size={4} wrap>
          {workflow.missingParameters.map((field) => <Tag key={field} color="warning">{field}</Tag>)}
        </Space>
      ) : null}
      <div>
        <Text strong>{t('workflow.recipes')}</Text>
        {recipes.length === 0 ? (
          <div><Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{t('workflow.noRecipes')}</Text></div>
        ) : (
          <List
            size="small"
            dataSource={recipes}
            renderItem={(recipe) => (
              <List.Item className="matgen-inspector-list-item">
                <Space direction="vertical" size={4} style={{ width: '100%' }}>
                  <Space size={6} wrap>
                    <Text strong className="matgen-truncate">{recipe.name}</Text>
                    <Tag>{recipe.workflowType}</Tag>
                    <Tag color={recipe.status === 'needs_review' ? 'warning' : 'success'}>{recipe.status}</Tag>
                  </Space>
                  <Text type="secondary" ellipsis style={{ fontSize: 'var(--matgen-font-size-xs)' }}>
                    {recipe.missingFields.length ? `${t('workflow.missing')}: ${recipe.missingFields.join(', ')}` : t('workflow.readyToDraft')}
                  </Text>
                  <Button size="small" onClick={() => void applyRecipe(recipe)}>{t('workflow.applyDraft')}</Button>
                </Space>
              </List.Item>
            )}
          />
        )}
      </div>
      <div>
        <Text strong>{t('workflow.literature')}</Text>
        {literature.length === 0 ? (
          <div><Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{t('workflow.noPdfs')}</Text></div>
        ) : (
          <List
            size="small"
            dataSource={literature}
            renderItem={(item) => (
              <List.Item className="matgen-inspector-list-item">
                <List.Item.Meta
                  avatar={<FileTextOutlined style={{ color: 'var(--matgen-color-primary)' }} />}
                  title={<Text className="matgen-truncate">{item.title || item.filename}</Text>}
                  description={<Text type="secondary">{item.status} · {item.filename}</Text>}
                />
              </List.Item>
            )}
          />
        )}
      </div>
      <div>
        <Text strong>{t('workflow.memory')}</Text>
        {memoryWrites.length > 0 && (
          <Space size={4} wrap style={{ display: 'flex', marginTop: 6, marginBottom: 6 }}>
            {memoryWrites.slice(0, 4).map((item) => (
              <Tag key={item.memoryId} color={item.status === 'updated' ? 'processing' : 'success'}>
                {item.memoryType}: {item.title}
              </Tag>
            ))}
          </Space>
        )}
        {memories.length === 0 ? (
          <div><Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{t('workflow.noMemory')}</Text></div>
        ) : (
          <Space direction="vertical" size={8} style={{ width: '100%' }}>
            <MemoryMiniList title={t('memory.savedNotes')} items={memoryGroup(memories, (m) => (m.metadata || {}).tier === 'explicit')} />
            <MemoryMiniList title={t('memory.bestPractices')} items={memoryGroup(memories, (m) => m.memoryType === 'research_best_practice')} />
            <MemoryMiniList title={t('memory.failedAttempts')} items={memoryGroup(memories, (m) => (m.metadata || {}).evidenceKind === 'negative')} />
            <MemoryMiniList title={t('memory.researchInsights')} items={memoryGroup(memories, (m) => String((m.metadata || {}).source || '').startsWith('research') && (m.metadata || {}).evidenceKind !== 'negative' && m.memoryType !== 'research_best_practice')} />
          </Space>
        )}
      </div>
    </Space>
  );
};

const MemoryMiniList: React.FC<{ title: string; items: ProjectMemory[] }> = ({ title, items }) => {
  const t = useT();
  if (items.length === 0) return null;
  return (
    <div>
      <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{title}</Text>
      <List
        size="small"
        dataSource={items}
        renderItem={(item) => {
          const meta = item.metadata || {};
          const retention = Number(meta.retentionScore || 0);
          const confidence = Number(meta.confidence || 0);
          return (
            <List.Item className="matgen-inspector-list-item">
              <Space direction="vertical" size={4} style={{ width: '100%' }}>
                <Space size={6} wrap>
                  <Text strong className="matgen-truncate">{item.title || item.memoryType}</Text>
                  <Tag>{item.memoryType}</Tag>
                  <Tag color={retention > 0.65 ? 'success' : retention > 0.35 ? 'warning' : 'default'}>{Math.round(retention * 100)}%</Tag>
                </Space>
                <Text type="secondary" ellipsis style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{item.content}</Text>
                <Text type="secondary" style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{t('workflow.confidence')}: {Math.round(confidence * 100)}%</Text>
              </Space>
            </List.Item>
          );
        }}
      />
    </div>
  );
};

const ResearchPane: React.FC = () => {
  const t = useT();
  const projectId = useProjectStore((s) => s.currentProject?.projectId) || 'default';
  const structureId = useProjectStore((s) => s.currentStructure?.structureId);
  const sessionId = useAgentSessionStore((s) => s.sessionId);
  const [bundle, setBundle] = React.useState<ResearchTreeBundle | null>(null);
  const [selectedNodeId, setSelectedNodeId] = React.useState<string>('');
  const [loading, setLoading] = React.useState(false);

  const selectedNode = React.useMemo(
    () => (bundle?.nodes || []).find((node) => node.nodeId === selectedNodeId) || bundle?.nodes?.[0],
    [bundle, selectedNodeId],
  );
  const linkedMemories = React.useMemo(() => {
    const ids = new Set(selectedNode?.memoryIds || []);
    return (bundle?.memories || []).filter((memory) => ids.has(memory.memoryId));
  }, [bundle, selectedNode]);

  const refresh = React.useCallback(async () => {
    if (!bundle?.run.runId) return;
    setLoading(true);
    try {
      const next = await getResearchTree(bundle.run.runId);
      setBundle(next);
      if (!selectedNodeId && next.nodes.length) setSelectedNodeId(next.nodes[0].nodeId);
    } catch (error) {
      message.error(error instanceof Error ? error.message : String(error));
    } finally {
      setLoading(false);
    }
  }, [bundle?.run.runId, selectedNodeId]);

  const createRun = async () => {
    setLoading(true);
    try {
      const next = await createResearchRun({
        projectId,
        sessionId,
        structureId,
        objective: t('research.defaultObjective'),
        metric: t('research.defaultMetric'),
        researchMode: 'smoke',
      });
      setBundle(next);
      setSelectedNodeId(next.nodes[0]?.nodeId || '');
      message.success(t('research.created'));
    } catch (error) {
      message.error(error instanceof Error ? error.message : String(error));
    } finally {
      setLoading(false);
    }
  };

  const runCycle = async () => {
    if (!bundle?.run.runId) return;
    setLoading(true);
    try {
      await runResearchCycle(bundle.run.runId);
      const next = await getResearchTree(bundle.run.runId);
      setBundle(next);
      setSelectedNodeId(next.nodes.find((node) => node.status === 'pending')?.nodeId || next.nodes[0]?.nodeId || '');
      message.success(t('research.cycleDone'));
    } catch (error) {
      message.error(error instanceof Error ? error.message : String(error));
    } finally {
      setLoading(false);
    }
  };

  const dispatchSelected = async () => {
    if (!bundle?.run.runId || !selectedNode?.nodeId) return;
    setLoading(true);
    try {
      await dispatchResearchNode(bundle.run.runId, selectedNode.nodeId, {
        status: 'running',
        insight: 'Validation dispatched from inspector; awaiting tool evidence before scoring.',
      });
      const next = await getResearchTree(bundle.run.runId);
      setBundle(next);
      message.success(t('research.dispatchDone'));
    } catch (error) {
      message.error(error instanceof Error ? error.message : String(error));
    } finally {
      setLoading(false);
    }
  };

  const report = async () => {
    if (!bundle?.run.runId) return;
    setLoading(true);
    try {
      await generateResearchReport(bundle.run.runId);
      const next = await getResearchTree(bundle.run.runId);
      setBundle(next);
      message.success(t('research.reportDone'));
    } catch (error) {
      message.error(error instanceof Error ? error.message : String(error));
    } finally {
      setLoading(false);
    }
  };

  if (!bundle) {
    return (
      <Space direction="vertical" size={12} style={{ width: '100%' }}>
        <PanelEmpty text={t('research.noRun')} />
        <Button type="primary" size="small" loading={loading} onClick={() => void createRun()}>{t('research.createRun')}</Button>
      </Space>
    );
  }

  return (
    <Space direction="vertical" size={12} style={{ width: '100%' }}>
      <Space style={{ width: '100%', justifyContent: 'space-between' }}>
        <Text strong>{bundle.run.title}</Text>
        <Button size="small" type="text" icon={<ReloadOutlined />} loading={loading} onClick={() => void refresh()}>{t('hpc.refresh')}</Button>
      </Space>
      <div className="matgen-inspector-kv">
        <span>{t('research.metric')}</span><b>{bundle.run.metric || '-'}</b>
        <span>{t('research.mode')}</span><b>{bundle.run.mode}</b>
        <span>{t('research.nodes')}</span><b>{bundle.nodes.length}</b>
        <span>{t('research.best')}</span><b>{bundle.run.bestNodeId || '-'}</b>
      </div>
      <Space wrap>
        <Button size="small" onClick={() => void runCycle()} loading={loading}>{t('research.runCycle')}</Button>
        <Button size="small" onClick={() => void dispatchSelected()} loading={loading} disabled={!selectedNode}>{t('research.dispatch')}</Button>
        <Button size="small" onClick={() => void report()} loading={loading}>{t('research.report')}</Button>
      </Space>
      <div>
        <Text strong>{t('research.ideaTree')}</Text>
        <List
          size="small"
          dataSource={bundle.nodes}
          renderItem={(node: ResearchIdeaNode) => (
            <List.Item
              className={`matgen-inspector-list-item ${selectedNode?.nodeId === node.nodeId ? 'active' : ''}`}
              onClick={() => setSelectedNodeId(node.nodeId)}
              style={{ cursor: 'pointer' }}
            >
              <Space direction="vertical" size={3} style={{ width: '100%' }}>
                <Space size={6} wrap>
                  <Text strong className="matgen-truncate">{node.title || node.nodeId}</Text>
                  <Tag color={researchStatusColor(node.status)}>{node.status}</Tag>
                  <Tag>{Math.round((node.score || 0) * 100)}%</Tag>
                </Space>
                <Text type="secondary" ellipsis style={{ fontSize: 'var(--matgen-font-size-xs)' }}>{node.hypothesis}</Text>
              </Space>
            </List.Item>
          )}
        />
      </div>
      {selectedNode && (
        <div>
          <Text strong>{t('research.nodeDetail')}</Text>
          <div className="matgen-inspector-kv" style={{ marginTop: 8 }}>
            <span>{t('research.mechanism')}</span><b>{selectedNode.mechanism || '-'}</b>
            <span>{t('research.hypothesis')}</span><b>{selectedNode.hypothesis || '-'}</b>
            <span>{t('research.observable')}</span><b>{selectedNode.observable || '-'}</b>
            <span>{t('research.conflicts')}</span><b>{selectedNode.conflicts || '-'}</b>
          </div>
          <Text type="secondary" style={{ display: 'block', marginTop: 8, fontSize: 'var(--matgen-font-size-xs)' }}>
            {t('research.linkedMemory')}: {linkedMemories.length || 0}
          </Text>
          <MemoryMiniList title={t('research.linkedMemory')} items={linkedMemories} />
        </div>
      )}
    </Space>
  );
};

const SubAgentsPane: React.FC = () => {
  const t = useT();
  const sessionId = useAgentSessionStore((s) => s.sessionId);
  const subAgents = useAgentSessionStore((s) => s.subAgents);
  const [children, setChildren] = React.useState<ChildSessionInfo[]>([]);
  const [loading, setLoading] = React.useState(false);

  const refresh = React.useCallback(async () => {
    if (!sessionId) return;
    setLoading(true);
    try {
      const rows = await getChildSessions(sessionId);
      setChildren(rows);
    } catch {
      setChildren([]);
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  React.useEffect(() => {
    void refresh();
  }, [refresh]);

  const activeSubAgents = Object.values(subAgents);

  if (!sessionId) {
    return <PanelEmpty text="No active session" />;
  }

  return (
    <div style={{ height: '100%', overflowY: 'auto', padding: 12 }}>
      <Space style={{ marginBottom: 12 }}>
        <Text strong>Sub-Agents ({activeSubAgents.length})</Text>
        <Button size="small" icon={<ReloadOutlined />} onClick={refresh} loading={loading}>
          Refresh
        </Button>
      </Space>

      {activeSubAgents.length === 0 && children.length === 0 ? (
        <PanelEmpty text="No sub-agents dispatched yet" />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          {activeSubAgents.map((sa) => {
            const meta = subAgentMeta(sa.name);
            return (
              <div key={sa.callId} style={{
                borderRadius: 6,
                border: '1px solid var(--matgen-color-border-secondary)',
                borderLeft: `3px solid ${meta.color}`,
                background: '#fff',
                padding: '6px 10px',
                boxShadow: '0 1px 2px rgba(0,0,0,0.03)',
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 2 }}>
                  <span style={{ fontSize: 16, lineHeight: 1 }}>{meta.emoji}</span>
                  <Text strong style={{ fontSize: 12, flex: 1 }}>{meta.label}</Text>
                  <Tag color={sa.status === 'completed' ? 'success' : sa.status === 'failed' ? 'error' : sa.status === 'running' ? 'processing' : 'default'} style={{ fontSize: 10, marginInlineEnd: 0, lineHeight: '18px', padding: '0 6px' }}>
                    {sa.status}
                  </Tag>
                  {sa.durationMs ? (
                    <Text type="secondary" style={{ fontSize: 10 }}>{(sa.durationMs / 1000).toFixed(2)}s</Text>
                  ) : null}
                </div>
                {sa.summary && (
                  <Text type="secondary" style={{ fontSize: 11, display: 'block', lineHeight: 1.4 }} ellipsis={{ tooltip: sa.summary }}>
                    {sa.summary.slice(0, 150)}
                  </Text>
                )}
              </div>
            );
          })}
        </div>
      )}

      {children.length > 0 && (
        <>
          <Divider style={{ margin: '16px 0 8px' }} />
          <Text type="secondary" style={{ fontSize: 11, fontWeight: 600 }}>
            Child Sessions ({children.length})
          </Text>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4, marginTop: 6 }}>
            {children.map((child) => (
              <div key={child.sessionId} style={{
                padding: '4px 8px',
                borderRadius: 4,
                background: 'var(--matgen-color-bg-muted)',
                fontSize: 11,
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              }}>
                <Text style={{ fontSize: 11, color: 'var(--matgen-color-text-secondary)' }}>
                  {child.subagentName}
                </Text>
                <Text type="secondary" style={{ fontSize: 10 }}>
                  {new Date(child.createdAt).toLocaleTimeString()} · {child.status}
                </Text>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};

const InspectorPanel: React.FC = () => {
  const t = useT();
  const inspectorTab = useUIStore((s) => s.inspectorTab);
  const setInspectorTab = useUIStore((s) => s.setInspectorTab);
  const toolCount = Object.keys(useAgentSessionStore((s) => s.toolCalls)).length;
  const artifactCount = useAgentSessionStore((s) => s.artifacts.length);

  return (
    <div className="matgen-panel matgen-inspector-panel">
      <Tabs
        activeKey={inspectorTab}
        onChange={(key) => setInspectorTab(key as InspectorTab)}
        size="small"
        items={[
          { key: 'structure', label: <span><ApartmentOutlined /> {t('inspector.structure')}</span>, children: <StructurePane /> },
          { key: 'tools', label: <span><ToolOutlined /> {t('inspector.tools')}{toolCount ? ` ${toolCount}` : ''}</span>, children: <ToolsPane /> },
          { key: 'artifacts', label: <span><CodeOutlined /> {t('inspector.artifacts')}{artifactCount ? ` ${artifactCount}` : ''}</span>, children: <ArtifactsPane /> },
          { key: 'workflow', label: <span><BranchesOutlined /> {t('workflow.title')}</span>, children: <WorkflowPane /> },
          { key: 'research', label: <span><BranchesOutlined /> {t('research.title')}</span>, children: <ResearchPane /> },
          { key: 'subagents', label: <span><ApartmentOutlined /> {t('inspector.subagents')}</span>, children: <SubAgentsPane /> },

        ]}
      />
      <style>{`
        .matgen-inspector-panel {
          border-right: none;
          height: 100%;
          overflow: hidden;
        }
        .matgen-inspector-panel .ant-tabs {
          height: 100%;
          display: flex;
          flex-direction: column;
        }
        .matgen-inspector-panel .ant-tabs-nav {
          margin: 0;
          padding: 0 8px;
          border-bottom: 1px solid var(--matgen-color-border-secondary);
          flex-shrink: 0;
        }
        /* Tab content area: fill remaining space and scroll internally */
        .matgen-inspector-panel .ant-tabs-content-holder {
          flex: 1;
          min-height: 0;
          overflow: hidden;
          padding: 0;
        }
        .matgen-inspector-panel .ant-tabs-content {
          height: 100%;
        }
        .matgen-inspector-panel .ant-tabs-tabpane {
          height: 100%;
          overflow-y: auto;
          overflow-x: hidden;
          padding: 12px;
        }
        .matgen-inspector-list-item {
          padding-inline: 0 !important;
        }
        .matgen-inspector-kv {
          display: grid;
          grid-template-columns: 1fr auto;
          gap: 4px 10px;
          font-size: var(--matgen-font-size-xs);
          color: var(--matgen-color-text-secondary);
        }
        .matgen-inspector-kv b {
          color: var(--matgen-color-text-base);
          font-weight: 600;
        }
      `}</style>
    </div>
  );
};


/** HPC job heartbeat block with convergence-aware progress (sigmoid, not linear).

The progress bar follows the convergence curve: slow warmup → rapid
convergence → asymptotic tail, mirroring real SCF/ionic/MD behaviour.
Convergence metrics (energy change, force max, criterion status) are
displayed inline. */
const HpcJobHeartbeatBlock: React.FC<{ job: import('@/services/api').HpcJobRecord }> = ({ job }) => {
  const t = useT();
  const [hb, setHb] = React.useState<{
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
  } | null>(null);

  React.useEffect(() => {
    if (job.status !== 'running' && job.status !== 'submitted' && job.status !== 'queued') return;

    let cancelled = false;

    const poll = async () => {
      try {
        const data = await getHpcJobHeartbeat(job.jobId);
        if (!cancelled) setHb(data);
      } catch {}
    };

    // Fetch polling config first, then start interval with correct timing
    (async () => {
      let cfg = { running: 15, submitted: 30, queued: 60 };
      try { cfg = await getHpcPollingConfig(); } catch {}

      if (cancelled) return;
      await poll();  // immediate first poll

      if (cancelled) return;
      let interval = cfg.running * 1000;
      if (job.status === 'queued')     interval = cfg.queued * 1000;
      else if (job.status === 'submitted') interval = cfg.submitted * 1000;

      const id = setInterval(poll, interval);
      return () => { clearInterval(id); cancelled = true; };
    })();

    return () => { cancelled = true; };
  }, [job.jobId, job.status]);

  const metadata = (job.metadata || {}) as Record<string, unknown>;
  const progress = hb?.progress ?? metadata.progress ?? 0;
  const convStatus = hb?.conv_status || hb?.convergence_status || '';
  const step = hb?.current_step ?? 0;
  const total = hb?.total_steps ?? 100;
  const elapsed = hb?.elapsed_seconds ?? 0;
  const remaining = hb?.estimated_remaining_seconds ?? 0;
  const metrics = hb?.convergence_metrics;

  const pct = normalizeProgressPercent(progress, job.status);
  const etaMinutes = remaining > 0 ? Math.max(1, Math.round(remaining / 60)) : 0;

  const statusLabels: Record<string, string> = {
    starting: 'Starting...',
    queued: 'In queue',
    scf_starting: 'SCF initializing',
    scf_converging: 'SCF converging',
    ionic_relaxing: 'Ionic relaxing',
    ionic_refining: 'Ionic refining',
    nearing_criterion: 'Nearing criterion',
    equilibrating: 'Equilibrating',
    sampling: 'Sampling',
    statistics_converging: 'Statistics converging',
    wrapping_up: 'Wrapping up',
    initializing: 'Initializing',
    running_md: 'Running MD',
    production_run: 'Production',
    writing_trajectory: 'Writing trajectory',
    geo_opt_step: 'GeoOpt step',
    processing: 'Processing',
    completing: 'Completing',
    completed: 'Completed',
    failed: 'Failed',
  };

  // Progress bar colour: gradient by convergence phase
  const progressColor = (
    metrics?.convergence_criterion_met ? '#22c55e' :
    pct >= 100 ? '#22c55e' :
    pct > 60 ? '#1677ff' :
    pct > 25 ? '#faad14' :
    '#8c8c8c'
  );

  // Sigmoid shape indicator: the progress bar has subtle non-uniform color
  // to hint at the convergence curve shape
  const sigmoidGradient = pct > 0 && pct < 98
    ? `linear-gradient(90deg, ${progressColor} 0%, ${progressColor} ${pct}%, transparent ${pct}%)`
    : progressColor;

  return (
    <List.Item className="matgen-inspector-list-item">
      <Space direction="vertical" size={6} style={{ width: '100%' }}>
        {/* Header row */}
        <Space size={6} wrap>
          <CloudServerOutlined style={{ color: 'var(--matgen-color-primary)' }} />
          <Text className="matgen-truncate">{job.calcType || 'hpc_job'}</Text>
          <Tag color={statusColor(job.status)}>{job.status}</Tag>
          <Text type="secondary" style={{ fontSize: 11 }}>#{job.jobId}</Text>
        </Space>

        {/* Phase + time + ETA */}
        <Space size={8} wrap style={{ fontSize: 12, color: 'var(--matgen-color-text-secondary)' }}>
          <span>{statusLabels[convStatus] || convStatus}</span>
          {elapsed > 0 && (
            <span>
              ⏱ {Math.floor(elapsed / 3600) > 0 && `${Math.floor(elapsed / 3600)}h `}
              {Math.floor(elapsed / 60) % 60}m
            </span>
          )}
          {etaMinutes > 0 && !metrics?.convergence_criterion_met && (
            <span style={{ color: 'var(--matgen-color-text-tertiary)' }}>
              ~{etaMinutes > 60 ? `${Math.round(etaMinutes / 60)}h` : `${etaMinutes}m`} remaining
            </span>
          )}
        </Space>

        {/* Sigmoid progress bar */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{
            flex: 1, height: 10, borderRadius: 5,
            background: 'var(--matgen-color-bg-muted)',
            overflow: 'hidden', position: 'relative',
          }}>
            <div style={{
              width: `${pct}%`, height: '100%',
              borderRadius: 5,
              background: sigmoidGradient,
              transition: 'width 1.2s cubic-bezier(0.4, 0, 0.2, 1), background 0.5s ease',
              position: 'relative',
            }}>
              {pct > 0 && pct < 98 && (
                <div style={{
                  position: 'absolute', right: -1, top: -1,
                  width: 3, height: 12,
                  background: 'rgba(255,255,255,0.5)',
                  borderRadius: 2,
                  animation: 'matgen-progress-pulse 1.8s ease-in-out infinite',
                }} />
              )}
            </div>
          </div>
          <Text style={{ fontSize: 11, fontWeight: 600, color: progressColor, minWidth: 36, textAlign: 'right' }}>
            {pct}%
          </Text>
        </div>

        {/* Convergence metrics detail */}
        {metrics && (
          <Space direction="vertical" size={2}>
            {metrics.criterion_description && (
              <Text type="secondary" style={{ fontSize: 11 }}>
                {metrics.convergence_criterion_met ? '✓ ' : ''}{metrics.criterion_description}
              </Text>
            )}
            {metrics.scf_iters > 0 && (
              <Text type="secondary" style={{ fontSize: 10 }}>
                SCF iters: {metrics.scf_iters}
                {metrics.ionic_steps > 0 && ` | Ionic steps: ${metrics.ionic_steps}`}
                {metrics.energy_change_ev != null &&
                  ` | ΔE = ${metrics.energy_change_ev.toExponential(2)} eV`
                }
              </Text>
            )}
          </Space>
        )}

        {/* Step counter */}
        <Text type="secondary" style={{ fontSize: 10 }}>
          Step {step}/{total} · Converged: {metrics?.convergence_criterion_met ? 'yes' : 'no'}
        </Text>
      </Space>
    </List.Item>
  );
};


export default InspectorPanel;
