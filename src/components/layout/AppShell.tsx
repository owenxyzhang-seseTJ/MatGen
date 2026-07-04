import React, { memo, useCallback, useEffect, useMemo, useState } from 'react';
import { lazy, Suspense } from 'react';
import { message } from 'antd';
import {
  DownOutlined,
  FileTextOutlined,
  FolderOpenOutlined,
  FolderOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  MessageOutlined,
  PlusOutlined,
  RightOutlined,
  SettingOutlined,
  ThunderboltOutlined,
  BarChartOutlined,
  ToolOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import AgentConsole from '@/components/agent/AgentConsole';
import { watchConfirmations } from '@/utils/confirmationDialog';
const StructureViewer = lazy(() => import('@/components/viewer/StructureViewer'));
import InspectorPanel from '@/components/inspector/InspectorPanel';
import { createProject, getStructure, importStructure, apiFetch } from '@/services/api';
import { useProjectStore } from '@/stores/projectStore';
import { useRuntimeStore } from '@/stores/runtimeStore';
import { useUIStore } from '@/stores/uiStore';
import { useAgentSessionStore, type SessionSummary } from '@/stores/agentSessionStore';
import { useT } from '@/i18n';
import type { Project, Structure } from '@/types';
import { Dropdown, Button } from 'antd';
import { MoreOutlined, DeleteOutlined } from '@ant-design/icons';
import { deleteStructure, deleteProject } from '@/services/api';
import HpcJobBar from '@/components/common/HpcJobBar';

const STYLE_SESSION_ROW: React.CSSProperties = { paddingLeft: 24 };

const SessionRow = memo<{
  session: SessionSummary;
  active: boolean;
  onClick: () => void;
  onDelete?: (sessionId: string) => void;
}>(function SessionRow({ session, active, onClick, onDelete }) {
  const timeLabel = useMemo(() => {
    const d = new Date(session.updatedAt || session.createdAt);
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  }, [session.updatedAt, session.createdAt]);

  const menuItems = onDelete ? [
    {
      key: 'delete',
      icon: <DeleteOutlined />,
      label: 'Delete',
      danger: true,
      onClick: () => onDelete(session.sessionId),
    },
  ] : [];

  return (
    <div
      className={`mg-tree-item ${active ? 'active' : ''}`}
      style={{ ...STYLE_SESSION_ROW, display: 'flex', alignItems: 'center', gap: 6, position: 'relative' }}
      onClick={onClick}
      title={session.title}
    >
      <span className="mg-tree-icon"><MessageOutlined /></span>
      <span className="mg-tree-label" style={{ flex: 1, minWidth: 0 }}>{session.title}</span>
      <span className="mg-tree-count">{session.messageCount}</span>
      {menuItems.length > 0 && (
        <Dropdown menu={{ items: menuItems }} trigger={['click']}>
          <Button
            type="text"
            size="small"
            icon={<MoreOutlined style={{ fontSize: 12 }} />}
            onClick={(e) => e.stopPropagation()}
            className="mg-node-action-btn"
            style={{
              width: 20, height: 20, display: 'flex', alignItems: 'center',
              justifyContent: 'center', padding: 0, minWidth: 20,
              color: '#595959', borderRadius: 4, flexShrink: 0, marginLeft: 4,
            }}
          />
        </Dropdown>
      )}
    </div>
  );
});

/* ------------------------------------------------------------------ */
/*  Module-level constants (avoids new object refs every render)       */
/* ------------------------------------------------------------------ */
const STYLE_STRUCT_ROW: React.CSSProperties = { paddingLeft: 24 };
const STYLE_TASKS_HEADER: React.CSSProperties = { padding: '0 0 8px' };
const STYLE_SPACER: React.CSSProperties = { height: 12 };
const STYLE_SETTINGS_BTN: React.CSSProperties = { width: 26, height: 26 };
const STYLE_RIGHT_COL: React.CSSProperties = { display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 } as const;
const STYLE_VIEWER: React.CSSProperties = { flex: 1, minHeight: 0, position: 'relative' };
const STYLE_INSPECTOR: React.CSSProperties = { minHeight: 0, borderTop: '1px solid var(--matgen-color-border)', overflow: 'hidden' };
const STYLE_VERSION: React.CSSProperties = { fontSize: 11 };

/* ------------------------------------------------------------------ */
/*  Memoised tree rows                                                 */
/* ------------------------------------------------------------------ */
const ProjectRow = memo<{
  project: Project;
  active: boolean;
  expanded: boolean;
  structureCount: number;
  sessionCount: number;
  onClick: () => void;
  onNewChat: (e: React.MouseEvent) => void;
  onDelete?: (project: Project) => void;
}>(function ProjectRow({ project, active, expanded, structureCount, sessionCount, onClick, onNewChat, onDelete }) {
  const t = useT();
  const menuItems = onDelete ? [
    {
      key: 'delete',
      icon: <DeleteOutlined />,
      label: 'Delete Project',
      danger: true,
      onClick: () => onDelete(project),
    },
  ] : [];
  return (
    <div className={`mg-project-drawer ${active ? 'active' : ''}`} onClick={onClick} title={project.name} style={{ position: 'relative' }}>
      <span className="mg-drawer-caret">{expanded ? <DownOutlined /> : <RightOutlined />}</span>
      <span className="mg-tree-icon"><FolderOutlined /></span>
      <span className="mg-tree-label">{project.name}</span>
      <span className="mg-tree-count">{structureCount}</span>
      <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 2 }}>
        <button className="mg-btn-icon mg-new-chat-btn" title={t('left.newChat')} onClick={onNewChat} style={{ width: 20, height: 20, flexShrink: 0 }}><PlusOutlined /></button>
        {menuItems.length > 0 && (
          <Dropdown menu={{ items: menuItems }} trigger={['click']}>
            <Button
              type="text"
              size="small"
              icon={<MoreOutlined style={{ fontSize: 12 }} />}
              onClick={(e) => e.stopPropagation()}
              className="mg-node-action-btn"
              style={{
                width: 20, height: 20, display: 'flex', alignItems: 'center',
                justifyContent: 'center', padding: 0, minWidth: 20,
                color: '#595959', borderRadius: 4, flexShrink: 0,
              }}
            />
          </Dropdown>
        )}
      </div>
    </div>
  );
});

const StructureRow = memo<{
  structure: Structure;
  active: boolean;
  onClick: () => void;
  onDelete?: (structure: Structure) => void;
}>(function StructureRow({ structure, active, onClick, onDelete }) {
  const menuItems = onDelete ? [
    {
      key: 'delete',
      icon: <DeleteOutlined />,
      label: 'Delete',
      danger: true,
      onClick: () => onDelete(structure),
    },
  ] : [];

  return (
    <div
      className={`mg-tree-item ${active ? 'active' : ''}`}
      style={{ ...STYLE_STRUCT_ROW, display: 'flex', alignItems: 'center', gap: 6, position: 'relative' }}
      onClick={onClick}
      title={structure.name}
    >
      <span className="mg-tree-icon"><FileTextOutlined /></span>
      <span className="mg-tree-label" style={{ flex: 1, minWidth: 0 }}>{structure.name}</span>
      <span className="mg-tree-count">{structure.atoms.length}</span>
      {menuItems.length > 0 && (
        <Dropdown menu={{ items: menuItems }} trigger={['click']}>
          <Button
            type="text"
            size="small"
            icon={<MoreOutlined style={{ fontSize: 12 }} />}
            onClick={(e) => e.stopPropagation()}
            className="mg-node-action-btn"
            style={{
              width: 20, height: 20, display: 'flex', alignItems: 'center',
              justifyContent: 'center', padding: 0, minWidth: 20,
              color: '#595959', borderRadius: 4, flexShrink: 0, marginLeft: 4,
            }}
          />
        </Dropdown>
      )}
    </div>
  );
});

const AppShell: React.FC = () => {
  const t = useT();
  const navigate = useNavigate();
  const projects = useProjectStore((s) => s.projects);
  const structures = useProjectStore((s) => s.structures);
  const currentProject = useProjectStore((s) => s.currentProject);
  const currentStructure = useProjectStore((s) => s.currentStructure);
  const setCurrentProject = useProjectStore((s) => s.setCurrentProject);
  const setCurrentStructure = useProjectStore((s) => s.setCurrentStructure);
  const addProject = useProjectStore((s) => s.addProject);
  const addStructure = useProjectStore((s) => s.addStructure);
  const removeProject = useProjectStore((s) => s.removeProject);
  const removeStructure = useProjectStore((s) => s.removeStructure);
  const [expandedProjectIds, setExpandedProjectIds] = useState<Set<string>>(() => new Set());
  const [isImporting, setIsImporting] = useState(false);
  // Confirmation dialog subscription (independent of render cycle)
  React.useEffect(() => watchConfirmations(), []);

  const showLeftPanel = useUIStore((s) => s.showLeftPanel);
  const showRightPanel = useUIStore((s) => s.showRightPanel);
  const toggleLeftPanel = useUIStore((s) => s.toggleLeftPanel);
  const toggleRightPanel = useUIStore((s) => s.toggleRightPanel);
  const [inspectorHeight, setInspectorHeight] = useState(260);
  const uraniaStatus = useRuntimeStore((s) => s.uraniaStatus);
  const backendStatus = useRuntimeStore((s) => s.backendStatus);

  // Multi-conversation session state
  const sessions = useAgentSessionStore((s) => s.sessions);
  const activeSessionId = useAgentSessionStore((s) => s.sessionId);
  const loadProjectSessions = useAgentSessionStore((s) => s.loadProjectSessions);
  const createNewSession = useAgentSessionStore((s) => s.createNewSession);
  const switchToSession = useAgentSessionStore((s) => s.switchToSession);
  const clearSession = useAgentSessionStore((s) => s.clearSession);
  const deleteSessionFromStore = useAgentSessionStore((s) => s.deleteSession);

  useEffect(() => {
    let lastSeen = '';
    const syncSavedStructure = async (raw: string | null) => {
      if (!raw || raw === lastSeen) return;
      lastSeen = raw;
      try {
        const payload = JSON.parse(raw) as { structureId?: string; projectId?: string };
        if (!payload.structureId) return;
        const structure = await getStructure(payload.structureId);
        addStructure(structure);
        setCurrentStructure(structure);
        const project = projects.find((item) => item.projectId === structure.projectId);
        if (project) setCurrentProject(project);
        setExpandedProjectIds((prev) => {
          const next = new Set(prev);
          next.add(structure.projectId);
          return next;
        });
        message.success(t('viewer.structureUpdated'));
      } catch (error) {
        console.warn('Failed to sync GenMat Viewer saved structure', error);
      }
    };

    const storageHandler = (event: StorageEvent) => {
      if (event.key === 'matgen.viewer.savedStructure') {
        void syncSavedStructure(event.newValue);
      }
    };
    window.addEventListener('storage', storageHandler);
    const timer = window.setInterval(() => {
      void syncSavedStructure(window.localStorage.getItem('matgen.viewer.savedStructure'));
    }, 2500);
    return () => {
      window.removeEventListener('storage', storageHandler);
      window.clearInterval(timer);
    };
  }, [addStructure, projects, setCurrentProject, setCurrentStructure, t]);

  const structuresByProject = useMemo(() => {
    const grouped = new Map<string, Structure[]>();
    for (const structure of structures) {
      const list = grouped.get(structure.projectId) ?? [];
      list.push(structure);
      grouped.set(structure.projectId, list);
    }
    for (const list of grouped.values()) {
      list.sort((a, b) => (b.metadata.importTime ?? 0) - (a.metadata.importTime ?? 0));
    }
    return grouped;
  }, [structures]);

  // Load sessions when a project is expanded
  useEffect(() => {
    for (const projectId of expandedProjectIds) {
      // Only load if we haven't loaded sessions for this project yet
      if (!sessions.some((s) => s.projectId === projectId)) {
        loadProjectSessions(projectId);
        break; // Load one at a time; others will trigger on next expand
      }
    }
  }, [expandedProjectIds, sessions, loadProjectSessions]);
  const setAvailableModels = useUIStore((s) => s.setAvailableModels);
  const setSelectedModelName = useUIStore((s) => s.setSelectedModelName);
  const setRuntimeModels = useRuntimeStore((s) => s.setModels);
  const setRuntimeActiveModel = useRuntimeStore((s) => s.setActiveModel);

  useEffect(() => {
    let cancelled = false;
    apiFetch('/agent/models')
      .then((r) => r.json())
      .then((data) => {
        if (cancelled) return;
        const models = (data.models || []) as Array<{ name: string }>;
        const names = models.map((m) => m.name).filter(Boolean);
        setAvailableModels(names);
        setRuntimeModels(names);
        // Auto-select first model as default if none selected
        const current = useUIStore.getState().selectedModelName;
        if (!current && names.length > 0) {
          setSelectedModelName(names[0]);
          setRuntimeActiveModel(names[0]);
        }
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [setAvailableModels, setSelectedModelName, setRuntimeModels, setRuntimeActiveModel]);

  const handleImport = async () => {
    if (!window.matgen?.file?.openDialog) {
      message.error(t('app.importHint'));
      return;
    }
    if (isImporting) return;
    setIsImporting(true);
    const hideLoading = message.loading(t('app.importing'), 0);
    try {
      const filePath = await window.matgen.file.openDialog({
        title: t('app.importTitle'),
        filters: [
          { name: t('left.structureFiles'), extensions: ['cif', 'poscar', 'contcar', 'xyz', 'vasp'] },
          { name: t('left.allFiles'), extensions: ['*'] },
        ],
        properties: ['openFile'],
      });
      if (!filePath) { hideLoading(); setIsImporting(false); return; }
      const content = await window.matgen.file.readText(filePath);
      const filename = filePath.split(/[\\/]/).pop() || 'structure.cif';
      const structure = await importStructure(content, filename, currentProject?.projectId || 'default');
      addStructure(structure);
      setCurrentStructure(structure);
      setExpandedProjectIds((prev) => {
        const next = new Set(prev);
        next.add(structure.projectId);
        return next;
      });
      hideLoading();
      message.success(t('app.importSuccess', { name: structure.name }));
    } catch (error) {
      hideLoading();
      message.error(error instanceof Error ? error.message : String(error));
    } finally {
      setIsImporting(false);
    }
  };

  const handleNewProject = async () => {
    try {
      const project = await createProject(t('app.newProjectName', { n: String(projects.length + 1) }));
      addProject(project);
      setCurrentProject(project);
      setExpandedProjectIds((prev) => {
        const next = new Set(prev);
        next.add(project.projectId);
        return next;
      });
      message.success(t('app.createSuccess', { name: project.name }));
    } catch (error) {
      message.error(error instanceof Error ? error.message : t('app.createFailed'));
    }
  };

  const handleProjectClick = useCallback((project: Project) => {
    setCurrentProject(project);
    setExpandedProjectIds((prev) => {
      const next = new Set(prev);
      if (next.has(project.projectId)) {
        next.delete(project.projectId);
      } else {
        next.add(project.projectId);
      }
      return next;
    });
  }, [setCurrentProject]);

  const handleStructureClick = useCallback((project: Project, structure: Structure) => {
    setCurrentProject(project);
    setCurrentStructure(structure);
  }, [setCurrentProject, setCurrentStructure]);

  const handleSessionClick = useCallback(async (sessionId: string) => {
    clearSession();
    await switchToSession(sessionId);
  }, [clearSession, switchToSession]);

  const handleNewChat = useCallback(async (project: Project, e: React.MouseEvent) => {
    e.stopPropagation(); // Don't toggle project collapse
    setCurrentProject(project);
    setExpandedProjectIds((prev) => {
      const next = new Set(prev);
      next.add(project.projectId);
      return next;
    });
    clearSession();
    const newId = await createNewSession(project.projectId);
    // The new session is now the active one in the store
  }, [clearSession, createNewSession, setCurrentProject]);

  const handleShowLeftPanel = useCallback(() => toggleLeftPanel(), [toggleLeftPanel]);
  const handleShowRightPanel = useCallback(() => toggleRightPanel(), [toggleRightPanel]);

  // ─── Delete handlers ───
  const handleDeleteStructure = useCallback(async (structure: Structure) => {
    if (!window.confirm?.(`Delete structure "${structure.name}"?`)) return;
    try {
      await deleteStructure(structure.structureId);
      removeStructure(structure.structureId);
      message.success('Structure deleted');
    } catch (err) {
      message.error(`Failed to delete: ${(err as Error).message}`);
    }
  }, [removeStructure]);

  const handleDeleteSession = useCallback(async (sessionId: string) => {
    if (!window.confirm?.('Delete this session?')) return;
    try {
      await deleteSessionFromStore(sessionId);
      message.success('Session deleted');
    } catch (err) {
      message.error(`Failed to delete: ${(err as Error).message}`);
    }
  }, [deleteSessionFromStore]);

  const handleDeleteProject = useCallback(async (project: Project) => {
    if (!window.confirm?.(`Delete project "${project.name}" and all its data?`)) return;
    try {
      await deleteProject(project.projectId);
      removeProject(project.projectId);
      message.success('Project deleted');
    } catch (err) {
      message.error(`Failed to delete: ${(err as Error).message}`);
    }
  }, [removeProject]);

  return (
    <div className="mg-app">
      {/* macOS traffic-light spacer (titleBarStyle: hiddenInset) */}
      <div className="matgen-titlebar-drag" />
      <style>{`
        .mg-node-action-btn {
          opacity: 0;
          pointer-events: none;
          transition: opacity 0.12s ease;
        }
        .mg-tree-item:hover .mg-node-action-btn {
          opacity: 1 !important;
          pointer-events: auto !important;
        }
        .mg-project-drawer:hover .mg-node-action-btn {
          opacity: 1 !important;
          pointer-events: auto !important;
        }
      `}</style>

      <div className="mg-body">
        {!showLeftPanel && (
          <button className="mg-floating-open left" title={t('top.showLeftPanel')} onClick={handleShowLeftPanel}>
            <MenuUnfoldOutlined />
          </button>
        )}
        {!showRightPanel && (
          <button className="mg-floating-open right" title={t('top.showRightPanel')} onClick={handleShowRightPanel}>
            <MenuFoldOutlined />
          </button>
        )}

        {/* ── Left Panel ── */}
        <aside className={`mg-left-pane ${showLeftPanel ? '' : 'collapsed'}`}>
          <div className="mg-sidebar-top">
            <div className="mg-sidebar-brand">
              <span className="mg-logo">MatGen</span>
            </div>
            <div className="mg-sidebar-actions">
              <button className="mg-btn-icon" title={t('app.newProject')} onClick={() => void handleNewProject()}><PlusOutlined /></button>
              <button className="mg-btn-icon" title={t('app.import')} onClick={() => void handleImport()} disabled={isImporting}><FolderOpenOutlined /></button>
              <button className="mg-btn-icon" title={t('top.hideLeftPanel')} onClick={toggleLeftPanel}><MenuFoldOutlined /></button>
            </div>
          </div>
          <div className="mg-pane-header">
            <span>{t('app.projectFiles')}</span>
          </div>
          <div className="mg-pane-body">
            {projects.map((project) => (
              <div className="mg-project-group" key={project.projectId}>
                <ProjectRow
                  project={project}
                  active={currentProject?.projectId === project.projectId}
                  expanded={expandedProjectIds.has(project.projectId)}
                  structureCount={structuresByProject.get(project.projectId)?.length ?? 0}
                  sessionCount={sessions.filter((s) => s.projectId === project.projectId).length}
                  onClick={() => handleProjectClick(project)}
                  onNewChat={(e) => handleNewChat(project, e)}
                  onDelete={handleDeleteProject}
                />
                {expandedProjectIds.has(project.projectId) && (
                  <div className="mg-file-drawer">
                    {/* Structures */}
                    {(structuresByProject.get(project.projectId) ?? []).map((structure) => (
                      <StructureRow
                        key={structure.structureId}
                        structure={structure}
                        active={currentStructure?.structureId === structure.structureId}
                        onClick={() => handleStructureClick(project, structure)}
                        onDelete={handleDeleteStructure}
                      />
                    ))}
                    {/* Conversations */}
                    {sessions
                      .filter((s) => s.projectId === project.projectId)
                      .map((session) => (
                        <SessionRow
                          key={session.sessionId}
                          session={session}
                          active={activeSessionId === session.sessionId}
                          onClick={() => handleSessionClick(session.sessionId)}
                          onDelete={handleDeleteSession}
                        />
                      ))}
                    {structuresByProject.get(project.projectId)?.length === 0 &&
                     sessions.filter((s) => s.projectId === project.projectId).length === 0 && (
                      <div className="mg-empty-files">{t('app.noStructures')}</div>
                    )}
                  </div>
                )}
              </div>
            ))}
            {projects.length === 0 && (
              <div className="mg-empty-files mg-empty-projects">{t('app.noProjects')}</div>
            )}

            <div style={STYLE_SPACER} />
            <div className="mg-pane-header" style={STYLE_TASKS_HEADER}><span>{t('app.tasks')}</span></div>
            <div className="mg-tree-item">
              <span className="mg-tree-icon"><ThunderboltOutlined /></span>
              <span className="mg-tree-label">{t('app.raspaTask')}</span>
              <span className="mg-tree-count" style={{ color: 'var(--matgen-color-success)' }}>{uraniaStatus === 'online' ? t('top.online') : t('top.offline')}</span>
            </div>
            <div className="mg-tree-item">
              <span className="mg-tree-icon"><BarChartOutlined /></span>
              <span className="mg-tree-label">{t('app.vaspTask')}</span>
              <span className="mg-tree-count">{t('app.confirm')}</span>
            </div>
            <div className="mg-tree-item">
              <span className="mg-tree-icon"><ToolOutlined /></span>
              <span className="mg-tree-label">{t('app.hpcTask')}</span>
              <span className="mg-tree-count">{t('app.pending')}</span>
            </div>
          </div>
          <HpcJobBar />
          <div className="mg-sidebar-footer">
            <button className="mg-sidebar-settings" onClick={() => navigate('/settings')} title={t('settings.title')}>
              <SettingOutlined />
              <span>{t('settings.title')}</span>
            </button>
          </div>
        </aside>

        <div className="mg-resize-handle" />

        {/* ── Center: Agent Console ── */}
        <main className="mg-center">
          <div className="mg-chat-embed">
            <AgentConsole />
          </div>
        </main>

        <div className="mg-resize-handle" />

        {/* ── Right Panel: Viewer + Inspector ── */}
        <aside className={`mg-right-pane ${showRightPanel ? '' : 'collapsed'}`}>
          <div className="mg-pane-header">
            <span>{t('app.viewer')}</span>
            <div style={{ display: 'flex', gap: 4 }}>
              <button className="mg-btn-icon" title={t('top.hideRightPanel')} onClick={handleShowRightPanel} style={STYLE_SETTINGS_BTN}><MenuUnfoldOutlined /></button>
            </div>
          </div>
          <div style={STYLE_RIGHT_COL}>
            <div style={{ ...STYLE_VIEWER, height: `calc(100% - ${inspectorHeight}px - 4px)` }}>
              <div className="lattice-viewer mg-viewer-canvas" style={{ height: '100%' }}>
                <Suspense fallback={null}>
                  <StructureViewer structure={currentStructure} />
                </Suspense>
              </div>
            </div>
            {/* Horizontal resize handle between viewer and inspector */}
            <div
              style={{
                height: 4,
                cursor: 'row-resize',
                background: 'transparent',
                transition: 'background 0.15s',
                flexShrink: 0,
              }}
              onMouseEnter={(e) => { (e.currentTarget.style.background = 'var(--matgen-color-primary)'); (e.currentTarget.style.opacity = '0.35'); }}
              onMouseLeave={(e) => { (e.currentTarget.style.background = 'transparent'); (e.currentTarget.style.opacity = '1'); }}
              onMouseDown={(e) => {
                e.preventDefault();
                const startY = e.clientY;
                const startH = inspectorHeight;
                const onMove = (ev: MouseEvent) => {
                  const delta = startY - ev.clientY; // dragging up → bigger inspector
                  setInspectorHeight(Math.max(120, Math.min(600, startH + delta)));
                };
                const onUp = () => {
                  window.removeEventListener('mousemove', onMove);
                  window.removeEventListener('mouseup', onUp);
                };
                window.addEventListener('mousemove', onMove);
                window.addEventListener('mouseup', onUp);
              }}
            />
            <div style={{ ...STYLE_INSPECTOR, height: inspectorHeight }}>
              <InspectorPanel />
            </div>
          </div>
        </aside>
      </div>

      {/* ── Status Bar ── */}
      <footer className="mg-statusbar">
        <div className="mg-statusbar-left">
          <span className="mg-status-dot" />
          <span>
            {backendStatus === 'running'
              ? t('status.engineConnected')
              : t('status.engineDisconnected')}
          </span>
          <span style={{ color: 'var(--matgen-color-border)' }}>|</span>
          <span>{currentProject?.name || t('status.noProject')}</span>
          <span style={{ color: 'var(--matgen-color-border)' }}>|</span>
          <span
            style={{
              color: uraniaStatus === 'online' ? 'var(--matgen-color-success)' : 'var(--matgen-color-text-tertiary)',
              fontWeight: 500,
            }}
          >
            Urania {uraniaStatus === 'online' ? t('top.online') : t('top.offline')}
          </span>
        </div>
        <div className="mg-statusbar-right">
          <span style={STYLE_VERSION}>{t('app.version')}</span>
        </div>
      </footer>
    </div>
  );
};

export default AppShell;
