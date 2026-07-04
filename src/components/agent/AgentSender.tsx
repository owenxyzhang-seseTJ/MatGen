/**
 * MatGen — AgentSender (Codex-style)
 *
 * 参考 OpenAI Codex 输入框设计：
 * - 大圆角输入容器，选项栏在底部内侧
 * - 左侧：工具/访问权限
 * - 右侧：模型名 + 推理强度 + 下拉箭头 | 麦克风 | 发送按钮
 * - 点击强度/模型区域 → 右上角弹出选择面板（推理强度 + 模型切换合一）
 */
import React, { useState, useCallback, useRef, useEffect } from 'react';
import { message } from 'antd';
import { Sender } from '@ant-design/x';
import { useT } from '@/i18n';
import { apiUrl } from '@/services/api';
import { useProjectStore } from '@/stores/projectStore';

export type ThinkingIntensity = 'off' | 'low' | 'medium' | 'high' | 'ultra';

export interface AgentSenderOptions {
  thinking: boolean;
  thinkingIntensity: ThinkingIntensity;
  webSearch: boolean;
  model?: string;
}

interface AgentSenderProps {
  loading?: boolean;
  onSend: (text: string, options: AgentSenderOptions) => void;
  onStop?: () => void;
  onPromptClick?: (text: string) => void;
  availableModels?: string[];
  selectedModel?: string;
  onModelChange?: (model: string) => void;
}

/* ── SVG Icons ── */

const PlusIcon: React.FC<{ size?: number; color?: string }> = ({ size = 16, color }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round">
    <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
  </svg>
);

const ShieldIcon: React.FC<{ size?: number; color?: string }> = ({ size = 14, color }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
  </svg>
);

const GlobeIcon: React.FC<{ size?: number; color?: string }> = ({ size = 14, color }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="12" cy="12" r="10" />
    <path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10A15.3 15.3 0 0 1 12 2z" />
  </svg>
);

const ChevronDownIcon: React.FC<{ size?: number; color?: string }> = ({ size = 14, color = 'currentColor' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="6 9 12 15 18 9" />
  </svg>
);

const CheckIcon: React.FC<{ size?: number; color?: string }> = ({ size = 16, color = 'currentColor' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="20 6 9 17 4 12" />
  </svg>
);

const ChevronRightIcon: React.FC<{ size?: number; color?: string }> = ({ size = 16, color = 'currentColor' }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="9 18 15 12 9 6" />
  </svg>
);

const MicIcon: React.FC<{ size?: number; color?: string }> = ({ size = 18, color }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <rect x="9" y="1" width="6" height="12" rx="3" /><path d="M19 10v1a7 7 0 0 1-14 0v-1" /><line x1="12" y1="19" x2="12" y2="23" />
  </svg>
);

const SendIcon: React.FC<{ size?: number }> = ({ size = 18 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor">
    <path d="M3.4 20.2l17.2-7.7c.7-.3.7-1.4 0-1.7L3.4 3.1c-.7-.3-1.4.4-1.2 1.1l2.1 7.8-2.1 7.8c-.2.7.5 1.4 1.2 1.1z" />
  </svg>
);

/* ── Colors ── */

const C = {
  border: 'var(--matgen-color-border, #d1d5db)',
  borderFocus: 'var(--matgen-color-primary, #4a90d9)',
  bg: 'var(--matgen-color-bg-container, #ffffff)',
  bgElevated: 'var(--matgen-color-bg-elevated, #ffffff)',
  bgMuted: 'var(--matgen-color-bg-muted, #f3f4f6)',
  text: 'var(--matgen-color-text-base, #1f2937)',
  textSec: 'var(--matgen-color-text-secondary, #6b7280)',
  textTer: 'var(--matgen-color-text-tertiary, #9ca3af)',
  primary: 'var(--matgen-color-primary, #4a90d9)',
  primaryBg: 'rgba(74,144,217,0.08)',
  warning: '#d97706',
  warningLight: '#fef3c7',
  success: '#22c55e',
  radius: 16,
} as const;

/* ── SearchIcon (magnifying glass) ── */
const SearchIcon: React.FC<{ size?: number; color?: string }> = ({ size = 14, color }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="11" cy="11" r="8" />
    <line x1="21" y1="21" x2="16.65" y2="16.65" />
  </svg>
);

/* ── Intensity label keys ── */
const intensityLabelKeys: Record<Exclude<ThinkingIntensity, 'off'>, 'agent.sender.thinkingLow' | 'agent.sender.thinkingMedium' | 'agent.sender.thinkingHigh' | 'agent.sender.thinkingUltra'> = {
  low: 'agent.sender.thinkingLow',
  medium: 'agent.sender.thinkingMedium',
  high: 'agent.sender.thinkingHigh',
  ultra: 'agent.sender.thinkingUltra',
};

/* ── Combined Settings Popup (推理 + 模型) ── */
const SettingsPopup: React.FC<{
  intensity: ThinkingIntensity;
  onIntensityChange: (v: ThinkingIntensity) => void;
  models: string[];
  currentModel: string;
  onModelSelect: (m: string) => void;
  onClose: () => void;
  anchorRef: React.RefObject<HTMLButtonElement>;
}> = ({ intensity, onIntensityChange, models, currentModel, onModelSelect, onClose, anchorRef }) => {
  const t = useT();
  const ref = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ bottom: number; left: number; width: number } | null>(null);

  // Compute fixed position based on anchor element
  // Popup shows ABOVE the anchor: use bottom=viewportHeight - anchorTop, left=anchorRight - popupWidth
  const updatePos = useCallback(() => {
    const el = anchorRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const vh = window.innerHeight;
    setPos({
      bottom: vh - rect.top + 6,   // 6px gap above anchor
      left: rect.right - 220,        // align right edge (popup ~220px wide)
      width: 220,
    });
  }, [anchorRef]);

  useEffect(() => {
    updatePos();
    window.addEventListener('resize', updatePos);
    window.addEventListener('scroll', updatePos, true);
    return () => {
      window.removeEventListener('resize', updatePos);
      window.removeEventListener('scroll', updatePos, true);
    };
  }, [updatePos]);

  // Close on outside click
  useEffect(() => {
    const h = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node) && !anchorRef.current?.contains(e.target as Node)) {
        onClose();
      }
    };
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, [onClose, anchorRef]);

  const levels: Exclude<ThinkingIntensity, 'off'>[] = ['low', 'medium', 'high', 'ultra'];

  const rowStyle = (active?: boolean): React.CSSProperties => ({
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
    padding: '8px 14px',
    cursor: 'pointer',
    background: active ? C.primaryBg : 'transparent',
    color: active ? C.primary : C.text,
    fontWeight: active ? 600 : 400,
    fontSize: 13,
    fontFamily: 'inherit',
    border: 'none',
    width: '100%',
    textAlign: 'left' as const,
    lineHeight: '1.4',
    transition: 'background 0.1s',
  });

  if (!pos) return null;

  return (
    <div ref={ref}
      style={{
        position: 'fixed',
        bottom: pos.bottom,
        left: pos.left,
        background: C.bgElevated,
        border: `1px solid ${C.border}`,
        borderRadius: 12,
        boxShadow: '0 8px 32px rgba(0,0,0,0.12), 0 0 0 1px rgba(0,0,0,0.04)',
        zIndex: 9999,
        width: pos.width,
        overflow: 'hidden',
        animation: 'mg-popup-in 0.15s ease both',
      }}
    >
      {/* Header */}
      <div style={{
        padding: '8px 14px 4px',
        fontSize: 11,
        fontWeight: 600,
        color: C.textTer,
        textTransform: 'uppercase' as const,
        letterSpacing: '0.05em',
      }}>
        {t('agent.sender.thinking')}
      </div>

      {/* Intensity rows */}
      {levels.map((lv) => (
        <button key={lv} type="button" className="matgen-btn-hover"
          onClick={() => { onIntensityChange(lv); }}
          style={rowStyle(intensity === lv)}
        >
          <span>{t(intensityLabelKeys[lv])}</span>
          {intensity === lv && <CheckIcon size={15} />}
        </button>
      ))}

      {/* Divider */}
      <div style={{ height: 1, background: C.border, margin: '4px 0' }} />

      {/* Model row */}
      <button type="button" className="matgen-btn-hover"
        onClick={() => {} /* could open nested menu */ }
        style={{ ...rowStyle(false), color: C.textSec, fontWeight: 400 }}
      >
        <span>{currentModel || t('agent.sender.model')}</span>
        <ChevronRightIcon size={15} color={C.textTer} />
      </button>

      {/* Model list (if multiple models) */}
      {models.length > 1 && (
        <>
          <div style={{ height: 1, background: C.border, margin: '4px 0' }} />
          <div style={{ padding: '4px 14px 8px', maxHeight: 160, overflowY: 'auto' }}>
            {models.map((m) => {
              const active = m === currentModel;
              return (
                <button key={m} type="button" className="matgen-btn-hover"
                  onClick={() => onModelSelect(m)}
                  style={rowStyle(active)}
                >
                  <span style={{ fontSize: 12, overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: 150 }}>{m}</span>
                  {active && <CheckIcon size={13} />}
                </button>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
};

/* ── Component ── */

const AgentSender: React.FC<AgentSenderProps> = ({
  loading,
  onSend,
  onStop,
  onPromptClick,
  availableModels = [],
  selectedModel = '',
  onModelChange,
}) => {
  const t = useT();
  const [value, setValue] = useState('');
  const [thinkingIntensity, setThinkingIntensity] = useState<ThinkingIntensity>('low');
  const [webSearch, setWebSearch] = useState(false);
  const [searchPulse, setSearchPulse] = useState(false);
  const searchPulseTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const settingsAnchorRef = useRef<HTMLButtonElement>(null);
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const [selectedSkill, setSelectedSkill] = useState<string>('general');
  const structureLoaded = Boolean(useProjectStore((s) => s.currentStructure?.structureId));
  const [uploadingFile, setUploadingFile] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const isThinking = thinkingIntensity !== 'off';

  /* ─── Voice recording ─── */
  const startRecording = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm;codecs=opus' });
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];
      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      mediaRecorder.onstop = async () => {
        // Stop all tracks
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
        if (blob.size === 0) return;
        setTranscribing(true);
        try {
          const formData = new FormData();
          formData.append('file', blob, 'recording.webm');
          const resp = await fetch(apiUrl('/audio/transcribe'), { method: 'POST', body: formData });
          if (!resp.ok) {
            const err = await resp.json().catch(() => ({ detail: resp.statusText }));
            console.error('ASR error:', err);
            return;
          }
          const data = await resp.json();
          if (data.text) {
            setValue((prev) => (prev ? prev + data.text : data.text));
          }
        } catch (err) {
          console.error('ASR request failed:', err);
        } finally {
          setTranscribing(false);
        }
      };
      mediaRecorder.start();
      setRecording(true);
    } catch (err) {
      console.error('Failed to start recording:', err);
    }
  }, []);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setRecording(false);
  }, []);

  const toggleRecording = useCallback(() => {
    if (recording) {
      stopRecording();
    } else {
      startRecording();
    }
  }, [recording, startRecording, stopRecording]);

  const handleFileChange = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingFile(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const resp = await fetch(apiUrl('/literature/import'), {
        method: 'POST',
        body: formData,
      });
      const data = await resp.json();
      if (resp.ok) {
        message.success('PDF imported: ' + (data.title || data.filename || ''));
      } else {
        message.error(data.detail || 'Failed to import PDF');
      }
    } catch (err: any) {
      message.error(err.message || 'Failed to import PDF');
    } finally {
      setUploadingFile(false);
      if (e.target) e.target.value = '';
    }
  }, []);

  // Modify handleSubmit to prepend skill slash
  const handleSubmitWithSkill = useCallback((msg: string) => {
    const trimmed = msg.trim();
    if (!trimmed || loading) return;
    let finalMsg = trimmed;
    if (selectedSkill !== 'general') {
      // Only prepend slash if user didn't type it themselves
      if (!trimmed.startsWith('/')) {
        const skillSlash: Record<string, string> = {
          plan: '/plan',
          research: '/research',
          raspa: '/raspa',
          vasp: '/vasp',
          hpc: '/hpc',
          literature: '/literature',
          cif_edit: '/cif-edit',
        };
        const prefix = skillSlash[selectedSkill] || '';
        if (prefix) finalMsg = prefix + ' ' + trimmed;
      }
    }
    onSend(finalMsg, {
      thinking: isThinking,
      thinkingIntensity: isThinking ? thinkingIntensity : 'off',
      webSearch,
      model: selectedModel,
    });
    setValue('');
  }, [loading, isThinking, thinkingIntensity, webSearch, selectedModel, selectedSkill, onSend]);

  const handleSubmit = useCallback((msg: string) => {
    const trimmed = msg.trim();
    if (!trimmed || loading) return;
    onSend(trimmed, {
      thinking: isThinking,
      thinkingIntensity: isThinking ? thinkingIntensity : 'off',
      webSearch,
      model: selectedModel,
    });
    setValue('');
  }, [loading, isThinking, thinkingIntensity, webSearch, selectedModel, onSend]);

  const handleStop = useCallback(() => onStop?.(), [onStop]);

  /* Dynamic suggestions — auto-recommended based on context, no boxes */
  const suggestions = React.useMemo(() => {
    const items: Array<{ k: string; label: string; text: string }> = [];
    if (structureLoaded) {
      items.push({ k: 'raspa', label: 'N₂ Isotherm', text: '/raspa Run N2 adsorption at 77K' });
      items.push({ k: 'vasp', label: 'Adsorption Energy', text: '/vasp Calculate adsorption energy' });
    }
    items.push({ k: 'literature', label: 'Search Papers', text: '/literature Search papers about my material' });
    items.push({ k: 'research', label: 'Research Mode', text: '/research Explore optimization strategies' });
    items.push({ k: 'plan', label: 'Plan Workflow', text: '/plan Plan a computation workflow' });
    items.push({ k: 'analyze', label: 'Analyze Structure', text: 'Analyze the current structure' });
    return items;
  }, [structureLoaded]);

  return (
    <div style={{ flexShrink: 0, display: 'flex', flexDirection: 'column', gap: 6, padding: '0 0 8px' }}>
      {/* Dynamic suggestions — auto-recommended, no borders */}
      {!loading && suggestions.length > 0 && (
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', paddingLeft: 4 }}>
          {suggestions.map((s) => (
            <span key={s.k}
              onClick={() => onPromptClick?.(s.text)}
              style={{
                color: 'var(--matgen-color-text-tertiary)',
                fontSize: 12, cursor: 'pointer',
                fontFamily: 'inherit',
                transition: 'color 0.15s',
                border: 'none', background: 'none', padding: '2px 0',
              }}
              onMouseEnter={(e) => { e.currentTarget.style.color = 'var(--matgen-color-primary)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.color = 'var(--matgen-color-text-tertiary)'; }}
            >
              {s.label}
              <span style={{ margin: '0 3px', color: 'var(--matgen-color-border)' }}>/</span>
            </span>
          ))}
        </div>
      )}

      {/* ── Main input container (large, like Codex) ── */}
      <div style={{ position: 'relative' }}>
        <div style={{
          background: C.bgElevated,
          border: `1.5px solid ${C.border}`,
          borderRadius: C.radius,
          overflow: 'visible',
          transition: 'border-color 0.2s, box-shadow 0.2s',
          minHeight: 56,
        }}>
          {/* Textarea */}
          <Sender value={value} onChange={setValue} onSubmit={handleSubmitWithSkill}
            onCancel={handleStop} loading={loading} submitType="enter"
            placeholder={t('agent.placeholder')}
            autoSize={{ minRows: 2, maxRows: 8 }}
            style={{ background: 'transparent', border: 'none', borderRadius: 0, fontSize: 14 }}
            styles={{
              input: {
                fontSize: 14, color: C.text,
                fontFamily: 'var(--matgen-font-family)', padding: '14px 14px 4px',
                lineHeight: '1.55',
              },
            }}
            actions={() => null}
          />

          {/* ── Bottom toolbar inside input ── */}
          <div style={{
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            padding: '4px 10px 8px', gap: 6,
          }}>
            {/* Left: tools */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 2, position: 'relative' }}>

              {/* Web search button — radar pulse on click, no dropdown */}
              {/* Skill selector (like ChatGPT model picker) */}
              <SkillSelector
                currentSkill={selectedSkill}
                onChange={setSelectedSkill}
              />

              {/* Upload PDF */}
              <input
                type="file"
                ref={fileInputRef}
                accept=".pdf"
                style={{ display: 'none' }}
                onChange={handleFileChange}
              />
              <button type="button" className="matgen-btn-hover"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploadingFile}
                style={{
                  display: 'inline-flex', alignItems: 'center', gap: 5,
                  padding: '3px 10px', border: '1.5px solid transparent',
                  borderRadius: 8,
                  background: 'transparent',
                  cursor: uploadingFile ? 'not-allowed' : 'pointer',
                  fontSize: 12, fontWeight: 500, fontFamily: 'inherit',
                  color: C.textSec,
                  transition: 'all 0.2s ease',
                }}
                title={uploadingFile ? 'Uploading...' : 'Upload PDF'}
              >
                <FileTextIcon size={13} color={C.textSec} />
                <span>PDF</span>
              </button>

              {/* Web search button */}
              <button type="button" className="matgen-btn-hover"
                onClick={() => {
                  setWebSearch(v => !v);
                  setSearchPulse(true);
                  if (searchPulseTimerRef.current) clearTimeout(searchPulseTimerRef.current);
                  searchPulseTimerRef.current = setTimeout(() => setSearchPulse(false), 1200);
                }}
                style={{
                  display: 'inline-flex', alignItems: 'center', gap: 5,
                  padding: '3px 10px', border: `1.5px solid ${webSearch ? 'rgba(217,119,6,0.35)' : 'transparent'}`,
                  borderRadius: 8,
                  background: webSearch ? 'rgba(217,119,6,0.08)' : 'transparent',
                  cursor: 'pointer',
                  fontSize: 12, fontWeight: 500, fontFamily: 'inherit',
                  color: webSearch ? C.warning : C.textSec,
                  transition: 'all 0.2s ease',
                  position: 'relative',
                  overflow: 'visible',
                  boxShadow: searchPulse ? '0 0 0 4px rgba(217,119,6,0.18), 0 0 20px rgba(217,119,6,0.10)' : 'none',
                }}
                title={t(webSearch ? 'agent.sender.webSearchOff' : 'agent.sender.webSearch')}
              >
                {/* Radar sweep animation when active */}
                {webSearch && (
                  <div style={{
                    position: 'absolute', inset: -3, borderRadius: 10,
                    border: '1.5px solid rgba(217,119,6,0.25)',
                    animation: 'matgen-radar-ping 1.8s ease-out infinite',
                    pointerEvents: 'none',
                  }} />
                )}
                <GlobeIcon size={13} color={webSearch ? C.warning : C.textSec} />
                <span>{t('agent.sender.webSearch')}</span>

                {/* Pulse ring on click */}
                {searchPulse && (
                  <div style={{
                    position: 'absolute', inset: -8, borderRadius: 14,
                    border: '2px solid rgba(217,119,6,0.4)',
                    animation: 'matgen-pulse-ring 0.8s ease-out forwards',
                    pointerEvents: 'none',
                  }} />
                )}
              </button>
            </div>

            {/* Right: model + intensity + actions */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>

              {/* Settings pill: ○ Model 强度 ▼ */}
              <div style={{ position: 'relative' }}>
                <button ref={settingsAnchorRef} type="button" className="matgen-btn-hover"
                  onClick={() => setShowSettings(v => !v)}
                  style={{
                    display: 'inline-flex', alignItems: 'center', gap: 4,
                    padding: '3px 8px', border: 'none', borderRadius: 6,
                    background: 'transparent', cursor: 'pointer',
                    fontSize: 12, color: C.textSec,
                    fontFamily: 'inherit', lineHeight: '20px',
                  }}
                  title={t('agent.sender.modelAndThinking')}
                >
                  {/* Small dot indicator */}
                  <span style={{
                    width: 6, height: 6, borderRadius: '50%',
                    border: `1.5px solid ${isThinking ? C.primary : C.textTer}`,
                    background: isThinking ? C.primary : 'transparent',
                    flexShrink: 0,
                  }} />
                  <span style={{ maxWidth: 120, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {(selectedModel || '').split('/').pop() || t('agent.sender.model')}
                  </span>
                  <span style={{ color: C.textTer, fontWeight: 500, fontSize: 11 }}>
                    {isThinking ? t(intensityLabelKeys[thinkingIntensity as Exclude<ThinkingIntensity, 'off'>]) : ''}
                  </span>
                  <ChevronDownIcon size={11} color={C.textTer} />
                </button>

                {/* Combined settings popup */}
                {showSettings && (
                  <SettingsPopup
                    intensity={thinkingIntensity}
                    onIntensityChange={(v) => setThinkingIntensity(v)}
                    models={availableModels}
                    currentModel={selectedModel}
                    onModelSelect={(m) => { onModelChange?.(m); }}
                    onClose={() => setShowSettings(false)}
                    anchorRef={settingsAnchorRef}
                  />
                )}
              </div>

              {/* Mic button */}
              <button type="button" className="matgen-btn-hover"
                onClick={toggleRecording}
                disabled={transcribing}
                style={{
                  width: 28, height: 28, borderRadius: '50%',
                  border: 'none',
                  background: recording ? '#fef2f2' : 'transparent',
                  color: recording ? '#dc2626' : transcribing ? C.textTer : C.textSec,
                  cursor: transcribing ? 'not-allowed' : 'pointer',
                  display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
                  position: 'relative',
                  transition: 'all 0.15s ease',
                  animation: recording ? 'matgen-rec-pulse 1.2s ease-in-out infinite' : 'none',
                }}
                title={recording ? t('agent.sender.stopRecording') : transcribing ? t('agent.sender.transcribing') : t('agent.sender.voiceInput')}
              >
                <MicIcon size={15} color={recording ? '#dc2626' : transcribing ? C.textTer : C.textSec} />
                {recording && (
                  <span style={{
                    position: 'absolute', width: 32, height: 32, borderRadius: '50%',
                    border: '2px solid rgba(220,38,38,0.3)',
                    animation: 'matgen-pulse-ring 1.2s ease-out infinite',
                    pointerEvents: 'none',
                  }} />
                )}
              </button>

              {/* Send / Stop button */}
              {loading ? (
                <button type="button" onClick={handleStop} className="matgen-btn-hover"
                  style={{
                    width: 30, height: 30, borderRadius: '50%',
                    border: 'none', background: 'transparent',
                    color: C.textSec, cursor: 'pointer',
                    display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
                    position: 'relative',
                  }}
                  title={t('agent.sender.stop')}
                >
                  <span style={{
                    position: 'absolute', width: 24, height: 24,
                    border: '2px solid transparent', borderTopColor: C.textSec,
                    borderRadius: '50%', animation: 'mg-spin 0.8s linear infinite',
                  }} />
                  <StopIcon size={9} />
                </button>
              ) : (
                <button type="button" onClick={() => handleSubmitWithSkill(value)}
                  disabled={!value.trim()} className="matgen-btn-hover"
                  style={{
                    width: 30, height: 30, borderRadius: '50%',
                    border: 'none',
                    background: value.trim() ? C.bgElevated : 'transparent',
                    color: value.trim() ? C.text : C.textTer,
                    cursor: value.trim() ? 'pointer' : 'not-allowed',
                    display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
                    boxShadow: value.trim() ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
                    transition: 'all 0.15s ease',
                  }}
                  title={t('agent.sender.send')}
                >
                  <SendIcon size={15} />
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

// Inline stop icon for loading state
function StopIcon({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor">
      <rect x="5" y="5" width="14" height="14" rx="3" />
    </svg>
  );
}

/* ── FileText icon (PDF upload) ── */
const FileTextIcon: React.FC<{ size?: number; color?: string }> = ({ size = 14, color }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <polyline points="14 2 14 8 20 8" />
    <line x1="16" y1="13" x2="8" y2="13" />
    <line x1="16" y1="17" x2="8" y2="17" />
    <polyline points="10 9 9 9 8 9" />
  </svg>
);

/* ── Skill Selector (ChatGPT-style model picker) ── */
const SKILL_OPTIONS: Array<{ key: string; label: string; slash: string }> = [
  { key: 'general', label: 'General', slash: '' },
  { key: 'plan', label: 'Plan', slash: '/plan' },
  { key: 'research', label: 'Research', slash: '/research' },
  { key: 'raspa', label: 'RASPA', slash: '/raspa' },
  { key: 'vasp', label: 'VASP', slash: '/vasp' },
  { key: 'cif_edit', label: 'CIF Edit', slash: '/cif-edit' },
  { key: 'hpc', label: 'HPC', slash: '/hpc' },
  { key: 'literature', label: 'Literature', slash: '/literature' },
];

const SkillSelector: React.FC<{
  currentSkill: string;
  onChange: (key: string) => void;
}> = ({ currentSkill, onChange }) => {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  const current = SKILL_OPTIONS.find((o) => o.key === currentSkill) || SKILL_OPTIONS[0];

  useEffect(() => {
    const h = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, []);

  return (
    <div ref={ref} style={{ position: 'relative' }}>
      <button type="button" className="matgen-btn-hover"
        onClick={() => setOpen(v => !v)}
        style={{
          display: 'inline-flex', alignItems: 'center', gap: 4,
          padding: '3px 8px', border: '1.5px solid transparent',
          borderRadius: 8, background: 'transparent',
          cursor: 'pointer', fontSize: 12, fontWeight: 500,
          fontFamily: 'inherit', color: C.textSec,
        }}
        title="Select skill mode"
      >
        <span style={{
          width: 6, height: 6, borderRadius: '50%',
          background: current.key === 'general' ? 'transparent' : C.primary,
          border: `1.5px solid ${current.key === 'general' ? C.textTer : C.primary}`,
          flexShrink: 0,
        }} />
        <span>{current.label}</span>
        <ChevronDownIcon size={11} color={C.textTer} />
      </button>

      {open && (
        <div style={{
          position: 'fixed', bottom: 'auto', top: 'auto',
          left: 'auto', zIndex: 9999,
          padding: 4,
          background: C.bgElevated,
          border: `1px solid ${C.border}`,
          borderRadius: 12,
          boxShadow: '0 8px 32px rgba(0,0,0,0.12)',
          width: 180,
        }}
          ref={(el) => {
            if (el) {
              const btn = ref.current?.querySelector('button');
              if (btn) {
                const r = btn.getBoundingClientRect();
                el.style.position = 'fixed';
                el.style.bottom = `${window.innerHeight - r.top + 6}px`;
                el.style.left = `${r.left}px`;
              }
            }
          }}
        >
          {SKILL_OPTIONS.map((opt) => {
            const active = opt.key === currentSkill;
            return (
              <button key={opt.key} type="button"
                onClick={() => { onChange(opt.key); setOpen(false); }}
                style={{
                  display: 'flex', alignItems: 'center', gap: 10,
                  width: '100%', padding: '6px 12px',
                  border: 'none', borderRadius: 8,
                  background: active ? C.primaryBg : 'transparent',
                  color: active ? C.primary : C.text,
                  fontWeight: active ? 600 : 400,
                  fontSize: 13, cursor: 'pointer',
                  fontFamily: 'inherit', textAlign: 'left',
                }}
              >
                {active && <CheckIcon size={14} />}
                {!active && <span style={{ width: 14 }} />}
                <span>{opt.label}</span>
                {opt.slash && <span style={{ marginLeft: 'auto', fontSize: 11, color: C.textTer }}>{opt.slash}</span>}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default AgentSender;
