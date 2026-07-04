/**
 * MatGen — MdiContainer
 *
 * Multi-document interface container. Reads tabs/activeTabId from
 * documentStore and renders MdiTabBar + MdiTabContent.
 *
 * When no tabs are open, shows an EmptyState inviting the user to
 * start a session or import a structure.
 *
 * Layout: flex column, height 100%.
 *   <MdiTabBar />          (36px)
 *   <MdiTabContent />      (flex: 1, overflow: hidden)
 */
import React from 'react';
import { RobotOutlined } from '@ant-design/icons';
import { useDocumentStore } from '@/stores/documentStore';
import MdiTabBar from './MdiTabBar';
import MdiTabContent from './MdiTabContent';
import EmptyState from '@/components/common/EmptyState';
import { useT } from '@/i18n';

const MdiContainer: React.FC = () => {
  const t = useT();
  const tabs = useDocumentStore((s) => s.tabs);
  const activeTabId = useDocumentStore((s) => s.activeTabId);

  const activeTab = tabs.find((t) => t.id === activeTabId) ?? null;

  if (tabs.length === 0 || !activeTab) {
    return (
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          height: '100%',
          width: '100%',
          background: 'var(--matgen-color-bg-viewer)',
        }}
      >
        <EmptyState
          icon={<RobotOutlined />}
          title={t('mdi.welcome.title')}
          description={t('mdi.welcome.description')}
        />
      </div>
    );
  }

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        width: '100%',
        background: 'var(--matgen-color-bg-viewer)',
        overflow: 'hidden',
      }}
    >
      <MdiTabBar tabs={tabs} activeTabId={activeTabId} />
      <div style={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>
        <MdiTabContent key={activeTab.id} tab={activeTab} />
      </div>
    </div>
  );
};

export default MdiContainer;
