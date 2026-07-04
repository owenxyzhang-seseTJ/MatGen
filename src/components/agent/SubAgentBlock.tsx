/**
 * SubAgentBlock — Inline display of a dispatched sub-agent inside a message bubble.
 *
 * Polished card design with left accent bar, status badge, and smooth expand/collapse.
 */
import React, { useState } from 'react';
import { Tag } from 'antd';
import {
  LoadingOutlined,
  CheckCircleFilled,
  CloseCircleFilled,
  RightOutlined,
} from '@ant-design/icons';
import type { SubAgentInfo, SubAgentStatus } from '@/types/subagent';
import { subAgentMeta } from '@/types/subagent';

export interface SubAgentBlockProps {
  subAgent: SubAgentInfo;
}

function statusVisual(status: SubAgentStatus): { color: string; bg: string; icon: React.ReactNode; label: string } {
  switch (status) {
    case 'dispatched':
      return {
        color: '#8c8c8c', bg: 'rgba(140,140,140,0.08)',
        icon: <LoadingOutlined />, label: 'Dispatched',
      };
    case 'running':
      return {
        color: '#1677ff', bg: 'rgba(22,119,255,0.08)',
        icon: <LoadingOutlined spin />, label: 'Running',
      };
    case 'completed':
      return {
        color: '#22c55e', bg: 'rgba(34,197,94,0.08)',
        icon: <CheckCircleFilled />, label: 'Completed',
      };
    case 'failed':
      return {
        color: '#ef4444', bg: 'rgba(239,68,68,0.08)',
        icon: <CloseCircleFilled />, label: 'Failed',
      };
  }
}

function formatJson(value: unknown): string {
  if (value === undefined || value === null) return '';
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}

const SubAgentBlock: React.FC<SubAgentBlockProps> = ({ subAgent }) => {
  const [expanded, setExpanded] = useState(false);
  const meta = subAgentMeta(subAgent.name);
  const visual = statusVisual(subAgent.status);

  const hasSummary = Boolean(subAgent.summary);
  const hasResult = subAgent.result !== undefined && subAgent.result !== null;
  const hasError = Boolean(subAgent.error);
  const canExpand = hasSummary || hasResult || hasError;

  const durationLabel =
    typeof subAgent.durationMs === 'number' && subAgent.durationMs > 0
      ? `${(subAgent.durationMs / 1000).toFixed(2)}s`
      : null;

  return (
    <div
      className="matgen-subagent-block"
      style={{
        marginTop: 8,
        borderRadius: 8,
        border: `1px solid var(--matgen-color-border-secondary)`,
        borderLeft: `3px solid ${meta.color}`,
        background: '#fff',
        overflow: 'hidden',
        boxShadow: '0 1px 2px rgba(0,0,0,0.04)',
        transition: 'box-shadow 0.2s',
      }}
      onMouseEnter={(e) => { e.currentTarget.style.boxShadow = '0 2px 8px rgba(0,0,0,0.06)'; }}
      onMouseLeave={(e) => { e.currentTarget.style.boxShadow = '0 1px 2px rgba(0,0,0,0.04)'; }}
    >
      {/* ─── Header row (always visible) ─── */}
      <button
        type="button"
        onClick={() => canExpand && setExpanded((v) => !v)}
        style={{
          width: '100%',
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          padding: '8px 10px',
          background: 'transparent',
          border: 'none',
          cursor: canExpand ? 'pointer' : 'default',
          textAlign: 'left',
          transition: 'background 0.15s',
        }}
        onMouseEnter={(e) => { if (canExpand) e.currentTarget.style.background = 'rgba(0,0,0,0.015)'; }}
        onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
      >
        {/* Emoji icon */}
        <span style={{
          width: 28, height: 28, borderRadius: 6,
          background: `${meta.color}12`,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 14, flexShrink: 0,
        }}>
          {meta.emoji}
        </span>

        {/* Name + meta */}
        <span style={{ flex: 1, minWidth: 0 }}>
          <span style={{
            display: 'block',
            fontSize: 13, fontWeight: 600,
            color: 'var(--matgen-color-text-base)',
            lineHeight: 1.3,
          }}>
            {meta.label}
          </span>
          {meta.label !== subAgent.name && (
            <span style={{
              display: 'block',
              fontSize: 10, color: 'var(--matgen-color-text-tertiary)',
              fontFamily: 'var(--matgen-font-family-mono, monospace)',
            }}>
              {subAgent.name}
            </span>
          )}
        </span>

        {/* Duration */}
        {durationLabel && (
          <span style={{
            fontSize: 10, color: 'var(--matgen-color-text-quaternary)',
            fontVariantNumeric: 'tabular-nums', flexShrink: 0,
          }}>
            {durationLabel}
          </span>
        )}

        {/* Status badge */}
        <Tag
          style={{
            color: visual.color,
            background: visual.bg,
            border: `1px solid ${visual.color}22`,
            fontSize: 10, fontWeight: 600,
            marginInlineEnd: 0,
            display: 'inline-flex', alignItems: 'center', gap: 3,
            borderRadius: 4, padding: '0 6px',
            lineHeight: '20px', flexShrink: 0,
          }}
        >
          {visual.icon}
          {visual.label}
        </Tag>

        {/* Expand chevron */}
        {canExpand && (
          <RightOutlined
            style={{
              fontSize: 10,
              color: 'var(--matgen-color-text-quaternary)',
              transition: 'transform 0.25s ease',
              transform: expanded ? 'rotate(90deg)' : 'none',
              flexShrink: 0,
            }}
          />
        )}
      </button>

      {/* ─── Collapsible detail section ─── */}
      <div
        style={{
          maxHeight: expanded ? 500 : 0,
          opacity: expanded ? 1 : 0,
          overflow: 'hidden',
          transition: 'max-height 0.3s ease, opacity 0.25s ease',
        }}
      >
        {canExpand && (
          <div style={{
            padding: '0 10px 8px 41px',
            borderTop: expanded ? '1px solid var(--matgen-color-border-secondary)' : 'none',
            background: 'var(--matgen-color-bg-container)',
          }}>
            {hasSummary && (
              <div style={{ marginBottom: hasResult || hasError ? 6 : 0 }}>
                <div style={{
                  fontSize: 10, fontWeight: 600,
                  color: 'var(--matgen-color-text-tertiary)',
                  textTransform: 'uppercase', letterSpacing: '0.04em',
                  marginBottom: 2,
                }}>
                  Summary
                </div>
                <div style={{
                  fontSize: 12, color: 'var(--matgen-color-text-secondary)',
                  lineHeight: 1.5, whiteSpace: 'pre-wrap',
                }}>
                  {subAgent.summary}
                </div>
              </div>
            )}
            {hasError && (
              <div style={{ marginBottom: 6 }}>
                <div style={{
                  fontSize: 10, fontWeight: 600,
                  color: '#ef4444', marginBottom: 2,
                }}>
                  Error
                </div>
                <pre style={{
                  margin: 0, padding: 6, fontSize: 11,
                  color: '#ef4444', whiteSpace: 'pre-wrap',
                  background: 'rgba(239,68,68,0.04)',
                  borderRadius: 4,
                  lineHeight: 1.4,
                }}>
                  {subAgent.error}
                </pre>
              </div>
            )}
            {hasResult && !hasSummary && (
              <div>
                <div style={{
                  fontSize: 10, fontWeight: 600,
                  color: 'var(--matgen-color-text-tertiary)',
                  textTransform: 'uppercase', letterSpacing: '0.04em',
                  marginBottom: 2,
                }}>
                  Result
                </div>
                <pre style={{
                  margin: 0, padding: 6,
                  background: 'var(--matgen-color-bg-muted)',
                  borderRadius: 4,
                  fontSize: 11,
                  fontFamily: 'var(--matgen-font-family-mono, monospace)',
                  overflowX: 'auto',
                  maxHeight: 200,
                  lineHeight: 1.4,
                  color: 'var(--matgen-color-text-secondary)',
                }}>
                  {formatJson(subAgent.result)}
                </pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default React.memo(SubAgentBlock);
