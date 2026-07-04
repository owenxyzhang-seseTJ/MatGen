/**
 * SettingsPage — LLM Provider + HPC Hosts (bilingual)
 *
 * Two tabs:
 *   1. LLM Models — manage OpenAI-compatible LLM configs
 *   2. HPC Hosts — manage SSH/Slurm connections
 * Fully bilingual via useT().
 */
import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Modal,
  Form,
  Input,
  InputNumber,
  Button,
  List,
  Typography,
  message,
  Tag,
  Space,
  Select,
  Divider,
  Switch,
  Spin,
  Segmented,
  Slider,
} from 'antd';
import {
  PlusOutlined,
  DeleteOutlined,
  ApiOutlined,
  ArrowLeftOutlined,
  CloudServerOutlined,
  RobotOutlined,
  SlidersOutlined,
  FolderOpenOutlined,
  CloudOutlined,
  UserOutlined,
  SafetyCertificateOutlined,
  TeamOutlined,
 DatabaseOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons';
import { useT } from '@/i18n';
import HpcHostsTab from '@/components/settings/HpcHostsTab';
import SkillsTab from '@/components/settings/SkillsTab';
import { apiFetch } from '@/services/api';
import { useUIStore } from '@/stores/uiStore';
import { useRuntimeStore } from '@/stores/runtimeStore';
import { useProjectStore } from '@/stores/projectStore';
import { getActivationCode, logout as authLogout } from '@/components/login/LoginPage';
import type { AutonomyLevel, Locale } from '@/types';
import type { ThemeMode } from '@/theme/tokens';

const { Text, Title } = Typography;
const PROVIDER_PRESETS = [
  { label: 'OpenAI', value: 'openai' },
  { label: 'DeepSeek', value: 'deepseek' },
  { label: 'OpenAI Compatible', value: 'openai-compatible' },
];

type SettingsSection = 'preferences' | 'models' | 'hpc' | 'account' | 'memories' | 'skills';

interface UserModel {
  id: string;
  name: string;
  model: string;
  base_url: string;
  provider: string;
  max_tokens: number;
  temperature: number;
}

const SettingsPage: React.FC = () => {
  const [models, setModels] = useState<UserModel[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [loading, setLoading] = useState(false);
  const [activeSection, setActiveSection] = useState<SettingsSection>('preferences');
  const [form] = Form.useForm();
  const t = useT();
  const navigate = useNavigate();
  const locale = useUIStore((s) => s.locale);
  const setLocale = useUIStore((s) => s.setLocale);
  const themeMode = useUIStore((s) => s.themeMode);
  const setThemeMode = useUIStore((s) => s.setThemeMode);
  const fontSizeScale = useUIStore((s) => s.fontSizeScale);
  const setFontSizeScale = useUIStore((s) => s.setFontSizeScale);
  const autonomyLevel = useUIStore((s) => s.autonomyLevel);
  const setAutonomyLevel = useUIStore((s) => s.setAutonomyLevel);
  const selectedModelName = useUIStore((s) => s.selectedModelName);
  const setSelectedModelName = useUIStore((s) => s.setSelectedModelName);
  const setAvailableModels = useUIStore((s) => s.setAvailableModels);
  const showLeftPanel = useUIStore((s) => s.showLeftPanel);
  const showRightPanel = useUIStore((s) => s.showRightPanel);
  const toggleLeftPanel = useUIStore((s) => s.toggleLeftPanel);
  const toggleRightPanel = useUIStore((s) => s.toggleRightPanel);
  const setRuntimeModels = useRuntimeStore((s) => s.setModels);
  const setRuntimeActiveModel = useRuntimeStore((s) => s.setActiveModel);

  // ─── Account / Profile (localStorage demo) ───
  const ACCOUNT_KEY = 'matgen.account.profile';
  const [profile, setProfile] = useState<{
    name: string;
    group: string;
    activated: boolean;
  } | null>(null);
  const [formName, setFormName] = useState('');
  const [formGroup, setFormGroup] = useState('');
  const [llmTokens, setLlmTokens] = useState<number | null>(null);
  const [hpcHours, setHpcHours] = useState<number | null>(null);
  const [replyStyle, setReplyStyle] = useState(() => {
    try { return localStorage.getItem('matgen.replyStyle') || 'professional'; } catch { return 'professional'; }
  });
  const [creativity, setCreativity] = useState(() => {
    try { return parseFloat(localStorage.getItem('matgen.creativity') || '0.3'); } catch { return 0.3; }
  });

  useEffect(() => {
    try {
      const raw = localStorage.getItem(ACCOUNT_KEY);
      if (raw) setProfile(JSON.parse(raw));
    } catch { /* ignore */ }
    // Fetch real usage stats
    apiFetch('/usage/stats')
      .then((r) => r.json())
      .then((data) => {
        if (data.ok) {
          setLlmTokens(data.llmTokens);
          setHpcHours(data.hpcHours);
        }
      })
      .catch(() => {});
  }, []);

  const handleSaveProfile = () => {
    if (!formName.trim()) {
      message.warning(t('settings.enterName'));
      return;
    }
    const newProfile = {
      name: formName.trim(),
      group: formGroup.trim() || t('settings.defaultGroup'),
      activated: true,
    };
    setProfile(newProfile);
    localStorage.setItem(ACCOUNT_KEY, JSON.stringify(newProfile));
    message.success(t('settings.loginSuccess'));
  };

  const handleLogout = () => {
    setProfile(null);
    setFormName('');
    setFormGroup('');
    localStorage.removeItem(ACCOUNT_KEY);
    authLogout();
    message.success(t('settings.logoutSuccess'));
    // Reload the page to return to login screen
    setTimeout(() => window.location.reload(), 500);
  };

  const activationCode = getActivationCode();
  const [projectRoot, setProjectRoot] = useState<string>('');
  const [customPath, setCustomPath] = useState<string>('');
  const [changingPath, setChangingPath] = useState(false);

  useEffect(() => {
    apiFetch('/settings/project-root')
      .then((r) => r.json())
      .then((data) => setProjectRoot(data.path || ''))
      .catch(() => {});
  }, []);

  const handleChangeProjectRoot = async (path: string) => {
    setChangingPath(true);
    try {
      const res = await apiFetch('/settings/project-root', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path }),
      });
      const data = await res.json();
      if (data.ok) {
        setProjectRoot(data.path || path);
        message.success(t('settings.projectRootChanged'));
      } else {
        throw new Error(data.detail || t('settings.projectRootFailed'));
      }
    } catch (err: any) {
      message.error(err.message || t('settings.projectRootFailed'));
    } finally {
      setChangingPath(false);
    }
  };

  const handlePickFolder = async () => {
    // Electron mode: use native folder picker
    if (window.matgen?.file?.openDialog) {
      try {
        const selected = await window.matgen.file.openDialog({
          title: t('settings.selectProjectFolder'),
          properties: ['openDirectory'],
        });
        if (selected) {
          setCustomPath(selected);
          await handleChangeProjectRoot(selected);
        }
      } catch (err: any) {
        message.error(err.message || t('settings.projectRootFailed'));
      }
    } else {
      // Web mode: just use whatever is in the text field
      if (customPath.trim()) {
        await handleChangeProjectRoot(customPath.trim());
      }
    }
  };

  const fetchModels = async () => {
    try {
      const res = await apiFetch('/agent/models');
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        console.warn('Model fetch failed:', err);
        setModels([]);
        return;
      }
      const data = await res.json();
      const nextModels = data.models || [];
      const modelNames = nextModels.map((model: UserModel) => model.name).filter(Boolean);
      setModels(nextModels);
      setAvailableModels(modelNames);
      setRuntimeModels(modelNames);
    } catch (err) {
      console.warn('Model fetch error:', err);
      message.error(t('settings.loadFailed'));
    }
  };

  useEffect(() => {
    fetchModels();
  }, []);

  const handleAdd = async () => {
    try {
      const values = await form.validateFields();
      setLoading(true);
      const res = await apiFetch('/agent/models/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: values.name,
          model: values.model,
          baseUrl: values.base_url,
          apiKey: values.api_key,
          provider: values.provider,
          maxTokens: values.max_tokens,
          temperature: values.temperature,
        }),
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.message || t('settings.addFailed'));
      message.success(t('settings.modelAdded'));
      setShowAdd(false);
      form.resetFields();
      await fetchModels();
    } catch (err: any) {
      message.error(err.message || t('settings.addFailed'));
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (modelId: string) => {
    try {
      await apiFetch('/agent/models/' + modelId, { method: 'DELETE' });
      message.success(t('settings.modelRemoved'));
      await fetchModels();
    } catch {
      message.error(t('settings.deleteFailed'));
    }
  };

  const handleModelSelection = (name: string) => {
    setSelectedModelName(name);
    setRuntimeActiveModel(name);
  };

  const preferencesTabContent = (
    <div className="mg-settings-sections">
      <section className="mg-settings-section">
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.modelRouting')}</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.modelRoutingDesc')}</Text>
        </div>
        <Select
          value={selectedModelName}
          onChange={handleModelSelection}
          style={{ width: 260 }}
          options={[
            { label: t('settings.autoModel'), value: '' },
            ...models.map((model) => ({ label: model.name, value: model.name })),
          ]}
        />
      </section>

      <section className="mg-settings-section">
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.appearance')}</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.appearanceDesc')}</Text>
        </div>
        <Space wrap>
          <Segmented
            value={locale}
            onChange={(value) => setLocale(value as Locale)}
            options={[
              { label: '中文', value: 'zh-CN' },
              { label: 'English', value: 'en-US' },
              { label: '日本語', value: 'ja-JP' },
            ]}
          />
          <Segmented
            value={themeMode}
            onChange={(value) => setThemeMode(value as ThemeMode)}
            options={[
              { label: t('settings.theme.auto'), value: 'auto' },
              { label: t('settings.theme.light'), value: 'light' },
              { label: t('settings.theme.dark'), value: 'dark' },
            ]}
          />
        </Space>
      </section>

      <section className="mg-settings-section">
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.fontSize') || '字体大小'}</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.fontSizeDesc') || '调整界面文字大小'}</Text>
        </div>
        <div style={{ width: 260 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <Text type="secondary" style={{ fontSize: 12, flexShrink: 0 }}>A</Text>
            <Slider
              min={70}
              max={160}
              step={5}
              value={Math.round(fontSizeScale * 100)}
              onChange={(val) => setFontSizeScale(val / 100)}
              style={{ flex: 1 }}
              tooltip={{ formatter: (val) => `${val}%` }}
            />
            <Text type="secondary" style={{ fontSize: 16, fontWeight: 600, flexShrink: 0 }}>A</Text>
          </div>
          <div style={{ textAlign: 'center', marginTop: 4 }}>
            <Text type="secondary" style={{ fontSize: 11 }}>{Math.round(fontSizeScale * 100)}%</Text>
          </div>
        </div>
      </section>

      <section className="mg-settings-section">
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.agentBehavior')}</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.agentBehaviorDesc')}</Text>
        </div>
        <Select
          value={autonomyLevel}
          onChange={(value) => setAutonomyLevel(value as AutonomyLevel)}
          style={{ width: 260 }}
          options={[
            { label: t('top.autonomy.low'), value: 'low' },
            { label: t('top.autonomy.medium'), value: 'medium' },
            { label: t('top.autonomy.high'), value: 'high' },
          ]}
        />
      </section>

      {/* ─── Reply Style & Creativity ─── */}
      <section className="mg-settings-section">
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.replyStyle')}</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.replyStyleDesc')}</Text>
        </div>
        <div style={{ width: 260, display: 'flex', flexDirection: 'column', gap: 12 }}>
          <Select
            value={replyStyle}
            onChange={(val) => { setReplyStyle(val as string); localStorage.setItem('matgen.replyStyle', val as string); }}
            style={{ width: 260 }}
            options={[
              { label: t('settings.replyStyle.professional'), value: 'professional' },
              { label: t('settings.replyStyle.balanced'), value: 'balanced' },
              { label: t('settings.replyStyle.detailed'), value: 'detailed' },
            ]}
          />
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
              <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.creativity')}</Text>
              <Text type="secondary" style={{ fontSize: 12, width: 32, textAlign: 'right' }}>{creativity.toFixed(1)}</Text>
            </div>
            <Slider
              min={0}
              max={1}
              step={0.1}
              value={creativity}
              onChange={(val) => { setCreativity(val as number); localStorage.setItem('matgen.creativity', String(val)); }}
              marks={{ 0: t('settings.creativity.precise'), 0.5: t('settings.creativity.balanced'), 1: t('settings.creativity.creative') }}
            />
          </div>
        </div>
      </section>

      <section className="mg-settings-section">
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.layout')}</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.layoutDesc')}</Text>
        </div>
        <Space size="large" wrap>
          <Space>
            <Switch checked={showLeftPanel} onChange={toggleLeftPanel} />
            <Text>{t('settings.showLeftPanel')}</Text>
          </Space>
          <Space>
            <Switch checked={showRightPanel} onChange={toggleRightPanel} />
            <Text>{t('settings.showRightPanel')}</Text>
          </Space>
        </Space>
      </section>

      <section className="mg-settings-section">
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.storage')}</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.storageDesc')}</Text>
        </div>
        <div style={{ width: '100%' }}>
          <Text code style={{ fontSize: 11, display: 'block', marginBottom: 8, wordBreak: 'break-all' }}>
            {projectRoot || t('common.loading')}
          </Text>
          <Space wrap size="small" style={{ marginBottom: 8 }}>
            <Button
              size="small"
              onClick={() => handleChangeProjectRoot('~/.matgen/data')}
              disabled={changingPath}
            >
              {t('settings.defaultPath')}
            </Button>
            <Button
              size="small"
              onClick={() => handleChangeProjectRoot('~/Library/Mobile Documents/com~apple~CloudDocs/UraniaPi')}
              icon={<CloudOutlined />}
              disabled={changingPath}
            >
              {t('settings.iCloudPath')}
            </Button>
          </Space>
          <Space.Compact style={{ width: '100%', marginTop: 4 }}>
            <Input
              size="small"
              placeholder={t('settings.customPathPlaceholder')}
              value={customPath}
              onChange={(e) => setCustomPath(e.target.value)}
              onPressEnter={() => handlePickFolder()}
              allowClear
            />
            <Button
              size="small"
              type="primary"
              icon={<FolderOpenOutlined />}
              loading={changingPath}
              onClick={handlePickFolder}
            />
          </Space.Compact>
        </div>
      </section>
    </div>
  );

  const modelTabContent = (
    <>
      <Text type="secondary" style={{ display: 'block', marginBottom: 12 }}>
        {t('settings.description')}
      </Text>

      <List
        dataSource={models}
        locale={{ emptyText: t('settings.noModels') }}
        renderItem={(model) => (
          <List.Item
            actions={[
              <Button
                key="delete"
                type="text"
                danger
                icon={<DeleteOutlined />}
                onClick={() => handleDelete(model.id)}
                title={t('settings.delete')}
              />,
            ]}
          >
            <List.Item.Meta
              avatar={
                <ApiOutlined style={{ fontSize: 20, color: '#1677ff', marginTop: 4 }} />
              }
              title={
                <Space size={8}>
                  <Text strong>{model.name}</Text>
                  <Tag color="blue">{model.provider}</Tag>
                  <Tag>{model.model}</Tag>
                </Space>
              }
              description={
                <Text type="secondary" style={{ fontSize: 11, wordBreak: 'break-all' }}>
                  {model.base_url}
                </Text>
              }
            />
          </List.Item>
        )}
      />

      <Button
        type="dashed"
        block
        icon={<PlusOutlined />}
        onClick={() => setShowAdd(true)}
        style={{ marginTop: 8 }}
      >
        {t('settings.addModel')}
      </Button>

      <Modal
        title={t('settings.addModelTitle')}
        open={showAdd}
        onOk={handleAdd}
        onCancel={() => setShowAdd(false)}
        confirmLoading={loading}
        okText={t('settings.add')}
        cancelText={t('settings.cancel')}
        width={520}
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={{
            provider: 'openai',
            max_tokens: 4096,
            temperature: 0.4,
          }}
        >
          <Form.Item
            name="name"
            label={t('settings.displayName')}
            rules={[{ required: true, message: t('settings.enterDisplayName') }]}
          >
            <Input placeholder={t('settings.displayNamePlaceholder')} />
          </Form.Item>

          <Form.Item name="provider" label={t('settings.provider')} rules={[{ required: true }]}>
            <Select options={PROVIDER_PRESETS} />
          </Form.Item>

          <Form.Item
            name="base_url"
            label={t('settings.baseUrl')}
            rules={[{ required: true, message: t('settings.enterBaseUrl') }]}
          >
            <Input placeholder={t('settings.baseUrlPlaceholder')} />
          </Form.Item>

          <Form.Item
            name="api_key"
            label={t('settings.apiKey')}
            rules={[{ required: true, message: t('settings.enterApiKey') }]}
          >
            <Input.Password placeholder={t('settings.apiKeyPlaceholder')} />
          </Form.Item>

          <Form.Item
            name="model"
            label={t('settings.modelName')}
            rules={[{ required: true, message: t('settings.enterModelName') }]}
          >
            <Input placeholder={t('settings.modelNamePlaceholder')} />
          </Form.Item>

          <Space size="large" style={{ width: '100%' }}>
            <Form.Item name="max_tokens" label={t('settings.maxTokens')}>
              <InputNumber min={512} max={131072} step={1024} style={{ width: 140 }} />
            </Form.Item>
            <Form.Item name="temperature" label={t('settings.temperature')}>
              <InputNumber min={0} max={2} step={0.1} style={{ width: 120 }} />
            </Form.Item>
          </Space>
        </Form>
      </Modal>

      <Divider />
      <Title level={5}>{t('settings.howToSection')}</Title>
      <ul style={{ fontSize: 12, lineHeight: '2em', color: '#666' }}>
        <li><strong>OpenAI:</strong> {t('settings.howToOpenAI')}</li>
        <li><strong>DeepSeek:</strong> {t('settings.howToDeepSeek')}</li>
        <li><strong>Ollama:</strong> {t('settings.howToOllama')}</li>
        <li><strong>{t('settings.provider')}:</strong> {t('settings.howToCustom')}</li>
      </ul>
    </>
  );

  const accountTabContent = (
    <div className="mg-settings-sections">
      {!profile ? (
        <section className="mg-settings-section" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
          <div>
            <Title level={5} style={{ margin: 0 }}>{t('settings.accountLogin')}</Title>
            <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.accountLoginDesc')}</Text>
          </div>
          <div style={{ width: '100%', maxWidth: 400, marginTop: 12 }}>
            <Input
              prefix={<UserOutlined />}
              placeholder={t('settings.namePlaceholder')}
              value={formName}
              onChange={(e) => setFormName(e.target.value)}
              style={{ marginBottom: 8 }}
            />
            <Button type="primary" block onClick={handleSaveProfile}>
              {t('settings.saveBtn')}
            </Button>
            <div style={{ marginTop: 12, fontSize: 12, color: 'var(--matgen-color-text-tertiary)' }}>
              <SafetyCertificateOutlined style={{ color: '#52c41a', marginRight: 6 }} />
              {t('settings.activated')}: <code style={{ fontSize: 11 }}>{activationCode}</code>
            </div>
          </div>
        </section>
      ) : (
        <section className="mg-settings-section" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
          <Title level={5} style={{ margin: 0 }}>{t('settings.accountInfo')}</Title>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16, flexWrap: 'wrap', marginTop: 8 }}>
            <Text strong style={{ fontSize: 15 }}>{profile.name}</Text>
            <Tag color="success">{t('settings.activated')}</Tag>
            <Text type="secondary" style={{ fontSize: 11 }}>{activationCode}</Text>
            <Text type="secondary" style={{ fontSize: 11 }}>
              {t('settings.llmTokens')}: <b>{llmTokens !== null ? llmTokens.toLocaleString() : '-'}</b>
              &nbsp;| {t('settings.hpcHours')}: <b>{hpcHours !== null ? `${hpcHours}h` : '-'}</b>
            </Text>
            <Button size="small" danger onClick={handleLogout}>{t('settings.logoutBtn')}</Button>
          </div>
        </section>
      )}
    </div>
  );

  const sectionContent: Record<SettingsSection, React.ReactNode> = {
    preferences: preferencesTabContent,
    models: modelTabContent,
    hpc: <HpcHostsTab />,
    account: accountTabContent,
    memories: <MemoriesTab />,
    skills: <SkillsTab />,
  };

  const sectionMeta: Record<SettingsSection, { title: string; description: string }> = {
    preferences: { title: t('settings.preferences'), description: t('settings.subtitle') },
    models: { title: t('settings.llmModels'), description: t('settings.description') },
    hpc: { title: t('hpc.title'), description: t('hpc.description') },
    account: { title: t('settings.account'), description: t('settings.accountDesc') },
    memories: { title: t('settings.memoryTitle'), description: t('settings.memoryDesc') },
    skills: { title: t('settings.skills'), description: t('settings.skillsDesc') },
  };

  const navItems: Array<{ key: SettingsSection; label: string; icon: React.ReactNode }> = [
    { key: 'preferences', label: t('settings.preferences'), icon: <SlidersOutlined /> },
    { key: 'models', label: t('settings.llmModels'), icon: <RobotOutlined /> },
    { key: 'hpc', label: t('hpc.title'), icon: <CloudServerOutlined /> },
    { key: 'account', label: t('settings.account'), icon: <UserOutlined /> },
    { key: 'memories', label: t('settings.memoryTitleNav'), icon: <DatabaseOutlined /> },
    { key: 'skills', label: 'Skills', icon: <ThunderboltOutlined /> },
  ];

  return (
    <div className="mg-settings-page">
      <div className="mg-settings-shell">
        <aside className="mg-settings-nav">
          <div className="mg-settings-nav-head">
            <Title level={4} style={{ margin: 0 }}>{t('settings.title')}</Title>
            <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.subtitle')}</Text>
          </div>

          <div className="mg-settings-nav-list">
            {navItems.map((item) => (
              <button
                key={item.key}
                type="button"
                className={`mg-settings-nav-item ${activeSection === item.key ? 'active' : ''}`}
                onClick={() => setActiveSection(item.key)}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            ))}
          </div>

          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate('/')}
            className="mg-settings-back"
          >
            {t('settings.backToWorkbench')}
          </Button>
        </aside>

        <div className="mg-settings-content">
          <div className="mg-settings-content-head">
            <div>
              <Title level={4} style={{ margin: 0 }}>{sectionMeta[activeSection].title}</Title>
              <Text type="secondary" style={{ fontSize: 12 }}>{sectionMeta[activeSection].description}</Text>
            </div>
          </div>
          <div className="mg-settings-content-body">
            {sectionContent[activeSection]}
          </div>
        </div>
      </div>
    </div>
  );
};

/** Memories tab — view/add/delete explicit project memories */
const MemoriesTab: React.FC = () => {
  const t = useT();
  const [memories, setMemories] = useState<any[]>([]);
  const [memoryFilter, setMemoryFilter] = useState<'all' | 'manual' | 'research' | 'failed' | 'best'>('all');
  const [loading, setLoading] = useState(true);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [saving, setSaving] = useState(false);
  const currentProjectId = useProjectStore((s) => s.currentProject?.projectId) || 'default';

  const fetchMemories = useCallback(() => {
    if (!currentProjectId) return;
    setLoading(true);
    apiFetch(`/projects/${encodeURIComponent(currentProjectId)}/memories`)
      .then((r) => r.json())
      .then((data) => {
        if (Array.isArray(data)) setMemories(data);
        else setMemories([]);
      })
      .catch(() => setMemories([]))
      .finally(() => setLoading(false));
  }, [currentProjectId]);

  useEffect(() => { fetchMemories(); }, [fetchMemories]);

  const handleSave = async () => {
    if (!content.trim()) { message.warning(t('settings.memoryContentRequired')); return; }
    setSaving(true);
    try {
      const resp = await apiFetch(`/projects/${encodeURIComponent(currentProjectId)}/memories`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title.trim(), content: content.trim(), memoryType: 'note' }),
      });
      const data = await resp.json();
      if (data.ok) {
        message.success(t('settings.memorySaved'));
        setTitle('');
        setContent('');
        fetchMemories();
      } else {
        message.error(data.detail || 'Failed');
      }
    } catch { message.error(t('settings.memorySaveFailed')); }
    setSaving(false);
  };

  const handleDelete = async (memoryId: string) => {
    try {
      const resp = await apiFetch(`/memories/${encodeURIComponent(memoryId)}`, { method: 'DELETE' });
      const data = await resp.json();
      if (data.ok) {
        message.success(t('settings.memoryDeleted'));
        fetchMemories();
      } else {
        message.error(data.detail || t('settings.memoryDeleteFailed'));
      }
    } catch { message.error(t('settings.memoryDeleteFailed')); }
  };

  const filteredMemories = memories.filter((mem) => {
    const meta = mem.metadata || {};
    if (memoryFilter === 'manual') return meta.tier === 'explicit';
    if (memoryFilter === 'research') return String(meta.source || '').startsWith('research');
    if (memoryFilter === 'failed') return meta.evidenceKind === 'negative';
    if (memoryFilter === 'best') return mem.memoryType === 'research_best_practice';
    return true;
  });

  return (
    <div className="mg-settings-sections">
      <section className="mg-settings-section" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.memorySavedNotes')}</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>{t('settings.memorySavedNotesDesc')}</Text>
        </div>

        {/* Add new memory */}
        <div style={{ width: '100%', maxWidth: 500, marginTop: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
          <Input placeholder={t('settings.memoryTitlePlaceholder')} value={title} onChange={(e) => setTitle(e.target.value)} />
          <Input.TextArea rows={3} placeholder={t('settings.memoryContentPlaceholder')} value={content} onChange={(e) => setContent(e.target.value)} />
          <Button type="primary" onClick={handleSave} loading={saving} style={{ alignSelf: 'flex-start' }}>
            {saving ? t('settings.memorySaving') : t('settings.memorySave')}
          </Button>
        </div>
      </section>

      {/* Memory list */}
      <section className="mg-settings-section" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
        <div>
          <Title level={5} style={{ margin: 0 }}>{t('settings.memoryAll', { count: String(filteredMemories.length) })}</Title>
        </div>
        <Segmented
          size="small"
          value={memoryFilter}
          onChange={(value) => setMemoryFilter(value as typeof memoryFilter)}
          options={[
            { label: t('memory.filterAll'), value: 'all' },
            { label: t('memory.savedNotes'), value: 'manual' },
            { label: t('memory.researchInsights'), value: 'research' },
            { label: t('memory.failedAttempts'), value: 'failed' },
            { label: t('memory.bestPractices'), value: 'best' },
          ]}
          style={{ marginTop: 12 }}
        />
        <div style={{ width: '100%', maxWidth: 600, marginTop: 12, display: 'flex', flexDirection: 'column', gap: 8 }}>
          {loading ? (
            <Spin />
          ) : filteredMemories.length === 0 ? (
            <Text type="secondary" style={{ fontSize: 13 }}>{t('settings.memoryEmpty')}</Text>
          ) : (
            filteredMemories.map((mem) => {
              const meta = mem.metadata || {};
              const source = String(meta.source || 'manual');
              const refs = [meta.researchRunId, meta.nodeId, meta.experimentId].filter(Boolean).join(' · ');
              const artifactCount = Array.isArray(meta.artifactIds) ? meta.artifactIds.length : 0;
              return (
              <div key={mem.memoryId} style={{ padding: '12px 16px', background: 'var(--mg-bg-hover)', borderRadius: 8, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <Text strong style={{ fontSize: 13 }}>{mem.title || t('settings.memoryUntitled')}</Text>
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', margin: '4px 0' }}>
                    <Tag>{mem.memoryType}</Tag>
                    <Tag>{source}</Tag>
                    {meta.evidenceKind && <Tag color={meta.evidenceKind === 'negative' ? 'error' : meta.evidenceKind === 'positive' ? 'success' : 'default'}>{meta.evidenceKind}</Tag>}
                    {artifactCount > 0 && <Tag>{t('memory.artifacts', { count: String(artifactCount) })}</Tag>}
                  </div>
                  <Text style={{ fontSize: 12, display: 'block', color: 'var(--matgen-color-text-secondary)', wordBreak: 'break-word' }}>{mem.content}</Text>
                  {refs && <Text style={{ fontSize: 11, display: 'block', color: 'var(--matgen-color-text-secondary)', marginTop: 4 }}>{refs}</Text>}
                </div>
                <Button size="small" danger onClick={() => handleDelete(mem.memoryId)}>{t('settings.memoryDelete')}</Button>
              </div>
            );})
          )}
        </div>
      </section>
    </div>
  );
};

export default SettingsPage;
