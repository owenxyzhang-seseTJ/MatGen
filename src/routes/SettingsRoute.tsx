import React from 'react';
import SettingsPage from '@/pages/SettingsPage';

const SettingsRoute: React.FC = () => (
  <div
    style={{
      height: '100vh',
      minHeight: 0,
      display: 'flex',
      flexDirection: 'column',
      background: 'var(--matgen-color-bg-layout)',
    }}
  >
    <div
      style={{
        height: 28,
        flexShrink: 0,
        userSelect: 'none',
        background: 'transparent',
      }}
      className="matgen-titlebar-drag"
    />
    <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
      <SettingsPage />
    </div>
  </div>
);

export default SettingsRoute;
