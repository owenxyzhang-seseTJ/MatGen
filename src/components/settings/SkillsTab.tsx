/**
 * SkillsTab — Visual skill management UI for the Settings page.
 * Users can view, create, and delete custom agent skills.
 * Also shows built-in skills for reference.
 */
import React, { useCallback, useEffect, useState } from 'react';
import {
  Button, Input, List, Typography, message, Tag, Space, Modal, Select,
} from 'antd';
import {
  PlusOutlined, DeleteOutlined, ThunderboltOutlined,
} from '@ant-design/icons';
import { useT } from '@/i18n';
import { apiFetch } from '@/services/api';

const { Text, Title } = Typography;

interface SkillEntry {
  name: string;
  slash: string;
  description: string;
  tool_count: number;
  type: 'builtin' | 'custom';
}

const SkillsTab: React.FC = () => {
  const t = useT();
  const [skills, setSkills] = useState<SkillEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [createName, setCreateName] = useState('');
  const [createSlash, setCreateSlash] = useState('');
  const [createDesc, setCreateDesc] = useState('');
  const [createTools, setCreateTools] = useState('');
  const [createInstructions, setCreateInstructions] = useState('');
  const [createKeywords, setCreateKeywords] = useState('');
  const [saving, setSaving] = useState(false);
  const [selectedSkill, setSelectedSkill] = useState<SkillEntry | null>(null);

  const allToolNames = [
    'web_search', 'search_academic_literature', 'fetch_literature_metadata',
    'search_memories', 'save_memory', 'list_memory_types', 'consolidate_memories',
    'iterate_solution', 'create_research_run', 'run_research_cycle',
    'dispatch_research_node', 'generate_research_report',
    'decompose_plan', 'record_plan_step', 'backpropagate_plan', 'get_plan', 'list_project_plans',
    'read_cif', 'configure_local_raspa3', 'assign_pacmof_charges',
    'build_raspa3_isotherm_inputs', 'run_raspa3_isotherm', 'parse_raspa3_isotherm',
    'fetch_raspa3_isotherm_results', 'prepare_vasp_adsorption_workflow',
    'parse_vasp_energy', 'check_vasp_convergence', 'calc_adsorption_energy',
    'package_vasp_hpc_job', 'import_literature_pdf', 'extract_compute_recipe',
    'apply_compute_recipe', 'generate_crystal', 'generate_amorphous',
    'generate_slab', 'generate_molecule', 'generate_interface', 'pack_molecules',
    'edit_cif_with_llm', 'update_atom_position', 'replace_atom_element',
    'delete_atom', 'add_atom', 'export_edited_cif',
    'test_ssh_connection', 'submit_slurm_job', 'check_slurm_job',
    'fetch_slurm_output', 'cancel_slurm_job',
    'ask_clarification',
  ];

  const fetchSkills = useCallback(async () => {
    setLoading(true);
    try {
      const resp = await apiFetch('/skills');
      const data = await resp.json();
      setSkills(data.skills || []);
    } catch {
      message.error('Failed to load skills');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchSkills(); }, [fetchSkills]);

  const handleCreate = async () => {
    if (!createName.trim() || !createDesc.trim()) {
      message.warning('Name and description are required');
      return;
    }
    setSaving(true);
    try {
      const resp = await apiFetch('/skills', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: createName.trim(),
          slash: createSlash.trim() || `/ ${createName.trim()}`,
          description: createDesc.trim(),
          toolNames: createTools.split(',').map((s) => s.trim()).filter(Boolean),
          instructions: createInstructions.trim(),
          keywords: createKeywords.split(',').map((s) => s.trim()).filter(Boolean),
        }),
      });
      const data = await resp.json();
      if (data.ok) {
        message.success('Skill created');
        setShowCreate(false);
        resetCreateForm();
        fetchSkills();
      } else {
        message.error(data.detail || 'Failed to create skill');
      }
    } catch {
      message.error('Failed to create skill');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (name: string) => {
    try {
      const resp = await apiFetch(`/skills/${encodeURIComponent(name)}`, { method: 'DELETE' });
      const data = await resp.json();
      if (data.ok) {
        message.success('Skill deleted');
        fetchSkills();
      } else {
        message.error(data.detail || 'Failed to delete');
      }
    } catch {
      message.error('Failed to delete skill');
    }
  };

  const resetCreateForm = () => {
    setCreateName('');
    setCreateSlash('');
    setCreateDesc('');
    setCreateTools('');
    setCreateInstructions('');
    setCreateKeywords('');
  };

  const customSkills = skills.filter((s) => s.type === 'custom');
  const builtinSkills = skills.filter((s) => s.type === 'builtin');

  return (
    <div className="mg-settings-sections">
      {/* Custom skills */}
      <section className="mg-settings-section" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', width: '100%' }}>
          <div>
            <Title level={5} style={{ margin: 0 }}>Custom Skills ({customSkills.length})</Title>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {t('settings.customSkillsDesc')}
            </Text>
          </div>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setShowCreate(true)}>
            Create Skill
          </Button>
        </div>

        <div style={{ width: '100%', maxWidth: 700, marginTop: 12 }}>
          {loading ? (
            <Text type="secondary">Loading...</Text>
          ) : customSkills.length === 0 ? (
            <div style={{ padding: '24px 0', textAlign: 'center' }}>
              <Text type="secondary" style={{ fontSize: 13 }}>
                No custom skills yet. Create one via the agent (use "create_skill" tool) or click "Create Skill" above.
              </Text>
            </div>
          ) : (
            <List
              dataSource={customSkills}
              renderItem={(skill) => (
                <List.Item
                  actions={[
                    <Button
                      key="delete"
                      type="text"
                      danger
                      icon={<DeleteOutlined />}
                      onClick={() => handleDelete(skill.name)}
                    />,
                  ]}
                >
                  <List.Item.Meta
                    avatar={<ThunderboltOutlined style={{ fontSize: 18, color: '#1677ff', marginTop: 4 }} />}
                    title={
                      <Space size={8}>
                        <Text strong>{skill.name}</Text>
                        <Tag>{skill.slash}</Tag>
                        <Tag color="green">custom</Tag>
                      </Space>
                    }
                    description={
                      <div>
                        <Text type="secondary" style={{ fontSize: 12 }}>{skill.description}</Text>
                        <div style={{ marginTop: 4 }}>
                          <Text type="secondary" style={{ fontSize: 11 }}>
                            {skill.tool_count} tools
                          </Text>
                        </div>
                      </div>
                    }
                  />
                </List.Item>
              )}
            />
          )}
        </div>
      </section>

      {/* Built-in skills */}
      <section className="mg-settings-section" style={{ alignItems: 'flex-start', flexDirection: 'column' }}>
        <div>
          <Title level={5} style={{ margin: 0 }}>Built-in Skills ({builtinSkills.length})</Title>
          <Text type="secondary" style={{ fontSize: 12 }}>
            {t('settings.builtinSkillsDesc')}
          </Text>
        </div>

        <div style={{ width: '100%', maxWidth: 700, marginTop: 12 }}>
          <List
            loading={loading}
            dataSource={builtinSkills}
            renderItem={(skill) => (
              <List.Item
                style={{ cursor: 'pointer' }}
                onClick={() => setSelectedSkill(selectedSkill?.name === skill.name ? null : skill)}
              >
                <List.Item.Meta
                  avatar={<ThunderboltOutlined style={{ fontSize: 18, color: '#8c8c8c', marginTop: 4 }} />}
                  title={
                    <Space size={8}>
                      <Text strong>{skill.name}</Text>
                      <Tag>{skill.slash}</Tag>
                      <Tag>builtin</Tag>
                    </Space>
                  }
                  description={
                    <div>
                      <Text type="secondary" style={{ fontSize: 12 }}>{skill.description}</Text>
                      <div style={{ marginTop: 4 }}>
                        <Text type="secondary" style={{ fontSize: 11 }}>
                          {skill.tool_count} tools
                        </Text>
                      </div>
                    </div>
                  }
                />
              </List.Item>
            )}
          />
        </div>
      </section>

      {/* Create Skill Modal */}
      <Modal
        title="Create Custom Skill"
        open={showCreate}
        onOk={handleCreate}
        onCancel={() => { setShowCreate(false); resetCreateForm(); }}
        confirmLoading={saving}
        okText="Create"
        cancelText="Cancel"
        width={580}
      >
        <Space direction="vertical" style={{ width: '100%' }} size={12}>
          <div>
            <Text strong>{t('settings.skillName')}</Text>
            <Input
              placeholder={t('settings.skillNamePlaceholder')}
              value={createName}
              onChange={(e) => setCreateName(e.target.value)}
            />
          </div>
          <div>
            <Text strong>Slash Command</Text>
            <Input
              placeholder={t('settings.skillSlashPlaceholder')}
              value={createSlash}
              onChange={(e) => setCreateSlash(e.target.value)}
            />
          </div>
          <div>
            <Text strong>Description *</Text>
            <Input.TextArea
              rows={2}
              placeholder={t('settings.skillDescPlaceholder')}
              value={createDesc}
              onChange={(e) => setCreateDesc(e.target.value)}
            />
          </div>
          <div>
            <Text strong>Tool Names</Text>
            <Select
              mode="tags"
              style={{ width: '100%' }}
              placeholder={t('settings.skillToolsPlaceholder')}
              value={createTools ? createTools.split(',').map((s) => s.trim()).filter(Boolean) : []}
              onChange={(vals: string[]) => setCreateTools(vals.join(', '))}
              options={allToolNames.map((n) => ({ label: n, value: n }))}
            />
          </div>
          <div>
            <Text strong>Instructions</Text>
            <Input.TextArea
              rows={3}
              placeholder={t('settings.skillInstructionsPlaceholder')}
              value={createInstructions}
              onChange={(e) => setCreateInstructions(e.target.value)}
            />
          </div>
          <div>
            <Text strong>Keywords</Text>
            <Input
              placeholder={t('settings.skillKeywordsPlaceholder')}
              value={createKeywords}
              onChange={(e) => setCreateKeywords(e.target.value)}
            />
          </div>
        </Space>
      </Modal>
    </div>
  );
};

export default SkillsTab;
