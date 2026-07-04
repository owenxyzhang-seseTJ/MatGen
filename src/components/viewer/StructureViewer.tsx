/**
 * MatGen structure preview.
 *
 * Lightweight 3Dmol preview in the right panel. File import is handled
 * through the main tree (left panel). No drag-drop or file picker here.
 */
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Button, Tooltip } from 'antd';
import {
  AimOutlined,
  BgColorsOutlined,
  ClearOutlined,
  ControlOutlined,
  ExperimentOutlined,
  ExportOutlined,
} from '@ant-design/icons';
import EmptyState from '@/components/common/EmptyState';
import { useT } from '@/i18n';
import { useProjectStore } from '@/stores/projectStore';
import { useUIStore } from '@/stores/uiStore';
import { useAgentSessionStore } from '@/stores/agentSessionStore';
import { apiUrl, API_BASE } from '@/services/api';
import type { Structure } from '@/types';
import {
  type ThreeDMolViewer,
  type ViewerConfig,
  DEFAULT_CONFIG,
  resetView,
} from './viewerEngine';
import ViewerCanvas from './ViewerCanvas';
import ViewerControls from './ViewerControls';
import ViewerStatusBar from './ViewerStatusBar';
import ViewCube from './ViewCube';

const CONFIG_STORAGE_KEY = 'matgen.viewer.preview.config';

function loadStoredConfig(): ViewerConfig {
  if (typeof window === 'undefined') return { ...DEFAULT_CONFIG };
  try {
    const raw = window.localStorage.getItem(CONFIG_STORAGE_KEY);
    return raw ? { ...DEFAULT_CONFIG, ...JSON.parse(raw) } : { ...DEFAULT_CONFIG };
  } catch {
    return { ...DEFAULT_CONFIG };
  }
}

interface StructureViewerProps {
  structure: Structure | null;
}

const StructureViewer: React.FC<StructureViewerProps> = ({ structure }) => {
  const t = useT();
  const [viewer, setViewer] = useState<ThreeDMolViewer | null>(null);
  const [config, setConfig] = useState<ViewerConfig>(loadStoredConfig);
  const [showControls, setShowControls] = useState(false);
  const selectedIndices = useProjectStore((s) => s.selectedAtomIndices);
  const toggleSelectedAtomIndex = useProjectStore((s) => s.toggleSelectedAtomIndex);
  const clearSelectedAtoms = useProjectStore((s) => s.clearSelectedAtoms);
  const locale = useUIStore((s) => s.locale);
  const themeMode = useUIStore((s) => s.themeMode);
  const sessionId = useAgentSessionStore((s) => s.sessionId);

  // Persist config changes
  const prevConfigRef = useRef(config);
  useEffect(() => {
    if (prevConfigRef.current !== config) {
      prevConfigRef.current = config;
      try {
        window.localStorage.setItem(CONFIG_STORAGE_KEY, JSON.stringify(config));
      } catch { /* ignore */ }
    }
  }, [config]);

  // React to theme change — force viewer background refresh
  useEffect(() => {
    const update = () => { /* triggers re-render via css var change */ };
    const observer = new MutationObserver(update);
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['class', 'data-theme', 'style'] });
    return () => observer.disconnect();
  }, []);

  const handleConfigPatch = useCallback((patch: Partial<ViewerConfig>) => {
    setConfig((prev) => ({ ...prev, ...patch }));
  }, []);

  const handleResetView = useCallback(() => {
    if (!viewer) return;
    resetView(viewer, structure ?? null);
    viewer.render();
  }, [viewer, structure]);

  const handleOpenGenmatViewer = useCallback(async () => {
    const resolvedTheme: 'light' | 'dark' = document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light';
    const payload = structure ? {
      structureId: structure.structureId,
      projectId: structure.projectId,
      fileName: structure.name,
      sessionId: sessionId ?? undefined,
      locale,
      themeMode,
      resolvedTheme,
    } : { sessionId: sessionId ?? undefined, locale, themeMode, resolvedTheme };
    if (window.matgen?.viewer?.openGenMat) {
      await window.matgen.viewer.openGenMat(payload);
      return;
    }
    const params = new URLSearchParams();
    if (structure?.structureId) {
      params.set('structureUrl', apiUrl(`/structures/${encodeURIComponent(structure.structureId)}/cif`));
      params.set('structureId', structure.structureId);
      params.set('projectId', structure.projectId);
      params.set('fileName', structure.name);
      params.set('backendBase', API_BASE.replace(/\/api$/, ''));
    }
    if (sessionId) params.set('sessionId', sessionId);
    params.set('locale', locale);
    params.set('themeMode', themeMode);
    params.set('resolvedTheme', resolvedTheme);
    window.open(`/lattice-studio/index.html${params.toString() ? `?${params}` : ''}`, '_blank', 'noopener,noreferrer');
  }, [locale, sessionId, structure, themeMode]);

  const emptyState = useMemo(() => (
    <EmptyState
      icon={<ExperimentOutlined />}
      title={t('viewer.emptyTitle')}
      description={t('viewer.emptyDescription')}
    />
  ), [t]);

  return (
    <div className={`lattice-viewer mg-structure-viewer ${structure ? 'has-structure' : 'is-empty'}`}>
      {structure ? (
        <>
          <div className="mg-viewer-scene-glow" aria-hidden="true" />
          <ViewerCanvas
            config={config}
            structure={structure}
            selectedIndices={selectedIndices}
            onAtomClick={toggleSelectedAtomIndex}
            onReady={setViewer}
          />
          <ViewCube viewer={viewer} />

          <div className="mg-viewer-topbar">
            <div className="mg-viewer-title">
              <span className="mg-viewer-title-kicker">3D Viewer</span>
              <span className="mg-viewer-title-name" title={structure.name}>{structure.name}</span>
            </div>
            <div className="mg-viewer-actions">
              <Tooltip title={t('viewer.openGenMat')}>
                <Button className="mg-viewer-icon-btn" size="small" icon={<ExportOutlined />} onClick={() => void handleOpenGenmatViewer()} />
              </Tooltip>
              <Tooltip title={t('viewer.resetTooltip')}>
                <Button className="mg-viewer-icon-btn" size="small" icon={<AimOutlined />} onClick={handleResetView} />
              </Tooltip>
            </div>
          </div>

          <div className="mg-viewer-quick-meta">
            <span>{structure.atoms.length} {t('viewer.atomsCount')}</span>
            {structure.metadata?.formula && <span>{structure.metadata.formula}</span>}
          </div>

          <div className="mg-viewer-bottom-tools">
            {showControls && <ViewerControls config={config} onChange={handleConfigPatch} />}
            <div className="mg-viewer-tool-row">
              {selectedIndices.length > 0 && (
                <Tooltip title={t('viewer.clearSelection')}>
                  <Button className="mg-viewer-icon-btn" size="small" icon={<ClearOutlined />} onClick={clearSelectedAtoms}>
                    {selectedIndices.length}
                  </Button>
                </Tooltip>
              )}
              <Tooltip title="Viewer controls">
                <Button
                  className="mg-viewer-icon-btn"
                  size="small"
                  icon={showControls ? <BgColorsOutlined /> : <ControlOutlined />}
                  type={showControls ? 'primary' : 'default'}
                  onClick={() => setShowControls((v) => !v)}
                />
              </Tooltip>
            </div>
          </div>
        </>
      ) : (
        <div className="mg-viewer-empty">
          <div className="mg-viewer-empty-orbit" aria-hidden="true" />
          <div className="mg-viewer-empty-card">
            {emptyState}
            <div className="mg-viewer-empty-actions">
              <Button icon={<ExportOutlined />} onClick={() => void handleOpenGenmatViewer()}>
                {t('viewer.openGenMat')}
              </Button>
            </div>
          </div>
        </div>
      )}

      <ViewerStatusBar structure={structure ?? null} config={config} selectedCount={selectedIndices.length} />
    </div>
  );
};

export default StructureViewer;
