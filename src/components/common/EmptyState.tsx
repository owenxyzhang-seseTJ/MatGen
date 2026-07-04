/**
 * MatGen — EmptyState
 *
 * Centered placeholder for empty panels, empty search results,
 * and "no project selected" type views.
 */
import React from 'react';

export interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: React.ReactNode;
}

const EmptyState: React.FC<EmptyStateProps> = ({ icon, title, description, action }) => {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        height: '100%',
        width: '100%',
        padding: 'var(--matgen-spacing-xl)',
        textAlign: 'center',
        gap: 'var(--matgen-spacing-base)',
      }}
    >
      {icon != null && (
        <div
          style={{
            fontSize: 'var(--matgen-font-size-display)',
            color: 'var(--matgen-color-text-tertiary)',
            lineHeight: 1,
          }}
        >
          {icon}
        </div>
      )}
      <div
        style={{
          fontSize: 'var(--matgen-font-size-xl)',
          color: 'var(--matgen-color-text-base)',
          fontWeight: 500,
        }}
      >
        {title}
      </div>
      {description != null && (
        <div
          style={{
            fontSize: 'var(--matgen-font-size-sm)',
            color: 'var(--matgen-color-text-secondary)',
            maxWidth: 360,
            lineHeight: 1.5,
          }}
        >
          {description}
        </div>
      )}
      {action != null && <div style={{ marginTop: 'var(--matgen-spacing-xs)' }}>{action}</div>}
    </div>
  );
};

export default EmptyState;
