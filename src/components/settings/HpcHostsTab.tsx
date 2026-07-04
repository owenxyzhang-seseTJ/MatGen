/**
 * HpcHostsTab — SSH/HPC Hosts CRUD panel
 *
 * Shown inside SettingsPage. Manages hostname, port, username,
 * authentication (key or password), Slurm defaults, test connection.
 */
import React, { useEffect, useState, useCallback } from 'react';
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
} from 'antd';
import {
  PlusOutlined,
  DeleteOutlined,
  CloudServerOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  LoadingOutlined,
  ApiOutlined,
  BranchesOutlined,
} from '@ant-design/icons';
import { useT } from '@/i18n';
import { apiFetch, getHpcPollingConfig, updateHpcPollingConfig } from '@/services/api';

const { Text } = Typography;

interface SSHHost {
  hostId: string;
  name: string;
  hostname: string;
  port: number;
  username: string;
  authMethod: 'key' | 'password';
  slurmQueue: string;
  slurmPartition: string;
  slurmDefaultNodes: number;
  slurmDefaultNtasks: number;
  slurmDefaultWalltime: string;
  jumpHostId: string;
  workDir: string;
  status: string;
  createdAt: number;
}

const HpcHostsTab: React.FC = () => {
  const [hosts, setHosts] = useState<SSHHost[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [editingHost, setEditingHost] = useState<SSHHost | null>(null);
  const [loading, setLoading] = useState(false);
  const [testingId, setTestingId] = useState<string | null>(null);

  // HPC polling config
  const [pollingConfig, setPollingConfig] = useState({ running: 15, submitted: 30, queued: 60 });
  const [saving, setSaving] = useState(false);

  // Load polling config on mount
  useEffect(() => {
    getHpcPollingConfig()
      .then((cfg) => setPollingConfig(cfg))
      .catch(() => {});
  }, []);

  const handleSavePolling = async () => {
    setSaving(true);
    try {
      const updated = await updateHpcPollingConfig(pollingConfig);
      setPollingConfig(updated);
      window.dispatchEvent(new CustomEvent('matgen:hpc-polling-changed', { detail: updated }));
      message.success(t('hpc.pollingSaved'));
    } catch (err: any) {
      message.error(err?.detail || t('hpc.pollingSaveFailed'));
    } finally {
      setSaving(false);
    }
  };
  const [form] = Form.useForm();
  const t = useT();

  const fetchHosts = useCallback(async () => {
    try {
      const res = await apiFetch('/ssh/hosts');
      const data = await res.json();
      setHosts(data.hosts || []);
    } catch {
      // silent
    }
  }, []);

  useEffect(() => {
    fetchHosts();
    const timer = setInterval(fetchHosts, 15000);
    return () => clearInterval(timer);
  }, [fetchHosts]);

  const openAdd = () => {
    setEditingHost(null);
    form.resetFields();
    form.setFieldsValue({
      port: 22,
      authMethod: 'key',
      slurmDefaultNodes: 1,
      slurmDefaultNtasks: 1,
      slurmDefaultWalltime: '01:00:00',
    });
    setShowModal(true);
  };

  const openEdit = (host: SSHHost) => {
    setEditingHost(host);
    form.setFieldsValue({
      name: host.name,
      hostname: host.hostname,
      port: host.port,
      username: host.username,
      authMethod: host.authMethod,
      privateKey: '',
      password: '',
      slurmQueue: host.slurmQueue,
      slurmPartition: host.slurmPartition,
      slurmDefaultNodes: host.slurmDefaultNodes,
      slurmDefaultNtasks: host.slurmDefaultNtasks,
      slurmDefaultWalltime: host.slurmDefaultWalltime,
      jumpHostId: host.jumpHostId,
      workDir: host.workDir,
    });
    setShowModal(true);
  };

  const handleSave = async () => {
    try {
      const values = await form.validateFields();
      setLoading(true);
      const body: Record<string, any> = {
        name: values.name,
        hostname: values.hostname,
        port: values.port,
        username: values.username,
        authMethod: values.authMethod,
        slurmQueue: values.slurmQueue || '',
        slurmPartition: values.slurmPartition || '',
        slurmDefaultNodes: values.slurmDefaultNodes || 1,
        slurmDefaultNtasks: values.slurmDefaultNtasks || 1,
        slurmDefaultWalltime: values.slurmDefaultWalltime || '01:00:00',
        jumpHostId: values.jumpHostId || "",
        workDir: values.workDir || "",
      };
      if (values.authMethod === 'key' && values.privateKey) {
        body.privateKey = values.privateKey;
      }
      if (values.authMethod === 'password' && values.password) {
        body.password = values.password;
      }

      if (editingHost) {
        const res = await apiFetch(`/ssh/hosts/${editingHost.hostId}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        });
        if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || t('hpc.saveFailed'));
      } else {
        const res = await apiFetch('/ssh/hosts', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        });
        if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || t('hpc.saveFailed'));
      }
      message.success(t('hpc.hostSaved'));
      setShowModal(false);
      await fetchHosts();
    } catch (err: any) {
      message.error(err.message || t('hpc.saveFailed'));
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (hostId: string) => {
    try {
      const res = await apiFetch(`/ssh/hosts/${hostId}`, { method: 'DELETE' });
      if (!res.ok) throw new Error();
      message.success(t('hpc.hostDeleted'));
      await fetchHosts();
    } catch {
      message.error(t('hpc.deleteFailed'));
    }
  };

  const handleTest = async (hostId: string) => {
    setTestingId(hostId);
    try {
      const res = await apiFetch(`/ssh/hosts/${hostId}/test`, { method: 'POST' });
      const data = await res.json();
      if (data.success) {
        message.success(t('hpc.connected') + ': ' + (data.hostname || ''));
      } else {
        message.error(t('hpc.connectionFailed') + ': ' + (data.message || ''));
      }
      await fetchHosts();
    } catch {
      message.error(t('hpc.hostTestFailed'));
    } finally {
      setTestingId(null);
    }
  };

  const statusIcon = (status: string) => {
    switch (status) {
      case 'online': return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
      case 'offline': return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />;
      default: return <ApiOutlined style={{ color: '#999' }} />;
    }
  };

  const hostLabel = useCallback(
    (hostId?: string): string => {
      if (!hostId) return t('hpc.directConnection');
      const host = hosts.find((item) => item.hostId === hostId);
      return host ? `${host.name} (${host.hostname})` : hostId;
    },
    [hosts, t],
  );

  const routeForHost = useCallback(
    (host: SSHHost): string => {
      const chain: string[] = [];
      const seen = new Set<string>();
      let current: SSHHost | undefined = host;
      while (current) {
        if (seen.has(current.hostId)) {
          chain.unshift(t('hpc.routeCycle'));
          break;
        }
        seen.add(current.hostId);
        chain.unshift(current.name || current.hostname);
        current = current.jumpHostId ? hosts.find((item) => item.hostId === current?.jumpHostId) : undefined;
      }
      return chain.join(' → ');
    },
    [hosts, t],
  );

  const createHost = async (body: Record<string, any>): Promise<SSHHost> => {
    const res = await apiFetch('/ssh/hosts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || t('hpc.saveFailed'));
    return data as SSHHost;
  };

  const addDemoTongji = async () => {
    try {
      setLoading(true);
      const hasTongji = hosts.some((host) => host.name === 'tongjihpc' || host.hostname === 'tongjihpc');
      if (!hasTongji) {
        await createHost({
          name: 'tongjihpc',
          hostname: 'tongjihpc',
          port: 22,
          username: 'u21514',
          authMethod: 'key',
          slurmPartition: 'compute',
          slurmDefaultNodes: 1,
          slurmDefaultNtasks: 32,
          slurmDefaultWalltime: '24:00:00',
          workDir: '/share/home/u21514/data/matgen',
        });
      }

      await fetchHosts();
    } catch (error) {
      message.error(error instanceof Error ? error.message : t('hpc.saveFailed'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <List
        dataSource={hosts}
        locale={{ emptyText: t('hpc.noHosts') }}
        renderItem={(host) => (
          <List.Item
            actions={[
              <Button key="test" size="small" onClick={() => handleTest(host.hostId)}>
                {testingId === host.hostId ? <LoadingOutlined /> : t('hpc.testConnection')}
              </Button>,
              <Button key="edit" size="small" onClick={() => openEdit(host)}>
                {t('hpc.editHost')}
              </Button>,
              <Button
                key="delete"
                type="text"
                danger
                size="small"
                icon={<DeleteOutlined />}
                onClick={() => handleDelete(host.hostId)}
              />,
            ]}
          >
            <List.Item.Meta
              avatar={
                <CloudServerOutlined style={{ fontSize: 20, color: '#1677ff', marginTop: 4 }} />
              }
              title={
                <Space size={8}>
                  {statusIcon(host.status)}
                  <Text strong>{host.name}</Text>
                  <Text code style={{ fontSize: 11 }}>{host.hostname}:{host.port}</Text>
                  <Tag style={{ fontSize: 10 }}>{host.authMethod === 'key' ? t('hpc.authKey') : t('hpc.authPassword')}</Tag>
                </Space>
              }
              description={
                <Space direction="vertical" size={2}>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    {host.username} | Slurm: {host.slurmPartition || '-'} | {t('hpc.nodes')}: {host.slurmDefaultNodes}x{host.slurmDefaultNtasks} | {t('hpc.walltime')}: {host.slurmDefaultWalltime}
                  </Text>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    <BranchesOutlined /> {t('hpc.route')}: {routeForHost(host)}
                    {host.jumpHostId ? ` (${t('hpc.via')} ${hostLabel(host.jumpHostId)})` : ''}
                  </Text>
                </Space>
              }
            />
          </List.Item>
        )}
      />

      <Button
        type="dashed"
        block
        icon={<PlusOutlined />}
        onClick={openAdd}
        style={{ marginTop: 8 }}
      >
        {t('hpc.addHost')}
      </Button>
      <Button
        block
        icon={<BranchesOutlined />}
        loading={loading}
        style={{ marginTop: 8 }}
      >
      </Button>

      <Modal
        title={editingHost ? t('hpc.editHost') : t('hpc.addHostTitle')}
        open={showModal}
        onOk={handleSave}
        onCancel={() => setShowModal(false)}
        confirmLoading={loading}
        okText={t('settings.ok')}
        cancelText={t('settings.cancel')}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={{
            port: 22,
            authMethod: 'key',
            slurmDefaultNodes: 1,
            slurmDefaultNtasks: 1,
            slurmDefaultWalltime: '01:00:00',
          }}
        >
          <Form.Item
            name="name"
            label={t('hpc.name')}
            rules={[{ required: true, message: t('hpc.enterName') }]}
          >
            <Input placeholder={t('hpc.namePlaceholder')} />
          </Form.Item>

          <Space size="middle" style={{ width: '100%' }}>
            <Form.Item
              name="hostname"
              label={t('hpc.hostname')}
              rules={[{ required: true }]}
              style={{ flex: 1 }}
            >
              <Input placeholder={t('hpc.hostnamePlaceholder')} />
            </Form.Item>
            <Form.Item name="port" label={t('hpc.port')} initialValue={22}>
              <InputNumber min={1} max={65535} style={{ width: 80 }} />
            </Form.Item>
          </Space>

          <Space size="middle" style={{ width: '100%' }}>
            <Form.Item
              name="username"
              label={t('hpc.username')}
              rules={[{ required: true }]}
              style={{ flex: 1 }}
            >
              <Input placeholder={t('hpc.usernamePlaceholder')} />
            </Form.Item>
            <Form.Item name="authMethod" label={t('hpc.authMethod')} style={{ flex: 1 }}>
              <Select
                options={[
                  { label: t('hpc.authKey'), value: 'key' },
                  { label: t('hpc.authPassword'), value: 'password' },
                ]}
              />
            </Form.Item>
          </Space>

          <Form.Item noStyle shouldUpdate={(prev, cur) => prev.authMethod !== cur.authMethod}>
            {({ getFieldValue }) =>
              getFieldValue('authMethod') === 'key' ? (
                <Form.Item name="privateKey" label={t('hpc.privateKey')}>
                  <Input.TextArea rows={4} placeholder={t('hpc.privateKeyPlaceholder')} />
                </Form.Item>
              ) : (
                <Form.Item name="password" label={t('hpc.password')}>
                  <Input.Password placeholder={t('hpc.passwordPlaceholder')} />
                </Form.Item>
              )
            }
          </Form.Item>

          <Divider style={{ fontSize: 12, margin: '12px 0' }}>{t('hpc.jumpHost')}</Divider>
          <Form.Item name="jumpHostId" label={t('hpc.jumpHostOptional')}>
            <Select
              allowClear
              placeholder={t('hpc.directConnectionPlaceholder')}
              options={[
                { label: t('hpc.directConnection'), value: "" },
                ...hosts
                  .filter((h) => h.hostId !== editingHost?.hostId)
                  .map((h) => ({ label: routeForHost(h) + " (" + h.hostname + ")", value: h.hostId })),
              ]}
            />
          </Form.Item>

          <Divider style={{ fontSize: 12, margin: '12px 0' }}>{t('hpc.slurmSettings')}</Divider>

          <Space size="middle" style={{ width: '100%' }}>
            <Form.Item name="slurmPartition" label={t('hpc.slurmPartition')} style={{ flex: 1 }}>
              <Input placeholder={t('hpc.partitionPlaceholder')} />
            </Form.Item>
            <Form.Item name="slurmQueue" label={t('hpc.slurmQueue')} style={{ flex: 1 }}>
              <Input placeholder={t('hpc.queuePlaceholder')} />
            </Form.Item>
          </Space>

          <Space size="middle" style={{ width: '100%' }}>
            <Form.Item name="slurmDefaultNodes" label={t('hpc.defaultNodes')}>
              <InputNumber min={1} max={1024} style={{ width: 100 }} />
            </Form.Item>
            <Form.Item name="slurmDefaultNtasks" label={t('hpc.defaultNtasks')}>
              <InputNumber min={1} max={1024} style={{ width: 100 }} />
            </Form.Item>
            <Form.Item name="slurmDefaultWalltime" label={t('hpc.defaultWalltime')}>
              <Input placeholder={t('hpc.walltimePlaceholder')} style={{ width: 100 }} />
            </Form.Item>
          </Space>

          <Form.Item name="workDir" label={t('hpc.workDir')}>
            <Input placeholder={t('hpc.workDirPlaceholder')} />
          </Form.Item>
        </Form>
      </Modal>

      {/* ─── HPC Polling Interval Config ─── */}
      <Divider style={{ margin: '24px 0 12px' }} />
      <Text strong>{t('hpc.pollingTitle')}</Text>
      <Text type="secondary" style={{ display: 'block', fontSize: 12, marginBottom: 12 }}>
        {t('hpc.pollingDesc')}
      </Text>
      <Space size="middle" wrap>
        <Space size={4}>
          <Text type="secondary" style={{ fontSize: 12 }}>Running</Text>
          <InputNumber
            size="small"
            min={5}
            max={3600}
            value={pollingConfig.running}
            onChange={(v) => v && setPollingConfig((c) => ({ ...c, running: v }))}
            style={{ width: 80 }}
            addonAfter="s"
          />
        </Space>
        <Space size={4}>
          <Text type="secondary" style={{ fontSize: 12 }}>Submitted</Text>
          <InputNumber
            size="small"
            min={5}
            max={3600}
            value={pollingConfig.submitted}
            onChange={(v) => v && setPollingConfig((c) => ({ ...c, submitted: v }))}
            style={{ width: 80 }}
            addonAfter="s"
          />
        </Space>
        <Space size={4}>
          <Text type="secondary" style={{ fontSize: 12 }}>Queued</Text>
          <InputNumber
            size="small"
            min={5}
            max={3600}
            value={pollingConfig.queued}
            onChange={(v) => v && setPollingConfig((c) => ({ ...c, queued: v }))}
            style={{ width: 80 }}
            addonAfter="s"
          />
        </Space>
        <Button size="small" type="primary" loading={saving} onClick={handleSavePolling}>
          {t('settings.save')}
        </Button>
      </Space>
    </div>
  );
};

export default HpcHostsTab;
