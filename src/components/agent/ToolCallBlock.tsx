/**
 * MatGen — ToolCallBlock
 *
 * Renders a single tool call inside an agent message bubble.
 * Shows: tool name, status icon, duration, risk tag, and a collapsible
 * section for parameters and results (JSON-formatted in <pre>).
 *
 * Status color mapping:
 *   pending / preparing          → tertiary (grey)
 *   waiting_confirmation         → warning (orange)
 *   running                      → primary (blue)
 *   completed                    → success (green)
 *   failed                       → error (red)
 *   rejected                     → tertiary (grey)
 *
 * All colors reference --matgen-* CSS variables. No hardcoded hex.
 */
import React, { useState } from 'react';
import { Tag, Tooltip } from 'antd';
import {
  LoadingOutlined,
  CheckCircleFilled,
  CloseCircleFilled,
  ExclamationCircleFilled,
  ClockCircleOutlined,
  MinusCircleFilled,
  RightOutlined,
} from '@ant-design/icons';
import type { ToolCallInfo, ToolCallStatus, RiskLevel } from '@/types';
import { useT } from '@/i18n';
import type { I18nKey } from '@/i18n/types';

export interface ToolCallBlockProps {
  toolCall: ToolCallInfo;
}

// ─── Status → visual mapping ───

interface StatusVisual {
  color: string;
  background: string;
  border: string;
  icon: React.ReactNode;
  labelKey: I18nKey;
}

function useStatusVisual(status: ToolCallStatus): StatusVisual {
  const t = useT();
  const base: Record<ToolCallStatus, StatusVisual> = {
    pending: {
      color: 'var(--matgen-color-text-tertiary)',
      background: 'var(--matgen-color-bg-muted)',
      border: 'var(--matgen-color-border-secondary)',
      icon: <ClockCircleOutlined />,
      labelKey: 'agent.pending',
    },
    preparing: {
      color: 'var(--matgen-color-text-tertiary)',
      background: 'var(--matgen-color-bg-muted)',
      border: 'var(--matgen-color-border-secondary)',
      icon: <ClockCircleOutlined />,
      labelKey: 'agent.preparing',
    },
    waiting_confirmation: {
      color: 'var(--matgen-color-warning)',
      background: 'var(--matgen-color-bg-warning-soft)',
      border: 'var(--matgen-color-warning)',
      icon: <ExclamationCircleFilled />,
      labelKey: 'agent.waitingConfirmation',
    },
    running: {
      color: 'var(--matgen-color-primary)',
      background: 'var(--matgen-color-bg-primary-soft)',
      border: 'var(--matgen-color-primary)',
      icon: <LoadingOutlined />,
      labelKey: 'agent.running',
    },
    completed: {
      color: 'var(--matgen-color-success)',
      background: 'var(--matgen-color-bg-success-soft)',
      border: 'var(--matgen-color-success)',
      icon: <CheckCircleFilled />,
      labelKey: 'agent.completed',
    },
    failed: {
      color: 'var(--matgen-color-error)',
      background: 'var(--matgen-color-bg-error-soft)',
      border: 'var(--matgen-color-error)',
      icon: <CloseCircleFilled />,
      labelKey: 'agent.failed',
    },
    rejected: {
      color: 'var(--matgen-color-text-tertiary)',
      background: 'var(--matgen-color-bg-muted)',
      border: 'var(--matgen-color-border-secondary)',
      icon: <MinusCircleFilled />,
      labelKey: 'agent.rejected',
    },
  };
  return base[status];
}

// ─── RiskTag ───

interface RiskTagProps {
  level: RiskLevel;
}

const RiskTag: React.FC<RiskTagProps> = ({ level }) => {
  const t = useT();
  if (level === 'safe') return null;
  const isHigh = level === 'high';
  const color = isHigh ? 'var(--matgen-color-error)' : 'var(--matgen-color-warning)';
  const background = isHigh
    ? 'var(--matgen-color-bg-error-soft)'
    : 'var(--matgen-color-bg-warning-soft)';
  return (
    <Tag
      style={{
        color,
        background,
        border: `1px solid ${color}`,
        fontSize: 'var(--matgen-font-size-xs)',
        fontWeight: 600,
        marginInlineEnd: 0,
        textTransform: 'uppercase',
        letterSpacing: '0.04em',
      }}
    >
      {isHigh ? t('agent.risk.high') : t('agent.risk.medium')}
    </Tag>
  );
};

// ─── JSON viewer ───

function formatJson(value: unknown): string {
  if (value === undefined || value === null) return '';
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}

// ─── ToolCallBlock ───

const ToolCallBlock: React.FC<ToolCallBlockProps> = ({ toolCall }) => {
  const t = useT();
  const [expanded, setExpanded] = useState(false);
  const visual = useStatusVisual(toolCall.status);

  const hasParams = toolCall.params && Object.keys(toolCall.params).length > 0;
  const hasResult = toolCall.result !== undefined && toolCall.result !== null;
  const hasError = Boolean(toolCall.error);
  const canExpand = hasParams || hasResult || hasError;

  const durationLabel =
    typeof toolCall.durationMs === 'number' && toolCall.durationMs > 0
      ? `${(toolCall.durationMs / 1000).toFixed(2)}s`
      : null;

  return (
    <div
      className="matgen-tool-call-block"
      style={{
        marginTop: 8,
        borderRadius: 'var(--matgen-radius-sm)',
        border: `1px solid ${visual.border}`,
        background: visual.background,
        overflow: 'hidden',
      }}
    >
      {/* Header row */}
      <div
        className="matgen-tool-call-header"
        onClick={() => canExpand && setExpanded((v) => !v)}
        role={canExpand ? 'button' : undefined}
        tabIndex={canExpand ? 0 : undefined}
        onKeyDown={(e) => {
          if (canExpand && (e.key === 'Enter' || e.key === ' ')) {
            e.preventDefault();
            setExpanded((v) => !v);
          }
        }}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          padding: '6px 10px',
          cursor: canExpand ? 'pointer' : 'default',
          userSelect: 'none',
        }}
      >
        {canExpand && (
          <RightOutlined
            style={{
              fontSize: '10px',
              color: 'var(--matgen-color-text-tertiary)',
              transition: 'transform 0.15s ease',
              transform: expanded ? 'rotate(90deg)' : 'rotate(0deg)',
            }}
          />
        )}
        <span style={{ color: visual.color, display: 'inline-flex', alignItems: 'center' }}>
          {visual.icon}
        </span>
        <span
          className="matgen-tool-call-name"
          style={{
            fontSize: 'var(--matgen-font-size-sm)',
            fontWeight: 600,
            color: 'var(--matgen-color-text-base)',
            fontFamily: 'var(--matgen-font-family-mono)',
          }}
        >
          {toolCall.toolName}
        </span>
        <span
          className="matgen-tool-call-status"
          style={{
            fontSize: 'var(--matgen-font-size-xs)',
            color: visual.color,
            fontWeight: 500,
          }}
        >
          {t(visual.labelKey)}
        </span>
        {durationLabel && (
          <span
            style={{
              fontSize: 'var(--matgen-font-size-xs)',
              color: 'var(--matgen-color-text-tertiary)',
              marginLeft: 'auto',
            }}
          >
            {durationLabel}
          </span>
        )}
        <div style={{ marginLeft: durationLabel ? 8 : 'auto' }}>
          <RiskTag level={toolCall.riskLevel} />
        </div>
      </div>

      {/* Confirmation notice */}
      {toolCall.requiresConfirmation && toolCall.status === 'waiting_confirmation' && (
        <div
          style={{
            padding: '4px 10px 6px',
            fontSize: 'var(--matgen-font-size-xs)',
            color: 'var(--matgen-color-warning)',
            background: 'var(--matgen-color-bg-warning-soft)',
            borderTop: '1px solid var(--matgen-color-border-secondary)',
          }}
        >
          {t('agent.requiresConfirmation')}
        </div>
      )}

      {/* Expandable detail */}
      {canExpand && expanded && (
        <div
          style={{
            padding: '8px 10px',
            background: 'var(--matgen-color-bg-container)',
            borderTop: `1px solid ${visual.border}`,
            display: 'flex',
            flexDirection: 'column',
            gap: 8,
          }}
        >
          {hasParams && (
            <div>
              <div
                style={{
                  fontSize: 'var(--matgen-font-size-xs)',
                  color: 'var(--matgen-color-text-tertiary)',
                  marginBottom: 4,
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                }}
              >
                {t('agent.tool.params')}
              </div>
              <pre
                style={{
                  margin: 0,
                  padding: 8,
                  background: 'var(--matgen-color-bg-muted)',
                  border: '1px solid var(--matgen-color-border-secondary)',
                  borderRadius: 'var(--matgen-radius-xs)',
                  fontSize: 'var(--matgen-font-size-xs)',
                  fontFamily: 'var(--matgen-font-family-mono)',
                  overflowX: 'auto',
                }}
              >
                {formatJson(toolCall.params)}
              </pre>
            </div>
          )}
          {hasError && (
            <div>
              <div
                style={{
                  fontSize: 'var(--matgen-font-size-xs)',
                  color: 'var(--matgen-color-error)',
                  marginBottom: 4,
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                }}
              >
                {t('agent.tool.error')}
              </div>
              <pre
                style={{
                  margin: 0,
                  padding: 8,
                  background: 'var(--matgen-color-bg-error-soft)',
                  border: '1px solid var(--matgen-color-error)',
                  borderRadius: 'var(--matgen-radius-xs)',
                  fontSize: 'var(--matgen-font-size-xs)',
                  fontFamily: 'var(--matgen-font-family-mono)',
                  color: 'var(--matgen-color-error)',
                  overflowX: 'auto',
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                }}
              >
                {toolCall.error}
              </pre>
            </div>
          )}
          {hasResult && !hasError && (
            <>
              {/* Special rendering for web_search results */}
              {toolCall.toolName === 'web_search' && <WebSearchResult result={toolCall.result} />}
              {/* Generic JSON result for all other tools */}
              {toolCall.toolName !== 'web_search' && (
                <div>
                  <div
                    style={{
                      fontSize: 'var(--matgen-font-size-xs)',
                      color: 'var(--matgen-color-text-tertiary)',
                      marginBottom: 4,
                      textTransform: 'uppercase',
                      letterSpacing: '0.04em',
                    }}
                  >
                    {t('agent.tool.result')}
                  </div>
                  <pre
                    style={{
                      margin: 0,
                      padding: 8,
                      background: 'var(--matgen-color-bg-muted)',
                      border: '1px solid var(--matgen-color-border-secondary)',
                      borderRadius: 'var(--matgen-radius-xs)',
                      fontSize: 'var(--matgen-font-size-xs)',
                      fontFamily: 'var(--matgen-font-family-mono)',
                      overflowX: 'auto',
                      maxHeight: 280,
                    }}
                  >
                    {formatJson(toolCall.result)}
                  </pre>
                </div>
              )}
            </>
          )}
          {toolCall.artifact && (
            <div>
              {(toolCall.artifact.type === 'png' || toolCall.artifact.type === 'image' || toolCall.artifact.type === 'jpg') && toolCall.artifact.content && (
                <div style={{ marginBottom: 8, textAlign: 'center' }}>
                  <img
                    src={toolCall.artifact.content.startsWith('data:') ? toolCall.artifact.content : `data:image/png;base64,${toolCall.artifact.content}`}
                    alt={toolCall.artifact.name}
                    style={{ maxWidth: '100%', maxHeight: 400, borderRadius: 8, border: '1px solid var(--matgen-color-border-secondary)' }}
                  />
                </div>
              )}
              <Tooltip title={toolCall.artifact.path}>
                <div
                  style={{
                    fontSize: 'var(--matgen-font-size-xs)',
                    color: 'var(--matgen-color-text-secondary)',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 6,
                  }}
                >
                  <CheckCircleFilled style={{ color: 'var(--matgen-color-success)' }} />
                  <span>
                    {t('agent.tool.artifact')}: <strong>{toolCall.artifact.name}</strong>
                  </span>
                </div>
              </Tooltip>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

// ─── Web Search Result Renderer ───

/**
 * Renders web_search tool results as a list of clickable link cards.
 * Extracts `results` array from the tool result data.
 */
const WebSearchResult: React.FC<{ result: unknown }> = ({ result }) => {
  const t = useT();
  let results: Array<{ title?: string; url?: string; snippet?: string }> = [];

  if (typeof result === 'object' && result !== null) {
    const r = result as Record<string, unknown>;
    if (Array.isArray(r.results)) {
      results = r.results as Array<{ title?: string; url?: string; snippet?: string }>;
    } else if (Array.isArray(r.data)) {
      results = r.data as Array<{ title?: string; url?: string; snippet?: string }>;
    }
  }

  if (!results.length) {
    return (
      <pre
        style={{
          margin: 0,
          padding: 8,
          background: 'var(--matgen-color-bg-muted)',
          border: '1px solid var(--matgen-color-border-secondary)',
          borderRadius: 'var(--matgen-radius-xs)',
          fontSize: 'var(--matgen-font-size-xs)',
          fontFamily: 'var(--matgen-font-family-mono)',
          overflowX: 'auto',
          maxHeight: 280,
        }}
      >
        {formatJson(result)}
      </pre>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      <div
        style={{
          fontSize: 'var(--matgen-font-size-xs)',
          color: 'var(--matgen-color-text-tertiary)',
          textTransform: 'uppercase',
          letterSpacing: '0.04em',
        }}
      >
        {t('agent.tool.searchResults', { n: String(results.length) })}
      </div>
      {results.map((item, idx) => (
        <a
          key={`search-result-${idx}`}
          href={item.url || '#'}
          target="_blank"
          rel="noopener noreferrer"
          style={{
            display: 'block',
            padding: '8px 10px',
            background: 'var(--matgen-color-bg-container)',
            border: '1px solid var(--matgen-color-border-secondary)',
            borderRadius: 'var(--matgen-radius-sm)',
            textDecoration: 'none',
            color: 'var(--matgen-color-text-base)',
            transition: 'border-color 0.15s, background 0.15s',
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.borderColor = 'var(--matgen-color-primary)';
            e.currentTarget.style.background = 'var(--matgen-color-bg-primary-soft)';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.borderColor = 'var(--matgen-color-border-secondary)';
            e.currentTarget.style.background = 'var(--matgen-color-bg-container)';
          }}
        >
          <div
            style={{
              fontSize: 'var(--matgen-font-size-sm)',
              fontWeight: 600,
              color: 'var(--matgen-color-primary)',
              marginBottom: 2,
            }}
          >
            {item.title || t('agent.tool.noTitle')}
          </div>
          {item.url && (
            <div
              style={{
                fontSize: 'var(--matgen-font-size-xs)',
                color: 'var(--matgen-color-text-tertiary)',
                marginBottom: 4,
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap',
              }}
            >
              {item.url}
            </div>
          )}
          {item.snippet && (
            <div
              style={{
                fontSize: 'var(--matgen-font-size-xs)',
                color: 'var(--matgen-color-text-secondary)',
                lineHeight: 1.5,
              }}
            >
              {item.snippet}
            </div>
          )}
        </a>
      ))}
    </div>
  );
};

export default ToolCallBlock;
