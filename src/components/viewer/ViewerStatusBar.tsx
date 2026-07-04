/**
 * MatGen — ViewerStatusBar
 *
 * Bottom status strip showing structure name, total atom count
 * (including supercell expansion), selection count, and chemical
 * formula. Compact 24px-tall bar.
 */
import React from 'react';
import { useT } from '@/i18n';
import type { Structure } from '@/types';
import type { ViewerConfig } from './viewerEngine';
import { buildDisplayAtoms } from './viewerEngine';

export interface ViewerStatusBarProps {
  structure: Structure | null;
  config: ViewerConfig;
  selectedCount: number;
}

const cellStyle: React.CSSProperties = {
  fontSize: 11,
  color: 'var(--matgen-color-text-secondary)',
  fontFamily: 'var(--matgen-font-family-mono)',
  whiteSpace: 'nowrap',
  overflow: 'hidden',
  textOverflow: 'ellipsis',
};

const sep = ' · ';

const ViewerStatusBar: React.FC<ViewerStatusBarProps> = ({
  structure,
  config,
  selectedCount,
}) => {
  const t = useT();
  const totalAtoms = structure
    ? buildDisplayAtoms(structure, config.supercell).length
    : 0;

  const formula = structure?.metadata?.formula ?? '';

  return (
    <div
      style={{
        height: 24,
        flexShrink: 0,
        display: 'flex',
        alignItems: 'center',
        gap: 8,
        padding: '0 12px',
        background: 'var(--matgen-color-bg-container)',
        borderTop: '1px solid var(--matgen-color-border)',
        overflow: 'hidden',
      }}
    >
      <span
        style={{
          ...cellStyle,
          fontWeight: 500,
          color: 'var(--matgen-color-text)',
          maxWidth: 200,
        }}
        title={structure?.name ?? ''}
      >
        {structure?.name ?? '—'}
      </span>

      {structure && (
        <>
          <span style={{ color: 'var(--matgen-color-text-tertiary)' }}>{sep}</span>
          <span style={cellStyle}>{totalAtoms} {t('viewer.atomsCount')}</span>
          {selectedCount > 0 && (
            <>
              <span style={{ color: 'var(--matgen-color-text-tertiary)' }}>{sep}</span>
              <span style={{ ...cellStyle, color: 'var(--matgen-color-primary)' }}>
                {selectedCount} {t('viewer.selectedCount')}
              </span>
            </>
          )}
          {formula && (
            <>
              <span style={{ color: 'var(--matgen-color-text-tertiary)' }}>{sep}</span>
              <span style={cellStyle}>{formula}</span>
            </>
          )}
        </>
      )}
    </div>
  );
};

export default ViewerStatusBar;
