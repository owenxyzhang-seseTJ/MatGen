/**
 * ReasoningBlock — Collapsible thinking/reasoning content block
 *
 * Features:
 *  - Collapsed by default, expandable via click
 *  - "Thinking..." breathing animation while streaming
 *  - Lightweight markdown rendering for reasoning content
 *  - Auto-scroll to bottom when expanded during streaming
 */
import React, { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import './ReasoningBlock.css';

// ─── Lightweight markdown → HTML (for reasoning content) ───

function escapeHtml(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

/** Strip script tags, event handlers, and javascript: URLs for defense-in-depth. */
function sanitizeHtml(html: string): string {
  return html
    .replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '')
    .replace(/\bon\w+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '')
    .replace(/javascript\s*:/gi, 'blocked:');
}

function renderReasoningMd(text: string): string {
  const escaped = escapeHtml(text);
  // Code blocks
  let html = escaped.replace(
    /```(\w*)\n([\s\S]*?)```/g,
    (_: string, _lang: string, code: string) =>
      `<pre style="background:#0e0e1e;padding:8px 10px;border-radius:4px;overflow-x:auto;font-size:11px;line-height:1.5;margin:6px 0;"><code>${code}</code></pre>`,
  );
  // Inline code
  html = html.replace(/`([^`]+)`/g, '<code style="background:rgba(128,128,200,0.1);padding:1px 4px;border-radius:3px;font-size:11px;">$1</code>');
  // Bold
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  // Italic
  html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');
  // Paragraphs
  html = html.split('\n\n').map((p) => `<p style="margin:4px 0;">${p.replace(/\n/g, '<br>')}</p>`).join('');
  // Defense-in-depth: strip any residual dangerous patterns
  html = sanitizeHtml(html);
  return html;
}

interface ReasoningBlockProps {
  content: string;
  isStreaming?: boolean;
  messageId: string;
}

const ReasoningBlock: React.FC<ReasoningBlockProps> = ({ content, isStreaming, messageId }) => {
  const [expanded, setExpanded] = useState(false);
  const contentRef = useRef<HTMLDivElement>(null);
  const shouldAutoScrollRef = useRef(true);

  // While streaming and expanded, auto-scroll the content area
  useEffect(() => {
    if (isStreaming && expanded && contentRef.current) {
      const el = contentRef.current;
      el.scrollTop = el.scrollHeight;
    }
  }, [content, isStreaming, expanded]);

  const toggle = useCallback(() => setExpanded((v) => !v), []);

  const rendered = useMemo(() => {
    if (!content) return '';
    return renderReasoningMd(content);
  }, [content]);

  return (
    <div className={`mg-reasoning-block ${expanded ? 'expanded' : 'collapsed'}`}>
      {/* ─── Header (always visible) ─── */}
      <button
        type="button"
        className="mg-reasoning-header"
        onClick={toggle}
        aria-expanded={expanded}
        aria-controls={`reasoning-content-${messageId}`}
      >
        <span className="mg-reasoning-icon">
          {isStreaming ? (
            <span className="mg-reasoning-spinner" aria-label="Thinking" />
          ) : (
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <path
                d="M8 1.5a2.5 2.5 0 00-2.5 2.5c0 1.5 1 2.5 2.5 4 .5-.7 1.5-1.5 1.5-2.5A2.5 2.5 0 008 1.5z"
                fill="currentColor"
              />
              <circle cx="8" cy="12" r="2.5" stroke="currentColor" strokeWidth="1.2" fill="none" />
            </svg>
          )}
        </span>
        <span className="mg-reasoning-label">
          {isStreaming ? (
            <span className="mg-reasoning-breathing">
              {'Thinking...'}
              <span className="mg-reasoning-dots">
                <span>.</span><span>.</span><span>.</span>
              </span>
            </span>
          ) : (
            `View thinking (${content.trim().split(/\s+/).length} words)`
          )}
        </span>
        <svg
          className={`mg-reasoning-chevron ${expanded ? 'rotated' : ''}`}
          width="12"
          height="12"
          viewBox="0 0 12 12"
          fill="none"
          aria-hidden="true"
        >
          <path d="M3 4.5L6 7.5L9 4.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>

      {/* ─── Collapsible content ─── */}
      <div
        id={`reasoning-content-${messageId}`}
        ref={contentRef}
        className="mg-reasoning-content"
        style={{ display: expanded ? 'block' : 'none' }}
      >
        <div
          className="mg-reasoning-markdown"
          dangerouslySetInnerHTML={{ __html: rendered }}
        />
        {isStreaming && (
          <span className="mg-reasoning-cursor" aria-label="Streaming" />
        )}
      </div>
    </div>
  );
};

export default ReasoningBlock;
