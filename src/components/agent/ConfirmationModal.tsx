/**
 * Codex-style Confirmation Modal
 *
 * A centered modal overlay that appears when the agent requests tool
 * confirmation. Uses useSyncExternalStore to safely read Zustand state
 * without triggering React error #185 (update during render).
 */
import React from 'react';
import { Button, Space, Typography, Tag, message } from 'antd';
import {
  CheckOutlined,
  CloseOutlined,
  WarningOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons';
import { useAgentSessionStore } from '@/stores/agentSessionStore';
import { useT } from '@/i18n';
import { apiFetch } from '@/services/api';
import { applyStructureEditResult } from '@/utils/structureEdit';
import type { ConfirmationItem, ToolCallStatus } from '@/types';

const { Text, Title } = Typography;

function riskDescription(level: string): string {
  if (level === 'high') return 'High Risk';
  if (level === 'medium') return 'Medium Risk';
  return 'Safe';
}

/**
 * Safely subscribe to store without triggering render-time updates.
 * Using useSyncExternalStore + getState() to avoid React error #185.
 */
function usePendingConfirmations(): ConfirmationItem[] {
  const store = useAgentSessionStore;

  const getSnapshot = React.useCallback(
    () => store.getState().confirmations.filter((item: ConfirmationItem) => item && !item.resolvedAt),
    [store],
  );

  return React.useSyncExternalStore(
    store.subscribe,
    getSnapshot,
    getSnapshot,
  );
}

const ConfirmationItemRow: React.FC<{
  confirm: ConfirmationItem;
  acting: boolean;
  onDecision: (callId: string, action: 'approved' | 'rejected') => void;
}> = ({ confirm, acting, onDecision }) => {
  const isHigh = confirm.riskLevel === 'high';

  return (
    <div
      style={{
        padding: '14px 16px',
        marginBottom: 8,
        background: isHigh
          ? 'rgba(245, 34, 45, 0.06)'
          : 'rgba(250, 173, 20, 0.06)',
        borderRadius: 10,
        borderLeft: `3px solid ${isHigh ? '#f5222d' : '#faad14'}`,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
        {isHigh ? (
          <WarningOutlined style={{ color: '#f5222d', fontSize: 16 }} />
        ) : (
          <SafetyCertificateOutlined style={{ color: '#faad14', fontSize: 16 }} />
        )}
        <Text strong>{confirm.toolName}</Text>
        <Tag color={isHigh ? 'error' : 'warning'} style={{ marginLeft: 'auto' }}>
          {riskDescription(confirm.riskLevel)}
        </Tag>
      </div>
      <Text type="secondary" style={{ fontSize: 13, display: 'block', marginBottom: 10, lineHeight: 1.5 }}>
        {confirm.description || `Execute ${confirm.toolName}?`}
      </Text>
      <Space>
        <Button
          size="small"
          type="primary"
          danger={isHigh}
          icon={<CheckOutlined />}
          loading={acting}
          onClick={() => onDecision(confirm.callId, 'approved')}
          style={{ borderRadius: 6, fontWeight: 500 }}
        >
          {isHigh ? 'Confirm High Risk' : 'Approve'}
        </Button>
        <Button
          size="small"
          icon={<CloseOutlined />}
          loading={acting}
          onClick={() => onDecision(confirm.callId, 'rejected')}
          style={{ borderRadius: 6 }}
        >
          Reject
        </Button>
      </Space>
    </div>
  );
};

const ConfirmationModal: React.FC = () => {
  const confirmations = usePendingConfirmations();
  const [actingSet, setActingSet] = React.useState<Set<string>>(() => new Set());
  const [error, setError] = React.useState<string | null>(null);
  const store = useAgentSessionStore;

  if (confirmations.length === 0) return null;

  const decide = async (callId: string, action: 'approved' | 'rejected') => {
    setActingSet((prev) => new Set(prev).add(callId));
    setError(null);
    try {
      const response = await apiFetch('/tools/confirm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ call_id: callId, action }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || `confirm failed: ${response.status}`);
      const payload = body?.event?.payload ?? body;
      if (payload && payload.status) {
        const s = store.getState();
        s.updateToolCall(callId, {
          status: payload.status as ToolCallStatus,
          result: payload.result,
          error: payload.error,
          artifact: payload.artifact,
          durationMs: payload.durationMs ?? payload.duration_ms,
        });
        if (payload.artifact) s.addArtifact(payload.artifact);
        void applyStructureEditResult(payload.result);
      }
      store.getState().resolveConfirmation(callId, action);
      window.dispatchEvent(new CustomEvent('matgen:confirmation-resolved', {
        detail: { callId, action },
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setActingSet((prev) => {
        const next = new Set(prev);
        next.delete(callId);
        return next;
      });
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 1050,
        background: 'rgba(0,0,0,0.35)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      <div
        style={{
          width: 440,
          maxHeight: '60vh',
          overflowY: 'auto',
          background: '#fff',
          borderRadius: 14,
          boxShadow: '0 12px 40px rgba(0,0,0,0.2)',
          padding: 0,
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{
          padding: '18px 20px 12px',
          borderBottom: '1px solid #f0f0f0',
        }}>
          <Title level={5} style={{ margin: 0, fontSize: 15, fontWeight: 600 }}>
            Tool Requires Confirmation ({confirmations.length})
          </Title>
        </div>

        {error && (
          <div style={{ padding: '8px 16px 0' }}>
            <Text type="danger" style={{ fontSize: 13 }}>{error}</Text>
          </div>
        )}

        <div style={{ padding: '12px 16px' }}>
          {confirmations.map((item) => (
            <ConfirmationItemRow
              key={item.callId}
              confirm={item}
              acting={actingSet.has(item.callId)}
              onDecision={(callId, action) => void decide(callId, action)}
            />
          ))}
        </div>

        <div style={{
          padding: '10px 16px 14px',
          borderTop: '1px solid #f0f0f0',
          display: 'flex',
          justifyContent: 'flex-end',
          gap: 8,
        }}>
          <Button
            size="small"
            onClick={() => confirmations.forEach((c) => void decide(c.callId, 'rejected'))}
            style={{ borderRadius: 6 }}
            disabled={actingSet.size > 0}
          >
            Reject All
          </Button>
          <Button
            size="small"
            type="primary"
            onClick={() => confirmations.forEach((c) => void decide(c.callId, 'approved'))}
            style={{ borderRadius: 6, fontWeight: 500 }}
            disabled={actingSet.size > 0}
          >
            Approve All
          </Button>
        </div>
      </div>
    </div>
  );
};

export default ConfirmationModal;
