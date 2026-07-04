/**
 * MatGen — MessageBubble
 *
 * Renders a single agent message (user / assistant / system) inside the
 * conversation view. Assistant messages are rendered through ReactMarkdown
 * (with remark-gfm for tables, strikethrough, etc.), so full Markdown
 * formatting — headings, blockquotes, code blocks, tables, lists —
 * is displayed correctly instead of raw symbols.
 *
 * Security:
 *   - ReactMarkdown returns a React element tree (no dangerouslySetInnerHTML).
 *   - Links are restricted to http/https via urlTransform.
 *   - HTML in the Markdown source is ignored (rehype-sanitize not needed
 *     because ReactMarkdown does not render raw HTML by default).
 *
 * All colours reference --matgen-* / --mg-* CSS variables.
 */
import React, { useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';
import type { AgentMessage } from '@/types';
import ToolCallBlock from './ToolCallBlock';
import SubAgentBlock from './SubAgentBlock';
import ReasoningBlock from './ReasoningBlock';

// ─── Custom link component (force https, new tab) ───

function MdLink({ href, children }: { href?: string; children?: React.ReactNode }) {
  const safe =
    href && /^https?:\/\//i.test(href) ? href : undefined;
  return (
    <a
      href={safe}
      target="_blank"
      rel="noopener noreferrer"
      style={{ color: 'var(--matgen-color-primary, var(--mg-primary))' }}
    >
      {children}
    </a>
  );
}

// ─── Custom code block component (no extra className) ───

function MdCodeBlock({
  className,
  children,
  ...props
}: React.HTMLAttributes<HTMLElement>) {
  const lang = className?.replace(/^language-/, '') || '';
  return (
    <pre
      className={lang ? `hljs language-${lang}` : 'hljs'}
      style={{
        margin: '8px 0',
        padding: '12px 14px',
        background: 'var(--matgen-color-bg-muted, #f0f2f5)',
        border: '1px solid var(--matgen-color-border-secondary, #e0e0e0)',
        borderRadius: 'var(--matgen-radius-sm, 6px)',
        overflowX: 'auto',
        fontSize: 'var(--matgen-font-size-sm, 12px)',
        fontFamily: 'var(--matgen-font-family-mono, monospace)',
        lineHeight: 1.6,
        whiteSpace: 'pre',
      }}
      {...props}
    >
      <code style={{ fontFamily: 'inherit', fontSize: 'inherit' }}>{children}</code>
    </pre>
  );
}

// ─── Custom inline code component ───

function MdInlineCode({
  children,
  ...props
}: React.HTMLAttributes<HTMLElement>) {
  return (
    <code
      style={{
        background: 'var(--matgen-color-bg-muted, #f0f2f5)',
        padding: '1px 5px',
        borderRadius: 'var(--matgen-radius-xs, 3px)',
        fontSize: '0.92em',
        fontFamily: 'var(--matgen-font-family-mono, monospace)',
      }}
      {...props}
    >
      {children}
    </code>
  );
}

// ─── Custom table components (apply MatGen border styles) ───

function MdTable({ children }: { children?: React.ReactNode }) {
  return (
    <div style={{ margin: '8px 0', overflowX: 'auto' }}>
      <table
        style={{
          borderCollapse: 'collapse',
          width: '100%',
          fontSize: 'var(--matgen-font-size-sm, 12px)',
          border: '1px solid var(--matgen-color-border, #e0e0e0)',
        }}
      >
        {children}
      </table>
    </div>
  );
}

function MdTh({ children }: { children?: React.ReactNode }) {
  return (
    <th
      style={{
        border: '1px solid var(--matgen-color-border, #e0e0e0)',
        padding: '4px 8px',
        background: 'var(--matgen-color-bg-muted, #f0f2f5)',
        textAlign: 'left',
        fontWeight: 600,
        color: 'var(--matgen-color-text-base, #1a1a2e)',
      }}
    >
      {children}
    </th>
  );
}

function MdTd({ children }: { children?: React.ReactNode }) {
  return (
    <td
      style={{
        border: '1px solid var(--matgen-color-border, #e0e0e0)',
        padding: '4px 8px',
        color: 'var(--matgen-color-text-base, #1a1a2e)',
      }}
    >
      {children}
    </td>
  );
}

// ─── Components passed to ReactMarkdown ───

const mdComponents = {
  a: MdLink,
  pre: MdCodeBlock,
  code: MdInlineCode,
  table: MdTable,
  th: MdTh,
  td: MdTd,
  // Remove default <article> wrapper that some versions add
  wrapper: ({ children }: { children?: React.ReactNode }) => <>{children}</>,
};

// ─── Public markdown renderer (ReactMarkdown-based) ───

function renderMarkdown(text: string, keyPrefix = 'md'): React.ReactNode {
  if (!text) return null;
  return (
    <ReactMarkdown
      key={keyPrefix}
      remarkPlugins={[remarkGfm]}
      rehypePlugins={[rehypeHighlight]}
      components={mdComponents}
      urlTransform={(url: string) =>
        /^https?:\/\//i.test(url) ? url : ''
      }
    >
      {text}
    </ReactMarkdown>
  );
}

// ─── Streaming cursor ───

const StreamingCursor: React.FC = () => (
  <span
    className="matgen-cursor-blink"
    style={{
      display: 'inline-block',
      width: 7,
      height: 14,
      marginLeft: 2,
      verticalAlign: 'text-bottom',
      background: 'var(--matgen-color-primary)',
    }}
  />
);

// ─── Component ───

export interface MessageBubbleProps {
  message: AgentMessage;
  isStreaming?: boolean;
}

const MessageBubble: React.FC<MessageBubbleProps> = React.memo(
  function MessageBubble({ message, isStreaming }) {
    const content = useMemo(() => {
      if (message.role === 'system') {
        return <span>{message.content}</span>;
      }
      // During streaming we append incrementally; renderMarkdown is fast
      // enough for incremental chunks.  For very long messages you could
      // skip re-parsing until streaming stops, but that regresses UX.
      return renderMarkdown(message.content, `msg-${message.id}`);
    }, [message.content, message.id, message.role]);

    // System message — centred grey text, no bubble chrome
    if (message.role === 'system') {
      return (
        <div
          className="matgen-msg-system"
          style={{
            display: 'flex',
            justifyContent: 'center',
            padding: '6px 12px',
            fontSize: 'var(--matgen-font-size-xs)',
            color: 'var(--matgen-color-text-tertiary)',
            textAlign: 'center',
          }}
        >
          {content}
        </div>
      );
    }

    const isUser = message.role === 'user';
    const hasToolCalls = message.toolCalls && message.toolCalls.length > 0;

    return (
      <div
        className={`mg-message-row mg-message-row-${message.role} matgen-msg-in`}
      >
        <div className={`mg-message-content ${isUser ? 'user' : 'assistant'}`}>
          {!isUser && message.reasoningContent && (
            <ReasoningBlock
              content={message.reasoningContent}
              isStreaming={message.isReasoningStreaming}
              messageId={message.id}
            />
          )}
          <span style={{ display: 'inline' }}>
            {content}
            {isStreaming && <StreamingCursor />}
          </span>
          {message.subAgents && message.subAgents.length > 0 && (
            <div className="mg-message-subagents">
              {message.subAgents.map((sa) => (
                <SubAgentBlock key={sa.callId} subAgent={sa} />
              ))}
            </div>
          )}
          {hasToolCalls && (
            <div className="mg-message-tools">
              {message.toolCalls!.map((tc) => (
                <ToolCallBlock key={tc.callId} toolCall={tc} />
              ))}
            </div>
          )}
        </div>
      </div>
    );
  },
);

export default MessageBubble;
