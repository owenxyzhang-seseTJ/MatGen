/**
 * MatGen — MdiTabContent
 *
 * Renders the body of the active MDI tab. Routes by DocumentType:
 *   - 'agent'    → AgentConsole (Phase 6) — placeholder until then
 *   - 'viewer'   → StructureViewer (Phase 7) — placeholder until then
 *   - 'workflow' → WorkflowTimeline (Phase 8) — placeholder until then
 *   - 'settings' → Settings placeholder
 *
 * The content area is flex:1 with overflow:hidden; child placeholders
 * are responsible for their own scrolling.
 */
import React from 'react';
import { lazy, Suspense } from 'react';
import type { DocumentTab } from '@/stores/documentStore';
import AgentConsole from '@/components/agent/AgentConsole';
const StructureViewer = lazy(() => import('@/components/viewer/StructureViewer'));
import SettingsPage from '@/pages/SettingsPage';
import { useProjectStore } from '@/stores/projectStore';
import { useT } from '@/i18n';

interface MdiTabContentProps {
  tab: DocumentTab;
}

const placeholderStyle: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  height: '100%',
  width: '100%',
  background: 'var(--matgen-color-bg-viewer)',
  color: 'var(--matgen-color-text-tertiary)',
  fontSize: 'var(--matgen-font-size-base)',
  flexDirection: 'column',
  gap: 'var(--matgen-spacing-sm)',
};

const PhasePlaceholder: React.FC<{ label: string; subtitle: string }> = ({ label, subtitle }) => (
  <div style={placeholderStyle}>
    <div style={{ fontSize: 'var(--matgen-font-size-xl)', color: 'var(--matgen-color-text-secondary)' }}>
      {label}
    </div>
    <div style={{ fontSize: 'var(--matgen-font-size-sm)' }}>{subtitle}</div>
  </div>
);

const MdiTabContent: React.FC<MdiTabContentProps> = ({ tab }) => {
  const t = useT();
  const currentStructure = useProjectStore((s) => s.currentStructure);
  const structures = useProjectStore((s) => s.structures);
  const structureId = typeof tab.data?.structureId === 'string' ? tab.data.structureId : undefined;
  const tabStructure = structureId
    ? structures.find((structure) => structure.structureId === structureId) ?? currentStructure
    : currentStructure;

  const content = (() => {
    switch (tab.type) {
      case 'agent':
        return <AgentConsole />;
      case 'viewer':
        return (
          <Suspense fallback={null}>
            <StructureViewer structure={tabStructure} />
          </Suspense>
        );
      case 'workflow':
        return <PhasePlaceholder label={t('workflow.timeline')} subtitle={t('workflow.timelinePhase')} />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <PhasePlaceholder label={t('common.unknown')} subtitle={t('common.unknownTabType', { type: tab.type })} />;
    }
  })();

  return (
    <div className="matgen-fade-in" style={{ height: '100%', width: '100%' }}>
      {content}
    </div>
  );
};

export default MdiTabContent;
