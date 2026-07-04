/**
 * MatGen — MdiTabBar
 *
 * Renders the row of document tabs above the MDI work area.
 *
 * Behavior:
 * - Active tab: bottom 2px primary underline
 * - Inactive tab: secondary text color
 * - Hover tab: bg-container background
 * - Closable tabs show a close (×) button
 * - Right-click → context menu (Close / Close Others / Close All / Copy Path)
 * - Drag & drop reordering (HTML5 DnD API)
 * - 1px right border between tabs
 * - Font size 12px, padding 6px 12px, height 36px
 *
 * All colors reference var(--matgen-*).
 */
import React, { useState } from 'react';
import { Dropdown, type MenuProps } from 'antd';
import { CloseOutlined } from '@ant-design/icons';
import { useDocumentStore, type DocumentTab } from '@/stores/documentStore';

interface MdiTabBarProps {
  tabs: DocumentTab[];
  activeTabId: string | null;
}

const MdiTabBar: React.FC<MdiTabBarProps> = ({ tabs, activeTabId }) => {
  const setActiveTab = useDocumentStore((s) => s.setActiveTab);
  const closeTab = useDocumentStore((s) => s.closeTab);
  const closeOthers = useDocumentStore((s) => s.closeOthers);
  const closeAll = useDocumentStore((s) => s.closeAll);
  const reorderTabs = useDocumentStore((s) => s.reorderTabs);

  const [dragIndex, setDragIndex] = useState<number | null>(null);

  const handleDragStart = (index: number, e: React.DragEvent<HTMLDivElement>) => {
    setDragIndex(index);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleDrop = (index: number, e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (dragIndex === null || dragIndex === index) return;
    reorderTabs(dragIndex, index);
    setDragIndex(null);
  };

  const handleDragEnd = () => setDragIndex(null);

  const buildContextMenu = (tab: DocumentTab): MenuProps['items'] => {
    const items: NonNullable<MenuProps['items']>[number][] = [
      {
        key: 'close',
        label: 'Close',
        disabled: !tab.closable,
        onClick: () => closeTab(tab.id),
      },
      {
        key: 'close-others',
        label: 'Close Others',
        onClick: () => closeOthers(tab.id),
      },
      {
        key: 'close-all',
        label: 'Close All',
        onClick: () => closeAll(),
      },
      { type: 'divider' },
      {
        key: 'copy-path',
        label: 'Copy Path',
        onClick: () => {
          const payload = tab.data?.path ?? tab.id;
          if (typeof navigator !== 'undefined' && navigator.clipboard) {
            navigator.clipboard.writeText(String(payload)).catch(() => undefined);
          }
        },
      },
    ];
    return items;
  };

  return (
    <div
      className="matgen-mdi-tabbar"
      style={{
        display: 'flex',
        flexDirection: 'row',
        alignItems: 'stretch',
        height: 36,
        flexShrink: 0,
        background: 'var(--matgen-color-bg-muted)',
        borderBottom: '1px solid var(--matgen-color-border)',
        overflowX: 'auto',
        overflowY: 'hidden',
      }}
    >
      {tabs.map((tab, index) => {
        const isActive = tab.id === activeTabId;
        const isDragging = dragIndex === index;
        return (
          <Dropdown
            key={tab.id}
            menu={{ items: buildContextMenu(tab) }}
            trigger={['contextMenu']}
          >
            <div
              role="tab"
              aria-selected={isActive}
              draggable
              onDragStart={(e) => handleDragStart(index, e)}
              onDragOver={handleDragOver}
              onDrop={(e) => handleDrop(index, e)}
              onDragEnd={handleDragEnd}
              onClick={() => setActiveTab(tab.id)}
              title={tab.title}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                padding: '6px 12px',
                fontSize: 'var(--matgen-font-size-sm)',
                color: isActive
                  ? 'var(--matgen-color-text-base)'
                  : 'var(--matgen-color-text-secondary)',
                cursor: 'pointer',
                userSelect: 'none',
                position: 'relative',
                borderRight: '1px solid var(--matgen-color-border-secondary)',
                background: isActive
                  ? 'var(--matgen-color-bg-container)'
                  : 'transparent',
                borderBottom: isActive
                  ? '2px solid var(--matgen-color-primary)'
                  : '2px solid transparent',
                opacity: isDragging ? 0.5 : 1,
                transition: 'background 0.12s ease, color 0.12s ease',
                whiteSpace: 'nowrap',
                flexShrink: 0,
              }}
              onMouseEnter={(e) => {
                if (!isActive) {
                  (e.currentTarget as HTMLDivElement).style.background =
                    'var(--matgen-color-bg-container)';
                }
              }}
              onMouseLeave={(e) => {
                if (!isActive) {
                  (e.currentTarget as HTMLDivElement).style.background = 'transparent';
                }
              }}
            >
              <span
                className="matgen-truncate"
                style={{ maxWidth: 160, fontWeight: isActive ? 500 : 400 }}
              >
                {tab.title}
              </span>
              {tab.closable && (
                <span
                  role="button"
                  aria-label="Close tab"
                  onClick={(e) => {
                    e.stopPropagation();
                    closeTab(tab.id);
                  }}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    width: 16,
                    height: 16,
                    borderRadius: 'var(--matgen-radius-xs)',
                    color: 'var(--matgen-color-text-tertiary)',
                    transition: 'background 0.12s ease, color 0.12s ease',
                  }}
                  onMouseEnter={(e) => {
                    (e.currentTarget as HTMLSpanElement).style.background =
                      'var(--matgen-color-bg-muted)';
                    (e.currentTarget as HTMLSpanElement).style.color =
                      'var(--matgen-color-text-base)';
                  }}
                  onMouseLeave={(e) => {
                    (e.currentTarget as HTMLSpanElement).style.background = 'transparent';
                    (e.currentTarget as HTMLSpanElement).style.color =
                      'var(--matgen-color-text-tertiary)';
                  }}
                >
                  <CloseOutlined style={{ fontSize: 10 }} />
                </span>
              )}
            </div>
          </Dropdown>
        );
      })}
    </div>
  );
};

export default MdiTabBar;
