/**
 * MatGen — LoginPage
 *
 * Codex-style full-screen login with activation code.
 * Validates against backend API for cross-machine persistence.
 */
import React, { useState, useEffect } from 'react';
import { Input, Button, Typography, message, Spin } from 'antd';
import { KeyOutlined, TeamOutlined, UserOutlined } from '@ant-design/icons';
import { apiFetch, preconnectSshHosts } from '@/services/api';

const { Text, Title } = Typography;

const AUTH_KEY = 'matgen.auth';
const ACCOUNT_KEY = 'matgen.account.profile';

function warmTongjiConnection(): void {
  void preconnectSshHosts('tongji').catch(() => {
    // Login should not be blocked by an offline HPC.
  });
}

export function isAuthenticated(): boolean {
  try {
    return !!localStorage.getItem(AUTH_KEY);
  } catch {
    return false;
  }
}

export function getActivationCode(): string {
  try {
    const raw = localStorage.getItem(AUTH_KEY);
    if (raw) {
      const data = JSON.parse(raw);
      return data.code || '';
    }
    return '';
  } catch {
    return '';
  }
}

export function logout(): void {
  try {
    localStorage.removeItem(AUTH_KEY);
  } catch { /* ignore */ }
}

interface LoginPageProps {
  onLogin: () => void;
}

const LoginPage: React.FC<LoginPageProps> = ({ onLogin }) => {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [group, setGroup] = useState('');
  const [loading, setLoading] = useState(false);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    // Check if already activated on backend
    apiFetch('/auth/status')
      .then((r) => r.json())
      .then((data) => {
        if (data.activated) {
          try {
            localStorage.setItem(AUTH_KEY, JSON.stringify({ verified: true, code: '', machineId: data.machineId }));
            if (!localStorage.getItem(ACCOUNT_KEY)) {
              setChecking(false);
              return;
            }
          } catch { /* ignore */ }
          warmTongjiConnection();
          onLogin();
        } else {
          setChecking(false);
        }
      })
      .catch(() => {
        // Backend unavailable — allow entering code anyway
        setChecking(false);
      });
  }, [onLogin]);

  const handleLogin = async () => {
    const trimmed = code.trim().toUpperCase();
    const trimmedName = name.trim();
    const trimmedGroup = group.trim();
    if (!trimmed) {
      message.warning('Please enter an activation code');
      return;
    }
    if (!trimmedName) {
      message.warning('Please enter your name');
      return;
    }
    if (!trimmedGroup) {
      message.warning('Please enter your research group');
      return;
    }
    setLoading(true);
    try {
      const resp = await apiFetch('/auth/activate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: trimmed }),
      });
      const data = await resp.json();
      if (resp.ok && data.ok) {
        try {
          localStorage.setItem(AUTH_KEY, JSON.stringify({
            verified: true,
            code: trimmed,
            machineId: data.machineId,
          }));
          localStorage.setItem(ACCOUNT_KEY, JSON.stringify({
            name: trimmedName,
            group: trimmedGroup,
            activated: true,
          }));
        } catch { /* ignore */ }
        message.success('Activation successful');
        setLoading(false);
        warmTongjiConnection();
        onLogin();
      } else {
        message.error(data.detail || 'Invalid activation code');
        setLoading(false);
      }
    } catch (err) {
      message.error('Failed to connect to activation service');
      setLoading(false);
    }
  };

  if (checking) {
    return (
      <div className="mg-login-page">
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div className="mg-login-page">
      {/* Titlebar drag region */}
      <div
        className="matgen-titlebar-drag"
        style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          height: 28,
        }}
      />

      <div className="mg-login-card">
        <div className="mg-login-brand">
          <span className="mg-login-mark" />
          <span>MatGen</span>
        </div>
        <Title level={3} className="mg-login-title">
          Computational Materials Agent Workbench
        </Title>
        <Text type="secondary" className="mg-login-subtitle">
          Enter your activation code and workspace identity
        </Text>

        {/* Input area */}
        <div className="mg-login-form">
          <Input
            size="large"
            prefix={<KeyOutlined style={{ color: 'var(--matgen-color-text-tertiary)' }} />}
            placeholder="Activation Code"
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            onPressEnter={handleLogin}
            autoFocus
            className="mg-login-input"
          />
          <Input
            size="large"
            prefix={<UserOutlined style={{ color: 'var(--matgen-color-text-tertiary)' }} />}
            placeholder="Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            onPressEnter={handleLogin}
            className="mg-login-input"
          />
          <Input
            size="large"
            prefix={<TeamOutlined style={{ color: 'var(--matgen-color-text-tertiary)' }} />}
            placeholder="Research Group"
            value={group}
            onChange={(e) => setGroup(e.target.value)}
            onPressEnter={handleLogin}
            className="mg-login-input"
          />

          <Button
            type="primary"
            size="large"
            block
            onClick={handleLogin}
            loading={loading}
            className="mg-login-submit"
          >
            Enter Workspace
          </Button>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
