/**
 * Codex-style confirmation dialog.
 * Uses Ant Design Modal.confirm() — a static method that creates an independent
 * React root OUTSIDE the app's rendering tree, avoiding React error #185
 * (Cannot update during render).
 *
 * When the agent requires confirmation for a high-risk tool call, the Zustand
 * store triggers this dialog instead of relying on a rendered component.
 */
import { Modal } from 'antd';
import { useUIStore } from '@/stores/uiStore';

function _locale(): string {
  try { return useUIStore.getState().effectiveLocale || 'en-US'; } catch { return 'en-US'; }
}
import type { ConfirmationItem } from '@/types';
import { resolveTurnConfirmation } from '@/services/agentTransport';
import { useAgentSessionStore } from '@/stores/agentSessionStore';

let activeConfirmation: string | null = null;

function showNextConfirmation(): void {
  if (activeConfirmation) return;
  const item = useAgentSessionStore.getState().confirmations.find((confirmation) => !confirmation.resolvedAt);
  if (!item) return;
  activeConfirmation = item.callId;
  showConfirmationDialog(item);
}

/**
 * Subscribe to the Zustand store and watch for new unhandled confirmations.
 * When a confirmation arrives, show a Codex-style modal dialog.
 */
export function watchConfirmations(): () => void {
  const unsub = useAgentSessionStore.subscribe((state, prev) => {
    if (state.confirmations !== prev.confirmations) queueMicrotask(showNextConfirmation);
  });
  queueMicrotask(showNextConfirmation);

  return unsub;
}

function showConfirmationDialog(confirm: ConfirmationItem): void {
  const isHigh = confirm.riskLevel === 'high' || confirm.riskLevel === 'unknown';

  const locale = _locale();
  const t = (key: string) => _t(key, locale);
  const decide = async (action: 'approved' | 'rejected') => {
    await resolveConfirmation(confirm, action);
    window.dispatchEvent(new CustomEvent('matgen:confirmation-resolved', {
      detail: { callId: confirm.callId, action },
    }));
    activeConfirmation = null;
    queueMicrotask(showNextConfirmation);
  };
  Modal.confirm({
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
    onOk: () => decide('approved'),
    onCancel: () => decide('rejected'),
  });
}

function _t(key: string, locale: string): string {
  if (locale.startsWith('zh')) {
    const map: Record<string, string> = {
      'approve': '允许',
      'reject': '拒绝',
      'confirmHighRisk': '确认高风险操作',
      'highRisk': '高风险',
      'medium': '中等',
      'execute': '执行 ',
    };
    return map[key] || key;
  }
  if (locale.startsWith('ja')) {
    const map: Record<string, string> = {
      'approve': '承認',
      'reject': '拒否',
      'confirmHighRisk': '高リスク操作を確認',
      'highRisk': '高リスク',
      'medium': '中程度',
      'execute': '実行 ',
    };
    return map[key] || key;
  }
  const map: Record<string, string> = {
    'approve': 'Approve',
    'reject': 'Reject',
    'confirmHighRisk': 'Confirm High Risk',
    'highRisk': 'HIGH RISK',
    'medium': 'MEDIUM',
    'execute': 'Execute ',
  };
  return map[key] || key;
}

async function resolveConfirmation(confirm: ConfirmationItem, action: 'approved' | 'rejected'): Promise<void> {
  const store = useAgentSessionStore.getState();
  const sessionId = confirm.sessionId || store.sessionId;
  const turnId = confirm.turnId || store.activeTurnId;
  if (!sessionId || !turnId) throw new Error('Confirmation is not attached to an active Agent turn');
  await resolveTurnConfirmation({
    sessionId, turnId, callId: confirm.callId,
    decision: action === 'approved' ? 'approve' : 'reject',
  });
  store.resolveConfirmation(confirm.callId, action);
}
