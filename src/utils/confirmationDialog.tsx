/**
 * Codex-style confirmation dialog.
 * Uses Ant Design Modal.confirm() — a static method that creates an independent
 * React root OUTSIDE the app's rendering tree, avoiding React error #185
 * (Cannot update during render).
 *
 * When the agent requires confirmation for a high-risk tool call, the Zustand
 * store triggers this dialog instead of relying on a rendered component.
 */
import { Modal, message } from 'antd';
import { useUIStore } from '@/stores/uiStore';

function _locale(): string {
  try { return useUIStore.getState().effectiveLocale || 'en-US'; } catch { return 'en-US'; }
}
import type { ConfirmationItem, ToolCallStatus } from '@/types';
import { apiFetch } from '@/services/api';
import { applyStructureEditResult } from '@/utils/structureEdit';
import { useAgentSessionStore } from '@/stores/agentSessionStore';

let activeConfirmations = new Set<string>();

/**
 * Subscribe to the Zustand store and watch for new unhandled confirmations.
 * When a confirmation arrives, show a Codex-style modal dialog.
 */
export function watchConfirmations(): () => void {
  const unsub = useAgentSessionStore.subscribe((state, prevState) => {
    const current = (state.confirmations || []).filter((c: ConfirmationItem) => c && !c.resolvedAt);
    const previous = (prevState.confirmations || []).filter((c: ConfirmationItem) => c && !c.resolvedAt);

    if (current.length === 0) return;
    if (current.length <= previous.length) return;

    // New confirmation arrived — find which one is new
    const newItems = current.filter((c: ConfirmationItem) => !activeConfirmations.has(c.callId));
    if (newItems.length === 0) return;

    const item = newItems[0];
    activeConfirmations.add(item.callId);
    showConfirmationDialog(item);
  });

  return unsub;
}

function showConfirmationDialog(confirm: ConfirmationItem): void {
  const isHigh = confirm.riskLevel === 'high';

  const locale = _locale();
  const t = (key: string) => _t(key, locale);
  const modal = Modal.confirm({
    title: (
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <span style={{
          display: 'inline-block', width: 8, height: 8, borderRadius: '50%',
          background: isHigh ? '#f5222d' : '#faad14',
        }} />
        <span>{confirm.toolName}</span>
        <span style={{
          fontSize: 11, padding: '2px 6px', borderRadius: 4,
          background: isHigh ? '#fff1f0' : '#fffbe6',
          color: isHigh ? '#f5222d' : '#faad14',
          fontWeight: 600, marginLeft: 8,
        }}>
          {isHigh ? t('highRisk') : t('medium')}
        </span>
      </div>
    ),
    content: (
      <div style={{ marginTop: 8 }}>
        <p style={{ color: '#595959', lineHeight: 1.6, margin: 0 }}>
          {confirm.description || t('execute') + confirm.toolName + '?'}
        </p>
      </div>
    ),
    icon: null,
    width: 420,
    centered: true,
    okText: isHigh ? t('confirmHighRisk') : t('approve'),
    cancelText: t('reject'),
    okButtonProps: {
      danger: isHigh,
      style: { borderRadius: 6, fontWeight: 500 },
    },
    cancelButtonProps: {
      style: { borderRadius: 6 },
    },
    onOk: async () => {
      try {
        await resolveConfirmation(confirm.callId, 'approved');
        // Resume the paused backend loop with the confirmed tool result.
        window.dispatchEvent(new CustomEvent('matgen:confirmation-resolved', {
          detail: { callId: confirm.callId, action: 'approved' },
        }));
      } finally {
        activeConfirmations.delete(confirm.callId);
      }
    },
    onCancel: async () => {
      try {
        await resolveConfirmation(confirm.callId, 'rejected');
        window.dispatchEvent(new CustomEvent('matgen:confirmation-resolved', {
          detail: { callId: confirm.callId, action: 'rejected' },
        }));
      } finally {
        activeConfirmations.delete(confirm.callId);
      }
    },
  });
}

function _t(key: string, locale: string): string {
  if (locale.startsWith('zh')) {
    const map: Record<string, string> = {
      'approve': '允许',
      'reject': '拒绝',
      'confirmHighRisk': '确认高风险操作',
      'approveAll': '全部允许',
      'rejectAll': '全部拒绝',
      'highRisk': '高风险',
      'medium': '中等',
      'confirmTitle': '工具需要确认',
      'execute': '执行 ',
      'error': '确认失败',
    };
    return map[key] || key;
  }
  if (locale.startsWith('ja')) {
    const map: Record<string, string> = {
      'approve': '承認',
      'reject': '拒否',
      'confirmHighRisk': '高リスク操作を確認',
      'approveAll': 'すべて承認',
      'rejectAll': 'すべて拒否',
      'highRisk': '高リスク',
      'medium': '中程度',
      'confirmTitle': 'ツールの確認が必要',
      'execute': '実行 ',
      'error': '確認失敗',
    };
    return map[key] || key;
  }
  const map: Record<string, string> = {
    'approve': 'Approve',
    'reject': 'Reject',
    'confirmHighRisk': 'Confirm High Risk',
    'approveAll': 'Approve All',
    'rejectAll': 'Reject All',
    'highRisk': 'HIGH RISK',
    'medium': 'MEDIUM',
    'confirmTitle': 'Tool Requires Confirmation',
    'execute': 'Execute ',
    'error': 'Confirmation failed',
  };
  return map[key] || key;
}

async function resolveConfirmation(callId: string, action: 'approved' | 'rejected'): Promise<void> {
  try {
    const response = await apiFetch('/tools/confirm', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ call_id: callId, action }),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.detail || `confirm failed: ${response.status}`);

    const payload = body?.event?.payload ?? body;
    const store = useAgentSessionStore.getState();

    if (payload && payload.status) {
      store.updateToolCall(callId, {
        status: payload.status as ToolCallStatus,
        result: payload.result,
        error: payload.error,
        artifact: payload.artifact,
        durationMs: payload.durationMs ?? payload.duration_ms,
      });
      if (payload.artifact) store.addArtifact(payload.artifact);
      void applyStructureEditResult(payload.result);
    }

    store.resolveConfirmation(callId, action);
  } catch (error) {
    message.error(error instanceof Error ? error.message : String(error));
  }
}
